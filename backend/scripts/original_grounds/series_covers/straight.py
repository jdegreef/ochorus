"""Straight Talk, direction: poster type on a flat colour.

The ground is only the colour, with a printed grain and a soft fall-off at the
edges: the `teenposter` layout in cover-type.css sets the title huge in
condensed capitals over it, the author (or the series, for the lives) above,
and the edition line ("For Teens") on a yellow sticker. One colour per book, so
a shelf of the series reads as a run of bright spines.
"""

from kit import GRAIN_DEFS, grain

# slug -> the book's colour (its hue slot is in coverLayouts.BOOK_LAYOUT)
BOOKS = {
    "pilgrims-progress-teens": "#2f6b3a",
    "confessions-teens": "#8c1d2c",
    "c-s-lewis-a-life-teens": "#1d4e89",
    "all-of-grace-teens": "#5d3a9b",
    "corrie-ten-boom-a-life-teens": "#c0561b",
    "the-practice-of-the-presence-of-god-teens": "#0f6e6a",
    "a-retrospect-teens": "#a8432f",
    "absolute-surrender-teens": "#2d3f8f",
    "amanda-smith-autobiography-teens": "#7a2e5a",
    "amy-carmichael-a-life-teens": "#0e6b52",
    "c-t-studd-a-life-teens": "#9a5a12",
    "david-livingstone-a-life-teens": "#3f5f1f",
    "elisabeth-elliot-a-life-teens": "#1f5c7a",
    "foxes-book-of-martyrs-teens": "#9e2a22",
    "grace-abounding-teens": "#6b2f8a",
    "hide-it-post-it-say-it-teens": "#1d5f8a",
    "how-to-succeed-in-the-christian-life-teens": "#b0461a",
    "john-hyde-a-life-teens": "#26457a",
    "life-and-diary-of-david-brainerd-teens": "#35604a",
    "life-of-antony-teens": "#8a3b16",
    "mary-slessor-a-life-teens": "#6a2340",
    "mortification-of-sin-teens": "#2b2b6e",
    "orthodoxy-teens": "#a33b2b",
    "pandita-ramabai-a-life-teens": "#b3471f",
    "pensees-teens": "#20566b",
    "samuel-ajayi-crowther-a-life-teens": "#7a4a14",
    "talks-to-the-farmer-teens": "#55701e",
    "the-bruised-reed-teens": "#13665a",
    "the-imitation-of-christ-teens": "#5a2a7a",
    "the-life-of-trust-teens": "#1f4f8f",
    "the-pursuit-of-god-teens": "#8a1f3d",
    "the-secret-of-guidance-teens": "#0f5f7a",
    "the-way-to-god-teens": "#c04a1a",
    "watchman-nee-a-life-teens": "#7a2626",
}
KEYS = list(BOOKS)


def cover(k):
    c = BOOKS[k]
    defs = GRAIN_DEFS + (
        '<radialGradient id="edge" cx=".5" cy=".46" r=".78"><stop offset=".55" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000" stop-opacity=".34"/></radialGradient>'
        '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".10"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    )
    s = f'<rect width="600" height="800" fill="{c}"/>'
    s += '<rect width="600" height="800" fill="url(#sheen)"/><rect width="600" height="800" fill="url(#edge)"/>'
    s += grain(0.22)
    return f'<svg viewBox="0 0 600 800"><defs>{defs}</defs>{s}</svg>', ""
