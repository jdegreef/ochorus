"""Review-queue tests: coverage, gating, decisions, undo.

The regression that motivated most of this: sermons were absent from the queue
while 74 of them shipped unreviewed — more than the books that *were* listed —
so clearing the screen implied an empty backlog that was not empty.
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import (
    Author,
    AuthorTranslation,
    Book,
    Chapter,
    Language,
    ReviewOutcome,
    Sermon,
    TranslationNote,
)
from .qa import translation_flags


class TranslationFlagsTests(TestCase):
    def test_ordered_sequence_not_counts(self):
        """Equal tag COUNTS with a different order must not pass."""
        src = "<p>a</p><li>b</li>"
        tgt = "<li>a</li><p>b</p>"
        f = translation_flags(src, tgt, language="sw", kind="sermon")
        self.assertEqual(f["tag_counts"], [4, 4])
        self.assertFalse(f["tags_match"])

    def test_identical_sequence_matches(self):
        src = "<p>one two three</p>"
        tgt = "<p>moja mbili tatu</p>"
        self.assertTrue(translation_flags(src, tgt, language="sw", kind="sermon")["tags_match"])

    def test_ratio_reported_with_its_band(self):
        f = translation_flags(
            "<p>" + " ".join(["w"] * 100) + "</p>",
            "<p>" + " ".join(["n"] * 83) + "</p>",
            language="sw",
            kind="sermon",
        )
        self.assertEqual(f["ratio"], 83.0)
        self.assertEqual(f["band"], [73.6, 93.5])
        self.assertTrue(f["ratio_in_band"])

    def test_missing_band_is_none_not_a_neighbours(self):
        """An unmeasured (language, type) has no band — never borrow one."""
        f = translation_flags("<p>a</p>", "<p>b</p>", language="zz", kind="sermon")
        self.assertIsNone(f["band"])
        self.assertIsNone(f["ratio_in_band"])

    def test_mixed_quote_styles_flagged(self):
        mixed = '<p>“curly” and "straight"</p>'
        self.assertFalse(
            translation_flags("<p>x</p>", mixed, language="sw", kind="sermon")[
                "quote_style_consistent"
            ]
        )
        for body in ('<p>“curly” only</p>', '<p>"straight" only</p>'):
            self.assertTrue(
                translation_flags("<p>x</p>", body, language="sw", kind="sermon")[
                    "quote_style_consistent"
                ]
            )


@override_settings(DEBUG=True)  # loopback admin bypass, as the other admin suites do
class ReviewQueueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("admin-review-queue")
        cls.detail_url = reverse("admin-review-detail")
        cls.author = Author.objects.create(slug="a-b-simpson", name="A. B. Simpson")
        for lang, st in (
            ("en", Book.SourceType.PUBLIC_DOMAIN),
            ("sw", Book.SourceType.AI_UNREVIEWED),
        ):
            Sermon.objects.create(
                author=cls.author,
                slug="possibilities",
                language=lang,
                title=f"Possibilities {lang}",
                body_html="<p>one</p><p>two</p>",
                source_type=st,
            )
        for lang, st in (
            ("en", Book.SourceType.PUBLIC_DOMAIN),
            ("sw", Book.SourceType.AI_UNREVIEWED),
        ):
            b = Book.objects.create(
                author=cls.author, slug="waiting", language=lang, title=f"Waiting {lang}",
                source_type=st,
            )
            Chapter.objects.create(book=b, order=1, title="One", body_html="<p>x</p>")
        AuthorTranslation.objects.create(
            author=cls.author, language="sw", bio="Fupi", bio_html="<p>Ndefu</p>", reviewed=False
        )

    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            username="a", email="admin@example.com", password="x"
        )
        self.client.force_login(self.admin)

    def _get(self, **params):
        return self.client.get(self.url, params).json()

    def test_every_row_carries_a_risk_and_the_risk_sort_orders_by_it(self):
        data = self._get(sort="risk")
        scores = [r["risk"]["score"] for r in data["results"]]
        self.assertTrue(scores)
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(isinstance(r["risk"]["reasons"], list) for r in data["results"]))

    def test_sermons_appear(self):
        """The regression this suite exists for."""
        kinds = {r["kind"] for r in self._get()["results"]}
        self.assertIn("sermon", kinds)
        self.assertEqual(kinds, {"book", "sermon", "bio"})

    def test_public_domain_originals_are_not_queued(self):
        slugs = {(r["kind"], r["language"]) for r in self._get()["results"]}
        self.assertNotIn(("sermon", "en"), slugs)

    def test_a_retired_duplicate_is_not_queued(self):
        # corrections.RETIRED_BOOKS: nobody reads it again, so nothing to review.
        b = Book.objects.create(
            author=self.author, slug="lord-teach-us-to-pray-2", language="sw", title="Retired",
            is_published=False, source_type=Book.SourceType.AI_UNREVIEWED,
        )
        Chapter.objects.create(book=b, order=1, title="One", body_html="<p>x</p>")
        slugs = {r["slug"] for r in self._get()["results"]}
        self.assertNotIn("lord-teach-us-to-pray-2", slugs)
        self.assertIn("waiting", slugs)

    def test_facets_and_filters(self):
        data = self._get()
        self.assertEqual(data["facets"]["kind"]["sermon"], 1)
        only = self._get(kind="sermon")
        self.assertEqual(only["filtered"], 1)
        self.assertEqual(only["results"][0]["kind"], "sermon")
        self.assertEqual(only["total"], 3, "total stays the unfiltered backlog")

    def test_slug_narrows_to_one_work_even_when_sent_back(self):
        """The coverage matrix deep-links an AI· cell here by slug. A translation
        marked needs-work has left the default (undecided) list, but the cell
        still reads AI· — so a slug view shows it rather than landing empty."""
        ReviewOutcome.objects.create(
            kind="book", slug="waiting", language="sw", outcome="needs_work", reviewer="r"
        )
        data = self._get(slug="waiting")
        self.assertEqual(
            [(r["kind"], r["language"]) for r in data["results"]], [("book", "sw")]
        )
        self.assertEqual(data["results"][0]["outcome"]["outcome"], "needs_work")
        # Kind and language still narrow within it.
        self.assertEqual(self._get(slug="waiting", kind="sermon")["filtered"], 0)
        self.assertEqual(self._get(slug="waiting", language="sw")["filtered"], 1)

    def test_language_names_come_from_the_registry(self):
        """The queue labels its own languages, so the frontend holds no map."""
        self.assertEqual(self._get()["language_names"]["sw"], "Swahili")

    def test_a_language_added_without_a_deploy_reads_as_itself(self):
        """The failure this replaces.

        Adding a language is an admin action, not a deploy — and every one of
        its first translations is ai_unreviewed, so its whole catalogue arrives
        in THIS queue before it shows up anywhere else. A map compiled into the
        frontend cannot contain a row created after that build, so the language
        a reviewer most needs named is the one that rendered as "FR".
        """
        Language.objects.create(
            code="fr", name="French", native_name="Français", status=Language.Status.DRAFT
        )
        b = Book.objects.create(
            author=self.author, slug="waiting", language="fr", title="En attendant",
            source_type=Book.SourceType.AI_UNREVIEWED,
        )
        Chapter.objects.create(book=b, order=1, title="Un", body_html="<p>x</p>")

        data = self._get()
        self.assertIn("fr", data["facets"]["language"], "precondition: it is in the queue")
        self.assertEqual(data["language_names"]["fr"], "French")

    def test_an_unknown_code_still_gets_a_label(self):
        """Old content carrying a code with no registry row must not 500 or vanish.

        `languages.entry` falls back to the code itself, which is what the
        frontend would have shown anyway — the point is that it is present.
        """
        b = Book.objects.create(
            author=self.author, slug="waiting", language="zz", title="Zed",
            source_type=Book.SourceType.AI_UNREVIEWED,
        )
        Chapter.objects.create(book=b, order=1, title="One", body_html="<p>x</p>")
        self.assertEqual(self._get()["language_names"]["zz"], "zz")

    def test_every_queued_language_is_named(self):
        """No row can render a bare code — the map covers the queue, not a guess."""
        data = self._get()
        for row in data["results"]:
            self.assertIn(row["language"], data["language_names"])
        for code in data["facets"]["language"]:
            self.assertIn(code, data["language_names"])

    def test_mechanical_flags_attached_to_the_page(self):
        row = next(r for r in self._get(kind="sermon")["results"] if r["kind"] == "sermon")
        self.assertIsNotNone(row["flags"])
        self.assertTrue(row["flags"]["tags_match"])

    def test_approve_flips_source_type_and_records_who(self):
        res = self.client.post(
            self.url,
            {"items": [{"kind": "sermon", "slug": "possibilities", "language": "sw"}],
             "outcome": "approved"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        s = Sermon.objects.get(slug="possibilities", language="sw")
        self.assertEqual(s.source_type, Book.SourceType.AI_REVIEWED)
        o = ReviewOutcome.objects.get(kind="sermon", slug="possibilities", language="sw")
        self.assertEqual(o.outcome, "approved")
        self.assertIsInstance(o.reviewer, str)

    def test_needs_work_keeps_it_unreviewed_and_keeps_the_note(self):
        self.client.post(
            self.url,
            {"items": [{"kind": "sermon", "slug": "possibilities", "language": "sw"}],
             "outcome": "needs_work", "note": "Ezek 36:32 wording"},
            content_type="application/json",
        )
        s = Sermon.objects.get(slug="possibilities", language="sw")
        self.assertEqual(s.source_type, Book.SourceType.AI_UNREVIEWED)
        self.assertEqual(
            ReviewOutcome.objects.get(slug="possibilities").note, "Ezek 36:32 wording"
        )
        # It leaves the awaiting-review list, so it can't be mistaken for unopened.
        self.assertNotIn(
            "sermon", {r["kind"] for r in self._get()["results"]}
        )
        self.assertEqual(self._get(lane="needs_work")["filtered"], 1)

    def test_undo_returns_it_to_the_queue(self):
        self.client.post(
            self.url,
            {"items": [{"kind": "sermon", "slug": "possibilities", "language": "sw"}],
             "outcome": "approved"},
            content_type="application/json",
        )
        res = self.client.delete(
            f"{self.url}?kind=sermon&slug=possibilities&language=sw"
        )
        self.assertEqual(res.status_code, 200)
        s = Sermon.objects.get(slug="possibilities", language="sw")
        self.assertEqual(s.source_type, Book.SourceType.AI_UNREVIEWED)
        self.assertFalse(ReviewOutcome.objects.filter(slug="possibilities").exists())
        self.assertIn("sermon", {r["kind"] for r in self._get()["results"]})

    def test_bulk_approve_skips_flagged_rows_server_side(self):
        """The gate must hold even if the client asks for a flagged row."""
        TranslationNote.objects.create(
            kind="sermon", slug="possibilities", language="sw",
            reference="Ezekiel 36:32", status=TranslationNote.Status.SELF_RENDERED,
        )
        # The bio is examined-and-clean, so only the flagged sermon is held back.
        TranslationNote.objects.create(
            kind="bio", slug="a-b-simpson", language="sw",
            reference="John 3:16", status=TranslationNote.Status.MINED,
            source_file="the-way-to-god.sw.json",
        )
        res = self.client.post(
            self.url,
            {"items": [
                {"kind": "sermon", "slug": "possibilities", "language": "sw"},
                {"kind": "bio", "slug": "a-b-simpson", "language": "sw"},
            ], "outcome": "approved"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 207)
        body = res.json()
        self.assertEqual([d["kind"] for d in body["decided"]], ["bio"])
        self.assertEqual(body["skipped"][0]["kind"], "sermon")
        self.assertIn("unverified", body["skipped"][0]["reason"])
        self.assertEqual(
            Sermon.objects.get(slug="possibilities", language="sw").source_type,
            Book.SourceType.AI_UNREVIEWED,
        )

    def test_bulk_approve_fails_closed_when_nothing_is_recorded(self):
        """No notes must mean NOT eligible, never 'nothing found'.

        The gate shipped permissive: an item the pipeline had never examined
        carried no TranslationNote rows, was therefore not "flagged", and sailed
        through a bulk approve. With 148 of 149 items un-noted that inverted the
        gate's purpose — it waved through everything it existed to hold back.
        """
        res = self.client.post(
            self.url,
            {"items": [
                {"kind": "sermon", "slug": "possibilities", "language": "sw"},
                {"kind": "bio", "slug": "a-b-simpson", "language": "sw"},
            ], "outcome": "approved"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        body = res.json()
        self.assertEqual(body["decided"], [])
        self.assertEqual(len(body["skipped"]), 2)
        self.assertTrue(all("no scripture notes" in s["reason"] for s in body["skipped"]))
        self.assertEqual(
            Sermon.objects.get(slug="possibilities", language="sw").source_type,
            Book.SourceType.AI_UNREVIEWED,
        )

    def test_bulk_approve_allows_an_examined_and_clean_row(self):
        """Recorded notes with nothing self-rendered IS eligible."""
        TranslationNote.objects.create(
            kind="sermon", slug="possibilities", language="sw",
            reference="Mark 9:23", status=TranslationNote.Status.MINED,
            source_file="jesus-himself-2.sw.json",
        )
        TranslationNote.objects.create(
            kind="bio", slug="a-b-simpson", language="sw",
            reference="John 3:16", status=TranslationNote.Status.MINED,
            source_file="the-way-to-god.sw.json",
        )
        res = self.client.post(
            self.url,
            {"items": [
                {"kind": "sermon", "slug": "possibilities", "language": "sw"},
                {"kind": "bio", "slug": "a-b-simpson", "language": "sw"},
            ], "outcome": "approved"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()["decided"]), 2)

    def test_notes_recorded_is_exposed_so_the_ui_can_say_so(self):
        row = next(r for r in self._get()["results"] if r["kind"] == "sermon")
        self.assertFalse(row["notes_recorded"])
        TranslationNote.objects.create(
            kind="sermon", slug="possibilities", language="sw",
            reference="Mark 9:23", status=TranslationNote.Status.MINED,
        )
        row = next(r for r in self._get()["results"] if r["kind"] == "sermon")
        self.assertTrue(row["notes_recorded"])

    def test_single_approve_of_a_flagged_row_is_allowed(self):
        """Gating is about BULK; an individual reviewer may still approve."""
        TranslationNote.objects.create(
            kind="sermon", slug="possibilities", language="sw",
            reference="Ezekiel 36:32", status=TranslationNote.Status.SELF_RENDERED,
        )
        res = self.client.post(
            self.url,
            {"items": [{"kind": "sermon", "slug": "possibilities", "language": "sw"}],
             "outcome": "approved"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)

    def test_flagged_filter_and_counts(self):
        TranslationNote.objects.create(
            kind="sermon", slug="possibilities", language="sw",
            reference="Ezekiel 36:32", status=TranslationNote.Status.SELF_RENDERED,
            job_issue=425, pull_request=910,
        )
        TranslationNote.objects.create(
            kind="sermon", slug="possibilities", language="sw",
            reference="Isaiah 1:18", status=TranslationNote.Status.MINED,
            source_file="prevailing-prayer.sw.json",
        )
        data = self._get(lane="verses")
        self.assertEqual(data["filtered"], 1)
        row = data["results"][0]
        self.assertEqual(row["notes"]["self_rendered"], 1)
        self.assertEqual(row["notes"]["mined"], 1)
        self.assertEqual(row["provenance"], {"job_issue": 425, "pull_request": 910})
        self.assertEqual(data["lanes"]["verses"], 1)

    def test_detail_returns_aligned_blocks(self):
        data = self.client.get(
            self.detail_url,
            {"kind": "sermon", "slug": "possibilities", "language": "sw"},
        ).json()
        self.assertTrue(data["aligned"])
        self.assertEqual(data["block_counts"], [2, 2])
        self.assertEqual(data["source"]["blocks"], ["one", "two"])

    def test_detail_reports_misalignment_rather_than_pairing_anyway(self):
        s = Sermon.objects.get(slug="possibilities", language="sw")
        s.body_html = "<p>moja</p>"
        s.save()
        data = self.client.get(
            self.detail_url,
            {"kind": "sermon", "slug": "possibilities", "language": "sw"},
        ).json()
        self.assertFalse(data["aligned"])
        self.assertEqual(data["block_counts"], [2, 1])

    def test_pagination_reports_pages(self):
        data = self._get()
        self.assertEqual(data["page"], 1)
        self.assertGreaterEqual(data["pages"], 1)
        self.assertEqual(len(data["results"]), data["filtered"])

    def test_lanes_partition_the_queue(self):
        """Every undecided row is in exactly one lane, counted for the view."""
        TranslationNote.objects.create(
            kind="sermon", slug="possibilities", language="sw",
            reference="Ezekiel 36:32", status=TranslationNote.Status.SELF_RENDERED,
        )
        TranslationNote.objects.create(
            kind="bio", slug="a-b-simpson", language="sw",
            reference="John 3:16", status=TranslationNote.Status.MINED,
        )
        data = self._get()
        self.assertEqual(
            data["lanes"], {"ready": 1, "verses": 1, "unexamined": 1, "needs_work": 0}
        )
        lanes = {r["kind"]: r["lane"] for r in data["results"]}
        self.assertEqual(lanes, {"sermon": "verses", "bio": "ready", "book": "unexamined"})
        for lane, kind in (("ready", "bio"), ("verses", "sermon"), ("unexamined", "book")):
            self.assertEqual([r["kind"] for r in self._get(lane=lane)["results"]], [kind])

    def test_lane_counts_follow_the_type_in_view(self):
        data = self._get(kind="book")
        self.assertEqual(
            data["lanes"], {"ready": 0, "verses": 0, "unexamined": 1, "needs_work": 0}
        )

    def test_needs_work_lane_lists_sent_back_items(self):
        self.client.post(
            self.url,
            {"items": [{"kind": "book", "slug": "waiting", "language": "sw"}],
             "outcome": "needs_work", "note": "Chapter 1 drops a verse."},
            content_type="application/json",
        )
        data = self._get(lane="needs_work")
        self.assertEqual([r["kind"] for r in data["results"]], ["book"])
        # Sent back means its own lane, never "ready" — whatever its notes say.
        self.assertEqual(data["results"][0]["lane"], "needs_work")
        # A coverage deep link (slug) still honours the lane picked on top of it.
        self.assertEqual(self._get(slug="waiting", lane="ready")["results"], [])
        self.assertEqual(data["lanes"]["needs_work"], 1)
        self.assertEqual(data["lanes"]["unexamined"], 2)  # sermon + bio; the book left

    def test_remaining_sort_puts_nearly_finished_items_first(self):
        for ref in ("Isaiah 1:18", "Isaiah 1:19", "Isaiah 1:20"):
            TranslationNote.objects.create(
                kind="sermon", slug="possibilities", language="sw",
                reference=ref, status=TranslationNote.Status.SELF_RENDERED,
            )
        TranslationNote.objects.create(
            kind="book", slug="waiting", language="sw",
            reference="John 1:1", status=TranslationNote.Status.SELF_RENDERED,
        )
        data = self._get(lane="verses", sort="remaining")
        self.assertEqual([r["kind"] for r in data["results"]], ["book", "sermon"])

    def test_oldest_created_at_is_the_queue_age(self):
        data = self._get()
        dates = [r["created_at"] for r in data["results"] if r["created_at"]]
        self.assertEqual(data["oldest_created_at"], min(dates))
