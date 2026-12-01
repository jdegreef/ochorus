"""Brave for God, direction: a 1930s travel poster, one destination per book."""

from kit import GRAIN_DEFS, grain, math, person

KEYS = [1, 2, 3, 4]
NAMES = {
    1: "Crowther · Slessor · Hudson Taylor · Müller · Aylward · Carmichael",
    2: "Carey · Livingstone · Kivengere · Ramabai · ten Boom · Liddell",
    3: "Judson · the Elliots · Sundar Singh · Lottie Moon · Roseveare · Nsibambi",
    4: "Paton · Mary Jones · Liele · C. T. Studd · Trotter · Ida Scudder",
}
PAL = {
    1: ("#f4e3c3", "#e8573c", "#0f5d73", "#173a52"),
    2: ("#f6e2b4", "#e0782c", "#2f6b3a", "#3b2416"),
    3: ("#f3e6cc", "#c8453a", "#4a5f8f", "#26203a"),
    4: ("#f2ead2", "#e46a4a", "#1f8a8a", "#173c44"),
}


def bands(y0, colors, h):
    return "".join(
        f'<rect x="0" y="{y0 + i * h}" width="600" height="{h + 1}" fill="{c}"/>'
        for i, c in enumerate(colors)
    )


def sunburst(cx, cy, c, n=22, o=0.22):
    w = math.radians(360 / n / 4)
    out = ""
    for i in range(n):
        t = math.radians(i * 360 / n)
        out += f'<polygon points="{cx},{cy} {cx + 900 * math.cos(t - w):.0f},{cy + 900 * math.sin(t - w):.0f} {cx + 900 * math.cos(t + w):.0f},{cy + 900 * math.sin(t + w):.0f}"/>'
    return f'<g fill="{c}" opacity="{o}">{out}</g>'


def ship(x, y, s=1):
    return (
        f'<g transform="translate({x} {y}) scale({s})">'
        '<path d="M-190 0 L190 0 L160 46 L-170 46Z" fill="#1b1b22"/><rect x="-190" y="36" width="350" height="10" fill="#c8453a"/>'
        '<rect x="-150" y="-34" width="290" height="34" fill="#f4efe4"/><rect x="-110" y="-58" width="200" height="24" fill="#f4efe4"/>'
        + "".join(
            f'<rect x="{-138 + i * 24}" y="-24" width="12" height="10" fill="#1b1b22"/>'
            for i in range(11)
        )
        + '<path d="M-60 -58 L-50 -128 L-14 -128 L-24 -58Z" fill="#c8453a"/><path d="M10 -58 L20 -128 L56 -128 L46 -58Z" fill="#c8453a"/>'
        '<rect x="-52" y="-128" width="38" height="12" fill="#1b1b22"/><rect x="18" y="-128" width="38" height="12" fill="#1b1b22"/>'
        '<path d="M-40 -140 C-60 -190 -10 -200 -40 -250" stroke="#f4efe4" stroke-width="18" fill="none" stroke-linecap="round" opacity=".85"/>'
        "</g>"
    )


