"""Let search engines index translated books that are held back.

A new AI translation is ``noindex`` until it is released (``library/search_hold``).

    manage.py release_to_search --language fr                       # list what is held
    manage.py release_to_search --language fr the-bruised-reed …    # release these
    manage.py release_to_search --language fr --all                 # release them all

It edits ``data/search_released.json``; ship that file in a PR. It reads the
committed fixture, not the database, so it answers the same on any checkout.
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from library.content_fixtures import CONTENT_DIR
from library.search_hold import is_search_held, released, write_released


def held_books(language: str) -> list[str]:
    """The published, held books of ``language`` in the fixture, sorted."""
    out = []
    for path in (CONTENT_DIR / "books").glob(f"*.{language}.json"):
        row = json.loads(path.read_text(encoding="utf-8"))[0]["fields"]
        if row.get("is_published", True) and is_search_held(
            row["slug"], row["language"], row.get("source_type", "")
        ):
            out.append(row["slug"])
    return sorted(out)


class Command(BaseCommand):
    help = "Release held AI-translated books to search engines, or list the held ones."

    def add_arguments(self, parser):
        parser.add_argument("slugs", nargs="*")
        parser.add_argument("--language", required=True)
        parser.add_argument("--all", action="store_true", help="Release every held book.")

    def handle(self, *args, **opts):
        language, slugs = opts["language"], opts["slugs"]
        if slugs and opts["all"]:
            raise CommandError("Name the books or pass --all, not both.")
        held = held_books(language)
        if opts["all"]:
            slugs = held
        if not slugs:
            self.stdout.write("\n".join(held) or f"No {language} book is held.")
            return
        unknown = sorted(set(slugs) - set(held))
        if unknown:
            raise CommandError(f"Not held in {language}: {', '.join(unknown)}")
        write_released(released() | {(s, language) for s in slugs})
        self.stdout.write(
            f"Released {len(slugs)} {language} book(s). Ship data/search_released.json, "
            "and check the sitemap budget (frontend/index-budget.json)."
        )
