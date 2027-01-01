"""John with the Great Commentators: two editions of one book, built from one
data file (`build_great_commentators`)."""

import json
import re
from importlib import import_module

from django.apps import apps
from django.test import SimpleTestCase, TestCase

from .catena import passages
from .contemporize import MODERN_LANGUAGE
from .content_fixtures import BOOKS_DIR, SERMONS_DIR, render_rows
from .management.commands.build_great_commentators import (
    Command,
    cut_marks,
    verse_key_of,
)
from .models import Plan, PlanDay
from .text import text_of

CODE = "JHN"


def words(text: str) -> str:
    """Letters and digits only: a comparison blind to typography."""
    return re.sub(r"\W+", "", text).lower()


class GreatCommentatorsTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.build = Command()
        cls.build.read(CODE)
        cls.original = cls.build.rows("en")
        cls.modern = cls.build.rows(MODERN_LANGUAGE)

    def test_the_shipped_fixtures_are_what_the_data_builds(self):
        for rows in (self.original, self.modern):
            book = rows[0]["fields"]
            path = BOOKS_DIR / f"{book['slug']}.{book['language']}.json"
            self.assertEqual(path.read_text("utf-8"), render_rows(rows), f"rerun build_great_commentators {CODE}")

    def test_the_editions_match_paragraph_for_paragraph(self):
        for a, b in zip(self.original, self.modern, strict=True):
            if "body_html" in a["fields"]:
                counts = [re.findall(r"<(p|h\d|blockquote)>", r["fields"]["body_html"]) for r in (a, b)]
                self.assertEqual(counts[0], counts[1], a["fields"]["title"])

    def test_every_verse_is_quoted_once_in_order(self):
        for chapter in self.build.data:
            body = self.original[chapter["chapter"] + 1]["fields"]["body_html"]
            expected = [v for p in chapter["passages"] for v in self.build.verses_of[verse_key_of(p["start"])]]
            blocks = re.findall(r"<blockquote><p>(.*?)</p><p>— John [^<]*</p></blockquote>", body)
            self.assertEqual(
                words(text_of(" ".join(blocks))),
                words(" ".join(self.build.verses[v] for v in expected)),
                chapter["chapter"],
            )
            self.assertTrue(passages(body), "library.catena reads this layout")

    def test_every_comment_stands_on_its_passage(self):
        for chapter in self.build.data:
            for p in chapter["passages"]:
                self.assertTrue(p["summary"] and p["excerpts"], p["title"])
                first, last = (verse_key_of(p[k]) for k in ("start", "end"))
                for e in p["excerpts"]:
                    self.assertTrue(first <= tuple(e["to"]) and tuple(e["from"]) <= last, e["source"])

    def test_sermon_comments_are_the_sermons_own_words(self):
        for chapter in self.build.data:
            for e in (e for p in chapter["passages"] for e in p["excerpts"] if e["source"].startswith("sermon:")):
                sermon = json.loads((SERMONS_DIR / f"{e['source'][7:]}.en.json").read_text("utf-8"))[0]["fields"]
                self.assertIn(words(e["original"]), words(text_of(sermon["body_html"])), e["source"])

    def test_prayers_are_their_books_own_words(self):
        for chapter in self.build.data:
            source = chapter["prayer"]["source"]
            if source.startswith("sermon:"):
                rows = json.loads((SERMONS_DIR / f"{source[7:]}.en.json").read_text("utf-8"))
            else:
                rows = json.loads((BOOKS_DIR / f"{source}.en.json").read_text("utf-8"))[1:]
            text = words(" ".join(text_of(r["fields"]["body_html"]) for r in rows))
            self.assertIn(words(chapter["prayer"]["original"]), text, chapter["chapter"])

    def test_a_cut_sentence_is_marked(self):
        self.assertEqual(cut_marks("for he is good,"), "… for he is good…")
        self.assertEqual(cut_marks("He is good."), "He is good.")


class PlanDaysMoveTests(TestCase):
    def test_a_live_plan_moves_to_the_new_book_day_for_day(self):
        migration = import_module("library.migrations.0238_john_commentators_plan_days")
        plan = Plan.objects.create(slug=migration.PLAN, language="en", title="t", description="d")
        other = Plan.objects.create(slug="another-plan", language="en", title="t", description="d")
        for p in (plan, other):
            PlanDay.objects.create(plan=p, day=1, book_slug=migration.CATENA, chapter_order=2)
        migration.forwards(apps, None)
        self.assertEqual(plan.days.values_list("book_slug", "chapter_order").get(), (migration.PLAN, 2))
        self.assertEqual(other.days.get().book_slug, migration.CATENA)