def scene(k):
    p, a, b, d = PAL[k]
    if k == 1:  # the voyage out
        s = bands(0, ["#f2b38a", "#f5c595", "#f8d6a2", "#fbe5b3"], 130)
        s += sunburst(300, 470, "#fff6e0", 26, 0.35)
        s += '<circle cx="300" cy="470" r="120" fill="#f7b23b"/>'
        s += "".join(
            f'<rect x="170" y="{470 + i * 16}" width="260" height="7" fill="#f8d38f"/>'
            for i in range(1, 8)
        )
        s += bands(
            520, ["#2a8ca0", "#1f7a90", "#176a80", "#105a70", "#0b4a5f", "#083c4e"], 48
        )
        s += "".join(
            f'<path d="M{x} {y} q18 -8 36 0" stroke="#7ec7d0" stroke-width="4" fill="none"/>'
            for x, y in [
                (60, 600),
                (480, 590),
                (120, 690),
                (400, 680),
                (260, 740),
                (520, 750),
            ]
        )
        s += ship(300, 560, 1.15)
        s += "".join(
            f'<path d="M{x} {y} q8 -7 16 0 q8 -7 16 0" stroke="{d}" stroke-width="3.5" fill="none"/>'
            for x, y in [(110, 260), (150, 236), (460, 280)]
        )
    if k == 2:  # across Africa on foot
        s = bands(0, ["#f0a050", "#f4b463", "#f7c777", "#fad98c"], 130)
        s += sunburst(300, 500, "#fff3d0", 24, 0.35)
        s += '<circle cx="300" cy="500" r="110" fill="#fff0c4"/>'
        s += '<path d="M150 560 L300 380 L330 410 L360 390 L470 560Z" fill="#8a5a8a"/><path d="M262 426 L300 380 L330 410 L360 390 L374 410 L330 440 L300 420Z" fill="#f6efe6"/>'
        s += bands(560, ["#c9a24a", "#b88f3c", "#a37b30", "#8e6826", "#79561e"], 48)
        # acacia
        s += (
            f'<g fill="{d}"><path d="M440 650 L452 600 L430 560 L440 556 L458 590 L470 552 L480 556 L466 604 L470 650Z"/>'
            '<ellipse cx="470" cy="548" rx="120" ry="16"/><ellipse cx="430" cy="534" rx="70" ry="13"/><ellipse cx="510" cy="532" rx="64" ry="12"/></g>'
        )
        s += (
            person(190, 650, 175, d, arm=(36, 8))
            + f'<ellipse cx="190" cy="510" rx="30" ry="6" fill="{d}"/><rect x="178" y="494" width="24" height="16" rx="4" fill="{d}"/>'
        )
        s += f'<rect x="224" y="496" width="6" height="160" fill="{d}" transform="rotate(8 226 576)"/>'
        s += "".join(
            f'<g fill="{d}" transform="translate({x} {y}) scale({sc})"><ellipse cx="0" cy="0" rx="22" ry="10"/><rect x="-16" y="4" width="4" height="22"/><rect x="12" y="4" width="4" height="22"/><path d="M18 -4 L30 -40 L36 -40 L26 -2Z"/><circle cx="33" cy="-42" r="5"/></g>'
            for x, y, sc in [(80, 610, 1.1), (126, 618, 0.85)]
        )
    if k == 3:  # rivers and mountains of Asia
        s = bands(0, ["#e9a3a0", "#efb6a6", "#f4c9ae", "#f8dcb8"], 130)
        s += sunburst(300, 430, "#fff2e2", 26, 0.35)
        s += f'<circle cx="300" cy="430" r="96" fill="{a}"/>'
        s += '<path d="M-20 600 C60 480 110 420 170 500 C210 420 250 380 300 470 C350 400 420 360 470 470 C520 430 570 460 620 520 L620 820 L-20 820Z" fill="#7a86b8"/>'
        s += '<path d="M-20 650 C80 580 150 560 230 620 C300 560 400 560 460 610 C520 580 580 600 620 620 L620 820 L-20 820Z" fill="#4a5f8f"/>'
        # pagoda on the far hill
        s += (
            f'<g fill="{d}" transform="translate(470 470)">'
            + "".join(
                f'<path d="M{-40 + i * 7} {-i * 30} L{40 - i * 7} {-i * 30} L{30 - i * 7} {-i * 30 - 12} L{-30 + i * 7} {-i * 30 - 12}Z"/><rect x="{-22 + i * 5}" y="{-i * 30 - 30}" width="{44 - i * 10}" height="18"/>'
                for i in range(4)
            )
            + '<rect x="-2" y="-150" width="4" height="30"/></g>'
        )
        s += bands(
            620, ["#6f9fc0", "#5b8db0", "#4a7c9f", "#3a6b8e", "#2f5a7a", "#264c68"], 30
        )
        s += (
            f'<g transform="translate(250 630)" fill="{d}"><path d="M-110 0 C-60 30 60 30 120 -10 L110 20 C60 44 -60 44 -100 20Z"/>'
            '<rect x="-4" y="-150" width="7" height="150"/><path d="M8 -146 L90 -120 L84 -20 L8 -14Z" fill="#c8453a"/>'
            '<path d="M8 -146 L90 -120 M8 -110 L88 -94 M8 -74 L86 -64 M8 -40 L85 -36" stroke="#26203a" stroke-width="3"/></g>'
        )
    if k == 4:  # the islands of the South Seas
        s = bands(0, ["#7fd0d6", "#9ad9d8", "#b8e3d6", "#d6ecd2"], 130)
        s += sunburst(420, 430, "#ffffff", 24, 0.35)
        s += '<circle cx="420" cy="420" r="80" fill="#ffd46a"/>'
        s += '<path d="M60 560 L190 420 C200 410 214 410 224 420 L340 560Z" fill="#5a7a6a"/><path d="M180 430 C190 400 220 400 230 432 C214 424 196 424 180 430Z" fill="#e46a4a"/>'
        s += '<path d="M190 418 C170 380 200 350 186 320 M206 416 C230 380 210 350 236 320" stroke="#f2ead2" stroke-width="7" fill="none" opacity=".7"/>'
        s += bands(560, ["#2fb3b0", "#22a0a0", "#1a8c8f", "#147a80", "#0f6a72"], 40)
        s += '<path d="M330 600 C380 560 520 556 600 580 L600 640 L330 640Z" fill="#f3d9a0"/>'

        def palm(x, y, h, lean):
            out = f'<path d="M{x} {y} C{x + lean * 0.4} {y - h * 0.5} {x + lean * 0.8} {y - h * 0.8} {x + lean} {y - h}" stroke="{d}" stroke-width="9" fill="none"/>'
            tx, ty = x + lean, y - h
            for a in (-160, -120, -60, -20, 20, 200):
                r = math.radians(a)
                out += f'<path d="M{tx} {ty} Q{tx + 50 * math.cos(r):.0f} {ty + 50 * math.sin(r) - 24:.0f} {tx + 86 * math.cos(r):.0f} {ty + 86 * math.sin(r) + 10:.0f}" stroke="{d}" stroke-width="12" fill="none" stroke-linecap="round"/>'
            return out

        s += palm(480, 620, 210, -40) + palm(540, 620, 160, 30)
        s += (
            '<g fill="#173c44" transform="translate(220 640)"><path d="M-120 0 C-80 18 80 18 120 0 L110 14 C60 30 -60 30 -110 14Z"/>'
            '<path d="M-60 -6 L-40 -40 M40 -6 L60 -40" stroke="#173c44" stroke-width="5"/><path d="M-60 -40 L80 -40 L70 -34 L-50 -34Z"/></g>'
        )
        s += person(200, 634, 70, d) + person(250, 632, 60, d)
    return s


