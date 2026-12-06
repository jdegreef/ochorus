"""The ground for *Learning to Pray with Praying Hyde* (Ochorus Original,
2026-12-06), Vol. 6 of Learning to Pray With: a Punjab village of flat-roofed
mud houses on the open plain at the end of a night of prayer. One doorway still
holds a lamp, and the first amber of sunrise is coming up over the fields
behind a few palms and an acacia. Hyde's friends remembered him praying through
the night in village huts and in the prayer room at Sialkot "until the dawn";
the lamp in the door is that night and the sunrise is the victory he shouted.
The palette is warm plum and amber, not the cool blue of Vol. 5, and the scene
is a low village on the plain, so it keeps clear of the moonlit house and trees
of the *Portraits of Courage* biography's painted cover.

    python3 backend/scripts/original_grounds/learning_to_pray_hyde.py OUTDIR

Drawn as an inline SVG and rendered in headless Chromium at 2x, like the earlier
volumes' grounds (`learning_to_pray_bounds.py` and the rest).

`BookCover` sets the type over this ground, so the composition keeps clear of
where the words fall on the framed cover (byline y102-131, title y203-489,
subtitle y548-604, mark y664-746): the sky behind every text row is a smooth
gradient, the village and its short palms sit low on the horizon below the
subtitle, and the mark falls over the dark fields below. No likeness.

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
SLUG = "learning-to-pray-with-praying-hyde"

FOOT = 654  # the line of the plain, where the village stands
SUN_X = 410  # where the sun is about to rise


def plain():
    """A flat horizon, then dark fields in long furrowed bands to the foot."""
    rows = "".join(
        f'<rect y="{FOOT + k * k * 1.6:.0f}" width="600" height=".9" fill="#2a1c16" opacity=".55"/>'
        for k in range(2, 12)
    )
    return (
        f'<rect y="{FOOT - 2}" width="600" height="{800 - FOOT + 2}" fill="url(#field)"/>'
        f'<ellipse cx="{SUN_X}" cy="{FOOT + 2}" rx="170" ry="10" fill="#e8a05a" opacity=".18" filter="url(#soft)"/>'
        + rows
    )


def palm(cx, h, lean=0):
    """A date palm: a thin curved trunk and a crown of drooping fronds."""
    top = FOOT - h
    x = cx + lean
    out = [
        f'<path d="M{cx - 2} {FOOT} Q{cx + lean * 0.3} {FOOT - h / 2} {x - 1} {top} '
        f'L{x + 1} {top} Q{cx + lean * 0.3 + 2} {FOOT - h / 2} {cx + 2} {FOOT} Z" fill="#160e10"/>'
    ]
    for dx, dy in ((-22, 10), (-17, -6), (-6, -11), (8, -10), (19, -4), (23, 11), (-12, 14), (13, 15)):
        out.append(
            f'<path d="M{x} {top} Q{x + dx * 0.6} {top + dy - 6} {x + dx} {top + dy}" '
            f'stroke="#160e10" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
        )
    return "".join(out)


def acacia(cx, h, w):
    """A flat-topped acacia: a short forked trunk under a wide, thin canopy."""
    top = FOOT - h
    return (
        f'<path d="M{cx - 2} {FOOT} L{cx - 1} {top + 16} L{cx - 14} {top + 6} M{cx} {top + 16} '
        f'L{cx + 12} {top + 5}" stroke="#160e10" stroke-width="3" fill="none"/>'
        f'<ellipse cx="{cx}" cy="{top + 3}" rx="{w}" ry="7" fill="#170f11"/>'
        f'<ellipse cx="{cx - w * 0.35:.0f}" cy="{top}" rx="{w * 0.45:.0f}" ry="5" fill="#170f11"/>'
        f'<ellipse cx="{cx + w * 0.4:.0f}" cy="{top + 1}" rx="{w * 0.4:.0f}" ry="5" fill="#170f11"/>'
    )


def hut(x, w, h, door=None):
    """A flat-roofed mud house with a low parapet; ``door`` lights its doorway."""
    y = FOOT - h
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#2b1d1a"/>',
        f'<rect x="{x - 2}" y="{y - 3}" width="{w + 4}" height="4" fill="#22171a"/>',
        f'<rect x="{x}" y="{y + 4}" width="{w}" height="3" fill="#000" opacity=".18"/>',
    ]
    for k in range(3, w - 3, 9):  # roof beams poking through the wall
        out.append(f'<rect x="{x + k}" y="{y + 2}" width="2.2" height="2" fill="#1a1012"/>')
    if door == "lit":
        dx = x + w / 2 - 6
        out.append(
            f'<rect x="{dx - 12}" y="{FOOT - 34}" width="36" height="40" fill="#f2b862" '
            f'filter="url(#soft)" opacity=".75"/>'
            f'<rect x="{dx}" y="{FOOT - 20}" width="12" height="20" fill="url(#lamp)"/>'
            f'<path d="M{dx - 2} {FOOT} L{dx + 14} {FOOT} L{dx + 30} {FOOT + 22} L{dx - 18} {FOOT + 22} Z" '
            f'fill="#f0a956" opacity=".16"/>'
        )
    elif door == "dark":
        out.append(f'<rect x="{x + w / 2 - 5}" y="{FOOT - 18}" width="10" height="18" fill="#140c0e"/>')
    return "".join(out)


def village():
    return (
        hut(150, 54, 26, "dark")
        + hut(200, 40, 34)
        + hut(236, 62, 30, "lit")
        + hut(296, 36, 22)
        + hut(330, 50, 28, "dark")
        + f'<rect x="196" y="{FOOT - 8}" width="168" height="8" fill="#241815"/>'  # a courtyard wall
    )


def trees():
    return (
        palm(100, 64, -6)
        + palm(124, 50, 5)
        + acacia(420, 38, 42)
        + palm(494, 70, 7)
        + palm(522, 54, -4)
    )


HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0f0b16"/><stop offset=".38" stop-color="#1d1424"/>
  <stop offset=".6" stop-color="#3a2330"/><stop offset=".72" stop-color="#6e3a36"/>
  <stop offset=".78" stop-color="#b0623e"/><stop offset=".815" stop-color="#e09a58"/></linearGradient>
<radialGradient id="dawn" cx="{SUN_X}" cy="{FOOT}" r="320" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#ffd290" stop-opacity=".55"/><stop offset=".45" stop-color="#d8804a" stop-opacity=".16"/><stop offset="1" stop-color="#d8804a" stop-opacity="0"/></radialGradient>
<linearGradient id="field" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a1b17"/><stop offset=".4" stop-color="#160e0c"/><stop offset="1" stop-color="#060405"/></linearGradient>
<linearGradient id="lamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff0cc"/><stop offset="1" stop-color="#eea04a"/></linearGradient>
<filter id="soft" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="glint" x="-2" y="-2" width="5" height="5"><feGaussianBlur stdDeviation="2.4"/></filter>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<rect width="600" height="{FOOT}" fill="url(#dawn)"/>
<circle cx="64" cy="52" r="1" fill="#fff" opacity=".5"/><circle cx="188" cy="30" r=".8" fill="#fff" opacity=".4"/>
<circle cx="300" cy="70" r=".9" fill="#fff" opacity=".45"/><circle cx="430" cy="36" r=".8" fill="#fff" opacity=".4"/>
<circle cx="548" cy="84" r=".7" fill="#fff" opacity=".3"/><circle cx="22" cy="150" r=".7" fill="#fff" opacity=".3"/>
{plain()}
{trees()}
{village()}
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
