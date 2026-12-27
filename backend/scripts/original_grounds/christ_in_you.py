"""The Christ in You ground (2026-12-27): a cracked clay jar on a dark table, lit
from inside, the light coming out through the breaks (2 Corinthians 4:7,
"treasure in jars of clay"; the book's lessons on the alabaster jar and the
breaking of the outer man; Colossians 1:27, "Christ in you, the hope of glory").

    python3 backend/scripts/original_grounds/christ_in_you.py OUTDIR

`BookCover` sets white type over this ground, so the composition keeps clear of
the framed cover's rows: byline y102-131, title and its two-line subtitle down
to about y510, mark y664-747 (x232-368). The wall behind the type is dark and
plain, the jar stands in the gap between the subtitle and the mark, and the mark
sits on the dark front of the table.

CHROME defaults to macOS Chrome; set CHROME to any Chromium binary elsewhere.
"""

import os
import pathlib
import subprocess
import sys

from PIL import Image

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path.cwd()
CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
SLUG = "christ-in-you"

JAR = (
    "M280 541 H320 C323 541 323 547 320 548 C317 553 318 558 324 562 "
    "C346 572 355 590 352 608 C349 628 335 641 325 645 H275 "
    "C265 641 251 628 248 608 C245 590 254 572 276 562 C282 558 283 553 280 548 C277 547 277 541 280 541Z"
)
CRACKS = [
    "M306 563 L299 576 L309 587 L300 601 L311 615 L304 634",
    "M309 587 L326 582 L339 591",
    "M300 601 L284 597 L273 606 L262 602",
    "M311 615 L327 619 L333 630",
    "M299 576 L283 573",
]
#: A shard gone from the jar's side, where the light comes out strongest.
GAP = "M300 601 L309 587 L322 593 L324 606 L311 615Z"

cracks = "".join(f'<path d="{c}"/>' for c in CRACKS)

HTML = f"""<!doctype html><html><body style="margin:0;background:#000">
<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">
<defs>
<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#0d1420"/><stop offset=".55" stop-color="#172230"/><stop offset=".8" stop-color="#2a2a30"/></linearGradient>
<radialGradient id="halo" cx="300" cy="602" r="230" gradientUnits="userSpaceOnUse" gradientTransform="translate(0 210) scale(1 .65)">
  <stop offset="0" stop-color="#f4b456" stop-opacity=".6"/><stop offset=".45" stop-color="#d98a3a" stop-opacity=".2"/><stop offset="1" stop-color="#d98a3a" stop-opacity="0"/></radialGradient>
<linearGradient id="table" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a2519"/><stop offset=".25" stop-color="#21150f"/><stop offset="1" stop-color="#120c0a"/></linearGradient>
<radialGradient id="pool" cx="300" cy="646" r="190" gradientUnits="userSpaceOnUse" gradientTransform="translate(0 575) scale(1 .11)">
  <stop offset="0" stop-color="#f7bd62" stop-opacity=".75"/><stop offset="1" stop-color="#f7bd62" stop-opacity="0"/></radialGradient>
<linearGradient id="clay" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5a2f1d"/><stop offset=".45" stop-color="#a9623a"/><stop offset="1" stop-color="#4a2517"/></linearGradient>
<filter id="glow" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="5"/></filter>
<filter id="wide" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="13"/></filter>
<clipPath id="in"><path d="{JAR}"/></clipPath>
<radialGradient id="vig" cx="300" cy="420" r="560" gradientUnits="userSpaceOnUse"><stop offset=".5" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".45"/></radialGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#fff" fill-opacity=".035"/><circle cx="3" cy="3" r=".6" fill="#000" fill-opacity=".1"/></pattern>
</defs>
<rect width="600" height="800" fill="url(#wall)"/>
<rect width="600" height="800" fill="url(#halo)"/>
<rect y="636" width="600" height="164" fill="url(#table)"/>
<ellipse cx="300" cy="646" rx="190" ry="21" fill="url(#pool)"/>
<ellipse cx="300" cy="542" rx="17" ry="8" fill="#ffd98a" filter="url(#wide)"/>
<path d="{JAR}" fill="url(#clay)"/>
<g clip-path="url(#in)">
  <path d="M244 566 Q300 580 356 566 M246 628 Q300 641 354 628" fill="none" stroke="#3b1d12" stroke-opacity=".5" stroke-width="2"/>
  <g fill="none" stroke="#ffb547" stroke-width="7" stroke-linejoin="round" filter="url(#glow)">{cracks}</g>
  <path d="{GAP}" fill="#ffcf70" stroke="#ffcf70" stroke-width="8" filter="url(#glow)"/>
</g>
<g fill="none" stroke="#ffe9b4" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round">{cracks}</g>
<path d="{GAP}" fill="#fff6dc"/>
<path d="{GAP}" fill="#ffd27a" filter="url(#wide)" opacity=".8"/>
<ellipse cx="300" cy="543" rx="19" ry="2.6" fill="#ffe3a0"/>
<rect width="600" height="800" fill="url(#vig)"/>
<rect width="600" height="800" fill="url(#grain)"/>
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
