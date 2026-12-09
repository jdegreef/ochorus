"""Real Questions, direction: a page from a school notebook.

Ruled paper with a red margin, a strip of masking tape across the top and a few
pen doodles: question marks, an arrow, a star and a red ring at the foot. No
words: the `notebook` layout in cover-type.css writes the series on the tape in
marker, the subtitle on the ruled lines in blue pen and the book's numeral in
the red ring, in each edition's own language. The tape changes colour by book.
"""

from kit import R, math, smooth

KEYS = [1, 2, 3]
TAPE = {1: "#f2d66b", 2: "#f7a8c4", 3: "#9fd3f2"}
PAPER = "#fbfaf4"
PEN = "#1f3a93"
RED = "#d2312b"
LINE0, GAP = 156, 44


def wobble(pts, seed, j=1.6):
    r = R(seed)
    return smooth([(x + r.uniform(-j, j), y + r.uniform(-j, j)) for x, y in pts], False)


def qmark(x, y, s, seed, c=PEN, w=4.2):
    """A quick pen question mark, its foot at (x, y), s tall."""
    k = s / 100
    hook = [
        (x - 26 * k, y - 74 * k),
        (x - 18 * k, y - 96 * k),
        (x + 6 * k, y - 100 * k),
        (x + 26 * k, y - 84 * k),
        (x + 22 * k, y - 60 * k),
        (x + 2 * k, y - 46 * k),
        (x, y - 26 * k),
    ]
    return (
        f'<path d="{wobble(hook, seed)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="{x + 1}" cy="{y - 4 * k}" r="{w * 0.95:.1f}" fill="{c}"/>'
    )


def cover(k):
    r = R(40 + k)
    defs = (
        '<filter id="fibre" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="3" seed="4"/>'
        '<feColorMatrix values="0 0 0 0 .45  0 0 0 0 .42  0 0 0 0 .36  0 0 0 -1.7 1.08"/></filter>'
        '<filter id="tapeTex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".05 .6" numOctaves="2" seed="8"/>'
        '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -1.2 .75"/></filter>'
        '<filter id="shadow" x="-10%" y="-30%" width="120%" height="170%"><feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#3a2a10" flood-opacity=".28"/></filter>'
    )
    s = f'<rect width="600" height="800" fill="{PAPER}"/>'
    for y in range(LINE0, 800, GAP):
        s += f'<rect x="0" y="{y}" width="600" height="1.6" fill="#a9c4e8"/>'
    s += '<rect x="86" y="0" width="2.4" height="800" fill="#e58a8a"/><rect x="92" y="0" width="1.2" height="800" fill="#e58a8a" opacity=".7"/>'
    # three punched holes down the left edge
    for y in (150, 400, 650):
        s += f'<circle cx="38" cy="{y}" r="15" fill="#e9e5d8"/><circle cx="38" cy="{y}" r="15" fill="none" stroke="#cfc9b6" stroke-width="1.4"/>'
    s += '<rect width="600" height="800" filter="url(#fibre)" opacity=".5" style="mix-blend-mode:multiply"/>'
    # doodles in the lower right, under where the subtitle ends
    s += qmark(470, 520, 120, k * 3)
    s += qmark(392, 600, 70, k * 3 + 1, w=3.6)
    s += qmark(530, 640, 54, k * 3 + 2, w=3.2)
    # a star and an arrow pointing at the questions
    st = []
    for i in range(10):
        a = -1.5708 + i * 0.6283
        rr = 26 if i % 2 == 0 else 11
        st.append(
            (
                150 + rr * math.cos(a) + r.uniform(-1.5, 1.5),
                560 + rr * math.sin(a) + r.uniform(-1.5, 1.5),
            )
        )
    st.append(st[0])
    s += f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in st)}" fill="none" stroke="{PEN}" stroke-width="3" stroke-linejoin="round"/>'
    s += f'<path d="{wobble([(196, 640), (250, 662), (310, 650), (350, 616)], k + 9)}" fill="none" stroke="{PEN}" stroke-width="3.4" stroke-linecap="round"/>'
    s += f'<path d="M336 612 L352 614 L348 630" fill="none" stroke="{PEN}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
    # the red ring the numeral is written in
    ring = [
        (
            476 + 82 * math.cos(t / 10 * 6.6 - 2.6),
            732 + 40 * math.sin(t / 10 * 6.6 - 2.6),
        )
        for t in range(0, 11)
    ]
    s += f'<path d="{wobble(ring, k + 20, 1.2)}" fill="none" stroke="{RED}" stroke-width="4.4" stroke-linecap="round" transform="rotate(-6 476 732)"/>'
    # masking tape across the top, torn ends
    right = " ".join(f"L{530 + r.uniform(0, 7):.1f} {y}" for y in range(52, 134, 8))
    left = " ".join(f"L{70 - r.uniform(0, 7):.1f} {y}" for y in range(126, 44, -8))
    tape = f"M70 44 L530 44 {right} L530 134 L70 134 {left} Z"
    s += (
        f'<g transform="rotate(-4 300 88)" filter="url(#shadow)"><path d="{tape}" fill="{TAPE[k]}" opacity=".94"/>'
        f'<path d="{tape}" filter="url(#tapeTex)" opacity=".45" style="mix-blend-mode:soft-light"/></g>'
    )
    return f'<svg viewBox="0 0 600 800"><defs>{defs}</defs>{s}</svg>', ""
