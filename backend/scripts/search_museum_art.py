#!/usr/bin/env python3
"""Find candidate paintings for a cover: search the open collections, see a sheet.

    cd backend && uv run python scripts/search_museum_art.py "harbor at dawn"
    uv run python scripts/search_museum_art.py "alpine valley" --source aic --limit 24
    uv run python scripts/search_museum_art.py "ruined abbey" --out /tmp/abbey.jpg

The slow part of a `level-up-cover` run was never the build — it was LOOKING:
three search APIs with different shapes, results that mix gems with junk, and
a fresh `grep` of `curated_art.py` per finalist because 128+ paintings are
already taken. This does that part. It asks the Art Institute of Chicago, the
Cleveland Museum of Art and the Met for the query, keeps only open-access
paintings with an image, drops any object a work already wears, downloads
small images and montages them into ONE contact sheet, each tile labelled with
the `source:object_id` to paste into a `CURATED` entry. Then Read the sheet.

It chooses nothing. The playbook's judgement still applies to every tile — no
religious or portrait subjects, no words or baked-in frames, a different
painter per book — and `build_curated_covers` re-verifies the licence and the
artist/title/year strings when the entry is built, so a wrong pick here costs
nothing but a look.

Django-free (only `library.curated_art`, to know what is taken). Needs network.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from library.curated_art import CURATED, CURATED_GROUND  # noqa: E402

UA = {"User-Agent": "ochorus-cover-search/1.0"}
#: AIC's IIIF pixel host refuses a request without its own site as Referer
#: (see build_curated_covers.REFERERS); the catalogue host does not care.
REFERERS = {"www.artic.edu": "https://www.artic.edu/"}

# The label font is PIL's bitmap default, which has no em dash.
TILE_W, TILE_H, LABEL_H, COLS = 240, 320, 44, 6


@dataclass
class Candidate:
    source: str
    object_id: str
    artist: str
    title: str
    year: str
    thumb: str

    @property
    def key(self) -> str:
        return f"{self.source}:{self.object_id}"


def _get(url: str, timeout: int = 30) -> bytes:
    headers = dict(UA)
    referer = REFERERS.get(urllib.parse.urlsplit(url).hostname or "")
    if referer:
        headers["Referer"] = referer
    with urllib.request.urlopen(
        urllib.request.Request(url, headers=headers), timeout=timeout
    ) as r:
        return r.read()


def _json(url: str) -> dict:
    return json.loads(_get(url))


def taken() -> set[str]:
    """Every `source:object_id` a work already wears, in either curated tier."""
    return {f"{a.source}:{a.object_id}" for a in {**CURATED, **CURATED_GROUND}.values()}


def search_aic(q: str, limit: int) -> list[Candidate]:
    params = urllib.parse.urlencode(
        {
            "q": q,
            "limit": limit,
            "fields": "id,title,artist_title,date_display,image_id,is_public_domain,classification_title",
            "query[term][is_public_domain]": "true",
        }
    )
    out = []
    for o in _json(f"https://api.artic.edu/api/v1/artworks/search?{params}").get(
        "data", []
    ):
        if not (o.get("is_public_domain") and o.get("image_id")):
            continue
        if "paint" not in (o.get("classification_title") or "").lower():
            continue
        out.append(
            Candidate(
                "aic",
                str(o["id"]),
                o.get("artist_title") or "",
                o.get("title") or "",
                o.get("date_display") or "",
                f"https://www.artic.edu/iiif/2/{o['image_id']}/full/400,/0/default.jpg",
            )
        )
    return out


def search_cma(q: str, limit: int) -> list[Candidate]:
    params = urllib.parse.urlencode(
        {
            "q": q,
            "limit": limit,
            "cc0": 1,
            "has_image": 1,
            "type": "Painting",
        }
    )
    out = []
    for o in _json(
        f"https://openaccess-api.clevelandart.org/api/artworks/?{params}"
    ).get("data", []):
        web = ((o.get("images") or {}).get("web") or {}).get("url")
        if not web:
            continue
        creator = ((o.get("creators") or [{}])[0].get("description") or "").split(" (")[
            0
        ]
        out.append(
            Candidate(
                "cma",
                str(o["id"]),
                creator,
                o.get("title") or "",
                o.get("creation_date") or "",
                web,
            )
        )
    return out


def search_met(q: str, limit: int) -> list[Candidate]:
    # v1.1: the old /v1/search was retired 2026-10-01. It returns ids only, so
    # each object is fetched; ask for a few more than `limit` since many drop.
    params = urllib.parse.urlencode({"q": q, "hasImages": "true", "limit": limit * 3})
    ids = (
        _json(
            f"https://collectionapi.metmuseum.org/public/collection/v1.1/search?{params}"
        ).get("objectIDs")
        or []
    )
    out = []
    for oid in ids:
        if len(out) >= limit:
            break
        try:
            o = _json(
                f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}"
            )
        except Exception:  # noqa: BLE001 — one bad object must not end the search
            continue
        if not (o.get("isPublicDomain") and o.get("primaryImageSmall")):
            continue
        if o.get("classification") != "Paintings":
            continue
        out.append(
            Candidate(
                "met",
                str(oid),
                o.get("artistDisplayName") or "",
                o.get("title") or "",
                o.get("objectDate") or "",
                o["primaryImageSmall"],
            )
        )
    return out


SEARCHES = {"aic": search_aic, "cma": search_cma, "met": search_met}


def _tile(c: Candidate, font) -> Image.Image:
    tile = Image.new("RGB", (TILE_W, TILE_H + LABEL_H), "white")
    try:
        img = Image.open(io.BytesIO(_get(c.thumb))).convert("RGB")
        img.thumbnail((TILE_W, TILE_H))
        tile.paste(img, ((TILE_W - img.width) // 2, (TILE_H - img.height) // 2))
    except Exception as e:  # noqa: BLE001 — show the failure on the sheet
        ImageDraw.Draw(tile).text((8, 8), f"no image: {e}"[:40], fill="red", font=font)
    d = ImageDraw.Draw(tile)
    d.text((6, TILE_H + 4), c.key, fill="black", font=font)
    d.text((6, TILE_H + 22), f"{c.artist} - {c.title}"[:42], fill="#555", font=font)
    return tile


def contact_sheet(cands: list[Candidate], out: Path) -> None:
    font = ImageFont.load_default()
    rows = (len(cands) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * TILE_W, rows * (TILE_H + LABEL_H)), "#ddd")
    for i, c in enumerate(cands):
        sheet.paste(
            _tile(c, font), ((i % COLS) * TILE_W, (i // COLS) * (TILE_H + LABEL_H))
        )
    sheet.save(out, quality=85)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("query")
    p.add_argument(
        "--source",
        choices=sorted(SEARCHES),
        action="append",
        help="search only these collections (repeatable; default: all)",
    )
    p.add_argument("--limit", type=int, default=12, help="candidates per collection")
    p.add_argument("--out", type=Path, default=None, help="contact sheet path (.jpg)")
    args = p.parse_args(argv)

    used = taken()
    cands: list[Candidate] = []
    for name in args.source or sorted(SEARCHES):
        try:
            found = SEARCHES[name](args.query, args.limit)
        except Exception as e:  # noqa: BLE001 — one collection down must not stop the rest
            print(f"{name}: search failed ({e})", file=sys.stderr)
            continue
        fresh = [c for c in found if c.key not in used]
        print(
            f"{name}: {len(found)} open-access paintings, {len(found) - len(fresh)} already taken"
        )
        cands += fresh
    if not cands:
        print(
            "no candidates — try a broader subject word (the playbook: harbour, valley, abbey…)"
        )
        return 1
    for c in cands:
        print(f"  {c.key:<16} {c.artist} — {c.title} ({c.year})")
    out = args.out or Path(f"/tmp/museum-{urllib.parse.quote(args.query, safe='')}.jpg")
    contact_sheet(cands, out)
    print(f"contact sheet: {out}  ({len(cands)} tiles) — Read it, then mock the cover")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
