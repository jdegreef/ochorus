"""The switched-off emails (emails/retired.py) send nothing, and the admin says so.

Their own behaviour, for the day one is switched back on, is tested where it
always was, under ``ALL_SWITCHED_ON``.
"""

from __future__ import annotations

import json
from datetime import timedelta
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from . import auto_emails, milestones, preflight, series_nudge
from . import automations as auto
from .broadcasts import promote_due
from .lifecycle import due_step
from .models import (
    AutoEmail,
    AutoEmailConfig,
    AutomationRun,
    Broadcast,
    BroadcastStatus,
    EmailMessage,
    EmailSubscription,
)
from .retired import RETIRED, RETIRED_STREAMS
from .streams import STEP_STREAM
from .tests import SENDING, _aged_profile, _broadcast, _make_profile, _sent_email
from .tests_automations import _finish, _flow


class RetiredListTests(TestCase):
    def test_a_stream_is_hidden_exactly_when_all_its_emails_are_off(self):
        # Every email that belongs to a stream: lifecycle steps with their own
        # stream, and the system-built campaigns, whose stream is their key.
        emails_by_stream: dict[str, set[str]] = {}
        for step, stream in STEP_STREAM.items():
            emails_by_stream.setdefault(stream, set()).add(step)
        for key in AutoEmail.values:
            emails_by_stream.setdefault(key, set()).add(key)
        all_off = {
            stream for stream, emails in emails_by_stream.items() if emails <= RETIRED
        }
        self.assertEqual(RETIRED_STREAMS, all_off)


@SENDING
class RetiredSendersTests(TestCase):
    def test_the_drip_only_has_the_welcome_left(self):
        # Day 40 and quiet for 35 days: classic, comeback and win-back would
        # all be due; none is once the welcome has gone.
        profile = _aged_profile(40, seen_days_ago=35)
        self.assertEqual(due_step(profile, timezone.now()).name, "welcome")
        _sent_email(profile, "welcome", ago=timedelta(days=39))
        self.assertIsNone(due_step(profile, timezone.now()))

    @mock.patch("emails.sending.send_email")
    def test_series_nudge_and_milestones_send_nothing(self, send):
        profile = _make_profile()
        # Stand in for a reader with a next volume and a milestone due: the
        # switch is checked before either is looked for.
        with (
            mock.patch.object(
                series_nudge,
                "next_series_volume",
                return_value=(mock.Mock(), mock.Mock()),
            ),
            mock.patch.object(milestones, "due_milestone", return_value=5),
        ):
            self.assertIsNone(series_nudge.send_due(profile))
            self.assertIsNone(milestones.send_due(profile))
        send.assert_not_called()

    def test_digest_and_new_in_language_build_nothing_even_when_switched_on(self):
        for key in AutoEmail.values:
            config = AutoEmailConfig.get(key)
            config.enabled = True
            config.enabled_at = timezone.now() - timedelta(days=60)
            config.save()
        self.assertEqual(auto_emails.build_due(timezone.now()), [])
        self.assertIsNone(auto_emails.build_digest(force=True))
        self.assertFalse(Broadcast.objects.exists())


class HiddenStreamTests(TestCase):
    """Readers can't opt out of a hidden stream, so nothing goes out on one."""

    def test_a_broadcast_on_a_hidden_stream_cant_be_sent(self):
        # e.g. a digest built before the switch, still scheduled.
        built = _broadcast(
            stream="digest",
            auto_key="digest:2027-01",
            status=BroadcastStatus.SCHEDULED,
            scheduled_at=timezone.now() - timedelta(minutes=1),
        )
        self.assertEqual(
            [c["code"] for c in preflight.content_errors(built)], ["stream"]
        )
        promote_due()
        built.refresh_from_db()
        self.assertEqual(built.status, BroadcastStatus.DRAFT)
        self.assertEqual(
            preflight.content_errors(_broadcast(stream="announcements")), []
        )

    def test_an_automation_on_a_hidden_stream_waits(self):
        flow, _email = _flow(
            {"type": "finished_book", "author": "", "book": ""},
            lambda e: [{"id": "e", "type": "email", "email": e.pk}],
        )
        flow.stream = "milestones"
        flow.save()
        self.assertIn("Choose which email preference it obeys.", auto.problems(flow))
        _finish(_make_profile(), "surrender", timezone.now() - timedelta(hours=1))
        self.assertEqual(
            auto.run_due(timezone.now() + timedelta(minutes=1))["enrolled"], 0
        )
        self.assertFalse(AutomationRun.objects.exists())


