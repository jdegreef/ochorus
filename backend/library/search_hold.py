"""New AI-translated books stay out of search engines until they are released.

Google demoted the whole site in December 2026 after its page count roughly
doubled in a month, so a new translation must not add a book page and its
chapters to the index the day it ships (founder decision 2027-01-01). A held
edition is published as usual: readers open it, shelves and the "also in" row
link it. Only search is told to wait: its pages say ``noindex`` and it is left
out of the sitemap and of every other edition's hreflang. It is NOT blocked in
robots.txt, or Google could not read the ``noindex``.

The rule is a list of what is RELEASED, not of what is held, so a new
translation is held without anyone remembering to do anything. An edition is
held when it is an AI translation into another language and is not in
``data/search_released.json`` (language → slugs). The list was seeded with every
translation published on 2027-01-01, which is why none of those changed.

To release some: ``manage.py release_to_search --language fr <slug> …``, and
ship the changed file. That adds pages to the sitemap, so the weekly cap
(``frontend/index-budget.json``) applies.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .models import Book

RELEASED_FILE = Path(__file__).resolve().parent / "data" / "search_released.json"


@lru_cache(maxsize=1)
def released() -> frozenset[tuple[str, str]]:
    """The released (slug, language) editions."""
    data = json.loads(RELEASED_FILE.read_text(encoding="utf-8"))
    return frozenset((slug, lang) for lang, slugs in data.items() for slug in slugs)


def is_translation(language: str, source_type: str) -> bool:
    """Whether the hold applies to this kind of edition at all. English rows
    marked ``ai_translation`` are retellings (and the Modern English edition,
    which has a switch of its own, ``MODERN_EDITIONS_INDEXED``)."""
    return source_type == Book.SourceType.AI_TRANSLATION and not language.startswith("en")


def is_search_held(slug: str, language: str, source_type: str) -> bool:
    """Whether this edition's pages are kept out of search engines for now."""
    return is_translation(language, source_type) and (slug, language) not in released()


def write_released(editions) -> None:
    """Write the list, sorted and one slug per line, so a release is a small diff."""
    by_lang: dict[str, list[str]] = {}
    for slug, lang in sorted(editions):
        by_lang.setdefault(lang, []).append(slug)
    RELEASED_FILE.write_text(
        json.dumps(dict(sorted(by_lang.items())), indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    released.cache_clear()
