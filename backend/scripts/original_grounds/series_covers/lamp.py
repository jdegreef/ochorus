"""The Lamplighters of Gloamhaven, direction: a painted fantasy-novel cover with real light."""

from kit import GRAIN_DEFS, R, grain, lin, math, rays, ridge, smooth

KEYS = [1, 2, 3, 4, 5, 6]
DEFS = (
    """
<filter id="b2"><feGaussianBlur stdDeviation="2"/></filter>
<filter id="b8"><feGaussianBlur stdDeviation="8"/></filter>
<filter id="b20" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="20"/></filter>
<filter id="b40" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>
<filter id="paint"><feTurbulence type="fractalNoise" baseFrequency=".012 .03" numOctaves="3" seed="4"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .5 -.12"/></filter>
"""
    + GRAIN_DEFS
)


def roofs(y0, seed, c, n=9, hmin=60, hmax=140, x0=-20, x1=620, lit=None, tower=None):
    r = R(seed)
    x = x0
    out = ""
    wins = ""
    while x < x1:
        w = r.uniform(40, 80)
        h = r.uniform(hmin, hmax)
        top = y0 - h
        peak = r.uniform(18, 40)
        out += f'<path d="M{x:.0f} 820 L{x:.0f} {top:.0f} L{x + w / 2:.0f} {top - peak:.0f} L{x + w:.0f} {top:.0f} L{x + w:.0f} 820Z"/>'
        if r.random() < 0.5:
            out += f'<rect x="{x + w * 0.7:.0f}" y="{top - peak * 0.8:.0f}" width="8" height="{peak * 0.7:.0f}"/>'
        if lit:
            for _ in range(r.randint(0, 3)):
                wx, wy = x + r.uniform(8, w - 16), top + r.uniform(12, h - 20)
                wins += f'<rect x="{wx:.0f}" y="{wy:.0f}" width="8" height="11" fill="{lit}"/>'
        x += w + r.uniform(-6, 4)
    if tower:
        tx, th = tower
        out += f'<rect x="{tx - 22}" y="{y0 - th}" width="44" height="{th + 60}"/><path d="M{tx - 30} {y0 - th} L{tx} {y0 - th - 70} L{tx + 30} {y0 - th}Z"/>'
        wins += f'<circle cx="{tx}" cy="{y0 - th + 30}" r="13" fill="{lit}"/>'
    return f'<g fill="{c}">{out}</g>' + (
        f'<g>{wins}</g><g filter="url(#b8)" opacity=".9">{wins}</g>' if lit else ""
    )


def fog(y, h, c, o):
    return f'<rect x="-100" y="{y}" width="800" height="{h}" rx="{h / 2}" fill="{c}" opacity="{o}" filter="url(#b40)"/>'


def embers(seed, cx, cy, spread, n=40):
    r = R(seed)
    out = ""
    for _ in range(n):
        x = cx + r.gauss(0, spread)
        y = cy - abs(r.gauss(0, spread * 1.6))
        rr = r.uniform(1, 3.2)
        out += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rr:.1f}" fill="#ffd68a" opacity="{r.uniform(0.4, 1):.2f}"/>'
    return f'<g>{out}</g><g filter="url(#b2)">{out}</g>'


def child_lamp(x, y):
    # a child on tiptoe raising a lit pole to a street lamp
    c = "#120c10"
    return (
        f'<g fill="{c}"><rect x="{x + 70}" y="{y - 250}" width="9" height="250"/>'
        f'<path d="M{x + 56} {y - 262} L{x + 93} {y - 262} L{x + 86} {y - 226} L{x + 63} {y - 226}Z"/><path d="M{x + 60} {y - 262} L{x + 74} {y - 282} L{x + 89} {y - 262}Z"/>'
        f'<path d="M{x - 17} {y - 98} C{x - 20} {y - 128} {x + 14} {y - 134} {x + 17} {y - 100} C{x + 10} {y - 92} {x - 10} {y - 92} {x - 17} {y - 98}Z"/>'
        f'<path d="M{x - 12} {y - 98} C{x - 30} {y - 60} {x - 38} {y - 24} {x - 46} {y} L{x + 30} {y} C{x + 26} {y - 30} {x + 22} {y - 70} {x + 12} {y - 98}Z"/>'
        f'<path d="M{x - 14} {y - 96} C{x - 40} {y - 92} {x - 60} {y - 80} {x - 72} {y - 70} C{x - 50} {y - 76} {x - 34} {y - 80} {x - 14} {y - 84}Z"/>'
        f'<path d="M{x + 6} {y - 88} L{x + 54} {y - 200}" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
        f'<rect x="{x - 30}" y="{y - 6}" width="14" height="8" rx="3"/><rect x="{x + 8}" y="{y - 6}" width="14" height="8" rx="3"/></g>'
        f'<rect x="{x + 62}" y="{y - 256}" width="25" height="26" fill="#ffe2a0"/>'
    )


