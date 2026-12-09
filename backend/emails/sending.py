"""Deliver one rendered email, once, and record what happened.

This is the choke point every send goes through. It enforces the two invariants
the whole system leans on: **idempotency** (a unique key means a lifecycle step
is delivered at most once, however often the sweep runs) and **suppression /
consent** (a suppressed or opted-out reader is never contacted). It also attaches
the one-click ``List-Unsubscribe`` headers to every message.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from . import copy as copy_mod
from . import links
from .models import EmailMessage, SendStatus
from .rendering import RenderedEmail, email_language
from .resend_client import ResendError, send_email

logger = logging.getLogger(__name__)


@dataclass
class SendTally:
    """What :func:`deliver` attempted inside one :func:`tally_sends` block.

    Only real attempts count: a send skipped (sending off, allowlist) or already
    sent is not one, and nor is a retry of one that failed before. The steps
    retry a failed send every run, so counting retries would raise the same
    alarm every 15 minutes for one address that never works. ``errors`` keeps the first few provider errors, so a
    report names the cause without carrying every address.
    """

    attempted: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)

    # A failure on its own stays a warning (one bad address is routine). An
    # outage shows as every attempt failing, or as a tenth or more of them
    # failing in a run that tried enough sends for a share to mean something.
    MANY = 5
    SHARE = 0.1
    KEEP_ERRORS = 3

    def record(self, error: str | None) -> None:
        self.attempted += 1
        if error is not None:
            self.failed += 1
            if len(self.errors) < self.KEEP_ERRORS:
                self.errors.append(error)

    @property
    def many_failed(self) -> bool:
        if self.failed >= 2 and self.failed == self.attempted:
            return True
        return self.failed >= self.MANY and self.failed >= self.SHARE * self.attempted


_tally: ContextVar[SendTally | None] = ContextVar("send_tally", default=None)


def _record(error: str | None) -> None:
    if (tally := _tally.get()) is not None:
        tally.record(error)


@contextmanager
def tally_sends() -> Iterator[SendTally]:
    """Count :func:`deliver`'s attempts and failures inside the block.

    Nothing is counted outside one (an API request, the shell).
    """
    tally = SendTally()
    token = _tally.set(tally)
    try:
        yield tally
    finally:
        _tally.reset(token)


def emails_enabled() -> bool:
    """Whether sends actually go out. Off by default so nothing leaves a dev box
    or CI; flip ``EMAIL_ENABLED`` on in production once the domain is verified.

    Also requires the base URLs, because an email whose unsubscribe link and CTA
    are relative is broken and its ``List-Unsubscribe`` header is invalid. If
    sending is switched on but a base URL is missing, refuse to send (recorded as
    SKIPPED) and warn, rather than mail dead links."""
    if not (settings.EMAIL_ENABLED and settings.RESEND_API_KEY):
        return False
    if not (settings.API_PUBLIC_URL and settings.PUBLIC_SITE_URL):
        logger.warning(
            "EMAIL_ENABLED is on but API_PUBLIC_URL/PUBLIC_SITE_URL is unset; "
            "not sending (links would be relative)."
        )
        return False
    return True


#: ``EMAIL_LANGUAGES`` value that opens every language.
EVERY_LANGUAGE = "*"


def open_languages() -> frozenset[str]:
    """The email languages that get the automated emails (``EMAIL_LANGUAGES``,
    as base codes: ``pt-BR`` opens ``pt``), or an empty set for every language
    (``*``). Unset or empty means English only: a setting forgotten on a
    service fails safe, not open."""
    codes = settings.EMAIL_LANGUAGES
    if EVERY_LANGUAGE in codes:
        return frozenset()
    if not codes:
        return frozenset({copy_mod.DEFAULT_LOCALE})
    return frozenset(copy_mod.base_lang(code) for code in codes)


def language_open(subscription) -> bool:
    """Whether the reader's email language gets the automated emails.

    Part of ``EmailSubscription.wants_stream`` — the check every automated
    sender makes before anything is built or recorded — so a reader passed
    over leaves no row behind and gets email once their language opens. Not
    part of :func:`deliver`: test sends and direct emails go regardless. The
    profile is read only when some language is closed: no query with ``*``."""
    allowed = open_languages()
    return not allowed or email_language(subscription.profile, subscription) in allowed


def language_q() -> Q:
    """The ORM mirror of :func:`language_open`, over ``EmailSubscription`` rows:
    the email-language choice when set, else the reading language, else
    English (``rendering.email_language``)."""
    allowed = open_languages()
    if not allowed:
        return Q()

    def names(field: str, code: str) -> Q:
        return Q(**{f"{field}__iexact": code}) | Q(
            **{f"{field}__istartswith": f"{code}-"}
        )

    q = Q()
    for code in allowed:
        reading = names("profile__locale", code)
        if code == copy_mod.DEFAULT_LOCALE:
            reading |= Q(profile__locale="")
        q |= names("email_locale", code) | (Q(email_locale="") & reading)
    return q


def address_allowed(to_email: str) -> bool:
    """Whether ``to_email`` may be mailed under the review-mode allowlist.

    When ``EMAIL_ALLOWLIST`` is empty (normal operation) everyone is allowed.
    When it's set, ONLY listed addresses receive mail — a review-period safety
    net so sending can be on for tests without any reader getting an email. An
    entry beginning with ``@`` matches a whole domain.
    """
    allow = settings.EMAIL_ALLOWLIST
    if not allow:
        return True
    addr = (to_email or "").strip().lower()
    if addr in allow:
        return True
    return any(entry.startswith("@") and addr.endswith(entry) for entry in allow)


def unsubscribe_headers(subscription) -> dict:
    """RFC 8058 one-click unsubscribe headers — the inbox's native button."""
    url = links.unsubscribe_url(subscription.unsubscribe_token)
    return {
        "List-Unsubscribe": f"<{url}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }


def deliver(
    *,
    profile,
    subscription,
    kind: str,
    rendered: RenderedEmail,
    idempotency_key: str,
    to_email: str,
    locale: str,
    lifecycle_step: str = "",
    broadcast=None,
    from_email: str | None = None,
    sent_by: str = "",
    body_text: str = "",
    is_test: bool = False,
) -> EmailMessage:
    """Send ``rendered`` to ``to_email`` at most once, keyed by ``idempotency_key``.

    The message row is created on first attempt and reused thereafter, so a
    retry after a transient failure re-sends, while an already-sent message is
    returned untouched. When email is disabled the row is recorded as SKIPPED —
    the pipeline is exercised without contacting Resend.
    """
    message, created = EmailMessage.objects.get_or_create(
        idempotency_key=idempotency_key,
        defaults={
            "recipient": profile,
            "to_email": to_email,
            "kind": kind,
            "lifecycle_step": lifecycle_step,
            "broadcast": broadcast,
            "locale": locale,
            "subject": rendered.subject[:300],
            "sent_by": sent_by[:254],
            "body_text": body_text,
            "is_test": is_test,
        },
    )
    if not created and message.status == SendStatus.SENT:
        return message
    retry = not created and message.status == SendStatus.FAILED

    if not emails_enabled():
        message.status = SendStatus.SKIPPED
        message.error = "email sending disabled"
        message.save(update_fields=["status", "error"])
        return message

    if not address_allowed(to_email):
        message.status = SendStatus.SKIPPED
        message.error = "recipient not on EMAIL_ALLOWLIST (review mode)"
        message.save(update_fields=["status", "error"])
        return message

    try:
        provider_id = send_email(
            to=to_email,
            subject=rendered.subject,
            html=rendered.html,
            headers=unsubscribe_headers(subscription),
            idempotency_key=idempotency_key,
            from_email=from_email,
        )
    except ResendError as exc:
        logger.warning("send failed for %s: %s", idempotency_key, exc)
        error = str(exc)[:300]
        if not retry:
            _record(error)
        message.status = SendStatus.FAILED
        message.error = error
        message.save(update_fields=["status", "error"])
        return message

    if not retry:
        _record(None)
    message.provider_message_id = provider_id
    message.status = SendStatus.SENT
    message.sent_at = timezone.now()
    message.error = ""
    message.save(
        update_fields=["provider_message_id", "status", "sent_at", "error"]
    )
    return message
