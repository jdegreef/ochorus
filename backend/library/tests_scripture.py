"""Scripture: reference detection in prose, the citation index built from it, and
fetching verse text from the Bible API in a target language.

A bad Bible code does not fail — it omits scripture silently — so the checks
here are the ones that notice."""

import copy
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from .models import (
    Author,
    Book,
    Chapter,
    ChapterCitation,
    Sermon,
)
from .search import search_library
from .translation import (
    Ref,
    fetch_chapter,
)


class ScriptureTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_annotate_wraps_valid_references_only(self):
        from library.scripture import annotate_references

        html = "<p>As John 3:16 says, and see Romans 8:28. But Room 3:16 is not.</p>"
        out = annotate_references(html)
        self.assertIn('<a class="scripture-ref" data-ref="John 3:16">John 3:16</a>', out)
        self.assertIn('data-ref="Romans 8:28"', out)
        self.assertNotIn('data-ref="Room 3:16"', out)  # not a real book
        self.assertIn("Room 3:16 is not", out)

    def test_annotate_skips_attributes_and_existing_anchors(self):
        from library.scripture import annotate_references

        # Reference inside an existing <a> must not be double-wrapped.
        html = '<p><a href="/x">John 3:16</a></p>'
        self.assertEqual(annotate_references(html).count("<a"), 1)
        self.assertEqual(annotate_references(""), "")

    def test_lookup_endpoint_returns_open_word_bible_text(self):
        res = self.client.get("/api/library/scripture/?ref=John 3:16")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["reference"], "John 3:16")
        self.assertEqual(res.data["verses"][0]["number"], 16)
        self.assertIn("one and only Son", res.data["verses"][0]["text"])
        self.assertEqual(res.data["version"], "Open Word Bible")

    def test_lookup_accepts_short_book_forms(self):
        # "— Ro 15:5" headed a daily reading on the home page and 404'd; the
        # fixtures cite "Mt" 381 times. The reader's own parser accepts these.
        for short, full in [
            ("Ro 15:5", "Romans 15:5"),
            ("Mt 5:3", "Matthew 5:3"),
            ("Mk 1:1", "Mark 1:1"),
            ("Lk. 2:1", "Luke 2:1"),
            ("Revelations 3:20", "Revelation 3:20"),
        ]:
            res = self.client.get(f"/api/library/scripture/?ref={short}")
            self.assertEqual(res.status_code, 200, short)
            self.assertEqual(res.data["reference"], full)

    def test_lookup_reads_a_roman_book_prefix_with_a_period(self):
        # Victorian prose cites "I. John iv. 17". pythonbible dropped the "I."
        # and answered with the Gospel (John 4:17); "III. John 2" opened the
        # whole of John 2, and "II. Cor." found nothing at all (a 404).
        for old, full in [
            ("I. John iv. 17", "1 John 4:17"),
            ("III. John 2", "3 John 2"),
            ("II. Cor. v. 17", "2 Corinthians 5:17"),
            ("II.Cor. ii. 14", "2 Corinthians 2:14"),
            ("I. Sam. xv. 22", "1 Samuel 15:22"),
            ("i. John 1:9", "1 John 1:9"),
            # The number set tight against its book, and the short "Jn".
            ("1John iii. 16", "1 John 3:16"),
            ("1Cor 13:4", "1 Corinthians 13:4"),
            ("1 Jn 3:16", "1 John 3:16"),
            ("1Jn. 4:8", "1 John 4:8"),
            ("Gen1:3", "Genesis 1:3"),
            ("Ro15:5", "Romans 15:5"),
            # An outline numeral before a verse 3 John lacks: the Gospel.
            ("III. John 14:6", "John 14:6"),
        ]:
            res = self.client.get(f"/api/library/scripture/?ref={old}")
            self.assertEqual(res.status_code, 200, old)
            self.assertEqual(res.data["reference"], full, old)

    def test_annotate_keeps_a_roman_book_prefix_in_the_reference(self):
        from library.scripture import annotate_references

        out = annotate_references("<p>As He is (I. Peter v. 7).</p>")
        self.assertIn('data-ref="I. Peter v. 7"', out)
        # No space after the period, as typeset in some editions.
        out = annotate_references("<p>A new creature (II.Cor. v. 17).</p>")
        self.assertIn('data-ref="II.Cor. v. 17"', out)

    def test_annotate_keeps_a_tight_number_in_the_reference(self):
        from library.scripture import annotate_references

        for ref in ("1John iii. 16", "1Peter 3:15"):
            out = annotate_references(f"<p>Love laid down ({ref}).</p>")
            self.assertIn(f'data-ref="{ref}"', out)
        # A note's number before a book that takes none is left outside.
        self.assertNotIn('data-ref="2Luke', annotate_references("<p>See 2Luke 3:4.</p>"))

    def test_a_verse_no_bundled_bible_prints_is_flagged_omitted(self):
        res = self.client.get("/api/library/scripture/?ref=Matthew 17:21")
        self.assertEqual(res.status_code, 404)
        self.assertIs(res.data["omitted"], True)
        self.assertEqual(res.data["reference"], "Matthew 17:21")
        # Not for the Apocrypha (absent for another reason) or a non-verse.
        for ref in ["Wisdom 5:15", "John 99:1", "Room 3:16"]:
            res = self.client.get(f"/api/library/scripture/?ref={ref}")
            self.assertEqual(res.status_code, 404, ref)
            self.assertNotIn("omitted", res.data, ref)

    def test_lookup_prints_a_joined_verse_once(self):
        # OWB prints Psalm 13:5-6 as one verse: the popover must not repeat it.
        from library.scripture import lookup

        data = lookup("Psalm 13:5-6")
        self.assertEqual([v["number"] for v in data["verses"]], [5])
        self.assertEqual(lookup("Psalm 13:6")["verses"][0]["number"], 5)

    def test_lookup_falls_back_to_the_asv_and_says_so(self):
        # OWB follows a Hebrew text without Nehemiah 7:68, which many Hebrew
        # manuscripts lack and the ASV prints; the reader still gets the verse,
        # under the label of the Bible it actually came from, and a range
        # running into it is the ASV's whole rather than cut short. (Romans
        # 16:25-27, the example until OWB added the doxology, is OWB's now.)
        from library.scripture import lookup, reader_verse, verse_text

        self.assertEqual(verse_text(16007068), "")
        data = lookup("Nehemiah 7:68")
        self.assertEqual(data["version"], "American Standard Version")
        self.assertTrue(data["verses"][0]["text"])
        data = lookup("Nehemiah 7:67-69")
        self.assertEqual(data["version"], "American Standard Version")
        self.assertEqual([v["number"] for v in data["verses"]], [67, 68, 69])
        self.assertEqual(reader_verse(16007068)[1], "American Standard Version")
        self.assertEqual(reader_verse(45016025)[1], "Open Word Bible")
        self.assertEqual(reader_verse(43003016)[1], "Open Word Bible")

    def test_lookup_skips_a_verse_neither_bible_has(self):
        # Matthew 17:21 is in neither text: the range is OWB's, without it.
        from library.scripture import lookup

        data = lookup("Matthew 17:20-22")
        self.assertEqual(data["version"], "Open Word Bible")
        self.assertEqual([v["number"] for v in data["verses"]], [20, 22])

    def test_a_verse_joined_across_chapters_keeps_its_own_number(self):
        # OWB prints Isaiah 64:1 inside 63:19 (the Hebrew's numbering).
        from library.scripture import lookup

        self.assertEqual([v["number"] for v in lookup("Isaiah 64:1")["verses"]], [1])
        self.assertEqual(
            [v["number"] for v in lookup("Isaiah 63:19-64:1")["verses"]], [19]
        )

    def test_lookup_endpoint_range(self):
        res = self.client.get("/api/library/scripture/?ref=Romans 8:28-29")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["verses"]), 2)

    def test_chapter_of_is_where_the_reader_prints_the_verse(self):
        from library.scripture import chapter_of

        self.assertEqual(chapter_of("Romans 8:38-9:2"), (45, 8))
        self.assertEqual(chapter_of("Psalm 23"), (19, 23))
        # OWB prints Isaiah 64:1 inside 63:19, and so does the reader.
        self.assertEqual(chapter_of("Isaiah 64:1"), (23, 63))
        self.assertIsNone(chapter_of("Nope 1:1"))

    def test_lookup_names_the_chapter_in_the_librarys_own_bible(self):
        from library.models import Series

        series = Series.objects.create(slug="the-bible", title="The Bible")
        author = Author.objects.create(slug="owb-x", name="Open Word Bible")
        romans = Book.objects.create(
            author=author, slug="romans", language="en", title="Romans",
            series=series, series_position=45,
        )
        # Introduction, then Romans 1.. as reader chapters 2.. (build_owb_book).
        for order, title in [(1, "Introduction"), (9, "Romans 8"), (10, "Romans 9"), (11, "Romans 7")]:
            Chapter.objects.create(book=romans, order=order, title=title, body_html="<p>x</p>")
        res = self.client.get("/api/library/scripture/?ref=Romans 8:38-9:2")
        self.assertEqual(res.data["bible_chapter"], {"slug": "romans", "order": 9})
        # A chapter the edition doesn't carry, and a book the library hasn't.
        self.assertIsNone(self.client.get("/api/library/scripture/?ref=Romans 3:23").data["bible_chapter"])
        self.assertIsNone(self.client.get("/api/library/scripture/?ref=John 3:16").data["bible_chapter"])
        # A title that disagrees with its order (a drifted layout) is no link.
        self.assertIsNone(self.client.get("/api/library/scripture/?ref=Romans 10:1").data["bible_chapter"])
        romans.is_published = False
        romans.save()
        self.assertIsNone(self.client.get("/api/library/scripture/?ref=Romans 8:28").data["bible_chapter"])

    def test_lookup_endpoint_bad_and_missing(self):
        self.assertEqual(self.client.get("/api/library/scripture/").status_code, 400)
        self.assertEqual(
            self.client.get("/api/library/scripture/?ref=Nope 1:1").status_code, 404
        )

    def test_sermon_body_references_are_annotated(self):
        author = Author.objects.create(slug="cs-scrip", name="Charles Spurgeon")
        Sermon.objects.create(
            author=author,
            slug="faith-and-life",
            language="en",
            title="Faith and Life",
            body_html="<p>Consider Hebrews 11:1 and take heart.</p>",
            sort_order=1,
        )
        res = self.client.get("/api/library/sermons/faith-and-life/?language=en")
        self.assertEqual(res.status_code, 200)
        self.assertIn(
            '<a class="scripture-ref" data-ref="Hebrews 11:1">Hebrews 11:1</a>',
            res.data["body_html"],
        )
        # The reader header needs the author's portrait.
        self.assertIn("author_photo", res.data)


