"""Server-side Supabase admin lookups (service-role), off the request path.

Supabase identity is ``accounts``' domain: :mod:`accounts.authentication`
validates JWTs *on* a request; this is its off-request twin — reading a
profile's **verified** email straight from ``auth.users`` with the service-role
key, for senders and exports that hold no JWT to read claims from. Keeping it
here gives the backend one definition of "the reader's verified email".
"""

from __future__ import annotations

import hashlib
import logging

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

# Short by design: this runs inside a per-recipient loop, so one slow or
# unreachable lookup must not stall the whole sweep.
_TIMEOUT = 4


def is_configured() -> bool:
    """Whether Supabase admin lookups are wired up (URL + service-role key).

    Callers use this to tell "no Supabase here, use a local fallback" apart from
    "Supabase is configured but this lookup returned nothing" — the two must not
    be conflated, or a transient failure silently downgrades to an unverified
    address.
    """
    return bool((settings.SUPABASE_URL or "").strip() and settings.SUPABASE_SERVICE_ROLE_KEY)


def _admin_user_request(method: str, uid, *, timeout: float) -> requests.Response:
    """One service-role call on ``/auth/v1/admin/users/<uid>``. The caller
    checks :func:`is_configured` first."""
    key = settings.SUPABASE_SERVICE_ROLE_KEY
    return requests.request(
        method,
        f"{settings.SUPABASE_URL.strip().rstrip('/')}/auth/v1/admin/users/{uid}",
        headers={"apikey": key, "Authorization": f"Bearer {key}"},
        timeout=timeout,
    )


def verified_email(profile) -> str | None:
    """The profile's confirmed email from Supabase, or ``None``.

    Returns an address only when Supabase reports it *confirmed* — an
    unconfirmed address is a deliverability and consent risk. ``None`` also when
    Supabase isn't configured (local, tests) or the lookup fails, so callers can
    fall back to whatever local address they hold.
    """
    uid = getattr(profile, "supabase_uid", None)
    if not (is_configured() and uid):
        return None
    try:
        return _confirmed_email(uid)
    except (requests.RequestException, ValueError):
        logger.warning("Supabase admin email lookup failed for %s", uid, exc_info=True)
        return None


def _confirmed_email(uid) -> str | None:
    """The auth user's confirmed address, or ``None`` when Supabase says there is
    none. Raises when Supabase could not be asked."""
    resp = _admin_user_request("get", uid, timeout=_TIMEOUT)
    if _is_user_not_found(resp):
        return None
    resp.raise_for_status()
    data = resp.json()
    email = (data.get("email") or "").strip()
    confirmed = data.get("email_confirmed_at") or data.get("confirmed_at")
    return email if (email and confirmed) else None


#: How long Supabase's answer about an admin's address is reused.
_OWNS_EMAIL_SECONDS = 600


def owns_email(uid, email: str) -> bool | None:
    """Does Supabase itself say auth user ``uid`` has ``email``, confirmed?

    ``None`` when it can't be asked (not configured, unreachable): the caller
    decides what that means. For the few accounts whose address grants them
    admin access, whose token alone is weak proof — ``user_metadata`` in it is
    the user's own to edit (``supabase.auth.updateUser``).
    """
    if not (is_configured() and uid):
        return None
    key = f"supabase-owns-email:{uid}:{hashlib.sha256(email.encode()).hexdigest()}"
    known = cache.get(key)
    if known is not None:
        return known
    try:
        owned = (_confirmed_email(uid) or "").lower() == email
    except (requests.RequestException, ValueError):
        logger.warning("Supabase could not confirm an admin address for %s", uid, exc_info=True)
        return None
    cache.set(key, owned, _OWNS_EMAIL_SECONDS)
    return owned


def confirms_emails() -> bool | None:
    """Is the project's "Confirm email" setting on? ``None`` if it can't be read.
    With it off, anyone can sign up as an address they don't own."""
    if not is_configured():
        return None
    key = "supabase-confirms-emails"
    known = cache.get(key)
    if known is not None:
        return known
    try:
        resp = requests.get(
            f"{settings.SUPABASE_URL.strip().rstrip('/')}/auth/v1/settings",
            headers={"apikey": settings.SUPABASE_SERVICE_ROLE_KEY},
            timeout=_TIMEOUT,
        )
        resp.raise_for_status()
        auto = resp.json().get("mailer_autoconfirm")
    except (requests.RequestException, ValueError, AttributeError):
        return None
    if not isinstance(auto, bool):
        return None
    cache.set(key, not auto, _OWNS_EMAIL_SECONDS)
    return not auto


class SupabaseDeleteError(Exception):
    """Supabase refused or failed to delete an auth user (not "already gone")."""


def _is_user_not_found(resp: requests.Response) -> bool:
    """GoTrue's own "no such user" — not any 404, which a wrong
    ``SUPABASE_URL`` or a gateway would also answer, and which would then let
    the local rows go while the real sign-in survives."""
    if resp.status_code != 404:
        return False
    try:
        return resp.json().get("error_code") == "user_not_found"
    except (ValueError, AttributeError):
        return False


def delete_user(uid) -> bool:
    """Delete the Supabase auth user ``uid`` — the sign-in itself, which is what
    frees its email address for a fresh sign-up.

    Returns ``True`` once the user is gone (GoTrue's ``user_not_found`` counts:
    it already was), and
    ``False`` when Supabase isn't configured here (local, tests), so there was no
    auth user to remove. Raises :class:`SupabaseDeleteError` on any other
    failure, so a caller can stop before deleting its own rows and leave the
    account whole rather than half-deleted.
    """
    if not is_configured():
        return False
    try:
        resp = _admin_user_request("delete", uid, timeout=_TIMEOUT * 2)
    except requests.RequestException as exc:
        raise SupabaseDeleteError(str(exc)) from exc
    if resp.ok or _is_user_not_found(resp):
        return True
    raise SupabaseDeleteError(f"Supabase answered {resp.status_code}")
