"""The book page's "More like this" offers only books of the same kind.

A theology book by a house imprint was offered that imprint's children's
fantasy series as its "Read next" (Coram Deo → The Lamplighters of
Gloamhaven): the imprint byline counted as a shared author, and nothing knew
who each book was for. ``book_kinds`` names the audience and genre; the
related list matches on them before topics and writer rank anything.
"""

from __future__ import annotations

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from .book_kinds import (
    BOOK_AUDIENCE,
    FICTION_BOOKS,
    FICTION_SERIES,
    SCRIPTURE_SERIES,
    book_kind,
)
from .models import Author, Book, Chapter, Series, Topic, TopicBook


class CuratedSlugsAreRealTests(SimpleTestCase):
    """Every slug ``book_kinds`` names is a real book or series, so a rename
    can't silently drop a story back among the theology."""

    def test_named_books_and_series_exist(self):
        from library.content_fixtures import load_all_rows

        rows = load_all_rows()
        books = {r["fields"]["slug"] for r in rows if r.get("model") == "library.book"}
        series = {
            r["fields"]["slug"] for r in rows if r.get("model") == "library.series"
        }
        self.assertEqual(sorted((FICTION_BOOKS | set(BOOK_AUDIENCE)) - books), [])
        self.assertEqual(sorted((FICTION_SERIES | {SCRIPTURE_SERIES}) - series), [])


class _Book:
    def __init__(self, slug, series=None):
        self.slug = slug
        self.series = series


class _Series:
    def __init__(self, slug, audience=""):
        self.slug = slug
        self.audience = audience


class BookKindTests(SimpleTestCase):
    def test_series_audience_and_fiction(self):
        lamp = _Series("the-lamplighters-of-gloamhaven", "young_readers")
        self.assertEqual(
            book_kind(_Book("fire-against-the-dark", lamp)),
            ("young_readers", "fiction"),
        )

    def test_plain_book_is_adult_nonfiction(self):
        self.assertEqual(book_kind(_Book("coram-deo")), ("adults", "nonfiction"))

    def test_retold_editions_by_suffix(self):
        self.assertEqual(book_kind(_Book("all-of-grace-teens"))[0], "teens")
        self.assertEqual(
            book_kind(_Book("the-life-of-trust-children"))[0], "young_readers"
        )
        self.assertEqual(
            book_kind(_Book("pilgrims-progress-children")), ("young_readers", "fiction")
        )

    def test_overrides(self):
        # Spurgeon to parents: its title ends like a retelling but is not one.
        self.assertEqual(book_kind(_Book("come-ye-children"))[0], "adults")
        self.assertEqual(book_kind(_Book("the-big-story"))[0], "teens")
        # An old children's classic outside any series, by its curated age.
        self.assertEqual(
            book_kind(_Book("the-princess-and-the-goblin")),
            ("young_readers", "fiction"),
        )

    def test_scripture(self):
        self.assertEqual(
            book_kind(_Book("genesis", _Series("the-bible", "adults"))),
            ("adults", "scripture"),
        )


class RelatedMatchesKindTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.house = Author.objects.create(slug="house", name="House", is_imprint=True)
        self.murray = Author.objects.create(slug="am", name="Andrew Murray")
        self.lamp = Series.objects.create(
            slug="the-lamplighters-of-gloamhaven",
            title="Lamplighters",
            audience="young_readers",
        )
        self.topic = Topic.objects.create(slug="t", title="T")

    def book(self, slug, author, series=None, topic=False, position=None):
        b = Book.objects.create(
            author=author,
            slug=slug,
            language="en",
            title=slug,
            series=series,
            series_position=position,
        )
        Chapter.objects.create(book=b, order=1, title="One", body_html="<p>a</p>")
        if topic:
            TopicBook.objects.create(topic=self.topic, book_slug=slug)
        return b

    def related(self, slug):
        res = self.client.get(f"/api/library/books/{slug}/?language=en")
        self.assertEqual(res.status_code, 200)
        return [b["slug"] for b in res.data["related"]]

    def test_imprint_theology_is_not_offered_its_childrens_series(self):
        self.book("coram-deo", self.house, topic=True)
        self.book("after-his-heart", self.house)
        for i in range(1, 4):
            self.book(f"lamp-{i}", self.house, series=self.lamp, topic=True, position=i)
        self.book("abide-in-christ", self.murray, topic=True)
        self.assertEqual(self.related("coram-deo"), ["abide-in-christ"])

    def test_a_series_volume_is_offered_its_series(self):
        for i in range(1, 4):
            self.book(f"lamp-{i}", self.house, series=self.lamp, position=i)
        self.book("coram-deo", self.house)
        self.assertEqual(self.related("lamp-1"), ["lamp-2", "lamp-3"])

    def test_stories_and_teaching_do_not_mix(self):
        self.book("pilgrims-progress", self.murray, topic=True)
        self.book("the-holy-war", self.murray, topic=True)
        self.book("grace-abounding", self.murray, topic=True)
        self.assertEqual(self.related("pilgrims-progress"), ["the-holy-war"])
        self.assertEqual(self.related("grace-abounding"), [])

    def test_a_grown_ups_book_is_not_offered_a_retelling_for_children(self):
        self.book("the-life-of-trust", self.murray, topic=True)
        self.book("a-retrospect", self.murray, topic=True)
        self.book("a-retrospect-children", self.murray, topic=True)
        self.assertEqual(self.related("the-life-of-trust"), ["a-retrospect"])
        self.assertEqual(self.related("a-retrospect-children"), [])