def cover(k):
    if k == 1:
        s = lin("sk", "#0d1c33", "#183a5a", "#3b5f72", "#7a6a62")
        defs = DEFS + s
        s = '<rect width="600" height="800" fill="url(#sk)"/>'
        r_ = R(3)
        s += "".join(
            f'<circle cx="{r_.uniform(0, 600):.0f}" cy="{r_.uniform(0, 380):.0f}" r="{r_.uniform(0.6, 1.6):.1f}" fill="#fff" opacity="{r_.uniform(0.3, 0.9):.2f}"/>'
            for _ in range(120)
        )
        s += '<circle cx="520" cy="350" r="26" fill="#f6efd8"/><circle cx="520" cy="350" r="100" fill="#cfe3ee" opacity=".25" filter="url(#b40)"/>'
        s += roofs(
            560, 7, "#29455a", hmin=40, hmax=110, lit="#ffc15a", tower=(150, 150)
        )
        s += fog(500, 90, "#a9c2cc", 0.45)
        s += roofs(650, 9, "#172a38", hmin=70, hmax=170, lit="#ffb347")
        s += fog(610, 70, "#9fb6c0", 0.35)
        # cobbled street in front, lit by the lamp
        s += '<path d="M-20 820 L-20 700 Q300 660 620 700 L620 820Z" fill="#0f1a22"/>'
        s += '<ellipse cx="390" cy="740" rx="260" ry="70" fill="#ff9b3d" opacity=".5" filter="url(#b20)"/>'
        s += "".join(
            f'<path d="M{x} {y} q14 -6 28 0" stroke="#ffcf87" stroke-width="2" fill="none" opacity=".55"/>'
            for x, y in [
                (310, 730),
                (350, 748),
                (400, 736),
                (440, 756),
                (480, 742),
                (290, 760),
                (520, 762),
                (370, 770),
            ]
        )
        # the light: a big warm bloom from the lamp head
        s += '<circle cx="430" cy="420" r="230" fill="#ffb54d" opacity=".45" filter="url(#b40)"/><circle cx="430" cy="420" r="90" fill="#ffd27a" opacity=".8" filter="url(#b20)"/>'
        s += (
            '<g transform="translate(330 772) scale(1.35) translate(-330 -760)">'
            + child_lamp(330, 760)
            + "</g>"
        )
        s += '<circle cx="430" cy="420" r="28" fill="#fff4cf" filter="url(#b8)"/>'
        s += embers(5, 430, 430, 60, 60)
        s += (
            '<rect width="600" height="800" filter="url(#paint)" style="mix-blend-mode:overlay" opacity=".45"/>'
            + grain(0.18)
        )
        ink = "#ffe7b5"
    elif k == 2:
        defs = DEFS + lin("sk", "#1b1640", "#3a2f70", "#6b4f8f", "#a46d7a")
        s = '<rect width="600" height="800" fill="url(#sk)"/>'
        r_ = R(5)
        s += "".join(
            f'<circle cx="{r_.uniform(0, 600):.0f}" cy="{r_.uniform(0, 420):.0f}" r="{r_.uniform(0.6, 1.6):.1f}" fill="#fff" opacity="{r_.uniform(0.3, 0.9):.2f}"/>'
            for _ in range(140)
        )
        s += '<circle cx="330" cy="420" r="150" fill="#f3e6ff" opacity=".3" filter="url(#b40)"/><circle cx="330" cy="420" r="92" fill="#efe2f2"/>'
        s += fog(470, 120, "#c9b0d8", 0.35)
        # the black cliff and its stair
        cliff = "M340 820 L350 640 C356 560 380 520 400 470 C420 410 470 360 520 330 L560 300 L620 290 L620 820Z"
        s += f'<path d="{cliff}" fill="#0d0a1c"/>'
        steps = [(360 + i * 15, 760 - i * 33) for i in range(14)]
        st = "".join(
            f'<path d="M{x - 6} {y} L{x + 38} {y} L{x + 38} {y + 8} L{x - 6} {y + 8}Z" fill="#2a2246"/>'
            for x, y in steps
        )
        s += st
        lamps = ""
        for i in range(1, 14, 3):
            x, y = steps[i]
            x += 40
            y -= 18
            lamps += (
                f'<circle cx="{x}" cy="{y}" r="60" fill="#ffaf45" opacity=".55" filter="url(#b20)"/>'
                f'<rect x="{x - 1.5}" y="{y}" width="3" height="20" fill="#0d0a1c"/><circle cx="{x}" cy="{y}" r="6" fill="#fff0c2"/>'
            )
        s += lamps
        s += embers(9, 450, 500, 60, 40)
        s += '<path d="M-20 820 L-20 730 Q200 700 380 740 L380 820Z" fill="#0b0818"/>'
        # child at the foot, lantern raised
        x, y = 250, 760
        c = "#0b0818"
        s += '<g transform="translate(250 772) scale(1.45) translate(-250 -760)">'
        s += (
            f'<g fill="{c}"><path d="M{x - 17} {y - 98} C{x - 20} {y - 128} {x + 14} {y - 134} {x + 17} {y - 100} C{x + 10} {y - 92} {x - 10} {y - 92} {x - 17} {y - 98}Z"/><path d="M{x - 12} {y - 98} C{x - 30} {y - 60} {x - 38} {y - 24} {x - 46} {y} L{x + 30} {y} C{x + 26} {y - 30} {x + 22} {y - 70} {x + 12} {y - 98}Z"/>'
            f'<path d="M{x + 8} {y - 84} L{x + 40} {y - 130}" stroke="{c}" stroke-width="7" stroke-linecap="round"/></g>'
        )
        s += f'<circle cx="{x + 44}" cy="{y - 118}" r="90" fill="#ffb54d" opacity=".5" filter="url(#b40)"/><rect x="{x + 36}" y="{y - 132}" width="16" height="22" fill="#ffe2a0"/></g>'
        s += (
            '<rect width="600" height="800" filter="url(#paint)" style="mix-blend-mode:overlay" opacity=".45"/>'
            + grain(0.18)
        )
        ink = "#f6e3ff"
    else:
        defs, s, ink = more(k)
    title = {
        1: "Fire Against<br>the Dark",
        2: "The Black<br>Stair",
        3: "The Glowstone<br>Bargain",
        4: "The Hill of<br>Cinders",
        5: "The Midsummer<br>Flame",
        6: "Morning<br>Comes",
    }[k]
    typ = (
        f'<div class="lp{" day" if k == 6 else ""}" style="--i:{ink}"><div class="k"><span>The Lamplighters of</span>Gloamhaven</div>'
        f'<div class="ti">{title}</div><div class="bk">Book {["", "One", "Two", "Three", "Four", "Five", "Six"][k]}</div><div class="wm">Ochorus</div></div>'
    )
    return f'<svg viewBox="0 0 600 800"><defs>{defs}</defs>{s}</svg>', typ


