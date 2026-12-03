"""A Cloud of Praying Witnesses, direction: a woodcut sunburst.

Rough paper, black rays breaking over a horizon from a sun cut in one colour,
and a solid black block below: the look of a Reformation-era woodcut. The sun's
colour and the rays' angle change by volume, so the eleven read as one press
run. The `woodcut` layout in cover-type.css sets the series on a paper banner
across the top, the volume's numeral in the sun and the title and subtitle in
paper on the black block.
"""

from kit import GRAIN_DEFS, R, grain, math

SLUGS = {
    1: "the-prayers-jesus-learned",
    2: "jesus-teacher-of-prayer",
    3: "devoted-to-prayer",
    4: "faithful-unto-death",
    5: "seven-times-a-day",
    6: "a-mighty-fortress",
    7: "the-fire-on-the-altar",
    8: "open-your-mouth-wide",
    9: "revival-fires",
    10: "every-tribe-and-tongue",
    11: "golden-bowls",
}
KEYS = list(SLUGS)
SUN = {
    1: "#b3261e",
    2: "#c7861a",
    3: "#2f6b8a",
    4: "#8e2a2a",
    5: "#3c7a3f",
    6: "#24497a",
    7: "#d0632a",
    8: "#2f4f8a",
    9: "#c2421c",
    10: "#1f7a6a",
    11: "#b88a1c",
}
PAPER = "#efe5cf"
INK = "#1d1a17"
CX, CY = 300, 472


def cover(k):
    r = R(70 + k)
    defs = GRAIN_DEFS + (
        '<filter id="paper" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="3" seed="2"/>'
        '<feColorMatrix values="0 0 0 0 .35  0 0 0 0 .3  0 0 0 0 .22  0 0 0 -1.5 1.05"/></filter>'
    )
    s = f'<rect width="600" height="800" fill="{PAPER}"/><rect width="600" height="800" filter="url(#paper)" opacity=".55" style="mix-blend-mode:multiply"/>'
    n = 26
    off = (k % 3 - 1) * 0.5 * math.pi / n
    wedges = ""
    for i in range(0, n, 2):
        a1 = math.pi + i * math.pi / n + off
        a2 = math.pi + (i + 1) * math.pi / n + off
        p = [
            (CX, CY),
            (CX + math.cos(a1) * 900, CY + math.sin(a1) * 900),
            (CX + math.cos(a2) * 900, CY + math.sin(a2) * 900),
        ]
        wedges += (
            '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in p) + '"/>'
        )
    s += f'<g fill="{INK}" filter="url(#rough)">{wedges}</g>'
    # cut lines across the rays, as a block cutter leaves them
    for j in range(5):
        rr = 150 + j * 34 + r.uniform(-4, 4)
        s += f'<path d="M{CX - rr} {CY} A{rr} {rr} 0 0 1 {CX + rr} {CY}" fill="none" stroke="{PAPER}" stroke-width="{2.4 - j * 0.3:.1f}" stroke-dasharray="{20 + j * 9} {9 + j * 3}" opacity=".85"/>'
    s += f'<circle cx="{CX}" cy="{CY}" r="86" fill="{PAPER}"/><circle cx="{CX}" cy="{CY}" r="84" fill="{SUN[k]}" stroke="{INK}" stroke-width="8" filter="url(#rough)"/>'
    s += f'<rect x="-20" y="{CY}" width="640" height="360" fill="{INK}" filter="url(#rough)"/>'
    s += grain(0.25)
    return f'<svg viewBox="0 0 600 800"><defs>{defs}</defs>{s}</svg>', ""
