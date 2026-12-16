"""The Language Content Targets stay true to the catalogue.

Read straight off the fixture files (no database), so a renamed slug, an
unpublished work or a plan whose sources fall out of the set fails here, at the
PR that causes it, rather than as a silently shorter admin list.
"""

from __future__ import annotations

import json
from collections import Counter
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from .admin_views import targets as targets_view
from .admin_views.targets import current_levels, level_summary
from .content_fixtures import (
    ARTICLES_DIR,
    AUTHORS_FILE,
    BOOKS_DIR,
    article_fixture_path,
    book_fixture_path,
    sermon_fixture_path,
)
from .content_targets import (
    BIBLE_AUTHOR,
    BIO_EXCEPTIONS,
    KINDS,
    LEVEL_1,
    LEVEL_2,
    LEVELS,
    Level,
)
from .corrections import COPYRIGHT_BLOCKED_SLUGS
from .models import Author, AuthorTranslation, Book
from .plan_seed import all_plan_sources


def _head(path) -> dict:
    """The work row (first row) of an English fixture file."""
    return json.loads(path.read_text())[0]["fields"]


class ContentTargetsTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.authors = {
            r["fields"]["slug"]: r["fields"]
            for r in json.loads(AUTHORS_FILE.read_text())
        }
        cls.plans = all_plan_sources()
        cls.owb = {
            p.name.rsplit(".", 2)[0]
            for p in BOOKS_DIR.glob("*.en.json")
            if _head(p)["author"][0] == BIBLE_AUTHOR
        }

    def test_no_slug_is_listed_twice(self):
        for level in LEVELS:
            for kind in KINDS:
                dupes = [s for s, n in Counter(level.slugs(kind)).items() if n > 1]
                self.assertEqual(dupes, [], f"{level.name} {kind}")

    def test_every_work_is_a_published_english_row(self):
        paths = {
            "books": book_fixture_path,
            "sermons": sermon_fixture_path,
            "articles": article_fixture_path,
        }
        for level in LEVELS:
            for kind, path_for in paths.items():
                for slug in level.slugs(kind):
                    path = path_for(slug, "en")
                    self.assertTrue(
                        path.exists(), f"{level.name} {kind}: no English {slug}"
                    )
                    self.assertTrue(
                        _head(path)["is_published"],
                        f"{level.name} {kind}: {slug} is unpublished",
                    )

    def test_nothing_under_copyright(self):
        for level in LEVELS:
            self.assertEqual(
                set(level.slugs("books")) & COPYRIGHT_BLOCKED_SLUGS, set(), level.name
            )

    def test_every_bio_is_an_author_with_an_english_bio(self):
        for level in LEVELS:
            for slug in level.slugs("bios"):
                self.assertIn(
                    slug, self.authors, f"{level.name}: unknown author {slug}"
                )
                self.assertTrue(
                    self.authors[slug].get("bio_html"),
                    f"{level.name}: {slug} has no English bio",
                )

    def test_every_author_in_the_level_has_its_bio(self):
        """The closure rule: no author page in the set lacks its biography."""
        for level in LEVELS:
            bios = set(level.slugs("bios"))
            authors = {
                _head(book_fixture_path(s, "en"))["author"][0]
                for s in level.slugs("books")
            }
            authors |= {
                _head(sermon_fixture_path(s, "en"))["author"][0]
                for s in level.slugs("sermons")
            }
            imprints = {a for a in authors if self.authors[a].get("is_imprint")}
            missing = authors - bios - imprints - BIO_EXCEPTIONS
            self.assertEqual(
                missing, set(), f"{level.name}: authors without a bio in the level"
            )

    def test_bio_exceptions_still_lack_an_english_bio(self):
        """An exception is temporary: once the bio is written, move it into the level."""
        for slug in BIO_EXCEPTIONS:
            self.assertIn(
                slug, self.authors, f"unknown author {slug} in BIO_EXCEPTIONS"
            )
            self.assertFalse(
                self.authors[slug].get("bio_html"),
                f"{slug} has a bio now; add it to the level",
            )

    def test_every_plan_draws_only_on_the_level(self):
        """``seed_plans`` builds a plan only where all its sources exist, so a plan
        whose sources sit outside the level could never be finished at it."""
        for level in LEVELS:
            books, articles = set(level.slugs("books")), set(level.slugs("articles"))
            if level.bible:
                books |= self.owb
            for plan in level.plans:
                self.assertIn(plan, self.plans, f"{level.name}: unknown plan {plan}")
                need_books, need_articles = self.plans[plan]
                self.assertEqual(
                    set(need_books) - books, set(), f"{level.name}: {plan} needs books"
                )
                self.assertEqual(
                    set(need_articles) - articles,
                    set(),
                    f"{level.name}: {plan} needs articles",
                )

    def test_levels_are_numbered_and_each_holds_the_one_below(self):
        self.assertEqual([lv.number for lv in LEVELS], list(range(1, len(LEVELS) + 1)))
        for lower, upper in zip(LEVELS, LEVELS[1:], strict=False):
            for kind in KINDS:
                self.assertEqual(
                    set(lower.slugs(kind)) - set(upper.slugs(kind)),
                    set(),
                    f"{upper.name} drops {kind}",
                )
            self.assertTrue(upper.bible or not lower.bible, upper.name)

    def test_level_2_is_the_compact_shape(self):
        """Every biography and article, the Bible shelf, 33 more books."""
        bios = {s for s, a in self.authors.items() if a.get("bio_html")}
        self.assertEqual(set(LEVEL_2.slugs("bios")), bios)
        articles = {
            p.name.rsplit(".", 2)[0]
            for p in ARTICLES_DIR.glob("*.en.json")
            if _head(p).get("is_published", True)
        }
        self.assertEqual(set(LEVEL_2.slugs("articles")), articles)
        self.assertTrue(LEVEL_2.bible)
        self.assertEqual(len(LEVEL_2.slugs("books")) - len(LEVEL_1.slugs("books")), 33)
        self.assertEqual(len(self.owb), 66)

    def test_articles_dir_is_where_the_paths_point(self):
        # Guards the helper this file leans on, so a fixture-layout change fails
        # loudly here instead of every article check passing on missing files.
        self.assertTrue(any(ARTICLES_DIR.glob("*.en.json")))


