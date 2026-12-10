"""Who the Users page counts, and the slices its directory can filter to.

Two jobs, shared by :class:`~.analytics.AdminUsersView` (the tiles and charts)
and :class:`~.user_directory.AdminUserDirectoryView` (the list), so a tile's
number and the list it opens are always the same set of accounts:

* :func:`readers` — every account, minus the team's own (the ``ADMIN_EMAILS``
  super admins and anyone holding an ``AdminGrant``) unless the caller asks
  for them with ``?team=1``. Without this the founder's and the team's test
  sign-ups inflate every count.
* :func:`filter_segment` — the directory's filter chips: a status (the tiles'
  own definitions), language, sign-in method, sign-up prompt and country.
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db.models import Count, Exists, OuterRef, Q, QuerySet
from django.db.models.functions import Lower
from django.utils import timezone

#: The directory's status filters. Each mirrors a tile or funnel step on the
#: Users page, so tapping a tile opens exactly the accounts it counted.
STATUSES = (
    "dormant",
    "activated",
    "returning",
    "finished",
    "active_7d",
    "new_7d",
    "new_30d",
)


def team_emails() -> set[str]:
    """Lower-cased addresses of everyone who runs the site: the super-admin
    allowlist plus every grantee."""
    from accounts.models import AdminGrant

    grants = AdminGrant.objects.values_list(Lower("email"), flat=True).distinct()
    return {e.lower() for e in settings.ADMIN_EMAILS} | set(grants)


def wants_team(request) -> bool:
    """``?team=1`` counts the team's own accounts too (off by default).

    Only for a caller who may see readers' emails (a super admin or a
    ``users:approve`` grantee): for anyone else the difference between the two
    lists would name who holds admin grants, which only super admins see."""
    from accounts.permissions import reveals_pii

    return request.query_params.get("team", "") in ("1", "true", "yes") and reveals_pii(request)


def readers(*, include_team: bool = False) -> QuerySet:
    """Every account the Users page counts — see the module docstring."""
    from accounts.models import UserProfile

    qs = UserProfile.objects.all()
    if include_team:
        return qs
    team = team_emails()
    if not team:
        return qs
    return qs.alias(_email_lc=Lower("email")).exclude(_email_lc__in=team)


def _with_reading(qs: QuerySet) -> QuerySet:
    """Annotate the three reading facts the activation steps use (as in
    ``analytics._activation_counts``)."""
    from django.db.models import Subquery
    from django.db.models.functions import Coalesce

    from reading.models import ReadingDay, ReadingProgress

    progress = ReadingProgress.objects.filter(profile=OuterRef("pk"))
    days = (
        ReadingDay.objects.filter(profile=OuterRef("pk"))
        .values("profile")
        .annotate(n=Count("pk"))
        .values("n")
    )
    return qs.annotate(
        seg_has_progress=Exists(progress),
        seg_days=Coalesce(Subquery(days), 0),
        seg_has_finished=Exists(progress.filter(finished_at__isnull=False)),
    )


def filter_status(qs: QuerySet, status: str, now=None) -> QuerySet:
    """Narrow to one of :data:`STATUSES`; an unknown status is ignored."""
    now = now or timezone.now()
    if status in ("dormant", "activated", "returning", "finished"):
        qs = _with_reading(qs)
        cond = {
            "dormant": Q(seg_has_progress=False),
            "activated": Q(seg_has_progress=True),
            "returning": Q(seg_has_progress=True, seg_days__gte=2),
            "finished": Q(
                seg_has_progress=True, seg_days__gte=2, seg_has_finished=True
            ),
        }[status]
        return qs.filter(cond)
    if status == "active_7d":
        return qs.filter(last_seen_at__gte=now - timedelta(days=7))
    if status == "new_7d":
        return qs.filter(created_at__gte=now - timedelta(days=7))
    if status == "new_30d":
        return qs.filter(created_at__gte=now - timedelta(days=30))
    return qs


def filter_country(qs: QuerySet, code: str) -> QuerySet:
    """Accounts whose browser timezone maps to ``code`` (``unknown`` = blank or
    unmapped), using the same derivation as the By country breakdown."""
    from accounts.geo import COUNTRY_BY_TZ

    if code == "unknown":
        return qs.exclude(timezone__in=list(COUNTRY_BY_TZ))
    zones = [tz for tz, c in COUNTRY_BY_TZ.items() if c == code.upper()]
    return qs.filter(timezone__in=zones)


def filter_method(qs: QuerySet, method: str) -> QuerySet:
    """Accounts that have signed in with ``method`` (``unknown`` = none recorded).
    ``providers`` is a comma-joined sorted list, so match a whole item."""
    if method == "unknown":
        return qs.filter(providers="")
    return qs.filter(
        Q(providers=method)
        | Q(providers__startswith=f"{method},")
        | Q(providers__endswith=f",{method}")
        | Q(providers__contains=f",{method},")
    )


def filter_segment(qs: QuerySet, params) -> tuple[QuerySet, dict]:
    """Apply every directory filter present in ``params``. Returns the narrowed
    queryset and the filters actually applied (echoed back to the UI)."""
    applied: dict[str, str] = {}
    status = (params.get("status") or "").strip()
    if status in STATUSES:
        qs = filter_status(qs, status)
        applied["status"] = status
    lang = (params.get("lang") or "").strip()
    if lang:
        qs = qs.filter(locale=lang)
        applied["lang"] = lang
    method = (params.get("method") or "").strip()
    if method:
        qs = filter_method(qs, method)
        applied["method"] = method
    source = (params.get("source") or "").strip()
    if source:
        qs = qs.filter(signup_variant="" if source == "unknown" else source)
        applied["source"] = source
    country = (params.get("country") or "").strip()
    if country:
        qs = filter_country(qs, country)
        applied["country"] = country
    return qs, applied
