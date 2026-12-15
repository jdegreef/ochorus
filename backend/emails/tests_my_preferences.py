"""Settings → Email: the signed-in reader's own email preferences.

The same subscription row the email-token page edits, found by the account
instead, plus the list of plans that send this reader reminders."""

from __future__ import annotations

import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import UserProfile
from library.models import Plan, PlanDay
from reading.models import PlanProgress, PlanSchedule

from .models import EmailSubscription

URL = "/api/emails/me/preferences/"


def _plan(slug: str, title: str, days: int = 3, language: str = "en") -> Plan:
    plan = Plan.objects.create(slug=slug, language=language, title=title)
    for d in range(1, days + 1):
        PlanDay.objects.create(plan=plan, day=d, book_slug="humility", chapter_order=d)
    return plan


class MyEmailPreferencesTests(TestCase):
    def setUp(self):
        uid = str(uuid.uuid4())
        self.user = get_user_model().objects.create(username=uid)
        self.profile = UserProfile.objects.create(
            user=self.user, supabase_uid=uid, email="r@example.com", locale="en"
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _remind(
        self, slug: str, at: str = "07:00", done=None, email=True, minutes_ago=0
    ):
        PlanSchedule.objects.create(
            profile=self.profile,
            plan_slug=slug,
            remind_at=at,
            email_reminder=email,
            client_updated_at=timezone.now(),
        )
        PlanProgress.objects.create(
            profile=self.profile,
            plan_slug=slug,
            started_at=timezone.now() - timezone.timedelta(minutes=minutes_ago),
            done=done or [],
        )

    def test_signed_out_is_refused(self):
        res = APIClient().get(URL)
        self.assertIn(res.status_code, (401, 403))
        self.assertFalse(EmailSubscription.objects.exists())

    def test_first_visit_creates_opt_out_defaults(self):
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(all(s["enabled"] for s in body["streams"]))
        self.assertFalse(body["unsubscribed_all"])
        self.assertFalse(body["suppressed"])
        self.assertEqual(body["plans"], [])
        self.assertTrue(EmailSubscription.objects.filter(profile=self.profile).exists())

    def test_post_saves_to_the_same_row_the_token_page_reads(self):
        res = self.client.post(
            URL, {"streams": {"plan_reminders": False}}, format="json"
        )
        self.assertEqual(res.status_code, 200)
        enabled = {s["key"]: s["enabled"] for s in res.json()["streams"]}
        self.assertFalse(enabled["plan_reminders"])

        sub = EmailSubscription.objects.get(profile=self.profile)
        token_view = self.client.get(
            f"/api/emails/preferences/{sub.unsubscribe_token}/"
        ).json()
        self.assertFalse(
            {s["key"]: s["enabled"] for s in token_view["streams"]}["plan_reminders"]
        )
        # The token page doesn't carry the signed-in-only plan list.
        self.assertNotIn("plans", token_view)

    def test_post_master_switch_and_bad_locale(self):
        res = self.client.post(
            URL, {"unsubscribed_all": True, "email_locale": "xx"}, format="json"
        )
        body = res.json()
        self.assertTrue(body["unsubscribed_all"])
        self.assertEqual(body["email_locale"], "")

    def test_post_rejects_non_object(self):
        res = self.client.post(URL, ["nope"], format="json")
        self.assertEqual(res.status_code, 400)

    def test_plans_lists_reminding_plans_newest_first(self):
        _plan("older", "Older Plan")
        _plan("newer", "Newer Plan")
        self._remind("older", at="21:00", minutes_ago=60)
        self._remind("newer", at="07:00")
        plans = self.client.get(URL).json()["plans"]
        self.assertEqual(
            plans,
            [
                {"slug": "newer", "title": "Newer Plan", "remind_at": "07:00"},
                {"slug": "older", "title": "Older Plan", "remind_at": "21:00"},
            ],
        )

    def test_plans_leaves_out_what_sends_nothing(self):
        _plan("finished", "Finished", days=2)
        _plan("switched-off", "Switched Off")
        _plan("other-language", "Autre", language="fr")
        self._remind("finished", done=[1, 2])
        self._remind("switched-off", email=False)
        self._remind("other-language")
        self.assertEqual(self.client.get(URL).json()["plans"], [])

    def _blocked(self) -> str | None:
        return self.client.get(URL).json()["plan_reminders_blocked"]

    def test_blocked_reasons_in_the_senders_order(self):
        self.assertIsNone(self._blocked())
        sub = EmailSubscription.objects.get(profile=self.profile)

        sub.stream_prefs = {"plan_reminders": False}
        sub.save()
        self.assertEqual(self._blocked(), "stream")

        with override_settings(EMAIL_LANGUAGES=["fr"]):
            self.assertEqual(self._blocked(), "language")

        sub.unsubscribed_all = True
        sub.save()
        self.assertEqual(self._blocked(), "all")

        sub.suppress("bounce")
        self.assertEqual(self._blocked(), "suppressed")

    def test_only_blocked_skips_the_rest(self):
        body = self.client.get(URL, {"only": "blocked"}).json()
        self.assertEqual(body, {"plan_reminders_blocked": None})

    def test_form_body_is_refused_not_read_as_true(self):
        res = self.client.post(URL, {"unsubscribed_all": "false"})  # multipart
        self.assertEqual(res.status_code, 415)
        self.assertFalse(
            EmailSubscription.objects.filter(unsubscribed_all=True).exists()
        )
