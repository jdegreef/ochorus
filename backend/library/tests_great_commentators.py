"""The "… with the Great Commentators" books: two editions of each, built from
one data file (`build_great_commentators`)."""

import json
import re
from importlib import import_module

from django.apps import apps
from django.test import SimpleTestCase, TestCase

from .catena import passages
from .contemporize import MODERN_LANGUAGE
from .content_fixtures import BOOKS_DIR, SERMONS_DIR, render_rows
from .management.commands.build_great_commentators import (
    EDITORIAL,
    Command,
    cut_marks,
    verse_key_of,
)
from .models import Plan, PlanDay
from .text import text_of


def words(text: str) -> str:
    """Letters and digits only: a comparison blind to typography."""
    return re.sub(r"\W+", "", text).lower()


class CutMarkTests(SimpleTestCase):
    def test_a_cut_sentence_is_marked(self):
        self.assertEqual(cut_marks("for he is good,"), "… for he is good…")
        self.assertEqual(cut_marks("He is good."), "He is good.")

    def test_every_data_folder_is_tested(self):
        tested = {c.code for c in BookTests.__subclasses__()}
        self.assertEqual(tested, {p.name for p in EDITORIAL.iterdir() if p.is_dir()})


class BookTests:
    """The checks every book passes; a subclass names its data folder."""

    code: str

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.build = Command()
        cls.build.read(cls.code)
        cls.original = cls.build.rows("en")
        cls.modern = cls.build.rows(MODERN_LANGUAGE)

    def test_the_shipped_fixtures_are_what_the_data_builds(self):
        for rows in (self.original, self.modern):
            book = rows[0]["fields"]
            path = BOOKS_DIR / f"{book['slug']}.{book['language']}.json"
            self.assertEqual(path.read_text("utf-8"), render_rows(rows), f"rerun build_great_commentators {self.code}")

    def test_the_editions_match_paragraph_for_paragraph(self):
        for a, b in zip(self.original, self.modern, strict=True):
            if "body_html" in a["fields"]:
                counts = [re.findall(r"<(p|h\d|blockquote)>", r["fields"]["body_html"]) for r in (a, b)]
                self.assertEqual(counts[0], counts[1], a["fields"]["title"])

    def test_every_verse_is_quoted_once_in_order(self):
        for chapter in self.build.data:
            body = self.original[chapter["chapter"] + 1]["fields"]["body_html"]
            expected = [v for p in chapter["passages"] for v in self.build.verses_of[verse_key_of(p["start"])]]
            name = self.build.books[self.code][0]
            blocks = re.findall(rf"<blockquote><p>(.*?)</p><p>— {name} [^<]*</p></blockquote>", body)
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

    def assertFromLibrary(self, text: str, source: str) -> None:
        # Digits are left out: Bunyan's paragraph numbers are not carried over.
        # assertTrue, not assertIn, which would print the whole book on failure.
        self.assertTrue(self.letters(text) in self.letters(self.library_text(source)), f"{source}: {text[:80]}")

    @staticmethod
    def letters(text: str) -> str:
        return re.sub(r"\d", "", words(text))

    def library_text(self, source: str) -> str:
        """The words of one of this library's works: ``sermon:<slug>``,
        ``book:<slug>`` or a bare book slug."""
        kind, _, slug = source.rpartition(":")
        folder = SERMONS_DIR if kind == "sermon" else BOOKS_DIR
        rows = json.loads((folder / f"{slug}.en.json").read_text("utf-8"))
        return " ".join(text_of(r["fields"].get("body_html", "")) for r in rows)

    def test_comments_from_the_library_are_their_own_words(self):
        for chapter in self.build.data:
            for e in (e for p in chapter["passages"] for e in p["excerpts"] if ":" in e["source"]):
                self.assertFromLibrary(e["original"], e["source"])

    def test_prayers_are_their_books_own_words(self):
        for chapter in self.build.data:
            prayer = chapter["prayer"]
            self.assertFromLibrary(prayer["original"], prayer["source"])


class JohnTests(BookTests, SimpleTestCase):
    code = "JHN"


class RomansTests(BookTests, SimpleTestCase):
    code = "ROM"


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