class CitationIndexTests(TestCase):
    def _book(self, slug="cite-book", language="en"):
        author = Author.objects.create(slug=f"a-{slug}", name="A")
        return Book.objects.create(author=author, slug=slug, language=language, title=slug)

    def test_extract_citations_spans_and_dedupe(self):
        from .scripture import extract_citations

        cites = extract_citations(
            "See John 3:16 and again John 3:16; also 1 Cor 13:4-7. Room 5:1 is not a book."
        )
        by_ref = {c["ref"]: c for c in cites}
        self.assertEqual(set(by_ref), {"John 3:16", "1 Cor 13:4-7"})
        self.assertEqual(by_ref["John 3:16"]["count"], 2)
        j = by_ref["John 3:16"]
        self.assertEqual(j["start"], j["end"])  # single verse
        c = by_ref["1 Cor 13:4-7"]
        self.assertEqual(c["end"] - c["start"], 3)  # four-verse span

    def test_index_command_incremental_and_reindex_on_save(self):

        book = self._book()
        ch = Chapter.objects.create(
            book=book, order=1, title="T", body_html="<p>As John 3:16 says.</p>"
        )
        call_command("index_citations")
        self.assertEqual(ch.citations.count(), 1)
        stamped = Chapter.objects.get(pk=ch.pk).citations_indexed_at
        self.assertIsNotNone(stamped)

        # Second run touches nothing (stamp set).
        call_command("index_citations")
        self.assertEqual(
            Chapter.objects.get(pk=ch.pk).citations_indexed_at, stamped
        )

        # A body edit clears the stamp; next run re-indexes.
        ch.refresh_from_db()
        ch.body_html = "<p>Now Romans 8:28 instead.</p>"
        ch.save()
        self.assertIsNone(Chapter.objects.get(pk=ch.pk).citations_indexed_at)
        call_command("index_citations")
        refs = list(ch.citations.values_list("ref_text", flat=True))
        self.assertEqual(refs, ["Romans 8:28"])

    def test_index_command_walks_more_than_one_batch(self):
        from library.management.commands import index_citations as cmd

        book = self._book()
        for order in range(1, 6):
            Chapter.objects.create(
                book=book, order=order, title=f"T{order}",
                body_html="<p>As John 3:16 says.</p>",
            )
        with mock.patch.object(cmd, "BATCH", 2):
            call_command("index_citations")
        self.assertFalse(
            Chapter.objects.filter(citations_indexed_at__isnull=True).exists()
        )
        self.assertEqual(ChapterCitation.objects.filter(chapter__book=book).count(), 5)

    def test_rescan_migration_clears_every_stamp_in_batches(self):
        import importlib

        from django.apps import apps
        from django.utils import timezone

        m = importlib.import_module(
            "library.migrations.0233_rescan_citations_for_roman_prefixes"
        )
        self.assertFalse(m.Migration.atomic)
        book = self._book()
        for order in range(1, 6):
            Chapter.objects.create(book=book, order=order, title=f"T{order}")
        Chapter.objects.update(citations_indexed_at=timezone.now())
        with mock.patch.object(m, "BATCH", 2):
            m.clear_stamps(apps, None)
        self.assertFalse(
            Chapter.objects.filter(citations_indexed_at__isnull=False).exists()
        )

    def test_search_finds_citing_chapters_by_overlap(self):

        book = self._book()
        Chapter.objects.create(
            book=book, order=1, title="Exact",
            body_html="<p>For God so loved the world (John 3:16).</p>",
        )
        Chapter.objects.create(
            book=book, order=2, title="Range",
            body_html="<p>The whole discourse (John 3:1-21) rewards study.</p>",
        )
        Chapter.objects.create(
            book=book, order=3, title="Other",
            body_html="<p>Psalm 23:1 comforts.</p>",
        )
        # Unpublished + wrong-language rows must not leak into results.
        hidden = self._book(slug="hidden-book")
        hidden.is_published = False
        hidden.save()
        Chapter.objects.create(
            book=hidden, order=1, title="H", body_html="<p>John 3:16 too.</p>"
        )
        lg = self._book(slug="cite-book-lg", language="lg")
        Chapter.objects.create(
            book=lg, order=1, title="L", body_html="<p>John 3:16 in lg body.</p>"
        )
        call_command("index_citations")


        results = search_library("John 3:16", "en")
        chapter_hits = [
            (r["book_slug"], r["chapter_order"])
            for r in results
            if r["type"] == "chapter"
        ]
        self.assertIn(("cite-book", 1), chapter_hits)
        self.assertIn(("cite-book", 2), chapter_hits)  # range overlap
        self.assertNotIn(("cite-book", 3), chapter_hits)
        self.assertNotIn(("hidden-book", 1), chapter_hits)
        self.assertNotIn(("cite-book-lg", 1), chapter_hits)
        # exact citation ranks before the wide range, snippet is marker-wrapped
        exact = next(r for r in results if r.get("chapter_order") == 1)
        self.assertIn("⟦John 3:16⟧", exact["snippet"])
        self.assertLess(
            chapter_hits.index(("cite-book", 1)), chapter_hits.index(("cite-book", 2))
        )

    def test_multi_reference_query_uses_exact_intersection(self):
        """"John 3:16 and Romans 8:28" must not match everything in between."""

        book = self._book(slug="span-book")
        Chapter.objects.create(
            book=book, order=1, title="True1",
            body_html="<p>See John 3:16 for the promise.</p>",
        )
        Chapter.objects.create(
            book=book, order=2, title="True2",
            body_html="<p>And Romans 8:28 for the assurance.</p>",
        )
        # Falls inside min..max of the two references but overlaps neither.
        Chapter.objects.create(
            book=book, order=3, title="Between",
            body_html="<p>Acts 2:38 stands between them.</p>",
        )
        call_command("index_citations")


        hits = [
            (r["book_slug"], r["chapter_order"])
            for r in search_library("John 3:16 and Romans 8:28", "en")
            if r["type"] == "chapter"
        ]
        self.assertIn(("span-book", 1), hits)
        self.assertIn(("span-book", 2), hits)
        self.assertNotIn(("span-book", 3), hits)

    def test_full_book_name_with_period_is_not_whole_book(self):
        """"Matthew. 1:23" must index one verse, not 28 chapters."""
        from .scripture import extract_citations

        cites = extract_citations("the words in Matthew. 1:23, well known.")
        self.assertEqual(len(cites), 1)
        self.assertEqual(cites[0]["start"], cites[0]["end"])  # single verse
        self.assertEqual(cites[0]["start"], 40001023)

    def test_bare_book_name_skips_citation_lead(self):
        """"Matthew" is a text query, not a whole-book citation sweep."""

        book = self._book(slug="matt-citer")
        Chapter.objects.create(
            book=book, order=1, title="C",
            body_html="<p>Matthew 5:3 opens the sermon.</p>",
        )
        call_command("index_citations")

        from .search import _base_querysets, _scripture_chapter_hits

        eligible = _base_querysets("en")["chapter"]
        self.assertEqual(_scripture_chapter_hits("Matthew", eligible), [])
        self.assertEqual(len(_scripture_chapter_hits("Matthew 5:3", eligible)), 1)


