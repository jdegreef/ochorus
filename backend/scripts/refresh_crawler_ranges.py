"""Rewrite common/crawler_ranges.json from the lists Google, Bing and Cloudflare publish.

The API verifies a crawler by its address, not its User-Agent (anyone can type
"Googlebot"), against the address lists each company publishes for exactly
this check. The running API refreshes the Google and Bing lists itself once a
day (common/crawlers.py); this snapshot is what it starts from and falls back
to when that fetch fails, so re-run this now and then (or when a test says the
snapshot is malformed) and commit the result:

    python backend/scripts/refresh_crawler_ranges.py
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from common.crawlers import SNAPSHOT, fetch_cloudflare, fetch_provider  # noqa: E402


def main() -> None:
    data = {
        "fetched": dt.date.today().isoformat(),
        "google": fetch_provider("google"),
        "bing": fetch_provider("bing"),
        "cloudflare": fetch_cloudflare(),
    }
    for name in ("google", "bing", "cloudflare"):
        if not data[name]:
            raise SystemExit(f"{name}: no prefixes fetched; snapshot left as it was")
    SNAPSHOT.write_text(json.dumps(data, indent=1) + "\n")
    print({k: len(v) if isinstance(v, list) else v for k, v in data.items()})


if __name__ == "__main__":
    main()