@SENDING
@override_settings(EMAIL_WELCOME_START="2020-01-01")
class WelcomeFallbackWindowTests(TestCase):
    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_the_scheduled_run_looks_back_a_week_at_most(self, send):
        recent = _aged_profile(3, email="recent@example.com")
        _aged_profile(10, email="old@example.com")
        call_command("send_lifecycle_emails")
        sent_to = set(EmailMessage.objects.values_list("recipient_id", flat=True))
        self.assertEqual(sent_to, {recent.pk})

    @mock.patch("emails.sending.send_email", return_value="rid")
    def test_days_still_reaches_further_back_on_purpose(self, send):
        old = _aged_profile(10)
        call_command("send_lifecycle_emails", "--days", "30")
        self.assertTrue(EmailMessage.objects.filter(recipient=old).exists())

    @mock.patch("emails.sending.send_email", return_value="rid")
    @mock.patch("emails.retired.RETIRED", RETIRED - {"comeback", "winback"})
    def test_switching_re_engagement_back_on_widens_it_again(self, send):
        old = _aged_profile(10)
        call_command("send_lifecycle_emails")
        self.assertTrue(EmailMessage.objects.filter(recipient=old).exists())


@override_settings(DEBUG=True)  # loopback test client → admin gate bypassed
class RetiredAdminTests(TestCase):
    def _call(self, method, url, payload):
        return getattr(self.client, method)(
            url, data=json.dumps(payload), content_type="application/json"
        )

    def test_auto_emails_show_as_switched_off_and_cannot_be_switched_on(self):
        configs = self.client.get("/api/admin/emails/auto/").json()["configs"]
        self.assertTrue(all(c["retired"] for c in configs))
        res = self._call(
            "patch", "/api/admin/emails/auto/", {"key": "digest", "enabled": True}
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(AutoEmailConfig.get("digest").enabled)
        # Switching one off (or other settings) still works.
        res = self._call(
            "patch", "/api/admin/emails/auto/", {"key": "digest", "enabled": False}
        )
        self.assertEqual(res.status_code, 200)
        res = self._call("post", "/api/admin/emails/auto/build/", {"key": "digest"})
        self.assertEqual(res.status_code, 400)
        # Nor can its settings change unseen, to apply the day it comes back.
        res = self._call(
            "patch",
            "/api/admin/emails/auto/",
            {"key": "digest", "require_approval": False},
        )
        self.assertEqual(res.status_code, 400)
        self.assertTrue(AutoEmailConfig.get("digest").require_approval)

    def test_the_editable_emails_list_marks_the_switched_off_ones(self):
        steps = {
            s["key"]: s
            for s in self.client.get("/api/admin/emails/lifecycle/").json()["steps"]
        }
        off = {k for k, s in steps.items() if s["retired"]}
        self.assertEqual(
            off,
            {
                "classic",
                "comeback",
                "winback",
                "plan_paused",
                "finish_series",
                "milestone",
            },
        )
        # Getting started sends these two, so they're on, and say when.
        self.assertIn("Day 7", steps["pick_plan"]["when"])
        self.assertIn("Day 7", steps["finish_first_book"]["when"])


class EmailSubscriptionKeepsRetiredChoicesTests(TestCase):
    def test_a_retired_stream_is_still_readable(self):
        # The weekly recap reads this to leave new-in-your-language out of a
        # quiet week for a reader who turned it off.
        sub = EmailSubscription.objects.create(
            profile=_make_profile(), stream_prefs={"new_in_language": False}
        )
        self.assertFalse(sub.wants_stream("new_in_language"))
        self.assertTrue(sub.wants_stream("weekly_recap"))