class FetchVerseTextTests(SimpleTestCase):
    """`fetch_verse_text` — the guard that keeps a shelf's verse authentic.

    A topic quotes one verse verbatim, so the wording must come from that
    language's Bible. Every failure path must return "" so the caller ships no
    verse rather than a paraphrase (translate_topic warns and moves on).
    """

    def _chapter(self, verses):
        return {"reference": "Jeremías 33", "verses": verses}

    def test_returns_the_requested_verse(self):
        from library import translation as m

        with mock.patch.object(
            m,
            "fetch_chapter",
            return_value=self._chapter(
                [
                    {"number": 2, "text": "Asi dice Jehová..."},
                    {"number": 3, "text": "Clama a mí, y te responderé."},
                ]
            ),
        ):
            self.assertEqual(
                m.fetch_verse_text("rv1858", "Jeremiah 33:3"),
                "Clama a mí, y te responderé.",
            )

    def test_blank_when_the_verse_is_not_in_the_chapter(self):
        from library import translation as m

        with mock.patch.object(
            m, "fetch_chapter", return_value=self._chapter([{"number": 1, "text": "x"}])
        ):
            self.assertEqual(m.fetch_verse_text("rv1858", "Jeremiah 33:3"), "")

    def test_blank_on_an_unparseable_or_missing_reference(self):
        from library import translation as m

        with mock.patch.object(m, "fetch_chapter", return_value=None) as fetch:
            self.assertEqual(m.fetch_verse_text("rv1858", "not a reference"), "")
            fetch.assert_not_called()  # nothing to fetch
            self.assertEqual(m.fetch_verse_text("rv1858", ""), "")

    def test_blank_when_the_api_fails(self):
        from library import translation as m

        with mock.patch.object(m, "fetch_chapter", return_value=None):
            self.assertEqual(m.fetch_verse_text("rv1858", "Jeremiah 33:3"), "")


