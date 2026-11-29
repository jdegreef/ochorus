"""What a cover DRAWS, for any payload that shows one small.

Every cover file is now a ground — a painting or a plate — and the title is set
over it by the frontend's ``BookCover`` (see ``$lib/coverArt.isPlateCover``).
A payload that sent only ``cover_url`` left its thumbnail a bare ground: the
plan and topic fans and the search rows drew flat colour blocks for every
plate-covered book. These are the fields ``BookCover`` reads (its
``CoverFace`` type) — nothing about the card, so a tile stays small.

The author must be loaded with the book (``select_related("author")``); every
caller's queryset already joins it.
"""

import json
from functools import cache
from pathlib import Path

from .search_aliases import cover_name

#: A painting's average colour by its url, written by
#: ``scripts/build_cover_assets.py``: the placeholder a cover shows while its
#: pixels load, so a shelf fills in the painting's own colour, not grey.
TONES_FILE = Path(__file__).parent / "data" / "cover_tones" / "tones.json"


@cache
def _tones() -> dict[str, str]:
    return json.loads(TONES_FILE.read_text()) if TONES_FILE.is_file() else {}


def cover_tone(cover_url: str | None) -> str:
    """The painting's average colour, or "" for any other cover."""
    return _tones().get(cover_url or "", "")


# The author fields a cover draws; ``CoverAuthorSerializer`` uses the same list.
COVER_AUTHOR_FIELDS = ("slug", "name", "birth_year")

# Everything else a cover reads (the frontend's ``COVER_FACE_KEYS``).
COVER_FACE_FIELDS = (
    "slug", "language", "title", "subtitle", "cover_title", "cover_byline",
    "cover_url", "cover_color", "series_position",
)
# Derived rather than read off the row: the painting's tone (``cover_tone``).
COVER_FACE_DERIVED = ("cover_tone",)


def cover_face(book) -> dict:
    return {
        **{f: getattr(book, f) for f in COVER_FACE_FIELDS},
        # The byline as the card sets it (`BookListSerializer.get_cover_byline`).
        "cover_byline": book.cover_byline or cover_name(book.author.slug, book.language),
        "cover_tone": cover_tone(book.cover_url),
        "author": {f: getattr(book.author, f) for f in COVER_AUTHOR_FIELDS},
    }
