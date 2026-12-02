"""Topics and reading plans: the shelves, their per-language prose, the day-by-day
plan structure, and the admin view of which topics a language still lacks.

Both are content the reader browses by rather than reads through, and both carry
translated prose in a side-table rather than per-language rows — which is why
they behave differently from books and sermons and are worth exercising apart
from them."""

import copy
from unittest import mock
from unittest.mock import patch  # noqa: E402

from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from common.testing import body_of

from .models import (
    Article,
    Author,
    Book,
    Chapter,
    Plan,
    PlanDay,
    Sermon,
    Topic,
    TopicBook,
    TopicSermon,
    TopicTranslation,
)
from .plan_seed import article, chapters, reading, readings


class PlanTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="am", name="Andrew Murray")
        book = Book.objects.create(author=author, slug="humility-2", language="en", title="Humility")
        for i in (1, 2):
            Chapter.objects.create(
                book=book, order=i, title=f"Ch {i}", body_html=body_of(100)
            )
        plan = Plan.objects.create(slug="humility-12-days", language="en", title="Humility in 12 Days")
        for i in (1, 2):
            PlanDay.objects.create(plan=plan, day=i, book_slug="humility-2", chapter_order=i)
        Plan.objects.create(slug="hidden", language="en", title="X", is_published=False)

    def test_list_excludes_unpublished_and_counts_days(self):
        res = self.client.get("/api/library/plans/?language=en")
        self.assertEqual(res.status_code, 200)
        slugs = [p["slug"] for p in res.data]
        self.assertEqual(slugs, ["humility-12-days"])
        self.assertEqual(res.data[0]["day_count"], 2)
        # Total words across the plan's days (each stub chapter is one word).
        self.assertEqual(res.data[0]["total_words"], 200)

    def test_list_and_detail_expose_book_covers(self):
        # The plan draws from one distinct book → one cover descriptor, in
        # first-appearance order, on both the list and the detail response.
        lst = self.client.get("/api/library/plans/?language=en")
        self.assertEqual([c["title"] for c in lst.data[0]["covers"]], ["Humility"])
        detail = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertEqual([c["title"] for c in detail.data["covers"]], ["Humility"])

    def test_detail_resolves_chapter_titles(self):
        res = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["days"][0]["chapter_title"], "Ch 1")
        self.assertEqual(res.data["days"][0]["book_title"], "Humility")
        self.assertEqual(res.data["days"][0]["word_count"], 100)

    def test_detail_says_which_days_have_a_modern_edition(self):
        # So a day's link can honour "Prefer Modern English" — only when the
        # published edition exists (a missing one would read as the original).
        res = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertFalse(res.data["days"][0]["has_modern_edition"])
        author = Author.objects.get(slug="am")
        modern = Book.objects.create(
            author=author, slug="humility-2", language="en-modern", title="Humility", is_published=False
        )
        res = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertFalse(res.data["days"][0]["has_modern_edition"])
        Book.objects.filter(pk=modern.pk).update(is_published=True)
        res = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertTrue(res.data["days"][0]["has_modern_edition"])
        # A plan in another language never links the English Modern edition.
        sw = Plan.objects.create(slug="humility-12-days", language="sw", title="Unyenyekevu")
        PlanDay.objects.create(plan=sw, day=1, book_slug="humility-2", chapter_order=1)
        res = self.client.get("/api/library/plans/humility-12-days/?language=sw")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.data["days"][0]["has_modern_edition"])

    def test_plan_days_drop_the_books_own_day_number(self):
        # The plan numbers its days; a devotional's "Day 13 — " would contradict
        # it once a book opens on an introduction. Other numbers stay.
        Chapter.objects.filter(book__slug="humility-2", order=1).update(title="Day 13 — Where You Go")
        Chapter.objects.filter(book__slug="humility-2", order=2).update(title="Psalm 23 — The Shepherd")
        res = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertEqual(
            [d["chapter_title"] for d in res.data["days"]], ["Where You Go", "Psalm 23 — The Shepherd"]
        )
        self.assertEqual(res.data["day_one"]["chapter_title"], "Where You Go")

    def test_plan_day_title_reads_every_content_language(self):
        from .serializers import plan_day_title

        for raw in ("Día 4 — Belleza", "Jour 4 — Belleza", "दिन 4 — Belleza", "ቀን 4 — Belleza",
                    "اليوم 4 — Belleza"):
            self.assertEqual(plan_day_title(raw), "Belleza", raw)
        for kept in ("Day 7", "Daybreak 3 — Light", "Section 3 — Motives", "Introduction: Brave Girls",
                     "Day 3-5 Readings"):
            self.assertEqual(plan_day_title(kept), kept)

    def test_detail_names_each_days_key_verse(self):
        # A devotional opens on its verse, attributed with a dash: that verse is
        # the day's chip. A chapter opening on plain prose gets none, and so does
        # a dash before something that is not a verse.
        Chapter.objects.filter(book__slug="humility-2", order=1).update(
            body_text="“Do not fear, for I have redeemed you.” — Isaiah 43:1 (BSB)\n\nNames matter."
        )
        Chapter.objects.filter(book__slug="humility-2", order=2).update(
            body_text="Humility is the root — Room 3:16 — of every grace. See John 3:16."
        )
        res = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertEqual([d["key_verse"] for d in res.data["days"]], ["Isaiah 43:1", ""])
        # The shelf shows no chips, so it does not pay to fetch the openings.
        lst = self.client.get("/api/library/plans/?language=en")
        self.assertNotIn("days", lst.data[0])

    def test_detail_lists_the_plan_authors(self):
        # Both days read the one book by "am" → one distinct author, linked.
        Author.objects.filter(slug="am").update(photo_url="/portraits/andrew-murray.webp")
        res = self.client.get("/api/library/plans/humility-12-days/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([a["slug"] for a in res.data["authors"]], ["am"])
        self.assertEqual(res.data["authors"][0]["name"], "Andrew Murray")
        # …with the portrait the hero byline draws beside the name.
        self.assertEqual(res.data["authors"][0]["photo_url"], "/portraits/andrew-murray.webp")

    def test_list_exposes_day_one_teaser(self):
        # The card leads with where the plan starts — day 1's book + chapter.
        res = self.client.get("/api/library/plans/?language=en")
        self.assertEqual(
            res.data[0]["day_one"],
            {"book_title": "Humility", "chapter_title": "Ch 1"},
        )

    def test_day_one_null_when_chapter_unresolved(self):
        # A locale where day 1's book isn't translated can't resolve the chapter;
        # the field degrades to null rather than erroring (mirrors covers/detail).
        Plan.objects.create(slug="humility-12-days", language="lg", title="Obwetoowaze")
        PlanDay.objects.create(
            plan=Plan.objects.get(slug="humility-12-days", language="lg"),
            day=1, book_slug="humility-2", chapter_order=1,
        )
        res = self.client.get("/api/library/plans/?language=lg")
        self.assertIsNone(res.data[0]["day_one"])

    def test_seed_plans_idempotent(self):
        call_command("seed_plans")
        call_command("seed_plans")
        self.assertEqual(Plan.objects.filter(slug="humility-12-days").count(), 1)

    def test_seed_plans_rebuilds_a_day_less_plan(self):
        # Simulate a previous run that created the Plan row but died before its
        # PlanDays landed (or an interrupted seed). The reconcile used to report
        # any existing row as "done", leaving it permanently empty; now it's
        # rebuilt with its days.

        plan = Plan.objects.get(slug="humility-12-days", language="en")
        plan.days.all().delete()
        self.assertEqual(plan.days.count(), 0)

        call_command("seed_plans")

        self.assertEqual(
            Plan.objects.filter(slug="humility-12-days", language="en").count(), 1
        )
        rebuilt = Plan.objects.get(slug="humility-12-days", language="en")
        self.assertEqual(rebuilt.days.count(), 2)

    def test_seed_plans_localizes_lg_prose_and_leaves_en(self):

        # humility-2 also exists in Luganda → seed creates a Luganda plan row.
        lg_book = Book.objects.create(
            author=Author.objects.get(slug="am"), slug="humility-2", language="lg", title="Obwetoowaze"
        )
        for i in (1, 2):
            Chapter.objects.create(book=lg_book, order=i, title=f"Ess {i}", body_html="<p>x</p>")
        call_command("seed_plans")

        en = Plan.objects.get(slug="humility-12-days", language="en")
        lg = Plan.objects.get(slug="humility-12-days", language="lg")
        self.assertEqual(en.title, "Humility in 12 Days")  # English row untouched
        self.assertEqual(lg.title, "Obwetoowaze mu Nnaku 12")  # Luganda title
        self.assertTrue(lg.description)  # Luganda description present

    def test_seed_plans_refreshes_stale_english_lg_row(self):
        # A Luganda plan row seeded earlier with English prose (prod's state)
        # is refreshed to Luganda on the next seed run.

        lg_book = Book.objects.create(
            author=Author.objects.get(slug="am"), slug="humility-2", language="lg", title="Obwetoowaze"
        )
        Chapter.objects.create(book=lg_book, order=1, title="Ess 1", body_html="<p>x</p>")
        stale = Plan.objects.create(
            slug="humility-12-days", language="lg", title="Humility in 12 Days", description="old"
        )
        # A real stale row (from an earlier seed run) has its days; give it one so
        # the prose-refresh path runs, not the day-less rebuild.
        PlanDay.objects.create(plan=stale, day=1, book_slug="humility-2", chapter_order=1)
        call_command("seed_plans")
        stale.refresh_from_db()
        self.assertEqual(stale.title, "Obwetoowaze mu Nnaku 12")

    def test_seed_plans_skips_a_language_with_no_prose(self):
        """A book shipping in a new language must NOT publish an English plan.

        This is the #819 defect at its source. `seed_plans` creates a plan row
        per language the source book is published in, so shipping a BOOK is what
        creates the plan — and the prose used to fall back to English, putting
        "Humility in 12 Days" on the Arabic plans page.

        The stand-in language has to be one with no prose for THIS plan. It used
        to be a real locale and moved as each one was translated (Hindi until
        job #1103, Ukrainian until job #811), until every seeded locale had
        prose. So it is now a code with no ``plan_translations`` file at all.
        """

        de_book = Book.objects.create(
            author=Author.objects.get(slug="am"),
            slug="humility-2",
            language="de",
            title="Demut",
        )
        Chapter.objects.create(book=de_book, order=1, title="Eins", body_html="<p>x</p>")
        call_command("seed_plans", verbosity=0)

        self.assertFalse(
            Plan.objects.filter(slug="humility-12-days", language="de").exists(),
            "seed_plans created a German plan with no German prose — it "
            "would render the English title to a German reader.",
        )
        # The languages that DO have prose are unaffected.
        self.assertTrue(Plan.objects.filter(slug="humility-12-days", language="en").exists())

    def test_seed_plans_span_skips_the_bracketing_chapters(self):
        """A devotional's Introduction and Conclusion stay out of its plan, so
        plan day N is the chapter titled "Day N" rather than one off from it."""
        book = Book.objects.create(
            author=Author.objects.get(slug="am"), slug="devotional", language="en", title="D"
        )
        for i in range(1, 6):  # intro, three days, conclusion
            Chapter.objects.create(book=book, order=i, title=f"Ch {i}", body_html="<p>x</p>")
        launch = [("devotional-plan", "devotional", "D", "d", (2, 4))]
        with patch("library.management.commands.seed_plans.LAUNCH_PLANS", launch):
            call_command("seed_plans", verbosity=0)

        days = Plan.objects.get(slug="devotional-plan", language="en").days.all()
        self.assertEqual(
            [(d.day, d.chapter_order) for d in days], [(1, 2), (2, 3), (3, 4)]
        )

    def test_a_new_plan_sorts_after_the_shelf_it_joins(self):
        """On a live DB every older plan already exists, so this run creates
        only the new one — which must not take sort_order 0 and head the shelf."""
        Plan.objects.create(slug="older", language="en", title="Older", sort_order=40)
        # A year-long devotional, in its band at the foot of the shelf.
        Plan.objects.create(slug="a-year", language="en", title="Year", sort_order=100_000)
        book = Book.objects.create(
            author=Author.objects.get(slug="am"), slug="newcomer", language="en", title="N"
        )
        Chapter.objects.create(book=book, order=1, title="One", body_html="<p>x</p>")
        launch = [("newcomer-plan", "newcomer", "N", "n")]
        with patch("library.management.commands.seed_plans.LAUNCH_PLANS", launch):
            call_command("seed_plans", verbosity=0)
        new = Plan.objects.get(slug="newcomer-plan").sort_order
        # After the journeys, still above the devotionals.
        self.assertTrue(40 < new < 100_000, new)

    def test_seed_plans_leaves_an_existing_untranslated_row_alone(self):
        """A row created before this guard keeps its prose; deleting a published
        plan is a bigger decision than a seed step makes on its own."""

        de_book = Book.objects.create(
            author=Author.objects.get(slug="am"), slug="humility-2", language="de", title="Demut"
        )
        Chapter.objects.create(book=de_book, order=1, title="Eins", body_html="<p>x</p>")
        legacy = Plan.objects.create(
            slug="humility-12-days", language="de", title="Humility in 12 Days", description="old"
        )
        PlanDay.objects.create(plan=legacy, day=1, book_slug="humility-2", chapter_order=1)
        call_command("seed_plans", verbosity=0)

        legacy.refresh_from_db()
        self.assertEqual(legacy.title, "Humility in 12 Days")

    def test_seed_plans_deletes_a_retired_plan_in_every_language(self):
        """Dropping a tuple is not enough: the seed only creates and reconciles,
        so a retired plan's rows would stay live without the explicit list."""
        from library.plan_seed import RETIRED_PLANS

        retired = next(iter(RETIRED_PLANS))
        for lang in ("en", "am"):
            plan = Plan.objects.create(slug=retired, language=lang, title="Old")
            PlanDay.objects.create(plan=plan, day=1, book_slug="humility-2", chapter_order=1)
        call_command("seed_plans", verbosity=0)

        self.assertFalse(Plan.objects.filter(slug=retired).exists())
        self.assertFalse(PlanDay.objects.filter(plan__slug=retired).exists())
        # Plans still in the lists are untouched.
        self.assertTrue(Plan.objects.filter(slug="humility-12-days", language="en").exists())


class RetiredPlanTests(TestCase):
    """``RETIRED_PLANS`` and the progress move that goes with it agree."""

    def test_a_retired_slug_never_returns_and_names_live_successors(self):
        from library.plan_seed import RETIRED_PLANS, all_plan_sources

        live = set(all_plan_sources())
        self.assertEqual(sorted(set(RETIRED_PLANS) & live), [])
        self.assertEqual(
            sorted(s for succ in RETIRED_PLANS.values() for s in succ if s not in live), []
        )

    # Scoped to 0032's own slugs: a migration is frozen once it runs, so a later
    # retirement brings its own move rather than editing this one.
    @staticmethod
    def _series_move():
        import importlib

        return importlib.import_module("reading.migrations.0032_move_series_plan_progress")

    def test_the_series_progress_move_follows_retired_plans(self):
        from library.plan_seed import RETIRED_PLANS

        for old, targets in self._series_move().MOVES.items():
            self.assertIn(old, RETIRED_PLANS)
            self.assertEqual(tuple(t for t, _ in targets), RETIRED_PLANS[old], old)

    def test_series_successors_read_every_chapter_of_32_chapter_books(self):
        """The progress move maps (book i, chapter c) to day i * 32 + c, which
        holds only while each series book has chapters 1 … 32 in every language
        it ships in."""
        import json

        from library.content_fixtures import BOOKS_DIR
        from library.plan_seed import CURATED_PLANS

        successors = {t for targets in self._series_move().MOVES.values() for t, _ in targets}
        books = {b for p in CURATED_PLANS if p[0] in successors for b in p[3]}
        bad, seen = [], set()
        for slug in sorted(books):
            for path in sorted(BOOKS_DIR.glob(f"{slug}.*.json")):
                rows = json.loads(path.read_text(encoding="utf-8"))
                orders = sorted(
                    r["fields"]["order"] for r in rows if r["model"] == "library.chapter"
                )
                seen.add(slug)
                if orders != list(range(1, 33)):
                    bad.append(path.name)
        self.assertEqual(seen, books)
        self.assertEqual(bad, [])

    def test_progress_moves_onto_the_successor_numbering(self):
        import datetime
        import importlib

        from django.apps import apps as django_apps
        from django.contrib.auth import get_user_model
        from django.utils import timezone

        from accounts.models import UserProfile
        from reading.models import PlanProgress

        mod = importlib.import_module("reading.migrations.0032_move_series_plan_progress")
        user = get_user_model().objects.create(username="00000000-0000-0000-0000-0000000000b1")
        profile = UserProfile.objects.create(
            user=user, supabase_uid=user.username, email="s@example.com"
        )
        late = timezone.now()
        early = late - datetime.timedelta(days=9)
        PlanProgress.objects.bulk_create(
            PlanProgress(profile=profile, plan_slug=slug, started_at=at, done=done)
            for slug, done, at in [
                ("rooted-book-2-30-days", [1, 30], late),
                ("rooted-book-1-30-days", [1], late),
                ("rooted-three-months-books-1-3", [70], early),  # already on the new plan
                ("rooted-six-months-with-god", [1, 97, 192], late),
                ("sons-of-the-king-book-3-30-days", [5], late),
            ]
        )

        mod.move_progress(django_apps, None)

        got = {p.plan_slug: (p.done, p.started_at) for p in PlanProgress.objects.all()}
        self.assertEqual(
            {k: v[0] for k, v in got.items()},
            {
                # Book 1 day 1 -> 2; Book 2 days 1, 30 -> 34, 63; six-month day 1
                # -> 1; the reader's own day 70 kept.
                "rooted-three-months-books-1-3": [1, 2, 34, 63, 70],
                # six-month days 97 and 192 -> the second half's 1 and 96
                "rooted-three-months-books-4-6": [1, 96],
                # Book 3 day 5 is the plan's 64 + 6
                "sons-of-the-king-three-months": [70],
            },
        )
        self.assertEqual(got["rooted-three-months-books-1-3"][1], early)

    def test_a_saved_retired_plan_becomes_its_successor_saved(self):
        from django.apps import apps as django_apps
        from django.contrib.auth import get_user_model
        from django.utils import timezone

        from accounts.models import UserProfile
        from reading.models import Favorite, Removal

        user = get_user_model().objects.create(username="00000000-0000-0000-0000-0000000000b2")
        profile = UserProfile.objects.create(
            user=user, supabase_uid=user.username, email="f@example.com"
        )
        for slug in ("rooted-six-months-with-god", "sons-of-the-king-book-1-30-days"):
            Favorite.objects.create(profile=profile, kind="plan", slug=slug)
        # The reader had deliberately un-hearted the Sons series plan.
        Removal.objects.create(
            profile=profile, domain="favorite", kind="plan",
            slug="sons-of-the-king-three-months", removed_at=timezone.now(),
        )

        self._series_move().move_favorites(django_apps, None)

        self.assertEqual(
            sorted(Favorite.objects.values_list("slug", flat=True)),
            ["rooted-three-months-books-1-3", "rooted-three-months-books-4-6"],
        )
        # Old hearts are tombstoned, so a stale device cannot merge them back.
        self.assertEqual(
            set(Removal.objects.filter(domain="favorite").values_list("slug", flat=True)),
            {
                "rooted-six-months-with-god",
                "sons-of-the-king-book-1-30-days",
                "sons-of-the-king-three-months",
            },
        )


class PlanArticleDayTests(TestCase):
    """A curated plan can read articles between its book chapters."""

    MIXED = [
        (
            "mixed",
            "Mixed",
            "Books and articles.",
            [
                article("what-is-grace"),
                chapters("humility-2", 2, 3),
                article("what-is-faith"),
            ],
        )
    ]

    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="am", name="Andrew Murray")
        for lang in ("en", "de"):
            book = Book.objects.create(
                author=author, slug="humility-2", language=lang, title=f"Humility {lang}"
            )
            for i in (1, 2, 3):
                Chapter.objects.create(
                    book=book, order=i, title=f"Ch {i}", body_html=body_of(100)
                )
        for slug in ("what-is-grace", "what-is-faith"):
            Article.objects.create(
                slug=slug, language="en", h1=slug.replace("-", " "), body_html=body_of(50)
            )
        # German has the book and only ONE of the two articles.
        Article.objects.create(
            slug="what-is-grace", language="de", h1="Was ist Gnade?", body_html=body_of(50)
        )

    def _seed(self, translations=None):
        with (
            patch("library.management.commands.seed_plans.LAUNCH_PLANS", []),
            patch("library.management.commands.seed_plans.CURATED_PLANS", self.MIXED),
            patch(
                "library.management.commands.seed_plans.plan_translations",
                lambda: translations or {},
            ),
        ):
            call_command("seed_plans", verbosity=0)

    def test_seed_interleaves_articles_with_a_chapter_span(self):
        self._seed()
        days = Plan.objects.get(slug="mixed", language="en").days.all()
        self.assertEqual(
            [(d.day, d.book_slug, d.chapter_order, d.article_slug) for d in days],
            [
                (1, "", None, "what-is-grace"),
                (2, "humility-2", 2, ""),
                (3, "humility-2", 3, ""),
                (4, "", None, "what-is-faith"),
            ],
        )

    def test_seed_skips_a_language_missing_an_article(self):
        # No English fallback: German has the book and prose, but not every
        # article, so it gets no plan rather than a hole in the middle of one.
        prose = {"de": {"mixed": {"title": "Gemischt", "description": "x"}}}
        self._seed(prose)
        self.assertFalse(Plan.objects.filter(slug="mixed", language="de").exists())
        Article.objects.create(
            slug="what-is-faith", language="de", h1="Was ist Glaube?", body_html=body_of(50)
        )
        self._seed(prose)
        self.assertEqual(Plan.objects.get(slug="mixed", language="de").days.count(), 4)

    def test_seed_skips_an_edition_whose_span_does_not_resolve(self):
        # German numbers the book differently (no chapter 3): the span would
        # leave a hole, so the language gets no plan rather than a short one.
        Article.objects.create(
            slug="what-is-faith", language="de", h1="Was ist Glaube?", body_html=body_of(50)
        )
        Chapter.objects.filter(book__language="de", order=3).delete()
        self._seed({"de": {"mixed": {"title": "Gemischt", "description": "x"}}})
        self.assertFalse(Plan.objects.filter(slug="mixed", language="de").exists())
        self.assertTrue(Plan.objects.filter(slug="mixed", language="en").exists())

    def test_api_resolves_article_days(self):
        self._seed()
        res = self.client.get("/api/library/plans/mixed/?language=en")
        self.assertEqual(res.status_code, 200)
        first, second = res.data["days"][:2]
        self.assertEqual(first["article_slug"], "what-is-grace")
        self.assertIsNone(first["chapter_order"])
        self.assertEqual(first["chapter_title"], "what is grace")
        self.assertEqual(first["book_title"], "")
        self.assertEqual(first["word_count"], 50)
        self.assertFalse(first["has_modern_edition"])
        self.assertEqual(second["article_slug"], "")
        self.assertEqual(second["chapter_title"], "Ch 2")
        # Minutes count the articles too; covers and authors are the books only.
        self.assertEqual(res.data["total_words"], 300)
        self.assertEqual([c["slug"] for c in res.data["covers"]], ["humility-2"])
        self.assertEqual([a["slug"] for a in res.data["authors"]], ["am"])
        lst = self.client.get("/api/library/plans/?language=en")
        self.assertEqual(
            lst.data[0]["day_one"], {"book_title": "", "chapter_title": "what is grace"}
        )

    def test_a_day_is_exactly_one_of_a_chapter_or_an_article(self):
        from django.db import IntegrityError, transaction

        plan = Plan.objects.create(slug="p", language="en", title="P")
        bad = [
            {"book_slug": "humility-2", "chapter_order": 1, "article_slug": "what-is-grace"},
            {},
            {"book_slug": "humility-2"},
            {"article_slug": "what-is-grace", "chapter_order": 1},
        ]
        for i, fields in enumerate(bad, start=1):
            with self.subTest(fields=fields), self.assertRaises(IntegrityError):
                with transaction.atomic():
                    PlanDay.objects.create(plan=plan, day=i, **fields)


