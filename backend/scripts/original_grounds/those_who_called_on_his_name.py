"""The grounds for Those Who Called on His Name, books 3 to 18 (2026-12-25).

RETIRED 2026-12-26: the series now wears worded leather covers, drawn by
`frontend/scripts/those-who-called-covers.mjs`. Kept as the receipt for the scenes.

    python3 backend/scripts/original_grounds/those_who_called_on_his_name.py OUTDIR [SLUG ...]

One small scene from each book, drawn in the same hand: a night or half-light
sky, a horizon low on the cover, and one lit thing. Books 1 and 2 have
generators of their own (walking_with_god_in_genesis.py and
from_the_river_to_the_mountain.py), and this file continues their look. No
scene has a likeness.

`BookCover` sets white type over these grounds, so every scene keeps clear of
where the words fall on the framed English cover: byline y102-131, title
y284-463, subtitle y457-556, mark y664-747 (x232-368). What is drawn behind the
type is only a shade off the sky.

CHROME defaults to macOS Chrome; set CHROME to any Chromium binary elsewhere.
"""
import math
import os
import pathlib
import random
import subprocess
import sys

from PIL import Image

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# Text rows on the framed cover, padded, where no star may fall.
KEEP_CLEAR = [(0, 88, 600, 145), (40, 236, 560, 560)]


def stars(seed, n=90, bottom=330):
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        x, y = rnd.uniform(6, 594), rnd.uniform(6, bottom)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in KEEP_CLEAR):
            continue
        r = rnd.choice([0.6, 0.8, 1.0, 1.0, 1.3, 1.7])
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" fill-opacity="{rnd.uniform(.3, .85):.2f}"/>')
    return "".join(out)


def path(d, fill, opacity=1, extra=""):
    return f'<path d="{d}" fill="{fill}" fill-opacity="{opacity}" {extra}/>'


