"""The day-7 getting-started email (emails/getting_started.py)."""

from __future__ import annotations

import importlib
from datetime import timedelta
from unittest import mock

from django.apps import apps
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from reading.models import PlanProgress, ReadingProgress

from . import getting_started as gs
from .models import EmailKind, EmailMessage, EmailSubscription, SendStatus
from .tests import SENDING, _aged_profile, _make_profile, _sent_email, _start_book

GS_KEY = "lifecycle:getting_started:{}"


def _welcomed(age_days: float, **kw):
    """A reader signed up ``age_days`` ago whose welcome went out then."""
    profile = _aged_profile(age_days, **kw)
    _sent_email(profile, "welcome", ago=timedelta(days=age_days))
    return profile


def _plan(profile):
    PlanProgress.objects.create(
        profile=profile, plan_slug="humility-12", started_at=timezone.now()
    )


class CandidateTests(TestCase):
    def test_only_welcomed_readers_who_signed_up_seven_to_nine_days_ago(self):
        due = [_welcomed(8.99), _welcomed(8), _welcomed(7.01)]  # oldest first
        for days in (0, 6.9, 9.01, 30):
            _welcomed(days)
        _aged_profile(8)  # never welcomed (no confirmed address)
        self.assertEqual(list(gs.candidates()), due)

    def test_already_sent_readers_are_left_out(self):
        profile = _welcomed(8)
        _sent_email(profile, gs.PICK_ONE, key=GS_KEY.format(profile.pk))
        self.assertEqual(list(gs.candidates()), [])

    def test_readers_who_got_the_old_day_2_or_3_email_are_left_out(self):
        for step in (gs.PICK_ONE, gs.FINISH_IT):
            _sent_email(_welcomed(8), step, ago=timedelta(days=5))
        self.assertEqual(list(gs.candidates()), [])

    def test_one_query_whoever_is_in_the_window(self):
        for _ in range(3):
            _welcomed(8)
        with self.assertNumQueries(1):
            [gs.variant(p) for p in gs.candidates()]


class VariantTests(TestCase):
    def setUp(self):
        self.profile = _welcomed(7.5)

    def test_nothing_started_is_asked_to_pick_one(self):
        self.assertEqual(gs.variant(self.profile), gs.PICK_ONE)

    def test_a_started_book_is_asked_to_finish_it(self):
        _start_book(self.profile)
        self.assertEqual(gs.variant(self.profile), gs.FINISH_IT)

    def test_a_started_book_and_a_plan_is_still_asked_to_finish_it(self):
        _start_book(self.profile)
        _plan(self.profile)
        self.assertEqual(gs.variant(self.profile), gs.FINISH_IT)

    def test_a_plan_but_no_book_gets_nothing(self):
        _plan(self.profile)
        self.assertIsNone(gs.variant(self.profile))

    def test_a_finished_book_gets_nothing(self):
        _start_book(self.profile, finished=True)
        _start_book(self.profile, slug="b2")
        self.assertIsNone(gs.variant(self.profile))


