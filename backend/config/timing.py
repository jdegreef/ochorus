"""Time every admin API request, so "the admin is slow" names an endpoint.

Each ``/api/admin/`` response carries a ``Server-Timing`` header (total time
and database time, with the query count), which the browser's network panel
shows per request. A request over :data:`SLOW_MS` also logs one line:

    [admin-timing] 1840 ms (db 1610 ms, 212 queries)  GET /api/admin/coverage/

And each endpoint's running totals — calls, average, worst, slow calls — are
kept in the on-disk "admin" cache, which the System status page reads
(:func:`summary`). The totals live on the instance's disk, so a deploy starts
them afresh: they describe this release.

The read-modify-write of the totals is not locked: two requests finishing in
the same instant can lose one call's numbers. That is a rounding error on a
"which page is slow" table, and cheaper than a lock on every admin request.
"""

from __future__ import annotations

import logging
import time

from django.core.cache import caches
from django.db import connection
from django.utils import timezone

logger = logging.getLogger("ochorus.admin_timing")

PREFIX = "/api/admin/"
#: A request at least this slow is logged and counted as slow.
SLOW_MS = 1000
#: The cache entry holding every endpoint's totals.
KEY = "admin-timings"
#: Keep the totals well past any deploy gap; a deploy empties the disk anyway.
KEEP = 30 * 24 * 3600


class _QueryClock:
    """``connection.execute_wrapper`` that counts and times this thread's queries
    (a Django connection belongs to one thread, so a concurrent request's
    queries never land here)."""

    def __init__(self):
        self.count = 0
        self.seconds = 0.0

    def __call__(self, execute, sql, params, many, context):
        started = time.perf_counter()
        try:
            return execute(sql, params, many, context)
        finally:
            self.count += 1
            self.seconds += time.perf_counter() - started


class AdminTimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith(PREFIX):
            return self.get_response(request)
        clock = _QueryClock()
        started = time.perf_counter()
        with connection.execute_wrapper(clock):
            response = self.get_response(request)
        total_ms = (time.perf_counter() - started) * 1000
        db_ms = clock.seconds * 1000
        response["Server-Timing"] = (
            f'app;dur={total_ms:.0f}, db;dur={db_ms:.0f};desc="{clock.count} queries"'
        )
        if total_ms >= SLOW_MS:
            logger.warning(
                "[admin-timing] %.0f ms (db %.0f ms, %d queries)  %s %s",
                total_ms,
                db_ms,
                clock.count,
                request.method,
                request.get_full_path(),
            )
        try:
            record(_endpoint(request), total_ms, clock.count)
        except Exception:  # the totals are a nicety; never fail the request on them
            logger.exception("[admin-timing] could not record")
        return response


def _endpoint(request) -> str:
    """The URL pattern, not the URL: ``GET api/admin/languages/<str:code>/``,
    so one language's page and another's add up to one row."""
    match = getattr(request, "resolver_match", None)
    route = match.route if match and match.route else request.path
    return f"{request.method} /{route.lstrip('/')}"


def record(endpoint: str, total_ms: float, queries: int) -> None:
    cache = caches["admin"]
    totals = cache.get(KEY) or {}
    row = totals.get(endpoint) or {
        "calls": 0,
        "total_ms": 0.0,
        "max_ms": 0.0,
        "slow": 0,
        "queries": 0,
    }
    row["calls"] += 1
    row["total_ms"] += total_ms
    row["max_ms"] = max(row["max_ms"], total_ms)
    row["queries"] += queries
    if total_ms >= SLOW_MS:
        row["slow"] += 1
    row["last_at"] = timezone.now().isoformat()
    totals[endpoint] = row
    cache.set(KEY, totals, KEEP)


def summary(limit: int = 15) -> list[dict]:
    """The slowest endpoints on average, for the System status page."""
    totals = caches["admin"].get(KEY) or {}
    rows = [
        {
            "endpoint": endpoint,
            "calls": row["calls"],
            "avg_ms": round(row["total_ms"] / row["calls"]),
            "max_ms": round(row["max_ms"]),
            "slow": row["slow"],
            "avg_queries": round(row["queries"] / row["calls"]),
            "last_at": row.get("last_at"),
        }
        for endpoint, row in totals.items()
        if row.get("calls")
    ]
    rows.sort(key=lambda r: r["avg_ms"], reverse=True)
    return rows[:limit]
