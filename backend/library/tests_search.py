"""Search: the query path, its facets and scopes, the stored vectors behind it, and the log it writes.

Postgres FTS is the production path and CI runs this suite on Postgres as well
as SQLite, so a change here is exercised against the engine that actually
serves it."""

from unittest import mock, skipUnless
from unittest.mock import patch  # noqa: E402

from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient

from . import search as search_module
from .models import (
    Article,
    Author,
    AuthorTranslation,
    Book,
    Chapter,
    ChapterCitation,
    Language,
    Plan,
    SearchClickLog,
    SearchQueryLog,
    Sermon,
    Topic,
    TopicBook,
    TopicSermon,
    TopicTranslation,
)
from .search import search_library


class SearchTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        book = Book.objects.create(
            author=author, slug="humility", language="en", title="Humility"
        )
        Chapter.objects.create(
            book=book,
            order=1,
            title="The Glory of the Creature",
            body_html="<p>Humility is the place of entire dependence on God.</p>",
        )
        Chapter.objects.create(
            book=book,
            order=2,
            title="The Secret of Redemption",
            body_html="<p>Pride must die in you, or nothing of heaven can live in you.</p>",
        )
        unpublished = Book.objects.create(
            author=author, slug="hidden", language="en", title="Hidden", is_published=False
        )
        Chapter.objects.create(
            book=unpublished, order=1, title="X", body_html="<p>dependence secret</p>"
        )
        spurgeon = Author.objects.create(slug="charles-h-spurgeon", name="Charles H. Spurgeon")
        Sermon.objects.create(
            author=spurgeon,
            slug="the-ravens-cry",
            language="en",
            title="The Ravens' Cry",
            scripture_ref="Psalm 147:9",
            body_html="<p>He gives to the beast his food, and to the young ravens which cry.</p>",
        )
        Sermon.objects.create(
            author=spurgeon,
            slug="hidden-sermon",
            language="en",
            title="Hidden Sermon",
            body_html="<p>ravens unpublished</p>",
            is_published=False,
        )
        Topic.objects.create(
            slug="prayer",
            title="Prayer",
            description="Classics on communion with God.",
            is_published=True,
        )
        Plan.objects.create(
            slug="thirty-days",
            language="en",
            title="Thirty Days of Humility",
            description="A month with Andrew Murray.",
            is_published=True,
        )
        Article.objects.create(
            slug="how-to-forgive",
            language="en",
            h1="How to Forgive Someone Who Hurt You",
            # A distinctive keyword that appears ONLY in the SEO meta_title, so a
            # test can prove that field is searchable on its own.
            meta_title="Reconciliation: a keyword-led title",
            description="A short guide to forgiveness, drawn from the classics.",
            body_html="<p>Forgiveness begins where the wound is deepest.</p>",
            is_published=True,
        )
        Article.objects.create(
            slug="draft-article",
            language="en",
            h1="Unpublished Forgiveness Draft",
            description="Not for readers yet.",
            body_html="<p>draft</p>",
            is_published=False,
        )

    def search(self, q, language="en"):
        res = self.client.get(f"/api/library/search/?q={q}&language={language}")
        self.assertEqual(res.status_code, 200)
        return res.data["results"]

    def test_finds_body_text_with_highlight_markers(self):
        results = self.search("dependence")
        self.assertEqual(len(results), 1)
        hit = results[0]
        self.assertEqual(hit["book_slug"], "humility")
        self.assertEqual(hit["chapter_order"], 1)
        self.assertIn("⟦dependence⟧", hit["snippet"])

    def test_hits_carry_iso_date_for_newest_sort(self):
        # Every hit exposes a YYYY-MM-DD date (chapters borrow their book's) so
        # the client can offer a "newest" sort. A book match and a chapter match:
        results = self.search("humility")
        self.assertTrue(results)
        for hit in results:
            self.assertIn("date", hit)
            self.assertRegex(hit["date"], r"^\d{4}-\d{2}-\d{2}$")

    def test_short_query_returns_nothing(self):
        res = self.client.get("/api/library/search/?q=a")
        self.assertEqual(res.data["results"], [])

    def test_an_overlong_query_is_trimmed_not_refused(self):
        # The search box caps a query at 200 characters (SEARCH_MAX_CHARS); a
        # longer one reaching the API is trimmed to the same length.
        res = self.client.get("/api/library/search/?q=" + "dependence " * 40)
        self.assertEqual(res.status_code, 200)
        self.assertLessEqual(len(res.data["query"]), 200)

    def test_unpublished_books_excluded(self):
        slugs = {r["book_slug"] for r in self.search("dependence")}
        self.assertNotIn("hidden", slugs)

    def test_language_filter(self):
        self.assertEqual(self.search("dependence", language="fr"), [])

    def test_no_html_in_snippets(self):
        for hit in self.search("pride"):
            self.assertNotIn("<", hit["snippet"])

    def test_sermons_included_with_type(self):
        results = self.search("ravens")
        sermon_hits = [r for r in results if r["type"] == "sermon"]
        self.assertEqual(len(sermon_hits), 1)
        hit = sermon_hits[0]
        self.assertEqual(hit["sermon_slug"], "the-ravens-cry")
        self.assertEqual(hit["scripture_ref"], "Psalm 147:9")
        self.assertIn("ravens", hit["snippet"])

    def test_unpublished_sermons_excluded(self):
        slugs = {r.get("sermon_slug") for r in self.search("ravens")}
        self.assertNotIn("hidden-sermon", slugs)

    def test_chapter_hits_typed(self):
        results = self.search("dependence")
        self.assertEqual(results[0]["type"], "chapter")

    def test_book_entity_hit(self):
        hits = [r for r in self.search("Humility") if r["type"] == "book"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["book_slug"], "humility")
        self.assertEqual(hits[0]["author_name"], "Andrew Murray")
        # The thumbnail's type: a plate ground carries no words, so the row
        # needs what BookCover sets over it (library/cover_face.py).
        cover = hits[0]["cover"]
        self.assertEqual((cover["slug"], cover["language"]), ("humility", "en"))
        self.assertEqual(cover["author"]["name"], "Andrew Murray")

    def test_author_entity_hit(self):
        hits = [r for r in self.search("Murray") if r["type"] == "author"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["author_slug"], "andrew-murray")

    def test_topic_entity_hit(self):
        hits = [r for r in self.search("Prayer") if r["type"] == "topic"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["topic_slug"], "prayer")

    def test_plan_entity_hit(self):
        hits = [r for r in self.search("Thirty") if r["type"] == "plan"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["plan_slug"], "thirty-days")

    def test_article_entity_hit(self):
        # An article is a navigational hit — title + snippet, no author/cover.
        hits = [r for r in self.search("Forgive") if r["type"] == "article"]
        self.assertEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual(hit["article_slug"], "how-to-forgive")
        self.assertEqual(hit["article_title"], "How to Forgive Someone Who Hurt You")
        # The snippet is the standfirst; no author_name/cover keys on the row.
        self.assertNotIn("author_name", hit)
        self.assertNotIn("cover_url", hit)

    def test_article_matches_meta_title(self):
        # The keyword-led SEO meta_title is searchable on its own — guards the
        # `meta_title` term in _pg_vector("article") / _lite_q("article") against
        # a silent drop (a field in the vector that no test exercised is exactly
        # how the topic vector once went wrong on the reader's path).
        hits = [r for r in self.search("Reconciliation") if r["type"] == "article"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["article_slug"], "how-to-forgive")

    def test_article_matches_description(self):
        # Matches the standfirst, not just the headline (the SEO body an article
        # answers a query with). No HTML leaks from body_html into the snippet.
        hits = [r for r in self.search("forgiveness") if r["type"] == "article"]
        self.assertEqual(len(hits), 1)
        self.assertNotIn("<", hits[0]["snippet"])

    def test_unpublished_article_excluded(self):
        slugs = {r.get("article_slug") for r in self.search("Forgiveness")}
        self.assertNotIn("draft-article", slugs)

    def test_article_absent_for_other_language(self):
        # Articles are per-language rows with no English fallback, so an
        # English-only article must not surface for a non-English query — the
        # per-language filter is the whole of the English gating.
        hits = [
            r for r in self.search("Forgive", language="es") if r["type"] == "article"
        ]
        self.assertEqual(hits, [])

    def test_article_type_page(self):
        # The "show more of this type" path returns article hits too, so the
        # facet chip a reader clicks lands on a real page rather than an empty one.
        res = self.client.get("/api/library/search/?q=Forgive&type=article&language=en")
        self.assertEqual(res.status_code, 200)
        slugs = {r["article_slug"] for r in res.data["results"]}
        self.assertEqual(slugs, {"how-to-forgive"})

    def test_article_counted_in_totals(self):
        # count_by_type sees articles, so the merged list can report the real
        # per-type total behind the sample it shows.
        res = self._raw("Forgive")
        self.assertEqual(res["totals"].get("article"), 1)

    def test_entities_lead_over_passages(self):
        # A book/author/topic/plan match should rank above raw body-text hits.
        results = self.search("Humility")
        self.assertIn(results[0]["type"], {"book", "author", "topic", "plan"})

    def test_unpublished_author_excluded(self):
        # An author with nothing published in the language shouldn't surface.
        Author.objects.create(slug="ghost", name="Ghost Humility Writer")
        slugs = {r.get("author_slug") for r in self.search("Humility")}
        self.assertNotIn("ghost", slugs)

    def test_biography_only_author_is_found_where_the_bio_reads(self):
        # A writer whose own works are in copyright has only our biography —
        # in English, plus a French translation here. Readers search for them by
        # name (and misspell it), so the bio makes them findable in each language
        # it reads in, exactly as it puts them on that language's Biographies
        # shelf; a language with no bio still doesn't show them.
        kuhlman = Author.objects.create(
            slug="kathryn-kuhlman", name="Kathryn Kuhlman",
            bio="An American evangelist.", bio_html="<p>An American evangelist.</p>",
        )
        AuthorTranslation.objects.create(
            author=kuhlman, language="fr", bio="Une évangéliste américaine."
        )

        def authors(q, language):
            return [
                r["author_slug"] for r in self.search(q, language) if r["type"] == "author"
            ]

        self.assertEqual(authors("Kuhlman", "en"), ["kathryn-kuhlman"])
        self.assertEqual(authors("kulman", "fr"), ["kathryn-kuhlman"])
        self.assertEqual(authors("Kuhlman", "pt"), [])
        # Too far from her name to be found as typed (only "kulman" matches a
        # word of it), it is near enough for the did-you-mean.
        self.assertEqual(search_module.suggest("katherine kulman", "fr"), "Kathryn Kuhlman")
        # Found by name, but there is nothing of hers here to search inside.
        self.assertIsNone(search_module.scope_entry(("author", "kathryn-kuhlman"), "fr"))

    def test_imprint_is_not_an_author_hit_but_its_books_are_found(self):
        # A house byline is not a person: no "Author" row for it, while its
        # books stay searchable (the imprint's own shelf is /originals).
        imprint = Author.objects.create(
            slug="ochorus-originals", name="Ochorus Originals", is_imprint=True
        )
        book = Book.objects.create(
            author=imprint, slug="a-hidden-fire", language="en", title="A Hidden Fire"
        )
        Chapter.objects.create(book=book, order=1, title="One", body_html="<p>Kampala</p>")
        self.assertNotIn(
            "ochorus-originals",
            {r.get("author_slug") for r in self.search("Ochorus") if r["type"] == "author"},
        )
        books = [r for r in self.search("Hidden Fire") if r["type"] == "book"]
        self.assertEqual([b["book_slug"] for b in books], ["a-hidden-fire"])

    def _raw(self, q, language="en"):
        res = self.client.get("/api/library/search/", {"q": q, "language": language})
        self.assertEqual(res.status_code, 200)
        return res.data

    def test_suggests_on_misspelled_title(self):
        # One slip ("humilty") is corrected in the search itself
        # (tests_search_typos); a further one still gets a did-you-mean.
        data = self._raw("humiltee")
        self.assertEqual(data["results"], [])
        self.assertEqual(data.get("suggestion", "").lower(), "humility")

    def test_misspelled_author_surname_finds_the_author(self):
        # Once a did-you-mean; a misspelt surname now finds the person outright
        # (library/people.py), so there is nothing to suggest.
        data = self._raw("Spurgen")
        authors = [h for h in data["results"] if h["type"] == "author"]
        self.assertEqual([a["author_slug"] for a in authors], ["charles-h-spurgeon"])

    def test_suggests_word_from_article_title(self):
        # Article h1 words feed the did-you-mean vocabulary, so a misspelt one
        # resolves — the same guarantee the book/author suggestions carry.
        data = self._raw("sumone")
        self.assertEqual(data["results"], [])
        self.assertEqual(data.get("suggestion", "").lower(), "someone")

    def test_no_suggestion_when_results_found(self):
        data = self._raw("Humility")
        self.assertTrue(data["results"])
        self.assertNotIn("suggestion", data)

    def test_no_suggestion_for_gibberish(self):
        data = self._raw("zxqwvbn")
        self.assertEqual(data["results"], [])
        self.assertNotIn("suggestion", data)

    @skipUnless(connection.vendor == "postgresql", "Postgres-only FTS path")
    def test_postgres_stemming_and_ranking(self):
        # "depend" should stem-match "dependence" under the english config.
        results = self.search("depend")
        self.assertTrue(results)
        self.assertIn("⟦", results[0]["snippet"])


class ScriptureSearchTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        a = Author.objects.create(slug="cs", name="Charles Spurgeon")
        Sermon.objects.create(
            author=a,
            slug="new-birth",
            language="en",
            title="The New Birth",
            scripture_ref="John 3:14-21",
            body_html="<p>You must be born from above.</p>",
        )
        Sermon.objects.create(
            author=a,
            slug="the-vine",
            language="en",
            title="The True Vine",
            scripture_ref="John 15:1-8",
            body_html="<p>Abide in me and bear much fruit.</p>",
        )

    def search(self, q, language="en"):
        res = self.client.get("/api/library/search/", {"q": q, "language": language})
        self.assertEqual(res.status_code, 200)
        return res.data["results"]

    def test_verse_inside_range_matches(self):
        # John 3:16 falls inside John 3:14-21 — matched by verse overlap, not text.
        slugs = {r.get("sermon_slug") for r in self.search("John 3:16")}
        self.assertIn("new-birth", slugs)
        self.assertNotIn("the-vine", slugs)

    def test_abbreviated_reference_matches(self):
        slugs = {r.get("sermon_slug") for r in self.search("Jn 3:16")}
        self.assertIn("new-birth", slugs)

    def test_chapter_reference_matches(self):
        slugs = {r.get("sermon_slug") for r in self.search("John 15")}
        self.assertIn("the-vine", slugs)
        self.assertNotIn("new-birth", slugs)

    def test_non_reference_query_uses_text_only(self):
        # A normal word query still works and pulls in nothing by verse logic.
        slugs = {r.get("sermon_slug") for r in self.search("abide")}
        self.assertIn("the-vine", slugs)

    def test_reference_hit_not_duplicated(self):
        # A sermon found by both text and verse overlap appears once.
        results = [r for r in self.search("John 15:1") if r.get("sermon_slug") == "the-vine"]
        self.assertEqual(len(results), 1)

    def test_ranked_order_is_the_scan_order_not_the_databases(self):
        """Winners are fetched with one ``pk__in`` query, which returns rows in
        whatever order the database likes — they have to be put back into the
        (sort_order, title) order the scan chose.

        Asserted on the function rather than through ``search_library``: end to
        end, "John 15" also matches both sermons' ``scripture_ref`` by full text,
        so on Postgres they arrive via the text path and the scripture path never
        ranks them at all. (SQLite's icontains fallback behaves differently,
        which is exactly the kind of difference an end-to-end order assertion
        would be pinning by accident.)
        """
        cs = Author.objects.get(slug="cs")
        Sermon.objects.create(
            author=cs, slug="fruit", language="en", title="A Sermon On Fruit",
            scripture_ref="John 15:5", sort_order=0, body_html="<p>Much fruit.</p>",
        )
        Sermon.objects.filter(slug="the-vine").update(sort_order=1)

        eligible = Sermon.objects.filter(is_published=True, language="en")
        hits = search_module._scripture_sermon_hits("John 15", eligible, [])
        self.assertEqual([h["sermon_slug"] for h in hits], ["fruit", "the-vine"])

        # And the scan's order wins over the database's, not the reverse: flip
        # sort_order and the same two rows come back the other way round.
        Sermon.objects.filter(slug="fruit").update(sort_order=2)
        hits = search_module._scripture_sermon_hits("John 15", eligible, [])
        self.assertEqual([h["sermon_slug"] for h in hits], ["the-vine", "fruit"])

    def test_reference_scan_does_not_load_every_sermon_body(self):
        # The reference test needs one short field per sermon, and only the
        # winners' text is ever shown. Iterating full instances dragged every
        # published sermon's body_html and tsvector into memory to read
        # scripture_ref off each — per keystroke, once the reader typed a digit.
        from django.test.utils import CaptureQueriesContext

        eligible = Sermon.objects.filter(is_published=True, language="en")
        with CaptureQueriesContext(connection) as captured:
            hits = search_module._scripture_sermon_hits("John 3:16", eligible, [])
        self.assertEqual([h["sermon_slug"] for h in hits], ["new-birth"])
        self.assertEqual(
            [q["sql"] for q in captured.captured_queries if "body_html" in q["sql"]],
            [],
            "the scripture scan still pulls sermon bodies out of the database",
        )


ROM_8 = 45008000  # BBBCCCVVV base for Romans 8
ROM_8_28 = 45008028


class ScripturePageHitTests(TestCase):
    """The scripture HUB page as a navigational search hit — a reference query's
    lead result, above the sermons and chapters that treat the passage."""

    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="a", name="A")
        self.book = Book.objects.create(
            author=author, slug="b", language="en", title="B"
        )
        # Five DISTINCT chapters each cite Romans 8:28. That clears the verse
        # floor (5) for the verse page and, a fortiori, the chapter floor (3).
        for order in range(1, 6):
            ch = Chapter.objects.create(
                book=self.book, order=order, title=f"Ch {order}", body_html="<p>x</p>"
            )
            ChapterCitation.objects.create(
                chapter=ch,
                ref_text="Romans 8:28",
                start_verse_id=ROM_8_28,
                end_verse_id=ROM_8_28,
            )

    def _raw(self, q, **params):
        res = self.client.get(
            "/api/library/search/", {"q": q, "language": "en", **params}
        )
        self.assertEqual(res.status_code, 200)
        return res.data

    def _scripture(self, q, **params):
        return [r for r in self._raw(q, **params)["results"] if r["type"] == "scripture"]

    def test_verse_query_leads_with_the_verse_page(self):
        data = self._raw("Romans 8:28")
        scr = [r for r in data["results"] if r["type"] == "scripture"]
        self.assertEqual(len(scr), 1)
        hit = scr[0]
        self.assertEqual(
            (hit["book_slug"], hit["chapter"], hit["verse"]), ("romans", 8, 28)
        )
        self.assertEqual(hit["reference"], "Romans 8:28")
        # The passage hub leads the merged list, above the chapters that cite it.
        self.assertEqual(data["results"][0]["type"], "scripture")

    def test_chapter_only_query_gives_the_chapter_page(self):
        scr = self._scripture("Romans 8")
        self.assertEqual(len(scr), 1)
        self.assertIsNone(scr[0]["verse"])
        self.assertEqual(scr[0]["reference"], "Romans 8")

    def test_non_reference_query_has_no_scripture_hit(self):
        self.assertEqual(self._scripture("grace"), [])

    def test_unqualified_reference_has_no_page(self):
        # Nothing cites Romans 9, so it never earned a page — no dead-link hit.
        self.assertEqual(self._scripture("Romans 9"), [])

    def test_not_surfaced_for_non_english(self):
        # Scripture pages are English-only; the hit must not appear for /es.
        self.assertEqual(self._scripture("Romans 8:28", language="es"), [])

    def test_not_surfaced_inside_a_scope(self):
        # A global hub, not something inside "search within this book".
        self.assertEqual(self._scripture("Romans 8:28", **{"in": "book:b"}), [])

    def test_type_page_returns_the_scripture_hit(self):
        # Selecting the Scripture facet fetches ?type=scripture — it must return
        # the hit rather than a blank list.
        res = self._raw("Romans 8:28", type="scripture")
        self.assertEqual(
            [(r["book_slug"], r["chapter"], r["verse"]) for r in res["results"]],
            [("romans", 8, 28)],
        )


