"""Admin dashboard API — the library's inventory, one list per kind of content.

Before this, a book's admin page could only be reached from a dashboard row or
a language's drill-down, a sermon's from a search, and authors, plans, topics,
articles, quotes and series had no admin page at all. ``GET
/api/admin/catalog/<kind>/`` lists one kind with search, filters, sorting and
pagination, so each gets a browsable admin shelf (``routes/content/<kind>``).

Read-only, and a reporting view like the stats it sits beside — the same gate
as the book and sermon admin pages it links to (``reporting:view``).

Every kind is one :class:`Kind` in :data:`KINDS`: its queryset, the fields the
search box matches, the filters and sorts it offers, and how a row is drawn.
Adding a content type to the admin is adding an entry there and a column list
in ``frontend/src/lib/adminCatalog.ts``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from typing import Any

from django.db.models import (
    Count,
    F,
    IntegerField,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Sum,
)
from django.db.models.functions import Coalesce
from django.http import Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AdminCapability, AdminVerb
from accounts.permissions import requires

from ..corrections import RETIRED_BOOKS
from ..models import (
    Article,
    Author,
    AuthorTranslation,
    Book,
    Chapter,
    Plan,
    PlanDay,
    Quote,
    Series,
    SeriesTranslation,
    Sermon,
    Topic,
    TopicArticle,
    TopicBook,
    TopicSermon,
    TopicTranslation,
)

PAGE_SIZE = 50
#: A hard stop for ``page_size`` — a list, not an export.
MAX_PAGE_SIZE = 200
#: How much of a quote's text a row carries; the full text is on its page.
QUOTE_EXCERPT = 240

#: Fewer readers than this and a finish rate is noise (one reader, one finish:
#: "100%"), so the row shows none and sorts last.
MIN_READERS_FOR_RATE = 5

_PUBLISHED = {
    "published": Q(is_published=True),
    "unpublished": Q(is_published=False),
}
#: A retired duplicate is unpublished for good, not a to-do: it is its own pill,
#: so "Unpublished" counts what the dashboard and the worklist count.
_RETIRED = Q(slug__in=list(RETIRED_BOOKS))
_BOOK_STATUSES = {
    "published": Q(is_published=True),
    "unpublished": Q(is_published=False) & ~_RETIRED,
    "retired": Q(is_published=False) & _RETIRED,
}
#: Sorts over the reading figures. They live in the reading app, keyed by slug
#: (no FK to join), so the rows are ordered in Python.
_READING_SORTS = ("readers", "finish_rate", "hearts")


@dataclass(frozen=True)
class Kind:
    """One listable kind of content."""

    #: The rows to filter and count — no aggregate annotations, so the facet
    #: counts' GROUP BY is only the facet.
    queryset: Callable[[], QuerySet]
    #: What a listed page needs on top: joins and per-row counts. Applied to
    #: the one page of rows, and what the sorts may order by.
    decorate: Callable[[QuerySet], QuerySet]
    row: Callable[[Any], dict]
    #: Fields the search box matches (``icontains``, OR-ed).
    search: tuple[str, ...]
    #: sort key → ``order_by`` fields; the first entry is the default.
    sorts: dict[str, tuple[str, ...]]
    #: status key → filter; offered as the status pills, with counts.
    statuses: dict[str, Q] = field(default_factory=dict)
    #: The (possibly annotated) field holding a row's language, when it has one.
    language: str | None = None
    #: Whether the kind carries ``source_type`` (public domain / AI).
    has_source: bool = False
    #: The reading app's (work kind, favorite kind) for this kind, when its rows
    #: carry reader figures.
    reading: tuple[str, str] | None = None
    #: Whether ``?group=work`` lists one row per slug instead of per edition.
    groups: bool = False


def _iso(dt) -> str | None:
    return dt.isoformat() if dt else None


def _author(a: Author) -> dict:
    return {"slug": a.slug, "name": a.name}


def _per_row(model, fk: str, agg) -> Coalesce:
    """``agg`` over the ``model`` rows pointing at the outer row through ``fk``,
    as a correlated subquery (0 when there are none).

    Not ``Count("relation")`` on the outer queryset: two of those join both
    relations at once and count their product — an author with 50 book rows and
    500 sermons is 25,000 rows before ``distinct`` sorts it out."""
    sub = (
        model.objects.filter(**{fk: OuterRef("pk")})
        .order_by()
        .values(fk)
        .annotate(v=agg)
        .values("v")
    )
    return Coalesce(Subquery(sub, output_field=IntegerField()), 0)


def _rate(readers: int, finishers: int) -> int | None:
    if readers < MIN_READERS_FOR_RATE:
        return None
    return round(100 * finishers / readers)


class _Reading:
    """Readers, finishers and hearts per work, as the Engagement page counts
    them: a reader is one progress row, a finisher one with ``finished_at``.
    Signed-in readers only; a heart belongs to the work, not to an edition."""

    def __init__(self, spec: Kind, slugs=None):
        from reading.models import Favorite, ReadingProgress

        work_kind, fav_kind = spec.reading
        progress = ReadingProgress.objects.filter(kind=work_kind)
        hearts = Favorite.objects.filter(kind=fav_kind)
        if slugs is not None:
            progress = progress.filter(book_slug__in=slugs)
            hearts = hearts.filter(slug__in=slugs)
        self._read = {
            (r["book_slug"], r["language"]): (r["n"], r["done"])
            for r in progress.order_by()
            .values("book_slug", "language")
            .annotate(
                n=Count("pk"), done=Count("pk", filter=Q(finished_at__isnull=False))
            )
        }
        self._hearts = {
            r["slug"]: r["n"]
            for r in hearts.order_by().values("slug").annotate(n=Count("pk"))
        }

    def readers(self, slug: str, language: str) -> int:
        return self._read.get((slug, language), (0, 0))[0]

    def of(self, slug: str, languages) -> dict:
        """The figures for ``slug`` over these of its editions."""
        pairs = [self._read.get((slug, code), (0, 0)) for code in languages]
        readers = sum(n for n, _ in pairs)
        return {
            "readers": readers,
            "finish_rate": _rate(readers, sum(done for _, done in pairs)),
            "hearts": self._hearts.get(slug, 0),
        }


def _in_order(items: list, value: Callable, descending: bool) -> list:
    """``items`` by ``value``, ties kept as they came and no-value rows last
    whichever way it runs."""
    known = [i for i in items if value(i) is not None]
    return sorted(known, key=value, reverse=descending) + [
        i for i in items if value(i) is None
    ]


# -- the kinds ---------------------------------------------------------------------


def _books(qs: QuerySet) -> QuerySet:
    return qs.select_related("author", "series").annotate(
        num_chapters=_per_row(Chapter, "book", Count("pk")),
        words=_per_row(Chapter, "book", Sum("word_count")),
    )


def _book_row(b: Book) -> dict:
    return {
        "slug": b.slug,
        "language": b.language,
        "title": b.title,
        "author": _author(b.author),
        "series": b.series.title if b.series_id else "",
        "source_type": b.source_type,
        "is_published": b.is_published,
        "chapters": b.num_chapters,
        "words": b.words,
        "has_cover": bool(b.cover_url),
        "has_pdf": bool(b.pdf_url),
        "created_at": _iso(b.created_at),
        "updated_at": _iso(b.updated_at),
    }


def _sermons(qs: QuerySet) -> QuerySet:
    return qs.select_related("author")


def _sermon_row(s: Sermon) -> dict:
    return {
        "slug": s.slug,
        "language": s.language,
        "title": s.title,
        "author": _author(s.author),
        "scripture_ref": s.scripture_ref,
        "source_type": s.source_type,
        "is_published": s.is_published,
        "words": s.word_count,
        "questions": len(s.study_questions or []),
        "created_at": _iso(s.created_at),
        "updated_at": _iso(s.updated_at),
    }


def _authors(qs: QuerySet) -> QuerySet:
    return qs.annotate(
        num_books=_per_row(Book, "author", Count("slug", distinct=True)),
        num_sermons=_per_row(Sermon, "author", Count("slug", distinct=True)),
        num_translations=_per_row(AuthorTranslation, "author", Count("pk")),
    )


def _author_row(a: Author) -> dict:
    return {
        "slug": a.slug,
        "title": a.name,
        "years": (
            f"{a.birth_year or '?'}–{a.death_year or '?'}"
            if a.birth_year or a.death_year
            else ""
        ),
        "is_imprint": a.is_imprint,
        "has_bio": bool(a.bio_html),
        "has_summary": bool(a.bio),
        "has_photo": bool(a.photo_url),
        "books": a.num_books,
        "sermons": a.num_sermons,
        "translations": a.num_translations,
        "created_at": _iso(a.created_at),
    }


def _plans(qs: QuerySet) -> QuerySet:
    return qs.annotate(num_days=_per_row(PlanDay, "plan", Count("pk")))


def _plan_row(p: Plan) -> dict:
    return {
        "slug": p.slug,
        "language": p.language,
        "title": p.title,
        "is_published": p.is_published,
        "days": p.num_days,
        "created_at": _iso(p.created_at),
        "updated_at": _iso(p.updated_at),
    }


def _topics(qs: QuerySet) -> QuerySet:
    return qs.annotate(
        num_books=_per_row(TopicBook, "topic", Count("pk")),
        num_sermons=_per_row(TopicSermon, "topic", Count("pk")),
        num_articles=_per_row(TopicArticle, "topic", Count("pk")),
        num_translations=_per_row(TopicTranslation, "topic", Count("pk")),
    )


def _topic_row(t: Topic) -> dict:
    return {
        "slug": t.slug,
        "title": t.title,
        "is_published": t.is_published,
        "books": t.num_books,
        "sermons": t.num_sermons,
        "articles": t.num_articles,
        "translations": t.num_translations,
        "created_at": _iso(t.created_at),
    }


def _articles(qs: QuerySet) -> QuerySet:
    return qs


def _article_row(a: Article) -> dict:
    return {
        "slug": a.slug,
        "language": a.language,
        "title": a.h1,
        "source_type": a.source_type,
        "is_published": a.is_published,
        "words": a.word_count,
        "created_at": _iso(a.created_at),
        "updated_at": _iso(a.updated_at),
    }


def _quotes(qs: QuerySet) -> QuerySet:
    return qs.select_related("author", "chapter__book", "sermon")


def _quote_row(q: Quote) -> dict:
    if q.chapter_id:
        source = {
            "kind": "book",
            "slug": q.chapter.book.slug,
            "title": q.chapter.book.title,
        }
    elif q.sermon_id:
        source = {"kind": "sermon", "slug": q.sermon.slug, "title": q.sermon.title}
    else:
        source = None
    text = (
        q.text
        if len(q.text) <= QUOTE_EXCERPT
        else q.text[: QUOTE_EXCERPT - 1].rstrip() + "…"
    )
    return {
        "slug": q.slug,
        "language": q.lang or "",
        "title": text,
        "author": _author(q.author),
        "source": source,
        "reviewed": q.reviewed,
        "created_at": _iso(q.created_at),
    }


def _series(qs: QuerySet) -> QuerySet:
    return qs.annotate(
        num_books=_per_row(Book, "series", Count("slug", distinct=True)),
        num_translations=_per_row(SeriesTranslation, "series", Count("pk")),
    )


def _series_row(s: Series) -> dict:
    return {
        "slug": s.slug,
        "title": s.title,
        "audience": s.audience,
        "books": s.num_books,
        "planned": s.planned_count,
        "translations": s.num_translations,
        "created_at": _iso(s.created_at),
        "updated_at": _iso(s.updated_at),
    }


KINDS: dict[str, Kind] = {
    "books": Kind(
        Book.objects.all,
        _books,
        _book_row,
        search=("title", "slug", "author__name", "series__title"),
        sorts={
            "title": ("title", "language"),
            "newest": ("-created_at", "slug"),
            "updated": ("-updated_at", "slug"),
            "words": ("-words", "slug"),
            "author": ("author__name", "title"),
            "chapters": ("-num_chapters", "slug"),
        },
        statuses=_BOOK_STATUSES,
        language="language",
        has_source=True,
        reading=("book", "book"),
        groups=True,
    ),
    "sermons": Kind(
        Sermon.objects.all,
        _sermons,
        _sermon_row,
        search=("title", "slug", "author__name", "scripture_ref"),
        sorts={
            "title": ("title", "language"),
            "newest": ("-created_at", "slug"),
            "updated": ("-updated_at", "slug"),
            "words": ("-word_count", "slug"),
            "author": ("author__name", "title"),
        },
        statuses=_PUBLISHED,
        language="language",
        has_source=True,
        reading=("sermon", "sermon"),
    ),
    "authors": Kind(
        Author.objects.all,
        _authors,
        _author_row,
        search=("name", "slug", "tagline"),
        sorts={
            "title": ("name",),
            "works": ("-num_books", "-num_sermons", "name"),
            "newest": ("-created_at", "name"),
            "sermons": ("-num_sermons", "name"),
            "translations": ("-num_translations", "name"),
        },
        statuses={
            # Imprints are bylines, not people: they never get a bio, so they
            # stay out of the "missing" lists (as on the dashboard's to-do).
            # The LONG biography (``bio_html``, the write-biography deliverable)
            # — not the dashboard's "without a bio", which is the short summary.
            "no_long_bio": Q(bio_html="", is_imprint=False),
            "no_photo": Q(photo_url="", is_imprint=False),
            "imprint": Q(is_imprint=True),
        },
    ),
    "plans": Kind(
        Plan.objects.all,
        _plans,
        _plan_row,
        search=("title", "slug"),
        sorts={
            "title": ("title", "language"),
            "newest": ("-created_at", "slug"),
            "days": ("-num_days", "slug"),
        },
        statuses=_PUBLISHED,
        language="language",
    ),
    "topics": Kind(
        Topic.objects.all,
        _topics,
        _topic_row,
        search=("title", "slug"),
        sorts={
            "title": ("title",),
            "works": ("-num_books", "-num_sermons", "title"),
            "newest": ("-created_at", "slug"),
            "sermons": ("-num_sermons", "title"),
            "articles": ("-num_articles", "title"),
            "translations": ("-num_translations", "title"),
        },
        statuses=_PUBLISHED,
    ),
    "articles": Kind(
        Article.objects.all,
        _articles,
        _article_row,
        search=("h1", "slug", "meta_title"),
        sorts={
            "title": ("h1", "language"),
            "newest": ("-created_at", "slug"),
            "updated": ("-updated_at", "slug"),
            "words": ("-word_count", "slug"),
        },
        statuses=_PUBLISHED,
        language="language",
        has_source=True,
    ),
    "quotes": Kind(
        lambda: Quote.objects.annotate(
            lang=Coalesce("chapter__book__language", "sermon__language")
        ),
        _quotes,
        _quote_row,
        search=("text", "author__name", "chapter__book__title", "sermon__title"),
        sorts={
            "newest": ("-created_at", "slug"),
            "author": ("author__name", "slug"),
        },
        statuses={"reviewed": Q(reviewed=True), "unreviewed": Q(reviewed=False)},
        language="lang",
    ),
    "series": Kind(
        Series.objects.all,
        _series,
        _series_row,
        search=("title", "slug", "tagline"),
        sorts={
            "title": ("title",),
            "books": ("-num_books", "title"),
            "newest": ("-created_at", "slug"),
            "planned": ("-planned_count", "title"),
            "translations": ("-num_translations", "title"),
        },
    ),
}


@cache
def _derived(kind: str) -> frozenset[str]:
    """The fields a kind's ``decorate`` adds — what ordering by needs it."""
    spec = KINDS[kind]
    plain = spec.queryset()
    return frozenset(spec.decorate(plain).query.annotations) - set(
        plain.query.annotations
    )