@SENDING
class SendTests(TestCase):
    @mock.patch("emails.sending.send_email", return_value="rid-gs")
    def test_sends_the_right_words_once(self, send):
        profile = _welcomed(7.5)
        _start_book(profile)
        message = gs.send_due(profile)
        self.assertEqual(message.status, SendStatus.SENT)
        self.assertEqual(message.kind, EmailKind.LIFECYCLE)
        self.assertEqual(message.lifecycle_step, gs.FINISH_IT)
        self.assertEqual(message.idempotency_key, GS_KEY.format(profile.pk))
        self.assertEqual(message.subject, "Pick up where you left off")
        # Once ever, whichever version — even after the 20h gap, and even if
        # the reader's situation changes.
        EmailMessage.objects.filter(pk=message.pk).update(
            sent_at=timezone.now() - timedelta(days=2)
        )
        ReadingProgress.objects.filter(profile=profile).delete()
        self.assertIsNone(gs.send_due(profile))
        self.assertEqual(send.call_count, 1)

    # Every email language open: this test sends in another one (EMAIL_LANGUAGES).
    @override_settings(EMAIL_LANGUAGES={"*"})
    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_pick_one_in_the_readers_language(self, send):
        profile = _welcomed(7.5, locale="es")
        message = gs.send_due(profile)
        self.assertEqual(message.lifecycle_step, gs.PICK_ONE)
        self.assertEqual(message.locale, "es")
        self.assertEqual(message.subject, "Unos minutos al día")

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_onboarding_opt_out_blocks_it(self, send):
        profile = _welcomed(7.5)
        EmailSubscription.objects.create(
            profile=profile, stream_prefs={"onboarding": False}
        )
        self.assertIsNone(gs.send_due(profile))
        send.assert_not_called()

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_waits_for_the_shared_20h_gap(self, send):
        profile = _welcomed(7.5)
        _sent_email(profile, "something_else", ago=timedelta(hours=2))
        self.assertIsNone(gs.send_due(profile))
        send.assert_not_called()

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_the_command_sends_to_the_window_only(self, send):
        due = _welcomed(7.5, email="due@example.com")
        _welcomed(3, email="early@example.com")
        _welcomed(12, email="late@example.com")
        call_command("send_getting_started")
        sent = EmailMessage.objects.filter(
            idempotency_key__startswith="lifecycle:getting_started:"
        )
        self.assertEqual(list(sent.values_list("recipient_id", flat=True)), [due.pk])

    def test_the_command_is_one_query_when_nobody_is_due(self):
        _welcomed(3)
        _welcomed(30)
        with self.assertNumQueries(1):
            call_command("send_getting_started")


class SettledTests(TestCase):
    """The weekly recap waits for this."""

    def test_not_settled_inside_the_window_until_sent(self):
        profile = _aged_profile(7.5)
        self.assertFalse(gs.settled(profile))
        _sent_email(profile, gs.PICK_ONE, key=GS_KEY.format(profile.pk))
        self.assertTrue(gs.settled(profile))

    def test_a_new_reader_is_not_settled(self):
        self.assertFalse(gs.settled(_aged_profile(2)))

    def test_settled_once_the_window_has_passed_without_one(self):
        # A reader neither version fitted never gets one; the recap mustn't wait forever.
        self.assertTrue(gs.settled(_aged_profile(9.5)))


class RecapMigrationTests(TestCase):
    """Migration 0012: readers who turned off the digest or milestones start
    with the weekly recap off."""

    def _run(self, forwards=True):
        module = importlib.import_module("emails.migrations.0012_weekly_recap_stream")
        fn = module.recap_off_for_old_opt_outs if forwards else module.drop_recap_choice
        fn(apps, None)

    def _sub(self, prefs):
        return EmailSubscription.objects.create(
            profile=_make_profile(), stream_prefs=prefs
        )

    def test_digest_or_milestones_off_turns_the_recap_off(self):
        digest_off = self._sub({"digest": False})
        milestones_off = self._sub({"milestones": False, "digest": True})
        untouched = self._sub({})
        both_on = self._sub({"digest": True, "milestones": True})
        other_off = self._sub({"new_in_language": False, "series": False})
        chose_already = self._sub({"digest": False, "weekly_recap": True})
        self._run()
        for sub in (
            digest_off,
            milestones_off,
            untouched,
            both_on,
            other_off,
            chose_already,
        ):
            sub.refresh_from_db()
        self.assertFalse(digest_off.wants_stream("weekly_recap"))
        self.assertFalse(milestones_off.wants_stream("weekly_recap"))
        self.assertTrue(untouched.wants_stream("weekly_recap"))
        self.assertTrue(both_on.wants_stream("weekly_recap"))
        self.assertTrue(other_off.wants_stream("weekly_recap"))
        self.assertTrue(chose_already.wants_stream("weekly_recap"))
        # The old choices are kept, so switching those emails back on restores them.
        self.assertEqual(
            digest_off.stream_prefs, {"digest": False, "weekly_recap": False}
        )

    def test_reversing_drops_only_the_recap_choice(self):
        sub = self._sub({"digest": False})
        self._run()
        self._run(forwards=False)
        sub.refresh_from_db()
        self.assertEqual(sub.stream_prefs, {"digest": False})