def cover(k):
    p, a, b, d = PAL[k]
    s = scene(k)
    frame = f'<path d="M0 0H600V800H0Z M22 22H578V778H22Z" fill-rule="evenodd" fill="{p}"/><rect x="22" y="22" width="556" height="756" fill="none" stroke="{d}" stroke-width="3"/>'
    svg = f'<svg viewBox="0 0 600 800"><defs>{GRAIN_DEFS}</defs>{s}{frame}{grain(0.25)}</svg>'
    typ = (
        f'<div class="bf" style="--p:{p};--a:{a};--d:{d}"><div class="ti">Brave<span>for God</span></div><div class="no">{k}</div>'
        f'<div class="nm">{NAMES[k]}</div><div class="wm">Ochorus</div></div>'
    )
    return svg, typ


CSS = """
.bf{position:absolute;inset:0;color:var(--d)}
.bf .ti{position:absolute;top:6.5cqw;left:7cqw;font:24cqw/.8 'League Gothic';text-transform:uppercase;letter-spacing:.01em;color:var(--d)}
.bf .ti span{display:block;font-size:12.6cqw;letter-spacing:.17em;color:var(--a);margin-top:1.4cqw}
.bf .no{position:absolute;top:7cqw;right:7cqw;width:17cqw;height:17cqw;border-radius:50%;background:var(--d);color:var(--p);display:grid;place-items:center;font:13cqw/1 'League Gothic';box-shadow:0 0 0 1.2cqw var(--p),0 0 0 1.6cqw var(--d)}
.bf .nm{position:absolute;bottom:8.5cqw;left:7cqw;right:7cqw;padding:2.2cqw 3cqw;background:var(--p);font:700 3.3cqw/1.35 'Josefin Sans';letter-spacing:.06em;text-transform:uppercase;text-align:center;border:.5cqw solid var(--d)}
.bf .wm{position:absolute;bottom:4.3cqw;left:0;right:0;text-align:center;font:italic 600 3.4cqw/1 'Fraunces';color:var(--d)}
.shelf .bf .nm,.shelf .bf .wm{display:none}
.shelf .bf .ti{font-size:27cqw}
"""
