"""Progress against the Language Content Targets (``library.content_targets``).

Two readers share one rule for what counts as *done*: the language page's
"Level N targets" panel (every item, with its state) and the Language health
scoreboard (one count per language, against its current level). An item is done when this language has a
**published** edition of it. For a biography that means a translated
``bio_html``, and for a topic shelf a translated title. A drafted but
unpublished edition is reported as such, but it is not done. A level's Bible
shelf counts the language's published Open Word Bible books.
"""

from __future__ import annotations

from collections import defaultdict

from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import requires

from ..content_targets import BIBLE_AUTHOR, KINDS, LEVELS, Level, level_by_number
from ..models import (
    Article,
    Author,
    AuthorTranslation,
    Book,
    Plan,
    Sermon,
    Topic,
    TopicTranslation,
)
from ..plan_seed import all_plan_sources
from .jobs import translation_blocked

# kind → (translation-job type, label), in ``KINDS`` order (the panel's order).
# A kind added to KINDS without an entry here fails at import, not silently.
_JOB_AND_LABEL = {
    "bios": ("bio", "Biographies"),
    "books": ("book", "Books"),
    "sermons": ("sermon", "Sermons"),
    "plans": ("plan", "Reading plans"),
    "articles": ("article", "Articles"),
}
KIND_META = {kind: _JOB_AND_LABEL[kind] for kind in KINDS}

_WORK_MODELS = {"books": Book, "sermons": Sermon, "articles": Article, "plans": Plan}


def _editions(level: Level, codes: list[str]) -> dict[str, dict[str, dict[str, dict]]]:
    """kind → code → slug → {published} for every edition of a level
    item in ``codes``. One query per kind, whatever the number of languages."""
    out: dict[str, dict[str, dict[str, dict]]] = {
        k: defaultdict(dict) for k in KIND_META
    }
    for kind, model in _WORK_MODELS.items():
        rows = model.objects.filter(
            slug__in=level.slugs(kind), language__in=codes
        ).values("language", "slug", "is_published")
        for r in rows:
            out[kind][r["language"]][r["slug"]] = {"published": r["is_published"]}
    bios = (
        AuthorTranslation.objects.filter(
            author__slug__in=level.slugs("bios"), language__in=codes
        )
        .exclude(bio_html="")
        .values("language", "author__slug")
    )
    for r in bios:
        out["bios"][r["language"]][r["author__slug"]] = {"published": True}
    return out


def _topic_counts(codes: list[str]) -> tuple[int, dict[str, int]]:
    """(published shelves, code → shelves with a title in that language)."""
    topics = Topic.objects.filter(is_published=True)
    counts: dict[str, int] = defaultdict(int)
    for code in (
        TopicTranslation.objects.filter(topic__in=topics, language__in=codes)
        .exclude(title="")
        .values_list("language", flat=True)
    ):
        counts[code] += 1
    return topics.count(), counts


def _bible_counts(codes: list[str]) -> tuple[int, dict[str, int]]:
    """(OWB books in English, code → published OWB books in that language)."""
    rows = Book.objects.filter(author__slug=BIBLE_AUTHOR)
    total = rows.filter(language="en", is_published=True).count()
    counts: dict[str, int] = defaultdict(int)
    for code in rows.filter(language__in=codes, is_published=True).values_list(
        "language", flat=True
    ):
        counts[code] += 1
    return total, counts


def level_summary(level: Level, codes: list[str]) -> dict[str, dict]:
    """code → {number, name, done, total} across every kind plus topics and
    the Bible shelf, for the scoreboard."""
    editions = _editions(level, codes)
    n_topics, topics = _topic_counts(codes) if level.all_topics else (0, {})
    n_bible, bible = _bible_counts(codes) if level.bible else (0, {})
    total = sum(len(level.slugs(k)) for k in KIND_META) + n_topics + n_bible
    out = {}
    for code in codes:
        done = (
            sum(
                sum(1 for e in editions[k][code].values() if e["published"])
                for k in KIND_META
            )
            + topics.get(code, 0)
            + bible.get(code, 0)
        )
        out[code] = {
            "number": level.number,
            "name": level.name,
            "done": done,
            "total": total,
        }
    return out


def current_levels(codes: list[str]) -> dict[str, dict]:
    """code → the summary of the first level that language hasn't finished
    (the last level once it has finished them all)."""
    out: dict[str, dict] = {}
    pending = list(codes)
    for level in LEVELS:
        if not pending:
            break
        summary = level_summary(level, pending)
        out.update(summary)
        pending = [c for c in pending if summary[c]["done"] >= summary[c]["total"]]
    return out


