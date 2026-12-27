"""Email endpoints: the Resend webhook, one-click unsubscribe, the preference
centre (by email token), and the signed-in reader's own preferences.

The token endpoints are unauthenticated on purpose. The webhook is trusted by its Svix
signature, not a session; unsubscribe is trusted by an unguessable token in the
link, so it works with no sign-in from any device — which is what compliance
requires.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.decorators import method_decorator
from django.utils.html import escape
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.parsers import CleanJSONParser
from library.languages import entry as language_entry
from library.languages import live_codes

from .copy import DEFAULT_LOCALE, base_lang
from .models import (
    SUPPRESSING_EVENTS,
    EmailEvent,
    EmailMessage,
    EmailSubscription,
    EventType,
)
from .rendering import email_language
from .resend_client import verify_webhook
from .streams import LIVE_STREAM_KEYS, LIVE_STREAMS, STEP_STREAM

logger = logging.getLogger(__name__)

_VALID_EVENTS = {e.value for e in EventType}


class ResendWebhookView(APIView):
    """Ingest Resend delivery events into :class:`EmailEvent`.

    Verified by Svix signature (never a session), so it takes no authentication
    and enforces no CSRF. Always answers 200 to a well-formed, authentic request
    — even when the referenced message is unknown — so Resend does not retry
    forever over something we simply can't attach.
    """

    authentication_classes: list = []
    permission_classes: list = []

    def post(self, request):
        if not verify_webhook(request.body, request.headers):
            return Response(
                {"detail": "invalid signature"}, status=status.HTTP_401_UNAUTHORIZED
            )
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return Response(
                {"detail": "bad payload"}, status=status.HTTP_400_BAD_REQUEST
            )

        event_type = str(payload.get("type", ""))
        # "email.opened" -> "opened"
        bare = event_type.split(".", 1)[1] if "." in event_type else event_type
        if bare not in _VALID_EVENTS:
            return Response({"ok": True, "ignored": event_type})

        data = payload.get("data") or {}
        message = self._find_message(data)
        if message is None:
            logger.info("webhook %s for unknown message", event_type)
            return Response({"ok": True, "unmatched": True})

        self._record(message, bare, payload, data, request.headers)
        return Response({"ok": True})

    @staticmethod
    def _find_message(data: dict) -> EmailMessage | None:
        provider_id = data.get("email_id") or data.get("id")
        if not provider_id:
            return None
        return EmailMessage.objects.filter(provider_message_id=provider_id).first()

    @staticmethod
    def _record(message, bare, payload, data, headers) -> None:
        occurred = (
            parse_datetime(data.get("created_at") or payload.get("created_at") or "")
            or timezone.now()
        )
        url = ""
        if bare == EventType.CLICKED:
            url = ((data.get("click") or {}).get("link")) or ""

        EmailEvent.objects.get_or_create(
            message=message,
            type=bare,
            provider_event_id=headers.get("svix-id", ""),
            defaults={
                "url": url,
                "occurred_at": occurred,
                "raw": payload,
            },
        )

        if bare in SUPPRESSING_EVENTS:
            subscription = EmailSubscription.objects.filter(
                profile=message.recipient_id
            ).first()
            if subscription and not subscription.is_suppressed:
                subscription.suppress(reason=bare)


@method_decorator(csrf_exempt, name="dispatch")
class UnsubscribeView(View):
    """Unsubscribe by token — no login. Only a POST opts out.

    POST is the RFC 8058 one-click target that inbox providers call (JSON back),
    and also what the confirm button on the GET page submits (a page back). GET
    is what a person clicking the footer link lands on: it asks, and changes
    nothing. It used to opt out on GET, but corporate mail scanners (Safe Links,
    Mimecast, Proofpoint) and link previewers fetch every URL in a message, so
    readers were silently unsubscribed by their own inbox. RFC 8058 providers
    POST, so the inbox's native button is unaffected. CSRF-exempt because the
    256-bit token in the URL is the credential. An unknown token gets a neutral
    page rather than confirming or denying that it existed.
    """

    #: The confirm form's field — tells a button press (render a page) from an
    #: inbox provider's one-click POST (``List-Unsubscribe=One-Click``, JSON).
    CONFIRM_FIELD = "confirm"

    def post(self, request, token: str):
        subscription = self._find(token)
        if subscription is not None:
            subscription.unsubscribe()
        if self.CONFIRM_FIELD not in request.POST:
            return JsonResponse({"ok": True})
        lang, words = _unsubscribe_words(request, subscription)
        return _page(lang, words, f"<p>{escape(words['done' if subscription else 'invalid'])}</p>")

    def get(self, request, token: str):
        # The form posts back to this same URL; the token never leaves it. An
        # unknown token is asked the same question rather than told it is unknown.
        lang, words = _unsubscribe_words(request, self._find(token))
        return _page(
            lang,
            words,
            f"<p>{escape(words['question'])}</p>"
            "<form method='post'>"
            f"<button type='submit' name='{self.CONFIRM_FIELD}' value='1' "
            "style=\"font:inherit; padding:.6rem 1.2rem; border:1px solid #6b5b3e; "
            "background:#6b5b3e; color:#fff; border-radius:6px; cursor:pointer;\">"
            f"{escape(words['button'])}</button></form>",
        )

    @staticmethod
    def _find(token: str) -> EmailSubscription | None:
        return (
            EmailSubscription.objects.select_related("profile")
            .filter(unsubscribe_token=token)
            .first()
        )


@method_decorator(csrf_exempt, name="dispatch")
class EmailPreferencesView(View):
    """The reader-facing preference center, keyed by the unsubscribe token.

    No login: the 256-bit token in the link is the credential (same as
    :class:`UnsubscribeView`), so a reader manages their email from any device.
    GET returns the current state as JSON; POST saves per-stream choices, a
    language override, and the master off switch. CSRF-exempt because the token
    is the credential and the SvelteKit page (a different origin) calls it with
    JSON. An unknown token is a neutral 404 — it neither confirms nor denies the
    token existed.

    This is a plain Django view (not DRF) on purpose: like unsubscribe it is a
    public, token-gated write, and staying off the DRF ``APIView`` path keeps it
    out of the admin-gate authz walk without needing an exemption.
    """

    def get(self, request, token: str):
        subscription = self._find(token)
        if subscription is None:
            return JsonResponse({"detail": "unknown token"}, status=404)
        return JsonResponse(preferences_state(subscription, live_codes()))

    def post(self, request, token: str):
        subscription = self._find(token)
        if subscription is None:
            return JsonResponse({"detail": "unknown token"}, status=404)
        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse({"detail": "bad payload"}, status=400)
        if not isinstance(payload, dict):
            return JsonResponse({"detail": "bad payload"}, status=400)

        # One registry read per request: both the locale check and the echoed
        # state use the same live-language list.
        live = live_codes()
        apply_preferences(subscription, payload, live)
        return JsonResponse(preferences_state(subscription, live))

    @staticmethod
    def _find(token: str) -> EmailSubscription | None:
        return EmailSubscription.objects.filter(unsubscribe_token=token).first()


def apply_preferences(
    subscription: EmailSubscription, payload: dict, live: list[str]
) -> None:
    """Save a preference-centre change: per-stream choices, the email language,
    and the master off switch. Unknown streams and non-live languages are
    ignored. Shared by the token page and the signed-in Settings section, so
    the two can't drift."""
    fields: list[str] = []

    streams = payload.get("streams")
    if isinstance(streams, dict):
        prefs = dict(subscription.stream_prefs or {})
        for key, value in streams.items():
            if key in LIVE_STREAM_KEYS:
                prefs[key] = bool(value)
        subscription.stream_prefs = prefs
        fields.append("stream_prefs")

    if "email_locale" in payload:
        locale = str(payload.get("email_locale") or "").strip()
        # Empty clears the override; any other value must be a live language.
        if locale == "" or locale in live:
            subscription.email_locale = locale
            fields.append("email_locale")

    if "unsubscribed_all" in payload:
        subscription.unsubscribed_all = bool(payload.get("unsubscribed_all"))
        fields.append("unsubscribed_all")

    if fields:
        subscription.save(update_fields=[*fields, "updated_at"])


