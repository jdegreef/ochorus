"""The ground for *Learning to Pray with Mary Slessor* (Ochorus Original,
2026-12-06), Vol. 7 of Learning to Pray With: a mud-walled mission house with an
iron roof in a forest clearing on the Enyong Creek, at night. Its doorway and
one window are lit; oil palms and the dark forest stand round the clearing, a
young moon hangs over it, and a fallen log lies in the lamplight in front. Mary
Slessor's last houses at Use and Ikpe had "rough reddish-brown mud walls, a
cement floor, and an iron roof," and she wrote her testimony to answered prayer
"sitting alone here on a log among a company of natives." The forest night
keeps this volume apart from the river painting (Church's *La Magdalena*) on
the separate *Portraits of Courage – Mary Slessor* biography, and from the
dusk, pre-dawn and sunrise skies of Vols. 4-6.

    python3 backend/scripts/original_grounds/learning_to_pray_slessor.py OUTDIR

Drawn as an inline SVG and rendered in headless Chromium at 2x, like the earlier
volumes' grounds (`learning_to_pray.py` … `learning_to_pray_bounds.py`): the
session that shipped the book could reach no museum host.

`BookCover` sets the type over this ground, so the composition keeps clear of
where the words fall on the framed cover (byline y102-131, title y203-489,
subtitle y548-604, mark y664-746): the sky behind every text row is a smooth
gradient, the moon sits between the byline and the title, every tree, palm and
roof stays below y605, and the mark falls over the dark clearing. No likeness.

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
CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
SLUG = "learning-to-pray-with-mary-slessor"

FOOT = 672  # the floor of the clearing, where the house stands
TOP = 608  # nothing on the ground rises above this line


def forest():
    """The far wall of forest round the clearing: a ragged canopy, two layers."""
    rnd = random.Random(7)
    back, front = [], []
    for layer, (base, amp, step, fill) in enumerate(
        ((TOP + 22, 12, 26, "#0c1a17"), (TOP + 38, 10, 20, "#08120f"))
    ):
        pts = [f"M0 {FOOT}", f"L0 {base}"]
        x = 0
        while x < 600:
            nx = min(600, x + step + rnd.randint(-6, 8))
            peak = base - rnd.randint(2, amp)
            pts.append(f"Q{(x + nx) / 2:.0f} {peak - 8} {nx} {base - rnd.randint(0, 5)}")
            x = nx
        pts.append(f"L600 {FOOT}Z")
        (back if layer == 0 else front).append(f'<path d="{" ".join(pts)}" fill="{fill}"/>')
    return "".join(back + front)


def palm(cx, crown, lean=0.0, k=1.0):
    """An oil palm: a slim curved trunk and a crown of drooping fronds."""
    tx, ty = cx + lean, crown
    out = [
        f'<path d="M{cx - 2.6 * k:.1f} {FOOT} Q{cx + lean * 0.3:.1f} {(FOOT + ty) / 2:.0f} '
        f'{tx - 1.2 * k:.1f} {ty} L{tx + 1.2 * k:.1f} {ty} Q{cx + lean * 0.3 + 3:.1f} '
        f'{(FOOT + ty) / 2:.0f} {cx + 2.6 * k:.1f} {FOOT}Z" fill="#050b09"/>'
    ]
    for ang in (-170, -145, -120, -95, -70, -40, -12, 12):
        a = math.radians(ang)
        ln = (30 + 6 * math.cos(a * 2)) * k
        ex, ey = tx + ln * math.cos(a), ty + ln * math.sin(a) * 0.45 + ln * 0.42
        mx, my = tx + ln * 0.55 * math.cos(a), ty + ln * 0.55 * math.sin(a) * 0.45 - 2
        out.append(
            f'<path d="M{tx:.1f} {ty:.1f} Q{mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}" '
            f'stroke="#050b09" stroke-width="{3.2 * k:.1f}" fill="none" stroke-linecap="round"/>'
        )
    return "".join(out)


def palms():
    return "".join(
        palm(cx, cr, lean, k)
        for cx, cr, lean, k in ((38, TOP + 8, 6, 1.0), (92, TOP + 20, -5, 0.85),
                                (512, TOP + 16, 4, 0.9), (566, TOP + 4, -7, 1.05))
    )


def house(x0=212):
    """A long low house of red-brown mud under an iron roof, with a verandah on
    posts; the open doorway and one window lit by a lamp inside."""
    w, h = 176, 30
    y = FOOT
    walls = f'<rect x="{x0}" y="{y - h}" width="{w}" height="{h}" fill="#3a2620"/>'
    # the iron roof: a low hip, pale with moonlight, faint corrugations
    roof = (
        f'<path d="M{x0 - 16} {y - h + 2} L{x0 + 26} {TOP + 6} L{x0 + w - 26} {TOP + 6} '
        f'L{x0 + w + 16} {y - h + 2} Z" fill="url(#iron)"/>'
        + "".join(
            f'<rect x="{x0 - 12 + i * 8}" y="{TOP + 8}" width=".8" height="{y - h - TOP - 6}" '
            f'fill="#0f1716" opacity=".35"/>'
            for i in range(1, (w + 24) // 8)
        )
    )
    door_x = x0 + 66
    lit = (
        f'<rect x="{door_x - 14}" y="{y - 32}" width="46" height="40" fill="#f2b35e" '
        f'filter="url(#soft)" opacity=".55"/>'
        f'<rect x="{door_x}" y="{y - 24}" width="16" height="24" fill="url(#lamp)"/>'
        f'<rect x="{x0 + 120}" y="{y - 21}" width="14" height="10" fill="url(#lamp)" opacity=".85"/>'
        f'<rect x="{x0 + 126.5}" y="{y - 21}" width="1" height="10" fill="#5a3a22"/>'
    )
    dark = f'<rect x="{x0 + 26}" y="{y - 21}" width="14" height="10" fill="#140d0b"/>'
    shade = f'<rect x="{x0}" y="{y - h}" width="{w}" height="7" fill="#000" opacity=".4"/>'
    posts = "".join(
        f'<rect x="{x0 - 10 + i * (w + 20) / 7:.0f}" y="{y - h + 2}" width="2.4" height="{h - 2}" fill="#1a120e"/>'
        for i in range(8)
    )
    step = f'<rect x="{x0 - 12}" y="{y - 2}" width="{w + 24}" height="3" fill="#4a3a30"/>'
    return walls + dark + lit + shade + roof + posts + step


def log_and_spill():
    """Lamplight spilling across the clearing onto a fallen log."""
    return (
        f'<ellipse cx="290" cy="{FOOT + 22}" rx="120" ry="18" fill="#e09a4a" opacity=".16" filter="url(#soft)"/>'
        f'<path d="M150 {FOOT + 34} Q200 {FOOT + 26} 262 {FOOT + 30} L264 {FOOT + 40} '
        f'Q200 {FOOT + 38} 152 {FOOT + 44} Z" fill="#20140e"/>'
        f'<path d="M156 {FOOT + 33} Q205 {FOOT + 26} 260 {FOOT + 30}" stroke="#7a5232" '
        f'stroke-width="1.4" fill="none" opacity=".7"/>'
        f'<ellipse cx="263" cy="{FOOT + 35}" rx="3.5" ry="5" fill="#5a3a24"/>'
    )


def fireflies():
    rnd = random.Random(3)
    return "".join(
        f'<circle cx="{rnd.randint(20, 580)}" cy="{rnd.randint(FOOT - 40, FOOT + 50)}" '
        f'r="{rnd.choice((0.9, 1.1, 1.3))}" fill="#e8f0a0" opacity="{rnd.choice((0.45, 0.6, 0.75))}"/>'
        for _ in range(16)
    )


def stars():
    rnd = random.Random(11)
    out = []
    for _ in range(26):
        x, y = rnd.randint(8, 592), rnd.randint(8, 190)
        if 120 <= x <= 480 and 95 <= y <= 140:
            continue  # leave the byline row clean
        out.append(f'<circle cx="{x}" cy="{y}" r="{rnd.choice((0.6, 0.8, 1.0))}" '
                   f'fill="#fff" opacity="{rnd.choice((0.3, 0.45, 0.6))}"/>')
    return "".join(out)


def moon(cx=468, cy=164, r=15):
    """A young moon: a lit disc with a darker disc offset over it."""
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r * 2.6:.0f}" fill="#cfe0d6" opacity=".08" filter="url(#soft)"/>'
        f'<mask id="crescent"><rect width="600" height="800" fill="#fff"/>'
        f'<circle cx="{cx + 7}" cy="{cy - 4}" r="{r}" fill="#000"/></mask>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#f6f2dc" mask="url(#crescent)"/>'
    )


HTML = f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#03080b"/><stop offset=".35" stop-color="#0a1719"/>
  <stop offset=".62" stop-color="#132a2a"/><stop offset=".72" stop-color="#1f3b38"/>
  <stop offset=".78" stop-color="#2d4a43"/><stop offset=".84" stop-color="#1b2c28"/></linearGradient>
<radialGradient id="glow" cx="468" cy="164" r="420" gradientUnits="userSpaceOnUse">
  <stop offset="0" stop-color="#9fc0b4" stop-opacity=".10"/><stop offset="1" stop-color="#9fc0b4" stop-opacity="0"/></radialGradient>
<linearGradient id="ground" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#140f0b"/><stop offset=".35" stop-color="#0b0807"/><stop offset="1" stop-color="#030303"/></linearGradient>
<linearGradient id="iron" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5f6e6a"/><stop offset="1" stop-color="#2f3836"/></linearGradient>
<linearGradient id="lamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff1cc"/><stop offset="1" stop-color="#ec9f45"/></linearGradient>
<filter id="soft" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="7"/></filter>
<radialGradient id="vig" cx="300" cy="420" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".38"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<rect width="600" height="{FOOT}" fill="url(#glow)"/>
{stars()}
{moon()}
{forest()}
<rect y="{FOOT}" width="600" height="{800 - FOOT}" fill="url(#ground)"/>
{palms()}
{house()}
{log_and_spill()}
{fireflies()}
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
