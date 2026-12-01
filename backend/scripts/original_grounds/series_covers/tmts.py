"""Tell Me the Story, direction: a cut-paper storybook window."""

from kit import (
    PAPER_DEFS,
    R,
    blob,
    lin,
    math,
    paper_overlay,
    person,
    rays,
    ridge,
    smooth,
    star,
)

CREAM = "#f6ecd6"


def frame():
    # cream page with an arched window; casts its shadow into the scene
    hole = "M44 768 L44 512 A256 256 0 0 1 556 512 L556 768 Z"
    return (
        f'<path d="M0 0H600V800H0Z {hole}" fill-rule="evenodd" fill="{CREAM}" filter="url(#cut)"/>'
        f'<path d="{hole}" fill="none" stroke="#e2d3b4" stroke-width="3"/>'
    )


def tree(x, y, h, c, c2, seed):
    w = h * 0.55
    out = f'<g filter="url(#cutS)"><rect x="{x - h * 0.04}" y="{y - h * 0.45}" width="{h * 0.08}" height="{h * 0.45}" fill="#6b4226"/>'
    out += f'<path d="{blob(x, y - h * 0.68, w * 0.5, h * 0.36, seed, 12, 0.1)}" fill="{c}"/>'
    out += f'<path d="{blob(x - w * 0.12, y - h * 0.76, w * 0.3, h * 0.2, seed + 1, 10, 0.1)}" fill="{c2}"/></g>'
    return out


def pine(x, y, h, c):
    return (
        f'<g filter="url(#cutS)" fill="{c}"><path d="M{x} {y - h} L{x + h * 0.26} {y - h * 0.45} L{x + h * 0.12} {y - h * 0.45} L{x + h * 0.34} {y - h * 0.05} L{x - h * 0.34} {y - h * 0.05} L{x - h * 0.12} {y - h * 0.45} L{x - h * 0.26} {y - h * 0.45}Z"/>'
        f'<rect x="{x - h * 0.04}" y="{y - h * 0.06}" width="{h * 0.08}" height="{h * 0.1}" fill="#5a3a22"/></g>'
    )


def bird(x, y, s, c):
    return f'<path d="M{x - 14 * s} {y} Q{x - 6 * s} {y - 9 * s} {x} {y} Q{x + 6 * s} {y - 9 * s} {x + 14 * s} {y} Q{x + 6 * s} {y - 4 * s} {x} {y + 3 * s} Q{x - 6 * s} {y - 4 * s} {x - 14 * s} {y}Z" fill="{c}"/>'


def sheep(x, y, s, c="#fbf6ea", face="#3a2a20"):
    wool = "".join(
        f'<circle cx="{x + dx * s}" cy="{y + dy * s}" r="{9 * s}"/>'
        for dx, dy in [
            (-12, -16),
            (0, -20),
            (12, -16),
            (-6, -8),
            (8, -8),
            (-14, -6),
            (16, -6),
        ]
    )
    return (
        f'<g filter="url(#cutS)"><rect x="{x - 10 * s}" y="{y - 4 * s}" width="{4 * s}" height="{10 * s}" fill="{face}"/><rect x="{x + 8 * s}" y="{y - 4 * s}" width="{4 * s}" height="{10 * s}" fill="{face}"/>'
        f'<g fill="{c}">{wool}</g><ellipse cx="{x + 24 * s}" cy="{y - 14 * s}" rx="{7 * s}" ry="{9 * s}" fill="{face}"/></g>'
    )