def preferences_state(subscription: EmailSubscription, live: list[str]) -> dict:
    """The preference centre's full state, as both endpoints return it."""
    streams = [
        {
            "key": s["key"],
            "label": s["label"],
            "description": s["description"],
            "enabled": (subscription.stream_prefs or {}).get(
                s["key"], subscription.stream_default(s["key"])
            ),
        }
        for s in LIVE_STREAMS
    ]
    locales = [
        {"code": code, "name": language_entry(code).get("native_name", code)}
        for code in live
    ]
    return {
        "streams": streams,
        "locales": locales,
        "email_locale": subscription.email_locale,
        "unsubscribed_all": subscription.unsubscribed_all,
        "suppressed": subscription.is_suppressed,
    }


def reminder_plans(profile) -> list[dict]:
    """The plans that send this reader reminders, as Settings → Email lists them."""
    from .plan_reminders import reminding_plans

    return [
        {"slug": r.plan.slug, "title": r.plan.title, "remind_at": r.schedule.remind_at}
        for r in reminding_plans(profile)
    ]


def plan_reminders_blocked(subscription: EmailSubscription) -> str | None:
    """Why no plan reminder can reach this reader, or ``None`` if one can.

    The reasons the plan stream's ``wants_stream`` says no, in the order it
    checks them, named for the warning under a plan's email switch: the address
    is suppressed, all email is off, email in their language isn't open yet, or
    the plan-reminder stream itself is off. Not every reason a reminder can fail
    to send: an unconfirmed address (``verified_email``, a Supabase call) isn't
    checked here, so ``None`` means "settings allow it", not "it will arrive"."""
    from .plan_reminders import PLAN_REMINDER_STEP
    from .sending import language_open

    if subscription.is_suppressed:
        return "suppressed"
    if subscription.unsubscribed_all:
        return "all"
    if not language_open(subscription):
        return "language"
    if not subscription.wants_stream(STEP_STREAM[PLAN_REMINDER_STEP]):
        return "stream"
    return None