@override_settings(DEBUG=True)
class TargetsProgressTests(TestCase):
    """What the admin counts as done against a level. Slugs are drawn from
    LEVEL_1 itself, so curating the list never breaks these."""

    @classmethod
    def setUpTestData(cls):
        sources = all_plan_sources()
        # A level plan whose sources are all books: its first book is the one
        # these tests translate, so the plan should wait on the rest only.
        cls.plan = next(p for p in LEVEL_1.plans if not sources[p][1])
        plan_books = sources[cls.plan][0]
        others = [s for s in LEVEL_1.slugs("books") if s not in plan_books]
        cls.first, cls.second = plan_books[0], others[0]
        cls.waiting = plan_books[1:]
        author = Author.objects.create(slug=LEVEL_1.slugs("bios")[0], name="An Author")
        for lang, published in (("en", True), ("sw", True), ("lg", False)):
            Book.objects.create(
                author=author,
                slug=cls.first,
                language=lang,
                title="First",
                is_published=published,
            )
        Book.objects.create(
            author=author,
            slug=cls.second,
            language="sw",
            title="Second",
            source_type=Book.SourceType.AI_TRANSLATION,
        )
        Book.objects.create(
            author=author, slug="not-in-any-level", language="sw", title="Elsewhere"
        )
        AuthorTranslation.objects.create(
            author=author, language="sw", bio_html="<p>Wasifu</p>"
        )
        # A blank bio is not a biography.
        AuthorTranslation.objects.create(author=author, language="lg", bio_html="")

    def _kind(self, code, key):
        res = APIClient().get(f"/api/admin/languages/{code}/targets/")
        self.assertEqual(res.status_code, 200)
        kind = next(k for k in res.data["kinds"] if k["key"] == key)
        return kind, {i["slug"]: i for g in kind["groups"] for i in g["items"]}

    def test_summary_counts_published_level_editions_only(self):
        summary = level_summary(LEVEL_1, ["sw", "lg"])
        self.assertEqual(summary["sw"]["done"], 3)  # two books + one bio
        self.assertEqual(summary["lg"]["done"], 0)  # unpublished book, blank bio
        self.assertEqual(
            summary["sw"]["total"], sum(len(LEVEL_1.slugs(k)) for k in KINDS)
        )

    def test_language_page_reports_each_item(self):
        books, items = self._kind("lg", "books")
        self.assertEqual(len(items), len(LEVEL_1.slugs("books")))
        self.assertEqual(
            (items[self.first]["done"], items[self.first]["drafted"]), (False, True)
        )
        self.assertEqual(items[self.first]["title"], "First")  # the English title

        books, _ = self._kind("sw", "books")
        self.assertEqual(books["done"], 2)
        self.assertNotIn("reviewed", books)

    def test_the_language_page_shows_the_current_level_or_the_one_asked_for(self):
        res = APIClient().get("/api/admin/languages/sw/targets/")
        self.assertEqual(res.data["level"]["number"], 1)
        self.assertEqual(
            [lv["number"] for lv in res.data["levels"]], [lv.number for lv in LEVELS]
        )
        self.assertIsNone(res.data["bible"])
        res = APIClient().get("/api/admin/languages/sw/targets/?level=2")
        self.assertEqual(res.data["level"]["number"], 2)
        self.assertEqual(
            res.data["bible"], {"target": 0, "done": 0}
        )  # no OWB rows in this test DB
        self.assertEqual(
            APIClient().get("/api/admin/languages/sw/targets/?level=9").status_code, 404
        )

    def test_a_finished_level_moves_the_language_on(self):
        tiny = Level(
            number=1,
            name="Level 1",
            books=(("", (self.first,)),),
            sermons=(),
            bios=(),
            plans=(),
            articles=(),
            all_topics=False,
        )
        bigger = Level(
            number=2,
            name="Level 2",
            books=(("", (self.first, self.second)),),
            sermons=(),
            bios=(),
            plans=(),
            articles=(),
            all_topics=False,
            bible=True,
        )
        owb_author = Author.objects.create(
            slug=BIBLE_AUTHOR, name="Open Word Bible", is_imprint=True
        )
        for lang in ("en", "sw"):
            Book.objects.create(
                author=owb_author,
                slug="ruth",
                language=lang,
                title="Ruth",
                is_published=True,
            )
        with mock.patch.object(targets_view, "LEVELS", (tiny, bigger)):
            levels = current_levels(["sw", "lg"])
        # sw has its published first book, so it is on Level 2: two books + Ruth.
        self.assertEqual(
            levels["sw"], {"number": 2, "name": "Level 2", "done": 3, "total": 3}
        )
        self.assertEqual(levels["lg"]["number"], 1)  # its edition is unpublished

    def test_a_missing_plan_names_what_it_waits_on(self):
        _, plans = self._kind("sw", "plans")
        self.assertEqual(plans[self.plan]["waiting_on"], self.waiting)