class ScriptureFetchTests(TestCase):
    """fetch_chapter must never cache a TRANSIENT failure as a permanent miss —
    that is how one dropped request silently strips scripture from every later
    chapter citing the same passage (review #28). Only a definitive answer (the
    verses, or a 404) is cached; a persistent transient failure raises."""

    def setUp(self):
        from library import translation

        translation._verse_cache.clear()
        self.addCleanup(translation._verse_cache.clear)

    def _resp(self, status=200, payload=None):
        r = mock.Mock()
        r.status_code = status
        r.ok = 200 <= status < 300
        r.json.return_value = {} if payload is None else payload
        return r

    def test_404_is_a_definitive_miss_and_is_cached(self):
        with mock.patch(
            "library.translation.requests.get", return_value=self._resp(404)
        ) as get:
            self.assertIsNone(fetch_chapter("rv1858", Ref("JHN", 3)))
            self.assertIsNone(fetch_chapter("rv1858", Ref("JHN", 3)))  # served from cache
        self.assertEqual(get.call_count, 1)

    def test_success_returns_and_caches(self):
        payload = {"reference": "John 3", "verses": [{"number": 16, "text": "For God…"}]}
        with mock.patch(
            "library.translation.requests.get", return_value=self._resp(200, payload)
        ) as get:
            self.assertEqual(fetch_chapter("rv1858", Ref("JHN", 3)), payload)
            fetch_chapter("rv1858", Ref("JHN", 3))
        self.assertEqual(get.call_count, 1)

    def test_vietnamese_eth_is_repaired_to_d_with_stroke(self):
        # Take Root's Cadman sets Đ as U+00D0 (Ð); quoted verses must carry the
        # Vietnamese letter the glossary and search use. Other Bibles untouched.
        payload = {
            "book_name": "Giăng",
            "reference": "Giăng 1",
            "verses": [{"number": 1, "text": "Ngôi Lời là \u00d0ức Chúa Trời."}],
        }
        # A fresh body per request, as requests gives: the repair is in place.
        with mock.patch(
            "library.translation.requests.get",
            side_effect=lambda *a, **k: self._resp(200, copy.deepcopy(payload)),
        ):
            vi = fetch_chapter("vietnamese", Ref("JHN", 1))
            other = fetch_chapter("kjv", Ref("JHN", 1))
        self.assertEqual(vi["verses"][0]["text"], "Ngôi Lời là \u0110ức Chúa Trời.")
        self.assertIn("\u00d0", other["verses"][0]["text"])

    def test_korean_baptist_edition_is_restored_to_sereh(self):
        # Take Root's 개역 is a Baptist edition (침례); the 개역 reads 세례.
        payload = {"verses": [{"number": 1, "text": "그 때에 침례 요한이 이르러"}]}
        with mock.patch(
            "library.translation.requests.get",
            side_effect=lambda *a, **k: self._resp(200, copy.deepcopy(payload)),
        ):
            ko = fetch_chapter("korean", Ref("MAT", 3))
        self.assertEqual(ko["verses"][0]["text"], "그 때에 세례 요한이 이르러")

    def test_korean_typos_are_repaired(self):
        payload = {"verses": [
            {"number": 12, "text": "운동력이 있어 죄우에 날선 어떤 검보다도"},
            {"number": 22, "text": "나를 앙망하라 그리하며 구원을 얻으리라"},
        ]}
        with mock.patch(
            "library.translation.requests.get",
            side_effect=lambda *a, **k: self._resp(200, copy.deepcopy(payload)),
        ):
            ko = fetch_chapter("korean", Ref("HEB", 4))
        self.assertEqual(
            [v["text"] for v in ko["verses"]],
            ["운동력이 있어 좌우에 날선 어떤 검보다도", "나를 앙망하라 그리하면 구원을 얻으리라"],
        )

    def test_transient_failure_retries_then_raises_and_is_not_cached(self):
        import requests

        from library.translation import _FETCH_ATTEMPTS, ScriptureUnavailable

        with mock.patch("library.translation.time.sleep"), mock.patch(
            "library.translation.requests.get",
            side_effect=requests.RequestException("timeout"),
        ) as get:
            with self.assertRaises(ScriptureUnavailable):
                fetch_chapter("rv1858", Ref("ROM", 8))
        self.assertEqual(get.call_count, _FETCH_ATTEMPTS)

        # NOT cached: once the API recovers, the same passage fetches cleanly.
        good = self._resp(200, {"verses": [{"number": 1, "text": "x"}]})
        with mock.patch("library.translation.requests.get", return_value=good):
            self.assertTrue(fetch_chapter("rv1858", Ref("ROM", 8)).get("verses"))

    def test_transient_then_success_is_retried(self):
        import requests

        good = self._resp(200, {"verses": [{"number": 1, "text": "x"}]})
        with mock.patch("library.translation.time.sleep"), mock.patch(
            "library.translation.requests.get",
            side_effect=[requests.RequestException("blip"), good],
        ) as get:
            self.assertTrue(fetch_chapter("rv1858", Ref("PSA", 23)).get("verses"))
        self.assertEqual(get.call_count, 2)

    def test_5xx_is_treated_as_transient(self):
        from library.translation import _FETCH_ATTEMPTS, ScriptureUnavailable

        with mock.patch("library.translation.time.sleep"), mock.patch(
            "library.translation.requests.get", return_value=self._resp(503)
        ) as get:
            with self.assertRaises(ScriptureUnavailable):
                fetch_chapter("rv1858", Ref("ISA", 55))
        self.assertEqual(get.call_count, _FETCH_ATTEMPTS)