@skipUnless(connection.vendor == "postgresql", "Stored search vectors are Postgres-only")
class StoredSearchVectorTests(TestCase):
    """The stored tsvector machinery (library/fts.py + migrations 0040/0041).

    Only runs on the Postgres CI leg / prod-shaped databases — SQLite search
    never reads search_vector.
    """

    def setUp(self):
        self.author = Author.objects.create(slug="john-wesley", name="John Wesley")
        self.book = Book.objects.create(
            author=self.author, slug="perfection", language="en",
            title="A Plain Account of Christian Perfection",
        )
        self.chapter = Chapter.objects.create(
            book=self.book, order=1, title="The Circumcision of the Heart",
            body_html="<p>Prayer is the lifting up of the heart to God.</p>",
        )
        self.sermon = Sermon.objects.create(
            author=self.author, slug="the-almost-christian", language="en",
            title="The Almost Christian", scripture_ref="Acts 26:28",
            body_html="<p>He runs the race that is set before him.</p>",
        )

    def _search(self, q, language="en"):
        from .search import search_library

        return search_library(q, language)

    def test_save_populates_vectors(self):
        self.chapter.refresh_from_db()
        self.sermon.refresh_from_db()
        self.assertIsNotNone(self.chapter.search_vector)
        self.assertIsNotNone(self.sermon.search_vector)

    def test_gin_indexes_exist(self):
        expected = {
            f"library_{table}_search_vector_gin"
            for table in ("chapter", "sermon", "book", "plan", "article")
        }
        with connection.cursor() as cur:
            cur.execute(
                "SELECT indexname FROM pg_indexes WHERE indexname = ANY(%s)",
                [list(expected)],
            )
            names = {row[0] for row in cur.fetchall()}
        self.assertEqual(names, expected)

    # --- Books, plans, articles (migration 0207) ------------------------------

    def _hits(self, q, kind, language="en"):
        return [h for h in self._search(q, language) if h["type"] == kind]

    def test_a_young_reader_edition_ranks_below_its_full_text(self):
        # "grace" listed All of Grace (For Teens) above All of Grace: the
        # retelling's short, plain title vector outscored the classic's.
        spurgeon = Author.objects.create(slug="spurgeon", name="C. H. Spurgeon")
        Book.objects.create(author=spurgeon, slug="all-of-grace", language="en",
                            title="All of Grace", subtitle="An Earnest Word to Those Seeking Salvation",
                            description="Spurgeon's plain presentation of the gospel.")
        Book.objects.create(author=spurgeon, slug="all-of-grace-teens", language="en",
                            title="All of Grace (For Teens)",
                            description="Salvation is all of grace: free grace, for nothing.")
        slugs = [h["book_slug"] for h in self._hits("grace", "book")]
        self.assertLess(slugs.index("all-of-grace"), slugs.index("all-of-grace-teens"), slugs)
        # Asked for by name, the teens edition is not held back.
        teens = [h["book_slug"] for h in self._hits("grace for teens", "book")]
        self.assertEqual(teens[0], "all-of-grace-teens", teens)

    def test_entity_vectors_are_populated_on_save(self):
        plan = Plan.objects.create(slug="p", language="en", title="Perfect Love")
        article = Article.objects.create(
            slug="a", language="en", h1="On Perfect Love", body_html="<p>x</p>"
        )
        for model, pk in ((Book, self.book.pk), (Plan, plan.pk), (Article, article.pk)):
            vector = model.objects.filter(pk=pk).values_list("search_vector", flat=True).get()
            self.assertIsNotNone(vector, model.__name__)

    def test_stored_entity_vectors_equal_the_query_time_ones(self):
        # The stored vectors replace ones search built per request; recall and
        # ranking stay unchanged only while the two are the same tsvector. This
        # pins fts's SQL to the SearchVector expressions it replaced.
        from django.contrib.postgres.search import SearchVector

        Plan.objects.create(slug="p", language="fr", title="Amour parfait",
                            description="Un mois avec Wesley.")
        Article.objects.create(slug="a", language="es", h1="Sobre el amor",
                               meta_title="Amor perfecto", description="Una guía.",
                               body_html="<p>x</p>")
        self.book.subtitle = "As Believed and Taught"
        self.book.description = "Wesley's account of entire sanctification."
        self.book.save()

        def sv(field, weight, config):
            return SearchVector(field, weight=weight, config=config)

        cases = {
            Book: lambda c: sv("title", "A", c) + sv("subtitle", "A", c)
            + sv("author__name", "B", c) + sv("description", "C", c),
            Plan: lambda c: sv("title", "A", c) + sv("description", "C", c),
            Article: lambda c: sv("h1", "A", c) + sv("meta_title", "A", c)
            + sv("description", "C", c),
        }
        from .fts import config_for

        for model, vector in cases.items():
            for row in model.objects.all():
                stored, built = (
                    model.objects.filter(pk=row.pk)
                    .annotate(built=vector(config_for(row.language)))
                    .values_list("search_vector", "built")
                    .get()
                )
                self.assertEqual(stored, built, f"{model.__name__} {row.slug}")

    def test_book_vector_follows_a_description_edit(self):
        self.assertFalse(self._hits("sanctification", "book"))
        self.book.description = "On entire sanctification."
        self.book.save()
        self.assertTrue(self._hits("sanctification", "book"))

    def test_scoped_save_of_an_unrelated_field_keeps_the_vector(self):
        # A cover or sort-order save writes only that column: with the vector
        # deferred by the manager it can't put a stale one back, and the
        # skipped refresh can't blank it.
        book = Book.objects.get(pk=self.book.pk)
        book.sort_order = 7
        book.save(update_fields=["sort_order"])
        self.assertTrue(self._hits("perfection", "book"))

    def test_author_rename_cascades_into_book_vectors(self):
        self.author.name = "Juan Wesley"
        self.author.save()
        self.assertTrue(self._hits("juan", "book"))

    def test_backfill_fills_entity_rows_loaded_without_save(self):
        # bulk_create bypasses save(), like loaddata does on deploy.
        Plan.objects.bulk_create([Plan(slug="zeal", language="en", title="Zeal")])
        self.assertFalse(self._hits("zeal", "plan"))
        call_command("backfill_search_vectors", verbosity=0)
        self.assertTrue(self._hits("zeal", "plan"))

    def test_book_rows_leave_the_vector_out_unless_asked(self):
        # Books are loaded whole across the site; the vector is read only in SQL.
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as ctx:
            list(Book.objects.all())
            list(Plan.objects.all())
            list(Article.objects.all())
            # A lazy FK load goes through the BASE manager, not `objects`.
            Chapter.objects.only("book_id").get(pk=self.chapter.pk).book  # noqa: B018
            # The reader's main endpoint, which joins its book via select_related.
            res = APIClient().get(f"/api/library/books/{self.book.slug}/chapters/1/")
        self.assertEqual(res.status_code, 200)
        for query in ctx.captured_queries:
            self.assertNotIn("search_vector", query["sql"])

    # --- Index use ------------------------------------------------------------

    def test_stored_vector_matches_never_scan_every_chapter(self):
        # The planner prices a sequential scan by the heap alone, not the
        # TOASTed vectors beside it, and so preferred scanning every chapter to
        # using the GIN index. _index_scans is what overrides that. (Which index
        # wins depends on the table's size: on this near-empty one the planner
        # may go through book_id instead — either is fine; the full scan isn't.)
        from .fts import search_query

        matched = search_module._base_querysets("en")["chapter"].filter(
            search_vector=search_query("prayer", "en")
        )
        sql, params = matched.query.sql_with_params()
        with search_module._index_scans("en"), connection.cursor() as cur:
            cur.execute("EXPLAIN " + sql, params)
            plan = "\n".join(row[0] for row in cur.fetchall())
        self.assertNotIn("Seq Scan on library_chapter", plan)

    def test_index_scans_restores_the_setting(self):
        def seqscan():
            with connection.cursor() as cur:
                cur.execute("SELECT current_setting('enable_seqscan')")
                return cur.fetchone()[0]

        before = seqscan()
        with search_module._index_scans("en"):
            self.assertEqual(seqscan(), "off")
        # The test runs inside a transaction, where SET LOCAL would otherwise
        # outlive the block — exactly the case the restore exists for.
        self.assertEqual(seqscan(), before)

    def test_author_name_baked_into_passage_vectors(self):
        # Recall parity with the old query-time vector: an author-name term
        # ANDed with a body term must still match the passage row itself.
        chapter_hits = [h for h in self._search("wesley prayer") if h["type"] == "chapter"]
        self.assertTrue(chapter_hits)
        sermon_hits = [h for h in self._search("wesley race") if h["type"] == "sermon"]
        self.assertTrue(sermon_hits)

    def test_english_config_stems(self):
        # body says "runs"; english config stems "running" to match it.
        hits = [h for h in self._search("running") if h["type"] == "sermon"]
        self.assertTrue(hits)

    def test_arabic_config_stems(self):
        # The body says المؤمنين (believers, genitive); a reader types the
        # nominative المؤمنون. `simple` indexes each as its own word and misses;
        # the `arabic` config reduces both to the same stem.
        book = Book.objects.create(
            author=self.author, slug="perfection", language="ar", title="الكمال المسيحي",
        )
        Chapter.objects.create(
            book=book, order=1, title="صلاة",
            body_html="<p>صلاة المؤمنين ترفع القلب إلى الله.</p>",
        )
        hits = [h for h in self._search("المؤمنون", "ar") if h["type"] == "chapter"]
        self.assertTrue(hits)

    def test_backfill_covers_fixture_loaded_rows(self):

        # bulk_create bypasses save(), like loaddata does on deploy.
        Chapter.objects.bulk_create([
            Chapter(book=self.book, order=2, title="On Zeal",
                    body_html="<p>x</p>", body_text="Let zeal be guided by knowledge."),
        ])
        self.assertFalse(
            any(h["type"] == "chapter" and "zeal" in h["snippet"].lower()
                for h in self._search("zeal"))
        )
        call_command("backfill_search_vectors", verbosity=0)
        self.assertTrue(
            any(h["type"] == "chapter" for h in self._search("zeal"))
        )

    def test_author_rename_cascades_into_work_vectors(self):
        # Author.save() ripples the new name into chapter + sermon vectors.
        self.author.name = "Juan Wesley"
        self.author.save()
        self.assertTrue(
            any(h["type"] == "chapter" for h in self._search("juan prayer"))
        )
        self.assertTrue(
            any(h["type"] == "sermon" for h in self._search("juan race"))
        )

    def test_book_retitle_cascades_into_chapter_vectors(self):
        self.book.title = "A Candid Account"
        self.book.save()
        self.assertTrue(
            any(h["type"] == "chapter" for h in self._search("candid prayer"))
        )

    def test_backfill_all_refreshes_after_save_bypassing_rename(self):

        # A queryset.update() rename bypasses the save cascade — vectors go
        # stale (documented edge)…
        # One word, so the any-word fallback for a two-word miss (see
        # UnansweredSearchTests) can't find the chapter by its other word.
        Author.objects.filter(pk=self.author.pk).update(name="Juan Wesley")
        self.assertFalse(
            any(h["type"] == "chapter" for h in self._search("juan"))
        )
        # …and --all is the documented remedy.
        call_command("backfill_search_vectors", "--all", verbosity=0)
        self.assertTrue(
            any(h["type"] == "chapter" for h in self._search("juan"))
        )


@skipUnless(connection.vendor == "postgresql", "SearchHeadline snippets are Postgres-only")
class SnippetWindowTests(TestCase):
    """Snippets are cut from a window around the match point (search._Snippet),
    not ts_headline over the whole body — and still mark every query word."""

    # Far past the window, so a snippet found here proves the window moved.
    FILLER = "<p>" + "And the people went on their way to the city. " * 600 + "</p>"

    def setUp(self):
        author = Author.objects.create(slug="j-c-ryle", name="J. C. Ryle")
        self.book = Book.objects.create(author=author, slug="holiness", language="en",
                                        title="Holiness")

    def chapter(self, order, body_html):
        return Chapter.objects.create(book=self.book, order=order, title=f"Chapter {order}",
                                      body_html=body_html)

    def snippet(self, q):
        [hit] = [h for h in search_library(q, "en") if h["type"] == "chapter"]
        return hit["snippet"]

    def test_a_match_deep_in_a_long_body_is_highlighted(self):
        self.chapter(1, self.FILLER + "<p>Prayer is the breath of the soul.</p>")
        self.assertIn("⟦Prayer⟧ is the breath", self.snippet("prayer"))

    def test_the_window_is_found_by_the_stem(self):
        self.chapter(1, self.FILLER + "<p>He runs the race set before him.</p>")
        self.assertIn("⟦runs⟧", self.snippet("running"))

    def test_a_word_whose_stem_is_not_its_prefix_is_found_as_typed(self):
        # english stems "holy" to "holi", which never occurs in the text.
        self.chapter(1, self.FILLER + "<p>Be ye holy, for I am holy.</p>")
        self.assertIn("⟦holy⟧", self.snippet("holy"))

    def test_the_window_starts_at_a_word_not_inside_one(self):
        # "lord" occurs early inside "landlord"; the real match is far past it.
        self.chapter(1, "<p>The landlord came.</p>" + self.FILLER
                     + "<p>The Lord is my shepherd.</p>")
        self.assertIn("⟦Lord⟧ is my shepherd", self.snippet("lord"))

    def test_a_window_holding_the_whole_query_is_used(self):
        # "Christ" is early and alone; the point (where BOTH words have first
        # appeared) is at "Faith", and the window there holds the whole query.
        self.chapter(1, "<p>Christ alone.</p>" + self.FILLER
                     + "<p>Faith in Christ unites the soul to him.</p>")
        snippet = self.snippet("faith christ")
        self.assertIn("⟦Faith⟧ in ⟦Christ⟧", snippet)

    def test_a_window_without_the_whole_query_falls_back_to_the_body(self):
        # Each word first appears alone, far apart, so the window at the point
        # holds only "Christ"; the passage satisfying the query is further on,
        # and only the whole-body headline finds it.
        self.chapter(1, "<p>Faith.</p>" + self.FILLER + "<p>Christ.</p>" + self.FILLER
                     + "<p>Faith in Christ unites the soul to him.</p>")
        self.assertIn("⟦Faith⟧ in ⟦Christ⟧", self.snippet("faith christ"))

    def test_a_late_form_of_a_word_does_not_move_the_window(self):
        # "holy" is early, its stem's other form ("holiness") late: the point is
        # each word's EARLIEST form, so the early passage serves.
        self.chapter(1, "<p>Be holy. The Spirit came.</p>" + self.FILLER
                     + "<p>Holiness.</p>")
        self.assertIn("⟦holy⟧. The ⟦Spirit⟧", self.snippet("holy spirit"))

    def test_the_window_holds_whole_words_only(self):
        # The window starts mid-filler; its first, cut word must not show.
        self.chapter(1, self.FILLER + "<p>Prayer is the breath of the soul.</p>")
        first = self.snippet("prayer").lstrip("…").split()[0]
        self.assertIn(first, {"And", "the", "people", "went", "on", "their", "way",
                              "to", "city.", "⟦Prayer⟧"})

    def test_a_body_without_the_words_still_gets_a_snippet(self):
        # Matched through the author's name only: no first match, whole body.
        self.chapter(1, "<p>Holiness is the image of God in the soul.</p>")
        self.assertIn("Holiness is the image", self.snippet("ryle"))


