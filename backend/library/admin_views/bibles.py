"""Admin dashboard API — the Bible each language quotes, and its re-quote backlog.

One page answers "which Bible does each language quote, and what still quotes
the old one?" — a question that used to take a grep through the translation
notes and a read of CLAUDE.md. The backlog is `library.bible_backlog`'s
estimate from the notes; a re-quote is filed as a GitHub issue labelled
``requote-job`` for a worker session (see the translation-worker skill).
"""

from __future__ import annotations

import re

import requests
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import may_queue_translations, requires

from .. import bible_backlog
from ..admin_cache import forget, read_through
from ..audit import AdminAudited
from ..models import AdminAction, Author, Book, Language, Sermon
from .jobs import GITHUB_API, get_all, github_headers

REQUOTE_LABEL = "requote-job"
_CACHE_KEY = "admin:requote-jobs"
_TITLE_RE = re.compile(
    r"^\[requote\] (book|sermon|bio):([a-z0-9-]+) -> ([a-z-]{2,10})$"
)


def requote_title(type_: str, slug: str, language: str) -> str:
    return f"[requote] {type_}:{slug} -> {language}"


def _open_requotes() -> dict[tuple[str, str, str], str]:
    """Open re-quote issues: {(type, slug, language): url}. Empty when GitHub
    isn't configured or can't be reached — the page still shows the backlog."""
    if not settings.GITHUB_TRANSLATION_TOKEN:
        return {}

    def fetch():
        out = {}
        for issue in get_all("/issues", {"state": "open", "labels": REQUOTE_LABEL}):
            m = _TITLE_RE.match(issue.get("title", ""))
            if m and "pull_request" not in issue:
                out["|".join(m.groups())] = issue.get("html_url", "")
        return out

    try:
        got = read_through(_CACHE_KEY, fetch, fresh_seconds=120).value
    except requests.RequestException:
        return {}
    return {tuple(k.split("|")): v for k, v in got.items()}


def _titles(language: str, rows) -> dict[tuple[str, str], str]:
    slugs = {
        t: [r["slug"] for r in rows if r["type"] == t] for t in bible_backlog.KINDS
    }
    out = {}
    for b in Book.objects.filter(language=language, slug__in=slugs["book"]).values(
        "slug", "title"
    ):
        out[("book", b["slug"])] = b["title"]
    for s in Sermon.objects.filter(language=language, slug__in=slugs["sermon"]).values(
        "slug", "title"
    ):
        out[("sermon", s["slug"])] = s["title"]
    for a in Author.objects.filter(slug__in=slugs["bio"]).values("slug", "name"):
        out[("bio", a["slug"])] = a["name"]
    return out


@requires(AdminCapability.TRANSLATE, verb=AdminVerb.VIEW)
class AdminBiblesView(APIView):
    """Every language's Bible, and for an OWB language the works still on the
    old one. ``?language=`` returns that language's backlog rows in full."""

    def get(self, request):
        detail = (request.query_params.get("language") or "").strip().lower()
        queued = _open_requotes()
        langs = []
        for lang in Language.objects.filter(is_source=False).order_by(
            "sort_order", "code"
        ):
            owb = bible_backlog.quotes_owb(lang.code, lang.bible_code)
            rows = bible_backlog.backlog(lang.code) if owb else ()
            entry = {
                "code": lang.code,
                "name": lang.name,
                "status": lang.status,
                "bible_code": lang.bible_code,
                "bible_label": lang.bible_label,
                "bible_licence": lang.bible_licence,
                "owb": owb,
                # Decided OWB, but the language's settings still name another Bible.
                "settings_lag": owb and not bible_backlog.is_owb(lang.bible_code),
                "backlog": len(rows),
                "queued": sum(1 for k in queued if k[2] == lang.code),
            }
            if lang.code == detail:
                titles = _titles(lang.code, rows)
                entry["items"] = [
                    {
                        **r,
                        "title": titles.get((r["type"], r["slug"]), r["slug"]),
                        "job_url": queued.get((r["type"], r["slug"], lang.code), ""),
                    }
                    for r in rows
                ]
            langs.append(entry)
        return Response(
            {
                "languages": langs,
                "can_queue": may_queue_translations(request),
                "github": bool(settings.GITHUB_TRANSLATION_TOKEN),
            }
        )


@requires(AdminCapability.TRANSLATE, verb=AdminVerb.APPROVE)
class AdminRequoteJobView(AdminAudited, APIView):
    """File a re-quote job: POST ``{"type", "slug", "language"}``.

    Only for a work the backlog lists (so a typo can't file a job), and once per
    work while one is open."""

    audit_action = AdminAction.Action.TRANSLATION_JOB

    def audit_entry(self, request, response):
        d = response.data
        return f"{d['type']}:{d['slug']}:{d['language']}", {
            "requote": True,
            "created": d.get("created", False),
            "issue": d.get("url", ""),
        }

    def post(self, request):
        type_ = str(request.data.get("type", "")).strip().lower()
        slug = str(request.data.get("slug", "")).strip().lower()
        language = str(request.data.get("language", "")).strip().lower()
        lang = Language.objects.filter(code=language).first()
        if lang is None or not bible_backlog.quotes_owb(lang.code, lang.bible_code):
            return Response(
                {"detail": "language must be one that quotes the Open Word Bible."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        row = next(
            (
                r
                for r in bible_backlog.backlog(language)
                if (r["type"], r["slug"]) == (type_, slug)
            ),
            None,
        )
        if row is None:
            return Response(
                {"detail": "that work isn't in the re-quote backlog."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not settings.GITHUB_TRANSLATION_TOKEN:
            return Response(
                {
                    "detail": "The job queue isn't configured: set GITHUB_TRANSLATION_TOKEN."
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        existing = _open_requotes().get((type_, slug, language))
        base = {"type": type_, "slug": slug, "language": language}
        if existing:
            return Response({**base, "url": existing, "created": False})
        body = (
            f"Re-quote the {lang.name} {type_} `{slug}` to the **Open Word Bible** "
            f"(`owb-{language}`).\n\n"
            "```json\n"
            f'{{"type": "{type_}", "slug": "{slug}", "language": "{language}", '
            f'"bible": "owb-{language}"}}\n'
            "```\n\n"
            f"Its translation notes record {row['quotations']} quotation(s) from "
            f"{row['source'] or 'a Bible they do not name'}, and never OWB. Start from "
            f"`manage.py requote_inventory {type_} {slug} --language {language}` "
            "(see `.claude/skills/translation-worker`, “Re-quoting a shipped work”). "
            "If the inventory finds nothing to change, update the notes' source and close this."
        )
        try:
            r = requests.post(
                f"{GITHUB_API}/repos/{settings.GITHUB_TRANSLATION_REPO}/issues",
                headers=github_headers(),
                json={
                    "title": requote_title(type_, slug, language),
                    "body": body,
                    "labels": [REQUOTE_LABEL],
                },
                timeout=15,
            )
            r.raise_for_status()
        except requests.RequestException:
            return Response(
                {"detail": "couldn't reach GitHub to file the job. Try again shortly."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        forget(_CACHE_KEY)
        return Response(
            {**base, "url": r.json().get("html_url", ""), "created": True},
            status=status.HTTP_201_CREATED,
        )