def scene(key):
    if key == 1:  # In the Beginning: creation
        rings = ["#d65a6a", "#ee7a63", "#f99d5c", "#fdbf62", "#ffdc7c", "#fff2b8"]
        s = "".join(
            f'<circle cx="300" cy="560" r="{430 - i * 62}" fill="{c}" filter="url(#cut)"/>'
            for i, c in enumerate(rings)
        )
        s += "".join(
            bird(x, y, sc, "#7a2f3f")
            for x, y, sc in [
                (170, 370, 1.1),
                (210, 340, 0.8),
                (420, 330, 1),
                (455, 360, 0.7),
            ]
        )
        hills = [
            ("#9bcc6b", 560, 26, 1.6),
            ("#6db35c", 610, 22, 2.2),
            ("#3f9354", 660, 26, 1.4),
            ("#22704a", 715, 18, 2.6),
        ]
        for i, (c, y, a, w) in enumerate(hills):
            s += f'<path d="{ridge(y, a, w, 30 + i)}" fill="{c}" filter="url(#cut)"/>'
            if i == 1:
                s += tree(150, 615, 110, "#2f8a4c", "#4fa85a", 3) + tree(
                    470, 598, 90, "#2f8a4c", "#58b15f", 4
                )
            if i == 2:
                s += '<path d="M330 800 C300 740 380 720 350 668 C345 660 360 655 368 664 C398 712 330 740 380 800Z" fill="#5fb8d8" filter="url(#cutS)"/>'
        s += "".join(
            f'<g filter="url(#cutS)"><circle cx="{x}" cy="{y}" r="9" fill="{c}"/><circle cx="{x}" cy="{y}" r="3.5" fill="#fff2b8"/></g>'
            for x, y, c in [
                (90, 748, "#e5484d"),
                (120, 760, "#f6a7c0"),
                (500, 742, "#e5484d"),
                (530, 756, "#ffd25e"),
                (250, 770, "#f6a7c0"),
            ]
        )
        return "#d65a6a", s
    if key == 2:  # Out of Egypt: the sea parted
        s = '<rect width="600" height="800" fill="url(#sky2)"/>'
        s += '<path d="M300 210 C330 280 290 330 318 420 C300 400 280 360 296 330 C270 360 280 400 286 430 C262 380 268 300 300 210Z" fill="#ff8a3d" filter="url(#cut)"/>'
        s += '<path d="M300 280 C315 320 296 350 308 410 C292 380 290 350 300 280Z" fill="#ffd25e"/>'
        s += f'<path d="{ridge(640, 8, 1, 7)}" fill="#e9c27e" filter="url(#cut)"/>'
        for side in (-1, 1):
            for i, (c, top) in enumerate(
                [("#7cc4e8", 360), ("#3f97d4", 410), ("#1f6fb4", 470), ("#154f8f", 540)]
            ):
                x_in = 300 + side * (40 + i * 34)
                x_out = 300 + side * 330
                curl = x_in + side * 36
                d = (
                    f"M{x_out} {top - 20} C{x_out - side * 120} {top - 40} {curl + side * 40} {top - 30} {curl} {top + 10} "
                    f"C{curl - side * 14} {top + 32} {x_in + side * 4} {top + 10} {x_in} {top + 40} L{x_in - side * 10} 820 L{x_out} 820Z"
                )
                s += f'<path d="{d}" fill="{c}" filter="url(#cut)"/>'
                s += "".join(
                    f'<circle cx="{curl - side * (6 - k * 16)}" cy="{top + 6 - k * 7}" r="{7 - k}" fill="#e9f7ff"/>'
                    for k in range(3)
                )
            fx = 300 + side * 190
            s += f'<g filter="url(#cutS)" transform="translate({fx} 640) scale({side} 1)"><ellipse rx="22" ry="11" fill="#ffd25e"/><path d="M18 0 L34 -11 L34 11Z" fill="#ffd25e"/><circle cx="-11" cy="-2" r="2.5" fill="#154f8f"/></g>'
        s += "".join(
            person(300 + (k % 2) * 30 - 15, 590 + k * 50, 44 + k * 12, "#5a2a14")
            for k in range(4)
        )
        return "#1f6fb4", s
    if key == 3:  # Kings and Prophets: the shepherd king
        rings = ["#5b2a6e", "#7c3a83", "#a34e8f", "#cf6e8f", "#f29a8f", "#ffc79a"]
        s = "".join(
            f'<circle cx="300" cy="520" r="{420 - i * 58}" fill="{c}" filter="url(#cut)"/>'
            for i, c in enumerate(rings)
        )
        s += '<circle cx="300" cy="500" r="64" fill="#ffe9a8" filter="url(#cut)"/>'
        city = ""
        for x, w, h, dome in [
            (150, 50, 70, 0),
            (196, 40, 110, 1),
            (234, 70, 60, 0),
            (300, 54, 130, 1),
            (352, 60, 80, 0),
            (408, 44, 100, 1),
            (450, 56, 66, 0),
        ]:
            city += f'<rect x="{x}" y="{560 - h}" width="{w}" height="{h + 20}"/>'
            if dome:
                city += f'<circle cx="{x + w / 2}" cy="{560 - h}" r="{w / 2}"/>'
            city += "".join(
                f'<rect x="{x + w * 0.3}" y="{560 - h + 12 + j * 22}" width="{w * 0.18}" height="10" fill="#ffd77a"/>'
                for j in range(max(1, h // 40))
            )
        s += f'<path d="{ridge(570, 20, 1.2, 12)}" fill="#c06a55" filter="url(#cut)"/>'
        s += f'<g fill="#e08a62" stroke="#a34e5f" stroke-width="3" filter="url(#cut)">{city}</g>'
        s += f'<path d="{ridge(640, 18, 1.6, 13)}" fill="#8a3a52" filter="url(#cut)"/>'
        s += f'<path d="{ridge(700, 26, 1.2, 14)}" fill="#5e2340" filter="url(#cut)"/>'
        s += person(190, 716, 130, "#2c0f24")
        s += '<path d="M222 716 L222 590 C222 566 250 566 250 586" stroke="#2c0f24" stroke-width="7" fill="none" stroke-linecap="round"/>'
        s += sheep(330, 740, 1.3) + sheep(430, 730, 1.1) + sheep(500, 760, 1.25)
        return "#7c3a83", s
    if key == 4:  # The King Is Born
        s = '<rect width="600" height="800" fill="url(#sky4)"/>'
        r_ = R(44)
        s += "".join(
            f'<g fill="#fff4c9" filter="url(#cutS)">{star(r_.uniform(70, 530), r_.uniform(270, 520), 6, 2.6)}</g>'
            for _ in range(16)
        )
        s += f'<g fill="#fff7d6" filter="url(#cut)">{rays(300, 380, 30, 150, 8, 9, -90)}</g>'
        s += f'<g filter="url(#cut)"><g fill="#ffe27a">{star(300, 380, 54, 18, 4)}</g></g><circle cx="300" cy="380" r="14" fill="#fff"/>'
        s += f'<path d="{ridge(560, 24, 1.3, 21)}" fill="#3e5fb0" filter="url(#cut)"/>'
        s += f'<path d="{ridge(610, 18, 1.8, 22)}" fill="#2b4592" filter="url(#cut)"/>'
        s += (
            '<g filter="url(#cut)"><path d="M190 640 L300 545 L410 640Z" fill="#8a4d2a"/><rect x="208" y="626" width="184" height="80" fill="#b06a3a"/>'
            '<rect x="262" y="640" width="76" height="66" fill="#ffcf66"/><path d="M276 706 L324 706 L316 684 L284 684Z" fill="#c98a3a"/><circle cx="300" cy="676" r="8" fill="#fff"/></g>'
        )
        s += f'<path d="{ridge(690, 16, 1.4, 23)}" fill="#1b2d6b" filter="url(#cut)"/>'
        s += (
            person(110, 760, 95, "#0f1a44", arm=(26, -96))
            + sheep(190, 770, 1.0, "#e9eefb", "#0f1a44")
            + sheep(470, 760, 1.15, "#e9eefb", "#0f1a44")
        )
        s += '<rect x="132" y="636" width="5" height="126" fill="#0f1a44"/>'
        return "#2b4592", s
    if key == 5:  # Wonders and Stories: the boat on Galilee
        s = '<rect width="600" height="800" fill="url(#sky5)"/>'
        s += '<circle cx="430" cy="380" r="58" fill="#fff3b0" filter="url(#cut)"/>'
        s += f'<path d="{ridge(520, 22, 1.1, 51)}" fill="#8fc7a8" filter="url(#cut)"/>'
        s += f'<path d="{ridge(555, 16, 1.6, 52)}" fill="#5fa88c" filter="url(#cut)"/>'

        def waves(y, c, ph):
            pts = []
            x = -30
            while x <= 640:
                pts.append((x, y + 12 * math.sin((x + ph) / 38)))
                x += 19
            return f'<path d="{smooth(pts, False)} L640 820 L-30 820Z" fill="{c}" filter="url(#cut)"/>'

        s += waves(590, "#5ccbd0", 0)
        s += (
            '<g filter="url(#cut)" transform="translate(300 640)"><rect x="-4" y="-250" width="9" height="250" fill="#6b3a1a"/>'
            '<path d="M10 -240 C110 -170 120 -80 10 -14Z" fill="#fffaf0"/><path d="M-6 -200 C-80 -140 -86 -70 -6 -22Z" fill="#f3e3c3"/>'
            '<path d="M-170 -6 L170 -6 L128 52 L-128 52Z" fill="#a9592c"/><path d="M-170 -6 L170 -6 L164 6 L-164 6Z" fill="#d07a3e"/></g>'
        )
        s += person(250, 634, 56, "#4a2510") + person(345, 634, 50, "#4a2510")
        s += waves(660, "#2fb0bd", 70) + waves(720, "#1795a8", 140)
        s += "".join(
            f'<g filter="url(#cutS)" transform="translate({x} {y}) rotate({a})"><ellipse rx="20" ry="9" fill="{c}"/><path d="M16 0 L30 -10 L30 10Z" fill="{c}"/><circle cx="-10" cy="-2" r="2.4" fill="#123"/></g>'
            for x, y, a, c in [
                (120, 700, -25, "#ff9a3d"),
                (480, 712, 20, "#ffd25e"),
                (420, 770, -10, "#ff9a3d"),
            ]
        )
        return "#127d8c", s
    if key == 6:  # The Greatest Rescue: the empty tomb at dawn
        rings = ["#3f5aa8", "#6a72c0", "#b98ac8", "#f2a6b0", "#ffc8a0", "#ffe9b5"]
        s = "".join(
            f'<circle cx="300" cy="600" r="{460 - i * 66}" fill="{c}" filter="url(#cut)"/>'
            for i, c in enumerate(rings)
        )
        s += f'<path d="{ridge(600, 14, 1.2, 61)}" fill="#a6c98a" filter="url(#cut)"/>'
        s += (
            '<g filter="url(#cut)"><path d="M150 690 C150 560 230 500 320 500 C420 500 470 580 470 690Z" fill="#9b8a7a"/></g>'
            '<path d="M270 690 L270 610 A44 44 0 0 1 358 610 L358 690Z" fill="#2a2230"/>'
            '<g filter="url(#cut)"><circle cx="420" cy="642" r="62" fill="#b9a898"/><circle cx="420" cy="642" r="40" fill="none" stroke="#9b8a7a" stroke-width="5"/></g>'
        )
        s += f'<path d="{ridge(700, 16, 1.6, 62)}" fill="#5aa25c" filter="url(#cut)"/>'
        s += "".join(
            f'<g filter="url(#cutS)"><circle cx="{x}" cy="{y}" r="11" fill="{c}"/><circle cx="{x}" cy="{y}" r="4" fill="#fff2b8"/></g>'
            for x, y, c in [
                (80, 730, "#f6a7c0"),
                (120, 752, "#ffffff"),
                (176, 740, "#ffd25e"),
                (460, 744, "#f6a7c0"),
                (520, 728, "#ffffff"),
                (548, 758, "#ffd25e"),
            ]
        )
        s += "".join(
            f'<rect x="{x}" y="{y}" width="3" height="{800 - y}" fill="#3c7f44"/>'
            for x, y in [
                (80, 738),
                (120, 760),
                (176, 748),
                (460, 752),
                (520, 736),
                (548, 766),
            ]
        )
        return "#5b4aa8", s

    if key == 7:  # The Church Begins: wind and fire at Pentecost
        rings = ["#b8322f", "#d9503a", "#ef7a40", "#f9a54a", "#fdcb6a", "#fff0b0"]
        s = "".join(
            f'<circle cx="300" cy="640" r="{460 - i * 66}" fill="{c}" filter="url(#cut)"/>'
            for i, c in enumerate(rings)
        )
        s += "".join(
            f'<path d="M{x} {y} c-26 -16 -40 -40 -20 -70 c4 18 14 22 20 26 c4 -22 18 -34 30 -46 c-6 22 6 42 0 60 c-6 18 -18 26 -30 30Z" fill="#ff7a2e" filter="url(#cutS)"/><path d="M{x} {y - 6} c-10 -8 -14 -22 -6 -34 c6 10 10 12 12 14 c6 -6 8 -14 8 -20 c4 16 0 32 -14 40Z" fill="#ffd25e"/>'
            for x, y in [(160, 450), (240, 420), (320, 410), (400, 425), (470, 455)]
        )
        s += '<path d="M120 300 C200 260 260 330 330 300 S460 260 520 300" stroke="#fff6dc" stroke-width="8" fill="none" stroke-linecap="round" opacity=".85"/><path d="M90 350 C180 320 240 380 320 350 S440 320 500 345" stroke="#fff6dc" stroke-width="6" fill="none" stroke-linecap="round" opacity=".7"/>'
        s += f'<path d="{ridge(600, 10, 1, 71)}" fill="#e7a45d" filter="url(#cut)"/>'
        s += (
            '<g filter="url(#cut)"><rect x="90" y="560" width="420" height="230" fill="#e8c38a"/><path d="M70 566 L530 566 L510 540 L90 540Z" fill="#c98f52"/>'
            + "".join(
                f'<path d="M{x} 640 L{x} 610 A26 26 0 0 1 {x + 52} 610 L{x + 52} 640Z" fill="#ffd77a"/>'
                for x in (130, 274, 418)
            )
            + "</g>"
        )
        s += "".join(
            person(x, 790, h, c)
            for x, h, c in [
                (130, 150, "#5a2416"),
                (210, 170, "#7a2f1c"),
                (300, 190, "#5a2416"),
                (390, 170, "#7a2f1c"),
                (470, 150, "#5a2416"),
            ]
        )
        return "#b8322f", s
    if key == 8:  # To the Ends of the Earth: Paul's ship on the open sea
        s = '<rect width="600" height="800" fill="url(#sky8)"/>'
        s += '<circle cx="160" cy="400" r="52" fill="#fff3c4" filter="url(#cut)"/>'
        s += "".join(
            f'<path d="{blob(x, y, rx, ry, sd, 10, 0.12)}" fill="#fffaf0" filter="url(#cutS)"/>'
            for x, y, rx, ry, sd in [
                (400, 330, 70, 26, 1),
                (460, 360, 50, 20, 2),
                (200, 320, 40, 15, 3),
            ]
        )
        s += f'<path d="{ridge(560, 30, 1.6, 81, x0=360)}" fill="#7fae7a" filter="url(#cut)"/>'
        s += '<g filter="url(#cutS)"><rect x="500" y="452" width="22" height="70" fill="#f6ecd6"/><rect x="500" y="470" width="22" height="10" fill="#c8453a"/><rect x="494" y="444" width="34" height="10" fill="#4a3a2a"/><circle cx="511" cy="436" r="9" fill="#ffe27a"/></g>'

        def waves(y, c, ph):
            pts = []
            x = -30
            while x <= 640:
                pts.append((x, y + 14 * math.sin((x + ph) / 34)))
                x += 17
            return f'<path d="{smooth(pts, False)} L640 820 L-30 820Z" fill="{c}" filter="url(#cut)"/>'

        s += waves(580, "#4a9fd0", 0)
        s += (
            '<g filter="url(#cut)" transform="translate(270 650)"><rect x="-4" y="-230" width="9" height="230" fill="#5a3418"/>'
            '<path d="M-110 -210 L110 -210 Q122 -120 110 -40 L-110 -40 Q-122 -120 -110 -210Z" fill="#f6ecd6"/><path d="M-30 -210 L30 -210 L30 -40 L-30 -40Z" fill="#c8453a"/>'
            '<path d="M-180 -10 L190 -10 L150 50 L-150 50Z" fill="#8a4a24"/><path d="M190 -10 L230 -40 L224 -30 L180 0Z" fill="#8a4a24"/>'
            + "".join(
                f'<circle cx="{x}" cy="18" r="6" fill="#f6ecd6"/>'
                for x in range(-110, 140, 40)
            )
            + "</g>"
        )
        s += waves(660, "#2f7fba", 60) + waves(730, "#1f5f9a", 120)
        return "#1f5f9a", s
    if key == 9:  # Songs and Wise Words: the shepherd's psalm
        s = '<rect width="600" height="800" fill="url(#sky9)"/>'
        r_ = R(91)
        s += "".join(
            f'<g fill="#fff4c9" filter="url(#cutS)">{star(r_.uniform(70, 530), r_.uniform(270, 520), r_.choice([5, 6, 8]), 2.4)}</g>'
            for _ in range(20)
        )
        s += '<circle cx="420" cy="360" r="50" fill="#fff4d6" filter="url(#cut)"/><circle cx="440" cy="348" r="44" fill="#2d6f7a"/>'
        s += f'<path d="{ridge(560, 26, 1.2, 92)}" fill="#3f8f86" filter="url(#cut)"/>'
        s += f'<path d="{ridge(620, 18, 1.7, 93)}" fill="#2e766e" filter="url(#cut)"/>'
        s += tree(470, 650, 150, "#1f5a52", "#2e766e", 9)
        s += f'<path d="{ridge(690, 20, 1.3, 94)}" fill="#6fb8a6" filter="url(#cut)"/>'
        s += '<g filter="url(#cutS)"><circle cx="210" cy="660" r="14" fill="#0f2f2c"/><path d="M190 676 C180 720 176 760 172 790 L250 790 C246 760 240 720 230 676Z" fill="#0f2f2c"/>'
        s += (
            '<path d="M236 690 C270 670 290 690 286 730 L262 730 C266 712 258 700 240 704Z" fill="#f6c445"/>'
            + "".join(
                f'<line x1="{246 + i * 9}" y1="{700 + i * 2}" x2="{246 + i * 9}" y2="728" stroke="#0f2f2c" stroke-width="1.6"/>'
                for i in range(4)
            )
            + "</g>"
        )
        s += sheep(330, 760, 1.25) + sheep(420, 772, 1.05) + sheep(90, 770, 1.1)
        return "#1f6f6a", s


DEFS = (
    lin("sky8", "#9ed3ef", "#d8eef5", "#fbefc8")
    + lin("sky9", "#163f55", "#2d6f7a", "#5aa39a")
    + lin("sky2", "#f7b89a", "#ffd8a8", "#fff1cf")
    + lin("sky4", "#0f1f5c", "#25408f", "#4d6fc0")
    + lin("sky5", "#a8e6dc", "#e8f7da", "#fff5c8")
)

NAMES = {
    1: ("In the Beginning", "Old Testament stories from Genesis"),
    2: ("Out of Egypt", "Old Testament stories from Exodus to Ruth"),
    3: ("Kings and Prophets", "Old Testament stories, Samuel to Nehemiah"),
    4: (
        "The King Is Born",
        "The life of Jesus, from His birth to the first disciples".replace(
            "The life of Jesus, f", "F"
        ),
    ),
    5: ("Wonders and Stories", "The life of Jesus: His miracles and His parables"),
    6: ("The Greatest Rescue", "His last week, His death and His rising again"),
    7: ("The Church Begins", "New Testament stories from Acts 1–13"),
    8: ("To the Ends of the Earth", "New Testament stories, Acts 13 to Revelation"),
    9: ("Songs and Wise Words", "The Psalms, Proverbs, Job and Ecclesiastes"),
}


def cover(k):
    col, s = scene(k)
    title, sub = NAMES[k]
    svg = f'<svg viewBox="0 0 600 800"><defs>{PAPER_DEFS}{DEFS}</defs>{s}{frame()}{paper_overlay()}</svg>'
    typ = (
        f'<div class="tm" style="--c:{col}"><div class="k">Tell Me the Story</div><div class="ti">{title}</div><div class="su">{sub}</div>'
        f'<div class="badge">{k}</div><div class="wm">Ochorus</div></div>'
    )
    return svg, typ


CSS = """
.tm{position:absolute;inset:0;text-align:center;color:var(--c)}
.tm .k{position:absolute;top:5.2cqw;left:0;right:0;font:800 3.6cqw/1 'Hanken Grotesk';letter-spacing:.22em;text-transform:uppercase;opacity:.85}
.tm .k::before,.tm .k::after{content:'';display:inline-block;width:6cqw;height:.35cqw;background:currentColor;vertical-align:.9cqw;margin:0 2.2cqw;opacity:.6}
.tm .ti{position:absolute;top:11cqw;left:6cqw;right:6cqw;height:22cqw;display:flex;align-items:center;justify-content:center;font:900 11.4cqw/.98 'Fraunces';font-variation-settings:'SOFT' 100,'WONK' 1,'opsz' 144;letter-spacing:-.02em;text-wrap:balance}
.tm .su{position:absolute;top:34.2cqw;left:5cqw;right:5cqw;font:600 3.3cqw/1.2 'Hanken Grotesk';color:#6a5236;white-space:nowrap}
.tm .badge{position:absolute;left:50%;top:42.6cqw;translate:-50% 0;width:12cqw;height:12cqw;border-radius:50%;background:#f6ecd6;color:var(--c);display:grid;place-items:center;font:900 7cqw/1 'Fraunces';font-variation-settings:'SOFT' 100;box-shadow:0 .8cqw 1.6cqw rgb(40 20 5/.45),inset 0 0 0 .7cqw var(--c)}
.tm .wm{position:absolute;bottom:1.6cqw;left:0;right:0;font:italic 600 3.6cqw/1 'Fraunces';color:#8a6d48}
.shelf .tm .su,.shelf .tm .wm{display:none}
.shelf .tm .k{font-size:5cqw;letter-spacing:.08em;top:4cqw}.shelf .tm .k::before,.shelf .tm .k::after{display:none}
.shelf .tm .ti{font-size:12.6cqw;top:9.5cqw;height:30cqw}
"""
KEYS = [1, 2, 3, 4, 5, 6, 7, 8, 9]
