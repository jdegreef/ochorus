"""They Were Young, direction: a two-colour linocut print."""

from kit import GRAIN_DEFS, R, grain, math, rays, ridge, smooth, star

KEYS = [1, 2, 3, 4]
BLK = "#1e1a17"
PAPER = "#efe5d0"
COL = {1: "#d9472b", 2: "#2f62b0", 3: "#6a44a8", 4: "#e09a1c"}
TEXT = {
    1: ("Called", "Six who met God as teenagers"),
    2: ("Tested", "Six whose faith was tried before they were grown"),
    3: ("Questions", "Six who wrestled with doubt while they were young"),
    4: ("Sent", "Six who did something for God while they were young"),
}


def carved_hill(y, amp, waves, seed, c=BLK, gap=11):
    d = ridge(y, amp, waves, seed, 2, step=30)
    # black hill with white carved contour lines following its top
    out = f'<path d="{d}" fill="{c}"/>'
    for i in range(1, 6):
        d2 = ridge(y + i * gap * 1.4, amp * (1 - i * 0.12), waves, seed, 2, step=30)
        out += f'<path d="{d2.split(" L")[0]}" stroke="{PAPER}" stroke-width="{2.6 - i * 0.25}" fill="none" stroke-dasharray="{30 + i * 12} {8 + i * 4}"/>'
    return out


def figure(x, y, h, pose):
    s = h / 100
    g = f'<g transform="translate({x} {y}) scale({s})" fill="{BLK}">'
    if pose == "stand":  # facing the light, arms a little open
        g += (
            '<circle cx="0" cy="-88" r="11"/><path d="M-12 -74 C-16 -50 -14 -30 -12 0 L-3 0 L0 -36 L3 0 L12 0 C14 -30 16 -50 12 -74Z"/>'
            '<path d="M-10 -70 L-30 -40 L-26 -37 L-6 -60Z"/><path d="M10 -70 L30 -40 L26 -37 L6 -60Z"/>'
            f'<path d="M-6 -66 L-2 -10" stroke="{PAPER}" stroke-width="1.6"/><path d="M6 -66 L4 -14" stroke="{PAPER}" stroke-width="1.6"/>'
        )
    if pose == "lean":  # standing firm, cloak blown back by the wind
        g += (
            '<g transform="rotate(-9)"><path d="M8 -72 C-26 -66 -52 -50 -74 -26 C-46 -36 -26 -40 -4 -40Z"/>'
            '<circle cx="0" cy="-88" r="11"/><path d="M-12 -74 C-16 -50 -14 -30 -16 0 L-6 0 L0 -36 L5 0 L15 0 C14 -30 16 -50 12 -74Z"/>'
            '<path d="M10 -70 L32 -60 L30 -55 L8 -62Z"/>'
            f'<path d="M-62 -32 L-10 -54" stroke="{PAPER}" stroke-width="1.6"/></g>'
        )
    if pose == "sit":  # sitting, looking up
        g += (
            '<circle cx="-6" cy="-60" r="11" /><path d="M-14 -50 C-22 -30 -22 -12 -18 0 L34 0 L36 -12 L8 -16 L2 -48Z"/>'
            f'<path d="M-12 -40 L-6 -8" stroke="{PAPER}" stroke-width="1.6"/>'
        )
    if pose == "walk":  # walking away, pack on back
        g += (
            '<circle cx="0" cy="-88" r="11"/><path d="M-10 -76 L10 -76 L13 -40 L22 0 L13 0 L2 -32 L-8 0 L-17 0 L-11 -40Z"/>'
            '<rect x="-22" y="-74" width="16" height="30" rx="4"/><path d="M12 -70 L30 -60 L32 -4 L28 -4 L26 -56 L10 -62Z"/>'
            f'<path d="M-18 -68 L-10 -50" stroke="{PAPER}" stroke-width="1.6"/>'
        )
    return g + "</g>"


def lamp(x, y, c, s=1):
    return (
        f'<g transform="translate({x} {y}) scale({s})"><circle r="26" fill="{PAPER}"/>'
        f'<g fill="{BLK}">{rays(0, 0, 30, 54, 12, 9)}</g><rect x="-8" y="-12" width="16" height="22" fill="{c}" stroke="{BLK}" stroke-width="3"/>'
        f'<path d="M-10 -12 L10 -12 L6 -18 L-6 -18Z" fill="{BLK}"/></g>'
    )