class PositiveWordsTests(SimpleTestCase):
    """The words a snippet window looks for (fts.positive_words): read with the
    same tokeniser as the query itself, so the two can't disagree."""

    def test_exclusions_and_or_are_not_looked_for(self):
        from .fts import positive_words

        self.assertEqual(positive_words("joy OR peace or love -sin", "en"),
                         ["joy", "peace", "love"])

    def test_punctuation_splits_words_as_the_query_does(self):
        from .fts import positive_words

        self.assertEqual(positive_words("Spurgeon-like, faith.", "en"),
                         ["Spurgeon", "like", "faith"])

    def test_korean_words_lose_a_particle_as_the_query_does(self):
        from .fts import positive_words

        self.assertEqual(positive_words("은혜를, 받는", "ko"), ["은혜", "받는"])


class SermonBookFacetTests(TestCase):
    def test_scripture_book_derivation(self):
        from .scripture import book_of

        self.assertEqual(book_of("Malachi 3:6"), ("Malachi", 39))
        self.assertEqual(book_of("1 Peter 2:7"), ("1 Peter", 60))
        self.assertIsNone(book_of("Malaki 3:6"))  # localized ref: facet-less
        self.assertIsNone(book_of(""))

    def test_sermon_list_carries_book_facet(self):
        from rest_framework.test import APIClient

        author = Author.objects.create(slug="s", name="S")
        Sermon.objects.create(
            author=author, slug="x", language="en", title="X",
            scripture_ref="Malachi 3:6", body_html="<p>w</p>",
        )
        res = APIClient().get("/api/library/sermons/?language=en")
        row = next(r for r in res.data if r["slug"] == "x")
        self.assertEqual(row["scripture_book"], "Malachi")
        self.assertEqual(row["scripture_book_order"], 39)

    def test_sermon_list_carries_created_at(self):
        # The Atom feed orders newest-first by when a work was added; the sermon
        # list must expose created_at for that (books already do).
        from rest_framework.test import APIClient

        author = Author.objects.create(slug="s", name="S")
        Sermon.objects.create(
            author=author, slug="x", language="en", title="X", body_html="<p>w</p>"
        )
        res = APIClient().get("/api/library/sermons/?language=en")
        row = next(r for r in res.data if r["slug"] == "x")
        self.assertIn("created_at", row)
        self.assertTrue(row["created_at"])


class SearchLogTests(TestCase):
    """The anonymous search-query log + its admin analytics endpoint."""

    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        book = Book.objects.create(
            author=author, slug="humility", language="en", title="Humility"
        )
        Chapter.objects.create(
            book=book, order=1, title="The Glory of the Creature",
            body_html="<p>Humility is the place of entire dependence on God.</p>",
        )

    def search(self, q, language="en"):
        return self.client.get(f"/api/library/search/?q={q}&language={language}")

    def test_search_is_logged(self):
        res = self.search("humility")
        self.assertEqual(res.status_code, 200)
        row = SearchQueryLog.objects.get()
        self.assertEqual(row.query, "humility")
        self.assertEqual(row.language, "en")
        self.assertGreater(row.result_count, 0)
        self.assertFalse(row.suggested)

    def test_zero_result_query_logged_with_suggestion_flag(self):
        res = self.search("humiltee")  # typo → did-you-mean fires
        self.assertEqual(res.status_code, 200)
        # Pin the behaviour, not the implementation: the typo must actually
        # produce a hint, and the log row must record that it did.
        self.assertIn("suggestion", res.data)
        row = SearchQueryLog.objects.get()
        self.assertEqual(row.result_count, 0)
        self.assertTrue(row.suggested)

    def test_short_query_not_logged(self):
        self.search("h")
        self.assertEqual(SearchQueryLog.objects.count(), 0)

    def test_logging_failure_never_breaks_search(self):

        with patch.object(
            SearchQueryLog.objects, "create", side_effect=RuntimeError("db down")
        ):
            res = self.search("humility")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["results"])

    def test_typing_on_retires_the_fragments(self):
        # Search-as-you-type logs every pause. Only the search the reader
        # finished counts; the keystrokes on the way are kept but hidden, so a
        # prefix that matched nothing isn't a fake zero-result.
        for q in ("hum", "humil", "Humility"):
            self.search(q)
        self.assertEqual(
            list(SearchQueryLog.objects.values_list("query", flat=True)), ["Humility"]
        )
        self.assertEqual(
            sorted(SearchQueryLog.all_rows.filter(superseded=True).values_list("query", flat=True)),
            ["hum", "humil"],
        )

    def test_only_an_extension_in_the_same_language_and_window_supersedes(self):
        from datetime import timedelta

        from django.utils import timezone

        self.search("grace", language="es")  # another language
        old = SearchQueryLog.objects.create(query="hum", language="en", result_count=0)
        SearchQueryLog.objects.filter(pk=old.pk).update(
            created_at=timezone.now() - timedelta(minutes=5)
        )  # a separate search minutes ago
        self.search("humbly")  # not an extension of "humility" below
        self.search("humility")
        self.assertEqual(
            sorted(SearchQueryLog.objects.values_list("query", flat=True)),
            ["grace", "hum", "humbly", "humility"],
        )

    def test_logged_query_has_its_spacing_normalised(self):
        self.client.get("/api/library/search/", {"q": "  behold   the lamb ", "language": "en"})
        self.assertEqual(SearchQueryLog.objects.get().query, "behold the lamb")

    def test_the_migration_backfills_existing_fragments(self):
        import importlib

        from django.apps import apps

        rows = [
            SearchQueryLog.objects.create(query=q, language="en", result_count=0)
            for q in ("pra", "pray", "prayer", "grace")
        ]
        SearchQueryLog.all_rows.update(superseded=False)  # as if logged before the field
        importlib.import_module(
            "library.migrations.0174_searchquerylog_superseded"
        ).mark_fragments(apps, None)
        self.assertEqual(
            sorted(SearchQueryLog.objects.values_list("query", flat=True)), ["grace", "prayer"]
        )
        self.assertEqual(SearchQueryLog.all_rows.count(), len(rows))

    def test_superseded_rows_are_pruned_too(self):
        from datetime import timedelta

        from django.utils import timezone

        self.search("hum")
        self.search("humility")
        SearchQueryLog.all_rows.update(created_at=timezone.now() - timedelta(days=200))
        call_command("trim_search_log", verbosity=0)
        self.assertEqual(SearchQueryLog.all_rows.count(), 0)

    def test_trim_command_prunes_old_rows_only(self):
        from datetime import timedelta

        from django.utils import timezone

        self.search("humility")  # fresh row
        old = SearchQueryLog.objects.create(
            query="ancient", language="en", result_count=0
        )
        SearchQueryLog.objects.filter(pk=old.pk).update(
            created_at=timezone.now() - timedelta(days=200)
        )
        call_command("trim_search_log", verbosity=0)
        remaining = list(SearchQueryLog.objects.values_list("query", flat=True))
        self.assertEqual(remaining, ["humility"])

    @override_settings(DEBUG=True)
    def test_admin_search_stats_aggregates(self):
        for q in ("humility", "humility", "Humility", "grace", "gr"):
            self.search(q)
        res = self.client.get("/api/admin/search-stats/")
        self.assertEqual(res.status_code, 200)
        ov = res.data["overview"]["30d"]
        self.assertEqual(ov["searches"], 5)
        # Case folds: humility×3 is one distinct query.
        self.assertEqual(ov["distinct_queries"], 3)
        top = {r["query"]: r["count"] for r in res.data["top_queries"]}
        self.assertEqual(top.get("humility"), 3)
        # Zero-result list holds the misses; the 2-char fragment is filtered out.
        zero = [q["query"] for lang in res.data["unanswered_by_language"] for q in lang["queries"]]
        self.assertIn("grace", zero)
        self.assertNotIn("gr", zero)
        self.assertEqual(res.data["by_language"][0]["code"], "en")
        self.assertEqual(res.data["by_language"][0]["name"], "English")
        # Zero-filled calendar series: always exactly 14 days, today last.
        self.assertEqual(len(res.data["daily"]), 14)
        self.assertEqual(res.data["daily"][-1]["searches"], 5)
        self.assertEqual(res.data["daily"][0]["searches"], 0)

    @override_settings(DEBUG=True)
    def test_admin_search_stats_carries_the_previous_period(self):
        # The page's deltas divide by the period BEFORE the current one, so each
        # window needs its own baseline, and a row lands in exactly one of them.
        from datetime import timedelta

        from django.utils import timezone

        def log(days_ago, result_count):
            row = SearchQueryLog.objects.create(
                query="grace", language="en", result_count=result_count
            )
            SearchQueryLog.objects.filter(pk=row.pk).update(
                created_at=timezone.now() - timedelta(days=days_ago)
            )

        log(1, 4)
        log(1, 0)
        log(10, 0)  # previous 7d, and inside the current 30d
        log(45, 3)  # previous 30d only
        click = SearchClickLog.objects.create(
            query="grace", language="en", result_type="book", position=1
        )
        SearchClickLog.objects.filter(pk=click.pk).update(
            created_at=timezone.now() - timedelta(days=45)
        )

        ov = self.client.get("/api/admin/search-stats/").data["overview"]
        self.assertEqual((ov["7d"]["searches"], ov["7d"]["zero_results"]), (2, 1))
        self.assertEqual((ov["7d_prev"]["searches"], ov["7d_prev"]["zero_results"]), (1, 1))
        self.assertEqual(ov["30d"]["searches"], 3)
        self.assertEqual(ov["30d_prev"]["searches"], 1)
        self.assertEqual((ov["30d"]["clicks"], ov["30d_prev"]["clicks"]), (0, 1))

    def test_language_param_truncated_to_field_length(self):
        # Postgres raises DataError past varchar(10); SQLite wouldn't catch it.
        self.search("humility", language="en-Latn-US-x-nonsense")
        row = SearchQueryLog.objects.get()
        self.assertEqual(row.language, "en-Latn-US")

    @override_settings(DEBUG=True)
    def test_unanswered_queries_are_split_by_language(self):
        # The global zero-result list mixes a Swahili gap with an English one,
        # and neither can be queued from it — a translation job targets ONE
        # language. So the report also carries the same misses per language.
        for _ in range(3):
            SearchQueryLog.objects.create(query="toba", language="sw", result_count=0)
        SearchQueryLog.objects.create(query="grace", language="en", result_count=0)
        SearchQueryLog.objects.create(query="humility", language="sw", result_count=7)

        res = self.client.get("/api/admin/search-stats/")
        self.assertEqual(res.status_code, 200)
        rows = {r["code"]: r for r in res.data["unanswered_by_language"]}
        self.assertEqual(rows["sw"]["name"], "Swahili")
        self.assertEqual(rows["sw"]["total"], 3)
        self.assertEqual(rows["sw"]["queries"], [{"query": "toba", "count": 3}])
        # A language whose searches all found something never appears.
        self.assertEqual([q["query"] for q in rows["en"]["queries"]], ["grace"])
        # Both sections of the report count a language's misses the same way —
        # they come from the same rows, so they cannot drift apart.
        totals = {r["code"]: r["zero"] for r in res.data["by_language"]}
        self.assertEqual({c: r["total"] for c, r in rows.items()},
                         {c: totals[c] for c in rows})

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_admin_search_stats_requires_admin(self):
        res = self.client.get("/api/admin/search-stats/")
        self.assertIn(res.status_code, (401, 403))


