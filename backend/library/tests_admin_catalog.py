"""The admin inventory lists (``/api/admin/catalog/<kind>/``) and the admin's
shared cache (``library.admin_cache``)."""

from unittest.mock import patch
from uuid import uuid4

import requests
from django.contrib.auth import get_user_model
from django.core.cache import caches
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import UserProfile
from reading.models import Favorite, ReadingProgress

from . import admin_cache
from .invalidation import forget_cached, revision_cached
from .models import (
    Article,
    Author,
    AuthorTranslation,
    Book,
    Chapter,
    Language,
    Plan,
    Quote,
    Series,
    Sermon,
    Topic,
    TopicBook,
    TopicSermon,
)

_LOCMEM = {
    "default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"},
    "admin": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "t",
    },
}


@override_settings(DEBUG=True)
class AdminCatalogTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.murray = Author.objects.create(
            slug="am", name="Andrew Murray", bio="Preacher.", bio_html="<p>Bio</p>"
        )
        self.ryle = Author.objects.create(slug="jcr", name="J. C. Ryle")
        Author.objects.create(slug="oo", name="Ochorus Originals", is_imprint=True)
        AuthorTranslation.objects.create(
            author=self.murray, language="es", bio="Predicador."
        )

        en = Book.objects.create(
            author=self.murray, slug="humility", language="en", title="Humility"
        )
        Chapter.objects.create(book=en, order=1, title="One", body_html="<p>a b c</p>")
        Chapter.objects.create(book=en, order=2, title="Two", body_html="<p>d e</p>")
        es = Book.objects.create(
            author=self.murray,
            slug="humility",
            language="es",
            title="Humildad",
            source_type=Book.SourceType.AI_TRANSLATION,
        )
        Chapter.objects.create(book=es, order=1, title="Uno", body_html="<p>x</p>")
        Book.objects.create(
            author=self.ryle,
            slug="holiness",
            language="en",
            title="Holiness",
            is_published=False,
        )
        for i in range(3):
            Sermon.objects.create(
                author=self.ryle,
                slug=f"s{i}",
                language="en",
                title=f"Sermon {i}",
                body_html="<p>x</p>",
            )

        topic = Topic.objects.create(slug="prayer", title="Prayer")
        TopicBook.objects.create(topic=topic, book_slug="humility")
        TopicBook.objects.create(topic=topic, book_slug="holiness")
        TopicSermon.objects.create(topic=topic, sermon_slug="s0")

    def get(self, kind, **params):
        res = self.client.get(f"/api/admin/catalog/{kind}/", params)
        self.assertEqual(res.status_code, 200, res.content)
        return res.data

    def test_books_list_with_counts(self):
        d = self.get("books", sort="title")
        self.assertEqual(d["total"], 3)
        humility = next(
            r for r in d["results"] if r["language"] == "en" and r["slug"] == "humility"
        )
        self.assertEqual(humility["chapters"], 2)
        self.assertEqual(humility["words"], 5)
        self.assertEqual(humility["author"], {"slug": "am", "name": "Andrew Murray"})
        self.assertEqual(
            {f["code"]: f["count"] for f in d["facets"]["languages"]},
            {"en": 2, "es": 1},
        )
        self.assertEqual(
            d["facets"]["statuses"], {"published": 2, "unpublished": 1, "retired": 0}
        )

    def test_filters_combine_and_facets_ignore_their_own_filter(self):
        d = self.get("books", language="en", status="published")
        self.assertEqual([r["title"] for r in d["results"]], ["Humility"])
        # The language counts keep every language (under the status filter)…
        self.assertEqual(
            {f["code"]: f["count"] for f in d["facets"]["languages"]},
            {"en": 1, "es": 1},
        )
        # …and the status counts are within the chosen language.
        self.assertEqual(
            d["facets"]["statuses"], {"published": 1, "unpublished": 1, "retired": 0}
        )

    def test_search_matches_author_and_source_filter(self):
        self.assertEqual(self.get("books", q="ryle")["total"], 1)
        d = self.get("books", source="ai_translation")
        self.assertEqual([r["title"] for r in d["results"]], ["Humildad"])

    def test_pagination_clamps(self):
        d = self.get("sermons", page_size=2, page=99, sort="title")
        self.assertEqual((d["page"], d["pages"], d["total"]), (2, 2, 3))
        self.assertEqual([r["title"] for r in d["results"]], ["Sermon 2"])

    def test_authors_count_distinct_works_not_join_products(self):
        d = self.get("authors", sort="title")
        rows = {r["slug"]: r for r in d["results"]}
        # Two Humility rows are one work; one translation; no cross-multiplying.
        self.assertEqual(rows["am"]["books"], 1)
        self.assertEqual(rows["am"]["translations"], 1)
        self.assertEqual((rows["jcr"]["books"], rows["jcr"]["sermons"]), (1, 3))
        # The imprint never counts as missing a bio.
        self.assertEqual(d["facets"]["statuses"]["no_long_bio"], 1)

    def test_topics_count_each_relation(self):
        row = self.get("topics")["results"][0]
        self.assertEqual((row["books"], row["sermons"], row["articles"]), (2, 1, 0))

    def test_other_kinds_answer(self):
        Plan.objects.create(slug="p", language="en", title="A plan")
        Article.objects.create(
            slug="a", language="en", h1="An article", body_html="<p>x</p>"
        )
        chapter = Chapter.objects.get(book__language="es")
        Quote.objects.create(
            slug="q",
            author=self.murray,
            text="Humility is…",
            chapter=chapter,
            paragraph=1,
        )
        self.assertEqual(self.get("plans")["results"][0]["days"], 0)
        self.assertEqual(self.get("articles")["results"][0]["title"], "An article")
        quote = self.get("quotes", language="es")["results"][0]
        self.assertEqual(quote["source"]["title"], "Humildad")
        self.assertEqual(self.get("series")["total"], 0)

    def test_a_retired_duplicate_is_not_counted_as_unpublished(self):
        Book.objects.create(
            author=self.murray,
            slug="lord-teach-us-to-pray-2",
            language="en",
            title="Retired",
            is_published=False,
        )
        statuses = self.get("books")["facets"]["statuses"]
        self.assertEqual((statuses["unpublished"], statuses["retired"]), (1, 1))
        self.assertEqual(
            [r["title"] for r in self.get("books", status="retired")["results"]],
            ["Retired"],
        )

    def _read(self, slug, language, readers, finished=0, kind="book"):
        """``readers`` signed-in readers of one edition, ``finished`` of them done."""
        for i in range(readers):
            self._n = getattr(self, "_n", 0) + 1
            ReadingProgress.objects.create(
                profile=UserProfile.objects.create(
                    user=get_user_model().objects.create(username=f"r{self._n}"),
                    supabase_uid=uuid4(),
                ),
                kind=kind,
                book_slug=slug,
                language=language,
                chapter_order=1,
                finished_at=timezone.now() if i < finished else None,
            )

    def test_group_work_is_one_row_per_slug_with_its_editions(self):
        self._read("humility", "es", 4, finished=3)
        self._read("humility", "en", 2)
        d = self.get("books", group="work")
        self.assertEqual((d["total"], d["editions"]), (2, 3))
        # The pills still count editions, so "Unpublished" is one number everywhere.
        self.assertEqual(d["facets"]["statuses"]["published"], 2)
        self.assertEqual([r["title"] for r in d["results"]], ["Holiness", "Humility"])
        row = d["results"][1]
        self.assertEqual(row["language"], "en")
        self.assertEqual((row["readers"], row["finish_rate"]), (6, 50))
        self.assertEqual(
            [(e["language"], e["readers"]) for e in row["editions"]],
            [("es", 4), ("en", 2)],
        )

    def test_group_work_counts_only_the_editions_the_filters_match(self):
        self._read("humility", "es", 4)
        self._read("humility", "en", 2)
        row = self.get("books", group="work", language="es")["results"][0]
        self.assertEqual((row["title"], row["readers"]), ("Humildad", 4))
        self.assertEqual([e["language"] for e in row["editions"]], ["es"])

    def test_group_work_search_keeps_every_edition_of_what_it_finds(self):
        # "Humility" is only the English edition's title, and not the slug's match
        # to rely on: rename the slug so the title alone finds it.
        Book.objects.filter(slug="humility").update(slug="lowliness")
        row = self.get("books", group="work", q="Humility")["results"][0]
        self.assertEqual({e["language"] for e in row["editions"]}, {"en", "es"})
        d = self.get("books", group="work", q="Humility", language="es")
        self.assertEqual([r["title"] for r in d["results"]], ["Humildad"])

    def test_series_without_a_planned_count_sort_last_both_ways(self):
        for slug, planned in (("a", None), ("b", 3), ("c", 9)):
            Series.objects.create(slug=slug, title=slug, planned_count=planned)
        for way, want in (("desc", ["c", "b", "a"]), ("asc", ["b", "c", "a"])):
            rows = self.get("series", sort="planned", dir=way)["results"]
            self.assertEqual([r["slug"] for r in rows], want)

    def test_reading_figures_are_per_edition_and_sort_both_ways(self):
        self._read("humility", "es", 5, finished=5)
        self._read("humility", "en", 6)
        self._read("humility", "en", 9, kind="sermon")  # another kind's slug
        Favorite.objects.create(
            profile=UserProfile.objects.first(), kind="book", slug="humility"
        )
        d = self.get("books", sort="readers")
        self.assertEqual(d["dir"], "desc")
        self.assertEqual([r["readers"] for r in d["results"]], [6, 5, 0])
        self.assertEqual(d["results"][0]["hearts"], 1)
        up = self.get("books", sort="readers", dir="asc")
        self.assertEqual([r["readers"] for r in up["results"]], [0, 5, 6])
        # Too few readers for a rate: no figure, and last whichever way it runs.
        for way in ("asc", "desc"):
            rates = [
                r["finish_rate"]
                for r in self.get("books", sort="finish_rate", dir=way)["results"]
            ]
            self.assertEqual(rates[-1], None)
            self.assertEqual(sorted(rates[:2]), [0, 100])

    def test_every_offered_sort_runs_both_ways(self):
        for kind in ("books", "sermons", "authors", "topics", "series", "plans"):
            for sort in self.get(kind)["sorts"]:
                natural = self.get(kind, sort=sort)
                self.assertEqual(natural["sort"], sort)
                other = "asc" if natural["dir"] == "desc" else "desc"
                self.assertEqual(self.get(kind, sort=sort, dir=other)["dir"], other)
        for sort in self.get("books", group="work")["sorts"]:
            for way in ("asc", "desc"):
                d = self.get("books", group="work", sort=sort, dir=way)
                self.assertEqual((d["sort"], len(d["results"])), (sort, 2))
        titles = [
            r["title"] for r in self.get("books", sort="title", dir="desc")["results"]
        ]
        self.assertEqual(titles, ["Humility", "Humildad", "Holiness"])

    def test_unknown_kind_is_404_and_bad_sort_falls_back(self):
        self.assertEqual(self.client.get("/api/admin/catalog/nope/").status_code, 404)
        self.assertEqual(self.get("books", sort="nonsense")["sort"], "title")