CSS = """
.lp{position:absolute;inset:0;text-align:center;color:var(--i)}
.lp .k{position:absolute;top:5cqw;left:0;right:0;font:700 6.4cqw/1 'Cinzel';letter-spacing:.08em;color:#ffcf87;text-shadow:0 0 3cqw rgb(255 170 60/.6)}
.lp .k span{display:block;font:600 2.9cqw/1 'Cinzel';letter-spacing:.32em;margin-bottom:1.4cqw;color:#f3dcae}
.lp .ti{position:absolute;top:22cqw;left:4cqw;right:4cqw;font:800 10.6cqw/1.02 'Cinzel';letter-spacing:.01em;text-shadow:0 .4cqw 2cqw rgb(0 0 0/.6),0 0 6cqw rgb(255 180 80/.35)}
.lp .bk{position:absolute;top:47cqw;left:0;right:0;font:600 3.2cqw/1 'Cinzel';letter-spacing:.4em;color:#ffcf87}
.lp .bk::before,.lp .bk::after{content:'';display:inline-block;width:7cqw;height:1px;background:currentColor;vertical-align:.8cqw;margin:0 2cqw}
.lp .wm{position:absolute;bottom:3.4cqw;left:0;right:0;font:italic 600 3.6cqw/1 'Fraunces';color:#f3dcae;opacity:.85}
.lp.day .k,.lp.day .bk{color:#8a3a1a;text-shadow:none}.lp.day .k span{color:#6a3a1a}.lp.day .ti{text-shadow:0 0 5cqw rgb(255 240 200/.9)}.lp.day .wm{color:#5a2e1a}
.shelf .lp .wm,.shelf .lp .bk{display:none}
.shelf .lp .ti{font-size:12.4cqw;top:23cqw}
.shelf .lp .k span{font-size:4cqw;letter-spacing:.1em}
"""