class EpigraphReferenceTests(SimpleTestCase):
    """A chapter's key verse: the reference its opening epigraph is attributed to."""

    def test_reads_the_attributed_reference_as_written(self):
        from .scripture import epigraph_reference

        self.assertEqual(
            epigraph_reference("“Wherever you go, I will go.” — Ruth 1:16 (BSB) Naomi had lost everything."),
            "Ruth 1:16",
        )
        self.assertEqual(epigraph_reference("“…” – 1 Peter 3:3–4 (BSB)"), "1 Peter 3:3–4")

    def test_needs_the_dash_and_a_real_verse_near_the_top(self):
        from .scripture import EPIGRAPH_WINDOW, epigraph_reference

        self.assertEqual(epigraph_reference("As John 3:16 says, God so loved the world."), "")
        self.assertEqual(epigraph_reference("The keeper — Room 3:16 — waited."), "")
        self.assertEqual(epigraph_reference("x" * EPIGRAPH_WINDOW + " — John 3:16"), "")
        self.assertEqual(epigraph_reference(""), "")


class OpensWithTextTests(SimpleTestCase):
    """A sermon whose body opens on its own text shows the verse once (design #12).

    Shapes taken from the shipped sermons. Precision first: a false True hides
    the verse the sermon is built on; a false False only prints it twice."""

    def _check(self, body, ref):
        from .scripture import opens_with_text

        return opens_with_text(body, ref)

    def test_the_preachers_wording_of_the_text_counts(self):
        # M'Cheyne's KJV against the ASV; no citation in the quote at all.
        castaway = (
            "<blockquote>“I therefore so run, not as uncertainly; so fight I, not as one that "
            "beateth the air; but I keep under my body, and bring it into subjection; lest that "
            "by any means, when I have preached to others, I myself should be a castaway.”"
            "</blockquote> <p>OBSERVE, how earnestly Paul sought the kingdom.</p>"
        )
        self.assertTrue(self._check(castaway, "1 Corinthians 9:26-27"))

    def test_a_short_quote_counts_when_it_cites_the_texts_chapter(self):
        # Maclaren's attribution, roman numerals and all.
        body = "<blockquote>‘Thirsting for God, for the living God.’—PSALM xlii. 2.</blockquote><p>…</p>"
        self.assertTrue(self._check(body, "Psalm 42:2"))

    def test_a_bare_citation_repeats_nothing(self):
        body = "<blockquote> Matthew 11:28 </blockquote><p>Come unto me.</p>"
        self.assertFalse(self._check(body, "Matthew 11:28"))

    def test_a_citation_without_the_verse_is_not_the_text(self):
        # Chrysostom's homily heading names the chapter and quotes none of it.
        body = (
            "<blockquote>Spoken in Antioch in the Old Church, as it was called, while he was a "
            "presbyter, on the subject of the calamity that had befallen the city, 1 Tim. vi. 17."
            "</blockquote><p>…</p>"
        )
        self.assertFalse(self._check(body, "1 Timothy 6:17"))

    def test_a_different_verse_is_not_the_text(self):
        body = "<blockquote>“In the beginning God created the heaven and the earth.”</blockquote><p>…</p>"
        self.assertFalse(self._check(body, "John 3:16"))

    def test_one_verse_does_not_stand_in_for_a_longer_text(self):
        luke = (
            "<blockquote>‘Behold, I send the promise of my Father upon you: but tarry ye in the "
            "city of Jerusalem, until ye be endued with power from on high.’</blockquote><p>…</p>"
        )
        self.assertTrue(self._check(luke, "Luke 24:49"))
        # Two passages: the epigraph would print Acts 1:8 nowhere.
        self.assertFalse(self._check(luke, "Luke 24:49; Acts 1:8"))
        # A whole chapter, quoted one verse of — even when that verse is cited.
        prodigal = "<blockquote>‘A certain man had two sons.’—Luke xv. 11.</blockquote><p>…</p>"
        self.assertFalse(self._check(prodigal, "Luke 15"))

    def test_citing_another_verse_of_the_chapter_is_not_the_text(self):
        body = (
            "<blockquote>‘Except a man be born again, he cannot see the kingdom of God.’"
            "—John iii. 3.</blockquote><p>…</p>"
        )
        self.assertFalse(self._check(body, "John 3:16"))

    def test_only_an_opening_quote_counts(self):
        verse = "<blockquote>For God so loved the world, that he gave his only begotten Son.</blockquote>"
        self.assertTrue(self._check(verse + "<p>…</p>", "John 3:16"))
        self.assertFalse(self._check("<p>Our text.</p>" + verse, "John 3:16"))

    def test_no_text_or_no_body_is_false(self):
        verse = "<blockquote>For God so loved the world, that he gave his only begotten Son.</blockquote>"
        self.assertFalse(self._check(verse, ""))
        self.assertFalse(self._check(verse, "Not a reference"))
        self.assertFalse(self._check("", "John 3:16"))