class SearchGapTests(TestCase):
    """Nobody found this — does it exist somewhere to translate FROM?

    The follow-up to the zero-result list, and what turns a gap into a job. It
    is an ADMIN planning signal: readers are never offered another language's
    results, because a language shows what it has.
    """

    def setUp(self):
        self.client = APIClient()
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        book = Book.objects.create(
            author=author, slug="humility", language="en", title="Humility"
        )
        Chapter.objects.create(
            book=book, order=1, title="The Glory of the Creature",
            body_html="<p>Humility is the place of entire dependence on God.</p>",
        )
        # Only live languages are searched, and the fixture's statuses are not
        # this test's subject — pin them. Saved rather than .update()d so the
        # post_save receiver drops the language display cache.
        for lang in Language.objects.filter(code__in=("en", "sw")):
            lang.status = Language.Status.LIVE
            lang.save(update_fields=["status"])

    def gap(self, q, language):
        return self.client.get(
            f"/api/admin/search-gap/?q={q}&language={language}"
        )

    @override_settings(DEBUG=True)
    def test_reports_where_the_content_already_exists(self):
        res = self.gap("humility", "sw")
        self.assertEqual(res.status_code, 200)
        rows = {r["code"]: r for r in res.data["elsewhere"]}
        self.assertIn("en", rows)
        self.assertGreater(rows["en"]["matches"], 0)
        # Broken down by type, so "one book" and "forty chapters" are different
        # sizes of job.
        self.assertIn("book", rows["en"]["by_type"])
        # The language that was searched is never listed against itself.
        self.assertNotIn("sw", rows)

    @override_settings(DEBUG=True)
    def test_returns_the_matching_works_to_queue(self):
        # Beyond the per-language counts, the specific works behind them — so a
        # gap becomes a one-click translation job. A chapter match resolves to
        # its book (the queueable work), deduped.
        res = self.gap("humility", "sw")
        works = res.data["works"]
        self.assertEqual(len(works), 1)
        w = works[0]
        self.assertEqual(w["type"], "book")
        self.assertEqual(w["slug"], "humility")
        self.assertEqual(w["title"], "Humility")
        self.assertEqual(w["languages"], ["en"])

    @override_settings(DEBUG=True)
    def test_nothing_anywhere_means_translation_will_not_help(self):
        # The distinction the whole endpoint exists to draw: this is a work to
        # acquire, not a work to translate.
        res = self.gap("theosis", "sw")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["elsewhere"], [])
        self.assertEqual(res.data["works"], [])

    @override_settings(DEBUG=True)
    def test_a_match_on_one_word_is_no_answer(self):
        # Readers get the any-word fallback; the gap report doesn't, or every
        # query sharing a word with a title would read as a work to translate.
        res = self.gap("humility zebras", "sw")
        self.assertEqual(res.data["elsewhere"], [])

    @override_settings(DEBUG=True)
    def test_a_missing_or_trivial_query_is_rejected(self):
        self.assertEqual(self.gap("humility", "").status_code, 400)
        self.assertEqual(self.gap("h", "sw").status_code, 400)

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_requires_admin(self):
        self.assertIn(self.gap("humility", "sw").status_code, (401, 403))


class SearchTotalsAndPagingTests(TestCase):
    """What the merged list is a sample OF, and how to get the rest.

    The page used to render "30 results" for a query matching hundreds of
    passages, because MAX_RESULTS and the per-type CAPS truncated silently.
    These cover the two halves of the fix: an honest count, and a way past the
    cap — including that sorting now orders ALL matches rather than the handful
    the client happened to hold.
    """

    LOTS = 25  # comfortably past CAPS["chapter"]=20 and PAGE_SIZE=20

    def setUp(self):
        self.client = APIClient()
        self.author = Author.objects.create(slug="a", name="Andrew Murray")
        self.book = Book.objects.create(
            author=self.author, slug="b", language="en", title="Abiding"
        )
        # Titles run OPPOSITE to chapter order on purpose: the natural (relevance)
        # order is by chapter order, so a title sort that only reordered the page
        # it was given would still look right if the two agreed. They must not.
        for i in range(1, self.LOTS + 1):
            Chapter.objects.create(
                book=self.book,
                order=i,
                title=f"Chapter {self.LOTS - i + 1:02d}",
                body_html=f"<p>Abide in prayer, number {i}.</p>",
            )

    def test_the_merged_list_is_still_capped(self):
        # Unchanged behaviour — the fix is to describe the cap, not remove it.
        hits = search_library("prayer", "en")
        chapters = [h for h in hits if h["type"] == "chapter"]
        self.assertEqual(len(chapters), search_module.CAPS["chapter"])

    def test_counts_exceed_what_the_page_returns(self):
        counts, capped = search_module.count_by_type("prayer", "en")
        self.assertEqual(counts["chapter"], self.LOTS)
        self.assertGreater(counts["chapter"], search_module.CAPS["chapter"])
        self.assertFalse(capped["chapter"])

    def test_counts_stop_at_the_ceiling_and_say_so(self):
        with mock.patch.object(search_module, "COUNT_CEILING", 5):
            counts, capped = search_module.count_by_type("prayer", "en")
        self.assertEqual(counts["chapter"], 5)
        self.assertTrue(capped["chapter"], "a truncated count must be marked")

    def test_a_type_with_no_matches_is_absent_rather_than_zero(self):
        counts, _ = search_module.count_by_type("prayer", "en")
        self.assertNotIn("plan", counts)

    def test_counts_use_the_same_filter_as_the_results(self):
        # An unpublished book must not inflate the count past what a reader can
        # reach — the failure mode of computing counts from a second query.
        hidden = Book.objects.create(
            author=self.author, slug="h", language="en", title="H", is_published=False
        )
        Chapter.objects.create(book=hidden, order=1, title="X", body_html="<p>prayer</p>")
        counts, _ = search_module.count_by_type("prayer", "en")
        self.assertEqual(counts["chapter"], self.LOTS)

    def test_paging_reaches_past_the_cap(self):
        first = search_module.page_by_type("prayer", "en", "chapter", offset=0, limit=20)
        second = search_module.page_by_type("prayer", "en", "chapter", offset=20, limit=20)
        self.assertEqual(len(first), 20)
        self.assertEqual(len(second), self.LOTS - 20)
        keys = {(h["book_slug"], h["chapter_order"]) for h in first + second}
        self.assertEqual(len(keys), self.LOTS, "pages must not overlap or skip")

    def test_sorting_orders_every_match_not_just_the_page(self):
        """The point of moving sort off the client.

        "Chapter 01" is the LAST chapter in reading order, so it is nowhere near
        the first page by relevance. Asking for the first five by title must
        surface it — which is only possible if the sort ran over all 25 matches
        in the database rather than over a page already chosen by rank.
        """
        page = search_module.page_by_type(
            "prayer", "en", "chapter", offset=0, limit=5, sort="title"
        )
        self.assertEqual(
            [h["chapter_title"] for h in page][:3],
            ["Chapter 01", "Chapter 02", "Chapter 03"],
        )
        # And the relevance page really does start elsewhere, or the above proves
        # nothing.
        natural = search_module.page_by_type("prayer", "en", "chapter", limit=5)
        self.assertEqual(natural[0]["chapter_title"], f"Chapter {self.LOTS:02d}")

    def test_an_unknown_type_is_empty_not_an_error(self):
        self.assertEqual(search_module.page_by_type("prayer", "en", "nope"), [])

    # --- endpoint -------------------------------------------------------------

    def test_the_response_carries_the_real_totals(self):
        res = self.client.get("/api/library/search/?q=prayer")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["totals"]["chapter"], self.LOTS)
        self.assertFalse(res.data["totals_capped"]["chapter"])
        self.assertEqual(res.data["page_size"], search_module.PAGE_SIZE)

    def test_type_param_returns_only_that_type(self):
        res = self.client.get("/api/library/search/?q=prayer&type=chapter&offset=20")
        self.assertEqual(res.data["type"], "chapter")
        self.assertEqual(res.data["offset"], 20)
        self.assertTrue(all(h["type"] == "chapter" for h in res.data["results"]))
        self.assertEqual(len(res.data["results"]), self.LOTS - 20)

    def test_paging_is_not_logged_as_a_search(self):
        # Otherwise "show more" would inflate the popular-queries report, which
        # is meant to count what readers ASKED, not how far they scrolled.
        SearchQueryLog.objects.all().delete()
        self.client.get("/api/library/search/?q=prayer")
        self.client.get("/api/library/search/?q=prayer&type=chapter&offset=20")
        self.assertEqual(SearchQueryLog.objects.count(), 1)

    def test_a_hostile_offset_is_clamped(self):
        res = self.client.get("/api/library/search/?q=prayer&type=chapter&offset=999999")
        self.assertEqual(res.status_code, 200)
        self.assertLessEqual(res.data["offset"], 500)

    def test_a_junk_sort_falls_back_to_relevance(self):
        res = self.client.get("/api/library/search/?q=prayer&type=chapter&sort=drop%20table")
        self.assertEqual(res.data["sort"], "relevance")

    def test_a_junk_offset_does_not_500(self):
        res = self.client.get("/api/library/search/?q=prayer&type=chapter&offset=abc")
        self.assertEqual(res.status_code, 200)


