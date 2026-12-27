"""Access control for the admin content dashboard.

Ochorus has no ``is_staff`` concept of its own — every user is a Supabase
account mapped to a bare Django ``User`` (see ``accounts.authentication``). Admin
access is therefore an *email allowlist*: ``ADMIN_EMAILS`` in settings (driven by
the env var of the same name) lists the addresses allowed to see the dashboard
and hit ``/api/admin/*``.

In ``DEBUG`` (local dev, usually with auth unconfigured and no signed-in user)
the check is bypassed so the dashboard is reachable without wiring up Supabase —
but only for requests arriving from the loopback interface. The admin surface
mutates state (publish, author-create, translation jobs), so the bypass must
not turn a single misconfigured env var (``DJANGO_DEBUG=true`` on the host)
into a world-open admin API: a remote client never gets the bypass, DEBUG or
not. Production always requires an authenticated user whose email is on the
list.
"""

from __future__ import annotations

from django.conf import settings
from rest_framework import permissions

from . import supabase_admin
from .authentication import token_email_is_verified

#: Client addresses that count as "the developer's own machine".
_LOOPBACK_ADDRS = frozenset({"127.0.0.1", "::1"})


def _is_loopback(request) -> bool:
    return (
        request is not None
        and request.META.get("REMOTE_ADDR") in _LOOPBACK_ADDRS
    )


def is_admin_user(user, request=None) -> bool:
    """True if ``user`` may view the admin dashboard.

    Under ``DEBUG`` the allowlist is skipped for loopback requests only (the
    local-dev convenience). Everywhere else — including any remote request on a
    DEBUG server — the user's email must be in ``settings.ADMIN_EMAILS`` *and*
    the token must assert that email is verified (so a disabled email-confirmation
    setting can't let anyone claim the admin's address).
    """
    if settings.DEBUG and _is_loopback(request):
        return True
    email = (getattr(user, "email", "") or "").strip().lower()
    if not (email and email in settings.ADMIN_EMAILS):
        return False
    # An allowlisted address only grants admin when the token proves the address
    # is *verified*. Otherwise — e.g. if Supabase email confirmation is disabled —
    # anyone could register claiming the admin's email and inherit admin. DRF puts
    # the decoded JWT on ``request.auth``; absent (no token) → not verified.
    return _proves_email(request, user, email)


def _proves_email(request, user, email: str) -> bool:
    """Is ``email`` really this user's, for an address that grants admin access?

    The token must say it is verified, and Supabase must not say otherwise: the
    claim can come from ``user_metadata``, which users edit themselves. When
    Supabase can't be asked the token stands, or an outage there would lock
    every admin out."""
    if not token_email_is_verified(getattr(request, "auth", None)):
        return False
    return supabase_admin.owns_email(getattr(user, "username", ""), email) is not False


class IsAdminEmail(permissions.BasePermission):
    """Allow only allowlisted admins (see :func:`is_admin_user`)."""

    message = "Admin access is required for this endpoint."

    def has_permission(self, request, view) -> bool:
        return is_admin_user(request.user, request)


def _verified_email(user, request) -> str | None:
    """The signed-in user's email, but only if it is proved theirs — the same bar
    :func:`is_admin_user` holds the allowlist to. ``None`` otherwise. Supabase is
    asked only about an address that holds a grant, never on an ordinary
    reader's request."""
    email = (getattr(user, "email", "") or "").strip().lower()
    if not email:
        return None
    if not token_email_is_verified(getattr(request, "auth", None)):
        return None
    from .models import AdminGrant

    if AdminGrant.objects.filter(email=email).exists() and not _proves_email(request, user, email):
        return None
    return email


def has_capability(request, capability, verb, language=None) -> bool:
    """True if this request may perform ``verb`` on ``capability`` (in
    ``language`` when the action is language-scoped).

    Super admins (the ``ADMIN_EMAILS`` allowlist, and the DEBUG-loopback
    convenience) always pass — that's the bootstrap. Everyone else must hold a
    covering :class:`~accounts.models.AdminGrant` on a *verified* account. With no
    grants issued, this is exactly today's behaviour: super admins in, all others
    out.
    """
    if is_admin_user(request.user, request):
        return True
    email = _verified_email(request.user, request)
    if email is None:
        return False
    from .models import AdminGrant  # local: models import at call time, not app-load

    return AdminGrant.allows(email, capability, verb, language)


def reveals_pii(request) -> bool:
    """True if this request may see readers' and admins' email addresses in the
    clear. A super admin always may; otherwise it takes ``users:approve`` — held
    by the Content admin role, never by a language admin (whose ``users`` access,
    if any, stays masked). The one home for that bar, so the Users directory, a
    reader's page, the activity log and the feedback queue cannot disagree."""
    from .models import AdminCapability, AdminVerb

    return has_capability(request, AdminCapability.USERS, AdminVerb.APPROVE)


def may_queue_translations(request) -> bool:
    """True if this request may file translation work (a worker session). A
    super admin always may; otherwise it takes ``translate:approve`` — held by
    the Content admin role. Language admins (``translate:act``) work
    translations but do not queue them (founder decision, 2026-09-21)."""
    from .models import AdminCapability, AdminVerb

    return has_capability(request, AdminCapability.TRANSLATE, AdminVerb.APPROVE)


