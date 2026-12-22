"""The traffic census names who calls the API; the cap bounds each address."""

from __future__ import annotations

import pathlib
import tempfile
from unittest import mock

from django.test import RequestFactory, SimpleTestCase, override_settings

from common import crawlers, traffic

LIBRARY = "/api/library/languages/"
KEY = "k" * 64
GOOGLEBOT = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
GOOGLE_IP = "66.249.66.1"  # Googlebot's classic range, in the snapshot
CLOUDFLARE_EDGE = "172.68.175.124"  # an edge the census logged as a "caller"


class ClassifyTests(SimpleTestCase):
    def test_names_the_crawlers_and_clients_that_matter(self):
        for ua, family in [
            (GOOGLEBOT, "googlebot"),
            ("Mozilla/5.0 (compatible; bingbot/2.0)", "bingbot"),
            ("Mozilla/5.0 AppleWebKit/537.36 (compatible; GPTBot/1.2)", "openai"),
            ("Mozilla/5.0 (compatible; ClaudeBot/1.0)", "anthropic"),
            ("Mozilla/5.0 (compatible; AhrefsBot/7.0)", "seo-tool"),
            ("Mozilla/5.0 (Linux; Android 10; K) Bytespider", "bytespider"),
            ("python-requests/2.32", "script:python"),
            ("node", "script:node"),
            ("curl/8.5", "script:curl"),
            ("Mozilla/5.0 (compatible; SomeNewBot/1.0)", "other-bot"),
            ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1) Safari/604.1", "browser"),
            ("", "no-ua"),
            ("weird", "other"),
        ]:
            with self.subTest(ua=ua):
                self.assertEqual(traffic.classify(ua), family)


class CensusTests(SimpleTestCase):
    def test_logs_one_line_per_batch_naming_families_and_addresses(self):
        census = traffic._Census()
        lines = [
            census.add("googlebot" if i % 2 else "browser", f"10.0.0.{i % 3}", 0.0)
            for i in range(traffic.CENSUS_EVERY)
        ]
        self.assertEqual([x for x in lines if x], lines[-1:])
        self.assertIn(f"traffic census {traffic.CENSUS_EVERY} req", lines[-1])
        self.assertIn("browser=100 googlebot=100", lines[-1])
        self.assertIn("10.0.0.0=", lines[-1])
        self.assertEqual(census.total, 0)  # and starts over

    def test_logs_after_the_time_limit_even_when_quiet(self):
        census = traffic._Census()
        census.started = 0.0
        self.assertIsNone(census.add("browser", "a", 1.0))
        self.assertIsNotNone(census.add("browser", "a", traffic.CENSUS_SECONDS + 1.0))


