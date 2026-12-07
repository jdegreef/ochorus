"""The switched-off emails (emails/retired.py) send nothing, and the admin says so.

Their own behaviour, for the day one is switched back on, is tested where it
always was, with the off list emptied (``mock.patch("emails.retired.RETIRED")``).
"""

from __future__ import annotations

import json
from datetime import timedelta
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import UserProfile

from . import auto_emails, milestones, series_nudge
from .lifecycle import due_step
from .models import (
    AutoEmail,
    AutoEmailConfig,
    Broadcast,
    EmailMessage,
    EmailSubscription,
)
from .retired import RETIRED, is_retired
from .tests import SENDING, _make_profile


def _aged(days: float, **kw) -> UserProfile:
    profile = _make_profile(**kw)
    UserProfile.objects.filter(pk=profile.pk).update(
        created_at=timezone.now() - timedelta(days=days)
    )
    profile.refresh_from_db()
    return profile


class RetiredListTests(TestCase):
    def test_the_handoffs_turned_off_emails_are_all_off(self):
        self.assertEqual(
            RETIRED,
            {
                "pick_plan",
                "finish_first_book",
                "classic",
                "comeback",
                "winback",
                "plan_paused",
                "finish_series",
                "milestone",
                "digest",
                "new_in_language",
            },
        )

    def test_the_four_kept_emails_are_on(self):
        for email in ("welcome", "plan_reminder"):
            self.assertFalse(is_retired(email))


@SENDING
class RetiredSendersTests(TestCase):
    def test_the_drip_only_has_the_welcome_left(self):
        # Day 40, quiet for 35 days, no plan, a book opened: every old step's
        # predicate is true, and none is due once the welcome has gone.
        profile = _aged(40)
        UserProfile.objects.filter(pk=profile.pk).update(
            last_seen_at=timezone.now() - timedelta(days=35)
        )
        profile.refresh_from_db()
        self.assertEqual(due_step(profile, timezone.now()).name, "welcome")
        EmailMessage.objects.create(
            recipient=profile,
            to_email="x@example.com",
            kind="lifecycle",
            lifecycle_step="welcome",
            idempotency_key=f"lifecycle:welcome:{profile.pk}",
            status="sent",
            sent_at=timezone.now() - timedelta(days=39),
        )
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


@SENDING
class WelcomeFallbackWindowTests(TestCase):
    @mock.patch("emails.sending.send_email", return_value="rid")
    @override_settings(EMAIL_WELCOME_START="2020-01-01")
    def test_the_scheduled_run_looks_back_a_week_at_most(self, send):
        recent = _aged(3, email="recent@example.com")
        old = _aged(10, email="old@example.com")
        call_command("send_lifecycle_emails")
        sent_to = set(EmailMessage.objects.values_list("recipient_id", flat=True))
        self.assertEqual(sent_to, {recent.pk})
        self.assertNotIn(old.pk, sent_to)

    @mock.patch("emails.sending.send_email", return_value="rid")
    @override_settings(EMAIL_WELCOME_START="2020-01-01")
    def test_days_still_reaches_further_back_on_purpose(self, send):
        old = _aged(10)
        call_command("send_lifecycle_emails", "--days", "30")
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
        # The weekly recap (3b) reads this to leave new-in-your-language out of
        # a quiet week for a reader who turned it off.
        sub = EmailSubscription.objects.create(
            profile=_make_profile(), stream_prefs={"new_in_language": False}
        )
        self.assertFalse(sub.wants_stream("new_in_language"))
        self.assertTrue(sub.wants_stream("weekly_recap"))
