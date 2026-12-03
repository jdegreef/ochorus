"""The ground for *Learning to Pray with Andrew Murray* (Ochorus Original,
2026-12-03), Vol. 3 of Learning to Pray With: the mountains behind Wellington
just before sunrise, a gabled Cape Dutch house at their foot with one window
lit, and rows of vines running down to the dark foreground. Murray lived at
Wellington for forty-six years; in old age he stood at his window before the sun
cleared the mountain-tops, and the lit window is the inner room of
*With Christ in the School of Prayer*.

    python3 backend/scripts/original_grounds/learning_to_pray_murray.py OUTDIR

Drawn as an inline SVG and rendered in headless Chromium at 2x, like Vol. 1's
ground (`learning_to_pray.py`) and Vol. 2's (`learning_to_pray_taylor.py`): the
session that shipped the book could reach no museum host. A public-domain
painting of the Boland mountains would be the natural level-up (a CURATED entry
plus a two-line diff in ``ORIGINAL_GROUND``).

`BookCover` sets the type over this ground, so the composition keeps clear of
where the words fall on the framed cover (byline y102-131, title y337-439,
subtitle y457-485, mark y664-746): the sky behind every text row is a smooth
gradient, the mountains and the house sit between the subtitle and the mark,
and the mark falls over the dark vineyard below them. No likeness.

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
SLUG = "learning-to-pray-with-andrew-murray"

FOOT = 648  # where the mountains meet the valley floor
SUN_X = 400  # where the sun will rise, behind the far ridge


def mountains():
    """Three ridges, furthest (lightest, sunlit rim) first."""
    return (
        # the far range, with a thin rim of dawn along its crest
        f'<path d="M0 {FOOT - 92} L48 {FOOT - 112} L96 {FOOT - 104} L150 {FOOT - 136} '
        f"L196 {FOOT - 128} L250 {FOOT - 150} L300 {FOOT - 140} L352 {FOOT - 120} "
        f"L{SUN_X} {FOOT - 126} L446 {FOOT - 112} L498 {FOOT - 130} L548 {FOOT - 108} "
        f'L600 {FOOT - 116} V{FOOT}H0Z" fill="#3c4452" stroke="#f2c27a" stroke-opacity=".55" stroke-width="1.6"/>'
        # the middle range
        f'<path d="M0 {FOOT - 54} C70 {FOOT - 80} 120 {FOOT - 84} 180 {FOOT - 70} '
        f"C240 {FOOT - 56} 300 {FOOT - 92} 370 {FOOT - 86} C440 {FOOT - 80} 500 {FOOT - 58} "
        f'600 {FOOT - 72} V{FOOT}H0Z" fill="#2a3233"/>'
        # the near foothills
        f'<path d="M0 {FOOT - 20} C100 {FOOT - 38} 190 {FOOT - 30} 260 {FOOT - 18} '
        f'C360 {FOOT - 4} 470 {FOOT - 34} 600 {FOOT - 24} V{FOOT}H0Z" fill="#1d2422"/>'
    )


def house(x0=150):
    """A small whitewashed house with a curved central gable, one window lit."""
    y = FOOT + 6
    w = 120
    body = f'<rect x="{x0}" y="{y - 34}" width="{w}" height="34" fill="#30332f"/>'
    roof = (
        f'<path d="M{x0 - 6} {y - 34} L{x0 + 10} {y - 52} L{x0 + w - 10} {y - 52} '
        f'L{x0 + w + 6} {y - 34} Z" fill="#232826"/>'
    )
    cx = x0 + w / 2
    gable = (
        f'<path d="M{cx - 22} {y - 34} V{y - 56} Q{cx - 22} {y - 66} {cx - 12} {y - 66} '
        f"Q{cx - 6} {y - 76} {cx} {y - 76} Q{cx + 6} {y - 76} {cx + 12} {y - 66} "
        f'Q{cx + 22} {y - 66} {cx + 22} {y - 56} V{y - 34} Z" fill="#353833"/>'
    )
    door = f'<rect x="{cx - 6}" y="{y - 20}" width="12" height="20" fill="#191d1b"/>'
    dark = "".join(
        f'<rect x="{x0 + dx}" y="{y - 26}" width="10" height="12" fill="#1b201e"/>'
        for dx in (14, w - 24)
    )
    # the study window: lit, with its glow
    lx, ly = x0 + 34, y - 26
    lit = (
        f'<circle cx="{lx + 5}" cy="{ly + 6}" r="18" fill="#f2b85e" filter="url(#soft)" opacity=".7"/>'
        f'<rect x="{lx}" y="{ly}" width="10" height="12" fill="url(#lamp)"/>'
        f'<rect x="{lx + 4.5}" y="{ly}" width="1" height="12" fill="#5a4a30"/>'
    )
    return roof + body + gable + door + dark + lit


def oaks():
    """Two dark oaks beside the house, the trees Cape farms are planted with."""
    out = []
    for cx, r in ((118, 26), (300, 22)):
        out.append(
            f'<rect x="{cx - 2}" y="{FOOT - 10}" width="4" height="18" fill="#141917"/>'
            f'<ellipse cx="{cx}" cy="{FOOT - 22}" rx="{r}" ry="{r * 0.8:.1f}" fill="#161c1a"/>'
        )
    return "".join(out)


def vines():
    """Rows of vines running down and out from the house toward the viewer."""
    out = []
    vx, vy = 300, FOOT + 4  # vanishing point at the valley floor
    for i in range(-7, 8):
        x_end = vx + i * 120
        out.append(
            f'<path d="M{vx + i * 10} {vy} L{x_end} 800" stroke="#243022" '
            f'stroke-width="{2 + abs(i) * 0.5:.1f}" stroke-linecap="round" opacity=".9"/>'
        )
    return "".join(out)


HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0c1520"/><stop offset=".38" stop-color="#1b2a3a"/>
  <stop offset=".55" stop-color="#3b4b58"/><stop offset=".64" stop-color="#8c7a6a"/>
  <stop offset=".72" stop-color="#d9a566"/></linearGradient>
<radialGradient id="dawn" cx="{SUN_X}" cy="{FOOT - 120}" r="300" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#f6c47a" stop-opacity=".6"/><stop offset=".4" stop-color="#f0b46a" stop-opacity=".22"/><stop offset=".75" stop-color="#f0b46a" stop-opacity=".05"/><stop offset="1" stop-color="#f0b46a" stop-opacity="0"/></radialGradient>
<linearGradient id="lamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6dc"/><stop offset="1" stop-color="#f1b55a"/></linearGradient>
<linearGradient id="valley" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a2120"/><stop offset=".3" stop-color="#121816"/><stop offset="1" stop-color="#080b0a"/></linearGradient>
<filter id="soft" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="6"/></filter>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<rect width="600" height="{FOOT}" fill="url(#dawn)"/>
{mountains()}
<rect y="{FOOT}" width="600" height="{800 - FOOT}" fill="url(#valley)"/>
{vines()}
{oaks()}
{house()}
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
