"""The email cron's steps: their order, their isolation, and the failed-send alarm."""

from __future__ import annotations

from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError
from django.test import SimpleTestCase, TestCase
from sentry_sdk.crons.consts import MonitorStatus

from emails.lifecycle import send_welcome
from emails.management.commands import send_email_cron
from emails.resend_client import ResendError
from emails.sending import SendTally, tally_sends
from emails.tests import SENDING, _make_profile

CRON_LOGGER = "emails.management.commands.send_email_cron"


class StepOrderTests(SimpleTestCase):
    def test_reminders_first_then_announcements_then_lifecycle(self):
        self.assertEqual(
            send_email_cron.STEPS,
            [
                "send_plan_reminders",
                "send_due_broadcasts",
                # The handoff's order: recap before getting started.
                "send_weekly_recaps",
                "send_lifecycle_emails",
                # After the lifecycle emails; admin automations wait until the
                # built-in emails have had their turn.
                "send_getting_started",
                "run_automations",
            ],
        )

    def test_the_status_page_watches_exactly_the_steps_that_run(self):
        from library.admin_views.status import CRON, JOBS

        watched = {name for name, _label, group, _late in JOBS if group == CRON}
        self.assertEqual(watched, {*send_email_cron.STEPS, "audit_scan"})


class StepIsolationTests(TestCase):
    def test_runs_every_step_then_the_audit(self):
        with mock.patch.object(send_email_cron, "call_command") as cc:
            call_command("send_email_cron")
        ran = [c.args[0] for c in cc.call_args_list]
        self.assertEqual(ran, [*send_email_cron.STEPS, "audit_scan"])

    @mock.patch("sentry_sdk.crons.decorator.capture_checkin")
    def test_a_failing_step_does_not_stop_the_others_and_fails_the_run(self, capture):
        ran = []

        def fake(name, *args, **kwargs):
            ran.append(name)
            if name == "send_plan_reminders":
                raise RuntimeError("boom")

        with mock.patch.object(send_email_cron, "call_command", side_effect=fake):
            with self.assertLogs(CRON_LOGGER, "ERROR") as logs:
                with self.assertRaisesMessage(CommandError, "send_plan_reminders"):
                    call_command("send_email_cron")
        self.assertEqual(ran, [*send_email_cron.STEPS, "audit_scan"])
        self.assertIn("send_plan_reminders failed", logs.output[0])
        self.assertEqual(capture.call_args.kwargs["status"], MonitorStatus.ERROR)


class DroppedConnectionTests(SimpleTestCase):
    def test_a_database_error_reopens_the_connection_for_the_next_step(self):
        def fake(name, *args, **kwargs):
            if name == "send_plan_reminders":
                raise OperationalError("server closed the connection")

        with (
            mock.patch.object(send_email_cron, "call_command", side_effect=fake),
            mock.patch.object(send_email_cron, "beat"),
            mock.patch.object(send_email_cron, "close_old_connections") as close,
            self.assertLogs(CRON_LOGGER, "ERROR"),
            self.assertRaises(CommandError),
        ):
            call_command("send_email_cron")
        close.assert_called_once_with()


class FailedSendAlarmTests(TestCase):
    def test_many_failures_log_one_error(self):
        tally = SendTally(attempted=40, failed=6, errors=["rate limited"])
        with mock.patch.object(send_email_cron, "call_command"):
            with mock.patch.object(send_email_cron, "tally_sends") as ts:
                ts.return_value.__enter__.return_value = tally
                with self.assertLogs(CRON_LOGGER, "ERROR") as logs:
                    call_command("send_email_cron")
        self.assertEqual(len(logs.output), 1)
        self.assertIn("6 of 40 email sends failed", logs.output[0])
        self.assertIn("rate limited", logs.output[0])


class SendTallyTests(SimpleTestCase):
    def test_threshold(self):
        self.assertFalse(SendTally(attempted=0, failed=0).many_failed)
        # one bad address
        self.assertFalse(SendTally(attempted=1, failed=1).many_failed)
        self.assertFalse(SendTally(attempted=40, failed=4).many_failed)
        self.assertTrue(SendTally(attempted=40, failed=5).many_failed)
        # Five bad addresses in a 1,440-send broadcast run are not an outage.
        self.assertFalse(SendTally(attempted=1440, failed=5).many_failed)
        self.assertTrue(SendTally(attempted=2, failed=2).many_failed)  # every attempt


@SENDING
class DeliverCountsTests(TestCase):
    def test_deliver_counts_attempts_and_failures_inside_the_block(self):
        ok, bad = (
            _make_profile(email="ok@example.com"),
            _make_profile(email="bad@example.com"),
        )

        def fake_send(*, to, **kwargs):
            if to == "bad@example.com":
                raise ResendError("422 invalid address")
            return "provider-id"

        with mock.patch("emails.sending.send_email", side_effect=fake_send):
            with tally_sends() as tally:
                with self.assertLogs("emails.sending", "WARNING"):
                    send_welcome(ok)
                    send_welcome(bad)
            send_welcome(_make_profile(email="outside@example.com"))  # not counted

        self.assertEqual((tally.attempted, tally.failed), (2, 1))
        self.assertEqual(tally.errors, ["422 invalid address"])

    def test_a_retry_of_a_failed_send_is_not_counted_again(self):
        # The steps retry a failed send every run: one address that never works
        # must not keep the alarm going.
        profile = _make_profile(email="bad@example.com")
        rejected = ResendError("422 invalid address")
        with mock.patch("emails.sending.send_email", side_effect=rejected):
            with self.assertLogs("emails.sending", "WARNING"):
                send_welcome(profile)
                with tally_sends() as tally:
                    send_welcome(profile)
        self.assertEqual(tally.attempted, 0)

    def test_skipped_sends_are_not_attempts(self):
        with self.settings(EMAIL_ENABLED=False), tally_sends() as tally:
            send_welcome(_make_profile())
        self.assertEqual(tally.attempted, 0)
