"""Is this request really from Google (or Bing), and from which address?

A User-Agent is a string the caller writes, so "Googlebot" proves nothing:
scrapers send it precisely because sites wave it through. Google and Bing
publish the address ranges their crawlers fetch from, for exactly this check
(developers.google.com/crawling/docs/crawlers-fetchers/verify-google-requests),
and an address can't be forged on a completed TCP connection. So a request is a
*verified* crawler when its User-Agent names the engine AND its address is in
that engine's published ranges.

The ranges ship as a snapshot (``crawler_ranges.json``, written by
``scripts/refresh_crawler_ranges.py``) and the running API refreshes the Google
and Bing lists from the source once a day in a background thread, so a new
Googlebot range is known within a day without a deploy. A failed refresh keeps
what it had. Tests and DEBUG never fetch (``CRAWLER_RANGES_REFRESH``).

The address is the other half. api.ochorus.com sits behind Cloudflare, so the
hop Render sees — the X-Forwarded-For entry ``NUM_PROXIES`` points at — is a
Cloudflare edge, not the caller (the census logged 172.68.x / 104.22.x edges as
its "top addresses"). Cloudflare puts the caller's address in
``CF-Connecting-IP``, overwriting any value a client sent; that header is
trusted only when the hop really is one of Cloudflare's published ranges, so a
request that reaches Render some other way can't choose its own address.
"""

from __future__ import annotations

import ipaddress
import json
import logging
import pathlib
import threading
import time
import urllib.request
from functools import lru_cache

from django.conf import settings

logger = logging.getLogger("ochorus.traffic")

SNAPSHOT = pathlib.Path(__file__).with_name("crawler_ranges.json")
REFRESH_SECONDS = 24 * 3600

# Google's lists moved once already (…/search/apis/ipranges/ now 301s here).
# common-crawlers = Googlebot, Google-InspectionTool, GoogleOther; special-
# crawlers = AdsBot and the other product crawlers that match our pattern.
SOURCES: dict[str, list[str]] = {
    "google": [
        "https://developers.google.com/static/crawling/ipranges/common-crawlers.json",
        "https://developers.google.com/static/crawling/ipranges/special-crawlers.json",
    ],
    "bing": ["https://www.bing.com/toolbox/bingbot.json"],
}
CLOUDFLARE_SOURCES = [
    "https://www.cloudflare.com/ips-v4/",
    "https://www.cloudflare.com/ips-v6/",
]

# traffic.classify family → the provider whose ranges verify it.
PROVIDER_OF_FAMILY = {"googlebot": "google", "bingbot": "bing"}

Network = ipaddress.IPv4Network | ipaddress.IPv6Network


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ochorus-api"})
    with urllib.request.urlopen(req, timeout=10) as res:  # noqa: S310 — fixed https URLs
        return res.read()


def fetch_provider(provider: str) -> list[str]:
    """Every prefix one provider publishes now (Google/Bing JSON format)."""
    prefixes: list[str] = []
    for url in SOURCES[provider]:
        for p in json.loads(_get(url))["prefixes"]:
            prefixes.append(p.get("ipv4Prefix") or p["ipv6Prefix"])
    return sorted(set(prefixes))


def fetch_cloudflare() -> list[str]:
    return [
        line.strip()
        for url in CLOUDFLARE_SOURCES
        for line in _get(url).decode().splitlines()
        if line.strip()
    ]


def _networks(prefixes: list[str]) -> tuple[Network, ...]:
    return tuple(ipaddress.ip_network(p, strict=False) for p in prefixes)


class _Ranges:
    def __init__(self) -> None:
        data = json.loads(SNAPSHOT.read_text())
        self.lock = threading.Lock()
        self.cloudflare = _networks(data["cloudflare"])
        self.providers = {p: _networks(data[p]) for p in SOURCES}
        self.refreshed = time.monotonic()
        self.refreshing = False

    def maybe_refresh(self) -> None:
        if not settings.CRAWLER_RANGES_REFRESH:
            return
        with self.lock:
            if self.refreshing or time.monotonic() - self.refreshed < REFRESH_SECONDS:
                return
            self.refreshing = True
        threading.Thread(target=self._refresh, daemon=True).start()

    def _refresh(self) -> None:
        try:
            for provider in SOURCES:
                try:
                    nets = _networks(fetch_provider(provider))
                except Exception:  # noqa: BLE001 — keep the last good list
                    logger.warning("crawler ranges: %s refresh failed", provider)
                    continue
                if nets:
                    self.providers[provider] = nets
            _in_provider.cache_clear()
        finally:
            with self.lock:
                self.refreshed = time.monotonic()
                self.refreshing = False


_ranges = _Ranges()


def _ip(address: str):
    try:
        return ipaddress.ip_address(address)
    except ValueError:
        return None


def is_cloudflare(address: str) -> bool:
    ip = _ip(address)
    return ip is not None and any(ip in n for n in _ranges.cloudflare)


@lru_cache(maxsize=4096)
def _in_provider(provider: str, address: str) -> bool:
    ip = _ip(address)
    return ip is not None and any(ip in n for n in _ranges.providers[provider])


def is_verified(family: str, address: str) -> bool:
    """True when a family we verify (Google, Bing) comes from its own ranges."""
    provider = PROVIDER_OF_FAMILY.get(family)
    if provider is None:
        return False
    _ranges.maybe_refresh()
    return _in_provider(provider, address)