@override_settings(
    API_GUARD_MODE="enforce",
    API_RATE_LIMIT=3,
    API_SERVICE_KEYS=[KEY],
    CORS_ALLOWED_ORIGINS=["https://ochorus.com"],
)
class CapTests(SimpleTestCase):
    databases = "__all__"

    def setUp(self):
        patcher = mock.patch.object(traffic, "_cap", traffic._Cap())
        patcher.start()
        self.addCleanup(patcher.stop)

    def get(self, path=LIBRARY, addr="1.2.3.4", **headers):
        headers.setdefault("origin", "https://ochorus.com")
        return self.client.get(path, headers=headers, REMOTE_ADDR=addr)

    def test_the_request_over_the_cap_gets_429_with_retry_after(self):
        for _ in range(3):
            self.assertNotEqual(self.get().status_code, 429)
        with self.assertLogs("ochorus.traffic", "WARNING") as logs:
            res = self.get()
        self.assertEqual(res.status_code, 429)
        self.assertTrue(res["Retry-After"])
        self.assertIn("rate cap refused 1.2.3.4", logs.output[0])
        # A second address has its own budget.
        self.assertNotEqual(self.get(addr="5.6.7.8").status_code, 429)

    def test_keys_on_the_address_render_appends_not_one_the_client_wrote(self):
        for i in range(4):
            res = self.get(**{"x-forwarded-for": f"9.9.9.{i}, 1.2.3.4"})
        self.assertEqual(res.status_code, 429)

    def test_never_caps_the_build_the_health_check_or_a_search_renderer(self):
        for _ in range(5):
            self.assertNotEqual(self.get(**{"x-ochorus-key": KEY}).status_code, 429)
            self.assertNotEqual(self.get("/api/health/").status_code, 429)
            res = self.get(addr=GOOGLE_IP, **{"user-agent": GOOGLEBOT})
            self.assertNotEqual(res.status_code, 429)
            res = self.get(
                **{"user-agent": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0)"}
            )
            self.assertNotEqual(res.status_code, 429)

    def test_a_googlebot_from_outside_googles_ranges_is_capped(self):
        codes = [self.get(**{"user-agent": GOOGLEBOT}).status_code for _ in range(4)]
        self.assertEqual(codes[-1], 429)

    def test_behind_cloudflare_two_proxies_key_on_the_entry_before_the_edge(self):
        req = RequestFactory().get(
            LIBRARY, HTTP_X_FORWARDED_FOR="6.6.6.6, 1.2.3.4, 104.16.0.1"
        )
        with override_settings(REST_FRAMEWORK={"NUM_PROXIES": 2}):
            self.assertEqual(traffic.client_address(req), "1.2.3.4")
        with override_settings(REST_FRAMEWORK={"NUM_PROXIES": 1}):
            self.assertEqual(traffic.client_address(req), "104.16.0.1")

    def test_report_mode_logs_but_lets_everything_through(self):
        with override_settings(API_GUARD_MODE="report"):
            for _ in range(3):
                self.get()
            with self.assertLogs("ochorus.traffic", "WARNING") as logs:
                self.assertNotEqual(self.get().status_code, 429)
                self.assertNotEqual(self.get().status_code, 429)
        self.assertEqual(len(logs.output), 1)  # once per address per minute
        self.assertIn("would refuse", logs.output[0])

    def test_zero_turns_the_cap_off(self):
        with override_settings(API_RATE_LIMIT=0):
            for _ in range(5):
                self.assertNotEqual(self.get().status_code, 429)


class AddressTests(SimpleTestCase):
    def req(self, **meta):
        return RequestFactory().get(LIBRARY, **meta)

    def test_behind_a_cloudflare_edge_reads_the_caller_cloudflare_names(self):
        req = self.req(
            HTTP_X_FORWARDED_FOR=f"6.6.6.6, {CLOUDFLARE_EDGE}",
            HTTP_CF_CONNECTING_IP="1.2.3.4",
        )
        self.assertEqual(traffic.client_address(req), "1.2.3.4")

    def test_ignores_cf_connecting_ip_unless_the_hop_is_cloudflare(self):
        req = self.req(
            HTTP_X_FORWARDED_FOR="9.9.9.9, 5.6.7.8", HTTP_CF_CONNECTING_IP=GOOGLE_IP
        )
        self.assertEqual(traffic.client_address(req), "5.6.7.8")

    def test_googlebot_and_bingbot_are_verified_by_address(self):
        self.assertEqual(traffic.verified_family(GOOGLEBOT, GOOGLE_IP), "googlebot")
        self.assertEqual(
            traffic.verified_family(GOOGLEBOT, "1.2.3.4"), "googlebot:unverified"
        )
        self.assertEqual(
            traffic.verified_family("Mozilla/5.0 (compatible; bingbot/2.0)", "1.2.3.4"),
            "bingbot:unverified",
        )
        # Families we don't verify pass through unchanged.
        self.assertEqual(traffic.verified_family("curl/8", GOOGLE_IP), "script:curl")


