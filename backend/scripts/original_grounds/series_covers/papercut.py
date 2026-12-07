"""Learning to Pray With, direction Q15: a two-tone paper cut.

A cream page with paper hills cut in the book's own colour and a pale tint of
it, a paper sun in the book's accent, and in front the place the person prayed
in silhouette, a shade darker, with its windows lit in the accent: Müller's
orphan house on Ashley Down, Taylor's junk, the mountains behind Wellington,
the Epworth rectory, Bounds's house among Georgia pines, a Punjab village and
Slessor's house among the palms of Calabar. Each layer casts a soft shadow
upward, as cut paper does. Picked by the founder from round two of the
mockups on 2026-12-06 (https://claude.ai/artifact/2gVG1QmnzLTmH9Zth8YwV7).

The `papercut` layout in cover-type.css sets the series as a small italic
kicker at the top left, the person's name large in the book's colour under it,
the subtitle under that, the volume's numeral in the sun and the mark on the
dark ground in front. Above the sun (y~356 of 800) the page is plain cream,
so the type has the top of the cover to itself. No likeness.

Drawn in 300x400 units and scaled by 2 to the 600x800 ground.
"""

from kit import R

SLUGS = {
    1: "learning-to-pray-with-george-muller",
    2: "learning-to-pray-with-hudson-taylor",
    3: "learning-to-pray-with-andrew-murray",
    4: "learning-to-pray-with-susanna-wesley",
    5: "learning-to-pray-with-e-m-bounds",
    6: "learning-to-pray-with-praying-hyde",
    7: "learning-to-pray-with-mary-slessor",
}
KEYS = list(SLUGS)
# The book's colour and its accent (the sun and the lit windows). The layout's
# ink for each volume (`--v` in cover-type.css) is this colour, darkened for
# contrast on cream where it is too light (sage, ochre, slate): change both.
COLOUR = {
    1: ("#2c4a72", "#e0a640"),
    2: ("#a33a2c", "#f0b25a"),
    3: ("#4b6e4e", "#e8c15a"),
    4: ("#6b4675", "#e9b86a"),
    5: ("#2d6470", "#f1c46a"),
    6: ("#b8692a", "#ffd27a"),
    7: ("#5f6a2c", "#f4c35c"),
}
PLACE = {
    1: "orphan",
    2: "ship",
    3: "mount",
    4: "rectory",
    5: "pines",
    6: "village",
    7: "forest",
}
PAPER = "#f4eee2"


