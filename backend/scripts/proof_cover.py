#!/usr/bin/env python3
"""A proof sheet for one or more works: every language's cover at every size a reader meets.

    cd backend && uv run python scripts/proof_cover.py <slug> [<slug> ...]
    uv run python scripts/proof_cover.py <slug> --out /tmp/proof.jpg

A cover is judged at 300px in a PR and met at 48px in search and 128px on a
shelf, often in a language nobody on the PR reads. A title that sits well in
English can break mid-word in Korean, lose its byline at 48px, or crowd the
painting's subject in French. So after `paint_covers` (or any change that
redraws twins), this lays out each edition's twin — English and every
`/covers/<lang>/` copy — at 48, 128 and 300px wide, one row per edition, and
writes one JPEG to attach to the PR. Read it before asking for a merge.

The twins are the input because they are the cover exactly as drawn (ground,
scrim, type) for each language; run `npm run og:covers` first if they are stale.
Django-free.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
COVERS = ROOT / "frontend" / "static" / "covers"

SIZES = (48, 128, 300)
GAP, LABEL_W = 16, 70


def twins(slug: str) -> list[tuple[str, Path]]:
    """``(language, twin)`` for every edition of a work, English first."""
    out = []
    if (COVERS / f"{slug}.png").is_file():
        out.append(("en", COVERS / f"{slug}.png"))
    for d in sorted(p for p in COVERS.iterdir() if p.is_dir()):
        twin = d / f"{slug}.png"
        if twin.is_file():
            out.append((d.name, twin))
    return out


def proof(slugs: list[str], out: Path) -> int:
    rows = [(f"{lang}", s, path) for s in slugs for lang, path in twins(s)]
    if not rows:
        print(
            f"no twins for {', '.join(slugs)} — run `npm run og:covers` first",
            file=sys.stderr,
        )
        return 1
    row_h = int(SIZES[-1] * 4 / 3) + GAP
    width = LABEL_W + sum(SIZES) + GAP * (len(SIZES) + 1)
    sheet = Image.new("RGB", (width, row_h * len(rows) + GAP), "#f4f1ea")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for i, (lang, slug, path) in enumerate(rows):
        y = GAP + i * row_h
        draw.text((8, y), f"{lang}\n{slug[:10]}", fill="#333", font=font)
        x = LABEL_W + GAP
        img = Image.open(path).convert("RGB")
        for w in SIZES:
            sheet.paste(
                img.resize((w, int(w * img.height / img.width)), Image.LANCZOS), (x, y)
            )
            x += w + GAP
    sheet.save(out, quality=88)
    print(
        f"proof sheet: {out}  ({len(rows)} editions at {', '.join(map(str, SIZES))}px)"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("slugs", nargs="+")
    p.add_argument("--out", type=Path, default=None)
    args = p.parse_args(argv)
    return proof(args.slugs, args.out or Path(f"/tmp/proof-{args.slugs[0]}.jpg"))


if __name__ == "__main__":
    raise SystemExit(main())
