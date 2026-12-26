"""The From the River to the Mountain ground (2026-12-25): the burning bush at
dusk (Exodus 3:2-5), a pair of sandals set down beside it, Horeb dark behind,
and the river of the title a silver thread far off on the left.

    python3 backend/scripts/original_grounds/from_the_river_to_the_mountain.py OUTDIR

`BookCover` sets white type over this ground, so the scene keeps clear of
where the words fall on the framed English cover: byline y102-131, title
y284-463, subtitle y457-556, mark y664-747 (x232-368). The mountain behind the
type is only a shade off the sky, and the fire burns below the subtitle, to the
right of the mark.

CHROME defaults to macOS Chrome; set CHROME to any Chromium binary elsewhere.
"""
import math
import os
import pathlib
import random
import subprocess
import sys

from PIL import Image

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
SLUG = "from-the-river-to-the-mountain"

# Text rows on the framed cover, padded, where no star may fall.
KEEP_CLEAR = [(0, 88, 600, 145), (40, 236, 560, 560)]

# Foot of the bush.
BUSH = (462, 716)


def stars(seed=302, n=110):
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        x, y = rnd.uniform(6, 594), rnd.uniform(6, 330)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in KEEP_CLEAR):
            continue
        r = rnd.choice([0.6, 0.8, 1.0, 1.0, 1.3, 1.7])
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" fill-opacity="{rnd.uniform(.35, .9):.2f}"/>')
    return "".join(out)


def flames(seed=7):
    """Tongues of fire fanned out from the foot of the bush, big and dark first."""
    rnd = random.Random(seed)
    out = []
    for colour, opacity, reach, width, count in (
        ("#e2602c", 0.85, 122, 13, 9),
        ("#f79a3a", 0.9, 96, 10, 9),
        ("#ffd77a", 0.95, 68, 9, 7),
    ):
        for i in range(count):
            lean = (i / (count - 1) - 0.5) * 1.75
            length = reach * (1 - 0.34 * abs(lean)) * rnd.uniform(0.86, 1.1)
            tip_x, tip_y = math.sin(lean) * length, -math.cos(lean) * length - 6
            bend = rnd.uniform(-9, 9)
            out.append(
                f'<path d="M0 0 C{-width + tip_x * .35:.1f} {tip_y * .3:.1f} {tip_x * .6 - width + bend:.1f} {tip_y * .7:.1f} {tip_x:.1f} {tip_y:.1f} '
                f'C{tip_x * .7 + width + bend:.1f} {tip_y * .62:.1f} {width + tip_x * .4:.1f} {tip_y * .28:.1f} 0 0Z" '
                f'fill="{colour}" fill-opacity="{opacity}"/>'
            )
    return "".join(out)