class PlanReadingDayTests(TestCase):
    """A curated plan's day can read a run of one book's chapters (Bible in a
    Year): one PlanDay with ``chapter_count``, titled and timed for the run."""

    RUNS = [
        (
            "runs",
            "Runs",
            "Several chapters a day.",
            [*readings("genesis", (3, 1), 2), reading("exodus", 1, 2)],
        )
    ]

    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="owb", name="Open Word Bible")
        for slug, title, n in (("genesis", "Genesis", 5), ("exodus", "Exodus", 2)):
            book = Book.objects.create(author=author, slug=slug, language="en", title=title)
            for i in range(1, n + 1):
                Chapter.objects.create(
                    book=book, order=i, title=f"{title} {i}", body_html=body_of(100)
                )

    def _seed(self):
        with (
            patch("library.management.commands.seed_plans.LAUNCH_PLANS", []),
            patch("library.management.commands.seed_plans.DAILY_PLANS", []),
            patch("library.management.commands.seed_plans.CURATED_PLANS", self.RUNS),
        ):
            call_command("seed_plans", verbosity=0)

    def test_seed_builds_one_day_per_run(self):
        self._seed()
        days = Plan.objects.get(slug="runs", language="en").days.all()
        self.assertEqual(
            [(d.day, d.book_slug, d.chapter_order, d.chapter_count) for d in days],
            [(1, "genesis", 2, 3), (2, "genesis", 5, 1), (3, "exodus", 1, 2)],
        )
        self.assertEqual(list(days[0].chapter_orders), [2, 3, 4])

    def test_seed_skips_a_run_that_does_not_resolve(self):
        Chapter.objects.filter(book__slug="genesis", order=3).delete()
        self._seed()
        self.assertFalse(Plan.objects.filter(slug="runs").exists())

    def test_api_titles_and_times_the_run(self):
        self._seed()
        res = self.client.get("/api/library/plans/runs/?language=en")
        first, second, third = res.data["days"]
        self.assertEqual(first["chapter_count"], 3)
        self.assertEqual(first["chapter_title"], "Genesis 2\u20134")
        self.assertEqual(first["word_count"], 300)
        self.assertEqual(second["chapter_title"], "Genesis 5")
        self.assertEqual(third["chapter_title"], "Exodus 1\u20132")
        self.assertEqual(res.data["total_words"], 600)
        lst = self.client.get("/api/library/plans/?language=en")
        self.assertEqual(
            lst.data[0]["day_one"], {"book_title": "Genesis", "chapter_title": "Genesis 2\u20134"}
        )

    def test_a_day_of_no_chapters_is_refused(self):
        with self.assertRaises(ValueError):
            readings("genesis", (3, 0, 1))

    def test_a_run_title_names_the_span(self):
        from .serializers import plan_run_title

        self.assertEqual(plan_run_title("Psalm 1", "Psalm 8"), "Psalms 1\u20138")
        self.assertEqual(plan_run_title("Genesis 49", "Genesis 50"), "Genesis 49\u201350")
        self.assertEqual(plan_run_title("Preface", "Chapter 2"), "Preface \u2013 Chapter 2")

    def test_only_a_plain_chapter_day_reads_several(self):
        from django.db import IntegrityError, transaction

        plan = Plan.objects.create(slug="p", language="en", title="P")
        bad = [
            {"article_slug": "a", "chapter_count": 2},
            {"book_slug": "genesis", "chapter_order": 1, "entry_date": "01-01", "chapter_count": 2},
            {"book_slug": "genesis", "chapter_order": 1, "chapter_count": 0},
        ]
        for i, fields in enumerate(bad, start=1):
            with self.subTest(fields=fields), self.assertRaises(IntegrityError):
                with transaction.atomic():
                    PlanDay.objects.create(plan=plan, day=i, **fields)
        PlanDay.objects.create(plan=plan, day=9, book_slug="genesis", chapter_order=1, chapter_count=3)


class TopicTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="am", name="Andrew Murray")
        # Two works, both English + one with a Swahili translation.
        for slug, title in (("humility-2", "Humility"), ("prayer", "On Prayer Book")):
            b = Book.objects.create(author=author, slug=slug, language="en", title=title)
            Chapter.objects.create(book=b, order=1, title="One", body_html="<p>hello there</p>")
        Book.objects.create(author=author, slug="humility-2", language="sw", title="Unyenyekevu")

        self.topic = Topic.objects.create(slug="prayer", title="On Prayer", description="Pray.")
        # Curated order deliberately reversed vs. alphabetical, so ordering is testable.
        TopicBook.objects.create(topic=self.topic, book_slug="prayer", sort_order=0)
        TopicBook.objects.create(topic=self.topic, book_slug="humility-2", sort_order=1)
        TopicTranslation.objects.create(
            topic=self.topic, language="sw", title="Kuhusu Maombi"
        )
        # A topic with no member present in English → hidden from the EN shelf.
        empty = Topic.objects.create(slug="empty", title="Empty", sort_order=1)
        TopicBook.objects.create(topic=empty, book_slug="does-not-exist")
        # An unpublished topic is never listed.
        Topic.objects.create(slug="draft", title="Draft", is_published=False, sort_order=2)

    def test_list_localizes_and_hides_empty_and_unpublished(self):
        res = self.client.get("/api/library/topics/?language=en")
        self.assertEqual(res.status_code, 200)
        slugs = [t["slug"] for t in res.data]
        self.assertEqual(slugs, ["prayer"])  # empty + draft excluded
        self.assertEqual(res.data[0]["title"], "On Prayer")
        self.assertEqual(res.data[0]["book_count"], 2)

    def test_list_localized_title_falls_back_per_language(self):
        res = self.client.get("/api/library/topics/?language=sw")
        self.assertEqual(res.status_code, 200)
        # Swahili has a translation for the title...
        self.assertEqual(res.data[0]["title"], "Kuhusu Maombi")
        # ...but only humility-2 exists in Swahili, so the shelf shows one book.
        self.assertEqual(res.data[0]["book_count"], 1)

    def test_covers_carry_sermons_when_a_language_has_no_books(self):
        """A shelf whose members in this language are sermons still has art.

        `TopicListView` lists a topic that has books OR sermons, but `covers`
        only ever drew books — so a Spanish reader met a card reading
        "0 books · 5 sermons" above an empty band. It never showed in English,
        where every topic has at least three books; it showed in every other
        language, because sermon translation has outrun book translation.
        """
        author = Author.objects.get(slug="am")
        shelf = Topic.objects.create(slug="the-call", title="The Call", sort_order=3)
        TopicBook.objects.create(topic=shelf, book_slug="prayer")  # English only
        for i, slug in enumerate(("come-in", "free-grace")):
            Sermon.objects.create(
                author=author, slug=slug, language="sw", title=slug, body_html="<p>x</p>"
            )
            TopicSermon.objects.create(topic=shelf, sermon_slug=slug, sort_order=i)
        TopicTranslation.objects.create(topic=shelf, language="sw", title="Mwito")

        res = self.client.get("/api/library/topics/?language=sw")
        card = next(t for t in res.data if t["slug"] == "the-call")
        self.assertEqual(card["book_count"], 0)
        self.assertEqual(card["sermon_count"], 2)
        self.assertEqual(
            [(c["kind"], c["slug"]) for c in card["covers"]],
            [("sermon", "come-in"), ("sermon", "free-grace")],
            "a shelf with only sermons in this language must still carry tiles",
        )
        # ShelfCard draws a sermon tile as its passage monogram.
        self.assertIn("scripture_ref", card["covers"][0])
        # The rule that actually broke: the listing rule and the drawing rule
        # live in different files and neither mentions the other. Anything the
        # endpoint returns has to have something to draw.
        for other in res.data:
            self.assertTrue(
                other["covers"],
                f"{other['slug']}: listed with {other['book_count']} books and "
                f"{other['sermon_count']} sermons, but nothing to draw",
            )

    def test_list_carries_the_localized_epigraph_ref(self):
        """The /topics card badge wears the epigraph as a monogram, so the LIST
        sends `scripture_ref` — localized, with no English fallback: a locale
        with no translated epigraph gets "" and the card keeps its emblem."""
        author = Author.objects.get(slug="am")
        shelf = Topic.objects.create(
            slug="the-call", title="The Call", sort_order=3, scripture_ref="Matthew 11:28"
        )
        Sermon.objects.create(
            author=author, slug="come-in", language="sw", title="x", body_html="<p>x</p>"
        )
        TopicSermon.objects.create(topic=shelf, sermon_slug="come-in", sort_order=0)
        TopicBook.objects.create(topic=shelf, book_slug="prayer")
        TopicTranslation.objects.create(topic=shelf, language="sw", title="Mwito")

        def ref(language):
            res = self.client.get(f"/api/library/topics/?language={language}")
            return next(t for t in res.data if t["slug"] == "the-call")["scripture_ref"]

        self.assertEqual(ref("en"), "Matthew 11:28")
        self.assertEqual(ref("sw"), "")

    def test_covers_put_books_first_and_cap_the_fan(self):
        """Books fill the fan, sermons take what is left, four tiles at most.

        Books first so a shelf that can fill the band with covers looks exactly
        as it did before sermons joined; the fan holds four because that is what
        `.cover-fan` lays out before it overflows.
        """
        author = Author.objects.get(slug="am")
        for i in range(3):
            Sermon.objects.create(
                author=author, slug=f"s{i}", language="en", title=f"S{i}", body_html="<p>x</p>"
            )
            TopicSermon.objects.create(topic=self.topic, sermon_slug=f"s{i}", sort_order=i)

        res = self.client.get("/api/library/topics/?language=en")
        covers = next(t for t in res.data if t["slug"] == "prayer")["covers"]
        self.assertEqual(
            [(c["kind"], c["slug"]) for c in covers],
            [("book", "prayer"), ("book", "humility-2"), ("sermon", "s0"), ("sermon", "s1")],
            "books first in curated order, sermons after, four tiles at most",
        )

    def test_detail_returns_members_in_curated_order(self):
        res = self.client.get("/api/library/topics/prayer/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([b["slug"] for b in res.data["books"]], ["prayer", "humility-2"])
        # Book cards carry their chapter counts (annotation wired through).
        self.assertEqual(res.data["books"][0]["chapter_count"], 1)

    def test_detail_unpublished_is_404(self):
        self.assertEqual(self.client.get("/api/library/topics/draft/").status_code, 404)

    def test_detail_lists_distinct_authors(self):
        # Both member books are by "am" → one distinct author on the shelf.
        res = self.client.get("/api/library/topics/prayer/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([a["slug"] for a in res.data["authors"]], ["am"])
        self.assertEqual(res.data["authors"][0]["name"], "Andrew Murray")

    def test_detail_related_topics_by_shared_books(self):
        # A second published, translated shelf that shares a book with "prayer".
        other = Topic.objects.create(
            slug="deeper-life", title="The Deeper Life", sort_order=3
        )
        TopicBook.objects.create(topic=other, book_slug="humility-2")
        res = self.client.get("/api/library/topics/prayer/?language=en")
        self.assertEqual(res.status_code, 200)
        related = [t["slug"] for t in res.data["related_topics"]]
        self.assertEqual(related, ["deeper-life"])
        # A shelf that shares no book (its only member doesn't exist) is not related.
        self.assertNotIn("empty", related)

    def test_book_detail_lists_its_topics(self):
        res = self.client.get("/api/library/books/prayer/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["topics"], [{"slug": "prayer", "title": "On Prayer"}])

    def test_books_list_carries_topic_chips(self):
        # The shelf endpoint attaches each book's published topics (for the
        # topic filter) — both members here belong to the one topic.
        res = self.client.get("/api/library/books/?language=en")
        self.assertEqual(res.status_code, 200)
        by_slug = {b["slug"]: b for b in res.data}
        chip = [{"slug": "prayer", "title": "On Prayer"}]
        self.assertEqual(by_slug["prayer"]["topics"], chip)
        self.assertEqual(by_slug["humility-2"]["topics"], chip)

    def test_books_list_topic_chips_localize(self):
        res = self.client.get("/api/library/books/?language=sw")
        by_slug = {b["slug"]: b for b in res.data}
        self.assertEqual(
            by_slug["humility-2"]["topics"], [{"slug": "prayer", "title": "Kuhusu Maombi"}]
        )

    def test_author_detail_lists_topics(self):
        # The author page surfaces the topical shelves the author appears in.
        res = self.client.get("/api/library/authors/am/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["topics"], [{"slug": "prayer", "title": "On Prayer"}])

    def test_author_topics_localize(self):
        res = self.client.get("/api/library/authors/am/?language=sw")
        self.assertEqual(res.data["topics"], [{"slug": "prayer", "title": "Kuhusu Maombi"}])

    def test_author_topics_include_sermon_membership(self):
        # A topic reachable only via one of the author's sermons still shows.
        Sermon.objects.create(
            author=Author.objects.get(slug="am"), slug="on-waiting", language="en",
            title="On Waiting", body_html="<p>Wait on God.</p>",
        )
        waiting = Topic.objects.create(slug="waiting", title="On Waiting", sort_order=3)
        TopicSermon.objects.create(topic=waiting, sermon_slug="on-waiting")
        res = self.client.get("/api/library/authors/am/?language=en")
        slugs = {t["slug"] for t in res.data["topics"]}
        self.assertEqual(slugs, {"prayer", "waiting"})

    def test_seed_topics_idempotent_and_upserts_membership(self):
        call_command("seed_topics")
        call_command("seed_topics")
        self.assertEqual(Topic.objects.filter(slug="prayer").count(), 1)
        # The seed's curated prayer membership includes the-inner-chamber.
        self.assertTrue(
            TopicBook.objects.filter(
                topic__slug="prayer", book_slug="the-inner-chamber"
            ).exists()
        )

    def test_seed_topics_removes_a_member_topic_seed_dropped(self):
        # Membership used to be add-only: #2872 took the copyright-blocked
        # grace-for-grace-2 off two shelves, and its rows stayed live.
        call_command("seed_topics", verbosity=0)
        topic = Topic.objects.get(slug="prayer")
        TopicBook.objects.create(topic=topic, book_slug="dropped-book", sort_order=99)
        TopicSermon.objects.create(topic=topic, sermon_slug="dropped-sermon")
        call_command("seed_topics", verbosity=0)
        self.assertFalse(TopicBook.objects.filter(book_slug="dropped-book").exists())
        self.assertFalse(TopicSermon.objects.filter(sermon_slug="dropped-sermon").exists())
        # ...while every member topic_seed still lists survives.
        self.assertTrue(
            TopicBook.objects.filter(topic=topic, book_slug="the-inner-chamber").exists()
        )

    def test_seed_topics_refreshes_the_english_title_and_description(self):
        call_command("seed_topics", verbosity=0)
        topic = Topic.objects.get(slug="prayer")
        want = (topic.title, topic.description, topic.sort_order)
        Topic.objects.filter(pk=topic.pk).update(
            title="Stale", description="Stale blurb.", sort_order=999
        )
        call_command("seed_topics", verbosity=0)
        topic.refresh_from_db()
        self.assertEqual((topic.title, topic.description, topic.sort_order), want)

    def test_every_translated_language_covers_every_topic(self):
        """A translated language must cover every topic that isn't translation-pending.

        There is no English fallback: a topic missing from a language's file is
        omitted from that language's shelf list entirely. So a partial language
        silently ships a partial set of shelves — the same discipline as the
        per-language glossaries, which are pinned the same way. Reads
        ``data/topic_translations/<lang>.json`` through the loader.

        The one sanctioned exception is ``TRANSLATION_PENDING`` (topic_seed): a
        newly-added shelf ships live in English while the translation queue works
        through it, so its absence from a language is allowed. Everything else is
        still pinned — no prose for an unknown slug, and every non-pending shelf
        present in every language — and a pending shelf that HAS been translated
        must still be well-formed.
        """
        from library.management.commands.seed_topics import TOPICS
        from library.topic_seed import TRANSLATION_PENDING
        from library.topic_translations import topic_translations

        slugs = {t[0] for t in TOPICS}
        required = slugs - TRANSLATION_PENDING
        for lang, per_topic in topic_translations().items():
            with self.subTest(language=lang):
                present = set(per_topic)
                self.assertEqual(
                    present - slugs,
                    set(),
                    f"{lang}: prose for a slug that names no topic",
                )
                self.assertEqual(
                    required - present,
                    set(),
                    f"{lang}: missing shelves that are not translation-pending",
                )
                for slug, pair in per_topic.items():
                    title, description = pair
                    self.assertTrue(title.strip(), f"{lang}/{slug}: empty title")
                    self.assertTrue(
                        description.strip(), f"{lang}/{slug}: empty description"
                    )

    def test_seed_topics_reverts_a_deleted_scripture_entry(self):
        """Removing an entry's scripture object un-ships the verse on redeploy.

        The files are authoritative in BOTH directions. The additive version of
        this upsert only wrote scripture when present, so a reviewer deleting a
        wrong verse from the language file would find it still rendering after
        every future deploy — while translate_topic's own success message
        promised the opposite.
        """

        call_command("seed_topics", verbosity=0)
        lg = TopicTranslation.objects.get(topic__slug="prayer", language="lg")
        self.assertTrue(lg.scripture_text)  # lg ships a verse for prayer

        from library import topic_translations as tt

        edited = copy.deepcopy(tt.raw_topic_translations())
        edited["lg"]["prayer"].pop("scripture")
        with mock.patch(
            "library.topic_translations.raw_topic_translations", return_value=edited
        ):
            call_command("seed_topics", verbosity=0)

        lg.refresh_from_db()
        self.assertEqual((lg.scripture_ref, lg.scripture_text), ("", ""))
        self.assertTrue(lg.title)  # the prose survives; only the verse reverts

    def test_seed_topics_translates_every_advertised_language(self):
        """es, sw, lg and pt all get real shelves — not English ones, and not none.

        Guards the regression this batch fixed: before these translations landed,
        /es and /sw had six shelves whose titles were English, and closing that
        leak emptied both pages until the prose existed.
        """

        call_command("seed_topics")
        topic = Topic.objects.get(slug="deeper-life")
        english = topic.title_for("en")
        for lang in ("es", "sw", "lg", "pt"):
            with self.subTest(language=lang):
                title = topic.title_for(lang)
                self.assertTrue(title, f"{lang}: no translated title")
                self.assertNotEqual(title, english, f"{lang}: title is the English")
                self.assertTrue(topic.is_translated_into(lang))

    def test_seed_topics_populates_lg_translations(self):

        call_command("seed_topics")
        topic = Topic.objects.get(slug="prayer")
        # An lg TopicTranslation is upserted, and it differs from the English.
        self.assertEqual(topic.title_for("en"), "On Prayer")
        self.assertEqual(topic.title_for("lg"), "Ku Kusaba")
        self.assertTrue(topic.description_for("lg"))
        self.assertNotEqual(topic.description_for("lg"), topic.description_for("en"))
        # Idempotent: a second run doesn't duplicate the translation row.
        call_command("seed_topics")
        self.assertEqual(
            TopicTranslation.objects.filter(topic=topic, language="lg").count(), 1
        )


class TopicQaTests(TestCase):
    """`Topic.qa` — editorial Questions & Answers, localized via `qa_for` like the
    prose fields, exposed under the unified serializer key `qa`."""

    def setUp(self):
        self.topic = Topic.objects.create(
            slug="prayer",
            title="On Prayer",
            qa=[
                {"question": "What is it?", "answer": "Prayer."},
                {"question": "Why pray?", "answer": "Because."},
            ],
        )
        TopicTranslation.objects.create(
            topic=self.topic,
            language="sw",
            title="Maombi",
            qa=[{"question": "Ni nini?", "answer": "Maombi."}],
        )
        # A locale translated for its title but carrying no Q&A of its own.
        TopicTranslation.objects.create(topic=self.topic, language="fr", title="Prière")

    def test_qa_for_returns_the_english_set_on_the_base_row(self):
        self.assertEqual(self.topic.qa_for("en")[0]["question"], "What is it?")

    def test_qa_for_returns_the_translated_set(self):
        self.assertEqual(
            self.topic.qa_for("sw"), [{"question": "Ni nini?", "answer": "Maombi."}]
        )

    def test_qa_for_a_locale_without_a_set_is_empty_not_english(self):
        # No English fallback — a reader never sees an English Q&A on a localized
        # page — unless a coverage surface asks for it explicitly.
        self.assertEqual(self.topic.qa_for("fr"), [])
        self.assertEqual(self.topic.qa_for("fr", fallback=True), self.topic.qa)

    def test_detail_serializer_exposes_qa_localized(self):
        from library.serializers import TopicDetailSerializer

        en = TopicDetailSerializer(self.topic, context={"language": "en"}).data
        self.assertEqual(len(en["qa"]), 2)
        fr = TopicDetailSerializer(self.topic, context={"language": "fr"}).data
        self.assertEqual(fr["qa"], [])


class AdminLanguageTopicsTests(TestCase):
    """The admin language page's topic lists — present vs hidden."""

    def setUp(self):
        self.client = APIClient()
        for i, (slug, title) in enumerate(
            [("prayer", "On Prayer"), ("holy-spirit", "The Holy Spirit")]
        ):
            Topic.objects.create(
                slug=slug, title=title, description="d", is_published=True, sort_order=i
            )
        TopicTranslation.objects.create(
            topic=Topic.objects.get(slug="prayer"),
            language="sw",
            title="Kuhusu Maombi",
            description="d",
        )

    def _get(self, code):

        with patch("accounts.permissions.RequireCapability.has_permission", return_value=True):
            return self.client.get(f"/api/admin/languages/{code}/")

    def test_present_and_todo_split_by_translated_title(self):
        res = self._get("sw")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([t["slug"] for t in res.data["topics"]], ["prayer"])
        # The translated title is shown, not the English one.
        self.assertEqual(res.data["topics"][0]["title"], "Kuhusu Maombi")
        self.assertEqual([t["slug"] for t in res.data["todo"]["topics"]], ["holy-spirit"])

    def test_english_lists_every_shelf_and_has_no_todo(self):
        res = self._get("en")
        self.assertEqual(
            [t["slug"] for t in res.data["topics"]], ["prayer", "holy-spirit"]
        )
        self.assertEqual(res.data["todo"]["topics"], [])


class RetireDuplicateBookMigrationTests(TestCase):
    """Migration 0210 unpublishes the retired book and moves its plan days onto
    the same lessons of the successor, keeping their day numbers."""

    def test_unpublishes_and_moves_plan_days(self):
        import importlib

        from django.apps import apps

        migration = importlib.import_module("library.migrations.0210_retire_lord_teach_us_to_pray_2")
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        for lang in ("en", "fr"):
            Book.objects.create(
                author=author, slug="lord-teach-us-to-pray-2", language=lang, title="Lord"
            )
        school = Book.objects.create(author=author, slug="school-of-prayer", language="en", title="S")
        for i in range(1, 6):
            Chapter.objects.create(book=school, order=i, title=f"L{i}", body_html="<p>x</p>")
        plans = {}
        for lang in ("en", "fr"):  # fr has no school-of-prayer here: left alone
            plans[lang] = Plan.objects.create(slug="school-of-prayer", language=lang, title="F")
            for d in (1, 2, 3, 4):
                PlanDay.objects.create(
                    plan=plans[lang], day=d, book_slug="lord-teach-us-to-pray-2", chapter_order=d
                )
            PlanDay.objects.create(plan=plans[lang], day=5, book_slug="prevailing-prayer", chapter_order=1)

        migration.retire(apps, None)

        self.assertFalse(Book.objects.filter(slug="lord-teach-us-to-pray-2", is_published=True).exists())
        self.assertEqual(Book.objects.filter(slug="lord-teach-us-to-pray-2").count(), 2)
        self.assertEqual(
            list(plans["en"].days.order_by("day").values_list("day", "book_slug", "chapter_order")),
            [(1, "school-of-prayer", 2), (2, "school-of-prayer", 3), (3, "school-of-prayer", 4),
             (4, "school-of-prayer", 5), (5, "prevailing-prayer", 1)],
        )
        self.assertEqual(
            set(plans["fr"].days.values_list("book_slug", flat=True)),
            {"lord-teach-us-to-pray-2", "prevailing-prayer"},
        )

    def _plan_on_retired(self, lang, school_orders, published=True):
        import importlib

        from django.apps import apps

        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        school = Book.objects.create(
            author=author, slug="school-of-prayer", language=lang, title="S", is_published=published
        )
        for i in school_orders:
            Chapter.objects.create(book=school, order=i, title=f"L{i}", body_html="<p>x</p>")
        plan = Plan.objects.create(slug="school-of-prayer", language=lang, title="F")
        for d in (1, 2, 3, 4):
            PlanDay.objects.create(plan=plan, day=d, book_slug="lord-teach-us-to-pray-2", chapter_order=d)
        importlib.import_module("library.migrations.0210_retire_lord_teach_us_to_pray_2").retire(apps, None)
        return set(plan.days.values_list("book_slug", flat=True))

    def test_a_plan_moves_whole_or_not_at_all(self):
        # The successor lacks lesson 4 (its chapter 5): no day moves, not days 1-3.
        self.assertEqual(self._plan_on_retired("es", (1, 2, 3, 4)), {"lord-teach-us-to-pray-2"})

    def test_an_unpublished_successor_takes_no_days(self):
        self.assertEqual(
            self._plan_on_retired("pt", (1, 2, 3, 4, 5), published=False), {"lord-teach-us-to-pray-2"}
        )


class ChapterHeadingTests(TestCase):
    """The day list names a Bible chapter by its first section heading."""

    def test_reads_the_first_heading_wherever_the_chapter_reaches_it(self):
        from library.serializers import chapter_heading

        self.assertEqual(
            chapter_heading("<h3>The Sermon on the Mount</h3><p>Seeing the crowds…</p>"),
            "The Sermon on the Mount",
        )
        self.assertEqual(
            chapter_heading('<p><sup class="v">1</sup>When Jesus had finished…</p><h3>John’s question</h3>'),
            "John’s question",
        )
        self.assertEqual(chapter_heading("<h3>Salt &amp; light</h3>"), "Salt & light")

    def test_none_without_a_plain_heading(self):
        from library.serializers import chapter_heading

        self.assertEqual(chapter_heading("<p>No heading here.</p>"), "")
        self.assertEqual(chapter_heading("<h3>Held <em>markup</em></h3>"), "")
        self.assertEqual(chapter_heading(""), "")


class PlanWeekVerseTests(TestCase):
    """A plan's weekly verses come from that week's own readings."""

    def test_the_new_testament_year_has_one_verse_in_each_week_of_five(self):
        from library.plan_seed import NEW_TESTAMENT_GOSPELS_WOVEN, PLAN_WEEK_VERSES
        from library.scripture import lookup

        first_day, day = {}, 1
        for slug, count in NEW_TESTAMENT_GOSPELS_WOVEN:
            first_day[slug] = day
            day += count
        picks = PLAN_WEEK_VERSES["new-testament-gospels-woven"]
        self.assertEqual(len(picks), 52)
        for week, (slug, reference) in enumerate(picks, start=1):
            with self.subTest(reference=reference):
                chapter = int(reference.rsplit(" ", 1)[1].split(":")[0])
                on = first_day[slug] + chapter - 1
                self.assertEqual((on - 1) // 5 + 1, week)
                found = lookup(reference)
                self.assertTrue(found and found.get("verses"), reference)