def _flip(order: tuple[str, ...]) -> tuple[str, ...]:
    """The same ``order_by`` the other way round."""
    return tuple(f[1:] if f.startswith("-") else f"-{f}" for f in order)


#: Sort fields that can be empty. Postgres puts NULLs first when descending, which
#: would lead the list with the rows that have nothing to show.
_NULLABLE = frozenset({"planned_count"})


def _nulls_last(order: tuple[str, ...]) -> list:
    """``order`` with its nullable fields' empty rows last, whichever way it runs."""
    return [
        f
        if (name := f.lstrip("-")) not in _NULLABLE
        else F(name).desc(nulls_last=True)
        if f.startswith("-")
        else F(name).asc(nulls_last=True)
        for f in order
    ]


def _works(
    spec: Kind, qs: QuerySet, language: str, sort: str, flip: bool
) -> list[dict]:
    """The filtered editions folded into one entry per slug, in order.

    Each work is drawn from ONE of its editions: the filtered language's, else
    the English one, else the first. Only the editions that match the filters
    count towards it, so what a row says is what the filters asked for."""
    works: dict[str, dict] = {}
    for pk, slug, code, title, author, created, updated in qs.order_by(
        "title", "language", "pk"
    ).values_list(
        "pk", "slug", "language", "title", "author__name", "created_at", "updated_at"
    ):
        w = works.setdefault(
            slug,
            {
                "slug": slug,
                "pk": pk,
                "title": title,
                "author": author,
                "editions": [],
                "created_at": created,
                "updated_at": updated,
            },
        )
        if code == (language or "en"):
            w.update(pk=pk, title=title, author=author)
        w["editions"].append(code)
        w["created_at"] = max(w["created_at"], created)
        w["updated_at"] = max(w["updated_at"], updated)
    out = sorted(works.values(), key=lambda w: (w["title"].casefold(), w["slug"]))

    descending = True
    if sort in _READING_SORTS:
        reading = _Reading(spec)
        figures = {w["slug"]: reading.of(w["slug"], w["editions"])[sort] for w in out}
        value = lambda w: figures[w["slug"]]  # noqa: E731
    elif sort in ("words", "chapters"):
        name = {"words": "words", "chapters": "num_chapters"}[sort]
        rows = spec.decorate(spec.queryset().filter(pk__in=[w["pk"] for w in out]))
        by_pk = dict(rows.values_list("pk", name))
        value = lambda w: by_pk[w["pk"]]  # noqa: E731
    elif sort == "editions":
        value = lambda w: len(w["editions"])  # noqa: E731
    elif sort in ("newest", "updated"):
        name = {"newest": "created_at", "updated": "updated_at"}[sort]
        value = lambda w: w[name]  # noqa: E731
    else:
        name = "author" if sort == "author" else "title"
        value = lambda w: w[name].casefold()  # noqa: E731
        descending = False
    return _in_order(out, value, descending != flip)