def line(d, stroke, width=2, opacity=1):
    return (f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-opacity="{opacity}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def rect(x, y, w, h, fill, opacity=1, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" fill-opacity="{opacity}" {extra}/>'


def glow(x, y, r, colour="#ffc46a", opacity=0.75):
    """A soft light: one radial gradient, with an id of its own."""
    key = f"g{int(x)}_{int(y)}_{int(r)}"
    return (f'<radialGradient id="{key}" cx="{x}" cy="{y}" r="{r}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{colour}" stop-opacity="{opacity}"/>'
            f'<stop offset=".35" stop-color="{colour}" stop-opacity="{opacity * .35:.2f}"/>'
            f'<stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{key})"/>')


def shimmer(x, y, colour):
    """Low sun on water: short bright strokes, wider and fainter as they come near."""
    rnd = random.Random(int(x))
    return "".join(line(f"M{x + rnd.uniform(-9, 9) - w:.1f} {y + i * 9} h{2 * w}", colour, 2.4, round(.62 - i * .055, 2))
                   for i, w in enumerate((44, 30, 38, 22, 32, 17, 26, 14, 19, 9)))


def flame(x, y, h):
    """A single flame standing on (x, y)."""
    def tongue(height, width, colour):
        return (f'<path d="M{x} {y} C{x - width} {y - height * .25:.1f} {x - width * .7:.1f} {y - height * .6:.1f} {x + width * .1:.1f} {y - height} '
                f'C{x + width * .3:.1f} {y - height * .6:.1f} {x + width} {y - height * .3:.1f} {x} {y}Z" fill="{colour}"/>')
    return tongue(h, h * .42, "#f0883a") + tongue(h * .68, h * .28, "#ffcf73") + tongue(h * .36, h * .16, "#fff3cf")


def palm(x, y, h, colour):
    out = line(f"M{x} {y} Q{x + h * .06:.1f} {y - h * .5:.1f} {x} {y - h}", colour, h * .055)
    for turn in (-165, -140, -110, -70, -40, -15):
        a = math.radians(turn)
        tx, ty = x + math.cos(a) * h * .42, y - h + math.sin(a) * h * .3 + h * .16
        out += line(f"M{x} {y - h} Q{(x + tx) / 2:.1f} {y - h * 1.18:.1f} {tx:.1f} {ty:.1f}", colour, h * .045)
    return out


def olive(x, y, s, trunk, leaf):
    out = line(f"M{x} {y} C{x - 8 * s} {y - 22 * s} {x + 9 * s} {y - 34 * s} {x - 2 * s} {y - 58 * s}", trunk, 9 * s)
    out += line(f"M{x + 2 * s} {y - 34 * s} Q{x + 14 * s} {y - 46 * s} {x + 24 * s} {y - 62 * s}", trunk, 5 * s)
    for dx, dy, r in ((-24, -66, 20), (0, -82, 25), (26, -72, 21), (-8, -62, 18), (14, -60, 18)):
        out += f'<ellipse cx="{x + dx * s}" cy="{y + dy * s}" rx="{r * s}" ry="{r * .74 * s:.1f}" fill="{leaf}"/>'
    return out


def city(x, y, s, wall, lit, seed=3):
    """A walled hill town, seen small and far off."""
    rnd = random.Random(seed)
    out, cx = "", x
    while cx < x + 150 * s:
        w, h = rnd.uniform(14, 26) * s, rnd.uniform(16, 44) * s
        out += rect(round(cx, 1), round(y - h - 12 * s, 1), round(w, 1), round(h + 12 * s, 1), wall)
        if rnd.random() < .7:
            out += rect(round(cx + w * .4, 1), round(y - h - 4 * s, 1), round(3 * s, 1), round(5 * s, 1), lit)
        cx += w * .92
    return out + rect(x - 8 * s, y - 14 * s, 172 * s, 14 * s, wall)


def nebo():
    return (
        stars(303, 60)
        + glow(300, 600, 330, "#ffd9a0", .55)
        + path("M0 596 C70 580 130 588 210 582 C330 574 420 592 600 578 V800 H0Z", "#5f7f7c")
        + path("M0 620 C120 600 240 612 340 606 C450 600 520 612 600 602 V800 H0Z", "#456a66")
        + path("M252 596 C300 604 262 616 300 624 C352 634 300 646 352 656 C420 668 372 684 440 700 L484 700 C414 682 440 668 392 654 C346 642 372 632 330 622 C294 614 316 604 270 596Z", "#e9f0e6", .72)
        + path("M0 650 C120 634 260 652 600 640 V800 H0Z", "#2f514f", .55)
        + "".join(palm(x, y, h, "#1d3938") for x, y, h in ((436, 664, 34), (462, 672, 42), (488, 664, 30), (520, 672, 38)))
        + path("M0 640 L34 634 L70 650 L104 648 L128 676 L170 690 L190 726 L240 752 L600 776 V800 H0Z", "#10201f")
        + path("M34 634 L70 650 L104 648 L128 676 L170 690 L150 700 L96 682 L60 672Z", "#2a4542", .8)
        + line("M86 650 L94 584 C95 572 110 572 109 583 C108 590 100 590 100 585", "#d9b27a", 4)
    )


def torch_jars():
    jar = "M-34 0 C-52 -34 -40 -66 -18 -76 L-20 -92 L20 -92 L18 -76 C40 -66 52 -34 34 0Z"
    small = "".join(glow(x, y, 26, "#ffb04f", .8) + flame(x, y + 5, 13) for x, y in
                    ((60, 610), (112, 596), (168, 604), (226, 594), (380, 596), (438, 604), (540, 598)))
    return (
        stars(304)
        + path("M0 610 C120 566 230 606 330 590 C440 572 520 604 600 588 V800 H0Z", "#24301f")
        + small
        + path("M0 676 C160 650 320 668 600 652 V800 H0Z", "#141b11")
        + glow(470, 664, 180, "#ffb655", .8)
        + flame(470, 690, 88)
        + f'<g transform="translate(470 762)">{path(jar, "#8a4f2c")}{path("M-18 -92 L-6 -70 L-20 -48 L2 -30 L-8 0 L-34 0 C-52 -34 -40 -66 -18 -76Z", "#6b3a20")}'
        + line("M-6 -70 L-20 -48 L2 -30 L-8 0", "#ffd27a", 4) + "</g>"
        + path("M396 768 l22 -10 l10 14 l-20 6Z M532 764 l20 -8 l8 14 l-22 4Z", "#8a4f2c")
        + path("M96 742 C120 700 172 690 206 716 C214 724 206 736 196 730 C170 716 142 726 128 752 C118 768 90 760 96 742Z", "#d9c39a")
        + line("M112 738 C128 712 160 704 188 716", "#8f7a50", 2)
    )


def temple_lamp():
    return (
        rect(0, 0, 600, 800, "#0c1330", .35)
        + "".join(rect(x, 0, 46, 800, "#1b2450", .6) + rect(x, 0, 8, 800, "#33407c", .45) for x in (0, 78, 476, 554))
        + path("M124 560 C130 380 128 160 124 0 H476 C472 160 470 380 476 560 C420 590 180 590 124 560Z", "#18204a", .5)
        + rect(0, 700, 600, 100, "#0b1026")
        + rect(0, 696, 600, 5, "#39457e")
        + glow(462, 606, 210, "#ffcf7a", .85)
        + line("M462 744 V648", "#c99a4a", 7)
        + path("M424 752 H500 L490 740 H434Z", "#c99a4a")
        + path("M412 632 C426 656 498 656 514 626 C500 634 480 632 470 630 C450 636 424 636 412 632Z", "#e0b25c")
        + flame(508, 628, 44)
        + path("M60 744 C64 728 92 722 118 724 L196 730 C208 732 210 744 206 752 H60Z", "#3d4b8c")
        + path("M60 744 C62 730 78 724 94 728 C100 736 94 746 84 750Z", "#8f9ad0")
        + line("M112 728 C130 740 168 740 204 744", "#6b79bd", 2)
    )


def harp(x, y, s, wood, string):
    out = line(f"M{x} {y} C{x - 34 * s} {y - 40 * s} {x - 40 * s} {y - 84 * s} {x - 22 * s} {y - 112 * s}", wood, 8 * s)
    out += line(f"M{x} {y} C{x + 34 * s} {y - 40 * s} {x + 40 * s} {y - 84 * s} {x + 22 * s} {y - 112 * s}", wood, 8 * s)
    out += line(f"M{x - 32 * s} {y - 96 * s} H{x + 32 * s}", wood, 7 * s)
    for i in range(-3, 4):
        out += line(f"M{x + i * 7 * s} {y - 94 * s} L{x + i * 2.4 * s:.1f} {y - 12 * s}", string, 1.4 * s, .9)
    return out


def sheep(x, y, s, wool="#c9d3c2"):
    return (f'<ellipse cx="{x}" cy="{y - 10 * s}" rx="{14 * s}" ry="{9 * s}" fill="{wool}"/>'
            f'<ellipse cx="{x + 14 * s}" cy="{y - 13 * s}" rx="{5 * s}" ry="{4 * s}" fill="#2a332c"/>'
            + line(f"M{x - 7 * s} {y - 4 * s} V{y + 3 * s} M{x + 6 * s} {y - 4 * s} V{y + 3 * s}", "#2a332c", 2.4 * s))


def shepherd_field():
    return (
        stars(306, 120)
        + glow(486, 190, 90, "#f4f1d2", .5) + '<circle cx="486" cy="190" r="19" fill="#f4f1d2"/>'
        + path("M0 612 C110 560 230 600 330 586 C450 570 520 596 600 574 V800 H0Z", "#24463c")
        + path("M0 668 C150 630 300 664 600 632 V800 H0Z", "#183329")
        + "".join(sheep(x, y, s) for x, y, s in ((74, 640, 1), (118, 630, .85), (156, 646, 1.05), (212, 628, .8), (404, 622, .8), (548, 616, .85)))
        + path("M0 736 C150 712 330 740 600 716 V800 H0Z", "#0e211a")
        + glow(478, 712, 110, "#e9d9a0", .35)
        + harp(478, 760, 1.05, "#d6a55a", "#f6e7bd")
        + "".join(f'<ellipse cx="{x}" cy="{y}" rx="9" ry="6" fill="#9fb0a6"/>' for x, y in ((96, 768), (116, 772), (107, 760), (128, 762), (142, 771)))
    )


def crown_in_dust():
    crown = ("M-52 0 L-58 -44 L-32 -20 L-18 -58 L0 -22 L18 -58 L32 -20 L58 -44 L52 0Z")
    return (
        stars(307, 70)
        + path("M0 606 C130 590 260 600 600 586 V800 H0Z", "#33131f")
        + rect(0, 648, 600, 152, "#1f0b14")
        + rect(0, 645, 600, 4, "#6a2f3f")
        + path("M36 648 V552 C36 522 118 522 118 552 V648Z", "#f3bd78", .75) + line("M77 530 V648 M36 592 H118", "#33131f", 4)
        + path("M36 648 H118 L232 800 H20Z", "#f3bd78", .16)
        + glow(470, 720, 150, "#f0b458", .55)
        + f'<g transform="translate(470 752) rotate(-9)">{path(crown, "#e2a945")}{rect(-52, -8, 104, 12, "#b97f2c")}'
        + "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#ffe3a0"/>' for x, y in ((-58, -46), (-18, -60), (18, -60), (58, -46))) + "</g>"
        + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#8a4a52"/>' for x, y, r in ((396, 772, 3), (410, 780, 2), (540, 770, 3), (556, 780, 2), (520, 784, 2)))
    )


def open_letter():
    column = "".join(rect(x, 0, 60, 690, "#223a5e", .55) + "".join(rect(x + 8 + i * 13, 0, 4, 690, "#34537f", .5) for i in range(4)) for x in (22, 518))
    writing = "".join(line(f"M{372 + i * 1.5:.1f} {664 + i * 13} H{528 - (i % 3) * 14 + i}", "#6d5a3b", 2.2, .85) for i in range(6))
    return (
        stars(308, 40, 90)
        + column
        + path("M0 640 H600 V800 H0Z", "#101e36")
        + rect(0, 640, 600, 5, "#476a9a") + rect(0, 690, 600, 3, "#2f4a74") + rect(0, 750, 600, 3, "#2f4a74")
        + glow(450, 690, 190, "#ffe0a4", .5)
        + path("M352 652 L534 646 L552 752 L372 760Z", "#ecdcb4") + writing
        + f'{line("M350 651 L536 645", "#b98a4a", 11)}{line("M371 761 L554 752", "#b98a4a", 11)}'
        + '<circle cx="520" cy="742" r="10" fill="#a33b2e"/>'
        + glow(110, 640, 90, "#ffc46a", .55) + path("M90 676 C98 690 124 690 134 672 C124 676 108 676 90 676Z", "#c99a4a") + flame(130, 674, 28)
    )


def small_cloud():
    waves = "".join(line(f"M{x} {y} q14 -7 28 0 t28 0", "#d8e6ea", 1.6, .4) for x, y in
                    ((40, 622), (150, 634), (330, 616), (440, 630), (530, 618), (90, 652), (400, 652), (520, 660)))
    raven = "M0 0 C-10 -14 -30 -18 -46 -10 C-32 -10 -20 -2 -8 8 C-4 12 6 12 10 6 L22 4 L11 0 C20 -14 38 -20 52 -14 C40 -20 18 -20 6 -4Z"
    return (
        glow(196, 596, 230, "#f2c98a", .6)
        + '<g fill="#f7f3ea"><ellipse cx="452" cy="196" rx="40" ry="13"/><circle cx="436" cy="188" r="13"/><circle cx="456" cy="182" r="17"/><circle cx="474" cy="190" r="11"/></g>'
        + path("M0 596 H600 V800 H0Z", "#3e6270")
        + shimmer(196, 602, "#f7d9a4")
        + waves
        + path("M600 610 L548 624 L520 660 L470 684 L440 730 L380 752 L300 768 L0 782 V800 H600Z", "#14242b")
        + path("M548 624 L520 660 L470 684 L490 694 L540 676 L600 640 V610Z", "#2c454e")
        + f'<g transform="translate(126 196) scale(.9)">{path(raven, "#0f1d23")}</g><g transform="translate(196 172) scale(.5)">{path(raven, "#0f1d23")}</g>'
        + "".join(rect(x, y, 26, 15, c, 1, 'rx="4"') for x, y, c in ((500, 712, "#5c727a"), (528, 710, "#71878e"), (514, 697, "#647a82"), (540, 696, "#566c74"), (526, 683, "#71878e")))
        + flame(534, 684, 46) + glow(534, 664, 90, "#ffb655", .6)
    )


def watchtower():
    return (
        stars(310, 60, 230)
        + glow(140, 610, 300, "#ffb98a", .65)
        + path("M0 612 C100 590 220 604 330 594 C450 584 520 600 600 590 V800 H0Z", "#5a3a5e")
        + path("M0 664 C160 640 300 660 600 640 V800 H0Z", "#3b2546")
        + city(70, 646, .7, "#2b1a36", "#ffd48a")
        + path("M448 800 L458 610 H540 L550 800Z", "#1f1229")
        + path("M446 612 V586 H462 V598 H478 V586 H494 V598 H508 V586 H524 V598 H538 V586 H554 V612Z", "#1f1229")
        + "".join(line(f"M{456 + (i % 2) * 12} {632 + i * 22} H{542 - (i % 2) * 14}", "#3d2850", 2) for i in range(8))
        + path("M488 664 V646 C488 632 510 632 510 646 V664Z", "#ffcf7a") + glow(499, 650, 70, "#ffcf7a", .6)
        + path("M0 752 C160 728 330 756 600 742 V800 H0Z", "#170d20", .9)
    )


def lions_window():
    lion = ("M0 0 C-6 -24 6 -40 26 -42 C54 -46 88 -44 108 -40 C116 -58 138 -62 150 -48 C160 -36 156 -20 146 -12 "
            "C150 -8 162 -8 166 0 H112 C100 -6 60 -4 40 0Z")
    return (
        rect(0, 0, 600, 800, "#0b1f33", .25)
        + "".join(line(f"M0 {y} H600", "#2a4a66", 1.5, .3) for y in range(40, 640, 60))
        + path("M66 640 V562 C66 516 172 516 172 562 V640Z", "#f6c98a")
        + glow(119, 590, 170, "#f6c98a", .5)
        + city(74, 636, .55, "#7a5a56", "#fff0c4", 8)
        + line("M66 640 V562 C66 516 172 516 172 562 V640Z M119 528 V640", "#0a1826", 5)
        + path("M66 640 H172 L300 800 H40Z", "#f6c98a", .14)
        + rect(0, 644, 600, 156, "#081421")
        + rect(0, 641, 600, 4, "#33587a")
        + f'<g transform="translate(398 764)">{path(lion, "#b98645")}<circle cx="136" cy="-32" r="21" fill="#7d5427"/><circle cx="142" cy="-30" r="12" fill="#c99552"/></g>'
        + line("M400 754 C376 750 380 722 394 726", "#b98645", 5)
        + f'<g transform="translate(560 700) scale(-.62 .62)">{path(lion, "#6f5130")}<circle cx="136" cy="-32" r="21" fill="#4d3519"/><circle cx="142" cy="-30" r="12" fill="#7f6038"/></g>'
    )


def broken_wall():
    rnd = random.Random(312)
    out = ""

    def top(x):
        return 640 if x < 130 else 690 if x < 200 else 742 if x < 400 else 690 if x < 460 else 628

    for row in range(9):
        y = 782 - row * 20
        x = -20 + (row % 2) * 18
        while x < 600:
            w = rnd.uniform(30, 44)
            if y >= top(x + w / 2):
                shade = rnd.choice(["#8a6a48", "#7a5c3e", "#987653", "#6e5236"])
                out += rect(round(x, 1), y, round(w - 3, 1), 17, shade, 1, 'rx="2"')
            x += w
    return (
        stars(312, 110)
        + path("M0 606 C130 570 240 600 340 588 C450 574 520 600 600 580 V800 H0Z", "#3a2c2c")
        + city(226, 640, .85, "#241a1e", "#ffcf7a", 5)
        + rect(0, 660, 600, 140, "#1c1417")
        + out
        + glow(430, 660, 130, "#ffc46a", .75)
        + line("M420 640 C420 624 440 624 440 640", "#e0b25c", 3) + rect(416, 640, 28, 36, "#ffdf98", .95, 'rx="4"')
        + line("M416 640 H444 M416 676 H444 M430 640 V676", "#7a4e1e", 4) + rect(412, 676, 36, 12, "#7a4e1e")
        + path("M150 680 L186 668 L182 686Z", "#cfd6da") + line("M150 680 L132 686", "#8a5a32", 6)
    )


def well_and_jar():
    stones = "".join(rect(x, y, 32, 16, c, 1, 'rx="5"') for x, y, c in
                     [(400 + i * 34 + (r % 2) * 14, 700 + r * 18, ("#a5788a", "#8f6377", "#b98a9a")[(i + r) % 3]) for r in range(4) for i in range(4)])
    return (
        stars(313, 120)
        + '<path d="M486 158 L490 184 L516 188 L490 192 L486 218 L482 192 L456 188 L482 184Z" fill="#fff3cf"/>' + glow(486, 188, 70, "#fff3cf", .5)
        + path("M0 616 C150 580 280 610 380 596 C480 582 540 600 600 588 V800 H0Z", "#5b2f4c")
        + path("M0 690 C160 664 340 690 600 668 V800 H0Z", "#33182c")
        + city(40, 626, .7, "#42203a", "#ffd9a0", 11)
        + '<ellipse cx="474" cy="702" rx="78" ry="17" fill="#c99aa8"/><ellipse cx="474" cy="702" rx="60" ry="11" fill="#1a0c18"/>'
        + stones
        + line("M404 702 V596 M546 702 V596 M396 598 H554", "#7a4a3a", 7) + line("M474 598 V660", "#e9d2b0", 2)
        + path("M462 660 H486 L483 682 H465Z", "#b97a4c")
        + glow(150, 712, 110, "#ffd9a0", .35)
        + path("M118 764 C96 734 108 702 134 692 L130 676 H170 L166 692 C192 702 204 734 182 764Z", "#c98a5a")
        + line("M132 684 C110 684 106 706 116 716 M168 684 C190 684 194 706 184 716", "#c98a5a", 5)
        + line("M114 726 H186", "#8a5232", 3)
    )


def galilee():
    ripples = "".join(line(f"M{x} {y} h{w}", "#dfeaf2", 1.6, .35) for x, y, w in
                      ((40, 640, 60), (150, 652, 40), (350, 640, 46), (90, 672, 50), (380, 668, 70), (510, 646, 60), (40, 700, 70), (150, 716, 50)))
    return (
        stars(314, 80)
        + '<path d="M112 160 L116 188 L144 192 L116 196 L112 224 L108 196 L80 192 L108 188Z" fill="#fff"/>' + glow(112, 192, 80, "#dce9ff", .6)
        + glow(420, 610, 260, "#ffd2a6", .5)
        + path("M0 612 L70 584 L150 600 L236 570 L330 598 L420 580 L520 600 L600 576 V640 H0Z", "#33506e")
        + rect(0, 620, 600, 180, "#28486a") + shimmer(420, 626, "#ffd9b4")
        + ripples
        + path("M70 688 C96 712 166 712 196 684 L186 706 C176 720 92 720 82 708Z", "#101f33") + line("M134 706 V628", "#101f33", 4)
        + path("M137 632 C164 646 168 668 164 684 L137 688Z", "#e6ddcb", .85)
        + path("M600 640 C540 648 500 668 470 700 C440 730 400 752 330 768 L0 784 V800 H600Z", "#0d1a2b")
        + olive(536, 684, .9, "#09131f", "#14283a")
        + line("M430 740 l-14 18 M448 728 l-12 18 M470 714 l-10 16", "#5a7690", 2.5, .8)
    )


def road_to_city():
    return (
        stars(315, 40, 90)
        + glow(420, 560, 330, "#ffd98f", .65)
        + path("M0 640 C140 600 240 640 340 604 C400 582 470 570 600 590 V800 H0Z", "#8a6334")
        + city(372, 592, 1.05, "#5a3c1e", "#fff0be", 14)
        + path("M0 700 C160 650 330 690 600 640 V800 H0Z", "#5f431f")
        + path("M452 592 C430 610 500 624 470 642 C420 668 250 656 206 690 C170 720 214 760 130 800 H20 C120 756 100 716 150 684 C210 646 400 654 440 630 C458 616 416 608 444 592Z", "#f0d49a", .9)
        + path("M600 700 C540 704 480 730 440 800 H600Z", "#33230f")
        + olive(542, 736, 1.1, "#2a1c0c", "#4a4a22")
        + olive(60, 676, .7, "#2a1c0c", "#4a4a22")
    )


def three_crosses():
    def cross(x, y, h, colour):
        return line(f"M{x} {y} V{y - h} M{x - h * .3:.1f} {y - h * .72:.1f} H{x + h * .3:.1f}", colour, h * .085)
    return (
        stars(316, 60, 90)
        + glow(470, 600, 330, "#ffce8c", .8)
        + path("M0 640 C110 620 220 640 320 628 C400 618 440 572 480 570 C520 572 550 606 600 616 V800 H0Z", "#4a1f33")
        + cross(480, 576, 74, "#1f0b17") + cross(436, 592, 50, "#1f0b17") + cross(526, 590, 50, "#1f0b17")
        + path("M0 706 C160 670 340 704 600 668 V800 H0Z", "#2b1020")
        + path("M20 760 C16 664 66 620 116 622 C172 624 206 668 200 760Z", "#5f3a48")
        + path("M72 760 C70 704 88 682 114 682 C140 682 156 706 154 760Z", "#ffe3ac")
        + glow(113, 726, 100, "#ffe3ac", .6)
        + '<circle cx="190" cy="730" r="33" fill="#7d5260"/>' + line("M170 712 C180 702 200 702 210 712", "#9d7080", 2)
        + path("M0 758 C200 742 400 764 600 744 V800 H0Z", "#1a0813")
    )


def lit_house():
    def window(x, y, w=16, h=22):
        return path(f"M{x} {y} V{y - h * .6:.1f} C{x} {y - h * 1.2:.1f} {x + w} {y - h * 1.2:.1f} {x + w} {y - h * .6:.1f} V{y}Z", "#ffd584")
    return (
        stars(317, 120)
        + path("M0 612 h50 v-20 h60 v26 h70 v-34 h64 v28 h90 v-18 h52 v-30 h80 v24 h60 v-10 h74 V800 H0Z", "#1c3340")
        + window(30, 640, 9, 13) + window(196, 632, 9, 13) + window(300, 636, 9, 13)
        + rect(384, 592, 170, 170, "#2f5160") + rect(376, 584, 186, 12, "#42697a")
        + glow(468, 650, 190, "#ffd584", .65)
        + window(404, 656, 26, 38) + window(456, 656, 26, 38) + window(508, 656, 26, 38)
        + path("M446 762 V706 C446 684 492 684 492 706 V762Z", "#ffe6ae")
        + line("M469 690 V762", "#6b4a22", 3)
        + rect(0, 760, 600, 40, "#0b1a22")
        + path("M446 762 H492 L540 800 H398Z", "#ffe6ae", .3)
        + "".join(f'<ellipse cx="{x}" cy="{y}" rx="13" ry="7.5" fill="none" stroke="#8fa7b2" stroke-width="4" transform="rotate({t} {x} {y})"/>' for x, y, t in
                  ((60, 744, 10), (80, 750, -20), (101, 746, 14), (142, 750, -10), (162, 744, 22), (182, 750, -8)))
    )


def midnight_ship():
    def swell(y, colour, seed):
        rnd = random.Random(seed)
        d, x = f"M0 {y}", 0
        while x < 600:
            w, h = rnd.uniform(70, 110), rnd.uniform(16, 30)
            d += f" q{w * .35:.0f} {-h:.0f} {w * .6:.0f} {-h * .25:.0f} t{w * .4:.0f} {h * .25:.0f}"
            x += w
        return path(d + " V800 H0Z", colour)
    return (
        stars(318, 100)
        + glow(118, 186, 90, "#f1ecd8", .45) + '<path d="M128 164 A26 26 0 1 0 140 206 A21 21 0 1 1 128 164Z" fill="#f1ecd8"/>'
        + swell(618, "#264a63", 1) + swell(652, "#1b3a50", 2)
        + '<g transform="translate(470 700) rotate(-6)">'
        + path("M-86 -22 C-60 4 56 6 92 -34 L80 8 C60 30 -52 30 -72 10Z", "#7a4a2a") + line("M-84 -18 C-56 8 54 8 88 -28", "#c98f52", 4)
        + line("M4 0 V-126", "#4f2f1a", 6) + path("M8 -118 C52 -100 60 -60 46 -28 L8 -24Z M0 -112 C-34 -92 -42 -58 -34 -26 L0 -24Z", "#eadfc4", .92)
        + "</g>" + glow(396, 676, 60, "#ffcf7a", .8) + '<circle cx="396" cy="676" r="4" fill="#fff0c4"/>'
        + swell(728, "#12293a", 5) + swell(768, "#0b1c29", 9)
    )


# slug: (sky top, sky middle, sky low, sky at the horizon, scene)
SCENES = {
    "from-sinai-to-nebo": ("#122a33", "#22474d", "#4a7573", "#d8a877", nebo),
    "torches-in-the-dark": ("#0e140d", "#1c2a1a", "#33432a", "#5f5a30", torch_jars),
    "your-servant-is-listening": ("#0b1130", "#141c48", "#1d275c", "#27316c", temple_lamp),
    "from-the-fields-to-the-caves": ("#0b1f22", "#143a37", "#235248", "#4f7a5e", shepherd_field),
    "the-crown-and-the-broken-heart": ("#1b0914", "#3a1526", "#5b2233", "#8a3d3f", crown_in_dust),
    "spread-before-the-lord": ("#0d1a30", "#182c4c", "#203a62", "#2c4c78", open_letter),
    "a-cloud-the-size-of-a-hand": ("#24424e", "#355a66", "#5a7f86", "#d9b483", small_cloud),
    "on-the-watchtower": ("#1d1230", "#3a2450", "#6a3f66", "#e0926f", watchtower),
    "windows-toward-jerusalem": ("#0b2034", "#12304c", "#173a59", "#1d4566", lions_window),
    "the-long-way-home": ("#1b1420", "#33242e", "#583c38", "#a8713f", broken_wall),
    "the-god-who-hears-her": ("#210f26", "#43203f", "#6f3656", "#c0756f", well_and_jar),
    "long-before-daylight": ("#0e1c33", "#1d3656", "#3b5b7d", "#d59f83", galilee),
    "on-the-road-to-jerusalem": ("#4a2f16", "#6e4a20", "#96692e", "#e9b45f", road_to_city),
    "the-cross-and-the-throne": ("#1a0a1c", "#431a35", "#83364a", "#eea069", three_crosses),
    "the-house-where-they-prayed": ("#0a1a22", "#14303c", "#1f4552", "#3c6a70", lit_house),
    "singing-at-midnight": ("#0a1826", "#13304a", "#1f4866", "#3f6f86", midnight_ship),
}


def html(slug):
    top, middle, low, horizon, scene = SCENES[slug]
    return f'''<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{top}"/><stop offset=".4" stop-color="{middle}"/>
  <stop offset=".64" stop-color="{low}"/><stop offset=".78" stop-color="{horizon}"/></linearGradient>
<radialGradient id="vig" cx="300" cy="400" r="560" gradientUnits="userSpaceOnUse"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".04"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
{scene()}
<rect width="600" height="800" fill="url(#vig)"/>
<rect width="600" height="800" fill="url(#grain)"/>
</svg></body></html>'''


def draw(slug, out):
    page = out / f"{slug}.html"
    page.write_text(html(slug))
    png = out / f"{slug}@2x.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
                    "--force-device-scale-factor=2", "--window-size=600,800", f"--screenshot={png}", f"file://{page}"],
                   capture_output=True, check=True)
    Image.open(png).convert("RGB").resize((600, 800), Image.LANCZOS).save(out / f"{slug}.jpg", quality=90)
    print("drew", slug)


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
    out.mkdir(parents=True, exist_ok=True)
    for slug in sys.argv[2:] or SCENES:
        draw(slug, out)