def branches(seed=12):
    """The bush itself, unburned: dark twigs with green leaves, over the fire."""
    rnd = random.Random(seed)
    out = []
    for i in range(8):
        lean = (i / 7 - 0.5) * 1.9
        length = 74 * (1 - 0.25 * abs(lean)) * rnd.uniform(0.9, 1.1)
        x, y = math.sin(lean) * length, -math.cos(lean) * length
        out.append(f'<path d="M0 0 Q{x * .3:.1f} {y * .6:.1f} {x:.1f} {y:.1f}" stroke="#3a1a16" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
        for step in (0.6, 0.8, 1.0):
            for side in (-1, 1) if step == 1.0 else ((-1,) if (i + int(step * 10)) % 4 else (1,)):
                lx, ly = x * step * (0.86 + 0.14 * step) + side * 4, y * step - 1
                turn = math.degrees(lean) + side * 48
                out.append(f'<ellipse cx="{lx:.1f}" cy="{ly:.1f}" rx="2.3" ry="5.6" transform="rotate({turn:.0f} {lx:.1f} {ly:.1f})" fill="#24503a"/>')
    return "".join(out)


SANDALS = "".join(
    f'<g transform="translate({x} {y}) rotate({turn}) scale(1.25 .8)">'
    '<path d="M-6 -15 C-6 -22 7 -22 7 -14 C7 -6 5 0 6 9 C6 18 -5 18 -5 9 C-4 0 -6 -6 -6 -15Z" fill="#1a0f16" stroke="#d98a4d" stroke-width="1.3"/>'
    '<path d="M-6 -7 Q1 -15 7 -7 M-5 5 Q1 0 6 5" stroke="#f0b06c" stroke-width="2.2" fill="none"/></g>'
    for x, y, turn in ((388, 756, 26), (410, 763, 20))
)

HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#120c22"/><stop offset=".4" stop-color="#2a1735"/>
  <stop offset=".62" stop-color="#4d2440"/><stop offset=".78" stop-color="#8a3f45"/></linearGradient>
<linearGradient id="peak" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#22132f"/><stop offset="1" stop-color="#2c1631"/></linearGradient>
<linearGradient id="ground" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#22101f"/><stop offset="1" stop-color="#120a17"/></linearGradient>
<linearGradient id="river" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#d5dcec" stop-opacity=".9"/><stop offset="1" stop-color="#d5dcec" stop-opacity=".15"/></linearGradient>
<radialGradient id="glow" cx="{BUSH[0]}" cy="{BUSH[1] - 40}" r="170" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#ffd27a" stop-opacity=".8"/><stop offset=".35" stop-color="#f08a3c" stop-opacity=".34"/><stop offset="1" stop-color="#e2602c" stop-opacity="0"/></radialGradient>
<radialGradient id="pool" cx="{BUSH[0]}" cy="{BUSH[1] + 4}" r="150" gradientTransform="translate(0 {BUSH[1] + 4}) scale(1 .34) translate(0 -{BUSH[1] + 4})" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#ffc56e" stop-opacity=".85"/><stop offset=".5" stop-color="#d9743a" stop-opacity=".35"/><stop offset="1" stop-color="#d9743a" stop-opacity="0"/></radialGradient>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
{stars()}
<path d="M120 640 L232 520 L262 536 L352 398 L378 424 L408 366 L446 432 L470 422 L540 540 L600 588 V680 H120Z" fill="url(#peak)"/>
<path d="M408 366 L446 432 L470 422 L540 540 L600 588 V680 H470 L430 520Z" fill="#1a0f27" opacity=".6"/>
<path d="M0 604 C80 592 150 606 230 616 C330 628 470 612 600 622 V800 H0Z" fill="#371a33"/>
<path d="M0 622 C46 616 70 632 118 628 C150 625 160 636 206 636 L206 638 C158 641 146 632 116 636 C70 642 44 628 0 638Z" fill="url(#river)"/>
<path d="M0 676 C130 650 270 672 380 690 C470 702 540 690 600 680 V800 H0Z" fill="url(#ground)"/>
<ellipse cx="{BUSH[0]}" cy="{BUSH[1] + 4}" rx="150" ry="51" fill="url(#pool)"/>
<circle cx="{BUSH[0]}" cy="{BUSH[1] - 40}" r="170" fill="url(#glow)"/>
<g transform="translate({BUSH[0]} {BUSH[1]})">{flames()}{branches()}</g>
{SANDALS}
<rect width="600" height="800" fill="url(#vig)"/>
<rect width="600" height="800" fill="url(#grain)"/>
</svg></body></html>'''


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    h = OUT / f"{SLUG}.html"
    h.write_text(HTML)
    png = OUT / f"{SLUG}@2x.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
                    "--force-device-scale-factor=2", "--window-size=600,800", f"--screenshot={png}", f"file://{h}"],
                   capture_output=True)
    Image.open(png).convert("RGB").resize((600, 800), Image.LANCZOS).save(OUT / f"{SLUG}.jpg", quality=90)
    print("drew", SLUG)
