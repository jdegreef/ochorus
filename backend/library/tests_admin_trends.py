"""The dashboard's trends endpoint (``/api/admin/trends/``): the reader pulse
and Level 1 progress per language."""

from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .admin_views.health import SCORE_VERSION
from .models import Language, LanguageHealthSnapshot, SearchQueryLog


@override_settings(DEBUG=True)
class AdminTrendsTests(TestCase):
    def setUp(self):
        now = timezone.now()
        # Searches that found nothing: two this week, one the week before.
        for days in (1, 2, 9):
            log = SearchQueryLog.objects.create(
                query=f"q{days}", language="en", result_count=0
            )
            SearchQueryLog.objects.filter(pk=log.pk).update(
                created_at=now - timedelta(days=days)
            )
        SearchQueryLog.objects.create(query="found", language="en", result_count=3)

    def get(self):
        res = APIClient().get("/api/admin/trends/")
        self.assertEqual(res.status_code, 200, res.content)
        return res.data

    def test_pulse_compares_the_last_seven_days_with_the_seven_before(self):
        pulse = self.get()["pulse"]
        zero = pulse["zero_searches"]
        self.assertEqual((zero["d7"], zero["d7_prev"]), (2, 1))
        self.assertEqual(zero["d30"], 3)
        self.assertEqual(sum(zero["weekly"]), 3)
        self.assertEqual(len(pulse["weeks"]), 8)
        for series in ("readers", "signups", "reading_seconds"):
            self.assertEqual(len(pulse[series]["weekly"]), 8, series)

    def test_languages_carry_their_level_and_dated_health(self):
        LanguageHealthSnapshot.objects.create(
            language="sw",
            date=timezone.localdate() - timedelta(days=1),
            score_version=SCORE_VERSION,
            health=40,
            readiness=0.5,
            coverage=0.1,
            engagement=0.0,
        )
        rows = {r["code"]: r for r in self.get()["languages"]}
        sw = rows["sw"]
        self.assertEqual([p["health"] for p in sw["health"]], [40])
        self.assertIn("date", sw["health"][0])
        self.assertEqual(set(sw["level"]), {"number", "name", "done", "total"})
        self.assertEqual(sw["level"]["number"], 1)  # nothing translated yet

    def test_the_dashboard_never_writes_a_health_snapshot(self):
        before = LanguageHealthSnapshot.objects.count()
        self.get()
        self.assertEqual(LanguageHealthSnapshot.objects.count(), before)

    def test_source_language_is_never_listed(self):
        Language.objects.filter(code="en").update(is_source=True)
        self.assertNotIn("en", {r["code"] for r in self.get()["languages"]})
