"""``front_matter`` — the Python twin of `$lib/frontMatter`, and the
``/api/library/books/story-starts/`` map the sitemap reads from it.

The title cases are the frontend test's own, so the two patterns cannot drift
apart without one of the suites noticing.
"""

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from .front_matter import is_front_matter, story_start
from .models import Author, Book, Chapter

STEPS_OVER = [
    "The Author's Apology for His Book",
    "Preface",
    "The Lecturer’s Preface",
    "Prefatory Note",
    "To the Reader",
    "Dedication",
    "The Epistle Dedicatory",
    "Foreword",
    "Advertisement by the Reporter",
    "An Advertisement to the Reader",
    "The Epistle to the Reader",
    "Short Preface",
    "Preface to the Second Edition",
]
KEEPS = [
    "Introduction",
    "Introduction: Where We Are in the Story",
    "The First Stage",
    "Absolute Surrender",
]


class FrontMatterTests(SimpleTestCase):
    def test_steps_over_front_matter(self):
        for title in STEPS_OVER:
            with self.subTest(title=title):
                self.assertTrue(is_front_matter(title, "en"))

    def test_keeps_the_work_itself(self):
        for title in KEEPS:
            with self.subTest(title=title):
                self.assertFalse(is_front_matter(title, "en"))

    def test_only_reads_english_titles(self):
        self.assertFalse(is_front_matter("Preface", "fr"))

    def test_story_start(self):
        self.assertEqual(
            story_start([(1, "Dedication"), (2, "Preface"), (3, "Chapter One")], "en"),
            3,
        )
        self.assertIsNone(story_start([(1, "Introduction"), (2, "Preface")], "en"))
        self.assertIsNone(story_start([(1, "Preface")], "en"))
        self.assertIsNone(story_start([], "en"))


class StoryStartsViewTests(TestCase):
    def setUp(self):
        cache.clear()
        author = Author.objects.create(slug="a", name="A")
        prefaced = Book.objects.create(
            author=author, slug="p", language="en", title="P", is_published=True
        )
        plain = Book.objects.create(
            author=author, slug="q", language="en", title="Q", is_published=True
        )
        hidden = Book.objects.create(
            author=author, slug="h", language="en", title="H", is_published=False
        )
        for book, titles in (
            (prefaced, ["Preface", "Dedication", "The First Stage"]),
            (plain, ["Introduction", "Preface"]),
            (hidden, ["Preface", "One"]),
        ):
            for order, title in enumerate(titles, start=1):
                Chapter.objects.create(book=book, order=order, title=title)

    def test_lists_only_published_books_that_start_late(self):
        res = APIClient().get("/api/library/books/story-starts/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data, {"p": 3})

    def test_other_languages_are_empty(self):
        res = APIClient().get("/api/library/books/story-starts/?language=fr")
        self.assertEqual(res.data, {})
