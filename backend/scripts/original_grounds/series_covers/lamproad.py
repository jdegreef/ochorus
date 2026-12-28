"""A Lamp For The Road (Ochorus Original, ground redrawn 2026-12-28): a 1930s
travel poster in the Brave for God manner, the founder's pick (#12) of thirty
mockups. A traveller with a lit lantern walks a road that winds over warm hills
toward blue mountains under a sunburst (Psalm 119:105, "a light for the road I
travel"). Laid out by the `poster` layout in cover-type.css, teal inks: the title
in condensed capitals on the pale sky top left (so the sun and mountains keep to
the right and below), the subtitle on a ticket at the foot (y ~650-745, which the
road runs under and the traveller stands clear of), the mark in cream on the
dark bottom band.
"""

from bfg import bands, sunburst
from kit import GRAIN_DEFS, grain, person

KEYS = [1]
SLUGS = {1: "a-lamp-for-the-road"}
P, D = "#f4e3c3", "#173a52"


def road():
    # From the bottom edge, winding up to a point on the far hills.
    left = "M150 800 C230 700 380 640 330 560 C300 520 300 500 322 478"
    right = "L330 478 C320 500 336 522 372 560 C440 640 360 720 400 800Z"
    return f'<path d="{left} {right}" fill="#f3d9a6"/>'


def lantern(x, y, s=1):
    """A hand lantern hanging from (x, y), lit."""
    return (
        f'<g transform="translate({x} {y}) scale({s})">'
        f'<path d="M0 0 V14" stroke="{D}" stroke-width="3"/>'
        f'<path d="M-10 14 H10 L16 26 H-16Z" fill="{D}"/>'
        '<rect x="-13" y="26" width="26" height="40" fill="#ffe28a"/>'
        '<path d="M0 34 C6 44 6 52 0 58 C-6 52 -6 44 0 34Z" fill="#e8573c"/>'
        f'<path d="M-13 26 V66 M13 26 V66" stroke="{D}" stroke-width="3"/>'
        f'<rect x="-17" y="66" width="34" height="7" fill="{D}"/>'
        "</g>"
    )


def scene():
    s = bands(0, ["#8fd0c9", "#a3d8cd", "#b9e0d0", "#cfe8d4"], 120)
    s += bands(480, ["#cfe8d4"], 20)
    s += sunburst(452, 330, "#ffffff", 24, 0.3)
    s += '<circle cx="452" cy="330" r="86" fill="#ffd25e"/>'
    # Mountains: a far blue range and one snowy peak.
    s += '<path d="M-20 480 L90 360 L170 430 L300 300 L420 440 L500 380 L620 480 L620 540 L-20 540Z" fill="#3b7f8c"/>'
    s += '<path d="M300 300 L338 344 L314 340 L300 356 L284 340 L262 346Z" fill="#f4efe4"/>'
    s += '<path d="M90 360 L114 386 L96 384 L84 392 L70 382Z" fill="#f4efe4"/>'
    # Warm hills, then the dark foreground bands the ticket and mark sit on.
    s += '<path d="M-20 520 C80 470 180 490 300 500 C420 510 520 468 620 500 L620 820 L-20 820Z" fill="#e8a04a"/>'
    s += '<path d="M-20 580 C100 540 220 560 320 570 C440 580 540 548 620 566 L620 820 L-20 820Z" fill="#d4823a"/>'
    s += bands(650, ["#c4682e", "#a8522a", "#8a4226"], 32)
    s += road()
    # The traveller, staff in the far hand, lantern held out ahead, its light
    # on the road.
    s += '<circle cx="346" cy="580" r="80" fill="#ffd25e" opacity=".22"/>'
    s += '<circle cx="346" cy="580" r="46" fill="#ffe28a" opacity=".35"/>'
    s += person(392, 640, 190, D, arm=(-26, -16))
    s += f'<rect x="420" y="452" width="7" height="192" fill="{D}" transform="rotate(5 423 548)"/>'
    s += lantern(346, 538, 1.0)
    s += '<rect x="0" y="742" width="600" height="60" fill="#1d2b33"/>'
    # Birds, right of the title's last line.
    s += "".join(
        f'<path d="M{x} {y} q8 -7 16 0 q8 -7 16 0" stroke="{D}" stroke-width="3.5" fill="none"/>'
        for x, y in [(236, 262), (280, 240), (300, 280)]
    )
    return s


def cover(k):
    frame = (
        f'<path d="M0 0H600V800H0Z M22 22H578V778H22Z" fill-rule="evenodd" fill="{P}"/>'
        f'<rect x="22" y="22" width="556" height="756" fill="none" stroke="{D}" stroke-width="3"/>'
    )
    svg = f'<svg viewBox="0 0 600 800"><defs>{GRAIN_DEFS}</defs>{scene()}{frame}{grain(0.25)}</svg>'
    return svg, ""
