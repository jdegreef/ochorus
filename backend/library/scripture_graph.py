"""The reverse scripture index — which passages in the library cite a verse.

Search has answered this since citations were indexed: type "Romans 8:28" and
you get the chapters that treat it. What it has never had is a URL. This module
is that same question given a public address, and it deliberately re-exposes
the SELECTOR search already uses rather than ranking afresh — one definition of
"which chapters cite this", used by both.

ENGLISH ONLY, and not as an oversight. `extract_citations` validates against
pythonbible's English book names, so "Juan 3:16" and "Yohana 3:16" parse as
nothing: measured over the fixture, Spanish yields 43 citations across 270
chapters, Swahili 6, Luganda 13 — all residual English strings, not coverage.
Publishing localized verse pages off that would advertise near-empty pages in
the very locales the multilingual moat depends on. Teaching the extractor
target-language book names is its own project; until then these pages are
English and say so by existing only there.

THE FLOOR IS THE POINT. A verse cited once yields a page with one excerpt,
which is a thin page, and thousands of them are the doorway pattern that gets a
domain classified rather than ranked. `qualifying_*` is the single place that
decides what deserves a URL — the API, the prerender entry generator and the
sitemap all read it, so the three can never disagree about which pages exist.
"""

from __future__ import annotations

import re
from functools import lru_cache

import pythonbible as bible
from django.db.models import Q

from .models import Chapter, ChapterCitation
from .scripture import reader_verse, reference_verse_ids

#: A page needs this many DISTINCT citing chapters to exist. Measured over the
#: English corpus (9,318 citations across 904 of 1,264 chapters): at 3+, 609
#: Bible chapters and 1,124 verses qualify; the verse count collapses to 384 at
#: 5+ while the chapter count barely moves (464). That asymmetry is the whole
#: argument for the two different floors below — a Bible-chapter page aggregates
#: many verses and stays substantial under a strict floor, a verse page does not.
CHAPTER_FLOOR = 3
VERSE_FLOOR = 5
# `link_url` sends a verse reference to its CHAPTER page, which must then exist.
assert VERSE_FLOOR >= CHAPTER_FLOOR

#: How many citing passages one page lists. Past this the page stops being a
#: reading list and becomes a wall; the rest stay reachable through search.
MAX_PASSAGES = 40


def book_slug(book: bible.Book) -> str:
    """``Book.ROMANS`` → ``"romans"``, ``1 Corinthians`` → ``"1-corinthians"``.

    The URL is the readable name, not the USFM code: people search "romans 8",
    never "ROM 8", and the slug is the one part of this page a reader sees
    before they click it. Verified collision-free across all 72 books.
    """
    return re.sub(r"[^a-z0-9]+", "-", book.title.lower()).strip("-")


@lru_cache(maxsize=1)
def _books_by_slug() -> dict[str, bible.Book]:
    return {book_slug(b): b for b in bible.Book}


def book_from_slug(slug: str) -> bible.Book | None:
    return _books_by_slug().get(slug.lower())


def verse_ids_for(book: bible.Book, chapter: int, verse: int | None) -> list[int]:
    """The ASV verse ids a page covers — one verse, or a whole Bible chapter.

    Empty when the reference doesn't exist (Romans 99, or an apocryphal book
    the bundled ASV doesn't carry), which is how the views tell a real page
    from an invented URL.
    """
    ref = bible.NormalizedReference(
        book=book,
        start_chapter=chapter,
        start_verse=verse or 1,
        end_chapter=chapter,
        end_verse=verse if verse is not None else _last_verse(book, chapter),
        end_book=book,
    )
    try:
        return list(bible.convert_reference_to_verse_ids(ref))
    except Exception:
        return []


def _last_verse(book: bible.Book, chapter: int) -> int:
    try:
        return bible.get_number_of_verses(book, chapter)
    except Exception:
        return 1


def verse_text(verse_id: int) -> str:
    """The page text for one verse id (``scripture.reader_verse``), or "" —
    bundled, so this needs no network. "" is how a page tells it has no text."""
    return reader_verse(verse_id)[0]


def reference_label(book: bible.Book, chapter: int, verse: int | None) -> str:
    return f"{book.title} {chapter}" + (f":{verse}" if verse is not None else "")


