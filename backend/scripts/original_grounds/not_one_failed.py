"""The Not One Failed grounds (2026-12-14), one per book of the series on the
promises of God, and one for the children's edition of Book 3.

    python3 backend/scripts/original_grounds/not_one_failed.py OUTDIR [slug ...]

- yes-in-him: Abraham on a hilltop under a sky full of stars (Genesis 15:5,
  "count the stars, if you can... so shall your offspring be"), the promise
  the series opens with.
- great-things: first light over range after range of far mountains, a road
  running out toward them (Jeremiah 33:3, "Call to me and I will answer you, and
  tell you great things"; Isaiah 11:9, the earth full of the knowledge of God).
- hide-it-post-it-say-it: a small house at night, its door open and lit, a
  scroll fixed to the doorpost (Deuteronomy 6:9, "write them on the doorposts of
  your house").
- hide-it-post-it-say-it-children: Young Readers "Storybook": a child with a
  lantern on the path to that lit door, a big moon low behind the hill.

Since 2026-12-14 only the children's ground ships: the three main books wear
designed travel-poster covers with their titles drawn in (the founder's pick;
frontend/scripts/not-one-failed-covers.mjs, registered in designed_covers.py).

The teens edition is a Straight Talk book and wears that series' flat colour
(series_covers/straight.py), not a ground from here.

`BookCover` sets white type over every ground, so each scene keeps clear of
where the words fall (level-up-cover's ink bands): byline y102-131, title
y284-463, subtitle y457-543, mark y664-747. Skies stay deep behind the type,
any glow sits low, every subject stands below y560, and the mark sits over the
dark foreground.

CHROME defaults to macOS Chrome; set CHROME to any Chromium binary elsewhere.
"""

import os
import pathlib
import random
import subprocess
import sys

from PIL import Image

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)

INK = "#0a0914"
GRAIN = (
    '<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse">'
    '<circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/>'
    '<circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>'
)
VIG = (
    '<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse">'
    '<stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>'
)
# Text rows, padded, where a bright star would fight the type.
TEXT_ROWS = [(0, 92, 600, 142), (40, 276, 560, 552)]


def stars(seed, n, top=6, bottom=560, clear=TEXT_ROWS, big=False):
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        x, y = rnd.uniform(6, 594), rnd.uniform(top, bottom)
        in_text = any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in clear)
        r = rnd.choice(
            [0.5, 0.6, 0.8, 0.9, 1.0, 1.2] + ([1.5, 1.9] if big and not in_text else [])
        )
        o = rnd.uniform(0.12, 0.32) if in_text else rnd.uniform(0.35, 0.9)
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" fill-opacity="{o:.2f}"/>'
        )
    return "".join(out)


def svg(defs, body):
    return f"""<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>{defs}{GRAIN}{VIG}</defs>
{body}
<rect width="600" height="800" fill="url(#vig)"/>
<rect width="600" height="800" fill="url(#grain)"/>
</svg></body></html>"""


def yes_in_him():
    """Abraham on a hill, his face and one hand lifted to the stars."""
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#05071a"/><stop offset=".55" stop-color="#0f1638"/>'
        '<stop offset=".74" stop-color="#1d2552"/><stop offset=".8" stop-color="#34345f"/></linearGradient>'
        '<radialGradient id="milky" cx="300" cy="230" r="420" gradientUnits="userSpaceOnUse" '
        'gradientTransform="rotate(-28 300 230) translate(0 230) scale(1 .22) translate(0 -230)">'
        '<stop offset="0" stop-color="#8a93c8" stop-opacity=".22"/><stop offset="1" stop-color="#8a93c8" stop-opacity="0"/></radialGradient>'
    )
    abraham = (
        f'<g transform="translate(372 640) scale(1.15)" fill="{INK}">'
        '<circle cx="2" cy="-55" r="6.2"/>'
        '<path d="M-4 -58 Q2 -66 9 -58 L8 -50 Q2 -47 -4 -50Z"/>'  # head cloth
        '<path d="M-8 -48 Q2 -52 11 -47 L14 -24 L17 0 L-16 0 L-12 -26Z"/>'  # robe
        '<path d="M9 -46 L22 -72 L25 -70 L14 -42Z"/>'  # lifted arm
        '<path d="M-6 -44 L-15 -22 L-12 -20 L-3 -38Z"/>'  # staff arm
        f'<path d="M-14 -24 L-18 0 M-14 -24 L-12 -62" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>'
        "</g>"
    )
    body = (
        f'<rect width="600" height="800" fill="url(#sky)"/>'
        f'<rect width="600" height="800" fill="url(#milky)"/>'
        f"{stars(1545, 420, big=True)}"
        '<path d="M0 612 C90 596 170 604 250 610 C340 616 430 598 600 606 V800H0Z" fill="#141530"/>'
        '<path d="M0 690 C120 668 250 642 372 640 C470 639 540 652 600 664 V800H0Z" fill="#0d0c1c"/>'
        f"{abraham}"
    )
    return svg(defs, body)