class HasAnyAdminAccess(permissions.BasePermission):
    """Allow any admin at all: a super admin, or anyone holding a grant of any
    kind. Only for READ-ONLY surfaces that explain the console itself (the Help
    page's access model) — never for an action; ``library.tests_admin_access``
    fails the build if a view gated on it has a write method."""

    message = "Admin access is required for this endpoint."

    def has_permission(self, request, view) -> bool:
        if is_admin_user(request.user, request):
            return True
        email = _verified_email(request.user, request)
        if email is None:
            return False
        from .models import AdminGrant

        return AdminGrant.objects.filter(email=email).exists()


def allowed_languages(request, capability, verb):
    """The languages this request may act on for ``capability`` at ``verb``.

    Returns ``None`` for "all" — a super admin, or a grant scoped to ``*`` — and
    otherwise the set of covered codes (possibly empty). This is how endpoints
    whose language is *per row* rather than per request (a batch of per-row decisions,
    a multi-language list) enforce scope where the view-level
    :class:`RequireCapability` can't: filter reads to the set, and refuse writes
    to rows outside it. Callers treat ``None`` as "no restriction".
    """
    if is_admin_user(request.user, request):
        return None
    email = _verified_email(request.user, request)
    if email is None:
        return set()
    from .models import ALL_LANGUAGES, AdminGrant

    codes = set()
    for g in AdminGrant.objects.filter(email=email, capability=capability):
        if not g.satisfies(verb):
            continue
        languages = g.language_set
        if ALL_LANGUAGES in languages:
            return None
        codes |= languages
    return codes


class RequireCapability(permissions.BasePermission):
    """Gate an admin endpoint on a scoped capability grant (or super admin).

    The view declares what it needs, co-located with the view:

    * ``admin_capability`` — an :class:`~accounts.models.AdminCapability` value.
    * ``admin_verb`` — the required :class:`~accounts.models.AdminVerb` for every
      method, OR ``admin_verbs`` — a ``{method: verb}`` map when a view reads at
      one verb and writes at another (e.g. audit-dismiss: GET ``view``, POST
      ``act``).
    * ``admin_language_arg`` — for a language-scoped view, where the target
      language is: a URL kwarg name (``"code"``) or a request field (``"language"``).
      Omitted ⇒ the action is global and the grant's language scope is ignored.

    A view that declares no capability denies everyone but a super admin — fail
    closed. ``library.tests_admin_access`` walks the URL conf and fails the build
    if any admin route ships without a valid declaration, so that can't happen
    silently.
    """

    message = "You don't have access to this admin capability."

    def has_permission(self, request, view) -> bool:
        if is_admin_user(request.user, request):
            return True
        capability = getattr(view, "admin_capability", None)
        verb = self._required_verb(request, view)
        if not capability or not verb:
            return False
        language = self._language(request, view)
        # A view that declares a language dimension but whose language we cannot
        # resolve must FAIL CLOSED — the same ``None`` that means "global" for an
        # unscoped view would otherwise wave a scoped request through with no
        # language check. A view whose language is per-item (a batch) declares no
        # ``admin_language_arg`` and enforces scope per item in the handler (see
        # ``allowed_languages``); the coverage test guards that choice.
        if getattr(view, "admin_language_arg", None) and language is None:
            return False
        return has_capability(request, capability, verb, language)

    @staticmethod
    def _required_verb(request, view):
        verbs = getattr(view, "admin_verbs", None)
        if verbs and request.method in verbs:
            return verbs[request.method]
        return getattr(view, "admin_verb", None)

    @staticmethod
    def _language(request, view):
        arg = getattr(view, "admin_language_arg", None)
        if not arg:
            return None
        match = getattr(request, "resolver_match", None)
        if match and arg in (match.kwargs or {}):
            return (str(match.kwargs[arg]).strip().lower() or None)
        val = None
        # DELETE carries its target in the query string (every admin DELETE
        # reads it there), so it is checked there ONLY: reading a body first let
        # `{"language": "es"}` pass the gate while the handler acted on
        # `?language=fr`. The language checked must be the language acted on.
        if request.method not in ("GET", "HEAD", "OPTIONS", "DELETE") and hasattr(request, "data"):
            val = request.data.get(arg)
        if val is None and hasattr(request, "query_params"):
            val = request.query_params.get(arg)
        return (str(val).strip().lower() or None) if val is not None else None


def requires(capability, *, verb=None, verbs=None, language_arg=None):
    """Class decorator declaring an admin view's required capability + verb and
    wiring :class:`RequireCapability` as its permission — the whole gate in one
    co-located line above the view. Pass ``verb`` for a single required verb
    across all methods, or ``verbs={"GET": "view", "POST": "act"}`` when a view
    reads and writes at different verbs; ``language_arg`` names where the target
    language is for a language-scoped view (a URL kwarg like ``"code"`` or a
    request field like ``"language"``).
    """

    def deco(cls):
        cls.admin_capability = capability
        if verbs:
            cls.admin_verbs = dict(verbs)
            cls.admin_verb = verb or "view"  # fallback for methods not in the map
        elif verb is not None:
            cls.admin_verb = verb
        else:
            raise ValueError(f"@requires on {cls.__name__} needs verb or verbs")
        cls.admin_language_arg = language_arg
        cls.permission_classes = [RequireCapability]
        return cls

    return deco