def citing_rows(verse_ids, chapters=None):
    """Citation rows overlapping ``verse_ids``, best row per chapter.

    THE SELECTOR, lifted out of ``search._scripture_chapter_hits`` so the page
    and the search result rank the same way — narrowest span first (the most
    specific treatment of the passage), then most-repeated. Both callers pass a
    pre-filtered chapter queryset rather than letting this widen the scope.

    The verse-id range filter is only a PREFILTER: a span brackets everything
    numerically between its ends, so rows are re-checked against the exact id
    set before ranking, the same contract search relies on.
    """
    if not verse_ids:
        return []
    target = frozenset(verse_ids)
    rows = ChapterCitation.objects.filter(
        start_verse_id__lte=max(target),
        end_verse_id__gte=min(target),
    )
    if chapters is not None:
        rows = rows.filter(chapter__in=chapters.values("pk"))
    rows = rows.values("chapter_id", "start_verse_id", "end_verse_id", "count", "ref_text")
    matches = [
        r
        for r in rows
        if not target.isdisjoint(range(r["start_verse_id"], r["end_verse_id"] + 1))
    ]
    best: dict[int, dict] = {}
    for r in sorted(
        matches, key=lambda r: (r["end_verse_id"] - r["start_verse_id"], -r["count"])
    ):
        best.setdefault(r["chapter_id"], r)
    return list(best.values())


def english_chapters():
    """The chapters these pages may cite — published, English, bodies deferred.

    ``defer`` is not incidental: dragging ``body_html`` and the tsvector through
    the join cost a measured 40 MB on a broad query and is part of what caused
    the 2026-08-14 OOM. The excerpt needs ``body_text`` and nothing else.
    """
    return Chapter.objects.filter(
        book__language="en", book__is_published=True
    ).defer("body_html", "search_vector")


#: A span wider than this counts toward its Bible CHAPTER but not toward each
#: verse inside it. "Matthew 5:1-7:29" is a real citation of the Sermon on the
#: Mount; letting it vote for all 111 verses individually would manufacture a
#: hundred verse pages out of one general reference. Mirrors the cap
#: ``scripture._MAX_VERSES`` already puts on a popover lookup.
VERSE_SPAN_CAP = 25

#: Guard against a pathological span (a mis-parse, or a citation crossing many
#: chapters) walking the whole Bible while we bucket it. Well above any real
#: citation; it bounds the loop, it does not shape the data.
_SPAN_GUARD = 400


def english_citation_rows():
    """The citation rows a page may be built from: English, published."""
    return ChapterCitation.objects.filter(
        chapter__book__language="en", chapter__book__is_published=True
    ).values_list("chapter_id", "start_verse_id", "end_verse_id")


