"""Admin dashboard API — the Jobs board: every open job, and where it is now.

The translation queue and the content-edit queue are GitHub issues (``jobs.py``,
``content_jobs.py``), and until this page their state was only visible one item
at a time — a "+N queued" overlay on the coverage matrix, a status chip on the
Activity log. This answers the operator's question in one read: what is open,
who has claimed what, which claims have gone quiet (``job_status.STALE_AFTER``),
which jobs already have a PR waiting on CI or a merge, and which issues were
left open after their translation shipped.

Read-only and cached exactly like the two queue endpoints it reuses (the same
``admin_cache`` keys), so opening it costs GitHub nothing the dashboard hasn't
already paid.
"""

from __future__ import annotations

import requests
from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import allowed_languages, requires

from .. import job_status
from ..admin_cache import read_through
from ..models import Article, Author, Book, Plan, Sermon, Topic


def _titles(keys) -> dict[tuple[str, str], str]:
    """The English title of each (type, slug), for the board's rows."""
    by_type: dict[str, set[str]] = {}
    for type_, slug, *_ in keys:
        by_type.setdefault(type_, set()).add(slug)
    out: dict[tuple[str, str], str] = {}
    for type_, model, field in (
        ("book", Book, "title"),
        ("sermon", Sermon, "title"),
        ("plan", Plan, "title"),
        ("article", Article, "h1"),
    ):
        if slugs := by_type.get(type_):
            for slug, title in model.objects.filter(slug__in=slugs, language="en").values_list(
                "slug", field
            ):
                out[(type_, slug)] = title
    if slugs := by_type.get("bio"):
        for slug, name in Author.objects.filter(slug__in=slugs).values_list("slug", "name"):
            out[("bio", slug)] = name
    if slugs := by_type.get("topic"):
        for slug, title in Topic.objects.filter(slug__in=slugs).values_list("slug", "title"):
            out[("topic", slug)] = title
    return out


def translation_rows(queue: job_status.Queue, now=None) -> list[dict]:
    """One row per open translation job, with its live status and PR."""
    keys = dict.fromkeys(queue.jobs)
    status_of = job_status.statuses(keys, lambda: queue, now=now)
    titles = _titles(queue.jobs)
    rows = []
    for key, job in queue.jobs.items():
        type_, slug, language = key
        rows.append(
            {
                "kind": "translation",
                "type": type_,
                "slug": slug,
                "language": language,
                "title": titles.get((type_, slug), slug),
                "number": job.get("number"),
                "url": job.get("url", ""),
                # queued / in_progress / stalled — or review / done when the
                # edition already shipped and the issue was left open.
                "status": status_of[key],
                "pr_url": queue.pr_for(key),
                "priority": job.get("priority", "normal"),
                "batch": job.get("batch", ""),
                "created_at": job.get("created_at", ""),
                "updated_at": job.get("updated_at", ""),
            }
        )
    return rows


def content_edit_rows() -> list[dict]:
    from .content_jobs import QUEUE_KEY, QUEUE_SECONDS, _list_open_jobs

    read = read_through(QUEUE_KEY, _list_open_jobs, fresh_seconds=QUEUE_SECONDS)
    titles = _titles(("book", j["slug"]) for j in read.value if j["entity"] == "book")
    return [
        {
            "kind": "content_edit",
            "type": job["kind"],
            "slug": job["slug"],
            "language": job["language"],
            "title": titles.get(("book", job["slug"]), job["slug"])
            + (f" · ch. {job['order']}" if job.get("order") is not None else ""),
            "number": job.get("number"),
            "url": job.get("url", ""),
            "status": job["state"],
            "pr_url": None,
            "priority": "normal",
            "batch": "",
            "created_at": job.get("created_at", ""),
            "updated_at": job.get("created_at", ""),
        }
        for job in read.value
    ]


@requires(AdminCapability.TRANSLATE, verb=AdminVerb.VIEW)
class AdminJobsBoardView(APIView):
    """GET every open translation and content-edit job with its live status."""

    def get(self, request):
        if not settings.GITHUB_TRANSLATION_TOKEN:
            return Response({"configured": False, "github": "off", "jobs": []})
        if request.query_params.get("refresh") in ("1", "true", "yes"):
            job_status.forget_queue()
        queue = job_status.open_jobs()
        jobs: list[dict] = []
        github = "ok"
        read_at = None
        if isinstance(queue, job_status.Queue):
            jobs.extend(translation_rows(queue))
            read_at = queue.read_at.isoformat()
            github = "stale" if queue.stale else "ok"
        else:
            github = "down"
        # A content-edit read that fails costs its rows, never the board.
        try:
            jobs.extend(content_edit_rows())
        except requests.RequestException:
            github = "down" if github == "down" else "partial"
        allowed = allowed_languages(request, AdminCapability.TRANSLATE, AdminVerb.VIEW)
        if allowed is not None:
            jobs = [j for j in jobs if j["language"] in allowed]
        jobs.sort(key=lambda j: j["created_at"] or "")
        counts: dict[str, int] = {}
        for j in jobs:
            counts[j["status"]] = counts.get(j["status"], 0) + 1
        return Response(
            {
                "configured": True,
                "github": github,
                "read_at": read_at,
                "stale_after_hours": int(job_status.STALE_AFTER.total_seconds() // 3600),
                "counts": counts,
                "jobs": jobs,
            }
        )