class MyEmailPreferencesView(APIView):
    """The signed-in reader's email preferences, for Settings → Email.

    The same state and the same writes as :class:`EmailPreferencesView`, found
    by the reader's account instead of an email token — one subscription row
    behind both, so a change in either shows in the other. Created with the
    opt-out defaults if the reader has never been emailed. Adds ``plans`` (the
    plans that send this reader reminders) and ``plan_reminders_blocked`` (why
    none can arrive, for the warning under a plan's email switch). That warning
    asks with ``?only=blocked``, which skips the plan list it doesn't show.

    JSON only: a form body would reach ``apply_preferences`` as strings, and
    ``bool("false")`` is True.
    """

    permission_classes = [IsAuthenticated]
    parser_classes = [CleanJSONParser]

    @staticmethod
    def _subscription(request) -> EmailSubscription:
        from accounts.models import UserProfile

        profile, _ = UserProfile.objects.get_or_create(
            user=request.user,
            defaults={"supabase_uid": request.user.username, "email": request.user.email},
        )
        subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
        subscription.profile = profile  # a get() doesn't cache the FK: save the query
        return subscription

    def _respond(self, subscription: EmailSubscription, live: list[str]) -> Response:
        state = preferences_state(subscription, live)
        state["plans"] = reminder_plans(subscription.profile)
        state["plan_reminders_blocked"] = plan_reminders_blocked(subscription)
        return Response(state)

    def get(self, request):
        subscription = self._subscription(request)
        if request.query_params.get("only") == "blocked":
            return Response({"plan_reminders_blocked": plan_reminders_blocked(subscription)})
        return self._respond(subscription, live_codes())

    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({"detail": "bad payload"}, status=status.HTTP_400_BAD_REQUEST)
        subscription = self._subscription(request)
        live = live_codes()
        apply_preferences(subscription, request.data, live)
        return self._respond(subscription, live)


#: The unsubscribe page's words, per language.
_UNSUBSCRIBE_COPY: dict[str, dict[str, str]] = json.loads(
    Path(__file__).with_name("unsubscribe_copy.json").read_text("utf-8")
)


def _unsubscribe_words(request, subscription) -> tuple[str, dict[str, str]]:
    """The language to answer in, and its words: the one the reader's emails come
    in, or (for a token we don't know) the browser's first choice we have."""
    if subscription is not None:
        wanted = [email_language(subscription.profile, subscription)]
    else:
        header = request.headers.get("Accept-Language", "")
        wanted = [base_lang(part.split(";")[0].strip()) for part in header.split(",")]
    lang = next((code for code in wanted if code in _UNSUBSCRIBE_COPY), DEFAULT_LOCALE)
    return lang, _UNSUBSCRIBE_COPY[lang]


def _page(lang: str, words: dict[str, str], body: str) -> HttpResponse:
    direction = "rtl" if language_entry(lang).get("rtl") else "ltr"
    return HttpResponse(
        f"<!DOCTYPE html><html lang='{lang}' dir='{direction}'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{escape(words['title'])} · Ochorus</title></head>"
        "<body style=\"font-family:Georgia,serif; max-width:32rem; margin:12vh auto; "
        "padding:0 1.5rem; color:#2b2b2b; line-height:1.6;\">"
        "<h1 style='color:#6b5b3e; font-size:1.4rem;'>Ochorus</h1>"
        f"{body}</body></html>",
        content_type="text/html; charset=utf-8",
    )