class BundledOwbBibleTests(SimpleTestCase):
    """``owb-<language>`` Bible ids are served from the bundled OWB text.

    Amharic quotes the Open Word Bible (founder decision, 2026-11-18): every
    Amharic work's Scripture is OWB Amharic Balanced, bundled as
    ``data/bible/owb-am-b.json.gz`` by ``scripts/build_owb_bible.py --language
    am``. The lookup is offline, so a translation job never waits on, or is
    stopped by, the Take Root API for it.
    """

    def test_each_bundle_holds_the_whole_bible(self):
        from library import scripture

        for lang in ("am", "sw", "ja", "es", "fr", "pt", "hi", "uk", "vi", "ko", "ru", "zh", "id"):
            with self.subTest(lang=lang):
                self.assertIn(lang, scripture.owb_languages())
                verses, _joined = scripture._owb(lang)
                self.assertGreater(len(verses), 31000)  # all 66 books, OT and NT
                self.assertIn(1001001, verses)  # Genesis 1:1
                self.assertIn(66022021, verses)  # Revelation 22:21

    def test_fetch_verse_text_reads_the_bundle_without_the_network(self):
        from library import translation as m

        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            john = m.fetch_verse_text("owb-am", "John 3:16")
        self.assertTrue(john.startswith("እግዚአብሔር ለዓለም ያለው ፍቅር"), john)

    def test_a_joined_verse_answers_with_the_text_that_holds_it(self):
        from library import translation as m

        # OWB prints 1 Kings 18:33-34 as one verse, under 33.
        self.assertEqual(
            m.fetch_verse_text("owb-am", "1 Kings 18:34"),
            m.fetch_verse_text("owb-am", "1 Kings 18:33"),
        )

    def test_a_passage_joins_every_verse_of_its_range(self):
        from library import translation as m

        verses = [m.fetch_verse_text("owb-am", f"Psalm 46:{v}") for v in (1, 2, 3)]
        self.assertEqual(m.fetch_passage_text("owb-am", "Psalm 46:1-3"), " ".join(verses))
        self.assertEqual(m.fetch_passage_text("owb-am", "Psalm 46:1\u20133"), " ".join(verses))
        # A single verse, and a cross-chapter end, answer like fetch_verse_text.
        self.assertEqual(m.fetch_passage_text("owb-am", "John 3:16"), m.fetch_verse_text("owb-am", "John 3:16"))
        self.assertEqual(m.fetch_passage_text("owb-am", "John 3:16-4:2"), m.fetch_verse_text("owb-am", "John 3:16"))

    def test_a_passage_prints_a_joined_verse_once(self):
        from library import translation as m

        self.assertEqual(
            m.fetch_passage_text("owb-am", "1 Kings 18:33-34"),
            m.fetch_verse_text("owb-am", "1 Kings 18:33"),
        )

    def test_a_passage_past_the_chapter_end_is_absent(self):
        from library import translation as m

        self.assertEqual(m.fetch_passage_text("owb-am", "Psalm 23:5-9"), "")

    def test_a_chapter_comes_back_in_take_roots_shape(self):
        from library import translation as m

        psalm = m.fetch_chapter("owb-am", m.Ref("PSA", 23))
        self.assertEqual([v["number"] for v in psalm["verses"]], [1, 2, 3, 4, 5, 6])

    def test_an_unknown_owb_language_is_absent_not_a_paraphrase(self):
        from library import translation as m

        self.assertEqual(m.fetch_verse_text("owb-zz", "John 3:16"), "")
        self.assertIsNone(m.fetch_chapter("owb-zz", m.Ref("JHN", 1)))
        self.assertEqual(m.fetch_verse_text("owb-am", "John 99:1"), "")

    def test_english_is_unchanged(self):
        from library import scripture

        self.assertEqual(scripture.owb_verse(43003016), scripture.owb_verse(43003016, "en"))
        self.assertNotEqual(scripture.owb_verse(43003016)[1], scripture.owb_verse(43003016, "am")[1])


    def test_the_canonical_book_order_matches_owbs_verse_ids(self):
        from library import translation as m

        self.assertEqual(len(m.USFM_ORDER), 66)
        self.assertEqual((m.USFM_ORDER[0], m.USFM_ORDER[39], m.USFM_ORDER[-1]), ("GEN", "MAT", "REV"))


