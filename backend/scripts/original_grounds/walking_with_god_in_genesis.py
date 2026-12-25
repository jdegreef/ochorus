"""The Walking with God ground (2026-12-25): one walker on a desert flat before
dawn, and two lines of footprints behind them (Genesis 5:24, "Enoch walked with
God"). The second line is the book's subject: no figure is drawn beside the
walker, only the marks of Someone keeping pace.

    python3 backend/scripts/original_grounds/walking_with_god_in_genesis.py OUTDIR

`BookCover` sets white type over this ground, so the scene keeps clear of
where the words fall on the framed English cover: byline y102-131, title
y284-463, subtitle y457-543, mark y664-747 (x232-368). The dawn stays low,
under the subtitle, and the footprints run up the right side of the mark.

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
SLUG = "walking-with-god-in-genesis"

# Text rows on the framed cover, padded, where no star may fall.
KEEP_CLEAR = [(0, 88, 600, 145), (40, 272, 560, 556)]

# The walker's feet, and where the trail leaves the bottom of the cover.
WALKER = (398, 640)
TRAIL_END = (520, 830)
STEPS = 13


def stars(seed=524, n=150):
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        x, y = rnd.uniform(6, 594), rnd.uniform(6, 500)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in KEEP_CLEAR):
            continue
        r = rnd.choice([0.6, 0.8, 1.0, 1.0, 1.3, 1.7])
        fade = 1 - y / 620
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" fill-opacity="{rnd.uniform(.4, .95) * fade:.2f}"/>')
    return "".join(out)


def footprints():
    """Two parallel trails, growing with nearness: the walker's, and another."""
    (x0, y0), (x1, y1) = WALKER, TRAIL_END
    out = []
    for i in range(STEPS):
        t = ((i + 0.6) / STEPS) ** 1.55
        x, y = x0 + (x1 - x0) * t - 26 * math.sin(math.pi * t), y0 + (y1 - y0) * t
        scale = 0.22 + 1.05 * t
        for trail, colour in ((0, "#0b0a18"), (62 * scale, "#f7cf8d")):
            side = (-1 if i % 2 else 1) * 7 * scale
            opacity = 0.75 if trail == 0 else 0.62
            out.append(
                f'<g transform="translate({x + trail + side:.1f} {y:.1f}) rotate(-22) scale({scale:.2f} {scale * .85:.2f})" '
                f'fill="{colour}" fill-opacity="{opacity}">'
                '<ellipse cx="0" cy="-6" rx="5.4" ry="8.5"/><ellipse cx="0" cy="5.5" rx="4" ry="6"/></g>'
            )
    return "".join(out)


# A robed walker with a staff, seen from behind, going toward the light.
FIGURE = (
    f'<g transform="translate({WALKER[0]} {WALKER[1]}) scale(.92)" fill="#0a0815">'
    '<circle cx="0" cy="-66" r="7"/>'
    '<path d="M-8 -57 Q0 -62 8 -57 L12 -34 L16 0 L4 0 L1 -10 L-3 1 L-15 1 L-11 -34Z"/>'
    '<path d="M-7 -53 L-18 -36 L-21 -34 L-19 -31 L-15 -33 L-4 -46Z"/>'
    '<path d="M-21 -58 L-19 -58 L-22 2 L-24.5 2Z"/>'
    '</g>'
)

HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#071326"/><stop offset=".45" stop-color="#112743"/>
  <stop offset=".62" stop-color="#2a3a5c"/><stop offset=".7" stop-color="#6d4f63"/>
  <stop offset=".755" stop-color="#d98a55"/><stop offset=".785" stop-color="#ffd38a"/></linearGradient>
<radialGradient id="dawn" cx="404" cy="622" r="250" gradientTransform="translate(0 622) scale(1 .38) translate(0 -622)" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#fff0c4" stop-opacity=".95"/><stop offset=".35" stop-color="#ffc873" stop-opacity=".5"/><stop offset="1" stop-color="#ffb35c" stop-opacity="0"/></radialGradient>
<linearGradient id="sand" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#8d5a4b"/><stop offset=".22" stop-color="#4f3547"/><stop offset="1" stop-color="#1c1730"/></linearGradient>
<radialGradient id="spill" cx="404" cy="628" r="210" gradientTransform="translate(0 628) scale(1 .5) translate(0 -628)" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#ffd48c" stop-opacity=".7"/><stop offset="1" stop-color="#ffd48c" stop-opacity="0"/></radialGradient>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
{stars()}
<rect y="500" width="600" height="200" fill="url(#dawn)"/>
<path d="M0 596 C50 584 92 590 138 602 C190 614 236 608 280 618 L330 628 H0Z" fill="#3a2c4a"/>
<path d="M600 590 C560 586 536 600 506 608 C486 614 470 622 452 628 H600Z" fill="#3a2c4a"/>
<path d="M0 626 C150 616 300 632 404 628 C480 626 540 618 600 622 V800H0Z" fill="url(#sand)"/>
<rect y="626" width="600" height="174" fill="url(#spill)"/>
<path d="M0 676 C120 654 240 690 330 716 C390 734 430 760 452 800 H0Z" fill="#15112a" opacity=".78"/>
{footprints()}
{FIGURE}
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
