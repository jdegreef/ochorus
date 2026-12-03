"""The ground for *Learning to Pray with Susanna Wesley* (Ochorus Original,
2026-12-03), Vol. 4 of Learning to Pray With: the brick rectory at Epworth at
dusk in the flat Lincolnshire country, its kitchen window lit along the ground
floor, a dyke in the foreground holding the last of the sky. The rectory was
rebuilt in brick after the fire of 1709, and in the winter of 1711-12 its
kitchen filled with neighbors on Sunday evenings; the lit kitchen is that
gathering, and the evening star is Susanna's "kind interval".

    python3 backend/scripts/original_grounds/learning_to_pray_wesley.py OUTDIR

Drawn as an inline SVG and rendered in headless Chromium at 2x, like the earlier
volumes' grounds (`learning_to_pray.py`, `learning_to_pray_taylor.py`,
`learning_to_pray_murray.py`): the session that shipped the book could reach no
museum host. A public-domain print of the old rectory would be the natural
level-up (a CURATED entry plus a two-line diff in ``ORIGINAL_GROUND``).

`BookCover` sets the type over this ground, so the composition keeps clear of
where the words fall on the framed cover (byline y102-131, title y203-489,
subtitle y548-604, mark y664-746): the sky behind every text row is a smooth
gradient, the rectory and its trees sit low on the horizon between the subtitle
and the mark, and the mark falls over the dark field and the dyke below them.
No likeness.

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
SLUG = "learning-to-pray-with-susanna-wesley"

FOOT = 652  # the flat horizon, where the rectory stands


def land():
    """The level fen country: a faint far line of hedges, then the dark field."""
    return (
        f'<path d="M0 {FOOT - 6} C80 {FOOT - 9} 150 {FOOT - 5} 230 {FOOT - 8} '
        f'C330 {FOOT - 11} 430 {FOOT - 5} 600 {FOOT - 8} V{FOOT + 4}H0Z" fill="#2a2630"/>'
        f'<rect y="{FOOT}" width="600" height="{800 - FOOT}" fill="url(#field)"/>'
    )


def dyke():
    """A drainage dyke running in from the right, holding the last of the sky."""
    return (
        f'<path d="M600 {FOOT + 26} C500 {FOOT + 38} 420 {FOOT + 60} 350 {FOOT + 92} '
        f"C290 {FOOT + 120} 240 {FOOT + 140} 200 800 L262 800 C300 {FOOT + 146} 350 {FOOT + 120} "
        f'410 {FOOT + 92} C470 {FOOT + 66} 530 {FOOT + 50} 600 {FOOT + 44} Z" fill="url(#water)"/>'
    )


def trees():
    """Elms either side of the rectory, dark against the dusk: a trunk and a
    loose crown of overlapping lobes."""
    out = []
    for cx, h, r in ((116, 74, 30), (80, 54, 22), (470, 68, 28), (508, 48, 19)):
        top = FOOT - h
        out.append(
            f'<path d="M{cx - 2} {FOOT} L{cx - 1} {top + h * 0.45:.0f} L{cx + 1} {top + h * 0.45:.0f} '
            f'L{cx + 2} {FOOT} Z" fill="#16131a"/>'
        )
        for dx, dy, k in ((0, 0.28, 1.0), (-0.55, 0.45, 0.7), (0.55, 0.42, 0.72), (-0.2, 0.12, 0.6), (0.3, 0.18, 0.62)):
            out.append(
                f'<ellipse cx="{cx + dx * r:.0f}" cy="{top + dy * h:.0f}" rx="{r * k * 0.8:.0f}" '
                f'ry="{h * 0.26 * k:.0f}" fill="#19161f"/>'
            )
    return "".join(out)


def rectory(x0=190):
    """A plain two-storey brick house with attic, hipped roof and two chimneys;
    the kitchen window lit along the ground floor."""
    w, h = 220, 60
    y = FOOT
    body = f'<rect x="{x0}" y="{y - h}" width="{w}" height="{h}" fill="#3a2a2a"/>'
    roof = (
        f'<path d="M{x0 - 8} {y - h} L{x0 + 30} {y - h - 30} L{x0 + w - 30} {y - h - 30} '
        f'L{x0 + w + 8} {y - h} Z" fill="#241c22"/>'
    )
    chimneys = "".join(
        f'<rect x="{cx}" y="{y - h - 44}" width="12" height="20" fill="#2a2024"/>'
        for cx in (x0 + 40, x0 + w - 52)
    )
    dormers = "".join(
        f'<path d="M{dx - 9} {y - h - 8} L{dx} {y - h - 18} L{dx + 9} {y - h - 8} Z" fill="#2c2228"/>'
        f'<rect x="{dx - 5}" y="{y - h - 9}" width="10" height="8" fill="#1d1820"/>'
        for dx in (x0 + 80, x0 + w - 80)
    )
    # the upper storey: dark sash windows
    upper = "".join(
        f'<rect x="{x0 + 18 + i * 40}" y="{y - h + 8}" width="14" height="18" fill="#1f1a20"/>'
        for i in range(5)
    )
    door = f'<rect x="{x0 + w / 2 - 8}" y="{y - 24}" width="16" height="24" fill="#1a1519"/>'
    # the ground floor: the kitchen (left of the door) lit, the parlor dark
    lit = []
    for lx in (x0 + 18, x0 + 58):
        ly = y - 26
        lit.append(
            f'<rect x="{lx - 6}" y="{ly - 6}" width="26" height="30" fill="#f2b45a" filter="url(#soft)" opacity=".75"/>'
            f'<rect x="{lx}" y="{ly}" width="14" height="18" fill="url(#lamp)"/>'
            f'<rect x="{lx + 6.5}" y="{ly}" width="1" height="18" fill="#6a4a2a"/>'
            f'<rect x="{lx}" y="{ly + 8.5}" width="14" height="1" fill="#6a4a2a"/>'
        )
    dark = "".join(
        f'<rect x="{x0 + dx}" y="{y - 26}" width="14" height="18" fill="#1f1a20"/>'
        for dx in (w - 72, w - 32)
    )
    # warm light spilling onto the ground before the kitchen
    spill = (
        f'<ellipse cx="{x0 + 45}" cy="{y + 10}" rx="70" ry="10" fill="#e8a24e" '
        f'opacity=".28" filter="url(#soft)"/>'
    )
    return roof + chimneys + dormers + body + upper + door + "".join(lit) + dark + spill


HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0f1022"/><stop offset=".35" stop-color="#1f1e38"/>
  <stop offset=".58" stop-color="#3f3550"/><stop offset=".7" stop-color="#7a5662"/>
  <stop offset=".78" stop-color="#c58463"/><stop offset=".815" stop-color="#e2a56a"/></linearGradient>
<radialGradient id="afterglow" cx="430" cy="{FOOT}" r="320" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#f3b46e" stop-opacity=".5"/><stop offset=".45" stop-color="#e09a68" stop-opacity=".16"/><stop offset="1" stop-color="#e09a68" stop-opacity="0"/></radialGradient>
<linearGradient id="field" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c1820"/><stop offset=".35" stop-color="#121016"/><stop offset="1" stop-color="#07060a"/></linearGradient>
<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b9806a" stop-opacity=".55"/><stop offset=".5" stop-color="#5a4458" stop-opacity=".45"/><stop offset="1" stop-color="#2a2236" stop-opacity=".5"/></linearGradient>
<linearGradient id="lamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff4d6"/><stop offset="1" stop-color="#f0ac52"/></linearGradient>
<filter id="soft" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="glint" x="-2" y="-2" width="5" height="5"><feGaussianBlur stdDeviation="2.2"/></filter>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<rect width="600" height="{FOOT}" fill="url(#afterglow)"/>
<circle cx="520" cy="66" r="5" fill="#fff3d6" filter="url(#glint)" opacity=".8"/>
<circle cx="520" cy="66" r="1.6" fill="#fffaf0"/>
<circle cx="64" cy="48" r=".9" fill="#fff" opacity=".45"/><circle cx="560" cy="170" r=".8" fill="#fff" opacity=".35"/><circle cx="36" cy="190" r=".7" fill="#fff" opacity=".3"/>
{land()}
{dyke()}
{trees()}
{rectory()}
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
