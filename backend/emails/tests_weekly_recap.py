"""The weekly recap (emails/weekly_recap.py)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import UserProfile
from library.models import Author, Book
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

    def test_fewer_than_four_recaps_never_stop(self):
        profile = _reader(age_days=60)
        for i in range(1, recap.STOP_AFTER):
            _recap_sent(
                profile, SUNDAY - timedelta(days=7 * i), at=NOW - timedelta(days=7 * i)
            )
        self.assertFalse(recap.stopped(profile))


class ActiveWeekTests(TestCase):
    def setUp(self):
        self.profile = _reader()
        self.subscription, _ = EmailSubscription.objects.get_or_create(
            profile=self.profile
        )

    def _built(self):
        return recap.content(self.profile, self.subscription, NOW)

    def test_lamps_for_monday_to_sunday_and_the_goal(self):
        # Read Monday, Wednesday and Sunday; the Sunday before doesn't count.
        _read_on(
            self.profile,
            MONDAY,
            MONDAY + timedelta(days=2),
            SUNDAY,
            MONDAY - timedelta(days=1),
        )
        built = self._built()
        lamps = next(
            b for b in built["content"]["blocks"] if b["type"] == BlockType.LAMPS
        )
        self.assertEqual(lamps["days"], "1010001")
        self.assertEqual(lamps["labels"], "M|T|W|T|F|S|S")
        # No goal saved: the dashboard's default, 4.
        self.assertEqual(lamps["caption"], "Days read: 3 of 4")
        self.assertEqual(built["subject"], "Your week on Ochorus")

    def test_the_readers_own_goal_and_reaching_it(self):
        self.profile.weekly_goal = 2
        _read_on(self.profile, MONDAY, SUNDAY)
        lamps = next(
            b
            for b in self._built()["content"]["blocks"]
            if b["type"] == BlockType.LAMPS
        )
        self.assertEqual(lamps["caption"], "You reached your weekly goal.")

    def test_a_streak_of_two_days_or_more(self):
        _read_on(self.profile, SUNDAY)
        self.assertNotIn("Days in a row", _texts(self._built()))
        _read_on(self.profile, SUNDAY - timedelta(days=1), SUNDAY - timedelta(days=2))
        self.assertIn("Days in a row: 3", _texts(self._built()))

    def test_what_they_read_by_time_spent(self):
        _read_on(self.profile, SUNDAY)
        for slug, seconds in (("short", 60), ("long", 900), ("sermon-x", 300)):
            ReadingSession.objects.create(
                profile=self.profile,
                client_id=slug,
                started_at=NOW - timedelta(days=1),
                last_seen_at=NOW - timedelta(days=1),
                seconds=seconds,
                kind=WorkKind.SERMON if slug.startswith("sermon") else WorkKind.BOOK,
                book_slug=slug,
                language="en",
            )
        read = recap._read_this_week(
            self.profile, datetime.combine(MONDAY, datetime.min.time(), tzinfo=UTC)
        )
        self.assertEqual(
            [(b["type"], b["slug"]) for b in read],
            [
                ("book", "long"),
                ("sermon", "sermon-x"),
                ("book", "short"),
            ],
        )

    def test_no_heading_over_works_with_no_edition_in_the_email_language(self):
        _read_on(self.profile, SUNDAY)
        _book("solo-es", language="es")
        ReadingSession.objects.create(
            profile=self.profile,
            client_id="s",
            started_at=NOW - timedelta(days=1),
            last_seen_at=NOW - timedelta(days=1),
            seconds=600,
            kind=WorkKind.BOOK,
            book_slug="solo-es",
            language="es",
        )
        _book("to-try")
        built = self._built()
        self.assertNotIn("What you read", _texts(built))

    def test_a_continue_card_with_no_edition_falls_through_to_a_book_to_try(self):
        _read_on(self.profile, SUNDAY)
        _book("unpublished", is_published=False)
        ReadingProgress.objects.create(
            profile=self.profile,
            kind=WorkKind.BOOK,
            book_slug="unpublished",
            language="en",
        )
        _book("to-try")
        self.assertEqual(
            self._built()["content"]["blocks"][-3],
            {"type": BlockType.BOOK, "slug": "to-try", "label": "Start reading"},
        )

    def test_a_book_finished_this_week_and_the_milestone_it_reached(self):
        _read_on(self.profile, SUNDAY)
        for i in range(2):
            _book(f"old-{i}")
            ReadingProgress.objects.create(
                profile=self.profile,
                kind=WorkKind.BOOK,
                book_slug=f"old-{i}",
                language="en",
                finished_at=NOW - timedelta(days=30),
            )
        _book("humility", title="Humility")
        ReadingProgress.objects.create(
            profile=self.profile,
            kind=WorkKind.BOOK,
            book_slug="humility",
            language="en",
            finished_at=NOW - timedelta(days=2),
        )
        text = _texts(self._built())
        self.assertIn("You finished *Humility*.", text)
        self.assertIn("books finished: 3", text)

    def test_no_milestone_when_the_count_crossed_none(self):
        _book("humility")
        ReadingProgress.objects.create(
            profile=self.profile,
            kind=WorkKind.BOOK,
            book_slug="humility",
            language="en",
            finished_at=NOW - timedelta(days=2),
        )
        self.assertIsNone(recap._milestone(self.profile, 1))

    def test_next_step_is_the_book_in_progress(self):
        _read_on(self.profile, SUNDAY)
        _book("in-progress")
        ReadingProgress.objects.create(
            profile=self.profile,
            kind=WorkKind.BOOK,
            book_slug="in-progress",
            language="en",
        )
        blocks = self._built()["content"]["blocks"]
        self.assertIn({"type": BlockType.HEADING, "text": "Your next step"}, blocks)
        self.assertEqual(blocks[-3]["type"], BlockType.CONTINUE)

    def test_next_step_is_a_book_to_try_when_nothing_is_in_progress(self):
        _read_on(self.profile, SUNDAY)
        _book("to-try", is_published=True)
        blocks = self._built()["content"]["blocks"]
        self.assertEqual(
            blocks[-3],
            {"type": BlockType.BOOK, "slug": "to-try", "label": "Start reading"},
        )


class QuietWeekTests(TestCase):
    def setUp(self):
        self.profile = _reader()
        self.subscription, _ = EmailSubscription.objects.get_or_create(
            profile=self.profile
        )
        # Before the reader's last recap, so not "new" — only something to try.
        self.old = _book("old-favourite")
        Book.objects.filter(pk=self.old.pk).update(created_at=NOW - timedelta(days=60))

    def test_no_lamps_and_the_quiet_words(self):
        built = recap.content(self.profile, self.subscription, NOW)
        self.assertNotIn(BlockType.LAMPS, _types(built))
        self.assertEqual(built["subject"], "Something to read this week")
        self.assertIn("Books to try", _texts(built))

    def test_new_in_their_language_this_week(self):
        new = _book("just-published")
        Book.objects.filter(pk=new.pk).update(created_at=NOW - timedelta(days=2))
        built = recap.content(self.profile, self.subscription, NOW)
        self.assertIn(
            {"type": BlockType.HEADING, "text": "New in English"},
            built["content"]["blocks"],
        )
        self.assertIn(
            "just-published", [b.get("slug") for b in built["content"]["blocks"]]
        )

    def test_a_reader_who_turned_off_new_in_language_gets_books_to_try(self):
        self.subscription.stream_prefs = {"new_in_language": False}
        self.subscription.save()
        new = _book("just-published")
        Book.objects.filter(pk=new.pk).update(created_at=NOW - timedelta(days=2))
        built = recap.content(self.profile, self.subscription, NOW)
        self.assertNotIn("New in English", _texts(built))
        self.assertIn("Books to try", _texts(built))


class LanguageTests(TestCase):
    @SENDING
    def test_renders_in_every_email_language(self):
        for lang in copy_mod.LIFECYCLE[recap.STEP]:
            with self.subTest(lang=lang):
                profile = _reader(locale=lang, email=f"{lang}@example.com")
                _read_on(profile, SUNDAY, SUNDAY - timedelta(days=1))
                subscription, _ = EmailSubscription.objects.get_or_create(
                    profile=profile
                )
                built = recap.content(profile, subscription, NOW)
                self.assertEqual(built["lang"], lang)
                rendered = render_blocks(
                    subject=built["subject"],
                    content=built["content"],
                    profile=profile,
                    subscription=subscription,
                    lang=lang,
                    cards={},
                )
                self.assertIn("brand/email-lamp-lit.png", rendered.html)
                self.assertEqual(rendered.html.count("email-lamp-"), 7)
                self.assertNotIn("{", rendered.subject)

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
        self.assertNotIn("Days in a row", _texts(built))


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
