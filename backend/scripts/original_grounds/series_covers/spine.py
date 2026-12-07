"""A Cloud of Praying Witnesses, direction C20: spine and ribbon.

A plain cream page with a band of the book's own colour down the left edge,
like the spine of a cloth binding, a ribbon marker in the book's accent
hanging from the top, and a small emblem for the volume's era in the book's
colour at the foot: Abraham's tent, the mountain where Jesus prayed, the flame
of Pentecost, the martyr's crown, the monastery bell, Luther's fortress, the
altar fire, a missionary ship, the revival torch, the globe and the golden
bowl of Revelation 5:8. Picked by the founder on 2026-12-07 from twenty
mockups (https://claude.ai/artifact/1kuyxtcYH5Vt7QPosPnT17), replacing the
woodcut sunburst.

The `spine` layout in cover-type.css sets the volume's numeral at the top of
the band with the series name running up it, and the title and subtitle in
dark ink on the page. The page right of the band and above the emblem is
plain cream, so the type has it to itself.

Drawn in 300x400 units and scaled by 2 to the 600x800 ground.
"""

from kit import GRAIN_DEFS, grain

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
# The book's colour (the band and the emblem) and its accent (the ribbon and
# the rule under the numeral), as in the mockup.
COLOUR = {
    1: ("#7a2a24", "#e0a743"),
    2: ("#6a3a60", "#e8b85c"),
    3: ("#1f5f5b", "#ee7a3e"),
    4: ("#22345e", "#d4ad4e"),
    5: ("#8a5a17", "#f1d27c"),
    6: ("#45603f", "#e2bb5e"),
    7: ("#363b74", "#f2913e"),
    8: ("#9c4327", "#f3d27f"),
    9: ("#3c4955", "#f0783c"),
    10: ("#226a8c", "#f3c24f"),
    11: ("#5b2f70", "#ecc152"),
}
EMBLEM = {
    1: "tent",
    2: "mount",
    3: "flame",
    4: "crown",
    5: "bell",
    6: "tower",
    7: "altar",
    8: "ship",
    9: "torch",
    10: "globe",
    11: "bowl",
}
PAGE = "#faf6ee"
# The band's width, in the 300-unit drawing: the layout's numeral and series
# sit inside it (22cqw in cover-type.css).
BAND = 66