@override_settings(CACHES=_LOCMEM)
class AdminCacheTests(SimpleTestCase):
    def setUp(self):
        caches["admin"].clear()

    def test_read_through_reuses_then_falls_back_to_last_good(self):
        state = [["job"]]

        def fetcher():
            value = state[0]
            if isinstance(value, Exception):
                raise value
            return value

        first = admin_cache.read_through("k", fetcher, fresh_seconds=60)
        self.assertEqual((first.value, first.stale), (["job"], False))

        state[0] = ["changed"]
        self.assertEqual(
            admin_cache.read_through("k", fetcher, fresh_seconds=60).value, ["job"]
        )

        # After the fresh copy is dropped and GitHub fails: the last good copy, stale.
        admin_cache.forget("k")
        state[0] = requests.ConnectionError("down")
        down = admin_cache.read_through("k", fetcher, fresh_seconds=60)
        self.assertEqual(
            (down.value, down.stale, down.read_at), (["job"], True, first.read_at)
        )

        # Within the retry window GitHub isn't asked again: still the stale copy.
        state[0] = ["recovered"]
        again = admin_cache.read_through("k", fetcher, fresh_seconds=60)
        self.assertEqual((again.value, again.stale), (["job"], True))
        # The next real read replaces it and clears the flag.
        admin_cache.forget("k")
        ok = admin_cache.read_through("k", fetcher, fresh_seconds=60)
        self.assertEqual((ok.value, ok.stale), (["recovered"], False))

    def test_a_cold_failure_is_remembered_not_retried_per_request(self):
        calls = []

        def fetcher():
            calls.append(1)
            raise requests.ConnectionError("down")

        for _ in range(3):
            with self.assertRaises(requests.RequestException):
                admin_cache.read_through("cold", fetcher, fresh_seconds=60)
        # One timeout, not one per page load.
        self.assertEqual(len(calls), 1)
        # A write's forget clears the marker, so the next read tries again.
        admin_cache.forget("cold")
        with self.assertRaises(requests.RequestException):
            admin_cache.read_through("cold", fetcher, fresh_seconds=60)
        self.assertEqual(len(calls), 2)

    def test_read_through_raises_with_nothing_to_fall_back_on(self):
        def fetcher():
            raise requests.ConnectionError("down")

        with self.assertRaises(requests.RequestException):
            admin_cache.read_through("cold", fetcher, fresh_seconds=60)

    def test_revision_cached_follows_the_content_revision(self):
        calls = []

        def compute():
            calls.append(1)
            return {"n": len(calls)}

        def memo(**kw):
            return revision_cached("admin", "s", compute, timeout=60, **kw)

        with patch("library.models.ContentRevision.current", return_value=1):
            self.assertEqual(memo(), {"n": 1})
            self.assertEqual(memo(), {"n": 1})
            self.assertEqual(memo(refresh=True), {"n": 2})
        with patch("library.models.ContentRevision.current", return_value=2):
            self.assertEqual(memo(), {"n": 3})
            # A new revision overwrites the one entry rather than adding a second.
            self.assertEqual(len(caches["admin"]._cache), 1)
            forget_cached("admin", "s")
            self.assertEqual(memo(), {"n": 4})


@override_settings(DEBUG=True, CACHES=_LOCMEM)
class StatsMemoTests(TestCase):
    def setUp(self):
        caches["admin"].clear()

    def test_a_language_write_drops_the_stats_memo(self):
        client = APIClient()
        before = {
            lang["code"] for lang in client.get("/api/admin/stats/").data["languages"]
        }
        self.assertNotIn("zz", before)
        # Not a content change (the revision doesn't move), but the registry is
        # what the dashboard's language rows are seeded from.
        Language.objects.create(code="zz", name="Zed", native_name="Zed")
        after = {
            lang["code"] for lang in client.get("/api/admin/stats/").data["languages"]
        }
        self.assertIn("zz", after)
