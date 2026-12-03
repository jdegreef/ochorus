"""The ground for *Learning to Pray with Hudson Taylor* (Ochorus Original,
2026-12-03), Vol. 2 of Learning to Pray With: a river junk on still water at
first light, its sail half-lowered, one lantern burning at the stern, the hills
of the interior layered behind it. Taylor went up China's rivers and canals by
boat for most of his life, praying for the inland provinces no missionary had
reached; the lantern is the prayer that went ahead of him.

    python3 backend/scripts/original_grounds/learning_to_pray_taylor.py OUTDIR

Drawn as an inline SVG and rendered in headless Chromium at 2x, like Vol. 1's
ground (`learning_to_pray.py`): the session that shipped the book could reach
no museum host. A public-domain painting of a junk on a Chinese river would be
the natural level-up (a CURATED entry plus a two-line diff in
``ORIGINAL_GROUND``).

`BookCover` sets the type over this ground, so the composition keeps clear of
where the words fall on the framed cover (byline y102-131, title y337-439,
subtitle y457-485, mark y664-746): the sky behind every text row is a smooth
gradient, the hills and the junk sit between the subtitle and the mark, and the
mark falls over the dark water below them. No likeness.

CHROME defaults to macOS Chrome; set CHROME to any Chromium binary elsewhere.
"""

import os
import pathlib
import subprocess
import sys

from PIL import Image

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
SLUG = "learning-to-pray-with-hudson-taylor"

WATER = 628  # the waterline


def hills():
    """Three ranges of low hills, lightest (furthest) first."""
    return (
        f'<path d="M0 {WATER - 70} C60 {WATER - 96} 110 {WATER - 104} 170 {WATER - 84} '
        f"C230 {WATER - 64} 270 {WATER - 112} 350 {WATER - 118} C420 {WATER - 122} 470 {WATER - 90} "
        f'540 {WATER - 98} C570 {WATER - 102} 590 {WATER - 92} 600 {WATER - 88} V{WATER}H0Z" fill="#4a3f57"/>'
        f'<path d="M0 {WATER - 40} C80 {WATER - 62} 150 {WATER - 58} 210 {WATER - 44} '
        f"C270 {WATER - 30} 330 {WATER - 66} 410 {WATER - 70} C470 {WATER - 72} 540 {WATER - 50} "
        f'600 {WATER - 56} V{WATER}H0Z" fill="#2f2a3c"/>'
        f'<path d="M0 {WATER - 14} C120 {WATER - 30} 200 {WATER - 22} 280 {WATER - 12} '
        f'C380 {WATER} 480 {WATER - 26} 600 {WATER - 18} V{WATER}H0Z" fill="#1c1925"/>'
    )


def junk(x0=226):
    """A small river junk heading right: hull, deck house, mast and a battened sail."""
    y = WATER
    hull = (
        f'<path d="M{x0} {y - 22} L{x0 + 18} {y - 18} L{x0 + 132} {y - 18} '
        f'L{x0 + 156} {y - 30} L{x0 + 150} {y - 14} L{x0 + 136} {y} L{x0 + 22} {y} Z" fill="#120f18"/>'
    )
    house = f'<path d="M{x0 + 30} {y - 18} V{y - 36} Q{x0 + 58} {y - 46} {x0 + 86} {y - 36} V{y - 18}Z" fill="#17131e"/>'
    mast = f'<rect x="{x0 + 98}" y="{y - 126}" width="3" height="108" fill="#120f18"/>'
    # the sail: a battened lug sail, lowered to half the mast
    sail = [
        f'<path d="M{x0 + 100} {y - 110} L{x0 + 150} {y - 104} L{x0 + 156} {y - 40} '
        f'L{x0 + 100} {y - 44} Z" fill="#241e2c"/>'
    ]
    for i in range(1, 5):
        yy = y - 110 + i * 14
        sail.append(
            f'<path d="M{x0 + 100} {yy} L{x0 + 152} {yy + 4}" stroke="#120f18" stroke-width="1.6"/>'
        )
    # the stern lantern
    lx, ly = x0 + 24, y - 40
    lamp = (
        f'<rect x="{lx - 1}" y="{ly - 12}" width="2" height="12" fill="#120f18"/>'
        f'<circle cx="{lx}" cy="{ly + 4}" r="16" fill="#f2b85e" filter="url(#soft)" opacity=".85"/>'
        f'<rect x="{lx - 4}" y="{ly - 1}" width="8" height="11" rx="2" fill="url(#lamp)"/>'
    )
    # its reflection, broken by the water
    refl = []
    for i, w in enumerate((10, 7, 12, 5, 8)):
        refl.append(
            f'<rect x="{lx - w / 2 + (i % 2) * 3}" y="{y + 8 + i * 9}" width="{w}" height="2" '
            f'fill="#f2b85e" opacity="{0.45 - i * 0.07:.2f}"/>'
        )
    return hull + house + mast + "".join(sail) + lamp + "".join(refl)


def ripples():
    out = []
    for i, (x, w) in enumerate(
        ((60, 120), (380, 150), (140, 90), (470, 80), (30, 70), (300, 110))
    ):
        out.append(
            f'<rect x="{x}" y="{WATER + 14 + i * 14}" width="{w}" height="1.4" fill="#c99c74" opacity=".12"/>'
        )
    return "".join(out)


HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0d1324"/><stop offset=".4" stop-color="#1f2440"/>
  <stop offset=".58" stop-color="#43395a"/><stop offset=".7" stop-color="#8a6260"/>
  <stop offset=".78" stop-color="#c48f5e"/></linearGradient>
<radialGradient id="dawn" cx="170" cy="{WATER - 60}" r="320" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#f0b46a" stop-opacity=".5"/><stop offset=".45" stop-color="#f0b46a" stop-opacity=".22"/><stop offset=".75" stop-color="#f0b46a" stop-opacity=".06"/><stop offset="1" stop-color="#f0b46a" stop-opacity="0"/></radialGradient>
<linearGradient id="lamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6dc"/><stop offset="1" stop-color="#f1b55a"/></linearGradient>
<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a2433"/><stop offset=".25" stop-color="#16131d"/><stop offset="1" stop-color="#09080e"/></linearGradient>
<filter id="soft" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="6"/></filter>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<rect width="600" height="{WATER}" fill="url(#dawn)"/>
{hills()}
<rect y="{WATER}" width="600" height="{800 - WATER}" fill="url(#water)"/>
{ripples()}
{junk()}
<rect width="600" height="800" fill="url(#vig)"/>
<rect width="600" height="800" fill="url(#grain)"/>
</svg></body></html>'''


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    h = OUT / f"{SLUG}.html"
    h.write_text(HTML)
    png = OUT / f"{SLUG}@2x.png"
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-sandbox",
            "--force-device-scale-factor=2",
            "--window-size=600,800",
            f"--screenshot={png}",
            f"file://{h}",
        ],
        capture_output=True,
    )
    Image.open(png).convert("RGB").resize((600, 800), Image.LANCZOS).save(
        OUT / f"{SLUG}.jpg", quality=90
    )
    print("drew", SLUG)