def great_things():
    """Range after range of mountains, first light low behind them, a road out."""
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#0a0c22"/><stop offset=".48" stop-color="#1a1d45"/>'
        '<stop offset=".64" stop-color="#3a2f5c"/><stop offset=".7" stop-color="#8a5068"/>'
        '<stop offset=".74" stop-color="#e09a6a"/><stop offset=".76" stop-color="#f5c77e"/></linearGradient>'
        '<radialGradient id="glow" cx="300" cy="600" r="320" gradientUnits="userSpaceOnUse" '
        'gradientTransform="translate(0 600) scale(1 .28) translate(0 -600)">'
        '<stop offset="0" stop-color="#ffd38a" stop-opacity=".6"/><stop offset="1" stop-color="#ffd38a" stop-opacity="0"/></radialGradient>'
    )
    ranges = [
        (
            "M0 590 L60 572 L120 584 L190 562 L250 580 L310 566 L380 584 L450 560 L520 578 L600 566 V800H0Z",
            "#5a3e5c",
        ),
        (
            "M0 606 L70 588 L140 602 L220 584 L300 600 L360 590 L440 606 L520 588 L600 600 V800H0Z",
            "#3b2c48",
        ),
        (
            "M0 628 L90 606 L170 622 L250 610 L340 628 L420 612 L510 626 L600 614 V800H0Z",
            "#251d34",
        ),
        ("M0 660 C120 640 240 648 330 654 C430 660 520 644 600 650 V800H0Z", "#151120"),
    ]
    road = (
        '<path d="M300 652 C296 680 270 720 210 800 L392 800 C334 720 306 680 302 652Z" fill="#2a2235" opacity=".9"/>'
        '<path d="M300 652 C298 690 290 740 296 800" stroke="#e6b678" stroke-opacity=".22" stroke-width="2" fill="none"/>'
    )
    body = (
        f'<rect width="600" height="800" fill="url(#sky)"/>{stars(3303, 150, bottom=470)}'
        f'<rect width="600" height="800" fill="url(#glow)"/>'
        + "".join(f'<path d="{d}" fill="{c}"/>' for d, c in ranges)
        + '<path d="M0 700 C150 690 450 700 600 694 V800H0Z" fill="#0c0a14"/>'
        + road
    )
    return svg(defs, body)


def house(
    x, ground, s=1.0, door="#ffcf7d", wall="#14111f", roof="#0b0913", scroll="#f1dfb2"
):
    """A small flat-roofed house, door open and lit, a scroll on the doorpost."""
    return (
        f'<g transform="translate({x} {ground}) scale({s})">'
        '<path d="M-60 -10 L60 -10 L64 0 L-64 0Z" fill="#000" opacity=".25"/>'
        f'<rect x="-58" y="-74" width="116" height="74" fill="{wall}"/>'
        f'<path d="M-66 -74 H66 V-82 H-66Z" fill="{roof}"/>'
        f'<rect x="-8" y="-56" width="28" height="56" fill="{door}"/>'
        '<path d="M-8 -56 L-20 -50 L-20 4 L-8 0Z" fill="#1c1626"/>'  # open door leaf
        f'<rect x="24" y="-44" width="6" height="16" rx="2" fill="{scroll}" transform="rotate(-12 27 -36)"/>'  # mezuzah-like scroll
        f'<rect x="-46" y="-56" width="20" height="16" fill="{door}" opacity=".85"/>'
        '<path d="M-36 -56 V-40 M-46 -48 H-26" stroke="#2a1d1a" stroke-width="2"/>'
        "</g>"
    )


def light_spill(x, ground, w=120, color="#ffcf7d"):
    return (
        f'<path d="M{x - 8} {ground} L{x + 20} {ground} L{x + 20 + w * 0.7} {ground + 90} L{x - 8 - w * 0.15} {ground + 90}Z" '
        f'fill="{color}" opacity=".16"/>'
    )


