"""The Catena Commentaries, direction 18: an interlace border.

A pale page in the book's own colour, framed all the way round by a two-strand
braid, one strand in the book's colour and one in gold, woven over and under
like the knotwork borders of the early Gospel books. A gold boss sits on each
corner. In the upper part of the page stands the book's emblem: David's lyre
for the Psalms, a city on a hill with a lamp on its stand for Matthew
(5:14-15), the eagle that has long been John's sign, and the morning star over
Roman arches for Romans (13:12). Picked by the founder from thirty mockups on
2026-12-28 (https://claude.ai/artifact/CL7mRWbEq1tuA14hHWvDFx).

The `interlace` layout in cover-type.css sets "A Catena on" (the edition's
`cover_byline`) as a small italic kicker under the emblem, the book's name
(`cover_title`) large in uncial letters under it, the subtitle under that and
the mark at the foot, all centred inside the braid. Below the emblem (y~400 of
800) the page is plain, so the type has the lower half to itself.
"""

import math

SLUGS = {
    1: "catena-on-the-psalms",
    2: "catena-on-matthew",
    3: "catena-on-john",
    4: "catena-on-romans",
}
KEYS = list(SLUGS)
# (page, the book's colour, a lighter tint of it). The layout's ink for each
# volume (`--v` in cover-type.css) is the book's colour: change both together.
COLOUR = {
    1: ("#ece3f6", "#33224f", "#7a5aa6"),
    2: ("#dcefe4", "#173f31", "#3c8566"),
    3: ("#dde6f6", "#142c57", "#3563ad"),
    4: ("#f5e0dc", "#5e1820", "#b0413c"),
}
GOLD = "#c9a24a"
GOLD_LIGHT = "#ecd08a"

W, H = 600, 800
INSET = 34  # the braid's centre line, from the edge
AMP = 9  # each strand's swing either side of that line
STRAND = 7  # a strand's width


# ── emblems, drawn in a -50..50 box and placed with a transform ──────────────


def lyre(c, sw, accent):
    strings = "".join(
        f'<path d="M{x} -30 L{x} 34" stroke-width="{sw * 0.45}"/>'
        for x in (-12, -6, 0, 6, 12)
    )
    return (
        f'<g fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M-22 34 C-40 20 -40 -6 -28 -22 C-22 -30 -26 -40 -34 -44"/>'
        '<path d="M22 34 C40 20 40 -6 28 -22 C22 -30 26 -40 34 -44"/>'
        f'<path d="M-30 -30 L30 -30"/><path d="M-24 34 L24 34" stroke-width="{sw * 1.6}"/>{strings}</g>'
        f'<circle cx="-34" cy="-44" r="3.5" fill="{accent}"/><circle cx="34" cy="-44" r="3.5" fill="{accent}"/>'
    )


def city(c, sw, accent):
    houses = [(-34, 14, 12), (-20, 4, 14), (-4, -6, 16), (14, 2, 13), (28, 12, 11)]
    out = [
        f'<g fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round">',
        '<path d="M-50 40 C-30 18 -14 10 0 10 C14 10 30 18 50 40"/>',
    ]
    for x, y, w in houses:
        out.append(
            f'<path d="M{x - w / 2} {y + 14} L{x - w / 2} {y} L{x} {y - 9} L{x + w / 2} {y} L{x + w / 2} {y + 14}"/>'
        )
    out.append('<path d="M0 -26 L0 -14"/><path d="M-6 -14 L6 -14"/></g>')
    for x, y, _w in houses:
        out.append(
            f'<rect x="{x - 2}" y="{y + 3}" width="4" height="5" fill="{accent}"/>'
        )
    out.append(
        f'<path d="M0 -40 C4 -34 4 -30 0 -28 C-4 -30 -4 -34 0 -40Z" fill="{accent}"/>'
    )
    return "".join(out)


def eagle(c, sw, accent):
    feathers = []
    for side in (-1, 1):
        for i in range(5):
            x0 = side * (8 + i * 8)
            y0 = -6 - i * 4
            feathers.append(
                f'<path d="M{side * 6} {-2 + i} L{x0 + side * 10} {y0 - 14 + i * 2} L{x0 + side * 4} {y0 + 8}Z"/>'
            )
    return (
        f'<g fill="{c}" stroke="{c}" stroke-width="{sw * 0.5}" stroke-linejoin="round">{"".join(feathers)}'
        '<path d="M-7 -6 L7 -6 L9 18 L0 30 L-9 18Z"/><path d="M-10 22 L0 42 L10 22 L4 26 L0 20 L-4 26Z"/>'
        '<circle cx="0" cy="-14" r="7"/></g>'
        f'<path d="M5 -16 L14 -12 L5 -10Z" fill="{accent}"/><circle cx="2" cy="-15" r="1.4" fill="{accent}"/>'
    )


