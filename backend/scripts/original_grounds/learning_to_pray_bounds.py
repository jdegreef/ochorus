"""The ground for *Learning to Pray with E. M. Bounds* (Ochorus Original,
2026-12-06), Vol. 5 of Learning to Pray With: a white frame house among tall
pines in Washington, Georgia, an hour before dawn. One upstairs window is lit,
and the morning star hangs low in the east over the first gray-rose band of
day. Bounds spent his last seventeen years in that town and, his friend Homer
Hodge wrote, "rose at 4 a. m. each day for many years"; the one lit window is
that hour. The volume's sky is cool pre-dawn blue, not the dusk of Vol. 4, and
the scene is outdoors, so it keeps clear of the lamp, book and watch on the
desk of the separate *Key Teachings of E. M. Bounds* cover.

    python3 backend/scripts/original_grounds/learning_to_pray_bounds.py OUTDIR

Drawn as an inline SVG and rendered in headless Chromium at 2x, like the earlier
volumes' grounds (`learning_to_pray.py`, `learning_to_pray_taylor.py`,
`learning_to_pray_murray.py`, `learning_to_pray_wesley.py`): the session that
shipped the book could reach no museum host.

`BookCover` sets the type over this ground, so the composition keeps clear of
where the words fall on the framed cover (byline y102-131, title y203-489,
subtitle y548-604, mark y664-746): the sky behind every text row is a smooth
gradient, the pines and house sit low on the horizon between the subtitle and
the mark, and the mark falls over the dark yard below them. No likeness.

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
SLUG = "learning-to-pray-with-e-m-bounds"

FOOT = 654  # the line of the yard, where the house stands


def land():
    """A low far tree line, then the dark yard falling away to the foot."""
    return (
        f'<path d="M0 {FOOT - 10} C60 {FOOT - 16} 120 {FOOT - 8} 190 {FOOT - 13} '
        f'C280 {FOOT - 19} 380 {FOOT - 9} 470 {FOOT - 14} C530 {FOOT - 17} 570 {FOOT - 10} 600 {FOOT - 12} '
        f'V{FOOT + 4}H0Z" fill="#141c28"/>'
        f'<rect y="{FOOT}" width="600" height="{800 - FOOT}" fill="url(#yard)"/>'
    )


def pine(cx, h, lean=0):
    """A longleaf pine: a tall bare trunk and a few ragged tufts near the top."""
    top = FOOT - h
    out = [
        f'<path d="M{cx - 2.2} {FOOT} L{cx + lean - 1} {top + 6} L{cx + lean + 1} {top + 6} '
        f'L{cx + 2.2} {FOOT} Z" fill="#0b1018"/>'
    ]
    tufts = ((0, 0.02, 1.0), (-0.9, 0.14, 0.8), (0.8, 0.12, 0.85), (-0.3, 0.24, 0.7),
             (0.6, 0.27, 0.6), (-0.7, 0.33, 0.5))
    for dx, dy, k in tufts:
        x = cx + lean * (1 - dy) + dx * 12
        y = top + dy * h
        out.append(
            f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{14 * k:.0f}" ry="{6.5 * k:.0f}" fill="#0d121b"/>'
        )
        if abs(dx) > 0.5:  # a short limb to the side tufts
            out.append(
                f'<path d="M{cx + lean * (1 - dy):.0f} {y + 6:.0f} L{x:.0f} {y + 2:.0f}" '
                f'stroke="#0b1018" stroke-width="1.6"/>'
            )
    return "".join(out)


def pines():
    return "".join(
        pine(cx, h, lean)
        for cx, h, lean in ((50, 112, -3), (94, 90, 2), (136, 72, 0), (462, 80, 2),
                            (506, 106, -2), (556, 94, 3))
    )


def house(x0=182):
    """A plain two-storey frame house with a gabled roof, a deep front porch on
    posts and two chimneys; one upstairs window lit, the rest asleep."""
    w, h = 236, 62
    y = FOOT
    body = f'<rect x="{x0}" y="{y - h}" width="{w}" height="{h}" fill="#3b4656"/>'
    # clapboard lines, faint
    boards = "".join(
        f'<rect x="{x0}" y="{y - h + k}" width="{w}" height=".8" fill="#2f3948" opacity=".7"/>'
        for k in range(5, h, 6)
    )
    roof = (
        f'<path d="M{x0 - 10} {y - h} L{x0 + w / 2} {y - h - 28} L{x0 + w + 10} {y - h} Z" '
        f'fill="#1c2430"/>'
    )
    chimneys = "".join(
        f'<rect x="{cx}" y="{y - h - 34}" width="11" height="24" fill="#2a2228"/>'
        for cx in (x0 + 34, x0 + w - 46)
    )
    # porch roof and posts across the ground floor
    porch = (
        f'<path d="M{x0 - 14} {y - 34} L{x0 + w + 14} {y - 34} L{x0 + w + 8} {y - 28} '
        f'L{x0 - 8} {y - 28} Z" fill="#1a212c"/>'
        + "".join(
            f'<rect x="{x0 - 6 + i * (w + 12) / 6:.0f}" y="{y - 28}" width="3" height="28" fill="#56606f"/>'
            for i in range(7)
        )
        + f'<rect x="{x0 - 8}" y="{y - 3}" width="{w + 16}" height="3" fill="#232a35"/>'
    )
    # the upper storey: five sash windows, the second from the left lit
    upper = []
    for i in range(5):
        wx, wy = x0 + 22 + i * 44, y - h + 7
        if i == 1:
            upper.append(
                f'<rect x="{wx - 8}" y="{wy - 8}" width="32" height="38" fill="#f4c070" '
                f'filter="url(#soft)" opacity=".8"/>'
                f'<rect x="{wx}" y="{wy}" width="14" height="18" fill="url(#lamp)"/>'
                f'<rect x="{wx + 6.5}" y="{wy}" width="1" height="18" fill="#6a4a2a"/>'
                f'<rect x="{wx}" y="{wy + 8.5}" width="14" height="1" fill="#6a4a2a"/>'
            )
        else:
            upper.append(f'<rect x="{wx}" y="{wy}" width="14" height="18" fill="#1a202a"/>')
    # ground floor in the porch shadow: door and dark windows
    lower = f'<rect x="{x0 + w / 2 - 9}" y="{y - 26}" width="18" height="26" fill="#141922"/>' + "".join(
        f'<rect x="{x0 + dx}" y="{y - 24}" width="16" height="20" fill="#151a23"/>'
        for dx in (24, 70, w - 86, w - 40)
    )
    shade = f'<rect x="{x0}" y="{y - 28}" width="{w}" height="28" fill="#0e131b" opacity=".45"/>'
    return roof + chimneys + body + boards + "".join(upper) + lower + shade + porch


HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#070b18"/><stop offset=".36" stop-color="#101a30"/>
  <stop offset=".6" stop-color="#1f3149"/><stop offset=".72" stop-color="#3d526a"/>
  <stop offset=".78" stop-color="#7c7f8e"/><stop offset=".815" stop-color="#b89a96"/></linearGradient>
<radialGradient id="dawn" cx="500" cy="{FOOT}" r="300" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#e6b4a0" stop-opacity=".42"/><stop offset=".5" stop-color="#a08a9c" stop-opacity=".14"/><stop offset="1" stop-color="#a08a9c" stop-opacity="0"/></radialGradient>
<linearGradient id="yard" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#111722"/><stop offset=".4" stop-color="#0a0e16"/><stop offset="1" stop-color="#04060a"/></linearGradient>
<linearGradient id="lamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff4d6"/><stop offset="1" stop-color="#f0ac52"/></linearGradient>
<filter id="soft" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="glint" x="-2" y="-2" width="5" height="5"><feGaussianBlur stdDeviation="2.4"/></filter>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<rect width="600" height="{FOOT}" fill="url(#dawn)"/>
<circle cx="536" cy="168" r="6" fill="#fff8e6" filter="url(#glint)" opacity=".85"/>
<circle cx="536" cy="168" r="1.9" fill="#fffdf6"/>
<circle cx="70" cy="44" r="1" fill="#fff" opacity=".55"/><circle cx="210" cy="78" r=".8" fill="#fff" opacity=".4"/>
<circle cx="380" cy="30" r=".9" fill="#fff" opacity=".5"/><circle cx="30" cy="160" r=".7" fill="#fff" opacity=".35"/>
<circle cx="470" cy="96" r=".7" fill="#fff" opacity=".35"/><circle cx="570" cy="40" r=".8" fill="#fff" opacity=".45"/>
{land()}
{pines()}
{house()}
<ellipse cx="226" cy="{FOOT + 8}" rx="60" ry="7" fill="#e8a24e" opacity=".10" filter="url(#soft)"/>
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
