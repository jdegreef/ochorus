"""Shared drawing kit for the v2 Originals cover mockups (600x800 SVG grounds)."""

import math
import random

FONTS = (
    "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght,SOFT,WONK@9..144,400..900,0..100,0..1"
    "&family=Anton&family=Cinzel:wght@500..900&family=League+Gothic&family=Josefin+Sans:wght@400..700"
    "&family=DM+Serif+Display:ital@0;1&family=Space+Grotesk:wght@500;700&family=Hanken+Grotesk:wght@500..800&display=swap"
)


def R(seed):
    return random.Random(seed)


def smooth(pts, close=True):
    """Catmull-Rom through pts -> cubic bezier path."""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[0]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += (
            f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
        )
    return d


def ridge(y, amp, waves, seed, jit=3, x0=-20, x1=620, step=24, bottom=820, phase=None):
    r = R(seed)
    ph = r.uniform(0, 6.28) if phase is None else phase
    ph2 = r.uniform(0, 6.28)
    pts = []
    x = x0
    while x <= x1:
        t = (x - x0) / (x1 - x0)
        yy = (
            y
            + amp * math.sin(t * math.pi * waves + ph)
            + amp * 0.35 * math.sin(t * math.pi * waves * 2.7 + ph2)
            + r.uniform(-jit, jit)
        )
        pts.append((x, yy))
        x += step
    return smooth(pts, False) + f" L{x1} {bottom} L{x0} {bottom} Z"


def blob(cx, cy, rx, ry, seed, n=14, jit=0.08):
    r = R(seed)
    pts = [
        (
            cx + rx * (1 + r.uniform(-jit, jit)) * math.cos(a),
            cy + ry * (1 + r.uniform(-jit, jit)) * math.sin(a),
        )
        for a in [i * 2 * math.pi / n for i in range(n)]
    ]
    pts += pts[:3]
    return smooth(pts)[0:] + "Z"


def star(cx, cy, r1, r2, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        rr = r1 if i % 2 == 0 else r2
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}"/>'


def rays(cx, cy, r0, r1, n, width_deg, rot=0):
    out = []
    for i in range(n):
        a = math.radians(rot + i * 360 / n)
        w = math.radians(width_deg / 2)
        p = [
            (cx + r0 * math.cos(a - w), cy + r0 * math.sin(a - w)),
            (cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
            (cx + r0 * math.cos(a + w), cy + r0 * math.sin(a + w)),
        ]
        out.append(
            '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in p) + '"/>'
        )
    return "".join(out)


def lin(id_, *stops, x2=0, y2=1):
    n = len(stops) - 1
    s = "".join(
        f'<stop offset="{i / n:.3f}" stop-color="{c}"/>' for i, c in enumerate(stops)
    )
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def rad(id_, c, o=1, o2=0, cx=0.5, cy=0.5, r=0.5):
    return (
        f'<radialGradient id="{id_}" cx="{cx}" cy="{cy}" r="{r}"><stop offset="0" stop-color="{c}" stop-opacity="{o}"/>'
        f'<stop offset="1" stop-color="{c}" stop-opacity="{o2}"/></radialGradient>'
    )


# Papercut: each layer casts a soft shadow onto the one behind; a fibre texture over all.
PAPER_DEFS = """
<filter id="cut" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="5" stdDeviation="7" flood-color="#1a0f05" flood-opacity=".42"/></filter>
<filter id="cutS" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="3" stdDeviation="3.5" flood-color="#1a0f05" flood-opacity=".45"/></filter>
<filter id="fibre" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="7" result="n"/>
<feColorMatrix in="n" values="0 0 0 0 .5  0 0 0 0 .45  0 0 0 0 .4  0 0 0 -1.6 1.15"/></filter>
<filter id="fibre2" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".035 .9" numOctaves="2" seed="3"/>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -.9 .55"/></filter>
"""


def paper_overlay():
    return (
        '<rect width="600" height="800" filter="url(#fibre)" opacity=".55" style="mix-blend-mode:multiply"/>'
        '<rect width="600" height="800" filter="url(#fibre2)" opacity=".35" style="mix-blend-mode:soft-light"/>'
    )


# Print (riso / screenprint): halftone + grain + overprint.
def halftone(id_, color, size=9, r=3.2, angle=20):
    return (
        f'<pattern id="{id_}" width="{size}" height="{size}" patternUnits="userSpaceOnUse" patternTransform="rotate({angle})">'
        f'<circle cx="{size / 2}" cy="{size / 2}" r="{r}" fill="{color}"/></pattern>'
    )


def lines(id_, color, gap=7, w=2.6, angle=0):
    return (
        f'<pattern id="{id_}" width="{gap}" height="{gap}" patternUnits="userSpaceOnUse" patternTransform="rotate({angle})">'
        f'<rect width="{gap}" height="{w}" fill="{color}"/></pattern>'
    )


GRAIN_DEFS = """
<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="2" seed="11"/>
<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 1.25"/></filter>
<filter id="rough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="3" seed="5" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="7"/></filter>
<filter id="ink" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="9" result="t"/>
<feColorMatrix in="t" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -4.5 3.7" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>
"""


def grain(op=0.35):
    return f'<rect width="600" height="800" filter="url(#grain)" opacity="{op}" style="mix-blend-mode:multiply"/>'


def person(x, y, h, c, robe=True, arm=None, head=None):
    """A simple standing silhouette, feet at (x, y), h tall."""
    s = h / 100
    hr = 10.5 * s
    body = (
        f'<path d="M{x - 14 * s} {y - 4 * s} C{x - 15 * s} {y - 40 * s} {x - 13 * s} {y - 62 * s} {x - 9 * s} {y - 74 * s} L{x + 9 * s} {y - 74 * s} '
        f'C{x + 13 * s} {y - 62 * s} {x + 15 * s} {y - 40 * s} {x + 14 * s} {y - 4 * s} Z"/>'
        if robe
        else f'<path d="M{x - 9 * s} {y - 74 * s} L{x + 9 * s} {y - 74 * s} L{x + 11 * s} {y - 40 * s} L{x + 7 * s} {y} L{x + 2 * s} {y} L{x} {y - 34 * s} L{x - 2 * s} {y} L{x - 7 * s} {y} L{x - 11 * s} {y - 40 * s}Z"/>'
    )
    out = f'<g fill="{c}"><circle cx="{x}" cy="{y - 86 * s}" r="{hr}"/>{body}'
    if arm:
        ax, ay = arm
        out += f'<path d="M{x + 6 * s} {y - 70 * s} L{x + ax * s} {y + ay * s}" stroke="{c}" stroke-width="{7 * s}" stroke-linecap="round"/>'
    return out + "</g>"
