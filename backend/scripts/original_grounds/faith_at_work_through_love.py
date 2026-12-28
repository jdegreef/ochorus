"""The Faith at Work through Love ground (2026-12-28): a cottage at the edge of a
snowy village after dark, its door open and lit, and one line of footprints
leading to it. John Wesley at eighty-one walked the London streets for five days
in melting snow, begging money to clothe the poor (Journal, January 4, 1785);
the book opens its part on money and mercy with him there. Galatians 5:6,
"faith at work through love". No likeness.

    python3 backend/scripts/original_grounds/faith_at_work_through_love.py OUTDIR

`BookCover` sets white type over this ground, so the sky behind the byline, title
and subtitle (down to about y510) is dark and plain, the cottage stands in the gap
above the mark, and the mark (y664-747, x232-368) sits on shadowed snow, with the
footprints passing to its left.

CHROME defaults to macOS Chrome; set CHROME to any Chromium binary elsewhere.
"""

import os
import pathlib
import random
import subprocess
import sys

from PIL import Image

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
SLUG = "faith-at-work-through-love"

rng = random.Random(1785)
FLAKES = "".join(
    f'<circle cx="{rng.uniform(0, 600):.0f}" cy="{rng.uniform(20, 640):.0f}" '
    f'r="{rng.uniform(0.6, 1.7):.1f}" fill-opacity="{rng.uniform(0.12, 0.38):.2f}"/>'
    for _ in range(90)
)


def steps(n: int = 13) -> str:
    """Footprints from the bottom left to the door, shrinking as they go."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        x = (1 - t) ** 2 * 96 + 2 * t * (1 - t) * 190 + t**2 * 383
        y = 792 - (792 - 638) * (1 - (1 - t) ** 1.7)
        size = 1 - 0.72 * t
        side = (7 if i % 2 else -7) * size
        out.append(
            f'<ellipse cx="{x + side:.1f}" cy="{y:.1f}" rx="{5.2 * size:.1f}" '
            f'ry="{7.6 * size:.1f}" transform="rotate({28 + 30 * t:.0f} {x + side:.1f} {y:.1f})"/>'
        )
    return "".join(out)


HTML = f"""<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0c1626"/><stop offset=".5" stop-color="#17263d"/><stop offset=".78" stop-color="#2d405c"/></linearGradient>
<linearGradient id="snow" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#7488a6"/><stop offset=".25" stop-color="#4a5e7e"/><stop offset="1" stop-color="#1f2d45"/></linearGradient>
<radialGradient id="halo"><stop offset="0" stop-color="#ffc766" stop-opacity=".6"/><stop offset=".5" stop-color="#f0a040" stop-opacity=".16"/><stop offset="1" stop-color="#f0a040" stop-opacity="0"/></radialGradient>
<linearGradient id="door" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd98c"/><stop offset="1" stop-color="#fff2cc"/></linearGradient>
<linearGradient id="spill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffdf9c" stop-opacity=".9"/><stop offset="1" stop-color="#ffc766" stop-opacity="0"/></linearGradient>
<linearGradient id="wall" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2c2a30"/><stop offset=".5" stop-color="#3f3836"/><stop offset="1" stop-color="#25252d"/></linearGradient>
<filter id="soft" x="-.5" y="-.5" width="2" height="2"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="smoke" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="4"/></filter>
</defs>
<rect width="600" height="800" fill="url(#sky)"/>
<g fill="#1a2940">
  <path d="M0 624 V588 L34 566 L68 588 V584 L98 562 L128 584 V624Z"/>
  <path d="M138 624 V586 H147 V546 L155 516 L163 546 V586 L196 572 L222 588 V624Z"/>
  <path d="M500 624 V590 L532 568 L566 590 V580 L600 560 V624Z"/>
</g>
<g fill="#8fa3c0" fill-opacity=".5">
  <path d="M0 588 L34 566 L68 588 L62 588 L34 571 L4 591Z M68 584 L98 562 L128 584 L122 584 L98 567 L74 584Z M500 590 L532 568 L566 590 L560 590 L532 573 L506 590Z M566 580 L600 560 V566 L572 581Z M163 586 L196 572 L222 588 L215 588 L196 577 L166 590Z"/>
</g>
<g fill="#ffcf7a" fill-opacity=".75"><rect x="30" y="597" width="7" height="8"/><rect x="528" y="598" width="7" height="8"/></g>
<path d="M0 622 C120 606 240 624 360 616 C460 610 540 622 600 614 V800 H0Z" fill="url(#snow)"/>
<ellipse cx="385" cy="600" rx="170" ry="92" fill="url(#halo)"/>
<path d="M441 536 C450 520 436 510 447 494" fill="none" stroke="#a9b7cc" stroke-opacity=".4" stroke-width="7" stroke-linecap="round" filter="url(#smoke)"/>
<rect x="434" y="538" width="15" height="32" fill="#2a262a"/><rect x="432" y="534" width="19" height="6" rx="2" fill="#c6d2e4"/>
<rect x="326" y="582" width="134" height="56" fill="url(#wall)"/>
<path d="M312 586 L346 546 H440 L474 586Z" fill="#b9c7dc"/>
<path d="M312 586 L346 546 H440 L474 586 L467 586 L436 553 H350 L319 586Z" fill="#dfe7f2"/>
<path d="M312 585 H474 V590 Q466 596 458 590 T438 591 T414 590 T388 592 T360 590 T334 591 T312 590Z" fill="#dfe7f2"/>
<rect x="369" y="595" width="28" height="43" fill="#1b1614"/><rect x="372" y="598" width="22" height="40" fill="url(#door)"/>
<path d="M394 598 L408 602 V642 L394 638Z" fill="#4c2f1e"/>
<g><rect x="420" y="600" width="24" height="20" fill="#ffd27c"/><path d="M432 600 V620 M420 610 H444" stroke="#3a2a22" stroke-width="2"/><rect x="417" y="620" width="30" height="4" fill="#dfe7f2"/></g>
<g><rect x="337" y="600" width="20" height="20" fill="#ffd27c"/><path d="M347 600 V620 M337 610 H357" stroke="#3a2a22" stroke-width="2"/><rect x="334" y="620" width="26" height="4" fill="#dfe7f2"/></g>
<path d="M372 638 H394 L424 700 H330Z" fill="url(#spill)" filter="url(#soft)" opacity=".75"/>
<path d="M300 640 Q345 632 369 639 M397 640 Q440 633 486 641" stroke="#c9d6e8" stroke-opacity=".6" stroke-width="4" fill="none" stroke-linecap="round"/>
<g fill="#131d30" fill-opacity=".75">{steps()}</g>
<g fill="#fff">{FLAKES}</g>
</svg></body></html>"""


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    page = OUT / f"{SLUG}.html"
    page.write_text(HTML)
    png = OUT / f"{SLUG}@2x.png"
    subprocess.run(
        [
            CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
            "--force-device-scale-factor=2", "--window-size=600,800",
            f"--screenshot={png}", f"file://{page}",
        ],
        capture_output=True,
    )  # fmt: skip
    Image.open(png).convert("RGB").resize((600, 800), Image.LANCZOS).save(
        OUT / f"{SLUG}.jpg", quality=90
    )
    print("drew", SLUG)