def mix(a, b, t):
    pa = [int(a[i : i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb, strict=True))


def palm(x, y, h, f, lean=6):
    tx, ty = x + lean, y - h
    s = (
        f'<path d="M{x} {y} Q{x + lean * 1.6:.1f} {y - h / 2:.1f} {tx} {ty}" stroke="{f}" '
        f'stroke-width="{h / 22:.1f}" fill="none"/>'
    )
    for dx, dy in ((-1, 0.2), (-1, -0.5), (1, -0.5), (1, 0.2), (0, -1)):
        ex, ey = tx + dx * h * 0.42, ty + dy * h * 0.22 + h * 0.12
        s += (
            f'<path d="M{tx} {ty} Q{tx + dx * h * 0.25:.1f} {ty - h * 0.18 + dy * 4:.1f} {ex:.1f} {ey:.1f} '
            f'Q{tx + dx * h * 0.22:.1f} {ty - h * 0.06:.1f} {tx} {ty}Z" fill="{f}"/>'
        )
    return s


def pine(x, y, h, f):
    pts = [
        (x, y - h),
        (x + h * 0.22, y - h * 0.55),
        (x + h * 0.1, y - h * 0.55),
        (x + h * 0.3, y - h * 0.2),
        (x + h * 0.12, y - h * 0.2),
        (x + h * 0.34, y),
        (x - h * 0.34, y),
        (x - h * 0.12, y - h * 0.2),
        (x - h * 0.3, y - h * 0.2),
        (x - h * 0.1, y - h * 0.55),
        (x - h * 0.22, y - h * 0.55),
    ]
    return (
        '<path d="M'
        + " L".join(f"{a:.1f} {b:.1f}" for a, b in pts)
        + f'Z" fill="{f}"/>'
    )


def place(k, f, w, base):
    """The book's place in silhouette, standing on a ground from `base` down."""
    m, r, s = PLACE[k], R(k * 7 + 1), ""
    if m == "orphan":
        s = (
            f'<path d="M30 {base} V{base - 44} L60 {base - 60} L240 {base - 60} L270 {base - 44} V{base}Z '
            f'M128 {base - 60} L150 {base - 80} L172 {base - 60}Z" fill="{f}"/>'
            f'<rect x="146" y="{base - 96}" width="8" height="18" fill="{f}"/>'
        )
        for i in range(11):
            for j in range(2):
                op = 0.95 if r.random() > 0.45 else 0.18
                s += f'<rect x="{44 + i * 20}" y="{base - 40 + j * 18}" width="6" height="10" fill="{w}" opacity="{op}"/>'
    elif m == "ship":
        s = (
            f'<path d="M108 {base - 4} L196 {base - 6} L184 {base + 8} L118 {base + 8}Z" fill="{f}"/>'
            f'<path d="M134 {base - 6} L130 {base - 72} L166 {base - 60} L164 {base - 6}Z '
            f'M170 {base - 6} L170 {base - 46} L192 {base - 38} L190 {base - 6}Z" fill="{f}"/>'
            f'<circle cx="186" cy="{base - 10}" r="2.4" fill="{w}"/>'
        )
    elif m == "mount":
        s = (
            f'<path d="M0 {base - 26} L46 {base - 78} L80 {base - 44} L128 {base - 104} L176 {base - 50} '
            f'L212 {base - 80} L262 {base - 36} L300 {base - 58} V{base} H0Z" fill="{f}" opacity=".55"/>'
            f'<path d="M0 {base - 8} Q80 {base - 34} 150 {base - 18} T300 {base - 20} V{base} H0Z" fill="{f}"/>'
            f'<rect x="200" y="{base - 30}" width="26" height="14" fill="{f}"/>'
            f'<path d="M196 {base - 30} L213 {base - 42} L230 {base - 30}Z" fill="{f}"/>'
            f'<rect x="210" y="{base - 26}" width="5" height="6" fill="{w}"/>'
        )
    elif m == "rectory":
        s = (
            f'<rect x="62" y="{base - 56}" width="108" height="56" fill="{f}"/>'
            f'<path d="M56 {base - 56} L116 {base - 90} L176 {base - 56}Z" fill="{f}"/>'
            f'<rect x="72" y="{base - 96}" width="10" height="26" fill="{f}"/>'
            f'<rect x="150" y="{base - 94}" width="10" height="26" fill="{f}"/>'
            f'<rect x="206" y="{base - 104}" width="34" height="104" fill="{f}"/>'
            f'<path d="M204 {base - 104} h38 v-8 h-6 v-6 h-6 v6 h-14 v-6 h-6 v6 h-6Z" fill="{f}"/>'
        )
        for i, (x, yy) in enumerate(
            ((76, 32), (100, 32), (132, 32), (152, 32), (76, 16), (152, 16))
        ):
            op = 0.95 if i in (2, 4) else 0.2
            s += f'<rect x="{x}" y="{base - yy - 12}" width="9" height="12" fill="{w}" opacity="{op}"/>'
    elif m == "pines":
        for x, h in ((30, 120), (70, 90), (232, 128), (272, 96), (200, 70)):
            s += pine(x, base + 2, h, f)
        s += (
            f'<rect x="110" y="{base - 34}" width="58" height="34" fill="{f}"/>'
            f'<path d="M104 {base - 34} L139 {base - 56} L174 {base - 34}Z" fill="{f}"/>'
            f'<rect x="122" y="{base - 24}" width="9" height="11" fill="{w}"/>'
        )
    elif m == "village":
        for x, ww, h in (
            (40, 46, 40),
            (86, 30, 32),
            (150, 40, 52),
            (198, 54, 36),
            (238, 34, 44),
        ):
            op = 0.95 if x == 150 else 0.2
            s += (
                f'<rect x="{x}" y="{base - h}" width="{ww}" height="{h}" fill="{f}"/>'
                f'<rect x="{x + ww * 0.35:.1f}" y="{base - h * 0.6:.1f}" width="6" height="9" fill="{w}" opacity="{op}"/>'
            )
        s += palm(26, base, 96, f, -4) + palm(276, base, 80, f, 5)
    elif m == "forest":
        s = (
            palm(40, base, 120, f, -8)
            + palm(80, base, 86, f, 6)
            + palm(250, base, 130, f, 7)
            + palm(214, base, 76, f, -5)
            + f'<path d="M110 {base} V{base - 30} H186 V{base}Z" fill="{f}"/>'
            f'<path d="M100 {base - 28} L148 {base - 66} L196 {base - 28}Z" fill="{f}"/>'
            f'<rect x="141" y="{base - 22}" width="13" height="22" fill="{w}"/>'
        )
    return s + f'<rect x="0" y="{base}" width="300" height="{400 - base}" fill="{f}"/>'


def hills(k, cols, ys):
    r = R(k * 9)
    out = ""
    for c, y in zip(cols, ys, strict=True):
        a, cc, d = y - r.random() * 30, y - r.random() * 40, y - r.random() * 20
        out += (
            f'<path d="M0 {y} C60 {a:.1f} 110 {cc:.1f} 160 {y - 10} S260 {d:.1f} 300 {y - 6} V400 H0Z" '
            f'fill="{c}" filter="url(#lift)"/>'
        )
    return out


def cover(k):
    c, a = COLOUR[k]
    pale = mix(c, "#ffffff", 0.5)
    defs = (
        '<filter id="lift" x="-5%" y="-10%" width="110%" height="120%">'
        '<feDropShadow dx="0" dy="-2" stdDeviation="2.5" flood-opacity=".25"/></filter>'
    )
    s = (
        f'<rect width="300" height="400" fill="{PAPER}"/>'
        f'<circle cx="76" cy="208" r="30" fill="{a}" filter="url(#lift)"/>'
        + hills(k, [pale, c, pale], [232, 268, 304])
        + f'<g filter="url(#lift)">{place(k, mix(c, "#000000", 0.35), a, 344)}</g>'
    )
    return (
        f'<svg viewBox="0 0 600 800"><defs>{defs}</defs><g transform="scale(2)">{s}</g></svg>',
        "",
    )