def _emblem(name, f, g):
    """One emblem in a 100x100 box, filled `f`, with its cut-outs in `g`."""
    return {
        "tent": f'<path d="M50 26 L90 86 H10Z" fill="{f}"/><path d="M50 52 L61 86 H39Z" fill="{g}"/>'
        f'<path d="M80 8 L82.5 15.5 L90 18 L82.5 20.5 L80 28 L77.5 20.5 L70 18 L77.5 15.5Z" fill="{f}"/>',
        "mount": f'<circle cx="34" cy="32" r="12" fill="{f}"/><path d="M2 90 L34 52 L48 66 L68 38 L98 90Z" fill="{f}"/>'
        f'<path d="M68 38 L76 50 L70 48 L66 54 L62 47Z" fill="{g}" opacity=".7"/>',
        "flame": f'<path d="M50 6 C62 28 80 40 76 64 C73 82 61 92 50 92 C39 92 27 82 24 64 C21 46 36 38 40 22 C45 36 50 40 50 40 C53 30 52 18 50 6Z" fill="{f}"/>'
        f'<path d="M50 52 C57 62 63 68 61 77 C59 85 55 88 50 88 C45 88 41 85 39 77 C38 68 45 62 50 52Z" fill="{g}"/>',
        "crown": f'<path d="M12 72 L16 30 L33 52 L50 20 L67 52 L84 30 L88 72Z" fill="{f}"/><rect x="12" y="77" width="76" height="11" rx="2" fill="{f}"/>'
        f'<circle cx="50" cy="60" r="5" fill="{g}"/><circle cx="30" cy="64" r="3.5" fill="{g}"/><circle cx="70" cy="64" r="3.5" fill="{g}"/>',
        "bell": f'<rect x="46" y="4" width="8" height="10" rx="2" fill="{f}"/>'
        f'<path d="M50 12 C68 14 74 30 74 50 C74 64 78 72 88 78 L12 78 C22 72 26 64 26 50 C26 30 32 14 50 12Z" fill="{f}"/>'
        f'<path d="M24 70 H76" stroke="{g}" stroke-width="3"/><circle cx="50" cy="87" r="7" fill="{f}"/>',
        "tower": f'<path d="M22 92 V40 H16 V20 H27 V28 H38 V20 H48 V28 H52 V20 H62 V28 H73 V20 H84 V40 H78 V92Z" fill="{f}"/>'
        f'<path d="M40 92 V74 A10 10 0 0 1 60 74 V92Z" fill="{g}"/><rect x="45" y="44" width="10" height="14" rx="5" fill="{g}"/>',
        "altar": f'<path d="M50 6 C60 20 68 30 64 42 C62 48 56 52 50 52 C44 52 38 48 36 42 C32 30 44 24 46 14 C49 22 50 24 50 24 C52 18 52 12 50 6Z" fill="{f}"/>'
        f'<rect x="14" y="56" width="72" height="9" fill="{f}"/><rect x="22" y="65" width="56" height="27" fill="{f}"/>'
        f'<rect x="22" y="74" width="56" height="3" fill="{g}"/>',
        "ship": f'<rect x="48" y="10" width="4" height="58" fill="{f}"/><path d="M55 14 L86 62 H55Z" fill="{f}"/>'
        f'<path d="M45 22 L18 62 H45Z" fill="{f}"/><path d="M8 68 H92 L80 86 H20Z" fill="{f}"/>'
        f'<path d="M6 94 Q16 88 26 94 T46 94 T66 94 T86 94" stroke="{f}" stroke-width="3" fill="none"/>',
        "torch": f'<path d="M50 4 C61 18 68 26 64 38 C62 44 57 47 50 47 C43 47 38 44 36 38 C32 26 42 20 44 10 C47 18 50 20 50 20 C52 14 52 9 50 4Z" fill="{f}"/>'
        f'<path d="M50 26 C55 32 58 36 56 40 C55 43 53 44 50 44 C47 44 45 43 44 40 C42 36 46 32 50 26Z" fill="{g}"/>'
        f'<path d="M34 50 H66 L59 60 H41Z" fill="{f}"/><path d="M43 62 H57 L53 96 H47Z" fill="{f}"/>',
        "globe": f'<circle cx="50" cy="50" r="40" fill="{f}"/><g fill="none" stroke="{g}" stroke-width="3">'
        '<ellipse cx="50" cy="50" rx="17" ry="40"/><path d="M50 10 V90 M10 50 H90 M15 32 H85 M15 68 H85"/></g>',
        "bowl": f'<g fill="none" stroke="{f}" stroke-width="4" stroke-linecap="round"><path d="M38 48 C30 38 46 32 38 18"/>'
        '<path d="M50 48 C42 36 58 28 50 8"/><path d="M62 48 C54 38 70 32 62 20"/></g>'
        f'<path d="M10 56 H90 C88 76 72 88 50 88 C28 88 12 76 10 56Z" fill="{f}"/><rect x="38" y="88" width="24" height="6" rx="2" fill="{f}"/>'
        f'<path d="M14 63 H86" stroke="{g}" stroke-width="2.5"/>',
    }[name]


def cover(k):
    c, a = COLOUR[k]
    size, cx, cy = 50, 246, 346
    s = (
        f'<rect width="300" height="400" fill="{PAGE}"/>'
        # the band, with a soft fold where it meets the page
        f'<rect width="{BAND}" height="400" fill="{c}"/>'
        f'<rect x="{BAND}" width="5" height="400" fill="#000" opacity=".05"/>'
        f'<rect x="{BAND - 2}" width="2" height="400" fill="#000" opacity=".12"/>'
        # the rule under the numeral
        f'<rect x="21" y="82" width="24" height="2" fill="{a}"/>'
        # the ribbon marker, with its shadow on the page
        '<path d="M243 0 H267 V106 L255 95 L243 106Z" fill="#000" opacity=".08" transform="translate(2 2)"/>'
        f'<path d="M241 0 H265 V104 L253 93 L241 104Z" fill="{a}"/>'
        f'<g transform="translate({cx - size / 2} {cy - size / 2}) scale({size / 100})">{_emblem(EMBLEM[k], c, PAGE)}</g>'
    )
    svg = (
        f'<svg viewBox="0 0 600 800"><defs>{GRAIN_DEFS}</defs>'
        f'<g transform="scale(2)">{s}</g>{grain(0.12)}</svg>'
    )
    return svg, ""
