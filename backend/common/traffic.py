"""Who is calling the API, and a per-address cap on how fast.

Two jobs, one middleware, because both need the same two facts about a request:
what kind of client sent it and from which address.

The census
----------
Nothing recorded who calls the API: gunicorn writes no access log and Render's
dashboard shows totals, not clients. So "how much of this is bots?" had no
answer. The census counts each request by client family (``classify``: the
named search and AI crawlers, a browser, a script library, no User-Agent) and by
address, and every ``CENSUS_EVERY`` requests or ``CENSUS_SECONDS`` — whichever
comes first, since a worker recycles every ~500 requests and takes its counts
with it — logs one ``ochorus.traffic`` line::

    traffic census 200 req in 312s: browser=141 googlebot=38 script:python=12 …;
    top addresses 1.2.3.4=40(script:python) …

Search Render's logs for ``traffic census``. Counts are per worker process.
Logged at INFO; settings.LOGGING lets this one logger through the WARNING root.

The cap
-------
``API_RATE_LIMIT`` requests per address per minute on ``/api/`` (0 = off),
counted in this process. It follows ``API_GUARD_MODE``: ``report`` logs the
first request over the cap in each minute (``rate cap would refuse``),
``enforce`` answers 429. Not capped: the guard's exempt paths, CORS preflights,
callers sending a valid ``X-Ochorus-Key`` (the web build's prerender crawl
comes from ONE address and makes thousands of reads, which is why the cap
waits for the guard's switch-over), and the named search engines and AI answer
engines, which must never be slowed while they render the reader. Google and
Bing are checked, not trusted: a "Googlebot" whose address is not in Google's
published ranges (common/crawlers.py) is counted and capped as
``googlebot:unverified``. The other engines still pass on their User-Agent.

The crawler lane
----------------
The API runs ONE gunicorn worker with four threads, so a scraper holding all
four makes Googlebot's render wait (or time out) behind it. The lane keeps
those threads for the traffic that matters: at most ``CRAWLER_LANE_BULK_SLOTS``
(default 2) requests from bulk clients — unverified bots, scripts, unknown or
missing User-Agents, crawlers that only take — run at once; one more is
answered 503 with ``Retry-After`` straight away, which every polite crawler
reads as "come back later". Browsers, verified Google/Bing, the welcomed
search and AI answer engines, keyed callers (the build) and the guard's exempt
paths never wait in it. Sheds are logged as ``crawler lane shed`` (at most
once a minute per family). docs/bot-traffic.md has the edge half of the lane.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from collections import Counter

from django.conf import settings
from django.http import JsonResponse

from common import api_guard, crawlers

logger = logging.getLogger("ochorus.traffic")

CENSUS_EVERY = 200
CENSUS_SECONDS = 600

# (family, pattern) — first match wins, so specific names come before generic
# ones. Lower-cased User-Agent.
_FAMILIES: list[tuple[str, re.Pattern[str]]] = [
    (name, re.compile(pattern))
    for name, pattern in [
        ("googlebot", r"googlebot|google-inspectiontool|googleother|adsbot-google"),
        ("bingbot", r"bingbot|bingpreview|msnbot"),
        ("applebot", r"applebot"),
        ("duckduckbot", r"duckduckbot|duckassistbot"),
        ("yandex", r"yandex"),
        ("baidu", r"baiduspider"),
        ("naver", r"yeti/|naverbot"),
        ("openai", r"gptbot|oai-searchbot|chatgpt-user"),
        ("anthropic", r"claudebot|claude-searchbot|claude-user"),
        ("perplexity", r"perplexity"),
        ("meta", r"meta-externalagent|facebookexternalhit|facebookcatalog"),
        ("amazonbot", r"amazonbot"),
        ("bytespider", r"bytespider"),
        (
            "seo-tool",
            r"ahrefs|semrush|mj12bot|dotbot|blexbot|dataforseo|serpstat|barkrowler",
        ),
        ("lighthouse", r"chrome-lighthouse|pagespeed"),
        ("script:python", r"python-requests|python-urllib|aiohttp|httpx|scrapy"),
        ("script:node", r"^node|node-fetch|undici|axios"),
        ("script:curl", r"^curl|wget"),
        ("script:other", r"go-http-client|java/|okhttp|libwww|php|ruby"),
        ("other-bot", r"bot\b|crawler|spider|slurp"),
        ("browser", r"mozilla/"),
    ]
]

# Search-engine renderers the cap never slows (see the module docstring).
UNCAPPED_FAMILIES = frozenset(
    {"googlebot", "bingbot", "applebot", "duckduckbot", "yandex", "baidu", "naver"}
    | {"openai", "anthropic", "perplexity"}
)


def classify(user_agent: str) -> str:
    """The client family of a User-Agent: a crawler's name, browser, script…"""
    ua = (user_agent or "").strip().lower()
    if not ua:
        return "no-ua"
    for name, pattern in _FAMILIES:
        if pattern.search(ua):
            return name
    return "other"


def client_address(request) -> str:
    """The caller's address. Each of the ``NUM_PROXIES`` proxies in front
    (Render's) appends one X-Forwarded-For entry, so that many from the end is
    the hop that connected to Render — the one a client cannot forge. When that
    hop is a Cloudflare edge (api.ochorus.com is proxied), the caller is in
    ``CF-Connecting-IP``, which Cloudflare sets itself (common/crawlers.py)."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    proxies = settings.REST_FRAMEWORK.get("NUM_PROXIES") or 0
    if forwarded and proxies:
        entries = [e.strip() for e in forwarded.split(",")]
        hop = entries[-min(proxies, len(entries))]
    else:
        hop = request.META.get("REMOTE_ADDR", "")
    caller = request.META.get("HTTP_CF_CONNECTING_IP", "").strip()
    if caller and crawlers.is_cloudflare(hop):
        return caller
    return hop


def verified_family(user_agent: str, address: str) -> str:
    """``classify``, except a Google or Bing User-Agent from outside that
    engine's published ranges becomes ``<family>:unverified``."""
    family = classify(user_agent)
    if family in crawlers.PROVIDER_OF_FAMILY and not crawlers.is_verified(
        family, address
    ):
        return f"{family}:unverified"
    return family


