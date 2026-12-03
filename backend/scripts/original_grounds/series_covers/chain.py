"""The Golden Chain, direction: the chain itself.

A heavy gold chain hangs down the right of a deep, leather-dark ground, a
different shade for each Gospel, and beside its links run the names of Fathers
whose words Aquinas linked into it. The `chain` layout in cover-type.css sets
the series in italic at the top left and the Gospel's name large at the foot.

The names are drawn into the ground. They are the one exception to a wordless
ground in this set, and a knowing one: they are proper names that read the
same in the Latin-script languages a translation would most likely be made in,
and they are the picture, not the cover's text.
"""

from kit import lin

KEYS = [1, 2, 3, 4]
GOSPEL = {1: "#5b1f2a", 2: "#1f3d30", 3: "#5e3417", 4: "#1b2a4c"}
FATHERS = [
    "Chrysostom",
    "Augustine",
    "Jerome",
    "Ambrose",
    "Bede",
    "Hilary",
    "Origen",
    "Gregory the Great",
    "Cyril of Alexandria",
    "Basil",
    "Theophylact",
    "Athanasius",
    "Leo",
    "Remigius",
    "Gregory of Nyssa",
]
# Hanken Grotesk is the site's own sans (--cover-face-young); loaded so the
# render does not fall back to whatever the machine has.
FONT = "https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@600&display=block"


def cover(k):
    c = GOSPEL[k]
    defs = (
        lin("gold", "#f7e39a", "#c9973a", "#f3d27e", "#a87a28", x2=1, y2=1)
        + lin("goldE", "#8a6420", "#f3d27e", "#c9973a", "#6e4f18", x2=1, y2=0)
        + '<radialGradient id="glow" cx=".7" cy=".3" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".10"/>'
        '<stop offset="1" stop-color="#000" stop-opacity=".30"/></radialGradient>'
        '<filter id="leather" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="'
        f'{k}"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .28 0"/></filter>'
        '<filter id="drop" x="-30%" y="-10%" width="160%" height="120%"><feDropShadow dx="-6" dy="8" stdDeviation="6" flood-color="#000" flood-opacity=".45"/></filter>'
    )
    s = f'<style>@import url("{FONT}");</style><rect width="600" height="800" fill="{c}"/>'
    s += '<rect width="600" height="800" fill="#000" opacity=".18"/><rect width="600" height="800" filter="url(#leather)"/><rect width="600" height="800" fill="url(#glow)"/>'
    links = ""
    for i, y in enumerate(range(-40, 860, 80)):
        if i % 2:
            links += f'<rect x="423" y="{y - 56}" width="18" height="112" rx="9" fill="url(#goldE)"/>'
        else:
            links += f'<ellipse cx="432" cy="{y}" rx="38" ry="54" fill="none" stroke="url(#gold)" stroke-width="14"/>'
            links += f'<ellipse cx="432" cy="{y}" rx="38" ry="54" fill="none" stroke="#fff6d0" stroke-opacity=".35" stroke-width="2" transform="translate(-3 -3)"/>'
    s += f'<g filter="url(#drop)">{links}</g>'
    names = FATHERS[(k - 1) * 2 : (k - 1) * 2 + 7]
    for j, n in enumerate(names):
        s += (
            f'<text x="368" y="{196 + j * 46}" text-anchor="end" font-family="Hanken Grotesk" font-weight="600" '
            f'font-size="17" letter-spacing="2.8" fill="#f4ead6" opacity=".62">{n.upper()}</text>'
        )
    return f'<svg viewBox="0 0 600 800"><defs>{defs}</defs>{s}</svg>', ""
