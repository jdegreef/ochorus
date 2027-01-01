"""New AI translations are kept out of search until released (library/search_hold)."""

import json
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from . import search_hold
from .models import Author, Book, Chapter, Series
from .search_hold import RELEASED_FILE, is_search_held, released

AI = Book.SourceType.AI_TRANSLATION
PD = Book.SourceType.PUBLIC_DOMAIN


class RuleTests(SimpleTestCase):
    def test_only_an_unreleased_ai_translation_is_held(self):
        self.assertTrue(is_search_held("brand-new", "fr", AI))
        self.assertFalse(is_search_held("brand-new", "fr", PD))
        # English: a retelling or the Modern English edition, not a translation.
        self.assertFalse(is_search_held("brand-new", "en", AI))
        self.assertFalse(is_search_held("brand-new", "en-modern", AI))

    def test_a_translation_published_before_the_hold_is_not_held(self):
        self.assertFalse(is_search_held("the-bruised-reed", "fr", AI))

    def test_the_file_is_sorted_and_unique(self):
        data = json.loads(RELEASED_FILE.read_text(encoding="utf-8"))
        self.assertEqual(list(data), sorted(data))
        for lang, slugs in data.items():
            self.assertEqual(slugs, sorted(set(slugs)), lang)


class ApiTests(TestCase):
    """One work: English, a released Spanish edition and a held French one."""

    def setUp(self):
        patcher = mock.patch.object(
            search_hold, "released", return_value=frozenset({("w", "es")})
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.author = Author.objects.create(slug="a", name="A")
        for lang, source in [("en", PD), ("es", AI), ("fr", AI)]:
            self.book("w", lang, source)

    def book(self, slug, lang, source, **extra):
        book = Book.objects.create(
            author=self.author, slug=slug, language=lang, title=slug, source_type=source, **extra
        )
        for order in (1, 2):
            Chapter.objects.create(book=book, order=order, title="C", body_html="<p>x</p>")

    def get(self, path, lang):
        res = APIClient().get(f"/api/library/books/{path}?language={lang}")
        self.assertEqual(res.status_code, 200)
        return res.data

    def test_the_held_book_is_readable_and_flagged(self):
        self.assertIs(self.get("w/", "fr")["search_held"], True)
        self.assertEqual([b.get("search_held") for b in self.get("", "fr")], [True])

    def test_every_other_edition_carries_no_flag(self):
        for lang in ("en", "es"):
            self.assertNotIn("search_held", self.get("w/", lang))
            self.assertNotIn("search_held", self.get("", lang)[0])

    def test_hreflang_skips_the_held_edition_but_readers_still_see_it(self):
        book = self.get("w/", "en")
        self.assertEqual(book["available_languages"], ["en", "es", "fr"])
        self.assertEqual(book["search_languages"], ["en", "es"])

    def test_every_chapter_of_it_is_flagged(self):
        for order in (1, 2):
            self.assertTrue(self.get(f"w/chapters/{order}/", "fr")["search_held"])
            self.assertFalse(self.get(f"w/chapters/{order}/", "es")["search_held"])

    def test_a_held_bible_book_is_not_indexed_either(self):
        bible = Series.objects.create(slug="the-bible", title="The Bible")
        self.book("psalms", "en", PD, series=bible)
        self.book("psalms", "fr", AI, series=bible)
        chapter = self.get("psalms/chapters/2/", "en")
        self.assertEqual(chapter["indexed_languages"], ["en"])
        self.assertEqual(chapter["available_languages"], ["en", "fr"])


class ReleaseCommandTests(SimpleTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "books").mkdir()
        for slug in ("one", "two"):
            row = {"fields": {"slug": slug, "language": "fr", "source_type": AI}}
            (root / "books" / f"{slug}.fr.json").write_text(json.dumps([row]))
        self.file = root / "released.json"
        self.file.write_text("{}")
        for target, name, value in [
            (search_hold, "RELEASED_FILE", self.file),
            (
                __import__("library.management.commands.release_to_search", fromlist=["x"]),
                "CONTENT_DIR",
                root,
            ),
        ]:
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        released.cache_clear()
        self.addCleanup(released.cache_clear)

    def run_it(self, *args):
        out = StringIO()
        call_command("release_to_search", *args, "--language", "fr", stdout=out)
        return out.getvalue().split("\n")[0]

    def test_it_lists_then_releases(self):
        self.assertEqual(self.run_it(), "one")
        self.run_it("two")
        self.assertEqual(json.loads(self.file.read_text()), {"fr": ["two"]})
        self.assertFalse(is_search_held("two", "fr", AI))
        self.run_it("--all")
        self.assertEqual(json.loads(self.file.read_text()), {"fr": ["one", "two"]})

    def test_it_refuses_a_book_that_is_not_held(self):
        with self.assertRaises(CommandError):
            self.run_it("typo")