def _titles(level: Level) -> dict[str, dict[str, tuple[str, str]]]:
    """kind → slug → (title, author) from the English editions."""
    out: dict[str, dict[str, tuple[str, str]]] = {}
    for kind in ("books", "sermons"):
        rows = _WORK_MODELS[kind].objects.filter(
            language="en", slug__in=level.slugs(kind)
        )
        out[kind] = {
            r["slug"]: (r["title"], r["author__name"] or "")
            for r in rows.values("slug", "title", "author__name")
        }
    # Articles, plans and authors carry no byline worth showing here.
    for kind, qs, field in (
        ("articles", Article.objects.filter(language="en"), "h1"),
        ("plans", Plan.objects.filter(language="en"), "title"),
        ("bios", Author.objects.all(), "name"),
    ):
        rows = qs.filter(slug__in=level.slugs(kind)).values_list("slug", field)
        out[kind] = {slug: (title, "") for slug, title in rows}
    return out


@requires(AdminCapability.REPORTING, verb=AdminVerb.VIEW)
class AdminLanguageTargetsView(APIView):
    """``GET /api/admin/languages/<code>/targets/[?level=N]``: this language
    against one level of the content targets (by default its current level),
    every item with its state. A missing plan also names the source books and
    articles it is waiting on, since a plan can't be built here until they
    exist."""

    def get(self, request, code):
        code = code.lower()
        asked = request.query_params.get("level")
        if asked:
            level = level_by_number(int(asked)) if asked.isdigit() else None
            if level is None:
                return Response({"detail": f"No level {asked}."}, status=404)
        else:
            level = level_by_number(current_levels([code])[code]["number"])
        editions = _editions(level, [code])
        titles = _titles(level)
        needs = all_plan_sources()
        # A Bible-reading plan's sources are OWB books: shelved, not level items.
        owb = Book.objects.filter(author__slug=BIBLE_AUTHOR, language__in=["en", code])
        owb_slugs = set(owb.filter(language="en").values_list("slug", flat=True))
        owb_have = set(
            owb.filter(language=code, is_published=True).values_list("slug", flat=True)
        )
        kinds = []
        for kind, (job_type, label) in KIND_META.items():
            have = editions[kind][code]
            # Plans are one flat list; every other kind is grouped.
            groups = (("", level.plans),) if kind == "plans" else getattr(level, kind)
            out_groups = []
            for group_label, slugs in groups:
                items = []
                for slug in slugs:
                    edition = have.get(slug)
                    title, author = titles[kind].get(slug, (slug, ""))
                    item = {
                        "slug": slug,
                        "title": title,
                        "author": author,
                        "done": bool(edition and edition["published"]),
                        "drafted": bool(edition and not edition["published"]),
                        "blocked": translation_blocked(job_type, slug),
                    }
                    if kind == "plans" and not item["done"]:
                        need_books, need_articles = needs.get(slug, ([], []))
                        missing_owb = [
                            s
                            for s in need_books
                            if s in owb_slugs and s not in owb_have
                        ]
                        item["waiting_on"] = (
                            [
                                s
                                for s in need_books
                                if s not in owb_slugs
                                and not editions["books"][code]
                                .get(s, {})
                                .get("published")
                            ]
                            + (["the Open Word Bible"] if missing_owb else [])
                            + [
                                s
                                for s in need_articles
                                if not editions["articles"][code]
                                .get(s, {})
                                .get("published")
                            ]
                        )
                    items.append(item)
                out_groups.append({"label": group_label, "items": items})
            flat = [i for g in out_groups for i in g["items"]]
            kinds.append(
                {
                    "key": kind,
                    "job_type": job_type,
                    "label": label,
                    "target": len(flat),
                    "done": sum(i["done"] for i in flat),
                    "groups": out_groups,
                }
            )
        n_topics, topics = _topic_counts([code])
        n_bible, bible = _bible_counts([code]) if level.bible else (0, {})
        return Response(
            {
                "language": code,
                "level": {"number": level.number, "name": level.name},
                "levels": [{"number": lv.number, "name": lv.name} for lv in LEVELS],
                "kinds": kinds,
                "topics": {"target": n_topics, "done": topics[code]}
                if level.all_topics
                else None,
                "bible": {"target": n_bible, "done": bible.get(code, 0)}
                if level.bible
                else None,
            }
        )
