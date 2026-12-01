"""Anchored, direction: a two-ink risograph poster."""

from kit import GRAIN_DEFS, grain, halftone, lines, math, rad, smooth

KEYS = [1, 2]
INK = {1: ("#ff4f8b", "#00828c"), 2: ("#ff6b2c", "#2b4faa")}
TEXT = {
    1: ("Is It<br>True?", "Who am I? Honest questions and the God who answers them"),
    2: ("Real<br>Life", "Faith for the mind, the screen, the heart and the home"),
}


def anchor(c, dx=0, dy=0, s=1.0, extra=""):
    return (
        f'<g transform="translate({390 + dx} {575 + dy}) rotate(-12) scale({s})" fill="none" stroke="{c}" stroke-linecap="round" {extra}>'
        '<circle cx="0" cy="-196" r="36" stroke-width="26"/><line x1="0" y1="-160" x2="0" y2="176" stroke-width="40"/>'
        '<line x1="-104" y1="-104" x2="104" y2="-104" stroke-width="30"/>'
        '<path d="M-196 50 Q-180 200 0 200 Q180 200 196 50" stroke-width="36"/>'
        f'<path d="M-222 76 L-196 20 L-160 80Z M222 76 L196 20 L160 80Z" fill="{c}" stroke-width="8" stroke-linejoin="round"/></g>'
    )


def cover(k):
    a, b = INK[k]
    defs = (
        GRAIN_DEFS
        + halftone("dotA", a, 10, 3.4, 25)
        + halftone("dotB", b, 8, 2.4, 70)
        + lines("lnA", a, 9, 3.4, 0)
        + rad("fade", "#fff", 1, 0, 0.5, 0.5, 0.5)
        + '<mask id="sunm"><rect width="600" height="800" fill="#000"/><circle cx="300" cy="610" r="250" fill="url(#fade)"/></mask>'
    )
    s = '<rect width="600" height="800" fill="#f4ede0"/>'
    s += '<g style="mix-blend-mode:multiply"><rect width="600" height="800" fill="url(#dotA)" mask="url(#sunm)" opacity=".9"/></g>'
    s += f'<circle cx="300" cy="610" r="130" fill="{a}" style="mix-blend-mode:multiply" filter="url(#ink)"/>'
    # sea: stripes in ink A, a wave edge
    pts = []
    x = -20
    while x <= 620:
        pts.append((x, 668 + 9 * math.sin(x / 30)))
        x += 15
    s += f'<path d="{smooth(pts, False)} L620 820 L-20 820Z" fill="url(#lnA)" style="mix-blend-mode:multiply"/>'
    s += f'<path d="{smooth(pts, False)} L620 820 L-20 820Z" fill="url(#dotB)" style="mix-blend-mode:multiply" opacity=".9"/>'
    # anchor: ink B, with a misregistered ink-A plate under it
    s += f'<g style="mix-blend-mode:multiply" filter="url(#ink)">{anchor(a, 13, 9, 0.92)}</g>'
    s += f'<g filter="url(#ink)">{anchor(b, 0, 0, 0.92)}</g>'
    # rope
    s += f'<path d="M352 380 C470 350 575 430 530 540 S560 700 610 740" stroke="{b}" stroke-width="9" fill="none" stroke-dasharray="16 7" style="mix-blend-mode:multiply"/>'
    s += (
        f'<rect y="752" width="600" height="48" fill="{b}" filter="url(#ink)"/>'
        + grain(0.3)
    )
    title, sub = TEXT[k]
    typ = (
        f'<div class="an" style="--a:{a};--b:{b}"><div class="k"><span>Anchored</span><b>{k}</b></div>'
        f'<div class="ti">{title}</div><div class="su">{sub}</div><div class="ft">30 days with God for teens</div><div class="wm">Ochorus</div></div>'
    )
    return f'<svg viewBox="0 0 600 800"><defs>{defs}</defs>{s}</svg>', typ


CSS = """
.an{position:absolute;inset:0;color:var(--b)}
.an .k{position:absolute;top:6cqw;left:7cqw;display:flex;gap:2cqw;align-items:center}
.an .k span{font:4.4cqw/1 'Anton';letter-spacing:.12em;text-transform:uppercase;background:var(--a);color:#f4ede0;padding:1.4cqw 2.4cqw 1.2cqw;mix-blend-mode:multiply}
.an .k b{font:4.4cqw/1 'Anton';border:.6cqw solid var(--b);border-radius:50%;width:9cqw;height:9cqw;display:grid;place-items:center}
.an .ti{position:absolute;top:15cqw;left:6.5cqw;font:20cqw/.86 'Anton';text-transform:uppercase;letter-spacing:-.005em;mix-blend-mode:multiply;text-shadow:1.1cqw .8cqw 0 color-mix(in srgb,var(--a) 70%,transparent)}
.an .su{position:absolute;top:57cqw;left:7cqw;width:42cqw;font:700 3.5cqw/1.25 'Space Grotesk';color:#2a2420}
.an .ft{position:absolute;bottom:5cqw;left:7cqw;font:700 3.2cqw/1 'Space Grotesk';letter-spacing:.06em;text-transform:uppercase;color:#f4ede0}
.an .wm{position:absolute;bottom:5cqw;right:7cqw;font:italic 600 4cqw/1 'Fraunces';color:#f4ede0}
.shelf .an .su,.shelf .an .ft,.shelf .an .wm{display:none}
.shelf .an .ti{font-size:23cqw}
.shelf .an .k span{font-size:6cqw}
"""