class SwahiliAndJapaneseQuoteOwbTests(SimpleTestCase):
    """Swahili and Japanese quote OWB too (founder decision, 2026-11-19).

    Both are bundled like Amharic, both languages' Bible code in the seed is
    their ``owb-`` id (so every translation job reads the bundle, offline), and
    the Japanese bundle carries no ASCII space: OWB's exporter joins poetic
    lines with one, and Japanese writes none.
    """

    def test_the_seed_points_both_languages_at_their_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        for lang in ("sw", "ja"):
            with self.subTest(lang=lang):
                code = SEED_LANGUAGES[lang]["bible"]
                self.assertEqual(code, f"owb-{lang}")
                with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
                    self.assertTrue(m.fetch_verse_text(code, "John 3:16"))

    def test_swahili_reads_the_owb_wording(self):
        from library import translation as m

        self.assertTrue(
            m.fetch_verse_text("owb-sw", "John 3:16").startswith("Kwa maana Mungu aliupenda ulimwengu"),
        )

    def test_japanese_has_no_ascii_space(self):
        from library import scripture

        verses, _joined = scripture._owb("ja")
        spaced = [vid for vid, text in verses.items() if " " in text]
        self.assertEqual(spaced, [])
        # Psalm 23:1 is poetry: its lines now join with nothing between them.
        self.assertEqual(scripture.owb_verse(19023001, "ja")[1], "ダビデの賛歌。主はわたしの羊飼い。わたしが乏しくなることは決してない。")

    def test_a_japanese_passage_joins_without_a_space(self):
        from library import translation as m

        passage = m.fetch_passage_text("owb-ja", "Lamentations 3:22-23")
        self.assertTrue(passage)
        self.assertNotIn(" ", passage)
        self.assertIn(" ", m.fetch_passage_text("owb-sw", "Lamentations 3:22-23"))


class ChineseQuotesOwbTests(SimpleTestCase):
    """Simplified Chinese quotes OWB from its first work (founder decision,
    2026-11-30), offline from its bundle, with no ASCII space (as Japanese) and
    with 他 for God: the bundle is built with the deity_pronoun default, since
    OWB-zh leaves some of God's pronouns outside the setting (Psalm 23:2)."""

    def test_the_seed_points_at_the_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        self.assertEqual(SEED_LANGUAGES["zh"]["bible"], "owb-zh")
        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(m.fetch_verse_text("owb-zh", "John 3:16").startswith("因为神对世界的爱"))

    def test_no_ascii_space_and_one_pronoun_for_god(self):
        from library import scripture

        verses, _joined = scripture._owb("zh")
        self.assertEqual([vid for vid, text in verses.items() if " " in text], [])
        self.assertEqual([vid for vid, text in verses.items() if "祂" in text or "祢" in text], [])
        self.assertEqual(
            scripture.owb_verse(19023002, "zh")[1],
            "他让我在一片青翠的草地上安然躺下；他温和地带我到水边，让我在那里歇息。",
        )