class SearchScopeTests(TestCase):
    """Searching inside one author, topic or book.

    A scope is a *place in the library*. The contract worth pinning is that it
    narrows everything together — the list, the counts and the "show more"
    pages — because a count computed against a wider filter than the results is
    worse than no count at all.
    """

    def setUp(self):
        self.client = APIClient()
        murray = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        spurgeon = Author.objects.create(slug="spurgeon", name="C. H. Spurgeon")

        self.humility = Book.objects.create(
            author=murray, slug="humility", language="en", title="Humility"
        )
        Chapter.objects.create(
            book=self.humility, order=1, title="Dependence",
            body_html="<p>Humility is the place of entire dependence on God.</p>",
        )
        abide = Book.objects.create(
            author=murray, slug="abide", language="en", title="Abide in Christ"
        )
        Chapter.objects.create(
            book=abide, order=1, title="The Vine",
            body_html="<p>Humility is the root of abiding.</p>",
        )
        grace = Book.objects.create(
            author=spurgeon, slug="all-of-grace", language="en", title="All of Grace"
        )
        Chapter.objects.create(
            book=grace, order=1, title="To You",
            body_html="<p>Humility before a holy God.</p>",
        )
        Sermon.objects.create(
            author=spurgeon, slug="the-blood", language="en", title="The Blood",
            body_html="<p>Humility at the cross.</p>",
        )

        topic = Topic.objects.create(slug="deeper-life", title="The Deeper Life")
        TopicBook.objects.create(topic=topic, book_slug="humility")
        TopicSermon.objects.create(topic=topic, sermon_slug="the-blood")

    def search(self, scope=None, q="humility"):
        url = f"/api/library/search/?q={q}"
        if scope:
            url += f"&in={scope}"
        return self.client.get(url)

    def slugs(self, res, kind="chapter"):
        key = {"chapter": "book_slug", "book": "book_slug", "sermon": "sermon_slug"}[kind]
        return {h[key] for h in res.data["results"] if h["type"] == kind}

    def test_unscoped_search_sees_the_whole_library(self):
        # The control: without this the scoped assertions prove nothing.
        self.assertEqual(
            self.slugs(self.search()), {"humility", "abide", "all-of-grace"}
        )

    def test_an_author_scope_keeps_only_that_author(self):
        res = self.search("author:andrew-murray")
        self.assertEqual(self.slugs(res), {"humility", "abide"})
        self.assertEqual(res.data["scope"], {
            "kind": "author", "slug": "andrew-murray", "label": "Andrew Murray",
        })

    def test_a_book_scope_keeps_only_that_book(self):
        res = self.search("book:humility")
        self.assertEqual(self.slugs(res), {"humility"})

    def test_a_topic_scope_follows_the_shelf(self):
        # Topic membership is by slug and spans books AND sermons.
        res = self.search("topic:deeper-life")
        self.assertEqual(self.slugs(res), {"humility"})
        self.assertEqual(self.slugs(res, "sermon"), {"the-blood"})

    def test_the_counts_are_scoped_too(self):
        # The bug this guards: the results honour the scope and the counts don't,
        # so the page offers to show three chapters when the scope holds one.
        self.assertEqual(self.search().data["totals"]["chapter"], 3)
        self.assertEqual(self.search("book:humility").data["totals"]["chapter"], 1)

    def test_the_show_more_pages_are_scoped_too(self):
        res = self.client.get(
            "/api/library/search/?q=humility&type=chapter&in=book:humility"
        )
        self.assertEqual(self.slugs(res), {"humility"})

    def test_navigational_types_drop_out_of_a_scope(self):
        # Searching within Andrew Murray and being handed Andrew Murray back is
        # noise — you are already there. Same for the book you are reading in.
        res = self.search("author:andrew-murray")
        self.assertNotIn("author", res.data["totals"])
        self.assertNotIn("book", self.search("book:humility").data["totals"])

    def test_a_shelf_with_nothing_in_this_language_is_not_named(self):
        # The chip and the results must come from the same filter. When they
        # didn't, an author with no Swahili work still got a confident "Searching
        # in Andrew Murray" over an empty list — the reader is told the shelf is
        # there and shown nothing on it.
        res = self.client.get(
            "/api/library/search/?q=humility&language=sw&in=author:andrew-murray"
        )
        self.assertIsNone(res.data["scope"])
        self.assertEqual(res.data["results"], [])

    def test_a_scope_that_does_not_exist_is_reported_as_such(self):
        # Not silently unscoped: the page must be able to say "no such shelf"
        # rather than show the whole library under a confident label.
        res = self.search("author:nobody")
        self.assertIsNone(res.data["scope"])
        self.assertEqual(res.data["results"], [])

    def test_a_malformed_scope_searches_the_whole_library(self):
        for junk in ("", "banana", "banana:x", ":x", "author:"):
            res = self.search(junk)
            self.assertNotIn("scope", res.data, junk)
            self.assertEqual(self.slugs(res), {"humility", "abide", "all-of-grace"})

    def test_a_scoped_search_is_not_logged(self):
        # A scoped miss means "this author didn't write about that", not "the
        # library lacks it" — logging it would put phantom gaps into the
        # translation worklist the zero-result report exists to produce.
        SearchQueryLog.objects.all().delete()
        self.search()
        self.search("author:andrew-murray")
        self.search("author:andrew-murray", q="quantum")
        self.assertEqual(SearchQueryLog.objects.count(), 1)

    def test_no_did_you_mean_inside_a_scope(self):
        # The suggester reads the whole library, so inside a scope it would
        # propose a spelling this author never used — a second empty page.
        wide = self.search(q="humiltee")
        self.assertIn("suggestion", wide.data)
        scoped = self.search("author:spurgeon", q="humiltee")
        self.assertNotIn("suggestion", scoped.data)


class SearchClickTests(TestCase):
    """Whether search results actually get opened.

    The half the query log can't see: a query returning forty near-misses and a
    query returning the right answer are both "found something" there.
    """

    def setUp(self):
        self.client = APIClient()

    def click(self, **kw):
        body = {"query": "humility", "type": "chapter", "position": 1, **kw}
        return self.client.post("/api/library/search-click/", body, format="json")

    def test_a_click_is_recorded_anonymously(self):
        res = self.click()
        self.assertEqual(res.status_code, 204)
        row = SearchClickLog.objects.get()
        self.assertEqual(row.query, "humility")
        self.assertEqual(row.result_type, "chapter")
        self.assertEqual(row.position, 1)
        # No user column exists to leak — the guarantee is structural.
        self.assertFalse(hasattr(row, "profile"))
        self.assertFalse(hasattr(row, "user"))

    def test_the_language_the_reader_was_in_is_recorded(self):
        # It came back "en" for everyone: language_from_request reads only the
        # query string, and the beacon posted to a bare path. Harmless in the
        # total, and wrong the moment click-through is split by language — the
        # form the rest of this report is deliberately built in.
        res = self.client.post(
            "/api/library/search-click/?language=sw",
            {"query": "sala", "type": "chapter", "position": 1},
            format="json",
        )
        self.assertEqual(res.status_code, 204)
        self.assertEqual(SearchClickLog.objects.get().language, "sw")

    def test_a_cross_origin_form_post_cannot_write(self):
        # An APIView is CSRF-exempt and this API authenticates by bearer token,
        # so with a form parser enabled any page on the internet could make its
        # visitors write rows here — no preflight, CORS irrelevant for a write
        # nobody reads back. JSON-only means the browser must preflight.
        res = self.client.post(
            "/api/library/search-click/",
            {"query": "humility", "type": "chapter", "position": 1},
            format="multipart",
        )
        self.assertEqual(res.status_code, 415)
        self.assertEqual(SearchClickLog.objects.count(), 0)

    def test_junk_is_dropped_without_telling_the_caller(self):
        # An unauthenticated write, so it is bounded rather than trusted. 204
        # either way: there is nothing to say, and nothing worth saying to a
        # prober mapping the validation.
        for bad in (
            {"query": "h"},                      # shorter than a real query
            {"query": "x" * 201},                # past the column
            {"type": "password"},                # not a type search produces
            {"position": 0},                     # ranks are 1-based
            {"position": -3},
            {"position": 99999},                 # past any page served
            {"position": "; drop table"},
            {"query": ["a", "b"]},               # would stringify to "['a', 'b']"
            {"type": {"a": 1}},
        ):
            self.assertEqual(self.click(**bad).status_code, 204, bad)
        self.assertEqual(SearchClickLog.objects.count(), 0)

    def test_a_broken_log_never_breaks_the_click(self):

        with patch.object(
            SearchClickLog.objects, "create", side_effect=RuntimeError("db down")
        ):
            self.assertEqual(self.click().status_code, 204)

    @override_settings(DEBUG=True)
    def test_queries_that_found_things_but_led_nowhere_surface(self):
        # The silent failure. "answered" returned results AND got opened;
        # "ignored" returned results and never did — only the second is a gap,
        # and nothing else on the report can tell them apart.
        for _ in range(4):
            SearchQueryLog.objects.create(query="ignored", language="en", result_count=9)
            SearchQueryLog.objects.create(query="answered", language="en", result_count=9)
        SearchClickLog.objects.create(
            query="answered", language="en", result_type="book", position=1
        )

        res = self.client.get("/api/admin/search-stats/")
        self.assertEqual(res.status_code, 200)
        unopened = [r["query"] for r in res.data["unopened_queries"]]
        self.assertIn("ignored", unopened)
        self.assertNotIn("answered", unopened)
        self.assertEqual(res.data["overview"]["30d"]["clicks"], 1)

    def test_the_trim_step_prunes_both_logs_together(self):
        # Clicks outliving their queries would compute click-through against a
        # truncated denominator.
        from datetime import timedelta

        from django.utils import timezone

        old = SearchClickLog.objects.create(
            query="ancient", language="en", result_type="book", position=1
        )
        SearchClickLog.objects.filter(pk=old.pk).update(
            created_at=timezone.now() - timedelta(days=200)
        )
        self.click()  # fresh
        call_command("trim_search_log", verbosity=0)
        self.assertEqual(
            list(SearchClickLog.objects.values_list("query", flat=True)), ["humility"]
        )


_REAL_SEARCH_CACHE = {
    **settings.CACHES,
    "search": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "search-tests",
    },
}


@override_settings(CACHES=_REAL_SEARCH_CACHE)
class SearchMemoTests(TestCase):
    """Search answers are memoised per worker (library.search.memoized).

    The suite runs on a dummy "search" cache so no test sees another's answer;
    this class opts back in to a real one to prove the memo is wired.
    """

    def setUp(self):
        from django.core.cache import caches

        caches["search"].clear()
        self.client = APIClient()
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        book = Book.objects.create(author=author, slug="humility", language="en",
                                   title="Humility")
        Chapter.objects.create(book=book, order=1, title="One",
                               body_html="<p>Humility is the root of every grace.</p>")

    def get(self, **params):
        return self.client.get("/api/library/search/", {"language": "en", **params})

    def counting(self, name):
        from . import views

        return patch.object(views, name, wraps=getattr(views, name))

    def test_a_repeated_query_is_answered_from_the_memo(self):
        with self.counting("search_library") as engine, self.counting("count_by_type") as counter:
            first = self.get(q="humility").json()
            second = self.get(q="humility").json()
        self.assertEqual(first, second)
        self.assertEqual((engine.call_count, counter.call_count), (1, 1))

    def test_each_request_is_still_logged(self):
        # The popular-searches report counts readers, not computations.
        self.get(q="humility")
        self.get(q="humility")
        self.assertEqual(SearchQueryLog.objects.filter(query="humility").count(), 2)

    def test_a_content_change_through_the_api_misses_the_memo(self):
        from .models import ContentRevision

        with self.counting("search_library") as engine:
            self.get(q="humility")
            ContentRevision.bump()
            self.get(q="humility")
        self.assertEqual(engine.call_count, 2)

    def test_language_scope_and_paging_are_part_of_the_key(self):
        with self.counting("search_library") as engine, self.counting("page_by_type") as pager:
            self.get(q="humility")
            self.get(q="humility", language="fr")
            self.get(q="humility", **{"in": "author:andrew-murray"})
            self.get(q="humility", type="chapter")
            self.get(q="humility", type="chapter", offset=20)
            self.get(q="humility", type="chapter", sort="title")
        self.assertEqual((engine.call_count, pager.call_count), (3, 3))

    def test_no_suggestion_is_remembered_too(self):
        # "Did you mean" runs a full-vocabulary scan on a miss; a miss with no
        # suggestion is the answer most worth not recomputing.
        with self.counting("suggest") as suggester:
            self.get(q="zzzzqqq")
            self.get(q="zzzzqqq")
        self.assertEqual(suggester.call_count, 1)


class SearchThrottleTests(TestCase):
    """Search is a read that WRITES: every unscoped query appends a
    SearchQueryLog row, and a miss additionally runs the full-vocabulary
    difflib scan behind "did you mean". Unbounded, that let anyone grow the
    table and skew the popular-searches report that steers translation work."""

    def setUp(self):
        self.client = APIClient()

    def test_anonymous_callers_are_bounded(self):
        from common.testing import enforcing_throttle

        from .views import _SearchThrottle

        # Throttles are inert under `manage.py test` (see common.throttling —
        # every request comes from 127.0.0.1, so a live throttle would put the
        # whole suite's searches in one bucket). This hands the class a real,
        # private cache and a squeezed rate for the duration.
        with enforcing_throttle(_SearchThrottle, "3/min"):
            codes = [
                self.client.get("/api/library/search/", {"q": f"grace{n}"}).status_code
                for n in range(4)
            ]
        self.assertEqual(codes, [200, 200, 200, 429])
        # And the writes stopped with the requests — the point of the bound.
        self.assertEqual(SearchQueryLog.objects.count(), 3)

    def test_the_shipped_rate_does_not_fire_on_ordinary_use(self):
        # The guard above proves the throttle is wired; this proves the rate we
        # actually ship is above a reader, at the real rate against a real cache.
        from common.testing import enforcing_throttle

        from .views import _SearchThrottle

        rate = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["search"]
        with enforcing_throttle(_SearchThrottle, rate):
            codes = [
                self.client.get("/api/library/search/", {"q": f"mercy{n}"}).status_code
                for n in range(40)
            ]
        self.assertEqual(set(codes), {200})

    def test_the_rate_is_far_above_a_reader(self):
        # The search page debounces at 250ms, so even continuous typing settles
        # well under this. A limit that caught search-as-you-type would be a
        # worse bug than the abuse it prevents.
        rate = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["search"]
        count, _, period = rate.partition("/")
        self.assertEqual(period, "min")
        self.assertGreaterEqual(int(count), 120)