def scene(k, c):
    s = f'<rect x="40" y="268" width="520" height="482" fill="{c}"/>'
    if k == 1:  # Called: a voice at dawn
        s += f'<circle cx="300" cy="610" r="96" fill="{PAPER}"/>'
        s += f'<g fill="{PAPER}">{rays(300, 610, 120, 420, 18, 5)}</g>'
        s += carved_hill(640, 16, 1, 3)
        s += figure(300, 656, 165, "stand") + lamp(352, 585, c, 0.85)
        r_ = R(5)
        s += "".join(
            f'<g fill="{BLK}">{star(r_.uniform(70, 530), r_.uniform(280, 360), 5, 2, 4)}</g>'
            for _ in range(6)
        )
    if k == 2:  # Tested: the storm
        r_ = R(8)
        s += "".join(
            f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x - 26:.0f}" y2="{y + 60:.0f}" stroke="{BLK}" stroke-width="3"/>'
            for x, y in [(r_.uniform(60, 600), r_.uniform(250, 600)) for _ in range(46)]
        )
        s += f'<path d="M420 260 L380 400 L420 400 L370 540 L470 370 L430 370 L470 260Z" fill="{PAPER}" stroke="{BLK}" stroke-width="4"/>'
        for i in range(4):  # breaking waves
            y = 600 + i * 34
            pts = [(x, y + 18 * math.sin(x / 46 + i)) for x in range(20, 600, 20)]
            s += f'<path d="{smooth(pts, False)} L580 760 L40 760Z" fill="{BLK if i % 2 else c}" stroke="{BLK}" stroke-width="4"/>'
            s += f'<path d="{smooth(pts, False)}" stroke="{PAPER}" stroke-width="3" fill="none" stroke-dasharray="40 14" transform="translate(0 9)"/>'
        s += f'<path d="M40 640 L200 600 L236 616 L236 760 L40 760Z" fill="{BLK}"/>'
        s += figure(160, 610, 165, "lean") + lamp(214, 520, c, 0.8)
    if k == 3:  # Questions: under the stars
        s += f'<circle cx="420" cy="360" r="56" fill="{PAPER}"/><circle cx="446" cy="344" r="50" fill="{c}"/>'
        r_ = R(13)
        for _ in range(70):
            x, y = r_.uniform(60, 540), r_.uniform(270, 600)
            rr = r_.choice([2, 2, 3, 4, 6])
            s += (
                f'<g fill="{PAPER}">{star(x, y, rr * 1.8, rr * 0.6, 4)}</g>'
                if rr > 3
                else f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rr}" fill="{PAPER}"/>'
            )
        s += carved_hill(660, 22, 1.2, 17)
        s += figure(220, 672, 150, "stand") + lamp(300, 648, c, 0.7)
    if k == 4:  # Sent: the road
        s += f'<circle cx="300" cy="470" r="80" fill="{PAPER}"/>'
        s += f'<g fill="{PAPER}">{"".join(f'<rect x="40" y="{470 + i * 14}" width="520" height="5"/>' for i in range(-5, 6))}</g>'
        s += f'<path d="M40 560 L140 500 L210 540 L300 470 L390 540 L460 505 L560 560 L560 760 L40 760Z" fill="{BLK}"/>'
        s += f'<path d="M300 560 C350 610 220 650 300 700 S470 760 470 760 L140 760 C190 730 150 690 200 650 S285 600 300 560Z" fill="{PAPER}"/>'
        s += "".join(
            f'<path d="M{x} {y} q12 -10 24 0 q12 -10 24 0" stroke="{BLK}" stroke-width="3.5" fill="none"/>'
            for x, y in [(130, 330), (180, 300), (420, 320)]
        )
        s += figure(262, 742, 130, "walk")
    # print edge: a rough white border bites into the block
    s += f'<path d="M0 0H600V800H0Z M40 268 H560 V750 H40Z" fill-rule="evenodd" fill="{PAPER}" filter="url(#rough)"/>'
    return s


def cover(k):
    c = COL[k]
    defs = (
        GRAIN_DEFS
        + '<clipPath id="blk"><rect x="32" y="260" width="536" height="498"/></clipPath>'
    )
    s = (
        f'<rect width="600" height="800" fill="{PAPER}"/><g filter="url(#ink)" clip-path="url(#blk)">{scene(k, c)}</g>'
        + grain(0.28)
    )
    title, sub = TEXT[k]
    typ = (
        f'<div class="tw" style="--c:{c}"><div class="k">They Were Young <b>{k}</b></div><div class="ti">{title}</div>'
        f'<div class="su">{sub}</div><div class="wm">Ochorus</div></div>'
    )
    return f'<svg viewBox="0 0 600 800"><defs>{defs}</defs>{s}</svg>', typ


CSS = """
.tw{position:absolute;inset:0;color:#1e1a17;text-align:center}
.tw .k{position:absolute;top:6cqw;left:0;right:0;font:700 3.9cqw/1 'Josefin Sans';letter-spacing:.24em;text-transform:uppercase;color:var(--c)}
.tw .k b{display:inline-grid;place-items:center;width:7cqw;height:7cqw;border-radius:50%;background:var(--c);color:#efe5d0;letter-spacing:0;margin-left:1cqw;vertical-align:-1.3cqw;font-size:4cqw}
.tw .ti{position:absolute;top:13cqw;left:0;right:0;font:17cqw/1 'DM Serif Display';letter-spacing:-.02em}
.tw .su{position:absolute;top:32.5cqw;left:10cqw;right:10cqw;font:italic 3.9cqw/1.15 'DM Serif Display';text-wrap:balance;color:#4a3f33}
.tw .wm{position:absolute;bottom:3.4cqw;left:0;right:0;font:italic 600 3.6cqw/1 'Fraunces';color:#6a5a48}
.shelf .tw .su,.shelf .tw .wm{display:none}
.shelf .tw .ti{font-size:19cqw;top:14cqw}
.shelf .tw .k{font-size:5.4cqw;letter-spacing:.06em}
"""