class IndonesianQuotesOwbTests(SimpleTestCase):
    """Indonesian quotes OWB from its first work, offline from its bundle
    (owb-id-b.json.gz), with Allah for God and TUHAN for the divine name."""

    def test_the_seed_points_at_the_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        self.assertEqual(SEED_LANGUAGES["id"]["bible"], "owb-id")
        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(
                m.fetch_verse_text("owb-id", "John 3:16").startswith("Sebab beginilah kasih Allah")
            )

    def test_the_divine_name(self):
        from library import scripture

        self.assertTrue(scripture.owb_verse(19023001, "id")[1].startswith("Mazmur Daud. TUHAN"))


class PersianQuotesOwbTests(SimpleTestCase):
    """Persian quotes OWB from its first work, offline from its bundle
    (owb-fa-b.json.gz), with خدا for God and خداوند for the divine name."""

    def test_the_seed_points_at_the_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        self.assertEqual(SEED_LANGUAGES["fa"]["bible"], "owb-fa")
        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(
                m.fetch_verse_text("owb-fa", "John 3:16").startswith("زیرا محبت خدا به جهان")
            )

    def test_the_divine_name(self):
        from library import scripture

        self.assertTrue(scripture.owb_verse(19023001, "fa")[1].startswith("مزمور داود. خداوند"))


class TagalogQuotesOwbTests(SimpleTestCase):
    """Tagalog quotes OWB from its first work, offline from its bundle
    (owb-tl-b.json.gz), with Diyos for God and PANGINOON for the divine name."""

    def test_the_seed_points_at_the_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        self.assertEqual(SEED_LANGUAGES["tl"]["bible"], "owb-tl")
        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(
                m.fetch_verse_text("owb-tl", "John 3:16").startswith("Sapagkat ganito inibig ng Diyos")
            )

    def test_the_divine_name(self):
        from library import scripture

        self.assertTrue(scripture.owb_verse(19023001, "tl")[1].startswith("Awit ni David. Ang PANGINOON"))


class ArabicBundleTests(SimpleTestCase):
    """OWB renders all 66 books in Arabic, so it is bundled (owb-ar-b.json.gz)
    and read offline. Arabic's seed still names Van Dyck: bundling makes OWB
    available, it does not switch what Arabic translations quote."""

    def test_it_reads_offline(self):
        from library import translation as m

        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(
                m.fetch_verse_text("owb-ar", "John 3:16").startswith("فقد بلغت محبّة الله للعالم")
            )

    def test_every_verse_is_there(self):
        from library import scripture

        english, _ = scripture._owb("en")
        verses, _ = scripture._owb("ar")
        self.assertEqual(set(verses), set(english))


class HausaQuotesOwbTests(SimpleTestCase):
    """Hausa quotes OWB from its first work, offline from its bundle
    (owb-ha-b.json.gz), with Allah for God and UBANGIJI for the divine name."""

    def test_the_seed_points_at_the_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        self.assertEqual(SEED_LANGUAGES["ha"]["bible"], "owb-ha")
        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(
                m.fetch_verse_text("owb-ha", "John 3:16").startswith("Gama ƙaunar Allah ga duniya")
            )

    def test_the_divine_name(self):
        from library import scripture

        self.assertTrue(scripture.owb_verse(19023001, "ha")[1].startswith("Zaburar Dawuda. UBANGIJI"))


class PunjabiQuotesOwbTests(SimpleTestCase):
    """Punjabi quotes OWB from its first work, offline from its bundle
    (owb-pa-b.json.gz), with ਪਰਮੇਸ਼ੁਰ for God and ਪ੍ਰਭੂ for the divine name."""

    def test_the_seed_points_at_the_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        self.assertEqual(SEED_LANGUAGES["pa"]["bible"], "owb-pa")
        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(
                m.fetch_verse_text("owb-pa", "John 3:16").startswith("ਕਿਉਂਕਿ ਸੰਸਾਰ ਲਈ ਪਰਮੇਸ਼ੁਰ ਦਾ ਪਿਆਰ")
            )

    def test_the_divine_name(self):
        from library import scripture

        self.assertTrue(scripture.owb_verse(19023001, "pa")[1].startswith("ਦਾਊਦ ਦਾ ਭਜਨ। ਪ੍ਰਭੂ"))
        # Job 38-42's source records say "DN" for the divine name's markup, and the
        # first bundle printed "DN" ten times (scripts/build_owb_bible.py).
        verse = scripture.owb_verse(18042007, "pa")[1]
        self.assertNotIn("DN", verse)
        self.assertIn("ਪ੍ਰਭੂ", verse)


class UrduQuotesOwbTests(SimpleTestCase):
    """Urdu quotes OWB from its first work, offline from its bundle
    (owb-ur-b.json.gz), with خدا for God and خداوند for the divine name."""

    def test_the_seed_points_at_the_bundle(self):
        from library import translation as m
        from library.language_seed import SEED_LANGUAGES

        self.assertEqual(SEED_LANGUAGES["ur"]["bible"], "owb-ur")
        with mock.patch.object(m.requests, "get", side_effect=AssertionError("network")):
            self.assertTrue(
                m.fetch_verse_text("owb-ur", "John 3:16").startswith("کیونکہ خدا کو دنیا سے ایسی محبت تھی")
            )

    def test_the_divine_name(self):
        from library import scripture

        self.assertTrue(scripture.owb_verse(19023001, "ur")[1].startswith("داؤد کا زبور۔ خداوند"))