def hide_it():
    """A house at night on a low hill, its door open and lit."""
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#070a1c"/><stop offset=".6" stop-color="#121a3c"/>'
        '<stop offset=".76" stop-color="#262a52"/></linearGradient>'
        '<radialGradient id="warm" cx="306" cy="620" r="170" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#ffc874" stop-opacity=".38"/><stop offset="1" stop-color="#ffc874" stop-opacity="0"/></radialGradient>'
    )
    body = (
        '<rect width="600" height="800" fill="url(#sky)"/>'
        f"{stars(696, 240)}"
        '<path d="M0 612 C110 600 210 606 300 610 C400 614 500 600 600 606 V800H0Z" fill="#171833"/>'
        '<path d="M0 668 C120 648 220 636 300 634 C400 632 500 648 600 660 V800H0Z" fill="#0e0d1b"/>'
        '<rect width="600" height="800" fill="url(#warm)"/>'
        f"{house(300, 636, 0.95)}{light_spill(301, 636)}"
    )
    return svg(defs, body)


def child(x, feet, s=1.0):
    """A child walking right, a lantern held out in front."""
    return (
        f'<g transform="translate({x} {feet}) scale({s})">'
        '<ellipse cx="4" cy="0" rx="26" ry="5" fill="#000" opacity=".35"/>'
        '<path d="M-6 0 L-3 -26 H5 L9 0Z" fill="#2d2134"/>'
        '<path d="M-14 -60 Q0 -70 14 -60 L18 -24 H-18Z" fill="#3f6fb0"/>'
        '<path d="M10 -56 Q24 -50 30 -40" stroke="#3f6fb0" stroke-width="8" stroke-linecap="round" fill="none"/>'
        '<circle cx="31" cy="-39" r="4" fill="#e3a57a"/>'
        '<path d="M31 -36 V-28" stroke="#2a1d1a" stroke-width="1.6"/>'
        '<rect x="25" y="-28" width="12" height="15" rx="3" fill="#ffd07a"/>'
        '<circle cx="31" cy="-20" r="22" fill="#ffd07a" opacity=".18"/>'
        '<circle cx="0" cy="-74" r="12" fill="#e3a57a"/>'
        '<path d="M-12 -76 Q-10 -90 2 -89 Q14 -88 12 -74 Q6 -82 -2 -81 Q-8 -80 -12 -76Z" fill="#3a2418"/>'
        "</g>"
    )


def hide_it_children():
    """Storybook: a child with a lantern on the path to the lit door, moon low."""
    defs = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#141c48"/><stop offset=".52" stop-color="#263068"/>'
        '<stop offset=".7" stop-color="#4a3f78"/></linearGradient>'
        '<radialGradient id="moonglow" cx="470" cy="590" r="170" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#fff1c4" stop-opacity=".45"/><stop offset="1" stop-color="#fff1c4" stop-opacity="0"/></radialGradient>'
    )
    path = '<path d="M150 800 C190 740 250 700 318 650 L330 650 C290 700 260 750 300 800Z" fill="#c9a86a" opacity=".22"/>'
    body = (
        '<rect width="600" height="800" fill="url(#sky)"/>'
        f"{stars(25, 70)}"
        '<rect width="600" height="800" fill="url(#moonglow)"/>'
        '<circle cx="470" cy="590" r="44" fill="#fff0c2"/>'
        '<path d="M0 606 C120 588 230 596 330 602 C430 608 520 594 600 600 V800H0Z" fill="#2c3a5e"/>'
        '<path d="M0 662 C120 640 230 636 330 640 C430 644 520 656 600 664 V800H0Z" fill="#1b2a3e"/>'
        '<path d="M0 740 C200 724 400 732 600 724 V800H0Z" fill="#132030"/>'
        f"{house(352, 642, 0.9, wall='#3b2f4a', roof='#2a2136')}{path}{child(132, 744, 1.05)}"
    )
    return svg(defs, body)


GROUNDS = {
    "yes-in-him": yes_in_him,
    "great-things": great_things,
    "hide-it-post-it-say-it": hide_it,
    "hide-it-post-it-say-it-children": hide_it_children,
}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for slug in sys.argv[2:] or list(GROUNDS):
        h = OUT / f"{slug}.html"
        h.write_text(GROUNDS[slug]())
        png = OUT / f"{slug}@2x.png"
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
            OUT / f"{slug}.jpg", quality=90
        )
        print("drew", slug)
