from django.core.cache import caches
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings

from config import timing

LOCMEM = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    "admin": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "timing-tests",
    },
}


@override_settings(CACHES=LOCMEM)
class AdminTimingMiddlewareTests(SimpleTestCase):
    def setUp(self):
        caches["admin"].clear()

    def run_mw(self, path):
        mw = timing.AdminTimingMiddleware(lambda request: HttpResponse("ok"))
        return mw(RequestFactory().get(path))

    def test_an_admin_request_carries_server_timing_and_is_totalled(self):
        response = self.run_mw("/api/admin/coverage/")
        self.assertIn("app;dur=", response["Server-Timing"])
        self.assertIn('desc="0 queries"', response["Server-Timing"])
        rows = timing.summary()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["endpoint"], "GET /api/admin/coverage/")
        self.assertEqual(rows[0]["calls"], 1)

    def test_a_reader_request_is_left_alone(self):
        response = self.run_mw("/api/library/books/")
        self.assertNotIn("Server-Timing", response)
        self.assertEqual(timing.summary(), [])

    def test_summary_puts_the_slowest_average_first_and_counts_slow_calls(self):
        timing.record("GET /api/admin/fast/", 50, 3)
        timing.record("GET /api/admin/slow/", 1500, 40)
        timing.record("GET /api/admin/slow/", 500, 20)
        rows = timing.summary()
        self.assertEqual(
            [r["endpoint"] for r in rows],
            ["GET /api/admin/slow/", "GET /api/admin/fast/"],
        )
        slow = rows[0]
        self.assertEqual(
            (
                slow["calls"],
                slow["avg_ms"],
                slow["max_ms"],
                slow["slow"],
                slow["avg_queries"],
            ),
            (2, 1000, 1500, 1, 30),
        )

    def test_a_slow_request_is_logged(self):
        with self.assertLogs("ochorus.admin_timing", "WARNING") as logs:
            timing.logger.warning("sentinel")
            orig = timing.SLOW_MS
            timing.SLOW_MS = 0
            try:
                self.run_mw("/api/admin/coverage/?x=1")
            finally:
                timing.SLOW_MS = orig
        self.assertTrue(any("/api/admin/coverage/?x=1" in line for line in logs.output))
