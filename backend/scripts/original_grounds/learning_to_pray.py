"""The ground for *Learning to Pray with George Müller* (Ochorus Original,
2026-12-03): the long stone orphan house on Ashley Down before dawn, every
window dark but one. Müller rose early to have his soul "happy in the Lord"
before the day's work, and the children were fed one meal at a time; the one
lit window is that first hour of prayer.

    python3 backend/scripts/original_grounds/learning_to_pray.py OUTDIR

Drawn as an inline SVG and rendered in headless Chromium at 2x, like the other
Original grounds: the session that shipped the book could reach no museum
host, so there was no painting to curate. A public-domain painting of a
Georgian building at dawn would be the natural level-up (a CURATED entry plus
a two-line diff in ``ORIGINAL_GROUND``).

`BookCover` sets the type over this ground, so the composition keeps clear of
where the words fall on the framed cover (byline y102-131, title y337-439,
subtitle y457-485, mark y664-746): the sky behind every text row is a smooth
gradient with no stars, the house sits on the ridge between the subtitle and
the mark, and the mark falls over the dark field below it. No likeness.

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
SLUG = "learning-to-pray-with-george-muller"

RIDGE = 622  # the ground line the house stands on
LIT = (3, 1)  # (column, row) of the one lit window, left of centre


def house():
    """A long three-storey Georgian block with a central pediment and two wings."""
    parts = [
        # wings and main block
        f'<rect x="96" y="{RIDGE - 66}" width="92" height="66" fill="#16141f"/>',
        f'<rect x="412" y="{RIDGE - 66}" width="92" height="66" fill="#16141f"/>',
        f'<rect x="170" y="{RIDGE - 88}" width="260" height="88" fill="#1b1825"/>',
        # roofs
        f'<path d="M92 {RIDGE - 66} L142 {RIDGE - 80} L192 {RIDGE - 66}Z" fill="#121019"/>',
        f'<path d="M408 {RIDGE - 66} L458 {RIDGE - 80} L508 {RIDGE - 66}Z" fill="#121019"/>',
        f'<path d="M166 {RIDGE - 88} L434 {RIDGE - 88} L424 {RIDGE - 96} L176 {RIDGE - 96}Z" fill="#14121c"/>',
        # central pediment and bell turret
        f'<path d="M262 {RIDGE - 96} L300 {RIDGE - 118} L338 {RIDGE - 96}Z" fill="#14121c"/>',
        f'<rect x="294" y="{RIDGE - 132}" width="12" height="16" fill="#14121c"/>',
        f'<path d="M291 {RIDGE - 132} L300 {RIDGE - 141} L309 {RIDGE - 132}Z" fill="#14121c"/>',
        # chimneys
        f'<rect x="196" y="{RIDGE - 106}" width="7" height="12" fill="#14121c"/>',
        f'<rect x="397" y="{RIDGE - 106}" width="7" height="12" fill="#14121c"/>',
    ]
    # main block: three rows of windows
    for row in range(3):
        for col in range(9):
            x = 182 + col * 28
            y = RIDGE - 78 + row * 26
            if (col, row) == LIT:
                parts.append(
                    f'<rect x="{x - 6}" y="{y - 6}" width="22" height="26" fill="#f2b85e" '
                    'filter="url(#soft)" opacity=".9"/>'
                )
                parts.append(
                    f'<rect x="{x}" y="{y}" width="10" height="14" fill="url(#lamp)"/>'
                )
            elif col == 4 and row == 2:
                parts.append(
                    f'<path d="M{x - 2} {y + 16} V{y + 4} A7 7 0 0 1 {x + 12} {y + 4} V{y + 16}Z" fill="#0c0b12"/>'
                )
            else:
                parts.append(
                    f'<rect x="{x}" y="{y}" width="10" height="14" fill="#0e0d15"/>'
                )
    # wings: two rows each
    for x0 in (106, 422):
        for row in range(2):
            for col in range(3):
                parts.append(
                    f'<rect x="{x0 + col * 26}" y="{RIDGE - 54 + row * 26}" width="9" height="13" fill="#0e0d15"/>'
                )
    return "".join(parts)


def trees():
    """Low dark trees at either end of the ridge, to seat the house on the down."""
    out = []
    for cx, r in ((54, 26), (78, 18), (34, 20), (548, 24), (572, 30), (524, 16)):
        out.append(f'<circle cx="{cx}" cy="{RIDGE - r + 8}" r="{r}" fill="#100e17"/>')
    return "".join(out)


HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0b1022"/><stop offset=".38" stop-color="#1a2140"/>
  <stop offset=".58" stop-color="#3b3552"/><stop offset=".7" stop-color="#7a5a5c"/>
  <stop offset=".76" stop-color="#b98458"/></linearGradient>
<radialGradient id="dawn" cx="430" cy="{RIDGE}" r="260" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#f0b46a" stop-opacity=".55"/><stop offset="1" stop-color="#f0b46a" stop-opacity="0"/></radialGradient>
<linearGradient id="lamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6dc"/><stop offset="1" stop-color="#f1b55a"/></linearGradient>
<linearGradient id="field" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#18151f"/><stop offset="1" stop-color="#0a0910"/></linearGradient>
<filter id="soft" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="6"/></filter>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<rect width="600" height="{RIDGE + 10}" fill="url(#dawn)"/>
<path d="M0 {RIDGE + 6} C140 {RIDGE - 8} 260 {RIDGE + 2} 300 {RIDGE} C380 {RIDGE - 4} 500 {RIDGE - 10} 600 {RIDGE + 4} V800H0Z" fill="url(#field)"/>
{trees()}
{house()}
<path d="M0 {RIDGE + 40} C180 {RIDGE + 28} 360 {RIDGE + 52} 600 {RIDGE + 36} V800H0Z" fill="#0b0a11" opacity=".8"/>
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