class KoreanQueryTests(SimpleTestCase):
    """Building the Korean prefix query (library/fts.py) — pure, no database."""

    def test_strips_one_trailing_particle(self):
        from .fts import strip_particle

        self.assertEqual(strip_particle("은혜를"), "은혜")
        self.assertEqual(strip_particle("하나님의"), "하나님")
        self.assertEqual(strip_particle("성령으로"), "성령")
        self.assertEqual(strip_particle("믿음은"), "믿음")

    def test_keeps_short_words_and_non_particle_endings_whole(self):
        from .fts import strip_particle

        # Two syllables must remain: 기도, 정의 and 자는 are words, not stem+particle.
        for word in ("기도", "정의", "자는", "은혜", "그리스도", "사도"):
            self.assertEqual(strip_particle(word), word)
        # Not Hangul: left alone.
        self.assertEqual(strip_particle("Murray"), "Murray")

    def test_builds_an_and_of_prefixes(self):
        from .fts import prefix_tsquery

        self.assertEqual(prefix_tsquery("은혜를 받는"), "'은혜':* & '받는':*")
        # 머레이 loses a particle-shaped 이: over-reach, but the prefix still
        # matches the whole name. Latin words pass through as prefixes too.
        self.assertEqual(prefix_tsquery("머레이 Murray"), "'머레':* & 'Murray':*")

    def test_tsquery_syntax_cannot_be_injected(self):
        from .fts import prefix_tsquery

        # Operators, quotes and colons are not word characters, so they vanish.
        self.assertEqual(prefix_tsquery("은혜 & !기도 | ('x':*)"), "'은혜':* & '기도':* & 'x'")
        self.assertEqual(prefix_tsquery("&|!:'()"), "")

    def test_websearch_operators_keep_their_meaning(self):
        from .fts import prefix_tsquery

        # Exclusion still excludes, rather than becoming a required word.
        self.assertEqual(prefix_tsquery("은혜 -율법"), "'은혜':* & !'율법':*")
        # OR joins its neighbours, rather than becoming a required 'or':* term.
        self.assertEqual(prefix_tsquery("은혜 OR 사랑"), "'은혜':* | '사랑':*")
        # An exclusion alone has nothing to match: hand back to websearch.
        self.assertEqual(prefix_tsquery("-은혜"), "")
        # A hyphen inside a word is not an exclusion.
        self.assertEqual(prefix_tsquery("Spurgeon-like"), "'Spurgeon':* & 'like':*")

    def test_one_syllable_words_match_exactly(self):
        from .fts import prefix_tsquery

        # '주':* would scan 주님, 주제, 주장 … in nearly every chapter.
        self.assertEqual(prefix_tsquery("주 예수"), "'주' & '예수':*")

    def test_compound_particles_strip_whole(self):
        from .fts import strip_particle

        self.assertEqual(strip_particle("하나님께서는"), "하나님")
        self.assertEqual(strip_particle("마음에는"), "마음")
        self.assertEqual(strip_particle("하나님께"), "하나님")
        self.assertEqual(strip_particle("그리스도로서"), "그리스도")

    def test_particles_are_tried_longest_first(self):
        from .fts import KO_PARTICLES

        lengths = [len(p) for p in KO_PARTICLES]
        self.assertEqual(lengths, sorted(lengths, reverse=True))


@skipUnless(connection.vendor == "postgresql", "Korean prefix search is Postgres-only")
class KoreanSearchTests(TestCase):
    """Korean attaches particles to words, so a search for 은혜 must find 은혜를."""

    def setUp(self):
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        book = Book.objects.create(
            author=author, slug="humility", language="ko", title="겸손", is_published=True
        )
        Chapter.objects.create(
            book=book, order=1, title="겸손의 아름다움",
            body_html="<p>하나님의 은혜를 받은 자는 겸손하게 주님 안에 거합니다.</p>",
        )
        Sermon.objects.create(
            author=author, slug="abide", language="ko", title="그리스도 안에 거하라",
            scripture_ref="요한복음 15:4",
            body_html="<p>성령으로 사는 자는 은혜는 날마다 새롭다는 것을 압니다.</p>",
        )

    def _types(self, q):
        return [h["type"] for h in search_library(q, "ko")]

    def test_bare_word_finds_the_particle_form(self):
        # The body says 은혜를 / 은혜는; nothing anywhere says bare 은혜.
        types = self._types("은혜")
        self.assertIn("chapter", types)
        self.assertIn("sermon", types)

    def test_a_typed_particle_reaches_the_other_forms(self):
        # 은혜는 is in the sermon, 은혜를 in the chapter: typing either finds both.
        types = self._types("은혜는")
        self.assertIn("chapter", types)
        self.assertIn("sermon", types)

    def test_exclusion_excludes(self):
        # The chapter mentions 겸손; the sermon does not.
        types = self._types("은혜 -겸손")
        self.assertNotIn("chapter", types)
        self.assertIn("sermon", types)

    def test_every_word_must_match(self):
        self.assertIn("chapter", self._types("은혜 겸손"))
        # Where something holds every word, nothing holding fewer is listed (a
        # query nothing wholly matches falls back to any word: see
        # UnansweredSearchTests).
        Chapter.objects.create(
            book=Book.objects.get(slug="humility"), order=2, title="사랑",
            body_html="<p>은혜와 사랑이 넘칩니다.</p>",
        )
        titles = [h["chapter_title"] for h in search_library("은혜 사랑", "ko") if h["type"] == "chapter"]
        self.assertEqual(titles, ["사랑"])

    def test_snippet_marks_the_match(self):
        [hit] = [h for h in search_library("은혜", "ko") if h["type"] == "chapter"]
        self.assertIn("⟦", hit["snippet"])

    def test_counts_agree_with_results(self):
        from .search import count_by_type

        counts, _ = count_by_type("은혜", "ko")
        self.assertEqual(counts.get("chapter"), 1)
        self.assertEqual(counts.get("sermon"), 1)

    def test_other_languages_keep_websearch(self):
        from .fts import search_query

        # Stems and phrase syntax still apply outside Korean.
        self.assertEqual(search_query('"grace" -law', "en").function, "websearch_to_tsquery")
        self.assertEqual(search_query("은혜", "ko").function, "to_tsquery")


class KoreanParticleParityTests(SimpleTestCase):
    """The reader's arrival highlight strips the same particles the server does."""

    def test_frontend_list_matches(self):
        import re
        from pathlib import Path

        from .fts import KO_PARTICLES

        ts = (
            Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "koParticles.ts"
        ).read_text(encoding="utf-8")
        body = ts[ts.index("KO_PARTICLES") : ts.index("].sort")]
        self.assertEqual(
            set(re.findall(r"'([^']+)'", body)),
            set(KO_PARTICLES),
            "frontend/src/lib/koParticles.ts and fts.KO_PARTICLES have drifted: a "
            "search would match words the reader's highlight then fails to find",
        )


class FallbackSnippetTests(SimpleTestCase):
    """Excerpts are cut on word boundaries, never through a word."""

    TEXT = (
        "What does a holy life look like? Discover the transforming power of "
        "genuine repentance, living faith, fervent prayer, holy love, and "
        "wholehearted surrender to God. Confront counterfeit Christianity."
    )

    def _words(self, snippet):
        plain = snippet.strip("…")
        plain = plain.replace(search_module.HL_START, "").replace(search_module.HL_END, "")
        return plain.split()

    def test_both_ends_are_whole_words(self):
        snippet = search_module.fallback_snippet(self.TEXT, "prayer", radius=40)
        self.assertTrue(snippet.startswith("…") and snippet.endswith("…"))
        whole = self.TEXT.split()
        words = self._words(snippet)
        self.assertIn(words[0], whole)
        self.assertIn(words[-1].rstrip(","), [w.rstrip(",") for w in whole])
        self.assertIn("⟦prayer⟧", snippet)

    def test_head_without_a_match_ends_on_a_whole_word(self):
        snippet = search_module.fallback_snippet(self.TEXT, "zzz", radius=30)
        self.assertTrue(snippet.endswith("…"))
        self.assertIn(self._words(snippet)[-1], self.TEXT.split())

    def test_short_text_is_returned_whole(self):
        snippet = search_module.fallback_snippet("Grace abounding", "zzz")
        self.assertEqual(snippet, "Grace abounding")

    def test_the_space_right_after_the_match_is_a_boundary(self):
        text = "a " * 50 + "prayer " + "x" * 100 + " tail"
        snippet = search_module.fallback_snippet(text, "prayer", radius=40)
        self.assertTrue(snippet.endswith("⟦prayer⟧…"), snippet)

    def test_a_newline_is_a_word_boundary(self):
        text = "x" * 30 + "\nalpha beta\nprayer\ngamma\n" + "y" * 30
        snippet = search_module.fallback_snippet(text, "prayer", radius=15)
        self.assertEqual(snippet, "…alpha beta\n⟦prayer⟧\ngamma…")

    def test_no_dangling_punctuation_or_space_before_the_ellipsis(self):
        fr = "Il faut prier toujours ; demain encore et encore, sans cesse."
        self.assertEqual(
            search_module.fallback_snippet(fr, "prier", radius=17),
            "Il faut ⟦prier⟧ toujours…",
        )
        head = search_module.fallback_snippet("Grace, mercy, and peace from God.", "zzz", radius=7)
        self.assertEqual(head, "Grace, mercy…")


class JapaneseSearchTests(TestCase):
    """Japanese has no spaces between words, so it is matched by substring.

    Runs on both backends: on Postgres this is the path that keeps `ja` off the
    tsvectors, where a whole clause is one lexeme and 恵み could never match.
    """

    def setUp(self):
        author = Author.objects.create(slug="andrew-murray", name="アンドリュー・マーレー")
        book = Book.objects.create(
            author=author, slug="humility", language="ja", title="謙遜", is_published=True
        )
        Chapter.objects.create(
            book=book, order=1, title="謙遜の美しさ",
            body_html="<p>神の恵みを受けた者は、へりくだって主のうちにとどまります。</p>",
        )
        Sermon.objects.create(
            author=author, slug="abide", language="ja", title="わたしにつながっていなさい",
            scripture_ref="ヨハネによる福音書 15:4",
            body_html="<p>聖霊によって生きる者は、恵みが日ごとに新しいことを知っています。</p>",
        )

    def _types(self, q):
        return [h["type"] for h in search_library(q, "ja")]

    def test_a_word_inside_a_clause_is_found(self):
        types = self._types("恵み")
        self.assertIn("chapter", types)
        self.assertIn("sermon", types)

    def test_every_spaced_word_must_match(self):
        self.assertIn("chapter", self._types("恵み 主"))
        self.assertNotIn("chapter", self._types("恵み 聖霊"))
        self.assertIn("sermon", self._types("恵み 聖霊"))

    def test_punctuation_separates_words(self):
        self.assertIn("chapter", self._types("恵み、主"))

    def test_or_matches_either_word(self):
        # 謙遜 is only in the chapter, 聖霊 only in the sermon: OR finds both.
        types = self._types("謙遜 OR 聖霊")
        self.assertIn("chapter", types)
        self.assertIn("sermon", types)

    def test_exclusion_excludes(self):
        # The chapter's title says 謙遜; the sermon does not.
        types = self._types("恵み -謙遜")
        self.assertNotIn("chapter", types)
        self.assertIn("sermon", types)

    def test_a_single_kanji_is_a_query(self):
        res = APIClient().get("/api/library/search/", {"q": "神", "language": "ja"})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["results"], "a one-kanji query returned nothing")

    def test_snippet_keeps_the_text_before_the_match(self):
        from .search import fallback_snippet

        text = "あ" * 200 + "神の恵み" + "い" * 200
        snippet = fallback_snippet(text, "恵み")
        # Unspaced: no word boundary to back off to, so the lead is kept.
        self.assertIn("神の⟦恵み⟧", snippet)
        self.assertTrue(snippet.startswith("…あ"))

    def test_topics_match_only_the_japanese_shelf(self):
        topic = Topic.objects.create(slug="grace", title="Grace", is_published=True)
        TopicTranslation.objects.create(topic=topic, language="ja", title="恵みの棚")
        TopicTranslation.objects.create(topic=topic, language="es", title="Gracia")
        self.assertIn("topic", self._types("恵み"))
        self.assertNotIn("topic", self._types("Gracia"))
        self.assertNotIn("topic", self._types("Grace"))

    def test_snippet_marks_the_match(self):
        [hit] = [h for h in search_library("恵み", "ja") if h["type"] == "chapter"]
        self.assertIn("⟦", hit["snippet"])

    def test_counts_and_pages_agree_with_results(self):
        from .search import count_by_type, page_by_type

        counts, _ = count_by_type("恵み", "ja")
        self.assertEqual(counts.get("chapter"), 1)
        self.assertEqual(counts.get("sermon"), 1)
        self.assertEqual(len(page_by_type("恵み", "ja", "chapter")), 1)

    def test_only_japanese_skips_the_vectors(self):
        from .fts import uses_fts

        self.assertFalse(uses_fts("ja"))
        self.assertEqual(uses_fts("ko"), connection.vendor == "postgresql")


