"""Who a book is for, and whether it is a story — what "More like this" matches on.

The book page's "More like this" (and its "Read next" pick, the first of it)
ranks by shared topics and author. Neither says what KIND of book a work is:
the house imprints byline a theology book (*Coram Deo*), a children's fantasy
series (*The Lamplighters of Gloamhaven*) and a teen devotional alike, so a
grown-up's teaching book was offered a nine-year-old's adventure as its next
read. A suggestion must first be the same kind of book; topics and author only
rank within that.

Two facts, both language-agnostic like the slug (a translation is the same
book for the same reader):

* **Audience** — ``young_readers`` / ``teens`` / ``adults``: the series' own
  audience, else a curated reading age (``book_ages.BOOK_AGES``, all young
  readers), else a retold edition's suffix (``<base>-children`` /
  ``<base>-teens``), else ``adults`` — with ``BOOK_AUDIENCE`` below settling
  the few the rules get wrong.
* **Genre** — ``scripture`` (the Bible's own books, ``SCRIPTURE_SERIES``),
  ``fiction`` (novels, fantasy, allegory, epic — curated, because nothing in
  the row says it) or ``nonfiction`` (everything else: teaching, devotion,
  sermons, lives). A Bible book shares topic shelves with the classics on it,
  but "more like this" under Genesis is more of the Bible, and under a
  teaching book it is more teaching.

Add a new story here when it is imported, or it will be offered beside
theology. ``tests_related_kinds`` holds every slug to a real book.
"""

from __future__ import annotations

from .book_ages import BOOK_AGES

YOUNG_READERS = "young_readers"
TEENS = "teens"
ADULTS = "adults"
FICTION = "fiction"
NONFICTION = "nonfiction"
SCRIPTURE = "scripture"

#: The young-reader edition suffixes (``serializers.AUDIENCE_EDITION_SUFFIX``,
#: spelled again here so this module imports nothing from the serializers).
_EDITION_SUFFIX_AUDIENCE = (("-children", YOUNG_READERS), ("-teens", TEENS))

#: Books whose audience the rules below would get wrong: a young-reader book
#: outside any series with no curated age or edition suffix, or a grown-up's
#: book whose own title happens to end in an edition suffix.
BOOK_AUDIENCE: dict[str, str] = {
    "the-big-story": TEENS,  # "the whole Bible for teens", readers 13 to 17
    "come-ye-children": ADULTS,  # Spurgeon to parents and teachers, not a retelling
}

#: The series that holds the Bible's books.
SCRIPTURE_SERIES = "the-bible"

#: Series whose every volume is a story.
FICTION_SERIES: frozenset[str] = frozenset({"the-lamplighters-of-gloamhaven"})

#: Stories outside such a series.
FICTION_BOOKS: frozenset[str] = frozenset(
    {
        # Bunyan's allegories and their retellings.
        "pilgrims-progress",
        "pilgrims-progress-teens",
        "pilgrims-progress-children",
        "pilgrims-progress-words-of-one-syllable",
        "the-holy-war",
        # George MacDonald's fantasies.
        "phantastes",
        "the-princess-and-the-goblin",
        "at-the-back-of-the-north-wind",
        # Epic poem.
        "paradise-lost",
    }
)


def _series(book):
    return getattr(book, "series", None)


def book_audience(book) -> str:
    """``young_readers``, ``teens`` or ``adults`` — see the module note."""
    series = _series(book)
    if series is not None and series.audience:
        return series.audience
    if book.slug in BOOK_AUDIENCE:
        return BOOK_AUDIENCE[book.slug]
    if book.slug in BOOK_AGES:
        return YOUNG_READERS
    for suffix, audience in _EDITION_SUFFIX_AUDIENCE:
        if book.slug.endswith(suffix):
            return audience
    return ADULTS


def book_genre(book) -> str:
    """``scripture``, ``fiction`` or ``nonfiction`` — see the module note."""
    series = _series(book)
    if series is not None and series.slug == SCRIPTURE_SERIES:
        return SCRIPTURE
    if book.slug in FICTION_BOOKS or (
        series is not None and series.slug in FICTION_SERIES
    ):
        return FICTION
    return NONFICTION


def book_kind(book) -> tuple[str, str]:
    """``(audience, genre)``: two books are alike only when these agree."""
    return book_audience(book), book_genre(book)