def star_arches(c, sw, accent):
    pts = []
    for i in range(16):
        r = 18 if i % 2 == 0 else 6
        a = math.pi * i / 8 - math.pi / 2
        pts.append(f"{r * math.cos(a):.1f},{-22 + r * math.sin(a):.1f}")
    arches = "".join(
        f'<path d="M{x - 8} 40 L{x - 8} 22 A8 8 0 0 1 {x + 8} 22 L{x + 8} 40"/>'
        for x in (-32, -16, 0, 16, 32)
    )
    return (
        f'<polygon points="{" ".join(pts)}" fill="{accent}" stroke="{c}" stroke-width="{sw * 0.4}" stroke-linejoin="round"/>'
        f'<g fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round"><path d="M-42 14 L42 14"/>{arches}</g>'
    )


EMBLEM = {1: lyre, 2: city, 3: eagle, 4: star_arches}


# ── the braid ────────────────────────────────────────────────────────────────


def _side(x0, y0, x1, y1, n):
    """Two strands along one side, as (strand, piece) paths, woven: split at
    each peak, so a piece holds exactly one crossing, and at alternate
    crossings the other strand goes over."""
    length = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    nx, ny = -uy, ux
    half = length / n  # crossing to crossing
    pieces = []  # (crossing index, strand, path)
    for k in range(n + 1):
        t0 = max(0.0, (k - 0.5) * half)
        t1 = min(length, (k + 0.5) * half)
        if t1 <= t0:
            continue
        for strand, sign in ((0, 1), (1, -1)):
            pts = []
            steps = 16
            for j in range(steps + 1):
                t = t0 + (t1 - t0) * j / steps
                off = sign * AMP * math.sin(math.pi * t / half)
                pts.append(f"{x0 + ux * t + nx * off:.1f} {y0 + uy * t + ny * off:.1f}")
            pieces.append((k, strand, "M" + " L".join(pts)))
    return pieces


def braid(page, colour, tint):
    strand_ink = {0: colour, 1: GOLD}
    edge = colour
    sides = []
    a, b = INSET, W - INSET
    c, d = INSET, H - INSET
    # Even crossings on every side, so the strands meet the corner bosses alike.
    sides += _side(a, c, b, c, 16)
    sides += _side(b, c, b, d, 22)
    sides += _side(b, d, a, d, 16)
    sides += _side(a, d, a, c, 22)
    out = []
    # At crossing k, strand (k % 2) goes over: draw the under piece first.
    ordered = sorted(sides, key=lambda p: p[0] % 2 != p[1])
    for _k, strand, path in ordered:
        out.append(
            f'<path d="{path}" fill="none" stroke="{edge}" stroke-width="{STRAND + 3}" stroke-linecap="butt"/>'
            f'<path d="{path}" fill="none" stroke="{strand_ink[strand]}" stroke-width="{STRAND}" stroke-linecap="butt"/>'
        )
    # A fine rule inside the braid, and one outside.
    for inset, w in ((INSET - AMP - 9, 1.2), (INSET + AMP + 9, 1.2)):
        out.append(
            f'<rect x="{inset}" y="{inset}" width="{W - 2 * inset}" height="{H - 2 * inset}" fill="none" stroke="{colour}" stroke-width="{w}"/>'
        )
    # Corner bosses over the joins.
    for x, y in ((a, c), (b, c), (a, d), (b, d)):
        out.append(
            f'<rect x="{x - 15}" y="{y - 15}" width="30" height="30" fill="{colour}" transform="rotate(45 {x} {y})"/>'
            f'<circle cx="{x}" cy="{y}" r="9" fill="{GOLD}" stroke="{GOLD_LIGHT}" stroke-width="2"/>'
            f'<circle cx="{x}" cy="{y}" r="3" fill="{page}"/>'
        )
    return "".join(out)


def cover(k):
    page, colour, tint = COLOUR[k]
    defs = (
        '<filter id="vellum" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".75" numOctaves="3" seed="'
        f'{k}"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .10 0"/></filter>'
        '<radialGradient id="light" cx=".5" cy=".36" r=".7"><stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
    )
    s = f'<rect width="{W}" height="{H}" fill="{page}"/><rect width="{W}" height="{H}" fill="url(#light)"/>'
    s += f'<rect width="{W}" height="{H}" filter="url(#vellum)"/>'
    s += braid(page, colour, tint)
    # The emblem in a gold-ringed roundel above the type.
    cx, cy = 300, 236
    s += f'<circle cx="{cx}" cy="{cy}" r="118" fill="#fff" fill-opacity=".38" stroke="{GOLD}" stroke-width="2"/>'
    s += f'<circle cx="{cx}" cy="{cy}" r="110" fill="none" stroke="{tint}" stroke-width="1" stroke-dasharray="2 6"/>'
    s += f'<g transform="translate({cx} {cy}) scale(1.75)">{EMBLEM[k](colour, 3.2 / 1.75, GOLD)}</g>'
    # A small knot of three gold dots between the emblem and the kicker.
    for dx in (-14, 0, 14):
        s += f'<circle cx="{cx + dx}" cy="392" r="{3.4 if dx == 0 else 2.4}" fill="{GOLD}"/>'
    return (
        f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"><defs>{defs}</defs>{s}</svg>',
        "",
    )