def _int(raw, default: int, lo: int, hi: int) -> int:
    try:
        return max(lo, min(hi, int(raw)))
    except (TypeError, ValueError):
        return default


@requires(AdminCapability.REPORTING, verb=AdminVerb.VIEW)
class AdminCatalogView(APIView):
    """One kind's inventory: ``?q=&language=&status=&source=&sort=&dir=&page=``.

    ``dir`` is ``asc`` or ``desc``; without it each sort runs its own usual way
    (names A to Z, numbers and dates largest first). ``group=work`` lists one
    row per work, with its editions, for the kinds that fold (books).

    Answers the page's rows plus the counts its filter controls show — per
    language and per status, each counted with the OTHER filters applied, so a
    pill's number is what clicking it would list.
    """

    def get(self, request, kind: str):
        spec = KINDS.get(kind)
        if spec is None:
            raise Http404(f"no such list: {kind}")
        params = request.query_params

        grouped = spec.groups and params.get("group") == "work"
        qs = spec.queryset()
        q = (params.get("q") or "").strip()
        if q:
            match = Q()
            for f in spec.search:
                match |= Q(**{f"{f}__icontains": q})
            qs = qs.filter(match)
            if grouped:
                # Each edition has its own title, so an English one finds only the
                # English edition: search for the WORK, then keep all its editions.
                qs = spec.queryset().filter(slug__in=qs.order_by().values("slug"))

        source = (params.get("source") or "").strip() if spec.has_source else ""
        if source:
            qs = qs.filter(source_type=source)

        language = (params.get("language") or "").strip() if spec.language else ""
        status_key = (params.get("status") or "").strip()
        status_q = spec.statuses.get(status_key)

        # Facets: languages counted under the status filter, statuses under the
        # language filter — never under their own.
        languages = []
        if spec.language:
            by_lang = qs.filter(status_q) if status_q is not None else qs
            languages = [
                {"code": r[spec.language], "count": r["n"]}
                for r in by_lang.order_by()
                .values(spec.language)
                .annotate(n=Count("pk"))
                .order_by("-n", spec.language)
                if r[spec.language]
            ]
            if language:
                qs = qs.filter(**{spec.language: language})
        # The total and every status pill's count in one query: each re-runs the
        # whole filter (a quote search is a LIKE over every quote's text).
        counts = qs.aggregate(
            # The pills count editions in either view, as the dashboard does; the
            # grouped view's total is works, beside how many editions they hold.
            total=(
                Count("slug", distinct=True, filter=status_q)
                if grouped
                else Count("pk", filter=status_q)
            ),
            editions=Count("pk", filter=status_q),
            **{
                f"status_{key}": Count("pk", filter=cond)
                for key, cond in spec.statuses.items()
            },
        )
        statuses = {key: counts[f"status_{key}"] for key in spec.statuses}
        if status_q is not None:
            qs = qs.filter(status_q)

        sorts = list(spec.sorts)
        if spec.reading:
            sorts += _READING_SORTS
        if grouped:
            sorts.append("editions")
        sort = params.get("sort") if params.get("sort") in sorts else sorts[0]
        # Which way the sort runs by itself: names up, numbers and dates down.
        natural = (
            "desc" if sort not in spec.sorts or spec.sorts[sort][0][0] == "-" else "asc"
        )
        direction = (
            params.get("dir") if params.get("dir") in ("asc", "desc") else natural
        )
        flip = direction != natural
        total = counts["total"]
        page_size = _int(params.get("page_size"), PAGE_SIZE, 1, MAX_PAGE_SIZE)
        pages = max(1, -(-total // page_size))
        page = _int(params.get("page"), 1, 1, pages)
        start = (page - 1) * page_size
        # Pick the page first, then decorate only its rows: the per-row counts
        # are subqueries, and computing them for every row just to keep fifty
        # cost ~2 s on the books list. A sort BY one of them has to compute it
        # for every row to order them, so only that case orders the decorated set.
        works: list[dict] = []
        if grouped:
            works = _works(spec, qs, language, sort, flip)[start : start + page_size]
            pks = [w["pk"] for w in works]
        elif sort in _READING_SORTS:
            reading = _Reading(spec)
            editions = list(
                qs.order_by("title", "language", "pk").values_list(
                    "pk", "slug", "language"
                )
            )
            figures = {
                pk: reading.of(slug, [code])[sort] for pk, slug, code in editions
            }
            ranked = _in_order([pk for pk, *_ in editions], figures.get, not flip)
            pks = ranked[start : start + page_size]
        else:
            order = _flip(spec.sorts[sort]) if flip else spec.sorts[sort]
            derived = _derived(kind)
            ordered = (
                spec.decorate(qs)
                if any(f.lstrip("-") in derived for f in order)
                else qs
            )
            pks = list(
                # ``pk`` last: LIMIT/OFFSET needs a total order, and plan translations
                # tie on (days, slug) — without it a row can repeat or vanish across pages.
                ordered.order_by(*_nulls_last(order), "pk").values_list(
                    "pk", flat=True
                )[start : start + page_size]
            )
        by_pk = {r.pk: r for r in spec.decorate(spec.queryset().filter(pk__in=pks))}
        rows = [spec.row(by_pk[pk]) for pk in pks]
        if spec.reading:
            reading = _Reading(spec, {r["slug"] for r in rows})
            for r in rows:
                r.update(reading.of(r["slug"], [r["language"]]))
        if grouped:
            self._fold(rows, works, reading, qs)

        return Response(
            {
                "kind": kind,
                "total": total,
                "editions": counts["editions"] if grouped else None,
                "page": page,
                "pages": pages,
                "page_size": page_size,
                "sort": sort,
                "dir": direction,
                "sorts": sorts,
                "results": rows,
                "facets": {
                    "languages": languages,
                    "statuses": statuses,
                    "sources": (
                        [c for c, _ in Book.SourceType.choices]
                        if spec.has_source
                        else []
                    ),
                },
            }
        )

    @staticmethod
    def _fold(
        rows: list[dict], works: list[dict], reading: _Reading, qs: QuerySet
    ) -> None:
        """Turn each row (one edition's) into its work's: the reader figures
        over every matching edition, the newest dates, and the editions."""
        live = {
            (slug, code): published
            for slug, code, published in qs.filter(
                slug__in=[w["slug"] for w in works]
            ).values_list("slug", "language", "is_published")
        }
        for row, work in zip(rows, works, strict=True):
            slug = work["slug"]
            row.update(reading.of(slug, work["editions"]))
            row["created_at"] = _iso(work["created_at"])
            row["updated_at"] = _iso(work["updated_at"])
            row["editions"] = sorted(
                (
                    {
                        "language": code,
                        "is_published": live[(slug, code)],
                        "readers": reading.readers(slug, code),
                    }
                    for code in work["editions"]
                ),
                key=lambda e: (-e["readers"], e["language"]),
            )