class SnapshotTests(SimpleTestCase):
    def test_the_bundled_ranges_hold_every_provider(self):
        ranges = crawlers._Ranges()
        self.assertGreater(len(ranges.providers["google"]), 50)
        self.assertGreater(len(ranges.providers["bing"]), 5)
        self.assertTrue(crawlers.is_cloudflare(CLOUDFLARE_EDGE))
        self.assertFalse(crawlers.is_cloudflare("not an address"))

    def test_a_refresh_is_shared_with_the_workers_started_after_it(self):
        lists = {"google": ["192.0.2.0/24"], "bing": ["198.51.100.0/24"]}
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(crawlers, "FRESH", pathlib.Path(tmp) / "fresh.json"),
            mock.patch.object(crawlers, "fetch_provider", lists.__getitem__),
            mock.patch.object(crawlers, "fetch_cloudflare", lambda: ["203.0.113.0/24"]),
            override_settings(CRAWLER_RANGES_REFRESH=True),
        ):
            first = crawlers._Ranges()
            self.assertEqual(first.refreshed, 0.0)  # nothing fresh: due now
            first._refresh()
            later = crawlers._Ranges()  # a recycled worker
            self.assertGreater(later.refreshed, 0.0)
            self.assertEqual(
                [str(n) for n in later.providers["google"]], lists["google"]
            )
            self.assertEqual([str(n) for n in later.cloudflare], ["203.0.113.0/24"])

    def test_tests_never_fetch(self):
        with mock.patch.object(crawlers, "_get") as get:
            crawlers.is_verified("googlebot", "8.8.8.8")
        get.assert_not_called()


@override_settings(CRAWLER_LANE_BULK_SLOTS=1, API_GUARD_MODE="off")
class LaneTests(SimpleTestCase):
    databases = "__all__"

    def setUp(self):
        self.lane = traffic._Lane()
        patcher = mock.patch.object(traffic, "_lane", self.lane)
        patcher.start()
        self.addCleanup(patcher.stop)

    def get(self, ua, path=LIBRARY, addr="1.2.3.4", **headers):
        return self.client.get(
            path, headers={"user-agent": ua, **headers}, REMOTE_ADDR=addr
        )

    def test_a_bulk_request_past_the_slots_gets_503_with_retry_after(self):
        self.lane.running = 1  # one scraper request already in flight
        with self.assertLogs("ochorus.traffic", "WARNING") as logs:
            res = self.get("python-requests/2.32")
            self.get("python-requests/2.32")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res["Retry-After"], "10")
        self.assertEqual(len(logs.output), 1)  # once a minute per family
        self.assertIn("crawler lane shed script:python", logs.output[0])
        self.assertEqual(self.get(GOOGLEBOT).status_code, 503)  # a fake one

    def test_readers_googlebot_the_build_and_the_health_check_never_wait(self):
        self.lane.running = 1
        browser = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1) Safari/604.1"
        self.assertNotEqual(self.get(browser).status_code, 503)
        self.assertNotEqual(self.get(GOOGLEBOT, addr=GOOGLE_IP).status_code, 503)
        with override_settings(API_SERVICE_KEYS=[KEY]):
            res = self.get("node", **{"x-ochorus-key": KEY})
        self.assertNotEqual(res.status_code, 503)
        self.assertNotEqual(self.get("", path="/api/health/").status_code, 503)
        # The build's prerender (no key yet in production) and the uptime probe.
        res = self.get("node", origin=traffic.PRERENDER_ORIGIN)
        self.assertNotEqual(res.status_code, 503)
        self.assertNotEqual(self.get("ochorus-uptime/1.0").status_code, 503)

    def test_a_slot_is_given_back_when_the_request_ends(self):
        self.assertNotEqual(self.get("python-requests/2.32").status_code, 503)
        self.assertEqual(self.lane.running, 0)

    def test_zero_turns_the_lane_off(self):
        self.lane.running = 5
        with override_settings(CRAWLER_LANE_BULK_SLOTS=0):
            self.assertNotEqual(self.get("python-requests/2.32").status_code, 503)
