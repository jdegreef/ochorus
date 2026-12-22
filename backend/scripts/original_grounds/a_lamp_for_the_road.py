"""The A Lamp For The Road ground (2026-12-22): a traveller on a road at night,
a small oil lamp in hand lighting the next few steps (Psalm 119:105, "Your word
is a lamp to guide my feet and a light for the road I travel"). The road winds
on into dark hills the lamp does not reach, which is the book's point: the
word shows the next step, not the whole map.

    python3 backend/scripts/original_grounds/a_lamp_for_the_road.py OUTDIR

`BookCover` sets white type over this ground, so the scene keeps clear of
where the words fall on the framed English cover: byline y102-131, title
y284-463, subtitle y457-543, mark y664-747 (x232-368). The sky stays deep
and starless behind every text row, the hills rise no higher than y560, and the
traveller and the lamp's pool of light stand to the right of the mark, which
sits over dark ground.

CHROME defaults to macOS Chrome; set CHROME to any Chromium binary elsewhere.
"""
import os
import pathlib
import random
import subprocess
import sys

from PIL import Image

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
SLUG = "a-lamp-for-the-road"

# Text rows on the framed cover, padded, where no star may fall.
KEEP_CLEAR = [(0, 88, 600, 145), (40, 272, 560, 556)]


def stars(seed=119, n=140):
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        x, y = rnd.uniform(6, 594), rnd.uniform(6, 540)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in KEEP_CLEAR):
            continue
        r = rnd.choice([0.6, 0.8, 1.0, 1.0, 1.3, 1.6])
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" fill-opacity="{rnd.uniform(.3, .85):.2f}"/>')
    return "".join(out)


# A robed walker with a staff, facing up the road (to the left), the lamp held low.
TRAVELLER = (
    '<g transform="translate(436 712)" fill="#08070f">'
    '<circle cx="0" cy="-64" r="7"/>'
    '<path d="M-8 -55 Q0 -60 8 -55 L12 -34 L19 0 L-17 0 L-11 -34Z"/>'
    '<path d="M-6 -50 L-20 -36 L-25 -36 L-25 -32 L-18 -32 L-3 -44Z"/>'
    '<path d="M9 -52 L20 -60 L23 -58 L13 -47Z"/>'
    '<path d="M21 -60 L26 0 L23.5 0 L18.5 -60Z"/>'
    '</g>'
)
LAMP_X, LAMP_Y = 411, 684

HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#060918"/><stop offset=".55" stop-color="#10152f"/>
  <stop offset=".7" stop-color="#1d2142"/><stop offset=".76" stop-color="#2a2a4b"/></linearGradient>
<radialGradient id="pool" cx="{LAMP_X}" cy="712" r="120" gradientTransform="translate(0 712) scale(1 .42) translate(0 -712)" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#f4c56d" stop-opacity=".75"/><stop offset=".55" stop-color="#d8954a" stop-opacity=".28"/><stop offset="1" stop-color="#d8954a" stop-opacity="0"/></radialGradient>
<radialGradient id="glow" cx="{LAMP_X}" cy="{LAMP_Y}" r="70" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#ffe7a8" stop-opacity=".9"/><stop offset=".25" stop-color="#f5bb5c" stop-opacity=".45"/><stop offset="1" stop-color="#f5bb5c" stop-opacity="0"/></radialGradient>
<linearGradient id="road" x1="0" y1="1" x2="0" y2="0">
  <stop offset="0" stop-color="#3b3046"/><stop offset=".55" stop-color="#262239"/><stop offset="1" stop-color="#1b1a30"/></linearGradient>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
{stars()}
<path d="M0 588 C70 566 140 560 210 574 C280 586 330 562 410 566 C480 570 540 584 600 576 V800H0Z" fill="#171731"/>
<path d="M0 622 C90 604 170 612 250 620 C340 628 430 606 600 614 V800H0Z" fill="#111126"/>
<path d="M0 662 C120 650 260 664 380 656 C460 650 540 660 600 654 V800H0Z" fill="#0c0b1b"/>
<path d="M236 578 C248 590 266 600 296 612 C340 628 372 642 396 664 C420 686 456 716 560 800 L370 800 C398 748 396 714 372 690 C350 668 290 650 266 632 C248 616 238 598 232 578Z" fill="url(#road)" opacity=".9"/>
<ellipse cx="{LAMP_X}" cy="712" rx="130" ry="44" fill="url(#pool)"/>
<circle cx="{LAMP_X}" cy="{LAMP_Y}" r="70" fill="url(#glow)"/>
{TRAVELLER}
<path d="M{LAMP_X - 5} {LAMP_Y - 9} h10 l3 8 q-8 6 -16 0Z" fill="#ffe9b0"/>
<circle cx="{LAMP_X}" cy="{LAMP_Y - 12}" r="2.6" fill="#fff6d8"/>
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