def walker(x, y, sc, c, glow="#ffb54d", lit="#ffe2a0"):
    """A cloaked child holding a lantern out in front."""
    return (
        f'<g transform="translate({x} {y}) scale({sc})"><circle cx="46" cy="-52" r="80" fill="{glow}" opacity=".5" filter="url(#b40)"/><g fill="{c}">'
        '<path d="M-17 -98 C-20 -128 14 -134 17 -100 C10 -92 -10 -92 -17 -98Z"/>'
        '<path d="M-12 -98 C-30 -60 -38 -24 -46 0 L30 0 C26 -30 22 -70 12 -98Z"/>'
        '<path d="M-14 -96 C-40 -92 -60 -80 -72 -70 C-50 -76 -34 -80 -14 -84Z"/>'
        '<path d="M6 -86 L40 -66" stroke="'
        + c
        + '" stroke-width="7" stroke-linecap="round"/>'
        '<rect x="-30" y="-6" width="14" height="8" rx="3"/><rect x="8" y="-6" width="14" height="8" rx="3"/></g>'
        f'<circle cx="46" cy="-52" r="26" fill="{glow}" opacity=".6" filter="url(#b8)"/>'
        f'<line x1="40" y1="-66" x2="46" y2="-62" stroke="{c}" stroke-width="3"/><rect x="38" y="-62" width="16" height="22" fill="{lit}"/></g>'
    )


def stars_(seed, n, ymax):
    r_ = R(seed)
    return "".join(
        f'<circle cx="{r_.uniform(0, 600):.0f}" cy="{r_.uniform(0, ymax):.0f}" r="{r_.uniform(0.6, 1.6):.1f}" fill="#fff" opacity="{r_.uniform(0.3, 0.9):.2f}"/>'
        for _ in range(n)
    )


