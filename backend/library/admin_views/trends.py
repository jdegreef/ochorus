"""Admin dashboard API — how things are moving: the reader pulse, and each
language's progress toward its current level of the content targets.

The stats beside it (``content.AdminStatsView``) are what the library *is*;
this is what it is *doing*. Its numbers move with time, not with content, so
they get a short time-based memo rather than the stats' content-revision one.

Everything here is a summary of something a fuller page already shows — the
Engagement page's pulse, the Language health page's level pill and trend —
computed with those pages' own helpers so a number on the dashboard is the
number you find when you click through.
"""

from __future__ import annotations

from datetime import timedelta

from django.core.cache import caches
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import requires

from ..admin_cache import ALIAS
from ..engagement_trends import distinct_readers, latest_day, window
from ..models import Language, SearchQueryLog
from ..views import _language_entry
from ..weeks import start_of, week_starts
from .health import health_history
from .targets import current_levels

#: Weekly points per sparkline — the Engagement page's own span.
WEEKS = 8
#: How long one computation is reused. Reader numbers move by the minute but
#: nobody reads a dashboard to the minute; Refresh (``?refresh=1``) recomputes.
CACHE_SECONDS = 300
_CACHE_KEY = "admin-trends"
#: Every pulse number's four windows: name → (days long, days back it ends).
_WINDOWS = {"d7": (7, 0), "d7_prev": (7, 7), "d30": (30, 0), "d30_prev": (30, 30)}


def _counted(qs, field: str, now, starts, *, total=None) -> dict:
    """``qs`` counted (or ``total`` summed) in each pulse window and each
    charted week, in ONE aggregate — bucketed in the database rather than
    pulling every row of eight weeks into Python."""
    agg = (
        (lambda f: Sum(total, filter=f)) if total else (lambda f: Count("pk", filter=f))
    )
    spans = {
        name: (now - timedelta(days=days + back), now - timedelta(days=back))
        for name, (days, back) in _WINDOWS.items()
    }
    edges = [start_of(s) for s in starts] + [now + timedelta(days=1)]
    for n in range(len(starts)):
        spans[f"w{n}"] = (edges[n], edges[n + 1])
    out = qs.aggregate(
        **{
            name: agg(Q(**{f"{field}__gte": a, f"{field}__lt": b}))
            for name, (a, b) in spans.items()
        }
    )
    out = {k: v or 0 for k, v in out.items()}
    return {
        **{name: out[name] for name in _WINDOWS},
        "weekly": [out[f"w{n}"] for n in range(len(starts))],
    }


def _pulse(now) -> dict:
    """Readers, sign-ups, reading time and searches that found nothing: each
    as the last 7 and 30 days beside the 7 and 30 before, plus a weekly line."""
    from accounts.models import UserProfile
    from reading.models import ReadingSession

    starts = week_starts(now, WEEKS)

    # Readers come from the reading-day log, on its own day windows (the
    # Engagement page's rule: a reader is someone who read that day) — the four
    # pulse windows and the eight weeks in one query.
    ends = [s + timedelta(days=6) for s in starts]
    ends[-1] = max(ends[-1], latest_day(now))
    readers = distinct_readers(
        {name: window(now, days, back) for name, (days, back) in _WINDOWS.items()}
        | {f"w{n}": (s, e) for n, (s, e) in enumerate(zip(starts, ends, strict=True))}
    )
    return {
        "readers": {
            **{name: readers[name] for name in _WINDOWS},
            "weekly": [readers[f"w{n}"] for n in range(WEEKS)],
        },
        "signups": _counted(UserProfile.objects.all(), "created_at", now, starts),
        "reading_seconds": _counted(
            ReadingSession.objects.filter(seconds__gt=0),
            "last_seen_at",
            now,
            starts,
            total="seconds",
        ),
        "zero_searches": _counted(
            SearchQueryLog.objects.filter(result_count=0), "created_at", now, starts
        ),
        "weeks": [s.isoformat() for s in starts],
    }


def _languages(today) -> list[dict]:
    """Every target language's progress on its current level and its health line — the
    Language health page's own snapshots (``health_history``), read and never
    written: a dashboard load must not stamp a score of its own."""
    languages = [lang for lang in Language.objects.all() if not lang.is_source]
    codes = [lang.code for lang in languages]
    if not codes:
        return []
    level = current_levels(codes)
    history = health_history(today)
    out = [
        {
            "code": lang.code,
            "name": _language_entry(lang.code)["name"],
            "is_live": lang.status == Language.Status.LIVE,
            "level": level[lang.code],
            "health": history.get(lang.code, []),
        }
        for lang in languages
    ]
    # The lowest level, then the furthest from its target, first: that is
    # where the work is.
    out.sort(
        key=lambda r: (
            r["level"]["number"],
            r["level"]["done"] / (r["level"]["total"] or 1),
            r["code"],
        )
    )
    return out


@requires(AdminCapability.REPORTING, verb=AdminVerb.VIEW)
class AdminTrendsView(APIView):
    """``GET /api/admin/trends/`` — the reader pulse and language progress."""

    def get(self, request):
        cache = caches[ALIAS]
        refresh = request.query_params.get("refresh") in ("1", "true", "yes")
        data = None if refresh else cache.get(_CACHE_KEY)
        if data is None:
            now = timezone.now()
            data = {
                "pulse": _pulse(now),
                "languages": _languages(timezone.localdate()),
                "computed_at": now.isoformat(),
            }
            cache.set(_CACHE_KEY, data, CACHE_SECONDS)
        return Response(data)