@override_settings(SEARCH_PARALLEL=True)
class SideBySideSearchTests(TransactionTestCase):
    """The merged search runs its list and its counts at once on Postgres
    (views._side_by_side). A TransactionTestCase, because the helper thread's
    own connection only sees rows that were committed."""

    def test_parallel_merged_search_matches_the_sequential_one(self):
        author = Author.objects.create(slug="a", name="Andrew Murray")
        book = Book.objects.create(author=author, slug="b", language="en", title="Abiding")
        for i in range(1, 4):
            Chapter.objects.create(
                book=book, order=i, title=f"C{i}", body_html=f"<p>Abide in prayer {i}.</p>"
            )
        res = APIClient().get("/api/library/search/?q=prayer&language=en")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["totals"]["chapter"], 3)
        sequential = search_library("prayer", "en")
        self.assertEqual(
            [(h["type"], h.get("chapter_order")) for h in res.data["results"]],
            [(h["type"], h.get("chapter_order")) for h in sequential],
        )


class UnansweredSearchTests(TestCase):
    """Searches readers really made that found nothing, though the library held
    what they wanted (the admin's Search page, unanswered in the 30 days to
    2026-12-15). One test per kind of miss; each runs on SQLite and Postgres."""

    def setUp(self):
        self.client = APIClient()
        meyer = Author.objects.create(slug="frederick-brotherton-meyer", name="F. B. Meyer")
        holiest = Book.objects.create(
            author=meyer, slug="way-into-holiest", language="sw",
            title="Njia ya Kuingia Patakatifu pa Patakatifu",
        )
        Chapter.objects.create(
            book=holiest, order=1, title="Utangulizi", body_html="<p>Kristo ni kuhani mkuu.</p>",
        )
        Book.objects.create(
            author=meyer, slug="things-as-they-are", language="sw", title="Mambo Kama Yalivyo"
        )
        torrey = Author.objects.create(slug="r-a-torrey", name="R. A. Torrey")
        Book.objects.create(
            author=torrey, slug="baptism-with-the-holy-spirit", language="fr",
            title="Le baptême du Saint-Esprit",
        )
        bible = Author.objects.create(slug="open-word-bible", name="Open Word Bible")
        Book.objects.create(
            author=bible, slug="1-peter", language="am", title="የጴጥሮስ የመጀመሪያ መልእክት"
        )
        Book.objects.create(
            author=bible, slug="1-timothy", language="vi", title="Thư thứ nhất gửi Ti-mô-thê"
        )
        for language, title in (("en", "The Gospel of Matthew"), ("es", "El Evangelio según Mateo")):
            Book.objects.create(
                author=bible, slug="gospel-of-matthew", language=language, title=title
            )
        luther = Author.objects.create(slug="martin-luther", name="Martin Luther")
        Sermon.objects.create(
            author=luther, slug="of-christs-resurrection", language="am", title="ስለ ክርስቶስ ትንሣኤ",
            body_html="<p>ክርስቶስ ተነሥቶአል።</p>",
        )
        originals = Author.objects.create(
            slug="ochorus-originals", name="Ochorus Originals", is_imprint=True
        )
        Book.objects.create(
            author=originals, slug="key-teachings-of-martin-luther", language="am",
            title="የማርቲን ሉተር ዋና ዋና ትምህርቶች",
        )
        tozer = Author.objects.create(slug="a-w-tozer", name="A. W. Tozer")
        Book.objects.create(
            author=tozer, slug="the-pursuit-of-god", language="pt", title="A Busca de Deus"
        )
        for code, name, native in (
            ("en", "English", "English"),
            ("es", "Spanish", "Español"),
            ("fr", "French", "Français"),
            ("pt", "Portuguese", "Português"),
            ("sw", "Swahili", "Kiswahili"),
        ):
            # Only a live language is offered; pin what this test reads. Saved,
            # so the post_save receiver drops the display cache.
            Language.objects.update_or_create(
                code=code,
                defaults={"name": name, "native_name": native, "status": Language.Status.LIVE},
            )

    def get(self, q, language, **params):
        res = self.client.get("/api/library/search/", {"q": q, "language": language, **params})
        self.assertEqual(res.status_code, 200)
        return res.data

    def slugs(self, data, kind="book"):
        key = {"book": "book_slug", "author": "author_slug"}[kind]
        return [h[key] for h in data["results"] if h["type"] == kind]

    def test_a_long_query_finds_what_holds_most_of_its_words(self):
        # sw, ~12 searches: only "patakatifu pa patakatifu" is in the title.
        q = "mambo vinavyo hitajika tunapoingia patakatifu pa patakatifu"
        data = self.get(q, "sw")
        self.assertIn("way-into-holiest", self.slugs(data))
        # The counts and the "show more" page describe the same, relaxed list.
        self.assertGreaterEqual(data["totals"]["book"], 1)
        page = self.get(q, "sw", type="book")["results"]
        self.assertIn("way-into-holiest", [h["book_slug"] for h in page])

    def test_no_fallback_when_every_word_matched_something(self):
        # A query that finds things as typed is never widened: Mambo Kama
        # Yalivyo shares no word with it, and must not ride in on "pa".
        data = self.get("kuingia patakatifu", "sw")
        self.assertEqual(self.slugs(data), ["way-into-holiest"])
        self.assertEqual(self.get("kuingia patakatifu", "sw", type="book")["results"][0]["book_slug"], "way-into-holiest")

    def test_missing_accents_and_stray_punctuation(self):
        # fr: "le bapteme du saint esprit" (2), "l;e bapteme du saint esprit" (2).
        for q in ("le bapteme du saint esprit", "l;e bapteme du saint esprit"):
            with self.subTest(q=q):
                self.assertIn("baptism-with-the-holy-spirit", self.slugs(self.get(q, "fr")))

    def test_an_ethiopic_name_misspelt(self):
        # am, ~16: the vowel of a syllable slips (ሉተረ for ሉተር), or Luther is
        # asked for with "of" (የሉተር, የሉተረ) and an unknown word beside him.
        for q in ("ማርቲን ሉተረ", "የሉተረ", "የሉተር ሆሞርክ", "የሉተ ሞርክ", "ማርቲነ"):
            with self.subTest(q=q):
                self.assertIn("martin-luther", self.slugs(self.get(q, "am"), "author"))
        self.assertIn(
            "key-teachings-of-martin-luther", self.slugs(self.get("ማርቲን ሉተረ", "am"))
        )

    def test_an_ethiopic_title_misspelt(self):
        # am, 5: "1ኛ ጴጥሮሰ" and "1ኛ ጴጥረ" for 1 Peter, የጴጥሮስ የመጀመሪያ መልእክት.
        for q in ("1ኛ ጴጥሮሰ", "1ኛ ጴጥረ"):
            with self.subTest(q=q):
                data = self.get(q, "am")
                self.assertIn("1-peter", self.slugs(data))
                self.assertEqual(data["also_searched_for"], "1ኛ የጴጥሮስ")

    def test_a_surname_misspelt_beside_a_first_name(self):
        # es, 3: "charles sprñutgeon", "charles speon".
        spurgeon = Author.objects.create(slug="charles-h-spurgeon", name="Charles H. Spurgeon")
        finney = Author.objects.create(slug="charles-finney", name="Charles Finney")
        for author, slug, title in (
            (spurgeon, "all-of-grace", "Todo por gracia"),
            (finney, "revival-lectures", "Discursos sobre el avivamiento"),
        ):
            Book.objects.create(author=author, slug=slug, language="es", title=title)
        for q in ("charles sprñutgeon", "charles speon"):
            with self.subTest(q=q):
                data = self.get(q, "es")
                self.assertEqual(self.slugs(data, "author")[0], "charles-h-spurgeon")
                self.assertIn("all-of-grace", self.slugs(data))
                self.assertNotIn("revival-lectures", self.slugs(data))

    def test_an_english_title_typed_on_another_language_site(self):
        # es, 3: the work is carried in Spanish under its Spanish title.
        self.assertIn("gospel-of-matthew", self.slugs(self.get("the gospel of matthew", "es")))
        self.assertIn("gospel-of-matthew", self.slugs(self.get("gospel of matthew", "es")))

    def test_an_author_and_a_retitled_book(self):
        # pt, 2: "a.w tozer a procura de deus" — The Pursuit of God is A Busca de Deus.
        self.assertIn("the-pursuit-of-god", self.slugs(self.get("a.w tozer a procura de deus", "pt")))

    def test_a_hyphenated_name_typed_without_its_diacritics(self):
        # vi, 5: "ti-mô-the", "ti-mo" for Ti-mô-thê.
        for q in ("ti-mô-the", "ti-mo"):
            with self.subTest(q=q):
                self.assertIn("1-timothy", self.slugs(self.get(q, "vi")))

    def test_a_query_naming_another_language_offers_its_site(self):
        # en, 11: readers asking for another language's shelf.
        for q, code in (
            ("kitabu", "sw"),
            ("livre en français", "fr"),
            ("livros de pregações", "pt"),
            ("español", "es"),
            ("spanish books", "es"),
        ):
            with self.subTest(q=q):
                self.assertEqual(self.get(q, "en")["language_hint"]["code"], code)
        # Not the language the reader is already in, not one that isn't live,
        # and not for an ordinary search.
        self.assertNotIn("language_hint", self.get("español", "es"))
        Language.objects.filter(code="sw").update(status=Language.Status.DRAFT)
        from .languages import invalidate

        invalidate()
        self.assertNotIn("language_hint", self.get("kitabu", "en"))
        self.assertNotIn("language_hint", self.get("baptism", "en"))


class MergedListCapTests(SimpleTestCase):
    """``_cap``: passages can't push a named kind's few matches off the list."""

    def test_a_low_ranked_topic_keeps_its_place_and_the_order_holds(self):
        from library.search import MAX_RESULTS, _cap

        hits = [{"type": "chapter", "n": n} for n in range(MAX_RESULTS)]
        hits += [{"type": "topic", "n": n} for n in range(5)]
        capped = _cap(hits)
        self.assertEqual(len(capped), MAX_RESULTS)
        self.assertEqual([h["n"] for h in capped if h["type"] == "topic"], [0, 1, 2])
        self.assertEqual([h["n"] for h in capped[:27]], list(range(27)))

    def test_a_short_list_is_left_alone(self):
        from library.search import _cap

        hits = [{"type": "topic"}, {"type": "chapter"}]
        self.assertEqual(_cap(hits), hits)
