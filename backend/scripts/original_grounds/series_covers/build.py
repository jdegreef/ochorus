"""The Originals series grounds of 2026-12: Tell Me the Story 1-9, Anchored 1-2,
They Were Young 1-4, The Lamplighters of Gloamhaven 1-6 and Brave for God 1-4.

One art direction per series, picked by the founder from mockups: a cut-paper
storybook (`tmts.py`), a two-ink risograph poster (`anchored.py`), a linocut
(`twy.py`), a painted fantasy-novel cover (`lamp.py`) and a 1930s travel poster
(`bfg.py`); and, in a second set, poster type for Straight Talk
(`straight.py`), a notebook page for Real Questions (`realq.py`), a gold chain
for The Golden Chain (`chain.py`) and a woodcut sunburst for A Cloud of Praying
Witnesses (`woodcut.py`, since replaced by `spine.py`, a coloured spine and
ribbon on a cream page); and a two-tone paper cut for Learning to Pray With
(`papercut.py`); and an interlace border for The Catena Commentaries
(`interlace.py`). `kit.py` holds the shapes, filters and textures they share. Each
module's `cover(k)` returns the wordless SVG ground and the mockup's type (HTML
and `CSS`), kept as the reference the site's layouts were set from: the type the
site draws lives in `frontend/src/lib/components/cover-type.css` (the
`storybook`, `riso`, `linocut`, `fantasy`, `poster`, `teenposter`, `notebook`,
`chain`, `spine`, `papercut` and `interlace` layouts).

    python3 backend/scripts/original_grounds/series_covers/build.py OUTDIR [slug ...]

renders each ground with headless Chromium (Node's Playwright) at 600x800 and
saves OUTDIR/<slug>.jpg. Copy those to frontend/static/covers/art/; each is
FROZEN by digest in curated_art.ORIGINAL_GROUND, so a redraw ships only with a
deliberate new digest (the ORIGINAL_GROUND ship steps in
.claude/skills/level-up-cover).
"""

import importlib
import json
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import interlace  # noqa: E402  (the series modules sit beside this script)
import lamproad  # noqa: E402
import papercut  # noqa: E402
import spine  # noqa: E402
import straight  # noqa: E402

SERIES = {
    "tmts": {k: f"tell-me-the-story-{k}" for k in range(1, 10)},
    "anchored": {1: "anchored-1", 2: "anchored-2"},
    "twy": {k: f"they-were-young-{k}" for k in range(1, 5)},
    "lamp": dict(
        enumerate(
            [
                "fire-against-the-dark",
                "the-black-stair",
                "the-glowstone-bargain",
                "the-hill-of-cinders",
                "the-midsummer-flame",
                "morning-comes",
            ],
            1,
        )
    ),
    "bfg": {
        1: "brave-for-god",
        2: "brave-for-god-2",
        3: "brave-for-god-3",
        4: "brave-for-god-4",
    },
    # 2026-12, the second set: Straight Talk, Real Questions, The Golden Chain
    # and A Cloud of Praying Witnesses.
    "straight": {k: k for k in straight.KEYS},
    "realq": {k: f"real-questions-{k}" for k in range(1, 4)},
    "chain": {
        k: f"catena-aurea-{g}"
        for k, g in enumerate(["matthew", "mark", "luke", "john"], 1)
    },
    # 2026-12-07: A Cloud of Praying Witnesses moves to a spine and ribbon.
    "spine": spine.SLUGS,
    # 2026-12-06: Learning to Pray With, a two-tone paper cut.
    "papercut": papercut.SLUGS,
    # 2026-12-28: The Catena Commentaries, an interlace border.
    "interlace": interlace.SLUGS,
    # 2026-12-28: A Lamp For The Road, a travel poster like Brave for God.
    "lamproad": lamproad.SLUGS,
}

SHOOT = """
const {chromium} = require('playwright');
const [dir, ...slugs] = process.argv.slice(1);
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 600, height: 800}, deviceScaleFactor: 1});
  for (const s of slugs) {
    await p.goto('file://' + dir + '/' + s + '.html');
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({path: dir + '/' + s + '.png'});
  }
  await b.close();
})();
"""


def main():
    out = pathlib.Path(sys.argv[1]).resolve()
    wanted = set(sys.argv[2:])
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        slugs = []
        for module, keys in SERIES.items():
            m = importlib.import_module(module)
            for k, slug in keys.items():
                if wanted and slug not in wanted:
                    continue
                svg, _type = m.cover(k)
                pathlib.Path(tmp, f"{slug}.html").write_text(
                    '<!doctype html><meta charset="utf-8"><style>html,body{margin:0}'
                    f"svg{{display:block;width:600px;height:800px}}</style>{svg}"
                )
                slugs.append(slug)
        subprocess.run(["node", "-e", SHOOT, tmp, *slugs], check=True)
        for slug in slugs:
            Image.open(pathlib.Path(tmp, f"{slug}.png")).convert("RGB").save(
                out / f"{slug}.jpg", "JPEG", quality=85, optimize=True, progressive=True
            )
    print(json.dumps(slugs))


if __name__ == "__main__":
    main()
