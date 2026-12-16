"""The weekly recap (emails/weekly_recap.py)."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, timedelta
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import UserProfile
from library.models import Author, Book, Chapter, Sermon
from reading.models import ReadingDay, ReadingProgress, ReadingSession, WorkKind

from . import copy as copy_mod
from . import weekly_recap as recap
from .blocks import BlockType
from .models import EmailEvent, EmailMessage, EmailSubscription, EventType, SendStatus
from .rendering import render_blocks
from .tests import SENDING, _make_profile, _sent_email

#: Sunday 13 December 2026, 19:00 UTC: Sunday evening for a reader in UTC.
SUNDAY = date(2026, 12, 13)
NOW = datetime(2026, 12, 13, 19, 0, tzinfo=UTC)
MONDAY = SUNDAY - timedelta(days=6)


def _reader(age_days: float = 30, *, tz: str = "", **kw) -> UserProfile:
    """A reader who signed up ``age_days`` before :data:`NOW`."""
    profile = _make_profile(**kw)
    UserProfile.objects.filter(pk=profile.pk).update(
        created_at=NOW - timedelta(days=age_days), timezone=tz
    )
    profile.refresh_from_db()
    return profile


def _read_on(profile, *days: date):
    for day in days:
        ReadingDay.objects.create(profile=profile, day=day)


def _recap_sent(profile, sunday: date, *, at: datetime | None = None) -> EmailMessage:
    message = _sent_email(
        profile,
        recap.STEP,
        key=f"lifecycle:{recap.STEP}:{sunday.isoformat()}:{profile.pk}",
    )
    EmailMessage.objects.filter(pk=message.pk).update(sent_at=at or NOW)
    message.refresh_from_db()
    return message


def _book(slug: str, language: str = "en", title: str = "", **kw) -> Book:
    author, _ = Author.objects.get_or_create(
        slug="recap-author", defaults={"name": "Author"}
    )
    return Book.objects.create(
        author=author, slug=slug, language=language, title=title or slug.title(), **kw
    )


def _types(built: dict) -> list[str]:
    return [b["type"] for b in built["content"]["blocks"]]


def _texts(built: dict) -> str:
    return "\n".join(
        b.get("text", "") or b.get("caption", "") or b.get("label", "")
        for b in built["content"]["blocks"]
    )


class WindowTests(TestCase):
    def test_sunday_from_six_until_ten_in_the_evening(self):
        def at(day, hour, minute=0):
            return datetime(2026, 12, day, hour, minute, tzinfo=UTC)

        self.assertTrue(recap._in_window(at(13, 18)))
        self.assertTrue(recap._in_window(at(13, 21, 59)))
        self.assertFalse(recap._in_window(at(13, 17, 59)))
        self.assertFalse(recap._in_window(at(13, 22)))
        self.assertFalse(recap._in_window(at(12, 19)))  # Saturday
        self.assertFalse(recap._in_window(at(14, 19)))  # Monday


class CandidateTests(TestCase):
    def test_readers_whose_sunday_evening_it_is(self):
        due = [_reader(tz=""), _reader(tz="Europe/London")]
        _reader(tz="Asia/Tokyo")  # 04:00 Monday there
        _reader(tz="America/Los_Angeles")  # 11:00 Sunday there
        self.assertEqual(recap.candidates(NOW), due)

    def test_an_unknown_zone_is_read_as_utc(self):
        due = _reader(tz="Not/AZone")
        self.assertEqual(recap.candidates(NOW), [due])

    def test_no_query_when_it_cannot_be_sunday_evening_anywhere(self):
        _reader()
        with self.assertNumQueries(0):
            self.assertEqual(recap.candidates(NOW - timedelta(days=2)), [])

    def test_one_query_when_no_reader_is_in_the_window(self):
        _reader(tz="Asia/Tokyo")
        with self.assertNumQueries(1):
            self.assertEqual(recap.candidates(NOW), [])

    def test_readers_who_turned_the_recap_off_are_left_out(self):
        off = _reader()
        subscription, _ = EmailSubscription.objects.get_or_create(profile=off)
        subscription.stream_prefs = {"weekly_recap": False}
        subscription.save()
        on = _reader()
        EmailSubscription.objects.get_or_create(profile=on)
        no_row_yet = _reader()
        self.assertEqual(recap.candidates(NOW), [on, no_row_yet])

    def test_a_failed_send_is_tried_again(self):
        profile = _reader()
        message = _recap_sent(profile, SUNDAY)
        EmailMessage.objects.filter(pk=message.pk).update(status=SendStatus.FAILED)
        self.assertEqual(recap.candidates(NOW), [profile])

    def test_new_readers_and_readers_already_sent_this_week_are_left_out(self):
        _reader(age_days=5)
        sent = _reader()
        _recap_sent(sent, SUNDAY)
        last_week = _reader()
        _recap_sent(last_week, SUNDAY - timedelta(days=7))
        self.assertEqual(recap.candidates(NOW), [last_week])


class WhoTests(TestCase):
    def test_waits_five_days_after_getting_started(self):
        profile = _reader(age_days=10)
        gs = _sent_email(
            profile, "pick_plan", key=f"lifecycle:getting_started:{profile.pk}"
        )
        EmailMessage.objects.filter(pk=gs.pk).update(sent_at=NOW - timedelta(days=3))
        self.assertFalse(recap._getting_started_behind(profile, NOW))
        EmailMessage.objects.filter(pk=gs.pk).update(sent_at=NOW - timedelta(days=5))
        self.assertTrue(recap._getting_started_behind(profile, NOW))

    def test_a_reader_never_sent_getting_started_waits_for_its_window(self):
        self.assertTrue(recap._getting_started_behind(_reader(age_days=10), NOW))
        self.assertFalse(recap._getting_started_behind(_reader(age_days=8), NOW))

    def test_stops_after_four_recaps_with_no_reading_and_no_opens(self):
        profile = _reader(age_days=60)
        sent = [
            _recap_sent(
                profile, SUNDAY - timedelta(days=7 * i), at=NOW - timedelta(days=7 * i)
            )
            for i in range(1, recap.STOP_AFTER + 1)
        ]
        self.assertTrue(recap.stopped(profile))
        # An open of any of them starts it again...
        event = EmailEvent.objects.create(
            message=sent[0], type=EventType.OPENED, occurred_at=NOW - timedelta(days=6)
        )
        self.assertFalse(recap.stopped(profile))
        event.delete()
        # ...and so does reading.
        _read_on(profile, SUNDAY - timedelta(days=10))
        self.assertFalse(recap.stopped(profile))

    def test_the_four_weeks_are_the_readers_own(self):
        # Far east of UTC, the oldest recap went out on Sunday morning UTC; a
        # day read in the week that recap covered still counts as reading.
        profile = _reader(age_days=60, tz="Pacific/Kiritimati")  # UTC+14
        for i in range(1, recap.STOP_AFTER + 1):
            sunday = SUNDAY - timedelta(days=7 * i)
            at = datetime(sunday.year, sunday.month, sunday.day, 5, tzinfo=UTC)
            _recap_sent(profile, sunday, at=at)
        oldest = SUNDAY - timedelta(days=7 * recap.STOP_AFTER)
        _read_on(profile, oldest - timedelta(days=7))  # the week before: doesn't count
        self.assertTrue(recap.stopped(profile))
        _read_on(profile, oldest - timedelta(days=6))  # Monday of the first quiet week
        self.assertFalse(recap.stopped(profile))

    def test_fewer_than_four_recaps_do_not_stop_an_active_reader(self):
        profile = _reader(age_days=60)
        for i in range(1, recap.STOP_AFTER):
            _recap_sent(
                profile, SUNDAY - timedelta(days=7 * i), at=NOW - timedelta(days=7 * i)
            )
        _read_on(profile, SUNDAY - timedelta(days=20))
        self.assertFalse(recap.stopped(profile, NOW))

    def test_a_reader_already_quiet_four_weeks_gets_none(self):
        # A long-dormant account the day email is switched on: no recap has
        # gone out yet, and none should.
        profile = _reader(age_days=200)
        _read_on(profile, SUNDAY - timedelta(weeks=recap.STOP_AFTER, days=1))
        self.assertTrue(recap.stopped(profile, NOW))
        # Reading again starts it...
        ReadingDay.objects.create(profile=profile, day=SUNDAY - timedelta(days=3))
        self.assertFalse(recap.stopped(profile, NOW))

    def test_a_dormant_reader_who_opens_an_email_gets_it_again(self):
        profile = _reader(age_days=200)
        welcome = _sent_email(profile, "welcome")
        EmailEvent.objects.create(
            message=welcome, type=EventType.OPENED, occurred_at=NOW - timedelta(days=2)
        )
        self.assertFalse(recap.stopped(profile, NOW))

    def test_a_dormant_reader_opening_a_test_does_not_count(self):
        profile = _reader(age_days=200)
        test = _sent_email(profile, "welcome")
        EmailMessage.objects.filter(pk=test.pk).update(is_test=True)
        EmailEvent.objects.create(
            message=test, type=EventType.OPENED, occurred_at=NOW - timedelta(days=2)
        )
        self.assertTrue(recap.stopped(profile, NOW))

    def test_a_new_reader_who_has_not_read_yet_still_gets_four_weeks(self):
        # The quiet weeks count from when the recap could first reach them.
        settled_days = recap._SURELY_SETTLED.days
        weeks = recap.STOP_AFTER * 7
        self.assertFalse(recap.stopped(_reader(age_days=settled_days + weeks - 1), NOW))
        self.assertTrue(recap.stopped(_reader(age_days=settled_days + weeks + 1), NOW))

    def test_a_dormant_reader_who_signs_in_gets_it_again(self):
        # Coming back counts even before they open a chapter: they may have
        # just switched the recap on.
        profile = _reader(age_days=200)
        self.assertTrue(recap.stopped(profile, NOW))
        UserProfile.objects.filter(pk=profile.pk).update(
            last_seen_at=NOW - timedelta(days=1)
        )
        profile.refresh_from_db()
        self.assertFalse(recap.stopped(profile, NOW))

    def test_a_reader_who_has_had_a_recap_goes_on_to_four(self):
        # Only a reader no recap has reached is judged by the quiet weeks
        # before it; anyone else gets the four quiet recaps of the first rule.
        profile = _reader(age_days=200)
        _read_on(profile, SUNDAY - timedelta(days=34))
        for i in (1, 2):
            _recap_sent(
                profile, SUNDAY - timedelta(days=7 * i), at=NOW - timedelta(days=7 * i)
            )
        self.assertFalse(recap.stopped(profile, NOW))

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_send_due_skips_a_dormant_reader(self, send):
        profile = _reader(age_days=200)
        self.assertIsNone(recap.send_due(profile, NOW))
        send.assert_not_called()


def _blocks(built: dict, kind: str) -> list[dict]:
    return [b for b in built["content"]["blocks"] if b["type"] == kind]


def _chapters(book: Book, *titles: str) -> None:
    for order, title in enumerate(titles, start=1):
        Chapter.objects.create(
            book=book, order=order, title=title, body_html="<p>x</p>"
        )


def _session(profile, slug: str, seconds: int, *, kind=WorkKind.BOOK, language="en"):
    ReadingSession.objects.create(
        profile=profile,
        client_id=f"{kind}-{slug}-{language}",
        started_at=NOW - timedelta(days=1),
        last_seen_at=NOW - timedelta(days=1),
        seconds=seconds,
        kind=kind,
        book_slug=slug,
        language=language,
    )


def _progress(profile, slug: str, language="en", **kw) -> ReadingProgress:
    return ReadingProgress.objects.create(
        profile=profile, kind=WorkKind.BOOK, book_slug=slug, language=language, **kw
    )


class ActiveWeekTests(TestCase):
    def setUp(self):
        self.profile = _reader()
        self.subscription, _ = EmailSubscription.objects.get_or_create(
            profile=self.profile
        )

    def _built(self):
        return recap.content(self.profile, self.subscription, NOW)

    def _stats(self) -> list[tuple[str, str]]:
        stats = _blocks(self._built(), BlockType.STATS)[0]
        return list(
            zip(stats["values"].split("|"), stats["labels"].split("|"), strict=True)
        )

    def _caption(self) -> str:
        return _blocks(self._built(), BlockType.LAMPS)[0]["caption"]

    def test_lamps_for_monday_to_sunday(self):
        # Read Monday, Wednesday and Sunday; the Sunday before doesn't count.
        _read_on(
            self.profile,
            MONDAY,
            MONDAY + timedelta(days=2),
            SUNDAY,
            MONDAY - timedelta(days=1),
        )
        built = self._built()
        lamps = _blocks(built, BlockType.LAMPS)[0]
        self.assertEqual(lamps["days"], "1010001")
        self.assertEqual(lamps["labels"], "M|T|W|T|F|S|S")
        self.assertEqual(built["subject"], "Your week on Ochorus")
        self.assertEqual(
            built["content"]["blocks"][2]["text"],
            "What a week! Here’s how your reading went.",
        )

    def test_the_days_and_the_minutes(self):
        _read_on(self.profile, MONDAY, SUNDAY - timedelta(days=2))
        _session(self.profile, "a", 1500)
        _session(self.profile, "b", 1300, kind="")  # time read is time read
        self.assertEqual(self._stats(), [("2", "days read"), ("47", "minutes")])

    def test_one_day_and_one_minute_are_singular(self):
        _read_on(self.profile, SUNDAY - timedelta(days=2))
        _session(self.profile, "a", 70)
        self.assertEqual(self._stats(), [("1", "day read"), ("1", "minute")])

    def test_no_minutes_without_sessions_or_under_a_minute(self):
        _read_on(self.profile, SUNDAY - timedelta(days=2))
        self.assertEqual(self._stats(), [("1", "day read")])
        _session(self.profile, "a", 25)
        self.assertEqual(self._stats(), [("1", "day read")])

    def test_a_streak_only_from_two_days(self):
        _read_on(self.profile, SUNDAY)
        self.assertEqual(self._stats(), [("1", "day read")])
        _read_on(self.profile, SUNDAY - timedelta(days=1), SUNDAY - timedelta(days=2))
        self.assertEqual(self._stats(), [("3", "days read"), ("3", "day streak")])

    def test_the_books_and_sermons_read_fill_a_missing_figure(self):
        # No minutes and no streak: the works read stand in, so two tiles.
        _read_on(self.profile, SUNDAY - timedelta(days=2), SUNDAY)
        for slug in ("a", "b"):
            _book(slug)
            _progress(self.profile, slug, client_updated_at=NOW - timedelta(days=1))
        self.assertEqual(self._stats(), [("2", "days read"), ("2", "books & sermons")])
        ReadingProgress.objects.filter(book_slug="b").delete()
        self.assertEqual(self._stats(), [("2", "days read"), ("1", "book or sermon")])

    def test_a_full_week_needs_no_stand_in(self):
        _read_on(self.profile, SUNDAY - timedelta(days=1), SUNDAY)
        _book("a")
        _session(self.profile, "a", 600)
        self.assertEqual(
            self._stats(),
            [("2", "days read"), ("10", "minutes"), ("2", "day streak")],
        )

    def test_a_broken_streak_is_never_mentioned(self):
        # Three in a row last week, then a gap: today's streak is 1.
        _read_on(
            self.profile,
            MONDAY - timedelta(days=3),
            MONDAY - timedelta(days=2),
            MONDAY - timedelta(days=1),
            SUNDAY,
        )
        self.assertEqual(self._stats(), [("1", "day read")])

    def test_the_readers_own_goal_on_its_way_and_reached(self):
        self.profile.weekly_goal = 3
        _read_on(self.profile, MONDAY)
        self.assertEqual(self._caption(), "You read on 1 of your 3 planned days.")
        _read_on(self.profile, MONDAY + timedelta(days=1), SUNDAY)
        self.assertEqual(self._caption(), "You reached your goal of 3 days! 🎉")
        self.profile.weekly_goal = 1
        self.assertEqual(self._caption(), "You reached your weekly goal! 🎉")

    def test_no_planned_days_for_a_reader_who_set_no_goal(self):
        _read_on(self.profile, MONDAY)
        self.assertEqual(self._caption(), "Every lit lamp is a day you read.")

    def test_the_main_card_with_progress(self):
        _read_on(self.profile, SUNDAY)
        book = _book("humility", title="Humility")
        _chapters(book, "Opening", "The Way Down", "Rest", "Ending")
        _progress(self.profile, "humility", chapter_order=2, furthest_order=2, pct=35)
        _session(self.profile, "humility", 900)
        card = _blocks(self._built(), BlockType.PROGRESS)[0]
        self.assertEqual(card["heading"], "Pick up where you left off")
        self.assertNotIn("variant", card)
        self.assertEqual(card["slug"], "humility")
        self.assertEqual(card["edition"], "en")
        self.assertEqual(card["status"], "Chapter 2 of 4 · 35%")
        self.assertEqual(card["pct"], "35")
        self.assertEqual(card["next"], "Next: The Way Down")
        self.assertEqual(card["label"], "Continue reading")
        self.assertNotIn("note", card)
        self.assertEqual(card["path"], "books/humility/2/")

    def test_no_percentage_and_no_bar_when_pct_was_never_measured(self):
        _read_on(self.profile, SUNDAY)
        book = _book("humility")
        _chapters(book, "One", "Two", "Three")
        _progress(self.profile, "humility", chapter_order=3, pct=None)
        _session(self.profile, "humility", 900)
        card = _blocks(self._built(), BlockType.PROGRESS)[0]
        self.assertEqual(card["status"], "Chapter 3 of 3")
        self.assertEqual(card["pct"], "")
        self.assertEqual(card["label"], "Continue reading")

    def test_a_book_read_this_week_is_continued_even_in_chapter_one(self):
        _read_on(self.profile, SUNDAY)
        book = _book("humility")
        _chapters(book, "One", "Two")
        _progress(self.profile, "humility")  # chapter 1, pct never measured
        _session(self.profile, "humility", 300)
        card = _blocks(self._built(), BlockType.PROGRESS)[0]
        self.assertEqual(card["label"], "Continue reading")
        self.assertEqual(card["path"], "books/humility/1/")

    def test_a_bible_book_is_numbered_as_the_site_numbers_it(self):
        # Stored: an introduction at 1, chapters 1-3 at 2-4, a conclusion at 5.
        _read_on(self.profile, SUNDAY)
        book = _book("genesis")
        _chapters(book, "Introduction", "Genesis 1", "Genesis 2", "Genesis 3", "End")
        _progress(self.profile, "genesis", chapter_order=3, pct=40)
        _session(self.profile, "genesis", 300)
        with (
            mock.patch(
                "emails.blocks.bible_chapter_counts", return_value={"genesis": 3}
            ),
            mock.patch(
                "library.chapter_urls.bible_chapter_counts", return_value={"genesis": 3}
            ),
        ):
            card = _blocks(self._built(), BlockType.PROGRESS)[0]
            self.assertEqual(card["status"], "Chapter 2 of 3 · 40%")
            self.assertEqual(card["path"], "books/genesis/2/")
            _progress(self.profile, "genesis-intro", chapter_order=1)
            ReadingProgress.objects.filter(book_slug="genesis").update(chapter_order=1)
            card = _blocks(self._built(), BlockType.PROGRESS)[0]
            # The introduction has no chapter number: its title alone.
            self.assertNotIn("status", card)
            self.assertEqual(card["next"], "Next: Introduction")

    def test_a_book_finished_before_and_opened_again_shows_no_progress(self):
        # Not a book in progress, so it is a row, not the main card.
        _read_on(self.profile, SUNDAY)
        book = _book("humility")
        _chapters(book, "One", "Two")
        _progress(
            self.profile,
            "humility",
            chapter_order=2,
            pct=100,
            finished_at=NOW - timedelta(days=30),
        )
        _session(self.profile, "humility", 300)
        card = _blocks(self._built(), BlockType.PROGRESS)[0]
        self.assertEqual(card["variant"], "row")
        self.assertNotIn("status", card)
        self.assertNotIn("pct", card)
        self.assertNotIn("note", card)
        self.assertEqual(card["label"], "Open")

    def test_sittings_on_unpublished_works_fall_back_to_places_that_moved(self):
        _read_on(self.profile, SUNDAY)
        _book("gone", is_published=False)
        _session(self.profile, "gone", 900)
        _book("moved")
        _progress(self.profile, "moved", client_updated_at=NOW - timedelta(days=1))
        cards = _blocks(self._built(), BlockType.PROGRESS)
        self.assertEqual(cards[0]["slug"], "moved")

    def test_continue_goes_to_the_readers_own_edition_and_chapter(self):
        # A Spanish edition read by a reader whose email is in English.
        _read_on(self.profile, SUNDAY)
        _book("humility")
        book = _book("humility", language="es", title="Humildad")
        _chapters(book, "Uno", "Dos", "Tres", "Cuatro", "Cinco")
        _progress(self.profile, "humility", language="es", chapter_order=4, pct=60)
        _session(self.profile, "humility", 900, language="es")
        built = self._built()
        card = _blocks(built, BlockType.PROGRESS)[0]
        self.assertEqual(card["edition"], "es")
        self.assertEqual(card["path"], "es/books/humility/4/")
        self.assertEqual(card["next"], "Next: Cuatro")
        rendered = render_blocks(
            subject=built["subject"],
            content=built["content"],
            profile=self.profile,
            subscription=self.subscription,
            lang="en",
            cards={},
        )
        self.assertIn("/es/books/humility/4/", rendered.html)
        self.assertIn("Humildad", rendered.html)
        self.assertIn('width="60%"', rendered.html)
        self.assertIn('width="40%"', rendered.html)

    def test_a_sermon_read_most_is_a_row_under_the_book_in_progress(self):
        _read_on(self.profile, SUNDAY)
        Sermon.objects.create(
            author=Author.objects.create(slug="preacher", name="Preacher"),
            slug="a-sermon",
            title="A Sermon",
            body_html="<p>x</p>",
        )
        _session(self.profile, "a-sermon", 900, kind=WorkKind.SERMON)
        _book("a")
        _progress(self.profile, "a", pct=10)
        _session(self.profile, "a", 100)
        main, row = _blocks(self._built(), BlockType.PROGRESS)
        self.assertEqual(main["slug"], "a")
        self.assertEqual(row["kind"], WorkKind.SERMON)
        self.assertEqual(row["variant"], "row")
        self.assertEqual(row["status"], "Sermon")
        self.assertNotIn("pct", row)
        self.assertEqual(row["label"], "Open")

    def test_also_this_week_is_two_rows_at_most(self):
        _read_on(self.profile, SUNDAY)
        for slug, seconds in (("a", 900), ("b", 600), ("c", 300), ("d", 100)):
            _book(slug, title=slug.upper())
            _session(self.profile, slug, seconds)
        _chapters(Book.objects.get(slug="b"), "One", "Two", "Three", "Four")
        _progress(self.profile, "a", pct=10)
        _progress(self.profile, "b", chapter_order=2, pct=35)
        main, b, c = _blocks(self._built(), BlockType.PROGRESS)
        self.assertEqual(main["slug"], "a")
        self.assertEqual(b["heading"], "Also this week")
        self.assertEqual(
            {k: b[k] for k in ("slug", "variant", "status", "pct", "label", "path")},
            {
                "slug": "b",
                "variant": "row",
                "status": "Chapter 2 of 4 · 35%",
                "pct": "35",
                "label": "Open",
                "path": "books/b/2/",
            },
        )
        self.assertNotIn("next", b)
        self.assertEqual(c["slug"], "c")
        self.assertNotIn("heading", c)

    def test_works_with_no_published_edition_are_left_out(self):
        _read_on(self.profile, SUNDAY)
        _book("gone", is_published=False)
        _session(self.profile, "gone", 900)
        built = self._built()
        self.assertEqual(_blocks(built, BlockType.PROGRESS), [])

    def test_a_book_just_started_shows_beside_one_with_reading_time(self):
        # Time was counted on one book; the other's place moved, with no time yet.
        _read_on(self.profile, SUNDAY)
        _book("timed", title="Timed")
        _progress(
            self.profile, "timed", pct=13, client_updated_at=NOW - timedelta(days=2)
        )
        _session(self.profile, "timed", 20)
        _book("started", title="Started")
        _progress(
            self.profile, "started", pct=5, client_updated_at=NOW - timedelta(hours=1)
        )
        main, row = _blocks(self._built(), BlockType.PROGRESS)
        self.assertEqual(main["slug"], "timed")
        self.assertEqual((row["slug"], row["variant"]), ("started", "row"))

    def test_two_books_and_a_sermon(self):
        # Time counted on one book; the other book and the sermon only moved
        # their place. The book read longest is the main card; the rows follow,
        # the most recently opened first (here the sermon).
        _read_on(self.profile, SUNDAY)
        _book("first", title="First")
        _progress(
            self.profile, "first", pct=40, client_updated_at=NOW - timedelta(days=3)
        )
        _session(self.profile, "first", 1200)
        _book("second", title="Second")
        _progress(
            self.profile, "second", pct=10, client_updated_at=NOW - timedelta(days=2)
        )
        Sermon.objects.create(
            author=Author.objects.create(slug="preacher", name="Preacher"),
            slug="a-sermon",
            title="A Sermon",
            body_html="<p>x</p>",
        )
        ReadingProgress.objects.create(
            profile=self.profile,
            kind=WorkKind.SERMON,
            book_slug="a-sermon",
            client_updated_at=NOW - timedelta(days=1),
        )
        main, sermon, book = _blocks(self._built(), BlockType.PROGRESS)
        self.assertEqual(
            (main["slug"], main["heading"]), ("first", "Pick up where you left off")
        )
        self.assertEqual(
            (sermon["slug"], sermon["variant"], sermon["status"], sermon["heading"]),
            ("a-sermon", "row", "Sermon", "Also this week"),
        )
        self.assertEqual((book["slug"], book["variant"]), ("second", "row"))
        self.assertEqual(book["pct"], "10")

    def test_with_no_sessions_the_books_whose_place_moved(self):
        _read_on(self.profile, SUNDAY)
        _book("moved")
        _progress(self.profile, "moved", client_updated_at=NOW - timedelta(days=1))
        _book("before")
        _progress(self.profile, "before", client_updated_at=NOW - timedelta(days=9))
        self.assertEqual(
            [b["slug"] for b in _blocks(self._built(), BlockType.PROGRESS)], ["moved"]
        )

    def test_a_book_finished_this_week_is_celebrated(self):
        _read_on(self.profile, SUNDAY)
        book = _book("humility", title="Humility")
        _chapters(book, "One", "Two")
        _progress(
            self.profile,
            "humility",
            chapter_order=2,
            pct=100,
            finished_at=NOW - timedelta(days=1),
        )
        _session(self.profile, "humility", 900)
        _book("to-try")
        built = self._built()
        card = _blocks(built, BlockType.PROGRESS)[0]
        self.assertEqual(
            card,
            {
                "type": BlockType.PROGRESS,
                "kind": WorkKind.BOOK,
                "slug": "humility",
                "edition": "en",
                "variant": "finished",
                "eyebrow": "Finished",
                "note": "Well done, {name}! 🎉",
            },
        )
        # Not also a row, and nothing else in progress: the next step.
        self.assertEqual(len(_blocks(built, BlockType.PROGRESS)), 1)
        self.assertIn("Ready for your next one?", _texts(built))
        rendered = render_blocks(
            subject=built["subject"],
            content=built["content"],
            profile=self.profile,
            subscription=self.subscription,
            lang="en",
            cards={},
        )
        # The reader's name goes in, as in the greeting.
        greeting = re.search(r"Hello ([^<,]+),", rendered.html).group(1)
        self.assertIn(f"Well done, {greeting}! 🎉", rendered.html)

    def test_the_last_book_finished_carries_the_milestone_it_reached(self):
        _read_on(self.profile, SUNDAY)
        _book("old")
        _progress(self.profile, "old", finished_at=NOW - timedelta(days=30))
        for slug, days in (("first", 3), ("second", 2)):
            _book(slug)
            _progress(self.profile, slug, finished_at=NOW - timedelta(days=days))
        first, second = _blocks(self._built(), BlockType.PROGRESS)
        self.assertEqual(first["note"], "Well done, {name}! 🎉")
        self.assertEqual(second["slug"], "second")
        self.assertEqual(second["note"], "That’s 3 books finished on Ochorus! 📚")

    def test_well_done_is_said_once_for_several_books(self):
        _read_on(self.profile, SUNDAY)
        for slug, days in (("one", 4), ("two", 3), ("three", 2)):
            _book(slug)
            _progress(self.profile, slug, finished_at=NOW - timedelta(days=days))
        one, two, three = _blocks(self._built(), BlockType.PROGRESS)
        self.assertEqual(one["note"], "Well done, {name}! 🎉")
        # The 3rd book finished: the milestone, not the cheer again.
        self.assertNotIn("note", two)
        self.assertEqual(three["note"], "That’s 3 books finished on Ochorus! 📚")
        self.assertEqual([b["eyebrow"] for b in (one, two, three)], ["Finished"] * 3)

    def test_the_milestone_alone_when_the_book_finished_is_not_published(self):
        _read_on(self.profile, SUNDAY)
        for slug in ("old-0", "old-1"):
            _book(slug)
            _progress(self.profile, slug, finished_at=NOW - timedelta(days=30))
        _book("gone", is_published=False)
        _progress(self.profile, "gone", finished_at=NOW - timedelta(days=2))
        built = self._built()
        self.assertIn("That’s 3 books finished on Ochorus! 📚", _texts(built))
        self.assertEqual(_blocks(built, BlockType.PROGRESS), [])

    def test_no_milestone_when_the_count_crossed_none(self):
        _book("humility")
        _progress(self.profile, "humility", finished_at=NOW - timedelta(days=2))
        self.assertIsNone(recap._milestone(self.profile, 1))

    def test_no_next_step_while_a_book_is_in_progress(self):
        _read_on(self.profile, SUNDAY)
        _book("in-progress")
        _progress(self.profile, "in-progress", chapter_order=2)
        _book("to-try")
        built = self._built()
        self.assertNotIn("Ready for your next one?", _texts(built))
        self.assertEqual(_blocks(built, BlockType.BOOK), [])

    def test_a_book_in_progress_not_read_this_week_still_has_its_card(self):
        # They read only a sermon this week; their book waits for them.
        _read_on(self.profile, SUNDAY)
        Sermon.objects.create(
            author=Author.objects.create(slug="preacher", name="Preacher"),
            slug="a-sermon",
            title="A Sermon",
            body_html="<p>x</p>",
        )
        _session(self.profile, "a-sermon", 900, kind=WorkKind.SERMON)
        book = _book("humility", title="Humility")
        _chapters(book, "One", "Two", "Three")
        _progress(
            self.profile,
            "humility",
            chapter_order=2,
            pct=50,
            client_updated_at=NOW - timedelta(days=20),
        )
        _book("to-try")
        built = self._built()
        main, row = _blocks(built, BlockType.PROGRESS)
        self.assertEqual(main["slug"], "humility")
        self.assertEqual(main["heading"], "Pick up where you left off")
        self.assertEqual(main["label"], "Continue reading")
        self.assertEqual(row["slug"], "a-sermon")
        self.assertNotIn("Ready for your next one?", _texts(built))

    def test_an_unpublished_book_in_progress_leaves_the_next_step(self):
        _read_on(self.profile, SUNDAY)
        _book("gone", is_published=False)
        _progress(self.profile, "gone", chapter_order=2)
        _book("to-try")
        self.assertIn("Ready for your next one?", _texts(self._built()))

    def test_next_step_once_nothing_is_in_progress(self):
        _read_on(self.profile, SUNDAY)
        _book("done")
        _progress(self.profile, "done", finished_at=NOW - timedelta(days=20))
        _book("to-try")
        blocks = self._built()["content"]["blocks"]
        self.assertEqual(
            blocks[-4:-2],
            [
                {"type": BlockType.HEADING, "text": "Ready for your next one?"},
                {"type": BlockType.BOOK, "slug": "to-try", "label": "Start reading"},
            ],
        )

    def test_a_small_link_to_the_library_and_no_big_button(self):
        _read_on(self.profile, SUNDAY)
        built = self._built()
        self.assertEqual(_blocks(built, BlockType.BUTTON), [])
        self.assertEqual(
            built["content"]["blocks"][-2],
            {
                "type": BlockType.LINK,
                "text": "Looking for something new?",
                "label": "Explore the library",
                "path": "books",
            },
        )
        self.assertEqual(
            built["content"]["blocks"][-1]["text"], "Grace and peace,\nThe Ochorus team"
        )


class QuietWeekTests(TestCase):
    def setUp(self):
        self.profile = _reader()
        self.subscription, _ = EmailSubscription.objects.get_or_create(
            profile=self.profile
        )
        # Before this week, so not "new" — only something to try.
        for slug in ("old-favourite", "older-favourite"):
            old = _book(slug)
            Book.objects.filter(pk=old.pk).update(created_at=NOW - timedelta(days=60))

    def _built(self):
        return recap.content(self.profile, self.subscription, NOW)

    def test_no_lamps_no_numbers_and_the_kind_words(self):
        built = self._built()
        self.assertNotIn(BlockType.LAMPS, _types(built))
        self.assertEqual(built["subject"], "A fresh week is coming")
        self.assertEqual(
            built["content"]["blocks"][0]["text"], "A fresh week starts tomorrow"
        )
        self.assertNotIn("day", _texts(built).split("tomorrow")[-1].lower())

    def test_the_book_in_progress_with_its_progress(self):
        book = _book("humility", title="Humility")
        _chapters(book, *[f"Chapter {i}" for i in range(1, 13)])
        _progress(self.profile, "humility", chapter_order=5, pct=40)
        built = self._built()
        self.assertIn("your book is right where you left it", _texts(built))
        card = _blocks(built, BlockType.PROGRESS)[0]
        self.assertEqual(card["status"], "Chapter 5 of 12 · 40%")
        self.assertEqual(card["note"], "You’re already 40% of the way through!")
        self.assertEqual(card["label"], "Continue reading")
        self.assertNotIn("Here’s one to try", _texts(built))

    def test_a_place_never_saved_says_start_reading(self):
        book = _book("humility")
        _chapters(book, "One", "Two")
        _progress(self.profile, "humility")  # chapter 1, pct never measured
        card = _blocks(self._built(), BlockType.PROGRESS)[0]
        self.assertEqual(card["label"], "Start reading")
        self.assertNotIn("note", card)
        self.assertEqual(card["path"], "books/humility/1/")

    def test_with_nothing_in_progress_one_book_to_try(self):
        built = self._built()
        self.assertIn("with good books waiting", _texts(built))
        self.assertIn("Here’s one to try", _texts(built))
        self.assertEqual(len(_blocks(built, BlockType.BOOK)), 1)
        self.assertEqual(_blocks(built, BlockType.PROGRESS), [])

    def test_new_in_their_language_this_week(self):
        new = _book("just-published")
        Book.objects.filter(pk=new.pk).update(created_at=NOW - timedelta(days=2))
        built = self._built()
        self.assertIn(
            {"type": BlockType.HEADING, "text": "New in English this week"},
            built["content"]["blocks"],
        )
        self.assertIn(
            "just-published", [b.get("slug") for b in built["content"]["blocks"]]
        )

    def test_a_reader_who_turned_off_new_in_language_gets_none(self):
        self.subscription.stream_prefs = {"new_in_language": False}
        self.subscription.save()
        new = _book("just-published")
        Book.objects.filter(pk=new.pk).update(created_at=NOW - timedelta(days=2))
        self.assertNotIn("New in English", _texts(self._built()))


class LanguageTests(TestCase):
    def _render(self, lang: str):
        profile = _reader(locale=lang, email=f"{lang}@example.com")
        _read_on(profile, SUNDAY, SUNDAY - timedelta(days=1))
        book = _book(f"book-{lang}", language=lang, title=f"Title {lang}")
        _chapters(book, "One", "Two", "Three")
        _progress(profile, book.slug, language=lang, chapter_order=2, pct=30)
        _session(profile, book.slug, 900, language=lang)
        subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
        built = recap.content(profile, subscription, NOW)
        self.assertEqual(built["lang"], lang)
        return built, render_blocks(
            subject=built["subject"],
            content=built["content"],
            profile=profile,
            subscription=subscription,
            lang=lang,
            cards={},
        )

    @SENDING
    def test_renders_in_every_email_language(self):
        for lang in copy_mod.LIFECYCLE[recap.STEP]:
            with self.subTest(lang=lang):
                built, rendered = self._render(lang)
                self.assertIn("brand/email-lamp-lit.png", rendered.html)
                self.assertEqual(rendered.html.count("email-lamp-"), 7)
                self.assertIn(f"Title {lang}", rendered.html)
                self.assertIn('width="30%"', rendered.html)
                self.assertIn(f"/book-{lang}/2/", rendered.html)
                self.assertNotIn("{", rendered.subject)
                self.assertNotRegex(rendered.html, r"\{[a-z_]+\}")

    @SENDING
    def test_arabic_reads_right_to_left(self):
        _, rendered = self._render("ar")
        self.assertIn('dir="rtl"', rendered.html)
        # The bar's filled cell comes first, so it fills from the right.
        self.assertRegex(
            rendered.html, r'width="30%"[^>]*background:#b07d22[\s\S]*width="70%"'
        )
        self.assertIn("الفصل 2 من 3 · 30٪", rendered.html)
        self.assertIn("&larr;", rendered.html)
        self.assertNotIn("&rarr;", rendered.html)

    @SENDING
    def test_english_reads_left_to_right(self):
        _, rendered = self._render("en")
        self.assertIn('dir="ltr"', rendered.html)
        self.assertIn("&rarr;", rendered.html)

    def test_weekday_labels_are_seven(self):
        for lang, words in copy_mod.LIFECYCLE[recap.STEP].items():
            with self.subTest(lang=lang):
                self.assertEqual(len(words["weekdays"].split("|")), 7)


@SENDING
class SendTests(TestCase):
    @mock.patch("emails.sending.send_email", return_value="rid-recap")
    def test_sends_once_a_week(self, send):
        profile = _reader()
        _read_on(profile, SUNDAY)
        with mock.patch.object(timezone, "now", return_value=NOW):
            call_command("send_weekly_recaps", stdout=mock.MagicMock())
            call_command("send_weekly_recaps", stdout=mock.MagicMock())
        self.assertEqual(send.call_count, 1)
        message = EmailMessage.objects.get(lifecycle_step=recap.STEP)
        self.assertEqual(message.status, SendStatus.SENT)
        self.assertEqual(
            message.idempotency_key, f"lifecycle:weekly_recap:2026-12-13:{profile.pk}"
        )

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_not_to_a_reader_who_turned_it_off(self, send):
        profile = _reader()
        subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
        subscription.stream_prefs = {"weekly_recap": False}
        subscription.save()
        self.assertIsNone(recap.send_due(profile, NOW))
        send.assert_not_called()

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_not_outside_the_window_or_once_stopped(self, send):
        profile = _reader(age_days=60)
        self.assertIsNone(recap.send_due(profile, NOW - timedelta(hours=3)))
        for i in range(1, recap.STOP_AFTER + 1):
            _recap_sent(
                profile, SUNDAY - timedelta(days=7 * i), at=NOW - timedelta(days=7 * i)
            )
        self.assertIsNone(recap.send_due(profile, NOW))
        send.assert_not_called()

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_a_welcome_the_same_day_does_not_hold_it_back(self, send):
        profile = _reader()
        _sent_email(profile, "welcome", ago=timedelta(hours=2))
        with mock.patch.object(timezone, "now", return_value=NOW):
            message = recap.send_due(profile, NOW)
        self.assertEqual(message.status, SendStatus.SENT)


#: Wednesday of the week ending :data:`SUNDAY`, 15:00 UTC.
WEDNESDAY = NOW - timedelta(days=4, hours=4)


class MidweekContentTests(TestCase):
    def test_the_week_so_far_with_the_days_to_come_unlit(self):
        profile = _reader()
        _read_on(
            profile, MONDAY - timedelta(days=1), MONDAY, MONDAY + timedelta(days=2)
        )
        subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
        built = recap.content(profile, subscription, WEDNESDAY)
        lamps = next(
            b for b in built["content"]["blocks"] if b["type"] == BlockType.LAMPS
        )
        self.assertEqual(built["sunday"], SUNDAY)
        self.assertEqual(lamps["days"], "1010000")
        # The streak runs to today (Sunday, Monday, then a gap): none of 2+.
        self.assertNotIn("streak", _texts(built))


@SENDING
class SendTestTests(TestCase):
    def setUp(self):
        # A new reader who turned the recap off: the test sends all the same.
        self.profile = _reader(age_days=1, email="admin@example.com")
        subscription, _ = EmailSubscription.objects.get_or_create(profile=self.profile)
        subscription.stream_prefs = {"weekly_recap": False}
        subscription.save()
        _read_on(self.profile, MONDAY)

    def _run(self, email="Admin@Example.com"):
        out = mock.MagicMock()
        with mock.patch.object(timezone, "now", return_value=WEDNESDAY):
            call_command("send_weekly_recaps", test_to=email, stdout=out)
        return out

    @mock.patch("emails.sending.send_email", return_value="rid-test")
    def test_sends_now_as_a_test_and_can_be_repeated(self, send):
        self._run()
        self._run()
        self.assertEqual(send.call_count, 2)
        tests = EmailMessage.objects.filter(recipient=self.profile)
        self.assertEqual(tests.count(), 2)
        for message in tests:
            self.assertTrue(message.is_test)
            self.assertEqual(message.lifecycle_step, recap.STEP)
            self.assertEqual(message.label, "Weekly recap (test)")
            self.assertEqual(message.status, SendStatus.SENT)

    @mock.patch("emails.sending.send_email", return_value="rid-test")
    def test_takes_nothing_from_the_real_recap(self, send):
        self._run()
        self.assertEqual(recap._recent_recaps(self.profile), [])
        # This Sunday's real recap is still a candidate once the reader turns it
        # back on (and is old enough).
        UserProfile.objects.filter(pk=self.profile.pk).update(
            created_at=NOW - timedelta(days=30)
        )
        EmailSubscription.objects.filter(profile=self.profile).update(stream_prefs={})
        self.assertEqual(recap.candidates(NOW), [self.profile])

    def test_an_unknown_email_is_an_error(self):
        with self.assertRaisesMessage(CommandError, "no account"):
            self._run("nobody@example.com")

    @mock.patch("emails.sending.send_email")
    def test_says_why_when_the_allowlist_holds_it_back(self, send):
        with self.settings(EMAIL_ALLOWLIST=["someone-else@example.com"]):
            with self.assertRaisesMessage(CommandError, "EMAIL_ALLOWLIST"):
                self._run()
        send.assert_not_called()

    def test_an_email_two_accounts_share_is_an_error(self):
        _reader(email="ADMIN@example.com")
        with self.assertRaisesMessage(CommandError, "more than one account"):
            self._run()

    def test_refuses_dry_run(self):
        with self.assertRaisesMessage(CommandError, "--dry-run"):
            call_command(
                "send_weekly_recaps",
                test_to="admin@example.com",
                dry_run=True,
                stdout=mock.MagicMock(),
            )

    @mock.patch("emails.sending.send_email", return_value="rid-test")
    def test_opening_a_test_does_not_keep_the_recap_going(self, send):
        for weeks in range(recap.STOP_AFTER, 0, -1):
            _recap_sent(
                self.profile,
                SUNDAY - timedelta(weeks=weeks),
                at=NOW - timedelta(weeks=weeks),
            )
        ReadingDay.objects.filter(profile=self.profile).delete()
        self._run()
        test = EmailMessage.objects.get(recipient=self.profile, is_test=True)
        EmailEvent.objects.create(
            message=test, type=EventType.OPENED, occurred_at=NOW - timedelta(days=1)
        )
        self.assertTrue(recap.stopped(self.profile))