class _Census:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.reset(time.monotonic())

    def reset(self, now: float) -> None:
        self.started = now
        self.total = 0
        self.families: Counter[str] = Counter()
        self.addresses: Counter[str] = Counter()
        self.address_family: dict[str, str] = {}

    def add(self, family: str, address: str, now: float) -> str | None:
        """Count one request; return the census line when it is time to log."""
        with self.lock:
            self.total += 1
            self.families[family] += 1
            self.addresses[address] += 1
            self.address_family.setdefault(address, family)
            if self.total < CENSUS_EVERY and now - self.started < CENSUS_SECONDS:
                return None
            line = self.line(now)
            self.reset(now)
            return line

    def line(self, now: float) -> str:
        families = " ".join(f"{f}={n}" for f, n in self.families.most_common())
        top = " ".join(
            f"{a}={n}({self.address_family.get(a, '?')})"
            for a, n in self.addresses.most_common(5)
        )
        return (
            f"traffic census {self.total} req in {now - self.started:.0f}s: "
            f"{families}; top addresses {top}"
        )


class _Cap:
    """Fixed one-minute windows per address, in this process."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.window = -1
        self.counts: Counter[str] = Counter()

    def hit(self, address: str, now: float) -> int:
        window = int(now // 60)
        with self.lock:
            if window != self.window:
                self.window = window
                self.counts = Counter()
            self.counts[address] += 1
            return self.counts[address]


# Never wait in the crawler lane: readers, and the crawlers that bring them.
PRIORITY_FAMILIES = UNCAPPED_FAMILIES | {"browser", "lighthouse"}


class _Lane:
    """How many bulk requests are running in this process right now."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.running = 0
        self.logged: dict[str, float] = {}

    def enter(self, slots: int) -> bool:
        with self.lock:
            if self.running >= slots:
                return False
            self.running += 1
            return True

    def leave(self) -> None:
        with self.lock:
            self.running -= 1

    def should_log(self, family: str, now: float) -> bool:
        with self.lock:
            if now - self.logged.get(family, -60.0) < 60:
                return False
            self.logged[family] = now
            return True


_census = _Census()
_cap = _Cap()
_lane = _Lane()


def _limitable(request) -> bool:
    """Neither the cap nor the lane touches the guard's exempt paths, CORS
    preflights or a caller holding the service key (the build)."""
    path = request.path
    if not path.startswith("/api/") or api_guard.EXEMPT.match(path):
        return False
    if request.method == "OPTIONS":
        return False
    return not api_guard._has_service_key(request)


def _cappable(request, family: str) -> bool:
    return family not in UNCAPPED_FAMILIES and _limitable(request)


# Our own non-browser callers, which the lane must never shed: the build's
# prerender (SvelteKit fetches with this Origin, ~8 requests a second in
# parallel, and sends no key until OCHORUS_API_KEY is set on ochorus-web) and
# the uptime probe. Both can be imitated; the lane only has to hold back the
# bulk traffic that doesn't pretend, and the key replaces the Origin test once set.
PRERENDER_ORIGIN = "http://sveltekit-prerender"


def _own_caller(request) -> bool:
    return request.headers.get("Origin") == PRERENDER_ORIGIN or request.headers.get(
        "User-Agent", ""
    ).startswith("ochorus-uptime/")


class TrafficMiddleware:
    """See the module docstring. Sits right after CorsMiddleware, so a 429
    carries the CORS headers a browser needs to read it."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith("/api/"):
            return self.get_response(request)
        now = time.monotonic()
        address = client_address(request)
        family = verified_family(request.META.get("HTTP_USER_AGENT", ""), address)
        line = _census.add(family, address, now)
        if line:
            logger.info(line)

        limit = settings.API_RATE_LIMIT
        mode = settings.API_GUARD_MODE
        if limit and mode != "off" and _cappable(request, family):
            count = _cap.hit(address, time.time())
            if count > limit:
                if count == limit + 1:  # once per address per minute
                    logger.warning(
                        "rate cap %s %s %s: %d/min (%s)",
                        "refused" if mode == "enforce" else "would refuse",
                        address,
                        request.path,
                        limit,
                        family,
                    )
                if mode == "enforce":
                    res = JsonResponse(
                        {"detail": "Too many requests. Please slow down."}, status=429
                    )
                    res["Retry-After"] = str(60 - int(time.time()) % 60)
                    return res

        slots = settings.CRAWLER_LANE_BULK_SLOTS
        if (
            not slots
            or family in PRIORITY_FAMILIES
            or not _limitable(request)
            or _own_caller(request)
        ):
            return self.get_response(request)
        if not _lane.enter(slots):
            if _lane.should_log(family, now):
                logger.warning(
                    "crawler lane shed %s %s %s (%d bulk slots busy)",
                    family,
                    address,
                    request.path,
                    slots,
                )
            res = JsonResponse(
                {"detail": "Busy serving readers. Please retry shortly."}, status=503
            )
            res["Retry-After"] = "10"
            return res
        try:
            return self.get_response(request)
        finally:
            _lane.leave()
