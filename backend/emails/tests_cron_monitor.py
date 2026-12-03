"""The email cron's Sentry cron monitor: check-ins, and agreement with render.yaml."""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.test import SimpleTestCase
from sentry_sdk.crons.consts import MonitorStatus

from emails.management.commands import send_email_cron

RENDER_YAML = Path(__file__).resolve().parents[2] / "render.yaml"


@cache
def _cron_block() -> str:
    text = RENDER_YAML.read_text()
    start = text.index(f"  - name: {send_email_cron.MONITOR_SLUG}\n")
    end = text.index("\n  - name: ", start + 1)
    return text[start:end]


class RenderYamlTests(SimpleTestCase):
    def test_monitor_schedule_matches_render(self):
        # A schedule changed in one place only makes Sentry report every run
        # as missed (or never notice a missing one).
        match = re.search(r'^    schedule: "([^"]+)"$', _cron_block(), re.M)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), send_email_cron.SCHEDULE)

    def test_cron_gets_the_api_sentry_dsn(self):
        # Without it the check-ins are no-ops and the monitor never exists.
        self.assertRegex(
            _cron_block(),
            r"- key: SENTRY_DSN\n\s+fromService:\n\s+name: ochorus-api\n"
            r"\s+type: web\n\s+envVarKey: SENTRY_DSN\n",
        )


class MonitorConfigTests(SimpleTestCase):
    def test_a_full_send_budget_is_not_a_timeout(self):
        # send_due_broadcasts keeps sending until its budget is spent, so a run
        # with a big broadcast queued is long by design, not slow.
        self.assertGreater(
            send_email_cron.MONITOR_CONFIG["max_runtime"] * 60,
            settings.EMAIL_SEND_BUDGET_SECONDS,
        )


@mock.patch("sentry_sdk.crons.decorator.capture_checkin")
class CheckInTests(SimpleTestCase):
    # run_steps is patched out: these tests are about the check-ins around it,
    # not the steps (which write heartbeats to the DB).
    def _statuses(self, capture):
        first = capture.call_args_list[0].kwargs
        self.assertEqual(first["monitor_slug"], send_email_cron.MONITOR_SLUG)
        self.assertEqual(first["monitor_config"], send_email_cron.MONITOR_CONFIG)
        return [call.kwargs["status"] for call in capture.call_args_list]

    @mock.patch.object(send_email_cron.Command, "run_steps")
    def test_a_clean_run_checks_in_ok(self, _run_steps, capture):
        call_command("send_email_cron")
        self.assertEqual(
            self._statuses(capture), [MonitorStatus.IN_PROGRESS, MonitorStatus.OK]
        )

    @mock.patch.object(
        send_email_cron.Command, "run_steps", side_effect=RuntimeError("boom")
    )
    def test_a_failing_step_checks_in_error_and_still_raises(self, _run_steps, capture):
        with self.assertRaises(RuntimeError):
            call_command("send_email_cron")
        self.assertEqual(
            self._statuses(capture), [MonitorStatus.IN_PROGRESS, MonitorStatus.ERROR]
        )
