"""English book titles set their apostrophes curly.

Twelve English titles used a straight apostrophe and five a curly one, so the
404 page's suggestions showed "The Pilgrim's Progress" beside "The Pilgrim’s
Progress (For Teens)" (site review, 2 Dec 2026). The library's titles are set
in the typographic form; this keeps the next import from bringing a straight
one back. Search is unaffected: Postgres's parser splits a word at either mark.
"""

from __future__ import annotations

import json

from django.test import SimpleTestCase

from library.content_fixtures import BOOKS_DIR
from library.localization import is_english_edition

FIELDS = ("title", "cover_title")


class EnglishTitleApostropheTests(SimpleTestCase):
    def test_no_straight_apostrophes(self):
        straight = []
        for path in sorted(BOOKS_DIR.glob("*.json")):
            fields = json.loads(path.read_text(encoding="utf-8"))[0]["fields"]
            if not is_english_edition(fields["language"]):
                continue
            straight += [
                f"{path.name} {field}: {fields[field]!r}"
                for field in FIELDS
                if "'" in (fields.get(field) or "")
            ]
        self.assertEqual(straight, [], "use ’ (U+2019), not ', in an English book title")