def bucket(rows) -> tuple[dict[int, set[int]], dict[int, set[int]]]:
    """(verse id → citing chapter ids, BBBCCC → citing chapter ids).

    THE RULE THAT DECIDES WHAT EXISTS, in one place. `qualifying_pages` runs it
    over the whole corpus to build the page list, and `pages_for` runs it over a
    handful of rows to tell a chapter page which of its references may be
    linked. Two copies of this would drift, and the drift would be silent until
    a chapter page linked somewhere the page list never built — a 404 for the
    reader and a dead internal link for the crawler.

    Sets, not counters: the floor is about how many DISTINCT chapters treat a
    passage — one book returning to a verse ten times is one voice, and counting
    it ten times is how a single author's favourite text would manufacture a
    page nobody else cites.
    """
    by_verse: dict[int, set[int]] = {}
    by_chapter: dict[int, set[int]] = {}
    for cid, start, end in rows:
        end = min(end, start + _SPAN_GUARD)
        if end - start < VERSE_SPAN_CAP:
            for vid in range(start, end + 1):
                by_verse.setdefault(vid, set()).add(cid)
        for vid in range(start, end + 1):
            by_chapter.setdefault(vid // 1000, set()).add(cid)
    return by_verse, by_chapter


def _tally() -> tuple[dict[int, set[int]], dict[int, set[int]]]:
    """`bucket` over the whole English corpus — the page list's input."""
    return bucket(english_citation_rows().iterator(chunk_size=2000))


def _page(bcv: int, verse: bool) -> dict | None:
    """A verse id (or BBBCCC key) as the page identity, or None if unreal."""
    book = bible.Book(bcv // 1000000 if verse else bcv // 1000)
    chapter = (bcv // 1000) % 1000 if verse else bcv % 1000
    number = bcv % 1000 if verse else None
    if not chapter:
        return None
    return {
        "book": book_slug(book),
        "book_title": book.title,
        "book_order": book.value,
        "chapter": chapter,
        "verse": number,
    }


def qualifying_pages() -> list[dict]:
    """Every scripture page that has earned a URL, in canonical Bible order.

    THE ONE LIST. The detail views answer only for a page named here, the
    prerender entry generator builds from it, and the sitemap section lists it —
    so a page cannot be advertised without being built, or built without being
    reachable. Three places computing "does this qualify" independently is
    exactly how a sitemap ends up promising pages that render `noindex`.
    """
    by_verse, by_chapter = _tally()
    found: list[tuple[dict, set[int]]] = []
    for key, cids in by_chapter.items():
        if len(cids) < CHAPTER_FLOOR:
            continue
        page = _page(key, verse=False)
        if page is None:
            continue
        # A chapter page's verse text comes from the bundled Bibles; a book they
        # don't carry (the apocrypha) can be cited but cannot be rendered.
        if not verse_text(key * 1000 + 1):
            continue
        found.append((page, cids))
    for vid, cids in by_verse.items():
        if len(cids) < VERSE_FLOOR:
            continue
        page = _page(vid, verse=True)
        if page is None or not verse_text(vid):
            continue
        found.append((page, cids))
    # `updated_at` — the sitemap's <lastmod>: the newest edit among the books
    # whose chapters the page quotes. A page is its citing passages, so that is
    # when it last changed in substance; a new citation of an unedited book is
    # missed, which understates (the safe direction, as for topic shelves).
    # One query for every citing chapter, never one per page.
    stamps = dict(
        Chapter.objects.filter(id__in=set().union(*(c for _, c in found))).values_list(
            "id", "book__updated_at"
        )
    )
    pages = [
        {
            **page,
            "citing_count": len(cids),
            "updated_at": max((stamps[c] for c in cids if c in stamps), default=None),
        }
        for page, cids in found
    ]
    pages.sort(key=lambda p: (p["book_order"], p["chapter"], p["verse"] or 0))
    return pages


def current_pages() -> list[dict]:
    """``qualifying_pages()``, computed once per content revision.

    The list is a full-corpus tally, and every scripture chapter page needs it
    for prev/next. The citation index only changes on a deploy, and published
    state only through the admin, which bumps the revision — so the revision is
    the whole key. The default cache is a dummy under test (see settings).
    """
    from django.core.cache import cache

    from .models import ContentRevision

    # One key holding (revision, pages): a new revision overwrites the old list
    # rather than leaving it resident beside the new one.
    revision = ContentRevision.current()
    cached = cache.get("scripture-pages")
    if cached is not None and cached[0] == revision:
        return cached[1]
    pages = qualifying_pages()
    cache.set("scripture-pages", (revision, pages), timeout=None)
    return pages


def chapter_neighbours(book: str, chapter: int) -> tuple[dict | None, dict | None]:
    """The chapter pages before and after this one, in canonical Bible order —
    adjacent QUALIFYING pages, not chapter ± 1, which may never have been built."""
    chapters = [p for p in current_pages() if p["verse"] is None]
    i = next(
        (n for n, p in enumerate(chapters) if p["book"] == book and p["chapter"] == chapter),
        None,
    )
    if i is None:
        return None, None
    brief = lambda p: {"book": p["book"], "book_title": p["book_title"], "chapter": p["chapter"]}  # noqa: E731
    prev = brief(chapters[i - 1]) if i > 0 else None
    nxt = brief(chapters[i + 1]) if i + 1 < len(chapters) else None
    return prev, nxt


def pages_for(refs: list[str]) -> dict[str, dict | None]:
    """Which of ``refs`` have a scripture page, as ``{ref: page or None}``.

    What the chapter page's scripture chips need: a chip may link to a page only
    if that page was built, or it is a 404 for the reader and a dead internal
    link for the crawler. The answer uses `bucket` — the same rule
    `qualifying_pages` uses — so the two cannot disagree about what exists.

    ONE QUERY, not one per reference. The obvious implementation asks per
    reference, and at up to eight references across a build of 1,264 chapter
    pages that is ten thousand queries to render a row of chips. Instead every
    reference's Bible chapter becomes one range predicate, OR'd into a single
    filter: the rows come back together and are bucketed in memory.

    A reference resolves to its VERSE page when it names one verse that clears
    the verse floor, otherwise to its Bible-chapter page, otherwise to nothing —
    the same order of preference a reader would want, most specific first.
    """
    from django.db.models import Q

    parsed: dict[str, tuple] = {}
    keys: set[int] = set()
    for ref in refs:
        ids = sorted(reference_verse_ids(ref))
        if not ids:
            continue
        # The Bible chapter this reference sits in. A reference spanning two
        # chapters is keyed by its first — the page it most belongs to.
        key = ids[0] // 1000
        parsed[ref] = (ids, key)
        keys.add(key)
    if not keys:
        return {}

    span = Q()
    for key in keys:
        span |= Q(start_verse_id__lte=key * 1000 + 999, end_verse_id__gte=key * 1000)
    by_verse, by_chapter = bucket(english_citation_rows().filter(span))

    out: dict[str, dict | None] = {}
    for ref, (ids, key) in parsed.items():
        book = bible.Book(key // 1000)
        chapter = key % 1000
        verse = ids[0] % 1000 if len(ids) == 1 else None
        # The text rule `qualifying_pages` applies: a book the bundled Bibles
        # don't carry (the apocrypha) is cited but never built, so a link to it
        # is a 404 — Gregory's Ecclesiasticus 32 failed a prerender that way.
        verse_page = verse is not None and len(by_verse.get(ids[0], ())) >= VERSE_FLOOR
        if verse_page and verse_text(ids[0]):
            out[ref] = {"book": book_slug(book), "chapter": chapter, "verse": verse}
        elif len(by_chapter.get(key, ())) >= CHAPTER_FLOOR and verse_text(key * 1000 + 1):
            out[ref] = {"book": book_slug(book), "chapter": chapter, "verse": None}
        else:
            out[ref] = None
    return out

def scripture_links(candidates: list[str]) -> dict[str, str]:
    """Map each linkable reference candidate to its scripture-page URL.

    ``candidates`` are raw reference strings — the ``data-ref`` values
    ``scripture.reference_candidates`` collects from a body. Reuses
    :func:`pages_for` (the one floor-respecting resolver, one query) so an
    inline link is emitted only where the page was actually built, never a 404.
    Only the candidates that resolve appear in the result; the rest keep their
    popover-only anchor. The URL shape mirrors the chapter/book pages' chips:
    ``/scripture/<book>/<chapter>/`` with a trailing ``<verse>/`` for a verse
    page.
    """
    return {ref: link_url(page) for ref, page in pages_for(candidates).items() if page}


def link_url(page: dict) -> str:
    """Where a reference in running text links: the Bible-CHAPTER page, with the
    verse as an anchor (``/scripture/john/3/#v16``) when it names one.

    Verse pages are noindexed (``$lib/thinPages`` ``scriptureIndexable``: a verse
    and a handful of excerpts is too thin to rank), so a link from every chapter,
    sermon and article to one spent the site's most numerous internal links on
    pages Google is told to drop. The chapter page lists the same verse (its
    ``<li id="v16">``) among the rest of the chapter's citations, and is indexed.
    A verse page implies its chapter page: `bucket` counts every verse row into
    its chapter too, and ``VERSE_FLOOR`` >= ``CHAPTER_FLOOR``. The verse pages
    stay reachable from the chapter page's own verse list.
    """
    url = f"/scripture/{page['book']}/{page['chapter']}/"
    if page.get("verse"):
        url += f"#v{page['verse']}"
    return url


def page_url(page: dict) -> str:
    """A scripture page's URL: ``/scripture/<book>/<chapter>/`` with a trailing
    ``<verse>/`` for a verse page."""
    url = f"/scripture/{page['book']}/{page['chapter']}/"
    if page.get("verse"):
        url += f"{page['verse']}/"
    return url


#: The series whose books are the Bible itself, each at its canonical number
#: (``build_owb_book`` files them under it; the reader's ``$lib/bible``
#: BIBLE_SERIES).
BIBLE_SERIES = "the-bible"

#: A Bible book's reader chapter is titled with its Bible chapter ("Romans 8",
#: "Psalm 23"); the introduction and conclusion carry no number.
_TRAILING_NUMBER = re.compile(r"\s(\d+)$")


def bible_book_of(book) -> bible.Book | None:
    """The Bible book a library Book IS, or None for any other book.

    An English edition in ``the-bible`` series at a canonical number 1-66 —
    pythonbible numbers its books in the same canonical order, so the number
    is the whole key (the reader slugs differ: ``gospel-of-john`` is John).
    English only, as the scripture pages are.
    """
    pos = book.series_position
    series = book.series.slug if book.series_id else None
    if book.language != "en" or series != BIBLE_SERIES or not pos or not 1 <= pos <= 66:
        return None
    return bible.Book(pos)


def book_tally(book: bible.Book) -> tuple[dict[int, set[int]], dict[int, set[int]]]:
    """`bucket` over every citation row touching ``book`` — ONE QUERY.

    Every row overlapping the book's verse range, which is every row that can
    put a verse or chapter of it into `qualifying_pages`' tally — so the counts
    read off this are the full-corpus counts for this book, without the
    full-corpus tally on a reader's request path. The reader's chapter batch
    reads it once and derives both its chapter pages and each chapter's most
    quoted verses from it.
    """
    lo, hi = book.value * 1000000, book.value * 1000000 + 999999
    return bucket(english_citation_rows().filter(start_verse_id__lte=hi, end_verse_id__gte=lo))


def book_chapter_pages(book: bible.Book, tally=None) -> dict[int, int]:
    """{Bible chapter: citing count} for each chapter of ``book`` with a page.

    Bucketed by the rule ``qualifying_pages`` uses (`bucket`, the chapter
    floor, the text check), so it names exactly the chapter pages the list
    builds. ``tally`` is a `book_tally(book)` already in hand; without one this
    is that one query.
    """
    _, by_chapter = tally if tally is not None else book_tally(book)
    return {
        key % 1000: len(cids)
        for key, cids in by_chapter.items()
        if key // 1000 == book.value
        and key % 1000
        and len(cids) >= CHAPTER_FLOOR
        and verse_text(key * 1000 + 1)
    }


def bible_reader_chapters() -> dict[int, tuple[str, frozenset[int]]]:
    """{canonical number: (slug, Bible chapters it prints)} for the library's
    published English Bible books — once per content revision, not per tap.

    A Bible book is built as an introduction, one reader chapter per English
    Bible chapter, then a conclusion (``build_owb_book``): Bible chapter ``n``
    is reader chapter ``n + 1``, and its title says so. A chapter counts only
    when both agree, so a drifted layout drops the link rather than open the
    wrong chapter. The popover's "Read the whole chapter" and a topic's "In the
    Bible" row both link through it.
    """
    from django.core.cache import cache

    from .models import ContentRevision

    revision = ContentRevision.current()
    cached = cache.get("bible-reader-chapters")
    if cached is not None and cached[0] == revision:
        return cached[1]
    found: dict[int, tuple[str, set[int]]] = {}
    for position, slug, order, title in Chapter.objects.filter(
        book__series__slug=BIBLE_SERIES, book__language="en", book__is_published=True
    ).values_list("book__series_position", "book__slug", "order", "title"):
        m = _TRAILING_NUMBER.search(title or "")
        if position and m and int(m.group(1)) == order - 1:
            found.setdefault(position, (slug, set()))[1].add(order - 1)
    books = {pos: (slug, frozenset(chs)) for pos, (slug, chs) in found.items()}
    cache.set("bible-reader-chapters", (revision, books), timeout=None)
    return books


#: How many of a Bible chapter's verses its "Most quoted in the classics" row
#: lists. A handful: the row says where the library's attention falls in this
#: chapter, and the scripture pages carry the rest.
QUOTED_VERSES = 5


def quoted_verses(book: bible.Book, chapter: int, by_verse: dict[int, set[int]]) -> list[dict]:
    """The verses of Bible ``chapter`` the classics quote most — each one that
    has its own scripture page, most-quoted first, at most `QUOTED_VERSES`.

    ``by_verse`` is `book_tally(book)[0]`. The count is DISTINCT citing
    chapters, the graph's own measure (`bucket`: one chapter returning to a
    verse ten times is one voice), so it is the number the verse page itself
    publishes as ``citing_count``. A verse is listed only when that page was
    built — the verse floor and the text check `qualifying_pages` applies — so
    the row never links a 404; a verse quoted under the floor is left out
    rather than listed unlinked, because the row is a way onto those pages.
    Ties fall to verse order, so the row reads down the chapter.
    """
    key = book.value * 1000 + chapter
    found = [
        (len(cids), vid)
        for vid, cids in by_verse.items()
        if vid // 1000 == key
        and vid % 1000
        and len(cids) >= VERSE_FLOOR
        and verse_text(vid)
    ]
    found.sort(key=lambda f: (-f[0], f[1]))
    slug = book_slug(book)
    return [
        {
            "verse": vid % 1000,
            "reference": reference_label(book, chapter, vid % 1000),
            "count": count,
            "page": {"book": slug, "chapter": chapter, "verse": vid % 1000},
        }
        for count, vid in found[:QUOTED_VERSES]
    ]


def bible_chapter_number(chapter) -> int | None:
    """The Bible chapter a reader chapter of a Bible book IS, or None.

    A Bible book is built as an introduction, one reader chapter per English
    Bible chapter, then a conclusion (``build_owb_book``): reader chapter
    ``order`` is Bible chapter ``order - 1``, and its title says so. Both must
    agree — a drifted layout links nothing rather than the wrong chapter. None
    for the introduction and conclusion.
    """
    m = _TRAILING_NUMBER.search(chapter.title or "")
    n = int(m.group(1)) if m else None
    return n if n is not None and n == chapter.order - 1 else None


def classics_page(book: bible.Book, chapter, pages: dict[int, int]) -> dict | None:
    """The scripture page a reader chapter of a Bible book leads to.

    A Bible book is built as an introduction, one reader chapter per English
    Bible chapter, then a conclusion (``build_owb_book``): reader chapter
    ``order`` is Bible chapter ``order - 1``, and its title says so. Both must
    agree — a drifted layout falls back rather than link the wrong chapter.
    That chapter's page when it earned one; otherwise (and for the
    introduction and conclusion) the book's overview page, which exists when
    any of its chapters has one (``ScriptureBookView``'s own rule). None when
    neither was built: never a link the floor withheld. ``pages`` is
    ``book_chapter_pages(book)``.
    """
    if not pages:
        return None
    slug = book_slug(book)
    n = bible_chapter_number(chapter)
    if n is not None and n in pages:
        return {"book": slug, "book_title": book.title, "chapter": n, "citing_count": pages[n]}
    return {"book": slug, "book_title": book.title, "chapter": None, "citing_count": None}


#: How many of a BOOK's own chapters must treat a passage before the book page
#: lists it. Two, not the corpus's three: this is a different question. The
#: corpus floors ask "do enough independent voices treat this to deserve a
#: page"; this asks "does this book keep coming back here", and a work that
#: returns to Romans 8 in two of its chapters genuinely does. One chapter is
#: a mention, and mentions are what this section must not be full of.
BOOK_PASSAGE_FLOOR = 2

#: A row, not a list. Past eight the section stops saying "this is what the
#: book is about" and starts being an index — and the ranking below is only
#: trustworthy at the top, where the gaps between counts are real.
BOOK_PASSAGES = 8


def treated_passages(book_id: int) -> list[dict]:
    """The passages one book returns to most, each with its page if it has one.

    The book page's answer to "what scripture is this actually about" — derived
    from the text rather than declared, which is why no reprint of the same
    public-domain book can carry it.

    Ranked by how many of THIS book's chapters treat a passage, not by how often
    it is cited. Sets again, for the reason `bucket` uses them: a single chapter
    quoting Romans 8:28 nine times is one chapter making one argument, and
    counting the nine would let one insistent passage outrank a theme the book
    actually returns to. Total citations break ties, so the more-worked of two
    equally-spread passages leads.

    GRAIN. A passage is reported at Bible-chapter grain unless the book's
    treatment is concentrated on a single verse — every chapter that treats
    Matthew 11 treating 11:29 — in which case the verse is the truer label, and
    Murray on Humility is the case: a chapter-grain "Matthew 11" would blur what
    the book keeps quoting.

    The label is then taken FROM the resolved page whenever there is one, so it
    can never promise a grain the link does not deliver. The two rules answer
    different questions — this book's concentration, versus the corpus-wide
    floor — and they disagree often enough to matter: "Luke 14:11" is
    concentrated within Murray but sits under the verse floor across the
    corpus, so it links to, and is now labelled, Luke 14.

    LINKS. Whether a passage HAS a page is not this function's rule to invent —
    it asks `pages_for`, which runs `bucket` exactly as `qualifying_pages` does.
    A passage this book leans on may still have no page, because the floors are
    about the corpus and one book is not a corpus; it is listed unlinked rather
    than dropped, because it is true about the book either way, and a link to a
    page that was never built is a 404 for the reader and a dead link for the
    crawler.
    """
    # Materialised once: `bucket` consumes the iterable, and the tie-break needs
    # a second pass over the same rows. Two queries here would be two chances to
    # rank on data the buckets were not built from.
    rows = list(
        ChapterCitation.objects.filter(chapter__book_id=book_id).values_list(
            "chapter_id", "start_verse_id", "end_verse_id"
        )
    )
    by_verse, by_chapter = bucket(rows)
    if not by_chapter:
        return []

    # Total citations per Bible chapter, for the tie-break only.
    weight: dict[int, int] = {}
    for _cid, start, _end in rows:
        weight[start // 1000] = weight.get(start // 1000, 0) + 1

    ranked = sorted(
        (k for k, cids in by_chapter.items() if len(cids) >= BOOK_PASSAGE_FLOOR),
        key=lambda k: (-len(by_chapter[k]), -weight.get(k, 0), k),
    )[:BOOK_PASSAGES]

    labels: list[tuple[str, int, int | None, int]] = []
    for key in ranked:
        book = bible.Book(key // 1000)
        chapter = key % 1000
        if not chapter or not verse_text(key * 1000 + 1):
            continue
        # Concentrated on one verse? Only when that verse carries the chapter's
        # whole spread — a majority would promote a verse the book mentions
        # everywhere alongside a chapter it treats broadly.
        spread = by_chapter[key]
        verse = None
        for vid, cids in by_verse.items():
            if vid // 1000 == key and cids == spread and verse_text(vid):
                verse = vid % 1000
                break
        labels.append(
            (reference_label(book, chapter, verse), chapter, verse, len(spread))
        )

    pages = pages_for([label for label, _c, _v, _n in labels])
    out = []
    for label, _chapter, _verse, count in labels:
        page = pages.get(label)
        if page is not None:
            # Relabel from the page. `pages_for` may resolve a verse-grain
            # candidate down to its Bible chapter, and a chip reading
            # "Luke 14:11" that lands on Luke 14 has misdescribed itself.
            label = reference_label(
                book_from_slug(page["book"]), page["chapter"], page["verse"]
            )
        out.append({"reference": label, "chapters": count, "page": page})
    return out


#: How many distinct voices — citing chapters of the topic's books, plus its
#: sermons — must treat a Bible chapter before the topic page names it. The
#: corpus's own chapter floor (``CHAPTER_FLOOR``), for the same reason.
TOPIC_BIBLE_FLOOR = 3

#: ...and from how many different WORKS. Without it one long book that keeps
#: returning to its favourite chapter fills the row alone; a chapter the
#: TOPIC returns to is one at least two of its books or sermons treat.
TOPIC_BIBLE_WORKS = 2

#: A row, not a list — as ``BOOK_PASSAGES``.
TOPIC_BIBLE_CHAPTERS = 6


def _topic_bible_ranking(topic) -> list[dict]:
    """The Bible chapters a topic's own classics return to most, uncached.

    Voices are the topic's member works in English: each citing CHAPTER of a
    member book (``ChapterCitation``, bucketed by ``bucket`` — distinct
    chapters, never raw citation counts) and each member sermon, through its
    own text (``Sermon.scripture_ref``, as ``bible_sermons`` reads a sermon: a
    sermon on John 3 that quotes Genesis on the way is not a sermon on
    Genesis). The Bible's own books are never voices. Ranked by distinct
    voices, ties broken by total citations; only a chapter the library's Bible
    prints (``bible_reader_chapters``) is named, since the row links into it.
    """
    from .models import Sermon

    book_slugs = [e.book_slug for e in topic.entries.all()]
    sermon_slugs = [e.sermon_slug for e in topic.sermon_entries.all()]

    rows = list(
        ChapterCitation.objects.filter(
            chapter__book__slug__in=book_slugs,
            chapter__book__language="en",
            chapter__book__is_published=True,
        )
        .exclude(chapter__book__series__slug=BIBLE_SERIES)
        .values_list("chapter_id", "start_verse_id", "end_verse_id", "count", "chapter__book_id")
    )
    _, by_chapter = bucket((cid, start, end) for cid, start, end, _n, _b in rows)
    book_of_chapter = {cid: bid for cid, _s, _e, _n, bid in rows}
    voices: dict[int, set[tuple[str, int]]] = {
        key: {("c", cid) for cid in cids} for key, cids in by_chapter.items()
    }
    works: dict[int, set[tuple[str, int]]] = {
        key: {("b", book_of_chapter[cid]) for cid in cids} for key, cids in by_chapter.items()
    }
    weight: dict[int, int] = {}
    for _cid, start, _end, n, _bid in rows:
        weight[start // 1000] = weight.get(start // 1000, 0) + n

    for pk, ref in (
        Sermon.objects.filter(slug__in=sermon_slugs, language="en", is_published=True)
        .exclude(scripture_ref="")
        .values_list("pk", "scripture_ref")
    ):
        for key in {vid // 1000 for vid in reference_verse_ids(ref)}:
            voices.setdefault(key, set()).add(("s", pk))
            works.setdefault(key, set()).add(("s", pk))
            weight[key] = weight.get(key, 0) + 1

    printed = bible_reader_chapters()
    ranked = sorted(
        (
            key
            for key, who in voices.items()
            if len(who) >= TOPIC_BIBLE_FLOOR
            and len(works[key]) >= TOPIC_BIBLE_WORKS
            and key % 1000 in printed.get(key // 1000, (None, frozenset()))[1]
        ),
        key=lambda k: (-len(voices[k]), -weight.get(k, 0), k),
    )[:TOPIC_BIBLE_CHAPTERS]
    if not ranked:
        return []

    # The reader chapters themselves, for their titles ("Psalm 23", the
    # reader's own label) and one-line summaries — one query for the row.
    wanted = Q()
    for key in ranked:
        wanted |= Q(book__slug=printed[key // 1000][0], order=key % 1000 + 1)
    found = {
        (slug, order): (title, summary)
        for slug, order, title, summary in Chapter.objects.filter(
            wanted, book__language="en", book__is_published=True
        ).values_list("book__slug", "order", "title", "summary")
    }
    out = []
    for key in ranked:
        slug, order = printed[key // 1000][0], key % 1000 + 1
        title, summary = found.get((slug, order), ("", ""))
        out.append(
            {
                "reference": title
                or reference_label(bible.Book(key // 1000), key % 1000, None),
                "slug": slug,
                "order": order,
                "summary": summary,
                "count": len(voices[key]),
            }
        )
    return out


def topic_bible_chapters(topic) -> list[dict]:
    """``_topic_bible_ranking(topic)``, once per content revision.

    The topic detail payload asks on every (uncached) request; the citation
    index and the shelves only change on a deploy or an admin edit, both of
    which bump the revision, so the revision is the whole key — the pattern
    ``current_pages`` and ``bible_reader_chapters`` use. English only: the
    library's Bible and the citation index both are (see the module note).
    """
    from django.core.cache import cache

    from .models import ContentRevision

    key = f"topic-bible-chapters:{topic.pk}"
    revision = ContentRevision.current()
    cached = cache.get(key)
    if cached is not None and cached[0] == revision:
        return cached[1]
    found = _topic_bible_ranking(topic)
    cache.set(key, (revision, found), timeout=None)
    return found