def more(k):
    paint = (
        '<rect width="600" height="800" filter="url(#paint)" style="mix-blend-mode:overlay" opacity=".45"/>'
        + grain(0.18)
    )
    if k == 3:  # Vaelport: a harbour lit by cold glowstones, one small gold flame
        defs = DEFS + lin("sk", "#0e2236", "#1d4a66", "#4f86a0", "#9cc6d0")
        s = '<rect width="600" height="800" fill="url(#sk)"/>' + stars_(13, 60, 300)
        s += roofs(
            600, 31, "#173246", hmin=80, hmax=200, lit="#d9f4ff", tower=(420, 230)
        )
        s += '<g fill="#d9f4ff" opacity=".35" filter="url(#b20)"><circle cx="420" cy="340" r="70"/><circle cx="120" cy="470" r="60"/><circle cx="300" cy="500" r="80"/></g>'
        s += fog(560, 80, "#bfe3ee", 0.35)
        s += '<rect y="610" width="600" height="190" fill="#0d2232"/>'
        s += "".join(
            f'<rect x="{x}" y="620" width="3" height="{180}" fill="#d9f4ff" opacity=".18" filter="url(#b8)"/>'
            for x in range(40, 600, 46)
        )
        s += (
            '<g fill="#081622"><path d="M60 640 L230 640 L210 680 L80 680Z"/><rect x="140" y="470" width="6" height="170"/><path d="M146 480 L210 600 L146 600Z"/><path d="M140 500 L90 610 L140 610Z"/></g>'
            '<g fill="#d9f4ff"><circle cx="143" cy="466" r="6"/><circle cx="210" cy="640" r="4"/></g>'
        )
        s += '<path d="M300 820 L300 700 L620 700 L620 820Z" fill="#081622"/>'
        s += walker(430, 700, 1.5, "#050d14")
        return defs, s + paint, "#e6f6ff"
    if k == 4:  # the Hill of Cinders: the dark before morning, one dim lamp climbing
        defs = DEFS + lin("sk", "#1a1420", "#3a2630", "#7a3c34", "#c8643a")
        s = '<rect width="600" height="800" fill="url(#sk)"/>' + stars_(17, 50, 320)
        s += '<path d="M-20 820 L-20 640 C120 600 220 470 320 420 C380 390 430 420 480 470 C540 530 580 560 620 570 L620 820Z" fill="#241a1e"/>'
        s += '<path d="M-20 820 L-20 700 C140 680 260 640 360 600 C440 570 520 600 620 640 L620 820Z" fill="#150f12"/>'
        r_ = R(4)
        s += (
            "<g>"
            + "".join(
                f'<circle cx="{r_.uniform(0, 600):.0f}" cy="{r_.uniform(440, 800):.0f}" r="{r_.uniform(1, 3):.1f}" fill="#ff7a3a" opacity="{r_.uniform(0.4, 1):.2f}"/>'
                for _ in range(90)
            )
            + "</g>"
        )
        s += '<path d="M320 420 C300 470 330 520 300 580 C280 620 320 660 300 720" stroke="#3a2a2a" stroke-width="10" fill="none" stroke-dasharray="14 10"/>'
        s += '<circle cx="320" cy="420" r="90" fill="#ffb06a" opacity=".25" filter="url(#b40)"/>'
        s += walker(296, 640, 1.25, "#0b0709", glow="#ff9a4a")
        return defs, s + paint, "#ffe0c8"
    if k == 5:  # Midsummer: a flame resting on every hill
        defs = DEFS + lin("sk", "#26406a", "#6f78a0", "#e7a06a", "#ffd88a")
        s = '<rect width="600" height="800" fill="url(#sk)"/>'
        s += '<circle cx="300" cy="560" r="170" fill="#fff0b8" opacity=".6" filter="url(#b40)"/>'
        hills = [
            (520, "#5a6a8a", 20, 2.4, 61),
            (570, "#3f5070", 26, 1.8, 62),
            (630, "#2b3854", 22, 2.2, 63),
            (700, "#1a2238", 18, 1.4, 64),
        ]
        for i, (y, c, a, w, sd) in enumerate(hills):
            s += f'<path d="{ridge(y, a, w, sd, 2)}" fill="{c}"/>'
            r_ = R(sd)
            for _ in range(3 + i):
                fx = r_.uniform(40, 560)
                fy = y - a * 0.6 + r_.uniform(-6, 6)
                sc = 0.5 + i * 0.25
                s += (
                    f'<circle cx="{fx:.0f}" cy="{fy - 8 * sc:.0f}" r="{30 * sc:.0f}" fill="#ffb54d" opacity=".55" filter="url(#b20)"/>'
                    f'<path transform="translate({fx:.0f} {fy:.0f}) scale({sc:.2f})" d="M0 0 C-10 -8 -12 -22 0 -36 C2 -24 12 -20 8 -8 C6 -2 3 0 0 0Z" fill="#ffd270"/>'
                )
        s += walker(220, 760, 1.6, "#0c1020", glow="#ffc061")
        s += embers(23, 300, 520, 90, 60)
        return defs, s + paint, "#fff1d6"
    # 6: Morning Comes: the sun golden again over the Bright Mountain
    defs = DEFS + lin("sk", "#f0b45a", "#ffd38a", "#ffe9b8", "#f6c483")
    s = '<rect width="600" height="800" fill="url(#sk)"/>'
    s += '<circle cx="300" cy="470" r="240" fill="#fff6d8" opacity=".7" filter="url(#b40)"/><circle cx="300" cy="470" r="70" fill="#fffaf0"/>'
    s += f'<g fill="#fff4cf" opacity=".35">{rays(300, 470, 80, 700, 18, 3)}</g>'
    s += '<path d="M60 600 L240 400 L300 440 L360 380 L560 600Z" fill="#c9875a"/><path d="M300 440 L360 380 L400 425 L350 430Z" fill="#fff0d0"/>'
    s += '<path d="M470 600 L480 420 L486 380 L492 420 L500 600Z" fill="#3a2a2e" opacity=".7"/><path d="M484 380 L490 340 L496 380Z" fill="#3a2a2e" opacity=".7"/>'
    s += fog(560, 60, "#ffe7c0", 0.6)

    def wv(y, c, ph):
        pts = []
        x = -30
        while x <= 640:
            pts.append((x, y + 6 * math.sin((x + ph) / 30)))
            x += 15
        return f'<path d="{smooth(pts, False)} L640 820 L-30 820Z" fill="{c}"/>'

    s += wv(600, "#d99a5a", 0) + wv(650, "#b8754a", 40) + wv(710, "#8a5238", 80)
    s += "".join(
        f'<rect x="{x}" y="{y}" width="{w}" height="3" fill="#fff2c8" opacity=".8"/>'
        for x, y, w in [
            (250, 612, 100),
            (270, 630, 60),
            (230, 660, 140),
            (280, 690, 40),
        ]
    )
    s += (
        '<g fill="#3a1e14" transform="translate(220 700)"><path d="M-80 0 C-40 26 60 26 100 -6 L92 18 C50 40 -40 40 -72 18Z"/><rect x="-3" y="-140" width="6" height="140"/>'
        '<path d="M6 -134 C60 -110 66 -50 6 -16Z"/></g>'
    )
    s += "".join(
        f'<path d="M{x} {y} q8 -7 16 0 q8 -7 16 0" stroke="#7a4a30" stroke-width="3" fill="none"/>'
        for x, y in [(380, 300), (420, 280), (150, 330)]
    )
    return defs, s + grain(0.15), "#3a1e14"
