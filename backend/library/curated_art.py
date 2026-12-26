"""Curated public-domain artwork for the flagship covers.

Tier 3 of the cover rule: a handful of titles get real artwork instead of a
plain typographic plate. The art layer is language-neutral and the type is
drawn over it, so the same painting serves every locale with its own title —
the reason the art is composited rather than baked in.

SOURCE AND LICENCE
Every image comes from a collection whose API states its licence PER OBJECT, so
status is verifiable rather than assumed — the Met's ``isPublicDomain`` flag,
the Cleveland Museum's ``share_license_status``. ``build_curated_covers``
re-checks that flag on every fetch and refuses anything that fails it, because
the manifest records what we believed and the API is what is true.

Both release under CC0, so attribution isn't required; the artist, title and
year are recorded anyway because crediting the work is right, and because a
reader of this file should be able to check the provenance without re-deriving
it. ``SOURCES`` below turns each entry into that receipt.

THE ART INSTITUTE OF CHICAGO is the third, and its catalogue API is the best of
the lot. Its IIIF image server was long thought unreachable — it 403s every
programmatic client, a browser's own User-Agent included — but that was one
missing header, not a policy: send ``Referer: https://www.artic.edu/`` and the
same request returns 200. The two-hop shape is the catch to know — an object's
id and its ``image_id`` are different values, the former on api.artic.edu and
the latter the key to the pixels — and ``build_curated_covers._aic_image_url``
walks it. Opened here for the landscape-heavy backlog the Met's keyword search
would not surface: its relevance ranking answers a landscape query with famous
figure paintings, and the Institute's search actually finds the picture.

ART DIRECTION — landscape, architecture, sky, water, path.
Deliberately no figurative devotional painting. The Met's religious holdings
are overwhelmingly Catholic and medieval, and a saint or a Madonna sits wrong
on a Protestant evangelical classic — the first pass surfaced Barocci's
*Saint Francis* for a Moody revival book, which is the mismatch in miniature.
Landscape and architecture carry the subject without claiming a tradition.

A BIOGRAPHY GETS A LANDSCAPE, NEVER A PORTRAIT. Susanna Wesley was long left on
a generated cover because every *portrait* candidate was a different real woman,
and a portrait on a cover reads as a portrait OF the subject — shipping one would
imply an image is Susanna Wesley when it isn't. The art-direction rule already
solves this: a wordless landscape claims no likeness, so she now wears a quiet
wooded Hobbema rather than a plate. The lesson stands for any biography — the
ground is a place or a mood, never a face.
"""

from __future__ import annotations

from typing import NamedTuple


class Source(NamedTuple):
    """A collection we take artwork from, and how to cite and check it."""

    #: How the credit line names the institution, after the artist and title.
    institution: str
    #: The public page for one object, as a `{}` template for its id. Data for
    #: a human checking provenance — format it and open it — not a code path;
    #: nothing renders a link to the source, and a reader gets the artist,
    #: title and year through `credit()` instead.
    object_url: str


SOURCES: dict[str, Source] = {
    "met": Source(
        "The Metropolitan Museum of Art, Open Access",
        "https://www.metmuseum.org/art/collection/search/{}",
    ),
    "cma": Source(
        "The Cleveland Museum of Art, CC0",
        "https://www.clevelandart.org/art/{}",
    ),
    "aic": Source(
        "The Art Institute of Chicago, CC0",
        "https://www.artic.edu/artworks/{}",
    ),
    # A painting none of the three museums hold, catalogued on Wikidata (the id
    # is the number after the Q) and photographed on Wikimedia Commons.
    "wikidata": Source(
        "Wikimedia Commons, public domain",
        "https://www.wikidata.org/wiki/Q{}",
    ),
}


class Artwork(NamedTuple):
    #: Which collection — a key of ``SOURCES``.
    source: str
    #: That collection's own object id. Not globally unique; it means nothing
    #: without ``source``, which is why the two always travel together.
    object_id: int
    artist: str
    title: str
    year: str
    why: str
    #: WHERE in the painting the 3:4 plate is taken from, along whichever axis
    #: overflows: 0 is the left (or top) edge, 1 the right (or bottom), 0.5 the
    #: centre. Default 0.5, which is what every entry above was cropped at.
    #:
    #: A cover is 3:4 and most of these paintings are wide landscapes, so
    #: cropping to fill throws away a third to a half of the picture — and a
    #: centre crop assumes the subject is in the middle, which is exactly what a
    #: landscape composition tends not to do. Hobbema's road leaves the frame at
    #: one side; Saenredam's nave recedes from a corner. `DERIVED_GROUND` has
    #: carried per-work crop numbers from the start, for the same reason and with
    #: the same lesson behind it: framing is most of whether a ground reads as a
    #: picture or as a texture.
    #:
    #: A changed `focus` redraws the painting on the next run: each committed
    #: painting's recipe (object and focus, `crop_recipe`) is recorded in
    #: `art_sources.py`, and a gate fails a painting whose recipe has moved.
    focus: float = 0.5
    #: How much of the photograph to cut from EVERY edge before cropping, as a
    #: fraction of that side. Some collections photograph a canvas with a black
    #: mat or the frame's lip around it (Michel's plowed field, Met 437079), and
    #: a 3:4 crop of the full photograph keeps that band down the plate's top
    #: and bottom. Default 0, which is every entry cut before this existed;
    #: only a non-zero inset enters `crop_recipe`, so their recipes stand.
    inset: float = 0.0
    #: Pools of warm light laid over the finished crop, each (centre x, centre
    #: y, radius x, radius y, strength) as `designed_covers.Ground.glow` takes
    #: one. For a painting set in DARK ink (`covers.INK_DARK`): there is no scrim
    #: to lift the words off it, so it is made light where they land instead.
    #: Default none; only a glow enters `crop_recipe`, so other recipes stand.
    glow: tuple[tuple[float, float, float, float, float], ...] = ()


def crop_recipe(art: Artwork) -> str:
    """What a committed painting was cut from: the object and the crop.

    Recorded per work in ``library/art_sources.py`` by ``build_curated_covers``
    when it draws a painting, and compared on every later run. The painting is
    only KEPT if its recorded recipe is still this entry's — so swapping a work
    to a different artwork, or moving its ``focus``, redraws it rather than
    leaving the old picture under the new credit.
    """
    recipe = f"{art.source}-{art.object_id}@{art.focus:.2f}"
    if art.inset:
        recipe += f"~{art.inset:.2f}"
    for pool in art.glow:
        recipe += "+" + ",".join(f"{v:.2f}" for v in pool)
    return recipe


# slug -> artwork. Slugs match Book.slug (shared across languages).
# THE CREDIT IS THE COLLECTION'S, VERBATIM. `artist`, `title` and `year` are
# recorded exactly as the museum records them — not tidied, not shortened, not
# re-punctuated — because `credit()` serves them to readers as provenance they
# can go and check. Thirteen of sixty-six entries were wrong before anything
# compared them to the source: a date off by nine years, titles quietly
# shortened, dates that had lost their qualifier, artists' names abridged. `build_curated_covers`
# now refuses an entry that disagrees with the live record, on every run.

CURATED: dict[str, Artwork] = {
    "waiting-on-god": Artwork(
        "met", 437914, "Simon de Vlieger", "Calm Sea", "after 1640",
        "Still water under a wide sky — waiting, held rather than idle.",
    ),
    "all-of-grace": Artwork(
        "met", 438642, "Simon Denis", "Cloud Study (Early Evening)", "ca. 1786–1806",
        "Light breaking through cloud; grace as something given, not achieved.",
    ),
    "prevailing-prayer": Artwork(
        "met", 11328, "John Frederick Kensett",
        "Twilight in the Cedars at Darien, Connecticut", "1872",
        "Light burning low through a dark wood — prayer that holds on through "
        "the night. Moody's own country and decade; it replaced a Rubens deer "
        "hunt that said the same thing darker and with a hound in it.",
    ),
    "the-fourfold-gospel": Artwork(
        "met", 283081, "Roger Fenton", "Salisbury Cathedral - The Nave, from the South Transept", "1858",
        "A nave receding into light: the one gospel seen down its full length.",
    ),
    "life-and-diary-of-david-brainerd": Artwork(
        "met", 16875, "Worthington Whittredge", "The Brook in the Woods", "ca. 1885–86",
        "American forest — the wilderness Brainerd actually walked into.",
    ),
    "pilgrims-progress": Artwork(
        "met", 459103, "Henri-Joseph Harpignies", "The Rocky Path in the Morvan (Chemin des roches dans le Morvan)", "1869",
        "A path climbing out of frame. The book in one image.",
    ),
    "the-reformed-pastor": Artwork(
        "met", 928532, "Pieter Jansz. Saenredam", "Interior of the Sint-Pieterskerk, 's-Hertogenbosch", "1632",
        "A whitewashed reformed church — Baxter's own subject, drawn from life.",
    ),
    "ten-commandments": Artwork(
        "met", 359021, "John Ruskin", "The Valley of Lauterbrunnen, Switzerland", "ca. 1866",
        "The mountain, where the Law was given.",
    ),
    "confessions": Artwork(
        "met", 436455, "Théodore Géricault", "Evening: Landscape with an Aqueduct", "1818",
        "Late-Roman architecture at dusk — Augustine's own world and hour.",
    ),
    "freedom-of-the-will": Artwork(
        "met", 11319, "John Frederick Kensett", "Passing off of the Storm", "1872",
        "Weather clearing over water: will and providence, without an argument.",
    ),
    # ── Batch 2 ────────────────────────────────────────────────────────────
    # Same art direction as above: landscape, architecture, sky, path. For the
    # Puritans that means their century's own painters, since the Dutch
    # landscape school and the English divines are contemporaries — where a
    # book's subject is a road, it gets the road a reader of 1670 would have
    # walked. Where the subject is an interior life, the art is an interior.
    "a-call-to-the-unconverted": Artwork(
        "met", 436653, "Meyndert Hobbema", "Woodland Road", "ca. 1670",
        "A road leaving the frame, painted in Baxter's own decade — the book is "
        "a summons to set out, and this is what setting out looked like to him.",
    ),
    "grace-abounding": Artwork(
        "met", 437549, "Jacob van Ruisdael", "Wheat Fields", "ca. 1670",
        "Two figures on a track under an enormous half-cleared sky. Bunyan's "
        "century, and his subject: weather that is neither storm nor fair.",
    ),
    "religious-affections": Artwork(
        "met", 435907, "Claude Lorrain (Claude Gellée)", "Sunrise", "possibly 1646–47",
        "Edwards' whole argument is that true religion is a LIGHT rather than a "
        "feeling worked up. Claude painted first light better than anyone.",
    ),
    "the-imitation-of-christ": Artwork(
        "cma", 150354, "Jakob Alt",
        "View of the Cloister of San Giovanni in Laterano, Rome", "1836",
        "A monk alone in a cloister, reading. Thomas à Kempis spent seventy "
        "years in one monastery and wrote this for the novices there; the "
        "picture is very nearly the book's own setting.",
    ),
    "answers-to-prayer": Artwork(
        "met", 436305, "Georg Flegel", "Still Life", "probably ca. 1625–30",
        "A laid table with bread on it and nobody in the room. Müller prayed "
        "for the orphans' next meal and it came; this is the answer rather "
        "than the asking.",
    ),
    "union-and-communion": Artwork(
        "met", 436085, "Charles-François Daubigny", "Apple Blossoms", "1873",
        "Taylor is reading the Song of Songs, which is set in an orchard — a "
        "garden enclosed, the vines in flower. Painted in his own decade.",
    ),
    # ── Batch 3 ────────────────────────────────────────────────────────────
    # Where a book is ABOUT a place and a moment, the art comes from that place
    # and near that moment: Finney gets the American landscape of his own
    # burned-over district, painted three years after his lectures. That is two
    # of the six, and the rule is not general — four of these are Dutch Golden
    # Age landscapes on books that are neither Dutch nor of that century,
    # chosen for what they show rather than when they were painted. Whitefield's
    # enormous sky is a van Goyen because the sky is the subject, not because
    # 1646 has anything to do with him.
    #
    # ONE PAIRING IS DELIBERATE, and only one: the two Hobbema roads. Everything
    # else here should be able to stand on its own book.
    "all-things-for-good": Artwork(
        "cma", 148363, "Simon de Vlieger",
        "Sleeping Peasants near Fields (Parable of the Weeds)", "1650–53",
        "Watson is expounding Romans 8:28, and this is the parable next door: "
        "wheat and tares left to grow together while men sleep. Painted in his "
        "own decade, and it trusts providence rather than explaining it.",
    ),
    "till-he-come": Artwork(
        "met", 437975, "Andreas Achenbach",
        "Sunset after a Storm on the Coast of Sicily", "1853",
        "Communion meditations, and the title is 1 Corinthians 11:26 — the "
        "church between the cross and the return. Light coming from behind the "
        "headland, not yet arrived.",
    ),
    "come-ye-children": Artwork(
        "aic", 896, "Constant Troyon", "The Road to Market", "1858–59",
        "Spurgeon's book for parents and teachers is Christ's \"Feed My lambs\": "
        "a family with their children on the road, the flock walking with them "
        "into the light. A figure scene, but a homely one, and the lambs are "
        "the subject.",
    ),
    "the-way-to-god": Artwork(
        "met", 436652, "Meyndert Hobbema", "Entrance to a Village", "ca. 1665",
        "A road ARRIVING somewhere, deliberately paired with the Hobbema on "
        "`a-call-to-the-unconverted`, which is a road leaving. Baxter summons a "
        "reader to set out; Moody tells him where the road goes.",
    ),
    "thoughts-for-the-quiet-hour": Artwork(
        "met", 11329, "John Frederick Kensett",
        "Twilight on the Sound, Darien, Connecticut", "1872",
        "One figure in a boat on still water at dusk: the quiet hour itself. "
        "The same year and shore as the Kensett on `prevailing-prayer`, so "
        "Moody's two devotional books read as a pair.",
        focus=0.47,
    ),
    "revival-lectures": Artwork(
        "cma", 93014, "Thomas Cole",
        "View of Schroon Mountain, Essex County, New York, After a Storm", "1838",
        "Finney's own decade, his own country, and very nearly his own county — "
        "the burned-over district. A landscape after a storm, which is what he "
        "spent the book arguing a revival leaves behind.",
    ),
    "selected-sermons-whitefield": Artwork(
        "met", 436558, "Jan van Goyen", "View of Haarlem and the Haarlemmer Meer", "1646",
        "Nine tenths sky over a low horizon. Whitefield preached in fields to "
        "crowds no building could hold, and this is what they were standing "
        "under.",
    ),
    "the-normal-christian-life": Artwork(
        "met", 437191, "Aert van der Neer", "Landscape at Sunset", "1650s",
        "Ordinary evening, ordinary people going home, nothing singled out. "
        "Nee's whole argument is that what the New Testament describes is not "
        "the exceptional Christian life but the normal one.",
    ),
    # ── Batch 3 · Andrew Murray's plate books ──────────────────────────────
    # Murray held a devotional style and a handful of hand-made covers, but five
    # of his works wore a flat coloured plate — the shelf's one place a reader
    # looks first said they were the lesser editions. These give them the same
    # painted ground his designed covers carry. Two of his own century's Dutch
    # painters — van Gogh (a Reformed pastor's son) — because Murray was a Dutch
    # Reformed minister of the Cape, and the shelf should sound like his world.
    "divine-healing": Artwork(
        "met", 437518, "Théodore Rousseau", "A River in a Meadow", "ca. 1840",
        "Still, restorative water under an open sky — healing as something the "
        "body is returned to rather than seized. Barbizon, Murray's own century.",
    ),
    "ministry-of-intercession": Artwork(
        "met", 438490, "Emanuel de Witte", "Interior of the Oude Kerk, Delft", "probably 1650",
        "A Dutch Reformed church interior, columns receding into light and a few "
        "figures at prayer below — Murray's own tradition, and the book is a plea "
        "for more of exactly what is happening in it.",
        focus=0.4,
    ),
    "holy-in-christ": Artwork(
        "aic", 39554, "Gustave Courbet", "An Alpine Scene", "1874",
        "Snow peaks set apart above the tree line, over a plain working chalet — "
        "the calling to be holy lived out from an ordinary house. It replaced a "
        "second 1889 Van Gogh cypress, which read as `absolute-surrender`'s twin "
        "on the shelf.",
        focus=0.55,
    ),
    "school-of-prayer": Artwork(
        "met", 436329, "François-Louis Français", "Gathering Olives at Tivoli", "1868",
        "An olive grove at first light: the garden the disciples learned to pray "
        "in, without a figure of Christ to claim a likeness. Upright on the "
        "canvas, so the tree and the pickers both survive the 3:4 crop.",
        focus=0.55,
    ),
    "true-vine": Artwork(
        "met", 435809, "Pieter Bruegel the Elder", "The Harvesters", "1565",
        "The harvest laid in under a great tree — \"that ye bear much fruit\" "
        "(John 15), which the book meditates on for a month. The definitive "
        "painting of a harvest brought in.",
        focus=0.45,
    ),
    "absolute-surrender": Artwork(
        "met", 437980, "Vincent van Gogh", "Cypresses", "1889",
        "A single cypress rising like green flame into a churning sky — the self "
        "wholly given up, taken up. Van Gogh again, one year on, for the book of "
        "Murray's that asks for everything.",
    ),
    # ── Batch 4 · E. M. Bounds's prayer books ──────────────────────────────
    # Bounds wrote nothing but prayer — six plate-covered works, one subject. Six
    # DIFFERENT Western landscape painters, one facet of prayer each, so the shelf
    # reads as one author without six interchangeable "praying interior" scenes.
    "power-through-prayer": Artwork(
        "met", 437683, "Alfred Sisley", "Sahurs Meadows in Morning Sun", "1894",
        "Morning light flooding a meadow — Bounds' thesis is that a man's power "
        "is not worked up but received at first light, in the closet before dawn.",
    ),
    "purpose-in-prayer": Artwork(
        "met", 437586, "Salomon van Ruysdael", "A Country Road", "1648",
        "A road set toward somewhere out of frame — prayer with an aim, the book's "
        "argument that asking is meant to arrive.",
    ),
    "necessity-of-prayer": Artwork(
        "met", 439344, "Johan Christian Dahl", "Two Men before a Waterfall at Sunset", "1823",
        "Water that must fall — a source that does not choose whether to give. "
        "Prayer as the thing without which nothing else runs.",
        focus=0.32,
    ),
    "essentials-of-prayer": Artwork(
        "met", 435979, "Camille Corot", "A Pond in Picardy", "ca. 1867",
        "Corot pared a landscape to a still pond and a few trees — the essential "
        "and nothing spare, which is the book on the one thing prayer cannot omit.",
    ),
    "reality-of-prayer": Artwork(
        "met", 438624, "Joseph Bidauld", "Lake Fucino and the Abruzzi Mountains", "ca. 1789",
        "Solid mountains held in still water — prayer as substance and not "
        "sentiment, as real as the rock it is reflected in.",
    ),
    "prayer-and-praying-men": Artwork(
        "met", 436831, "Philips Koninck", "An Extensive Wooded Landscape", "1670s",
        "A vast country under an enormous sky — the wide world the praying men of "
        "the book carried, seen at the scale their intercession reached for.",
    ),
    # ── Batch 5 · Watchman Nee (biography) ─────────────────────────────────
    # The one place the shelf leaves Europe, and on purpose: the book is the life
    # of a CHINESE servant of Christ who spent twenty years in prison, so it wears
    # a Chinese landscape the way Murray's intercession book wears a Dutch Reformed
    # church — the subject's own world. Kuncan was a monk who painted through the
    # Ming collapse; his dusk mountains carry endurance and vision at once.
    "watchman-nee-a-life": Artwork(
        "met", 39557, "Kuncan", "Wooded Mountains at Dusk", "dated 1666",
        "Towering peaks going into the dark — a life of suffering and spiritual "
        "vision, in the idiom of the country Nee never left.",
        focus=0.3,
    ),
    # ── Batch 6 · C. H. Spurgeon's plate books ─────────────────────────────
    # Spurgeon's covers are set in the `revival` display face his century printed
    # in; the grounds are that century's landscape painting, one to each book's
    # own subject.
    "around-the-wicket-gate": Artwork(
        "met", 436557, "Jan van Goyen", "The Pelkus Gate near Utrecht", "1646",
        "A low gate on the water, the way through standing open — the book is a "
        "friendly talk with seekers at exactly this threshold.",
    ),
    "cheque-book": Artwork(
        "met", 439844, "Joseph Anton Koch", "Heroic Landscape with Rainbow", "1824",
        "The bow set in the cloud — the promise a reader draws on daily. Spurgeon's "
        "title makes God's word a cheque book of the bank of faith; here is the bond.",
    ),
    "gleanings-among-the-sheaves": Artwork(
        "met", 437097, "Jean-François Millet", "Haystacks: Autumn", "ca. 1874",
        "The field after the reaping, gathered into stacks — short readings gleaned "
        "from the harvest, by the painter of the gleaners.",
    ),
    "spurgeon-on-prayer": Artwork(
        "aic", 109938, "Joseph Mallord William Turner",
        "Valley of Aosta: Snowstorm, Avalanche, and Thunderstorm", "1836–37",
        "Power on the scale the title claims, by an English painter of Spurgeon's "
        "own century. It replaced the Achenbach, which `till-he-come` had worn "
        "first — the one painting the library ever gave two books.",
        focus=0.45,
    ),
    "spurgeon-on-the-holy-spirit": Artwork(
        "aic", 47582, "Style of John Constable", "Hampstead, Stormy Sky", "1814",
        "The wind that bloweth where it listeth, driving cloud over Hampstead with "
        "light breaking through — the companion to `spurgeon-on-prayer`'s Turner, "
        "an English sky above Spurgeon's own London.",
    ),
    # Spurgeon's paired devotionals, one painter's morning and evening, so the
    # two read as a pair on the shelf. Both late Inness, both whole in the band.
    "morning-by-morning": Artwork(
        "aic", 110561, "George Inness", "A Silver Morning", "1886",
        "Sun coming through mist over a stream: the first light a morning reading "
        "is taken in.",
    ),
    "evening-by-evening": Artwork(
        "aic", 64740, "George Inness", "Landscape, Sunset", "1887–89",
        "The last red of the day held in water under dark trees — the companion "
        "to `morning-by-morning`'s silver morning, by the same hand.",
        focus=0.45,
    ),
    # Spurgeon's 2026-10 books: the two John Ploughman books in one English
    # painter's countryside, the two series of lectures in the London of the
    # Pastors' College, and the rest each to its own subject.
    "john-ploughmans-talk": Artwork(
        "aic", 4758, "John Constable", "Stoke-by-Nayland", "1836",
        "A plough left in the foreground of a field on the Essex–Suffolk border, "
        "the country Spurgeon grew up in and was converted in at Colchester — "
        "John Ploughman's own ground.",
        focus=0.12,
    ),
    "john-ploughmans-pictures": Artwork(
        "aic", 49651, "John Constable", "Landscape with Cottages", "1809–10",
        "Cottages under trees at evening — more of the same plain country, by "
        "the same hand as `john-ploughmans-talk`, so the pair read as one.",
        focus=0.55,
    ),
    "lectures-to-my-students": Artwork(
        "aic", 110541, "Camille Pissarro", "The Crystal Palace", "1871",
        "The Crystal Palace at Sydenham, where Spurgeon preached to over twenty "
        "thousand in 1857, painted while the Pastors' College was teaching "
        "these lectures, a walk from the Norwood he later lived in.",
        focus=0.3,
    ),
    "lectures-to-my-students-second-series": Artwork(
        "aic", 103139, "Claude Monet", "Waterloo Bridge, Gray Weather", "1900",
        "The Thames at Waterloo Bridge, a mile or so from the Tabernacle and its "
        "college — the companion to the first series' Crystal Palace, London "
        "seen by the same generation of painters.",
        focus=0.45,
    ),
    "an-all-round-ministry": Artwork(
        "aic", 111669, "Harry Thompson", "Landscape with Sheep, Picardy",
        "Late 19th century",
        "A shepherd standing among his flock at the water — addresses to the "
        "pastors Spurgeon trained, on the whole work of tending the sheep.",
        focus=0.35,
    ),
    "the-soul-winner": Artwork(
        "aic", 111746, "Léon Augustin Lhermitte", "The Harvesters", "1888–89",
        "Sheaves gathered in at sunset — \"he that winneth souls is wise\", "
        "and the fields white unto harvest Spurgeon sent his students into.",
        focus=0.9,
    ),
    "the-saint-and-his-saviour": Artwork(
        "aic", 96559, "Alfred Sisley", "A Turn in the Road", "1873",
        "A road bending on into light — the soul's progress in knowing Christ, "
        "which the young Spurgeon traced as a journey taken stage by stage.",
        focus=0.45,
    ),
    # ── Batch 7 · R. A. Torrey's plate books ───────────────────────────────
    # Moody's man, three books on three works of the faith — winning others,
    # walking oneself, and the ground both stand on — each to its own subject in
    # the `revival` display face of his century.
    "how-to-bring-men-to-christ": Artwork(
        "met", 436012, "Gustave Courbet", "The Fishing Boat", "1865",
        "A boat drawn up on the shore — fishers of men, which is the trade the "
        "handbook of personal work is teaching.",
    ),
    "how-to-succeed-in-the-christian-life": Artwork(
        "met", 437436, "Auguste Renoir", "A Road in Louveciennes", "ca. 1870",
        "A road going on ahead in ordinary light — the Christian life is walked, "
        "not seized, and the book is about keeping to the way.",
    ),
    "the-fundamental-doctrines-of-the-christian-faith": Artwork(
        "met", 438106, "Canaletto (Giovanni Antonio Canal)", "Warwick Castle", "1748",
        "A stronghold on its rock, drawn stone by stone — the fundamentals are "
        "the fortress a faith is kept in, and this is one built to last.",
    ),
    # ── Batch 8 · Athanasius, and a third collection ───────────────────────
    # The two 4th-century Alexandrian works wore flat plates, and both wanted a
    # landscape the Met's search could not surface — a desert and a dawn. So this
    # batch opens the Art Institute of Chicago as the third source (see the
    # module docstring: its pixels are reachable after all, given a Referer).
    # Two different painters, as the art direction asks — a wilderness and a
    # first light.
    "life-of-antony": Artwork(
        "aic", 16512, "Victor Pierre Huguet", "Ravine Near Biskra", "c. 1895",
        "Antony went out into the Egyptian desert and, Athanasius says, made the "
        "wilderness a city. Huguet painted North Africa from life — a ravine at "
        "the desert's edge, robed riders small in it: the solitude the hermit "
        "went to find.",
    ),
    "on-the-incarnation": Artwork(
        "aic", 57163, "Thomas Cole", "New England Scenery", "1839",
        "Athanasius' argument is that God took a body so a light could reach a "
        "world sunk in the dark. Cole fills the whole valley with first light "
        "and sets a white spire exactly where it falls.",
    ),
    # ── Batch 9 · John Wesley's plate books ────────────────────────────────
    # Two of Wesley's works wore plates. His own century and country, from the
    # Cleveland CC0 collection: the open English sky he preached under, and a
    # harvest for the book on love brought to its maturity. Two painters.
    "sermons-on-several-occasions": Artwork(
        "cma", 147017, "John Constable", "Branch Hill Pond, Hampstead", "1828",
        "Wesley preached in the open air to crowds no church would hold. "
        "Constable's English heath under a working sky is the weather and the "
        "country those sermons were first shouted into.",
    ),
    "plain-account-christian-perfection": Artwork(
        "met", 459108, "Camille Pissarro", "The Harvest, Pontoise (La Récolte, Pontoise)",
        "1881",
        "Wesley's perfection is love grown to its full, not sinlessness seized — "
        "the ripe field, not the forced bloom. Pissarro's harvest is being got in "
        "by hand on a sunlit slope. (Was Inness's Harvest Time until 2026-10-30, "
        "when Inness stood on seven covers against a cap of three.)",
    ),
    # ── Batch 10 · Hudson Taylor's plate books ─────────────────────────────
    # (Batch 9 is Wesley's, just above.) Taylor gave his life to inland China,
    # so A Retrospect wears Chinese ink, as Nee's cover does — a different
    # register from the oils on purpose, for the one book here whose whole
    # subject is China. Separation and Service is on Numbers 6–7 (the Nazarite
    # set apart, the offerings brought), so it gets a Western path into
    # consecrated light. Cleveland CC0.
    "a-retrospect": Artwork(
        "cma", 149613, "Chen Hongshou",
        "Paintings after Ancient Masters: Daoist and Crane in Autumn Landscape",
        "1598–1652",
        "Taylor looks back over a life spent inland in China. Chen Hongshou sets "
        "a lone figure by the water under autumn trees — the country Taylor gave "
        "himself to, rendered in its own tradition's hand.",
    ),
    "separation-and-service": Artwork(
        "cma", 172806, "Sanford Robinson Gifford", "Autumn, a Wood Path", "1876",
        "Numbers 6 and 7: the Nazarite set apart, then the offerings brought. "
        "Gifford lights a single path through a wood like a nave — a way walked "
        "apart, toward the service at its end.",
    ),
    # ── Batch 11 · A. B. Simpson's plate books ─────────────────────────────
    # (Batch 10 is Hudson Taylor's, just above.) Simpson founded the Christian
    # and Missionary Alliance; two of his works wore plates, both multilingual
    # (lg, sw). Luminous American landscape for the C&MA man — heaven ablaze
    # over the earth, and still water that restores.
    "days-of-heaven-upon-earth": Artwork(
        "cma", 141639, "Frederic Edwin Church", "Twilight in the Wilderness", "1860",
        "A daily devotional named from Deuteronomy 11:21 — 'as the days of "
        "heaven upon the earth.' Church sets the whole sky ablaze over a still "
        "lake: the heavens come down onto the land.",
        focus=0.4,
    ),
    "the-gospel-of-healing": Artwork(
        "cma", 140338, "Charles François Daubigny", "Sunset on the River Oise", "1866",
        "Simpson's book on divine healing. Daubigny lays a river down still and "
        "reflecting at dusk — the restoring water of Psalm 23, quiet enough to "
        "mend by.",
    ),
    # ── Batch 12 · The Church Fathers' plate books ─────────────────────────
    # (Batch 11 is Simpson's, landing in parallel.) Five ancient and medieval
    # writers who wore plates, given the classical and architectural register
    # their world asks for — ruins, a harbor, an archway, a dome — and, for
    # Bernard, a wood to love God in. Cleveland CC0.
    "enchiridion": Artwork(
        "cma", 135483, "Salvator Rosa", "Ruins in a Rocky Landscape", "c. 1640",
        "Augustine's handbook of faith, hope and love, written as Rome was "
        "falling. Rosa sets classical ruins in a wild country — the earthly city "
        "passing, which is half of Augustine's argument.",
    ),
    "on-loving-god": Artwork(
        "cma", 128371, "Jean Baptiste Camille Corot",
        "The Pond at the Entrance of the Woods", "c. 1860–75",
        "Bernard's treatise turns wholly inward — why God is to be loved, and "
        "how without measure. Corot's warm, enclosing wood is that interior: "
        "quiet, gold, a place to love from.",
    ),
    "first-epistle-of-clement": Artwork(
        "cma", 163456, "Fitz Henry Lane",
        "Harbor of Boston, with the City in the Distance", "c. 1846–1847",
        "Clement wrote from Rome to quiet a divided Corinth, a harbor city, back "
        "into peace and order. Lane's harbor lies still at first light — the calm "
        "the letter is asking for.",
    ),
    "epistles-of-ignatius": Artwork(
        "cma", 148862, "Hubert Robert", "The Grotto of Posillipo", "c. 1769",
        "Ignatius wrote these letters under guard on the road to Rome and his "
        "death. Robert lights a long grotto with figures walking toward the "
        "opening — the way out that is also the way through.",
    ),
    "on-the-priesthood": Artwork(
        "cma", 147938, "Giovanni Paolo Panini", "Interior of the Pantheon, Rome", "1747",
        "Chrysostom's defence of the weight and terror of the pastoral office. "
        "Panini stands inside the one great dome left open to the sky — the house "
        "of God with the light coming straight down into it.",
        focus=0.4,
    ),
    # ── Batch 13 · African-American spiritual autobiographies ──────────────
    # (Batch 12 is the Church Fathers', landing in parallel.) Four Black
    # preachers' and missionaries' own life-stories. For Jarena Lee and Richard
    # Allen — both AME pioneers — the ground is by William Merritt Chase and
    # Robert S. Duncanson; Duncanson was the pre-eminent Black American landscape
    # painter of the century, which is the point. Cleveland CC0.
    "amanda-smith-autobiography": Artwork(
        "cma", 144967, "Martin Johnson Heade", "Point Judith, Rhode Island", "1867–68",
        "A washerwoman who became a world evangelist — India, Africa, England. "
        "Heade lays a luminous sea under a wide sky: the horizon her calling kept "
        "crossing.",
    ),
    "religious-experience-and-journal": Artwork(
        "cma", 117715, "William Merritt Chase", "The Old Road to the Sea", "c. 1893",
        "Jarena Lee, the first woman authorised to preach in the AME church, rode "
        "and walked thousands of miles doing it. Chase opens a bright road across "
        "a meadow toward the sea — the itinerant's own view.",
    ),
    "a-brand-plucked-from-the-fire": Artwork(
        "cma", 173181, "William Hart", "Autumn Scene in the Adirondacks", "1877",
        "Julia Foote took her title from Zechariah 3:2 — a brand snatched out of "
        "the burning. Hart fills the ravine with autumn fire, alive and standing: "
        "the rescue rather than the ruin. (Was Inness's Sunny Autumn Day until "
        "2026-10-30.)",
    ),
    "life-experience-gospel-labours": Artwork(
        "cma", 171296, "Robert S. Duncanson", "Vale of Kashmir", "1867",
        "Richard Allen founded the AME church and became its first bishop. His "
        "life-story wears a luminous valley by Duncanson, the foremost Black "
        "American landscape painter of Allen's own century — the honour is the "
        "hand as much as the scene.",
    ),
    # ── Batch 14 · Puritan & English devotional plate books ────────────────
    # The last of the single-plate sweep — English and European divines, each to
    # its own subject. Cleveland CC0. (Sibbes, Carmichael and Crowther are held
    # for a later pass: they want tender / tropical grounds the Met and Cleveland
    # don't carry, and AIC was throttling.)
    "mortification-of-sin": Artwork(
        "cma", 166506, "Jan Griffier", "Winter Landscape", "c. 1680–1718",
        "Owen on killing sin in the believer. Griffier's Dutch winter is the work "
        "in a picture — the year's growth cut back to bare wood and ice, Owen's "
        "own century's weather.",
        inset=0.05,
    ),
    "selected-sermons-edwards": Artwork(
        "cma", 125058, "Jasper F. Cropsey",
        "The Clove - A Storm Scene in the Catskill Mountains", "1851",
        "Edwards preached the terror and the beauty of God in one breath. Cropsey "
        "opens a storm in his own New England hills — the sublime the sermons "
        "reach for, lightning and light together.",
    ),
    "way-into-holiest": Artwork(
        "cma", 108809, "Emil Carlsen", "Wood Interior", "c. 1910",
        "Meyer's book walks Hebrews into the Holy of Holies. Carlsen stands the "
        "trees up like the pillars of a nave and lays a path between them toward "
        "the light — the way in.",
    ),
    "the-life-of-trust": Artwork(
        "cma", 150047, "Camille Flers", "Cottage by the River with Washerwomen", "1835",
        "Müller fed a thousand orphans on prayer and never asked a man for money. "
        "Flers paints a plain riverside house and the day's work going on — daily "
        "bread, quietly provided.",
    ),
    "a-short-and-easy-method-of-prayer": Artwork(
        "cma", 148968, "Célestin François Nanteuil", "In the Forest", "1841",
        "Guyon's method is to sink out of words into the presence of God. "
        "Nanteuil's still forest interior is that inward turn — a quiet place, off "
        "the road, to pray from.",
    ),
    "possibilities-of-prayer": Artwork(
        "cma", 150038, "Antoine-Claude Ponthus-Cinier", "Châteauvieux-sur-Suran", "1848",
        "Bounds' last plate-covered book on prayer. A stronghold on its hill above "
        "a valley the light is crossing — what prayer lays hold of, kept high and "
        "sure.",
    ),
    "a-serious-call": Artwork(
        "cma", 141166, "Jan Wijnants", "Herengracht, Amsterdam", "c. 1661",
        "Law summons the reader to a whole and ordered devotion. Wijnants draws a "
        "quiet town at its most composed — a still canal, a bridge, the ordinary "
        "way walked with care — in Law's own century.",
    ),
    # ── Batch 15 · Richard Sibbes (the last reachable single) ──────────────
    # The Bruised Reed came out of the deferred set once a tender Western marsh
    # surfaced on Cleveland. Its shelf-mates Carmichael and Crowther still wait
    # for AIC (a tropical/Orientalist source the Met and Cleveland can't give),
    # and the two East-African-Revival Originals are held for an art-direction
    # call, not museum art.
    "the-bruised-reed": Artwork(
        "cma", 140341, "Jules Dupré", "Marshland", "1860s-1870s",
        "Isaiah's bruised reed and smoking flax, for people who feel barely "
        "alight. Dupré lays a low marsh under a vast, tender sky — the gentlest "
        "of the Puritans given the gentlest weather.",
    ),
    # ── Batch 16 · two shelf-mates that were waiting for a source ───────────
    # Both were held in the deferred set (see Batch 15's note). Carmichael was
    # waiting for a tropical source the Met and Cleveland couldn't give; the Art
    # Institute has Church's Andean daybreak, palms and all. Susanna Wesley was
    # held because every candidate was a PORTRAIT — a landscape retires that
    # objection (see the module docstring), so her biography gets a wooded home.
    "susanna-wesley-clarke": Artwork(
        "aic", 869, "Meindert Hobbema", "The Watermill with the Great Red Roof", "c. 1665",
        "A working home among dark trees, painted in her own century — the "
        "Epworth household, not a face the cover would pretend was hers.",
    ),
    "things-as-they-are": Artwork(
        "aic", 76571, "Frederic Edwin Church", "View of Cotopaxi", "1857",
        "A vast tropical valley at daybreak, palms against the light — the far, "
        "hot mission field Carmichael gave her life to, seen at first morning.",
        focus=0.6,
    ),
    # ── Batch 17 · the new-shelf classics ──────────────────────────────────
    # Three famous works that joined the library on plates and sat on "New to
    # the Library" looking unfinished. All single-plate authors, English-only
    # when levelled (so no per-language plates to repoint). Art Institute CC0,
    # three painters, each a place rather than a face — two are biographies.
    "foxes-book-of-martyrs": Artwork(
        "aic", 60755, "Jacob van Ruisdael",
        "Landscape with the Ruins of the Castle of Egmond", "1650–55",
        "A record of the church burned and scattered and never put out. "
        "Ruisdael's shattered tower still stands under a storm sky — what "
        "persecution breaks and cannot bring down.",
    ),
    "finney-memoirs": Artwork(
        "aic", 71971, "Sanford Robinson Gifford",
        "Mist Rising at Sunset in the Catskills", "c. 1861",
        "Finney's revivals swept upstate New York in his own decades. Gifford "
        "paints that country with the sky set alight over a darkened lake — "
        "fire falling on a sleeping land.",
    ),
    "george-muller-of-bristol": Artwork(
        "aic", 152437, "Harald Oscar Sohlberg", "Fisherman's Cottage", "1906",
        "Müller kept thousands of orphans without once asking anyone but God. "
        "Sohlberg sets one lit house among dark pines at nightfall — a home "
        "kept, by no visible means, with its light on.",
    ),
    # ── Batch 18 · the healing evangelists ─────────────────────────────────
    # Bosworth and Wigglesworth, one plate book each, both English-only when
    # levelled. Two new painters, one source each: water out of the rock for
    # the book on healing, and a mountain for the faith that moves one.
    "christ-the-healer": Artwork(
        "aic", 146701, "Albert Bierstadt", "Mountain Brook", "1863",
        "Bosworth preached that healing is in the atonement, as sure as the "
        "water from the struck rock. Bierstadt's spring breaks out of stone "
        "into a dark wood — living water, flowing where no one dug for it.",
    ),
    "ever-increasing-faith": Artwork(
        "cma", 154962, "Richard Wilson", "Cader Idris, with the Mawddach River",
        "c. 1774",
        "Wigglesworth's whole message was Mark 11:23 — faith that says to the "
        "mountain, be removed. Wilson sets one great British mountain over a "
        "wide valley, the thing faith is told to speak to.",
    ),
    "generals-of-the-faith": Artwork(
        "met", 438635, "Camille Corot", "Waterfall at Terni", "1826",
        "Eight preachers of revival and healing: a torrent pouring down a green "
        "gorge, power from above and rivers of living water. Focus left of "
        "centre keeps the falls and leaves the signature out; inset trims the "
        "scan's thin edge.",
        focus=0.3,
        inset=0.02,
    ),
    "evangelization-of-the-world": Artwork(
        "cma", 153388, "Eugène Boudin", "View of Bordeaux, from the Quai des Chartrons",
        "1874",
        "Mott's watchword sent a generation of student volunteers to sea for "
        "every nation. Boudin paints a harbour of tall ships rigged and ready "
        "at the quay — the moment before sailing.",
        focus=0.72,  # the fully rigged ship at right, not the empty quay
    ),
    # ── Batch 19 · the last painted plates ─────────────────────────────────
    # Every remaining classic and children's book that wore a plate. Two are
    # already in lg and sw, so their per-language plates are retired here too.
    # Six painters, four collections' worth of landscape — places, not faces.
    "hurlbuts-life-of-christ": Artwork(
        "aic", 16439, "Claude Joseph Vernet", "Morning", "1760",
        "A life of Christ for young and old. Vernet's fishermen haul their nets "
        "at first light on a still shore — where the story began with nets left "
        "behind, and where the risen Christ met them again at dawn.",
    ),
    "treatises-of-cyprian": Artwork(
        "cma", 95268, "William Linton", "Carthage", "c. 1830",
        "Cyprian was bishop of Carthage and died for it in 258. Linton paints "
        "the city itself, its harbour lit gold at the day's end.",
    ),
    "journal-of-an-expedition-up-the-niger": Artwork(
        "aic", 57191, "Eugène Fromentin", "On the Nile", "1871",
        "Crowther's journal of a missionary voyage up a great African river. "
        "Fromentin's moored boats and wide water give that voyage its river — "
        "the continent's own, not a Dutch one standing in for it.",
    ),
    "divine-songs-for-children": Artwork(
        "aic", 181702, "Aelbert Cuyp",
        "A View of Vianen with a Herdsman and Cattle by a River", "c. 1643–c. 1645",
        "Watts wrote the first hymnbook for children. Cuyp's river pasture in "
        "warm evening light is the gentle, ordered world those songs sing of.",
    ),
    "pilgrims-progress-words-of-one-syllable": Artwork(
        "aic", 16340, "Joos de Momper, II", "Mountain Road with Travelers", "c. 1615",
        "Bunyan's journey retold for children. Momper's travellers climb a road "
        "under great trees toward the far hills — the way, and the long view "
        "of where it goes.",
    ),
    "our-daily-walk": Artwork(
        "aic", 890, "Jules Dupré", "On the Road", "1856",
        "Meyer's readings are for walking with God one ordinary day at a time. "
        "Dupré's cart keeps to a country road under a great sheltering tree — "
        "an everyday journey, made in company.",
    ),
    # ── Batch 20 · Pascal ──────────────────────────────────────────────────
    "pensees": Artwork(
        "aic", 56905, "James McNeill Whistler",
        "Nocturne: Blue and Gold—Southampton Water", "1872",
        "'The eternal silence of these infinite spaces frightens me.' Whistler's "
        "night water fades into a night sky with no line between them, one low "
        "light hung in it — the vastness Pascal set his thinking reed against.",
        focus=0.2,  # bring the low moon in from the left edge
    ),
    "provincial-letters": Artwork(
        "aic", 81568, "Jean-François Rafaëlli", "Notre Dame de Paris", "c. 1890",
        "The letters were printed in secret and passed from hand to hand through "
        "Paris. Rafaëlli's autumn quai under Notre-Dame, with two nuns walking "
        "by the Seine, recalls the nuns of Port-Royal whom Pascal defended.",
        focus=0.7,
    ),
    "letters-and-minor-works": Artwork(
        "met", 437311, "Camille Pissarro", "Rue de l'Epicerie, Rouen (Effect of Sunlight)", "1898",
        "Rouen, where the Pascal family was converted in 1646 and where the "
        "earliest of these letters was written. Pissarro's old street climbs to "
        "the cathedral towers above a crowded market.",
    ),
    "life-of-pascal": Artwork(
        "aic", 81516, "Jean François Millet", "In the Auvergne", "c. 1866–69",
        "Pascal was born at Clermont in Auvergne, and it was on the Puy de Dôme "
        "above the town that his brother-in-law carried out his experiment on "
        "the weight of the air. Millet's bare volcanic hillside is that country.",
        focus=0.6,
    ),
    # ── Batch 21 · Portraits of Courage, volume 2 ──────────────────────────
    # Volume 1 wears the country Nee never left. No painting of the Punjab
    # plains in the three collections is a landscape rather than a court or
    # devotional scene, so Hyde's life wears its own image instead: the
    # people called him "the man who never sleeps".
    "john-hyde-a-life": Artwork(
        "met", 788905, "Carl Gustav Carus", "Schloss Milkel in Moonlight", "ca. 1833–35",
        "One window lit late in a dark house, the moon over the trees: the night "
        "watches of the missionary the Punjab called \"the man who never "
        "sleeps\". (Was Inness's Moonrise until 2026-10-30.)",
        inset=0.08,
    ),
    # ── Batch 22 · Portraits of Courage, volume 3 ──────────────────────────
    # The founder's pick of five mockups (2026-09-29). Haarlem from the dunes,
    # the Grote Kerk on the skyline: Corrie's city, whole. The Mauritshuis
    # painting, through Wikidata — none of the three museums above hold a view
    # of Haarlem that isn't already another book's.
    "corrie-ten-boom-a-life": Artwork(
        "wikidata", 17275831, "Jacob van Ruisdael", "View of bleaching fields and Haarlem", "1670",
        "Haarlem seen from the dunes, the Grote Kerk rising over the town: the "
        "city where the ten Booms kept their watch shop for a century and hid "
        "Jews from the Nazis in the Beje, a few streets from that church.",
        focus=0.3,
    ),
    # ── Batch 23 · Portraits of Courage, volume 4 ──────────────────────────
    # The founder's pick of five mockups (2026-09-29). A tropical river at
    # sunset for the woman who travelled the Cross River and the Enyong Creek
    # by canoe for forty years. It is Colombia's Magdalena, not the Cross —
    # the rationale says "evokes", never "depicts".
    "mary-slessor-a-life": Artwork(
        "wikidata", 20201742, "Frederic Edwin Church", "La Magdalena", "1854",
        "A tropical river at sunset, palms and forest down to the water: it "
        "evokes the Cross River country she travelled by canoe for forty years. "
        "Church painted the Magdalena in Colombia, but the river, the heat and "
        "the light are hers.",
        focus=0.62,
    ),
    # ── Batch 24 · Portraits of Courage, volume 5 ──────────────────────────
    # The founder's pick of five mockups (2026-09-29). The West Africa Squadron
    # running down a slaver — the rescue that set the boy Ajayi free in 1822.
    # A like capture two decades later, not his own: the rationale says so.
    "samuel-ajayi-crowther-a-life": Artwork(
        "wikidata", 50868900, "Nicholas Matthews Condy",
        "The Capture of the slaver Gabriel by HMS Acorn, 6 July 1841", "1841",
        "A Royal Navy brig running down a slave ship off West Africa, as HMS "
        "Myrmidon ran down the ship that carried the boy Ajayi in 1822: not "
        "his ship, but his deliverance.",
        focus=0.45,
    ),
    # ── Batch 25 · Portraits of Courage, volume 6 ──────────────────────────
    # The founder's pick of five mockups (2026-09-30). Ravi Varma's girl at a
    # doorway giving to a starving beggar: the Mukti of "I am a sweeper".
    "pandita-ramabai-a-life": Artwork(
        "wikidata", 112062313, "Raja Ravi Varma", "Charity", "",
        "A girl in a white sari at her doorway, putting food into a starving "
        "old man's bowl: Ravi Varma, the great Indian painter of her day, "
        "painted the plain mercy Ramabai made a life's work at Mukti.",
        focus=0.5,
    ),
    # ── A. W. Tozer ─────────────────────────────────────────────────────────
    # His first book on the shelf. The Pursuit of God is about the Presence
    # that is already here and the soul that turns to see it, so the ground is
    # light breaking into an ordinary valley, not a distant summit.
    "the-pursuit-of-god": Artwork(
        "aic", 68388, "George Inness", "Catskill Mountains", "1870",
        "Tozer's book is a call to the God who is already present and waiting "
        "to be seen. Inness lets the light break through the cloud onto a "
        "plain farm valley — glory falling on the ordinary ground of life.",
        focus=0.38,
    ),
    # ── A. B. Simpson, The Holy Spirit; or, Power from on High ──────────────
    # The two volumes share one register: weather over land and sea. Part II
    # follows the Spirit from the Gospels to Pentecost and the epistles, so its
    # ground is the wind.
    "power-from-on-high-new-testament": Artwork(
        "aic", 57215, "Elihu Vedder", "Storm in Umbria", "1875",
        "Pentecost came \"as of a rushing mighty wind.\" Vedder's storm sweeps "
        "down over the Umbrian hills, and one small figure walks on into it — "
        "the believer moved and carried by a power not his own.",
        focus=0.68,
    ),
    # Part I follows the Spirit through the Old Testament, whose first picture
    # is the Spirit moving on the face of the waters — so its ground is the sea.
    "power-from-on-high-old-testament": Artwork(
        "met", 437979, "Ivan Konstantinovich Aivazovsky (Hovhannes Aivazian)",
        "Ship by Moonlight", "",
        "\"The Spirit of God moved upon the face of the waters.\" Aivazovsky's "
        "night sea, lit from above — the deep the Spirit brooded over before the "
        "first day. (Was Inness's A Marine until 2026-10-30.)",
    ),
    # ── The diverse-voices books (2026-10-13) ───────────────────────────────
    # Each to its own place, not one generic landscape: Sundar Singh's three
    # in the India he walked (two of Bourne's Himalayan photographs and Lear's
    # Hardwar), a Japanese ink landscape for Uchimura, Boston Common in
    # Maria Stewart's century, and Duncanson again for Zilpha Elaw, beside
    # Richard Allen, who already wears his work.
    "at-the-masters-feet": Artwork(
        "cma", 668066, "Samuel Bourne",
        "The Upper Himmalayahs. View on the New Road between India and China. "
        "Mt. Pangi with the Snowy Peaks of China in the Distance",
        "1863 or 1866",
        "The road out of the Simla hills toward Tibet, two travellers on it and "
        "the snows beyond — the road Sundar Singh walked again and again, for a "
        "book of what the Master told him in prayer.",
        focus=0.2,
    ),
    "reality-and-religion": Artwork(
        "cma", 668049, "Samuel Bourne",
        "Shimla. The Yarrows and Neighboring Hills", "1863–70",
        "Deodar forest on the Simla hills, where the preface is signed (Sabathu, "
        "Simla Hills, 1923): meditations on God, man and nature, from that "
        "nature.",
    ),
    "with-and-without-christ": Artwork(
        "cma", 662050, "Edward Lear", "Hardwar, India", "1875",
        "The pilgrim town on the Ganges where the book's sadhu lay on a bed of "
        "spikes: lives with and without Christ, met on the road.",
        inset=0.05,
    ),
    "how-i-became-a-christian": Artwork(
        "cma", 139454, "Sōami", "Landscape", "early 1500s",
        "Ink mountains over water, with no inscription to read over — the "
        "fields and mountains the young Uchimura roamed \"to commune through "
        "Nature with Nature's God\".",
    ),
    "meditations-maria-w-stewart": Artwork(
        "aic", 44831, "Artist unknown", "Boston Common", "1850–63",
        "Boston's common ground under Beacon Hill, the city where in 1832 she "
        "became the first American woman known to speak to a mixed public "
        "audience. (Lane's Boston harbour was already `first-epistle-of-clement`'s.)",
        focus=0.75,
    ),
    "memoirs-of-mrs-zilpha-elaw": Artwork(
        "cma", 125236, "Robert S. Duncanson", "View of Lake Pepin, Minnesota",
        "1862",
        "A wide calm water under a clearing sky, by the foremost Black American "
        "landscape painter of her century, who also paints the ground of "
        "Richard Allen's life — two Black Methodist preachers of one generation.",
    ),
    # ── Batch 26 · Luther, Ryle and Augustine (2026-10-27) ──────────────────
    # Eleven of the last published plates. Luther gets his own country's
    # Romantics (Friedrich, his pupil Heinrich, Dahl of Dresden, Leypold);
    # Ryle the English country (Wilson, Gainsborough, Crome) and a haywain;
    # and Augustine — railed, so the ground is seen beside the title, never
    # under it — the classical world his City of God watched fall, and its sea.
    "bondage-of-the-will": Artwork(
        "met", 439333, "Julius von Leypold", "Wanderer in the Storm", "1835",
        "A lone man bent into the gale on a field path — powerless against the "
        "weather he walks in, which is Luther's whole case against Erasmus: the "
        "will is not free to save itself.",
        focus=0.7,
    ),
    "first-principles-of-the-reformation": Artwork(
        "met", 439343, "Johan Christian Dahl", "Copenhagen Harbor by Moonlight",
        "1846",
        "The spires of a Lutheran city in the moonlight, the harbour still "
        "astir: the Theses and the three treatises of 1520 are what such a city "
        "was built on.",
        focus=0.4,
    ),
    "large-catechism": Artwork(
        "met", 438417, "Caspar David Friedrich", "Two Men Contemplating the Moon",
        "ca. 1825–30",
        "A master and his pupil stopped together on the path to look at the "
        "same light — Friedrich painted himself with August Heinrich. The "
        "Large Catechism is Luther teaching the teachers.",
        focus=0.4,
    ),
    "small-catechism": Artwork(
        "met", 439346, "August Heinrich", "At the Edge of the Forest", "ca. 1820",
        "The pupil's own picture, beside his master's on the Large Catechism: "
        "the plain edge of a wood and an open field, for the little book Luther "
        "wrote for the head of every household to teach at home.",
    ),
    "holiness": Artwork(
        "met", 437941, "Richard Wilson",
        "Lake Nemi and Genzano from the Terrace of the Capuchin Monastery",
        "ca. 1756–57",
        "Two friars on a terrace above a still lake in clear light — the "
        "pursuit Ryle calls \"the one thing needful\": \"follow holiness, "
        "without which no man shall see the Lord.\"",
    ),
    "knots-untied": Artwork(
        "met", 436057, "John Crome", "Hautbois Common, Norfolk",
        "probably ca. 1810",
        "Plain English ground under a broad sky, by the painter of plain "
        "Norfolk: Ryle's plain statements on the disputed points, made in the "
        "open.",
    ),
    "old-paths": Artwork(
        "met", 436441, "Thomas Gainsborough", "Wooded Upland Landscape",
        "probably 1783",
        "\"Stand ye in the ways, and see, and ask for the old paths, where is "
        "the good way, and walk therein\" (Jeremiah 6:16) — the old road "
        "winding on through the English country to its church.",
    ),
    "practical-religion": Artwork(
        "cma", 148215, "Worthington Whittredge", "Landscape with Haywain", "1861",
        "Hay being got in from an open valley in Ryle's own decade: the daily "
        "duties of professing Christians, done in the ordinary field.",
        focus=0.3,
    ),
    "the-city-of-god": Artwork(
        "cma", 150353, "John Martin", "Ruins of an Ancient City", "c. 1810–20",
        "A temple's broken colonnade over a whole fallen city. Augustine wrote "
        "after the sack of Rome to set the city that passes against the City "
        "that remains.",
        focus=0.1,
    ),
    "on-the-trinity": Artwork(
        "cma", 151257, "Philipp Hackert", "View of the Gulf of Pozzuoli from Solfatara",
        "1803",
        "A southern shore and its wide bay. The old story has Augustine walking "
        "the shore, pondering the Trinity, and finding a child trying to empty "
        "the sea into a hole in the sand — sooner that, the child said, than this.",
        focus=0.2,
    ),
    "on-christian-doctrine": Artwork(
        "met", 437468, "Hubert Robert", "The Portico of a Country Mansion", "1773",
        "A classical portico taken into daily use. On Christian Doctrine tells "
        "the teacher to take the gold of Egypt — the learning of the pagan "
        "world — and put it to the service of truth.",
        focus=0.2,
    ),
    # ── Batch 27 · the last painted plates (2026-10-29) ─────────────────────
    # Fourteen singles and pairs: Owen, Torrey, Murray, Moody, Bunyan, Baxter,
    # Watson, Calvin, Teresa, Anselm, Gregory and Phillis Wheatley. Met and
    # Cleveland only — Wikimedia was refusing this session's requests (see the
    # level-up-cover skill). Laid-out authors keep their layouts; each pick was
    # judged on its composed twin.
    "abide-in-christ": Artwork(
        "cma", 173658, "Emilie Preyer", "Still Life with Fruit", "1873",
        "\"I am the vine, ye are the branches: he that abideth in me, and I in "
        "him, the same bringeth forth much fruit.\" Grapes on the vine leaf, "
        "and the fruit: Murray's whole book is that verse. (Its wash fades the "
        "upper half, so the fruit sits low; cropped clear of her signature.)",
        focus=0.72,
    ),
    "secret-power": Artwork(
        "met", 437078, "Achille-Etna Michallon", "Waterfall at Mont-Dore", "1818",
        "Moody's secret of power is the Holy Spirit, given like water poured "
        "out: a fall coming down out of the rock with its whole weight.",
    ),
    "how-to-pray": Artwork(
        "cma", 159270, "Heinrich Hansen", "The Slotskirken of Christiansborg, Copenhagen",
        "c. 1850s",
        "\"Enter into thy closet, and when thou hast shut thy door, pray\": an "
        "empty chapel in quiet light, the place set apart.",
    ),
    "what-the-bible-teaches": Artwork(
        "met", 10154, "Albert Bierstadt", "The Rocky Mountains, Lander's Peak", "1863",
        "Torrey's survey of every great doctrine of Scripture, given the whole "
        "range at once: peak beyond peak, under one sky. The diagonal shows the "
        "upper half, so the ground is chosen for its summits.",
    ),
    "the-holy-war": Artwork(
        "met", 436553, "Goya", "A City on a Rock", "",
        "A walled city on its rock, assailed from the air: Bunyan's Mansoul, "
        "the town lost to Diabolus and taken again by Emmanuel.",
    ),
    "the-saints-everlasting-rest": Artwork(
        "met", 435905, "Claude Lorrain (Claude Gellée)", "The Ford", "possibly 1636",
        "Travellers and their herd crossing a still river in the evening light, "
        "the day's road nearly done: \"there remaineth therefore a rest to the "
        "people of God.\"",
    ),
    "a-body-of-divinity": Artwork(
        "cma", 145450, "Emanuel de Witte", "Interior of a Church", "c. 1680",
        "A whitewashed Reformed church, the hearers gathered: Watson's book is "
        "the Westminster catechism preached, sermon by sermon, from such a pulpit.",
    ),
    "communion-with-god": Artwork(
        "cma", 139815, "Thomas Doughty", "View of a Lake", "c. 1830s",
        "A still lake under a quiet sky — Owen's communion with the Father, Son "
        "and Spirit is fellowship in rest, not effort.",
    ),
    "the-glory-of-christ": Artwork(
        "met", 436833, "Arkhyp Kuindzhi (Arkhip Ivanovich Kuindzhi)", "Red Sunset",
        "1905–8",
        "A low sun blazing under a dark cloud. Owen's last book, finished as he "
        "was dying, is a meditation on the glory he expected soon to see.",
    ),
    "institutes-of-the-christian-religion": Artwork(
        "cma", 141168, "Gustave Courbet", "Panoramic View of the Alps, Les Dents du Midi",
        "1877",
        "The Alps above the Lake of Geneva, Calvin's city, painted by Courbet in "
        "his exile on its shore.",
    ),
    "interior-castle": Artwork(
        "met", 437171, "Emanuel Murant", "The Old Castle", "",
        "Teresa pictures the soul as a castle of many mansions, with God in the "
        "innermost: an old castle standing in its own country.",
        focus=0.1,
    ),
    "proslogium-monologium-cur-deus-homo": Artwork(
        "met", 437189, "Pieter Neeffs the Younger", "Interior of a Gothic Church at Night",
        "ca. 1660",
        "A Gothic church by lamplight. Eadmer says the argument of the Proslogium "
        "came to Anselm at Bec during the night office, after long sleepless search.",
    ),
    "the-book-of-pastoral-rule": Artwork(
        "met", 437042, "Anton Mauve", "The Return to the Fold", "",
        "A shepherd bringing his flock home: Gregory's rule is for those who "
        "keep the flock, and the title says what kind of rule it is.",
    ),
    "poems-on-various-subjects": Artwork(
        "cma", 106088, "Winslow Homer", "Early Morning After a Storm at Sea",
        "1900–1903",
        "The Atlantic she was carried across as a child — \"'Twas mercy brought "
        "me from my Pagan land\" — in the first light after the storm.",
    ),
    # ── Batch 28 · the October imports (2026-10-31) ─────────────────────────
    # Thirty books that arrived on plates in one day of imports: the Fathers
    # (classical and Mediterranean ground), Owen, Taylor, Doddridge, Ryle and
    # Newman (English and Low Countries), de Sales and Loyola (mountains), all
    # under the three-per-painter gate. Met and Cleveland only.
    "against-the-arians": Artwork(
        "met", 438949, "Constantin Hansen", "Columns of the Temple of Neptune at Paestum", "1838",
        "Doric columns still standing after two thousand years: Athanasius held the Nicene faith against the Arians when emperors, councils and exile were all against him.",
    ),
    "on-the-holy-spirit": Artwork(
        "cma", 150968, "Albert Bierstadt", "Fir Trees and Storm Clouds", "c. 1870",
        "Wind driving cloud over the mountain firs — pneuma, the Spirit whose deity Basil defended from his Cappadocian uplands.",
    ),
    "the-hexaemeron": Artwork(
        "cma", 136270, "Asher B. Durand", "Forest Stream with Vista", "1872",
        "Water, trees and light: the made world Basil walked his Lenten congregation through day by day in his sermons on the six days of creation.",
    ),
    "the-consolation-of-philosophy": Artwork(
        "met", 437973, "François Marius Granet", "Ponte San Rocco and Waterfalls, Tivoli", "ca. 1810–20",
        "An Italian gorge where a ruined bridge still spans the falls — what endures under Fortune's wheel, for the book Boethius wrote in prison awaiting death.",
    ),
    "the-dialogue-of-catherine-of-siena": Artwork(
        "met", 438644, "Simon Denis", "View on the Quirinal Hill, Rome", "1800",
        "Rome from its hill: Catherine laboured to bring the papacy back to Rome, and died there in 1380.",
    ),
    "exhortation-to-the-heathen": Artwork(
        "met", 437326, "Nicolas Poussin", "Blind Orion Searching for the Rising Sun", "1658",
        "A blind giant striding toward the sunrise: Clement of Alexandria calls the Greeks out of their myths toward the Logos, the true Light — and Poussin paints their own myth of a man seeking the dawn.",
    ),
    "the-epistles-of-cyprian": Artwork(
        "cma", 152765, "Richard Parkes Bonington", "The Doge's Palace, Venice", "1826",
        "Ships at a Mediterranean quay: from hiding during the Decian persecution Cyprian governed the church of Carthage by letter, and the letters went out by sea.",
    ),
    "catechetical-lectures": Artwork(
        "met", 436241, "Jules Dupré", "Cows Crossing a Ford", "1836",
        "A crossing through water: Cyril's lectures were given in Jerusalem to the candidates preparing for baptism at Easter.",
    ),
    "introduction-to-the-devout-life": Artwork(
        "cma", 140343, "Narcisse Diaz de la Peña", "The Pyrenees, the Peak of the Midi de Bigorre", "1871–1872",
        "Mountain country under open sky, for the bishop of the Savoy whose book takes devotion out of the cloister into every ordinary life.",
    ),
    "treatise-on-the-love-of-god": Artwork(
        "cma", 150051, "Jean-Léon Gérôme", "Alpine Landscape:  The Handegg, Switzerland", "1850s",
        "The high Alps of Francis de Sales' own Savoy, where the love of God is a long ascent.",
    ),
    "the-theological-orations": Artwork(
        "cma", 84371, "Henri-Edmond Cross", "The Pink Cloud", "c. 1896",
        "Dawn colour over a southern sea: Gregory of Nazianzus, theologian and poet, preached these five orations on the Trinity in Constantinople.",
    ),
    "the-great-catechism": Artwork(
        "met", 438640, "Simon Denis", "Mountainous Landscape at Vicovaro", "ca. 1786–97",
        "Hills under a high sky, ordered and whole: Gregory of Nyssa's handbook sets out the faith as one coherent account for those who teach it.",
        inset=0.05,
    ),
    "the-life-of-god-in-the-soul-of-man": Artwork(
        "met", 436830, "Philips Koninck", "A Panoramic Landscape with a Country Estate", "ca. 1649",
        "A wide plain under a vast sky — Scougal's \"divine life\" is the soul opened to God, nothing narrower.",
    ),
    "the-spiritual-exercises": Artwork(
        "cma", 143772, "Asher B. Durand", "Trees on a Rocky Hillside", "c. 1849",
        "Trees rooted in rock: Ignatius kept his vigil at the crags of Montserrat before he wrote the Exercises.",
    ),
    "expository-thoughts-on-matthew": Artwork(
        "met", 437179, "Patrick Nasmyth", "Near Penshurst, Kent", "1828",
        "The English countryside of Ryle's own century, for plain expositions written to be read aloud at family prayers.",
    ),
    "holy-dying": Artwork(
        "met", 437520, "Théodore Rousseau", "Sunset near Arbonne", "ca. 1860–65",
        "The day going down in a blaze: Jeremy Taylor's Holy Dying teaches how to come to evening well.",
    ),
    "holy-living": Artwork(
        "met", 437514, "Théodore Rousseau", "The Edge of the Woods at Monts-Girard, Fontainebleau Forest", "1852–54",
        "The companion to Holy Dying, by the same painter: full daylight at the wood's edge, for the rule of a holy life.",
    ),
    "commentary-on-romans": Artwork(
        "cma", 95284, "Narcisse Diaz de la Peña", "Path Near the Pond of Vipers, Fontainebleau Forest", "c. 1860s",
        "A path through deep wood toward the light: Calvin's commentary walks Romans verse by verse, from ruin to grace.",
    ),
    "homilies-on-matthew": Artwork(
        "cma", 146071, "Elihu Vedder", "Three Trees: Italy", "1871",
        "Tall cypresses in a southern landscape, for the Golden Mouth of Antioch preaching through the first Gospel.",
    ),
    "homilies-on-romans": Artwork(
        "met", 438953, "Carl Rottmann", "The Cemetery at Pronoia near Nauplia", "ca. 1841–47",
        "Greek ground under a rainbow after storm — the covenant sign over the land of Chrysostom's own language, for his sermons on Romans.",
        inset=0.06,
    ),
    "apologia-pro-vita-sua": Artwork(
        "met", 436560, "Jan van Goyen", "River View with a Village Church", "",
        "A church spire seen across the water: Newman's account of his journey from the Church of England to Rome.",
    ),
    "indwelling-sin-in-believers": Artwork(
        "cma", 126243, "Julius Caesar Ibbetson", "A Storm Behind the Isle of Wight", "c.179(?)",
        "A storm still breaking on an English coast: Owen on the sin that remains in believers and wars against them.",
    ),
    "of-temptation": Artwork(
        "met", 436827, "Barend Cornelis Koekkoek", "Sunset on the Rhine", "1853",
        "A castle keeping watch above the river at dusk: \"Watch and pray, that ye enter not into temptation\" — Owen's text.",
    ),
    "the-death-of-death-in-the-death-of-christ": Artwork(
        "met", 437526, "Peter Paul Rubens", "A Forest at Dawn with a Deer Hunt", "ca. 1635",
        "First light breaking through a dark wood: the death of Christ as the death of death.",
    ),
    "the-grace-and-duty-of-being-spiritually-minded": Artwork(
        "cma", 173633, "William Trost Richards", "June Day", "1870",
        "Light high in the summer trees: \"Set your affection on things above\" — Owen's call to a mind set on the Spirit.",
    ),
    "the-journal-of-john-wesley": Artwork(
        "cma", 122340, "Aelbert Cuyp", "Travelers in Hilly Countryside", "c. 1650",
        "A rider on a country road: Wesley rode some 250,000 miles in fifty years of preaching, and wrote the journal in the saddle's pauses.",
    ),
    "dialogue-with-trypho": Artwork(
        "met", 437102, "Pieter de Molijn", "Landscape with a Cottage", "1629",
        "A path over open dunes: Justin tells how, walking alone near the sea, he met the old man who turned him from philosophy to the prophets.",
    ),
    "the-first-apology": Artwork(
        "cma", 151882, "Claude-Joseph Vernet", "The Waterfalls at Tivoli", "1737",
        "The falls at Tivoli, on the emperors' doorstep: Justin's Apology was addressed to Antoninus Pius in Rome.",
    ),
    "the-apology-of-tertullian": Artwork(
        "cma", 145309, "Pierre Henri de Valenciennes", "View of Rome", "c. 1782–84",
        "Rome itself, the city Tertullian's Apology answered on behalf of the persecuted Christians.",
    ),
    "the-rise-and-progress-of-religion-in-the-soul": Artwork(
        "met", 436193, "Narcisse-Virgile Diaz de la Peña", "The Edge of the Woods", "1872",
        "A way out of the wood into the light: Doddridge's book follows the soul from awakening to maturity, step by step.",
    ),
    # ── Batch 29 · three Fathers imported 2026-10-31 ─────────────────────────
    "against-heresies": Artwork(
        "cma", 135173, "Paul Cezanne", "The Brook", "c. 1895–1900",
        "A clear stream under green trees in southern France: Irenaeus, bishop of Lyon, answered the Gnostic systems with the one living tradition handed down from the apostles.",
    ),
    "on-first-principles": Artwork(
        "met", 441379, "Peder Balke", "The North Cape by Moonlight", "1848",
        "Light breaking through cloud over dark water — Origen's first principles begin from God, the Light by whom everything else is seen.",
    ),
    "church-history": Artwork(
        "met", 437471, "Hubert Robert", "Aqueduct in Ruins", "",
        "A Roman aqueduct still carrying the land's life after its empire passed: Eusebius tells how the church grew across that world, from the apostles to Constantine.",
    ),
    "faithful-with-little": Artwork(
        "met", 436535, "Vincent van Gogh", "Wheat Field with Cypresses", "1889",
        "Ripe wheat under a bright summer sky: the harvest that comes of small, "
        "faithful sowing, warm and plain enough to carry the title in dark ink.",
        focus=0.80,
        inset=0.05,
        # Set in dark ink (`covers.INK_DARK`): one wide pool of sun from the byline
        # to the subtitle, paling the cypress and the bluest swirls where the
        # words cross them, and a haze rising from the foot under the mark. The
        # weakest pair that clears every `DARK_INK_BOXES_BY_SLUG` bar by 8%.
        glow=((0.5, 0.42, 1.05, 0.44, 0.70), (0.5, 1.0, 1.2, 0.26, 0.5)),
    ),
    # ── Batch 30 · eight imports of 2026-10-31 / 11-01 ──────────────────────
    "epistle-and-martyrdom-of-polycarp": Artwork(
        "cma", 122351, "Joseph Mallord William Turner", "The Burning of the Houses of Lords and Commons, 16 October 1834", "1835",
        "Fire over the water and a crowd watching from the far bank: the aged bishop of Smyrna was burned before the city, and the church that watched wrote down his last prayer.",
    ),
    "in-darkest-england-and-the-way-out": Artwork(
        "cma", 140428, "Walter Greaves", "Gray and Silver:  A Nocturne", "c. 1880–1900",
        "The Thames at night in Booth's own decades: the dark London his book set out to lead its poorest out of.",
    ),
    "on-the-making-of-man": Artwork(
        "met", 436229, "Gaspard Dughet", "Imaginary Landscape", "",
        "A whole ordered world of hill, wood and water: Gregory of Nyssa's treatise on the creation of man completes his brother Basil's sermons on the six days.",
    ),
    "tertullian-on-prayer": Artwork(
        "met", 441933, "Vilhelm Hammershøi", "Moonlight, Strandgade 30", "1900–1906",
        "An empty room, the door shut and moonlight through the window — \"enter into thy closet\", the place Tertullian's short treatise on the Lord's Prayer begins.",
    ),
    "the-divine-institutes": Artwork(
        "met", 435756, "Sébastien Bourdon", "A Classical Landscape", "probably 1660s",
        "Temples in a Roman landscape: Lactantius, tutor to Constantine's son, set out the faith for the educated pagans of that world.",
    ),
    "the-idea-of-a-university": Artwork(
        "met", 439122, "Carl Gustav Carus", "Gothic Windows in the Ruins of the Monastery at Oybin", "ca. 1828",
        "A Gothic window opening onto light: Newman's university is learning in the old collegiate tradition, open to the whole of knowledge.",
    ),
    "the-octavius": Artwork(
        "met", 435749, "Eugène Boudin", "On the Beach at Trouville", "1863",
        "People walking along a shore: the Octavius is a conversation held strolling on the beach at Ostia, between a Christian and a pagan friend.",
    ),
    "who-is-the-rich-man-that-shall-be-saved": Artwork(
        "met", 435906, "Claude Lorrain (Claude Gellée)", "Pastoral Landscape: The Roman Campagna", "ca. 1639",
        "A rich and settled country in golden light: Clement asks what the young ruler's command means for a Christian who owns such land.",
    ),
    # ── Batch 31 · the import that landed as the no-plate gate went in ─────────
    "the-shepherd-of-hermas": Artwork(
        "met", 816621, "Giovanni Benedetto Castiglione (Il Grechetto)", "Roman Landscape with a Shepherd and Sheep", "late 1640s",
        "A shepherd and his flock in the country outside Rome: Hermas's visions come to him on the roads around the city, and the angel of repentance meets him dressed as a shepherd.",
    ),
    # ── Batch 32 · six adult classics move from drawn Originals to paintings ──
    "orthodoxy": Artwork(
        "cma", 125234, "Claude Monet", "Low Tide at Pourville, near Dieppe, 1882", "1882",
        "White cliffs over a shining sea: the yachtsman of the opening chapter who sets out for a new island and lands, without knowing it, on England.",
    ),
    "heretics": Artwork(
        "met", 436209, "Gerrit Dou", "An Evening School", "ca. 1655–57",
        "A circle of faces round one candle at night: Chesterton's case that every man argues from a creed, and had better know which.",
        inset=0.16,
    ),
    "the-everlasting-man": Artwork(
        "met", 436570, "El Greco (Domenikos Theotokopoulos)", "The Adoration of the Shepherds", "ca. 1605–10",
        "Shepherds kneeling at night in the stable-cave: \"The God in the Cave\", the hinge of the book.",
    ),
    "phantastes": Artwork(
        "met", 437655, "Georges Seurat", "The Forest at Pontaubert", "1881",
        "A wood shot through with green light: the trees that grow round Anodos's bed as his room becomes Fairy Land.",
    ),
    "unspoken-sermons": Artwork(
        "met", 436832, "Philips Koninck", "Wide River Landscape", "ca. 1648–49",
        "Heavy cloud over a wide country with light breaking on the land below, as the drawn Original had it over MacDonald's Aberdeenshire hills.",
        inset=0.04,
    ),
    "diary-of-an-old-soul": Artwork(
        "met", 436839, "Georges de La Tour", "The Penitent Magdalen", "ca. 1640",
        "One woman alone with a candle at night: a daily book of verse prayers written in grief.",
        inset=0.06,
    ),
    # ── Batch 31 · two more that landed on plates as the gate went in ─────────
    "to-autolycus": Artwork(
        "met", 438634, "Jules Coignet", "View of Beirut", "1844",
        "A white town above a calm sea on the Syrian coast near Antioch, under a wide clear sky: Theophilus's own shore, and the creation he asks his friend to see whole.",
        focus=0.60, inset=0.02,
    ),
    "refutation-of-all-heresies": Artwork(
        "met", 10500, "Thomas Cole", "A View near Tivoli (Morning)", "1832",
        "A ruined Roman aqueduct in the Campagna outside Rome: the city whose schools and sects Hippolytus took apart one by one.",
        focus=0.75,
    ),
    # ── Batch 33 · the stacked October/November imports ─────────────────────
    "letters-of-jerome": Artwork(
        "met", 926221, "Antoine-Alphonse Montfort", "Cedars of Lebanon", "1837",
        "The cedars of Lebanon on the mountains above the Holy Land: Jerome wrote these letters from Bethlehem, where he settled to translate the Scriptures.",
        inset=0.04,
    ),
    "the-instructor": Artwork(
        "met", 441364, "Jean-Léon Gérôme", "Study of Palm Trees", "1855/56",
        "Palms of the Egyptian shore: Clement taught in Alexandria, and The Instructor trains the Christian in the ordinary life of that city.",
        focus=0.45,
    ),
    "against-marcion": Artwork(
        "cma", 149665, "Arnold Böcklin", "Ruin by the Sea", "1881",
        "A ruined building on a sea cliff under a storm: Tertullian takes Marcion's system apart and shows the one God, maker of sea and sky, still standing.",
        focus=0.0,
        inset=0.06,
    ),
    "homilies-on-the-first-epistle-of-john": Artwork(
        "cma", 148312, "William Stanley Haseltine", "Capri", "1869",
        "A rock in a calm Mediterranean sea at evening: Augustine preached these Easter homilies on the epistle of love to his people at Hippo, on that sea's African shore.",
        focus=0.62,
    ),
    "working-for-god": Artwork(
        "met", 11053, "Martin Johnson Heade", "Newburyport Meadows", "ca. 1876–81", "Haystacks gathered on a broad green meadow under breaking cloud: fruitful labour, the harvest brought in.",
        focus=0.15, inset=0.015,
    ),
    "lectures-to-professing-christians": Artwork(
        "met", 10768, "Thomas Doughty", "On the Hudson", "1830–35", "The Hudson valley in Finney's own decade: the New York country his lectures were preached to.",
        focus=0.60, inset=0.01,
    ),
    "the-dominion-of-sin-and-grace": Artwork(
        "met", 438950, "Eugène Isabey", "A Storm off the Normandy Coast", "probably 1850s", "A black storm over breaking sea, torn by a bar of red light: sin's dominion broken open by grace.",
        focus=0.50, inset=0.02,
    ),
    "table-talk": Artwork(
        "met", 435646, "Bernardo Bellotto", "Pirna: The Obertor from the South", "mid-1750s",
        "A Saxon town gate in Luther's own country: the Table Talk was gathered by students at his table in Wittenberg, a short way down the Elbe.",
        focus=0.65,
        inset=0.04,
    ),
    "parochial-and-plain-sermons-vii": Artwork(
        "met", 438954, "Johan Christian Dahl", "Mother and Child by the Sea", "1830",
        "A mother and child on a dark shore watching a boat under the moon: \"The night is dark, and I am far from home\" — Newman's \"Lead, Kindly Light\", written at sea in the years of these sermons at St Mary's, Oxford.",
        focus=0.4,
        inset=0.06,
    ),
    "a-practical-view-of-christianity": Artwork(
        "met", 437643, "Samuel Scott", "The Building of Westminster Bridge", "",
        "Westminster on the Thames: Wilberforce wrote his Practical View for the fashionable London he moved in as a member of Parliament.",
        focus=0.60,
        inset=0.02,
    ),
    "letters-of-samuel-rutherford": Artwork(
        "cma", 141640, "William Bradford", "Labrador Coast", "c. 1860",
        "A cold northern shore under a heavy sky: most of Rutherford's letters were written from banishment in Aberdeen, far from his flock at Anwoth.",
        focus=0.60,
    ),
    "the-method-of-grace": Artwork(
        "met", 437852, "Joseph Mallord William Turner", "Saltash with the Water Ferry, Cornwall", "1811",
        "A ferry crossing on a West Country estuary: Flavel preached in Dartmouth, on the Devon coast just across the water from Cornwall.",
        focus=0.45,
        inset=0.02,
    ),
    "the-crook-in-the-lot": Artwork(
        "cma", 150021, "Pierre Jean Boquet", "Pollard Willow", "after 1804",
        "A gnarled, cut-back willow still putting out green, with a herdsman resting in its shade: Boston's crook in the lot, of God's making and borne in patience.",
    ),
    "the-christians-great-interest": Artwork(
        "cma", 173657, "James M. Hart", "Morning in New England", "1873",
        "Morning over quiet farmland: Guthrie wrote for the plain country people of his Ayrshire parish at Fenwick.",
        focus=0.25,
    ),
    "the-jerusalem-sinner-saved": Artwork(
        "met", 437590, "Salomon van Ruysdael", "View of the Town of Alkmaar", "",
        "A town seen across the fields, its great church rising over the roofs: the gospel was to be preached first in the city that crucified Christ, \"beginning at Jerusalem\".",
        focus=0.30,
    ),
    "the-upper-room": Artwork(
        "met", 435793, "British Painter", "Tottenham Church", "",
        "An English parish church among its trees: Ryle's last collection gathers plain sermons he preached to such congregations across a long ministry.",
        focus=0.50,
    ),
    "the-art-of-divine-contentment": Artwork(
        "cma", 122345, "Meindert Hobbema", "A Cottage in the Woods", "c. 1662",
        "A modest cottage and a sandy road under great trees: the contentment Watson teaches is learned in whatever state God sets a person.",
    ),
    "treatise-on-grace": Artwork(
        "cma", 173632, "Hendrik Dirk Kruseman van Elten", "Landscape near Granby, Connecticut", "1870s",
        "The Connecticut valley in autumn: Edwards's own country, where he preached at Northampton and wrote of the grace that makes a new creature.",
    ),
    "the-two-covenants": Artwork(
        "met", 435877, "Paul Cézanne", "Mont Sainte-Victoire and the Viaduct of the Arc River Valley", "1882–85",
        "A mountain and the viaduct that crosses the valley below it: Murray's two covenants, the old that could only fail and the new sealed in Christ.",
        focus=0.45,
    ),
    "gods-way-of-peace": Artwork(
        "met", 438951, "Johan Thomas Lundbye", "An Evening beside Lake Arresø", "ca. 1837", "A still lake at evening under a pale, cloudless sky: the quiet Bonar offers the anxious heart.",
        focus=0.05, inset=0.04,
    ),
    "old-testament-types-and-teachings": Artwork(
        "met", 10508, "Samuel Colman", "The Hill of the Alhambra, Granada", "1865", "A walled citadel on a sun-baked hill above a dusty road and an old bridge: the city-on-a-hill country of the Old Testament.",
        focus=0.40, inset=0.01,
    ),
    "the-rent-veil": Artwork(
        "met", 441769, "Joseph Wright (Wright of Derby)", "Virgil's Tomb by Moonlight, with Silius Italicus Declaiming", "1779", "Cloud torn open over an ancient tomb and the light pouring through: the veil rent and the way into the holiest laid open.",
        focus=0.90, inset=0.01,
    ),
    "the-deeper-christian-life": Artwork(
        "met", 461186, "French or American Artist (possibly Victor de Grailly, Paris, 1804–1889)", "Hudson River Scene", "1830–50", "A still river lying deep between mountains: the quiet depth Murray calls the believer into.",
        focus=0.10, inset=0.01,
    ),
    "the-school-of-obedience": Artwork(
        "met", 10786, "Asher Brown Durand", "The Beeches", "1845", "A worn path under great beeches, walked toward the light: obedience as a road learned step by step.",
        focus=0.50, inset=0.01,
    ),
    "the-lords-prayer": Artwork(
        "cma", 173542, "John Gadsby Chapman", "Harvest on the Roman Campagna", "1868",
        "Haystacks and a threshing floor in the sun: the grain gathered in and "
        "beaten out for bread, asked for one day at a time. (It wore Van Gogh's "
        "wheat field until Faithful with Little, chosen by the founder, took it.)",
        focus=0.08,
    ),
    "the-beatitudes": Artwork(
        "met", 437431, "Auguste Renoir", "Hills around the Bay of Moulin Huet, Guernsey", "1883", "A green hillside falling to a quiet bay: the slope above the water where the Beatitudes were first spoken.",
        focus=0.20, inset=0.04,
    ),
    "in-his-steps": Artwork(
        "met", 437686, "Alfred Sisley", "Rue Eugène Moussoir at Moret: Winter", "1891",
        "A town street under snow, a few figures walking up it one behind "
        "another: Sheldon's Raymond, and the steps the novel asks its people to "
        "follow. The crop keeps the walkers and leaves the signature out.",
        focus=0.25, inset=0.04,
    ),
    # ── Batch 34 · two more Apostolic Fathers (Lightfoot) ─────────────────────
    "the-didache": Artwork(
        "met", 12162, "John Singer Sargent", "Reapers Resting in a Wheat Field", "1885",
        "Wheat cut and gathered into sheaves: the Didache prays that as the bread once scattered upon the mountains was gathered into one, so the church may be gathered into God's kingdom. (Inness's Wheat Field was the first pick, but he is already on three works.)",
    ),
    "the-epistle-of-barnabas": Artwork(
        "met", 436090, "Charles-François Daubigny", "Landscape with a Sunlit Stream", "ca. 1877",
        "Trees growing up beside sunlit water: Barnabas reads the tree planted by the streams of waters as the cross and the water of baptism together.",
    ),
}


# ── Curated artwork used as a GROUND, not as the cover ────────────────────────
#
# Fetched exactly like ``CURATED`` above, pointed exactly like
# ``designed_covers.DERIVED_GROUND``. That sentence is the whole tier.
#
# WHY IT HAS TO EXIST. A work with a hand-made English cover and translations
# needs a wordless ground for those translations to wear, and ``DERIVED_GROUND``
# makes one by cropping the English cover's own photography. That works when
# there IS photography to cut — fourteen times it did. It cannot work when the
# designed cover has no picture in it that survives losing its words:
#
#   * ``the-inner-chamber`` is a stone doorway around a black void. Every crop
#     is either the void — an empty dark rectangle — or the lintel where the
#     byline sits.
#   * ``prayer-the-pulse-of-life`` is brown bokeh behind an ECG line. The line
#     IS the design and it sits where the title goes; what is left is a blur,
#     and a crop of a blur is a blur.
#
# The three ways out are: crop anyway and ship a wash (which is what those two
# did, out of ``DERIVED_GROUND``, until this table existed); move the work to
# ``CURATED``, which points EVERY edition at the painting and so retires the
# hand-made English cover; or this — give the translations a real painting and
# leave English alone. Only the third keeps both halves, which is why it is
# worth a third table rather than a flag on one of the other two.
#
# WHY NOT A FLAG. ``Ground`` is a crop recipe: four numbers and the digest of
# the cover they were cut from, policed by a gate that re-reads that digest. An
# ``Artwork`` is a museum object id and a licence receipt. Nothing about one is
# a special case of the other, and the registries stay separate for the reason
# the header above gives for ``CURATED`` and ``DERIVED_GROUND`` — one carries a
# collection's licence receipt and the other must never be mistaken for it.
#
# ART DIRECTION is the same as ``CURATED``: landscape, architecture, sky, water,
# path; no figurative devotional painting. A ground has the title drawn over it
# in every language, so it also has to survive being the BACKGROUND of type in
# a script it was not chosen for — which is the one extra thing asked of this
# tier over the other, and the reason `tune_art_scrim.py` measures these files
# alongside the rest.
CURATED_GROUND: dict[str, Artwork] = {
    "the-inner-chamber": Artwork(
        "met", 440726, "Adolph Menzel", "The Artist’s Sitting Room in Ritterstrasse", "1851",
        "Murray’s first two chapters are “The Morning Hour” and “The Door Shut "
        "— Alone With God”, and this is a back room with the door shut, morning "
        "at the window, a table drawn up to it and nobody there. Menzel painted "
        "his own lodgings. The book is about the ordinary private room rather "
        "than a sanctuary, and so is the picture — which is also why it is not "
        "the church interior on `the-reformed-pastor`.",
    ),
    "humility-2": Artwork(
        "met", 459122, "Paul-Désiré Trouillebert", "A Pond near Nangis", "1880–95",
        "A still pond, a moored boat, low trees under a quiet sky: the lowliest "
        "of places, painted without any drama. Murray calls humility the beauty "
        "of holiness, and finds it in the low place. Replaced the crop of the "
        "designed cover, which stretched a strip of a 443px raster into bands.",
    ),
    # Three designed covers whose picture was a stock photograph (praying
    # hands, a woman at prayer, figures leaping on a beach) sat oddly beside
    # museum paintings on the same shelf (cover ideas #26, founder yes
    # 2026-11-29). Each English edition already wore its ground with live
    # type (ENGLISH_ON_GROUND), so the ground is all that changes; the
    # designed files stay frozen, unworn.
    "godliness": Artwork(
        "aic", 874, "Jean Charles Cazin", "Landscape", "c. 1895",
        "Catherine Booth's Godliness is practical holiness preached to working "
        "people: a rutted country road past a cottage and a field under a grey "
        "sky, nothing lovely about it but the faithfulness of the ground. A "
        "plain, serious picture for a plain, serious book, replacing a stock "
        "photograph of praying hands.",
        focus=0.3,
    ),
    "purity-of-heart": Artwork(
        "aic", 97933, "Claude Monet", "Water Lily Pond", "1917–19",
        "“Blessed are the pure in heart”: still water that holds the "
        "sky, and lilies that open white out of it. William Booth's subject is a "
        "heart made clean rather than kept apart, and Monet's pond is a living one. "
        "Replaces a stock photograph of a woman at prayer.",
    ),
    "the-christians-secret-of-a-happy-life-4": Artwork(
        "met", 437847, "Constant Troyon", "Road in the Woods", "mid-1840s",
        "Hannah Whitall Smith's secret is rest: a life that walks on in trust "
        "instead of striving. A sunlit road under tall trees, one figure going "
        "quietly along it. Replaces a stock photograph of figures leaping on "
        "a beach at sunset. Inset: the Met's scan keeps a strip of frame.",
        inset=0.03,
    ),
    # The Ochorus Ministries house series, whose grounds were crops of stock
    # photographs (hands on a Bible, men and women at prayer, silhouettes at
    # sunset). Founder yes, 2026-11-29 (cover idea #26), as one set: so the
    # series still reads as a series, the five later volumes are 19th-century
    # American landscape, and the first a Dutch pastoral for its shepherds.
    # Each English edition already wore its ground with live type
    # (ENGLISH_ON_GROUND); the designed files stay frozen, unworn.
    "men-who-tended-the-flock-2": Artwork(
        "cma", 142285, "Adriaen van de Velde", "Sleeping Shepherds", "1663",
        "Pastors and shepherds of the church: a flock at rest under a tree in "
        "the evening, and the shepherds who keep it resting with them. Replaces "
        "a stock photograph of two shepherds driving a flock at sunset.",
        focus=0.6,
    ),
    "men-and-women-who-gave-everything-2": Artwork(
        "cma", 118042, "Eugène Boudin", "The Dock of Deauville", "1891",
        "Missionaries, evangelists and Bible teachers who left home: tall ships "
        "at the dock under a wide sky, rigged and ready to sail. Replaces a "
        "stock photograph of hands on an open Bible.",
    ),
    "women-who-moved-heaven-2": Artwork(
        "aic", 97291, "Sanford Robinson Gifford", "Kauterskill Clove, Catskill Mountains", "1880",
        "Ten women of prayer: a deep mountain gorge filled with golden light, "
        "as if from a sun just out of sight. Replaces a stock photograph of "
        "women worshipping with hands raised.",
    ),
    "men-who-moved-heaven": Artwork(
        "cma", 143771, "Jasper F. Cropsey", "Mount Washington, New Hampshire", "1870",
        "Ten men of prayer: a mountain over still water in autumn, the kind of "
        "high place men have gone up to pray. Replaces a stock photograph of "
        "hands open over a Bible.",
    ),
    "men-of-prayer-2": Artwork(
        "cma", 148960, "Jasper F. Cropsey", "Trees and a Stream on a Hillside", "1853",
        "Fifteen voices on prayer: a hidden stream under tall trees, a quiet "
        "place apart. Replaces a stock photograph of two men praying over a "
        "Bible.",
    ),
    "rise-up-men-of-god-2": Artwork(
        "aic", 185185, "Thomas Doughty", "Coming Squall (Nahant Beach with a Summer Shower)", "1835",
        "A call to men to stand up: surf breaking on the beach and a small boat "
        "holding its course as the squall comes in. Replaces a stock photograph "
        "of four men with arms raised against a sunset. Inset: the scan keeps "
        "a strip of frame.",
        inset=0.03,
    ),
    "prayer-the-pulse-of-life": Artwork(
        "met", 11113, "Winslow Homer", "Cannon Rock", "1895",
        "Water that does not stop moving, painted from a stretch of Maine coast "
        "Homer went back to for years. A pulse is a beat that keeps on whether "
        "or not anyone is attending to it, which is this book’s argument about "
        "prayer — day by day, year by year. The opposite number of the still "
        "water on `waiting-on-god`: the same sea, and the whole difference is "
        "whether it is moving.",
    ),
}


def credit(slug: str) -> str | None:
    """One-line attribution for a curated cover, or None if it has no art.

    Lenient about an unknown ``source`` rather than raising, because this runs
    on the REQUEST path — the book detail serializer is its only caller — and a
    manifest typo should cost a credit line, not turn a public book page into a
    500. `test_every_entry_records_its_provenance_and_reason` is what actually
    stops such an entry, before it is ever deployed; this is the floor under it.

    BOTH curated tiers are credited. A painting used as a ground is the same
    museum object under the same licence, shown to the same reader — a credit
    line that skipped it would drop the attribution for exactly the editions
    that are showing the painting.

    That this returns a credit for the ENGLISH edition of a ``CURATED_GROUND``
    work too, which wears its hand-made cover rather than the painting, is
    already handled where it matters: the serializer asks only for editions
    whose ``cover_url`` is under ``/covers/art/``. Keying on the cover an
    edition actually wears rather than on the manifest is its rule, not a
    special case for this tier.
    """
    a = CURATED.get(slug) or CURATED_GROUND.get(slug)
    source = SOURCES.get(a.source) if a else None
    if not a or source is None:
        return None
    return f"{a.artist}, “{a.title}” ({a.year}). {source.institution}."


# ── Original grounds ────────────────────────────────────────────────────────
# The FOURTH shared-ground tier, and the only one whose picture is ours.
#
# The three tables above all resolve to a picture SOMEONE ELSE made and a
# recipe that can draw the file again: `CURATED` and `CURATED_GROUND` re-fetch a
# museum object and re-verify its licence, `DERIVED_GROUND` re-crops a designed
# cover and digests what it cut. An Ochorus Original — the `Brave for God`
# series, and the imprint's own titles after it — has no museum object to fetch
# and no designed cover to crop: its ground is an illustration drawn FOR the
# book (`scripts` render a wordless 600x800 scene). So there is no recipe to
# re-run, and nothing above can redraw the file.
#
# That is exactly the shape of a DESIGNED cover — a hand-made raster no tool may
# rewrite — except wordless, so `BookCover` still sets each language's title
# over it. `designed_covers.DESIGNED` cannot hold it (that registry is scoped to
# WORDED rasters a row wears as its cover, and `covers/art/` is deliberately
# outside it, trusting the other tiers to be re-drawable). So an Original ground
# is frozen HERE instead, by the same means: the committed file's SHA-256, held
# up by a gate that re-reads it. Replacing one on purpose is a two-line diff —
# new file, new digest — as it is for a designed cover.
#
# WHY A TABLE, NOT `CURATED` WITH A "local" SOURCE. `CURATED`'s whole invariant
# is that every row is verifiable museum art under a licence `credit()` can
# quote; a row we drew has no such receipt, and putting it there would make the
# one table whose job is provenance lie about a picture with none. `credit()`
# returns None for these — an Original wears no external attribution — which is
# why it is not consulted above.
#
# LIKE `CURATED` and unlike the two designed-cover tiers, `keeps_english_designed`
# is FALSE here: an Original has no English designed cover to keep, so every
# language — English included — wears the illustration.


class Original(NamedTuple):
    """An illustration drawn for one work, frozen by the bytes we committed."""

    #: SHA-256 of the committed `covers/art/<slug>.jpg`. Nothing may redraw it,
    #: so `test_original_grounds_are_frozen` re-reads the file and compares.
    sha256: str
    #: Why this scene, for the reader of this file — the receipt an Original has
    #: in place of a museum credit.
    why: str


# slug -> the ground we drew. Slugs match Book.slug (shared across languages).
ORIGINAL_GROUND: dict[str, Original] = {
    # A Lamp For The Road: Forty Passages Every Christian Should Know (Ochorus
    # Original, 2026-12-22): a traveller's lamp on a road at night.
    # Generator: scripts/original_grounds/a_lamp_for_the_road.py.
    "a-lamp-for-the-road": Original(
        "a70ff3ec878a2e5c1392855e657273c67609be3ee7bab3c2cb3900cf462bc020",
        "Psalm 119:105, 'Your word is a lamp to guide my feet and a light for the "
        "road I travel': a robed traveller with a staff on a road winding into dark "
        "hills under the stars, a small oil lamp held low lighting only the next few "
        "steps. No likeness.",
    ),
    # After His Heart: Spiritual Leadership in the Way of Jesus (Ochorus
    # Original, 2026-11-20): a shepherd leading his flock over a ridge at dusk.
    # Generator: scripts/original_grounds/after_his_heart.py.
    "after-his-heart": Original(
        "fd02d26eb27b2c2bd7b6a436eb9d1b8b8490217f0416dd28c21f44c7d3d430e6",
        "Jeremiah 3:15, 'shepherds who are after my own heart', and John 10:4, 'he "
        "walks on ahead, and the sheep follow him': dusk over low hills, the last light behind the far "
        "ridge, and a robed shepherd with a crook walking ahead of his flock along "
        "the near ridge. No likeness.",
    ),
    # Not One Failed (Ochorus Originals series on the promises of God,
    # 2026-12-14): the children's edition of Book 3, in the Young Readers
    # storybook style. Generator: scripts/original_grounds/not_one_failed.py.
    # The three main books moved to DESIGNED travel-poster covers with their
    # words drawn in (founder's pick, 2026-12-14;
    # frontend/scripts/not-one-failed-covers.mjs), so they wear no ground here.
    "hide-it-post-it-say-it-children": Original(
        "d90fa0e7346c5063a56c507a2b5752d8de57f0377b1f0f1dec7a64ffc7182deb",
        "Young Readers 'Storybook': a child with a lantern on the path to the "
        "lit house of Book 3's cover, a big moon low behind the hill.",
    ),
    # Coram Deo (Ochorus Original): a doorway of light standing alone under a
    # night sky, one figure on the path toward it. Chosen by the founder
    # 2026-11-16 from twenty open-door variations, replacing Gifford's Haverstraw
    # Bay. Generator: scripts/original_grounds/coram_deo.py.
    "coram-deo": Original(
        "1f0b79bdf743843ba26e98800d0960866071f9de12d0ae869ebb6a7b329da6f8",
        "Revelation 3:20 and the book's title, 'before the face of God': a lit "
        "doorway standing on its own under a starry night, not set in any building, "
        "and a small figure on the path that bends toward it. No likeness.",
    ),
    "the-prayers-jesus-learned": Original(
        "6e3d4ee0c352435e30f9a937a45ae70bb59540b47ea028afae3e7ea9ed6f863d",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "jesus-teacher-of-prayer": Original(
        "1ed7c14881c592a546274374de7b6ad6cc7d7aecfe14c945be3be42f1e6f1f01",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "devoted-to-prayer": Original(
        "5dad67dc18ec32d8d8b895cb56fc7d9696636a37a1b8043decf29abdc861e250",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "faithful-unto-death": Original(
        "039b053f1fbb337e9abe11f9523486365fced4b92c8be63f23e9ff01a556b2b3",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "seven-times-a-day": Original(
        "957209ee80d23846b55c869fb9cc304df3f0e61dd0d1b6c9493a981b94a60c44",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "a-mighty-fortress": Original(
        "2d673440784e8caf5928374827a9519fa8347dd38212e24ca96d31086a91f165",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "the-fire-on-the-altar": Original(
        "7f04abf146a8bfb795e3e4d5c5dd4227f23931f0c287919c22d1b6cc7f8277a2",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "open-your-mouth-wide": Original(
        "c56db9288c177be94b0a671b5cd2b8be5c523b7a6edf1291dc277173fd51dd6c",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "revival-fires": Original(
        "7fac03563f09bd07a63acdfd69906f6d6da5112e84f7fb7cf22458bfe93aa6c4",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "every-tribe-and-tongue": Original(
        "62df467086abe79aa2ba4a0e23efde9b99f21d250491a7f8549e09620373131c",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "golden-bowls": Original(
        "212846c11841379101f884fc6c527952d582abd3ec824bcff45c44cb6f6c8882",
        "A Cloud of Praying Witnesses (2026-12-07): a spine and ribbon on a cream page.",
    ),
    "the-hill-of-cinders": Original(
        "b66f04b46330fce07628e5fb37ade310bb5d4cf85b0647a5fc67ae3b2006984c",
        "A painted fantasy-novel cover: the dark before morning, one dim "
        "lamp climbing a hill of embers.",
    ),
    "the-midsummer-flame": Original(
        "c3074c10cda734d29f5f2ee5628982ce9d4a1ba7fcd331a92dccbcca1469f44e",
        "A painted fantasy-novel cover: a flame resting on every hill at "
        "midsummer dusk, a child with a lantern.",
    ),
    "morning-comes": Original(
        "6674456d756859ba6d3fa249225d3662533e819b03a48801b17cb30b00722dd1",
        "A painted fantasy-novel cover in daylight: the sun golden again "
        "over the Bright Mountain, a boat on the bright water.",
    ),
    "the-glowstone-bargain": Original(
        "034ac60c29b20465a574708a99ca1625e75c22642c6787acc52dcf8930384b0b",
        "A painted fantasy-novel cover: Vaelport harbour lit by cold "
        "glowstones, one small gold lantern on the quay.",
    ),
    "the-black-stair": Original(
        "12a4a6af657e52afd2d5606b94f4c9bad6923b5dbe45abb7d7acbfcb225022f2",
        "A painted fantasy-novel cover: a child carrying one gold light up "
        "the black stair under a pale moon.",
    ),
    # The Lamplighters of Gloamhaven (2026-12): the series art direction the founder picked from
    # mockups. Wordless; the type is placed for it by its layout in
    # cover-type.css. Generator: scripts/original_grounds/series_covers/.
    "fire-against-the-dark": Original(
        "8bf075bb1142534e1d1bac6f3081ac4bca9cbdd378ce0f30196e7d28b9f2277e",
        "A painted fantasy-novel cover: Emberwick at night, a child "
        "lighting the street lamp, its glow lighting the fog.",
    ),
    # Brave for God (2026-12): the series art direction the founder picked from
    # mockups. Wordless; the type is placed for it by its layout in
    # cover-type.css. Generator: scripts/original_grounds/series_covers/.
    "brave-for-god": Original(
        "718044769ee5b9c7d0ea777e2a5127e28318f966135eb34e69919906e20a161c",
        "A 1930s travel poster: a steamer heading out under a sunburst, the "
        "voyage out.",
    ),
    "brave-for-god-2": Original(
        "e74f6d22488c3b51c31376bb61587128c198284bb8c48154c10c019ce46298a6",
        "A 1930s travel poster: a traveller with a staff crossing the "
        "African plain toward a snow-capped mountain.",
    ),
    "brave-for-god-3": Original(
        "139773952c03c94980e62df005b6a3f11591476234309ea489fd29efe8fa8f97",
        "A 1930s travel poster: a junk on an Asian river below blue "
        "mountains and a pagoda.",
    ),
    "brave-for-god-4": Original(
        "7c0f4fde14b0899d4d50bdafc50d6cdfd8bbf10d61a6a5f03e6718832bb4a383",
        "A 1930s travel poster: a canoe off a volcanic island in the South "
        "Seas, palms leaning over the sand.",
    ),
    "growing-in-wisdom": Original(
        "fe3a7ee388b67085b7aaceab5be296a9a50e20502cb234e5c8f6fc590f34c3b6",
        "The Teens 'Editorial' system: a lone figure crests a dark ridge toward "
        "a single dawn breaking over distant mountains, under a starfield — the "
        "pursuit of wisdom. Deep night-blue with one warm light; the drama is in "
        "the sky so the figure stays clear of the title.",
    ),
    # Rooted 1–6 (ages 9–12). Loose watercolour on textured paper with a deckled
    # edge: one tree that visibly grows book by book, each volume in its own
    # landscape and palette under a shared painted frame. The founder chose this
    # over nine other concepts (2026-09-28), replacing the first set, a cutaway of
    # tree, soil and underground stream (#4295).
    "rooted-1": Original(
        "0437dcb2576dddecfaedb8aeee1b063675a3e2e25a202065d526f50a3f18fa22",
        "Planted: a two-leaf seedling breaking from its seed in a dawn meadow.",
    ),
    "rooted-2": Original(
        "b198da8e4cc6023ec769ae2cb391594423e0eba3128124e1b70c94dac331e1a1",
        "Following Jesus: a young tree beside a path winding into the hills.",
    ),
    "rooted-3": Original(
        "89d001022985690f7ff356ace361c28edb7f950dda84ffde5679eb64381ea442",
        "Growing Fruit: the tree's first fruit at an orchard's edge.",
    ),
    "rooted-4": Original(
        "6c8c74a011051ddc5ee068ef629266b8728e68868fcdf6106845331ba8555fd3",
        "Strong in the Storm: the tree holding in wind and rain, the grass bent.",
    ),
    "rooted-5": Original(
        "17dd6c9e11b7cf291eb09ed8a559c8c16fe3b4c10cc8076ac964807eeb12b94d",
        "Branching Out: a wide crown over a river valley, birds in the air.",
    ),
    "rooted-6": Original(
        "0571cd2ba638736649c0165c308d3a13a6b80523aeb8a5110d762222df6599a2",
        "Bearing Fruit: a laden tree over a harvest field, windfalls at its foot.",
    ),
    # The two East African Revival Originals share one frame: the hills of
    # Buganda at night under a faint Milky Way, lit by fire. One fire becomes
    # many — the revival spreading hill to hill, and the fellowship meetings
    # gathered around the fire.
    "a-hidden-fire": Original(
        "2da88d638edf683963f7b67daa79e986094164d379ab1476f8ee2cdea8bcbdc8",
        "A single fire on a dark hillside, one figure seated beside it, sparks "
        "rising: the hidden fire before it spread.",
    ),
    "tukutendereza": Original(
        "7adbe65452786313e86f48c6fd676d8b3ef232882d9ffa9c56070bd97671f6f1",
        "Fires on hill after hill into the distance, a circle gathered at the "
        "nearest, the first dawn on the rim — the revival's fellowship spreading.",
    ),
    # Sons of the King 1–3 and Daughters of the King 1–3: sibling series in
    # dark ink (`covers.INK_DARK`). Loose watercolour plants frame a pale cream
    # page, kept to the side margins so the words sit on paper (the founder chose
    # this from ten concepts, 2026-09-30, replacing night-sky silhouettes that
    # read too dark). Daughters take warm plants, Sons cool ones, one per volume.
    "sons-of-the-king-1": Original(
        "41cd07c644ab65d224aca74f36037718e60909e05ddcc83d3a82ddddfcd6e64d",
        "Strong: slate-blue pine with cones framing a cream page.",
    ),
    "sons-of-the-king-2": Original(
        "b6839633ad5576b225264c00bb04fcc208c9328511a0e0577a1675b47611890c",
        "Faithful: deep-teal cedar sprays (Psalm 92:12) framing a cream page.",
    ),
    "sons-of-the-king-3": Original(
        "b5cb90e5b414d3460604e7c9396b94931726c8fedba0c8be9a2b7fb16b8c5ff3",
        "Growing Up: sage ferns with unfurling fiddleheads.",
    ),
    "daughters-of-the-king-1": Original(
        "dfbc04c44e0ee7fe3c1997f37735ad0ffb0303b40ca2c24146a415ae93f3dd80",
        "Beloved: pink watercolour lilies framing a cream page.",
    ),
    "daughters-of-the-king-2": Original(
        "70338ad2830db824e6b62e59176ce4ce99599945689c9b8ab521ed756bc3316b",
        "Brave: oak with acorns and fruiting olive sprigs framing a cream page.",
    ),
    "daughters-of-the-king-3": Original(
        "6d744ac8bc5a63b942d6f03bc1dcafa37a64c0dd146d3046631dad2cf8cc1592",
        "Growing Up: a morning-glory vine climbing the page, buds at its tip.",
    ),
    # The Key Teachings companions (Simpson, Edwards, Baxter, Nee, …). One frame for
    # the series: each man's desk, painted close and warm by the light of his own
    # era, on one shared table against a wall in the book's colour. Chosen
    # 2026-09-29 from sixteen mockups ("the study", warm and close), replacing
    # the gilt-tree SVGs that were the series' first covers.
    "key-teachings-of-a-b-simpson": Original(
        "de5850753d4104a5274562c9978df590299ef3d8f701ccdfe8713be632233638",
        "A brass oil lamp, an open hymnal on a book-rest, steel spectacles: the "
        "hymn-writer of the Christian and Missionary Alliance.",
    ),
    "key-teachings-of-jonathan-edwards": Original(
        "94c5325bac2b02e8b8f9ff6c4880f9c8db96d8d3caf4633dceddf687fd99187e",
        "A candle in a brass chamberstick, a quill and inkwell, sewn sermon "
        "booklets on a calf volume: the Northampton preacher's desk.",
    ),
    "key-teachings-of-richard-baxter": Original(
        "15a71d6d8cd90dcf95de4c1b641a614319c0694ced8816977bc29fc971e45d11",
        "A tallow candle, an hourglass, a heavy calf book and a goose quill: "
        "the Kidderminster pastor's seventeenth century.",
    ),
    "key-teachings-of-watchman-nee": Original(
        "c172ac7988c4ab041ea0008a6edc8669f37d3976f8df7bd27d9a73affd954ea9",
        "A green-shaded desk lamp, a blue-and-white teacup, a black Bible and a "
        "fountain pen on a notebook: a twentieth-century Chinese study.",
    ),
    # Five more (2026-09-29), painted by the same renderer and light.
    "key-teachings-of-charles-h-spurgeon": Original(
        "ca1653b4fcedca27f0695e5bab27f3a3654cd8a83216d532303dfe8ecff4e2a0",
        "A brass parlour lamp under an opal globe, a thick black Bible, folded "
        "sermon notes and pince-nez: the Victorian preacher's desk.",
    ),
    "key-teachings-of-andrew-murray": Original(
        "ec2cd771a3430ce5f6453a52b0a832c9bf0970d2f0be2222350bb3207414a7ef",
        "A tin hurricane lantern, a worn brown Bible and a chipped enamel "
        "coffee mug: the South African pastor on the road.",
    ),
    "key-teachings-of-hannah-whitall-smith": Original(
        "0a299d3bcebd317610ad3d7de26fa5bb829879978d24cfb0b8caa9898415c54f",
        "A milk-glass oil lamp, an embroidery hoop, a grey cloth book with a "
        "thimble, a plain white cup and saucer: a Quaker woman's table.",
    ),
    "key-teachings-of-catherine-booth": Original(
        "99d4c0dcab78da89ffbdddf65e38bdbbff00490afe570278f76610e84555f0b2",
        "A brass lamp with a glass font, a Bible under a crimson hymn book, "
        "handwritten pages and a dip pen: the Army mother's desk.",
    ),
    "key-teachings-of-augustine-of-hippo": Original(
        "c55f903d40fec3a8d27bec4ae7086201bf84c73ddc88a862dd7b3f08c169505d",
        "A terracotta lamp on a bronze stand, papyrus scrolls, a wax tablet "
        "and stylus, a clay cup: a bishop's table in Roman Africa.",
    ),
    "key-teachings-of-amanda-berry-smith": Original(
        "79598d3106675be9f655e1282909d8c7ef6432952eb1521d6ac1809ab5610fd2",
        "A plain tin oil lamp, a worn Bible on a japanned travel trunk and a "
        "cast-iron sad iron: the washerwoman evangelist who crossed three "
        "continents.",
    ),
    "key-teachings-of-hudson-taylor": Original(
        "c86a2f01873b90093fbaae9571a7ca7e3ae34545293f14b25c8637844618da23",
        "A red paper lantern, blue thread-bound volumes, a celadon rice bowl "
        "with chopsticks, an inkstone and brush: the China Inland Mission.",
    ),
    "key-teachings-of-athanasius-of-alexandria": Original(
        "6cf846ed7d86770123daf3fe16b5e190a093c44e1eb611ecc60088a9bfa568ac",
        "A bronze lamp on a low stand, a codex in boards with brass clasps, a "
        "reed pen in a black inkpot: the bishop of Alexandria.",
    ),
    "key-teachings-of-julia-foote": Original(
        "f662f89b034b48595a2d7854e650d1d8f64b187fc34f41f3518c1f65fa3d91d6",
        "A glass finger lamp, a small black Bible on a green hymnbook, a "
        "folded letter with a bonnet ribbon: the AME Zion evangelist.",
    ),
    "key-teachings-of-jeanne-guyon": Original(
        "99b75afc5624a0c487ec8709ae46678c663bdebdd56a5c872282ec8ecc99a746",
        "A silver candlestick, a red morocco prayer book, a folded letter "
        "under a red wax seal with a quill: seventeenth-century France.",
    ),
    "key-teachings-of-r-a-torrey": Original(
        "2142aec4cbdeb1d54341210e9bbcf98cd023e300f0444fc2857d26260198c03c",
        "A brass student lamp, a black Bible with ribbon markers and a "
        "fountain pen, a stack of ruled index cards: the Bible teacher's "
        "desk.",
    ),
    "key-teachings-of-dwight-l-moody": Original(
        "dcc2eb60a31c9b28b403c4af281ecfc9bfcc5143fd0c449737b1bb60f07faf91",
        "A pewter lamp with a glass font, a worn brown Bible and a small "
        "cloth Sankey hymnbook: the Northfield evangelist.",
    ),
    "key-teachings-of-john-bunyan": Original(
        "d913c4dc76a110d91100919982167f73d85154ad1f272f406196de7aa7df392e",
        "A candle in an iron socket, a leather Bible and a copper tinker's "
        "kettle: the tinker of Elstow.",
    ),
    "key-teachings-of-john-wesley": Original(
        "72b01daad903cfab069efc084e8372473e95d63e44796f7040ef35572e2ca274",
        "A brass candlestick, a pocket Bible on a leather saddlebag, a "
        "journal and quill: the itinerant's desk.",
    ),
    "key-teachings-of-charles-finney": Original(
        "858b22fc6ab5c9f3cde1a7f5dfcff4b2a65fc883554289d9d83f783f51c3b3cd",
        "A brass oil lamp, calf law books with a Bible on top, an inkpot and "
        "quill: the lawyer turned revivalist.",
    ),
    "key-teachings-of-john-owen": Original(
        "1b0c0ee5cf2123906b8176bbe53c013787f9ae934ba6827bc46bc37fcc6c0b4e",
        "A pewter candlestick, a great calf folio with clasps, sealing wax "
        "and a quill: the Puritan divine.",
    ),
    "key-teachings-of-e-m-bounds": Original(
        "65918f89135761820286e6387bae8585acdacca016c9fa6a945d7bb1d958533f",
        "A tin oil lamp in the cool before dawn, an open Bible and a gold "
        "pocket watch: the early hour of prayer.",
    ),
    "key-teachings-of-frederick-brotherton-meyer": Original(
        "c6ebc5669a4560afa3c3641e9643773d4ade7be07ff1d072708e6df36d51a6a6",
        "A brass lamp with a cranberry-glass font, a small devotional book "
        "with a letter, a gilt-rimmed cup: the Victorian pastor.",
    ),
    "key-teachings-of-george-whitefield": Original(
        "249909ebaea3a7c91a234acea5a33fca6739ae81a44cc178ea93cebbed350f87",
        "A brass candlestick, a leather travelling valise, a tied sermon "
        "manuscript and a quill: the field preacher.",
    ),
    "key-teachings-of-ignatius-of-antioch": Original(
        "508f76f1d92a0a2d2814b5d42e1a1604ae922800c6eb1d0540e2ebfdbe5bec18",
        "A bronze lamp hanging from a stand, papyrus letters under a seal, "
        "three iron chain links: the bishop on the road to Rome.",
    ),
    "key-teachings-of-john-calvin": Original(
        "b995d3b471c403ecce9c3f262bbafd6dee2f5f39f61e4786afd05a9ca950be8d",
        "A plain iron candlestick, a clasped Geneva book, a pewter inkstand "
        "and quill: the Reformer of Geneva.",
    ),
    "key-teachings-of-martin-luther": Original(
        "509efdc45554398a9fe30b50c69985aa40e2d9a4c5ac558d9d8f743885cc4529",
        "A tin chamberstick, a great Bible with brass bosses and a lute "
        "leaning on it: the Wittenberg Reformer.",
    ),
    "key-teachings-of-a-w-tozer": Original(
        "5ac9dffd163d449a07ddb4f80905649fac7a4adfd4392e05f475353e44213ed7",
        "A 1940s gooseneck lamp, an open old book of the mystics, a black "
        "Bible and a notebook: the Chicago pastor's study.",
    ),
    "key-teachings-of-martyn-lloyd-jones": Original(
        "2a1025900a2ddac96dec2c3281df0de2191edb09010ea78c65849e3e633cd325",
        "A cream anglepoise lamp, a black Bible, a coiled stethoscope and "
        "sermon notes: the doctor turned preacher.",
    ),
    "key-teachings-of-corrie-ten-boom": Original(
        "596ba9b9691089f22e56e04b56a9c9efe646405a1936da4fe0d03e8663bb0b18",
        "A watchmaker's lamp, a small Bible with a loupe, an open watch and "
        "an embroidered cloth: the Haarlem watch shop.",
    ),
    "key-teachings-of-derek-prince": Original(
        "c8cbfb5bab7b1588992525ee25a22bd4e2ceba6d23ebdaac66c7ba2b112515d6",
        "A drum-shade lamp, a Bible with a Greek New Testament, an olive-wood "
        "bowl of olives: the teacher in Jerusalem.",
    ),
    "key-teachings-of-dietrich-bonhoeffer": Original(
        "11423ee7f679323acf2d7c673e1ff5f9413e0df885834b6cf0774a22b1e34ecb",
        "A candle stub on an enamel dish, a thin grey book, handwritten "
        "letters and a pencil: letters from a cell.",
    ),
    "key-teachings-of-gareth-evans": Original(
        "bb28022b3975fb39a0704adce0b101a04bf596ee3d71266f5ea90eea578da47f",
        "A slim desk lamp, an open Bible, a blue ceramic mug and a notebook "
        "with a pen: a present-day study.",
    ),
    # Drawn 2026-10-04 by a stand-in SDF ray-marcher in the same frame (wall in
    # the book's colour, desk in lamplight), since the series' own renderer is
    # not in the repo. Nothing Narnian and no likeness: the don's desk only.
    "key-teachings-of-c-s-lewis": Original(
        "aa4d46315b0c6a682340cb7582980c59e02fc2c996cac38ce3b8849dff22017e",
        "A parchment-shaded brass lamp, three old calf and cloth volumes, an "
        "ink bottle with a dip pen and a cup of tea: the Oxford don who wrote "
        "everything by hand.",
    ),
    # Drawn 2026-10-05 by the same stand-in SDF ray-marcher as the Lewis volume
    # (the series' own renderer is not in the repo): the wall in the book's
    # Highland green, the desk in lamplight. No likeness, nothing of Lewis's.
    "key-teachings-of-george-macdonald": Original(
        "5703af8c08002646d680b6f07d0c6edb4da988d66f920fcb7b259238573bc20b",
        "A brass paraffin lamp with a glass chimney, three old volumes with a "
        "stoneware jug of heather, and sermon pages with a dip pen: the "
        "Aberdeenshire minister who preached his sermons on paper.",
    ),
    # Drawn 2026-10-05 by the same stand-in SDF ray-marcher, wall in the book's
    # claret, since the series' own renderer is not in the repo. No likeness:
    # the journalist's table only, every lit object kept clear of the mark.
    "key-teachings-of-g-k-chesterton": Original(
        "4f631aa3d024379b6645dc3cc83bd988271f426e78ae2ce89142350589e8a698",
        "A parchment-shaded brass lamp, the day's newspapers on a cloth "
        "volume under a wide-brimmed hat, galley proofs with a fountain pen, "
        "a glass of claret and a walking stick against the wall: the Fleet "
        "Street journalist who said grace before he dipped his pen.",
    ),
    # Drawn 2026-10-05 in the series' frame (wall in the book's colour, a desk
    # in lamplight) but as an inline SVG rendered in headless Chromium, since
    # neither the series' renderer nor a stand-in ray-marcher is in the repo.
    # No likeness: the desk of a missionary linguist turned writer.
    "key-teachings-of-elisabeth-elliot": Original(
        "627c767893456b2de21dabe19a2356a99d9dcc50c04952041b20b3679f312b3f",
        "A lit hurricane lantern, a black Bible under a small Greek New "
        "Testament, and a bundle of letters tied with string: the jungle "
        "station, the Greek scholar and the woman who answered her mail.",
    ),
    # Portraits of Courage, volume 7. The series wears museum paintings through
    # CURATED, but the session that wrote this life could reach no collection
    # host (Commons, Wikidata and the museum APIs were all blocked), so the
    # ground is our own: an inline SVG (gradients, fractal-noise cloud and
    # foliage, a mirrored sky for the river) rendered in headless Chromium at
    # 2x and downscaled. A placeholder in the series' register, not a likeness
    # and nothing Narnian; a public-domain Oxford view (Turner's or a Victorian
    # watercolour of Magdalen from the meadows) would be the natural level-up,
    # which is a two-line diff here plus a CURATED entry.
    "c-s-lewis-a-life": Original(
        "4d80afaaceebb5ae4bab8867a17a5ce700f592b3b430d527ce13ffc7716e1ae9",
        "Dusk over the Magdalen water meadow: a storm-dark sky, the college "
        "tower on the skyline and the Cherwell winding toward it, the walk "
        "where Lewis talked through the night of 19 September 1931.",
    ),
    # Portraits of Courage, volume 8. Drawn like volume 7's, and for the same
    # reason (no collection host reachable from the session): an inline SVG of
    # gradients, fractal-noise cloud and displaced foliage, rendered in headless
    # Chromium at 2x and downscaled. A forest river at first light with a dugout
    # drawn up on a sandbar: it evokes the Curaray and the Waorani country she
    # went into in 1958, without staging the killings of 1956 or any likeness.
    # A public-domain Ecuador by Frederic Church (The Andes of Ecuador, or
    # Cotopaxi) would be the natural level-up: a two-line diff plus a CURATED row.
    "elisabeth-elliot-a-life": Original(
        "de5d3dfe6e2c18bc5bffb3304534f7090166c863b02b4d999aaae5dd10004f7c",
        "First light over a forest river, a dugout canoe drawn up on a "
        "sandbar: the Curaray country where her husband died and where she "
        "went to live among the people who had killed him.",
    ),
    # Portraits of Courage, volumes 9-11. Drawn like volumes 7-8, and for the
    # same reason (no collection host reachable from the session): an inline SVG
    # of gradients, fractal-noise cloud and displaced foliage, rendered in
    # headless Chromium at 2x and downscaled. Places, not likenesses, and no
    # suffering staged. A public-domain Daniell of the Tinnevelly hills, a
    # Thomas Baines of the Victoria Falls, or a Congo forest would each be the
    # natural level-up: a two-line diff here plus a CURATED row.
    "amy-carmichael-a-life": Original(
        "98e21c90ef77328704d76c44f8559536e6e2786b083985211623630fe2dcbc19",
        "Evening at Dohnavur: palmyra palms on red earth under the blue "
        "Western Ghats, a path leading to a low white-walled compound, the "
        "home she made for the children of the Tinnevelly temples.",
    ),
    "david-livingstone-a-life": Original(
        "c3b222c0f9a19760ee1f03cd73f2d90c4f624ed36b1e14772fcc10f2d5c22b6a",
        "Dawn at the Victoria Falls: the spray-cloud the Makololo called "
        "Mosi-oa-Tunya, the smoke that thunders, rising out of the gorge he "
        "reached in November 1855, rain forest on the near rim.",
    ),
    "c-t-studd-a-life": Original(
        "fc02259dfb94c57f167aea34e6626dc4fb3f8e5ad2a674ed7975bcdfd51584aa",
        "A red-earth path into tall rain forest at Ibambi, light coming "
        "through the canopy onto a small thatched chapel: the Heart of "
        "Africa Mission he gave his last eighteen years to.",
    ),
    "amy-carmichael-a-life-teens": Original(
        "5e75a2ffb4068d3d2d50e40dbe9c5262c33726761c67b859c175424684f9c926",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "david-livingstone-a-life-teens": Original(
        "608a420815a085e819951c2d87d25e3acc2ea020be9022cc19dea621ade476ca",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "c-t-studd-a-life-teens": Original(
        "86abb772e9049abe4f387fcfb2674d6ba4e0b75b4c4e5902b30c4e96ef3cbf83",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    # Portraits of Courage for children, volumes 9-11: one warm poster scene
    # from the story, Brave for God's family, every figure a small silhouette.
    "amy-carmichael-a-life-children": Original(
        "671c2ffd4caac592d0410ea672e8190184f92b21607d395bd5c17e0159a82f54",
        "A woman in a sari under a great tree at Dohnavur at sunset, a "
        "child holding her hand and others sitting near, palms on the left.",
    ),
    "david-livingstone-a-life-children": Original(
        "32d36b2e6c04d05726996cb5c49451c513965312777ca1d2f7be4e135d03e843",
        "A canoe on a wide river at dawn, the spray of a great waterfall far "
        "off, a walker and his friends on the bank under an acacia.",
    ),
    "c-t-studd-a-life-children": Original(
        "6df2f0a11f707a316d924b87034ebf8f9e15be34dc25130791f7d23fa0e01bd9",
        "A jungle path to a little thatched church at sundown, a cricket bat "
        "propped by the door.",
    ),
    # The young-reader shelf (2026-10-08), chosen by the founder from twenty
    # concepts in three families. Children: one warm poster scene from the
    # story, Brave for God's family. Teens and retold classics: one symbolic
    # object on a saturated field with a halftone grain. Originals: a series
    # mark. Drawn as inline SVG, rendered in headless Chromium at 2x and
    # downscaled; every subject sits below the title band and clear of the mark.
    "mary-slessor-a-life-children": Original(
        "c64a5bc9109370591e05041d5c3956a8850d40d12843f51596b161767cba164d",
        "A red-haired woman upright in a dugout canoe at sundown on the Cross "
        "River, palms black against an orange sky.",
    ),
    "corrie-ten-boom-a-life-children": Original(
        "caeed354107eab025f230f8ab8d3a0dac761ae3aad2b2e62c7e1fe95d4978cff",
        "The narrow stepped-gable house on the Barteljorisstraat at night, its "
        "clock sign out front and one window lit at the top, where the hiding "
        "place was.",
    ),
    "c-s-lewis-a-life-children": Original(
        "ac4a8f83a0becab1f91274d1a539d143c5100bdc672f7178b2a07d8e42a20767",
        "The little end room at Little Lea: a round attic window full of "
        "Belfast rain, a candle and a stack of books, a boy reading on the "
        "floor.",
    ),
    "elisabeth-elliot-a-life-children": Original(
        "09fe1e73813f72ccba707e378554ea8bc5b4f067972edd362d23935105ebecfa",
        "A small yellow plane over green jungle hills and a winding river at "
        "first light: hopeful, with nothing of 1956 staged.",
    ),
    "john-hyde-a-life-children": Original(
        "f66b05386b0052941fceb65215fbd8fd4b8ef5acfdef0541485f9c29dff949f0",
        "A Punjabi village under a sky full of stars, every window dark but "
        "one, where a man kneels by a lamp: the man who never sleeps.",
    ),
    "pandita-ramabai-a-life-children": Original(
        "7498a6e871c4950ad2cd9931eb12b69b7b6d113e35537b47bb28bcdcc1366f4a",
        "Layered hills at dawn, two tiny figures carrying a cane box on a pole "
        "down a zigzag path: the book's opening image.",
    ),
    "samuel-ajayi-crowther-a-life-children": Original(
        "bb59168e2859cc752753fb76c64f963b4a365cfc5b553de884919203d46b3a85",
        "A sailing ship heading into a golden dawn with a boy at the bow: the "
        "ship that freed Ajayi in 1822.",
    ),
    "talks-to-the-farmer-children": Original(
        "f25ab4e8c971fac995b0b6efe58140994b11c94f9224cd9c4e6cb55f8fa14f13",
        "Young Readers 'Storybook': a child sowing seed across a ploughed field "
        "at dawn (\"The Sower\", \"The Grain That Grows\" in the children's "
        "retelling), low in the frame under a deep sky. Until 2026-10-30 this "
        "edition wore the same photograph as the teens', and the two could not "
        "be told apart. Drawn by "
        "scripts/original_grounds/talks_to_the_farmer_children.py.",
    ),
    "the-practice-of-the-presence-of-god-children": Original(
        "c6fe226bfbb1791ceab0ff3b24edf9fed555fc2393c807ba7d945d1dbba85af8",
        "A monastery kitchen, light through an arched window, a little cake "
        "flipping over the frying pan: turned for the love of God.",
    ),
    "corrie-ten-boom-a-life-teens": Original(
        "0657ff7b8db53ee052e3529fc6c991b118f7809b14e06db4ad53961de72be5f1",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "elisabeth-elliot-a-life-teens": Original(
        "949bbf37129b12d7e6bafdaed562fb99151f88b66ea257287339b19a985478b2",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "watchman-nee-a-life-teens": Original(
        "5009a1155b1a19750326215064f5148b706232d250ea2fe5fcf03da44f979b03",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "john-hyde-a-life-teens": Original(
        "bb365b5d4b1022618646750b3909db4dc28a6af672656147a454338c5e7d3c5d",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "mary-slessor-a-life-teens": Original(
        "d80f15bc2adfe6dea701e481d1abc856e31f766964ecd496aae50903a984cde1",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "samuel-ajayi-crowther-a-life-teens": Original(
        "7881d059ef1afca9cbff3d5c2ae95bc46d9281cb322963d26e8edbfb91f909b2",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "pandita-ramabai-a-life-teens": Original(
        "cbf94e17232181d9cb6aa04d0c736638fbf7334b1d7ff8d734cd568082281ba1",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "hide-it-post-it-say-it-teens": Original(
        "6b66aa526d146575b033790e81f2ec8df203238050447e744b03286086cd882f",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "c-s-lewis-a-life-teens": Original(
        "a9c033bd2394b4eb4f140a28fded65d95013ff1b3040d893a1cd6ff900936514",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "grace-abounding-teens": Original(
        "7e242a5d053fd44548a6a79840c862bbcd7f7366a46ec4e60eb2bd8f7e815810",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "confessions-teens": Original(
        "f60f5267d0ff62729ed6bbff29058e13a3fb483ca2ac82f503381d1579f8630d",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "all-of-grace-teens": Original(
        "49ef776cce72eee38524b15971bb3b86eab5bbf367bd48fe9c0fba7384607ea4",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "real-questions-1": Original(
        "5ae41d9d3897c1c341f64771dd6dc3ed80f945f077f35807fd50ab0375df3baa",
        "Real Questions (2026-12): a ruled notebook page, tape and pen doodles.",
    ),
    # Anchored (2026-12): the series art direction the founder picked from
    # mockups. Wordless; the type is placed for it by its layout in
    # cover-type.css. Generator: scripts/original_grounds/series_covers/.
    "anchored-1": Original(
        "f0d468ae1b2919f66117b9f081fe4046b7b27b959a2740738e87015a8ae507eb",
        "A two-ink risograph print, pink and teal on cream: an anchor "
        "misregistered over a halftone sun and a striped sea.",
    ),
    "anchored-2": Original(
        "96869553420492b23e13bd8a0045b335d061646837a19b5d34b0e50b5c59febb",
        "The same risograph anchor in orange and blue: faith carried into "
        "real life.",
    ),
    # They Were Young (2026-12): the series art direction the founder picked from
    # mockups. Wordless; the type is placed for it by its layout in
    # cover-type.css. Generator: scripts/original_grounds/series_covers/.
    "they-were-young-1": Original(
        "351dcca475f775549708d9b5f66e846759648f2775638833d0873517e596bac4",
        "A linocut in black and red: a young figure called at sunrise, rays "
        "carved behind him.",
    ),
    "they-were-young-2": Original(
        "f9bcc5dcc8558ef3840f34134dd4d524fae4a16254c4d19ee39d7360ead446cf",
        "A linocut in black and blue: a young figure tested on a rock in a "
        "storm, lightning overhead.",
    ),
    # The adult classics the museum sources could not reach from the session
    # (2026-10-09): painterly nocturnes and dawns, one true image from each
    # book, fractal-noise sky and displaced ridges in inline SVG, rendered like
    # the sets above. A CURATED painting for any of these is a two-line diff
    # (the Chesterton and MacDonald six moved to CURATED, Batch 32, 2026-11-01).
    "st-francis-of-assisi": Original(
        "020e6196d8c00277370e45a62cc0f2230d52773e58142516b6670d3e2a9911bb",
        "Assisi on its Umbrian hillside at dusk, the basilica and bell tower "
        "above the olive trees, birds wheeling over the slope.",
    ),
    "at-the-back-of-the-north-wind": Original(
        "af68a7cae6060b62f3b9e4967c068335e9690fc8da50c33518d6abd1dbb0ef2e",
        "Wind streaming across a starry sky over London roofs, a lit hayloft "
        "window in the coachman's mews where Diamond slept.",
    ),
    "the-princess-and-the-goblin": Original(
        "d90798fbdfb7d71188497468aa29a89a77be3740c9e6e2d47ee4295c63268d7d",
        "Irene's great house on the mountainside under the moon, the "
        "grandmother's lamp in the topmost tower window, the goblin mountain "
        "dark below.",
    ),
    "paradise-lost": Original(
        "6e43910a8d81748b8c588b9f26049a7c283921ee47329be52c91a5795baef0db",
        "The world was all before them: two small figures walking from Eden's "
        "gate, the flaming sword behind them and the wide world opening ahead.",
    ),
    "revelations-of-divine-love": Original(
        "c1549ce32cbf18570cd2c58c9bc824fda8e5733a7ff68e2a7c1d819fb866ca55",
        "A hazelnut on the sill of the anchoress's window, the Norwich spire in "
        "the dawn beyond: a little thing, the quantity of an hazel-nut.",
    ),
    "the-practice-of-the-presence-of-god": Original(
        "d8e4fb883ec0ac1671bdb54f437ccdbcd228eed00b2bdb9ab516f471fb9384d1",
        "A bare tree in winter snow at first light: the sight that turned "
        "Brother Lawrence to God at eighteen, knowing the leaves and fruit "
        "would come.",
    ),
    "absolute-surrender-teens": Original(
        "910f6be7a5ea1b4ecc7a1c3d4782a2c8064404c729dc4594fef25078aed892a4",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "foxes-book-of-martyrs-teens": Original(
        "7013edfc17c77c1a57c0935f3494f3825f428a79f2016fd8dbb164f94abb958b",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "how-to-succeed-in-the-christian-life-teens": Original(
        "73298d0d7b5c119a545e5f8b66f6d520fe6026a32bfa4df2f1efe9086e9031e6",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "life-and-diary-of-david-brainerd-teens": Original(
        "3e18265aef1a6a00b7c280b8b080d222d4209ef3c4f86bdf78d35694f181a37b",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "life-of-antony-teens": Original(
        "117e38dee186df3730b4639f23fe1fdf8659d7e04e1b9678efc7f2fe0cde2770",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "mortification-of-sin-teens": Original(
        "008db31bd9465d6476f2abaaa8d659a49ce45e58d067c171c5bb50e708148659",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "orthodoxy-teens": Original(
        "689ec3e1086ec7d5e7db5d0d67ea4c10456ee22d5dabd5ae822995061a5c7f4d",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "pensees-teens": Original(
        "ca59c3f8b3911d89b232a1ca4d940ed05f43056f5b05355d3a56632048a5ff2e",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "the-bruised-reed-teens": Original(
        "f07143056a790920afedac4c7276d4ca2e030cb743b87481f4b80380ed0f1a22",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "the-imitation-of-christ-teens": Original(
        "8ccaec18305cd42f247dd5b72bee37cff5628cf9c6c80131c6ac614d62fddcff",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "the-practice-of-the-presence-of-god-teens": Original(
        "bd84f37651d17e89b74b1ae03c1b2b8f0d652552eb762990048af0af18934335",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "the-pursuit-of-god-teens": Original(
        "fe10995284a9495385ace6b963ad16c8e2c6ef81f122bb370c12cbaab90cfa6b",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "the-secret-of-guidance-teens": Original(
        "bd59c47889e78db1ff6ed8b31d48ef10879e465a7336563336ec256534066703",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "the-way-to-god-teens": Original(
        "10b643f50e18d4022a1eea602e63bcd10a93da02718c97147cac03b7e8c52c30",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "real-questions-2": Original(
        "169498229eecefabbeb3adfb4aaa324a3363586a6e533a5fc12c75f2e07d6119",
        "Real Questions (2026-12): a ruled notebook page, tape and pen doodles.",
    ),
    "real-questions-3": Original(
        "afc48f15d5fe168ae9644c4f62fa0d6d6b56d1b5795fe5f347639a7647032e6a",
        "Real Questions (2026-12): a ruled notebook page, tape and pen doodles.",
    ),
    "they-were-young-3": Original(
        "6618cfa92f7ac0538b7c38a1df51efe4b2938be7e905c16020b77ca25cebb629",
        "A linocut in black and violet: a young figure asking questions "
        "under the moon and stars.",
    ),
    "they-were-young-4": Original(
        "22ecfdbe6d1835017ed9526cd7820d43279e8e04ed2489aefc4dfead1acd8ba0",
        "A linocut in black and gold: a young figure sent down a road over "
        "the mountains at sunrise.",
    ),
    # Tell Me the Story (2026-12): the series art direction the founder picked from
    # mockups. Wordless; the type is placed for it by its layout in
    # cover-type.css. Generator: scripts/original_grounds/series_covers/.
    "tell-me-the-story-1": Original(
        "f2955b33af2c92e5edfb66fd4f2cfddb71e92c16bb33e5ddcb4dbb6a74ac9f80",
        "Cut paper in an arched window: a sunrise over a garden by a river, "
        "God making everything.",
    ),
    "tell-me-the-story-2": Original(
        "5b3888f7e510c5d5f9cf6a333701372a62dc5ded16e3aa492a47befe5c22b847",
        "Cut paper in an arched window: walls of water standing up and a "
        "family crossing the sea on dry ground under the pillar of fire.",
    ),
    "tell-me-the-story-3": Original(
        "59080c3a0b0aedb89eb5c72a21685f61fa4153002e65c638ead2bb9cd4f7bcb9",
        "Cut paper in an arched window: a walled city and its temple, a "
        "shepherd boy and his sheep before it.",
    ),
    "tell-me-the-story-4": Original(
        "f081023269b85c50462955a895be021d002408fbbb855d797cd12502d77525fd",
        "Cut paper in an arched window: the star over a stable in "
        "Bethlehem, a shepherd watching.",
    ),
    "tell-me-the-story-5": Original(
        "e47db809bdca8317c6fd28145c6a645b892004efa68ad9a4971edbd810e20301",
        "Cut paper in an arched window: a fishing boat on the Sea of "
        "Galilee under a pale sun.",
    ),
    "tell-me-the-story-6": Original(
        "5859eb5a33a0654e321010299d8f6c78c77b55244a69b9c0c0dc4254344b1f53",
        "Cut paper in an arched window: the empty tomb, its stone rolled "
        "away, under a rainbow of dawn.",
    ),
    "tell-me-the-story-7": Original(
        "95ebbcbf3fd52ed3f71cd774d7c687973f11d549696ce64bfc7428dfa59058a8",
        "Cut paper in an arched window: the disciples in one room, tongues "
        "of fire over them.",
    ),
    "tell-me-the-story-8": Original(
        "1e6fc1743c63f5253c72daca081c0a5002eb6824801b639ab0ca6db354f1c86b",
        "Cut paper in an arched window: Paul's ship under sail toward a far "
        "lighthouse.",
    ),
    "tell-me-the-story-9": Original(
        "1ebaaf7ce044ab53fc1073161a4f7a0c2537358835cf434a012453ccc5bfc19f",
        "Cut paper in an arched window: the shepherd's psalm, a figure with "
        "a harp among sheep under the moon.",
    ),
    # The Big Story (2026-10-13), the whole Bible for teens.
    "the-big-story": Original(
        "46a69c7c883ce63b7fa11a869f96131f0fa62c42b4008e5f66b8e05f5d94f334",
        "A road at night from a fruit tree in the dark foreground to a city "
        "of light on the far hill: from the garden in Genesis to the city "
        "in Revelation.",
    ),
    # The Open Word Bible's books: a leaf of parchment with the book's name in
    # its own language (Hebrew or Greek), the same for every edition and drawn
    # by scripts/original_grounds/scripture.py; the type is set live above it.
    "genesis": Original(
        "19d59fed9565fddf4e35592a0b8ad096b111ffd1f433c36e6b6ad71be2fc9088",
        "Bereshit, 'In the beginning', the book's first word in Hebrew, set large on a pale leaf.",
    ),
    "gospel-of-john": Original(
        "6fe81939e6d37377a6020c7864ce86920f1f72d029effb17628c45516dfe2ca6",
        "Kata Ioannen, 'According to John', the Gospel's title in the Greek manuscripts, set large on a pale leaf. Replaced its Ruysdael river scene (2026-11-11), so the Bible's books read as one set.",
    ),
    "psalms": Original(
        "85ed5eef3a2f551d1b4354fd500063b4cd9dd457273053c0b3496ec89ec56098",
        "Tehillim, 'Praises', the Hebrew name of the book, set large on a pale leaf.",
    ),
    "romans": Original(
        "954b769f175b23df206b57dc73a8980f5d85bf57687f2490cabe9264f9b4a599",
        "Pros Rhomaious, 'To the Romans', the letter's title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "gospel-of-matthew": Original(
        "97143bd92a3c5466168dafcba2c322f8482165c4a0d086fd854ef8d116624dd9",
        "Kata Maththaion, 'According to Matthew', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "gospel-of-mark": Original(
        "baedb9b9077b810c5c2e23ca57210b930a3f5b6fd96a2ae9e070a777fd1596d3",
        "Kata Markon, 'According to Mark', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "gospel-of-luke": Original(
        "5f74829e3be707c8b6ae70b00a729e9e55dc9bb700dc2c3e1c8e6562c64e0590",
        "Kata Loukan, 'According to Luke', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "acts-of-the-apostles": Original(
        "d59849dc2cf62e413cce77ec0fd3eb2f66ac564be1da75763d7a07a5267dc9bb",
        "Praxeis Apostolōn, 'Acts of the Apostles', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "1-corinthians": Original(
        "dc6f436d1664008e48a13c3ccca8eecc2ab66d7dbab3e52957042b27cdd8650f",
        "Pros Korinthious A, 'First to the Corinthians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "2-corinthians": Original(
        "3cd267df3c5d942239cfeca8396e17befbf7de90c6b9cc390359ad343ea9509c",
        "Pros Korinthious B, 'Second to the Corinthians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "galatians": Original(
        "4f756a84371782f581ccfdcdc99450a4562474395f9d1b0cb6d67d552fa30a90",
        "Pros Galatas, 'To the Galatians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "ephesians": Original(
        "e4f62d13353c8a1c4e5f784e0f8f682a3c5256ecedecf52863499bd6aab16875",
        "Pros Ephesious, 'To the Ephesians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "philippians": Original(
        "bae0dcd96f1b5a3fa746267f2a1d988c05989d7b335ba2e286a3f6df29ebcb29",
        "Pros Philippēsious, 'To the Philippians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "colossians": Original(
        "ec59b087bf1b8f9f8282547665039cc5d71a76ed6897d33d31f85ae6e09e6999",
        "Pros Kolossaeis, 'To the Colossians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "1-thessalonians": Original(
        "4af0c0d34977368a4226e83032a4a2de1b1de0b7c7c05174ee8adaccac977d39",
        "Pros Thessalonikeis A, 'First to the Thessalonians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "2-thessalonians": Original(
        "097437d0b5c616135630f1eec85c76a004e720b77339fb44328f6a9a356045a3",
        "Pros Thessalonikeis B, 'Second to the Thessalonians', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "1-timothy": Original(
        "cee51af2859ae35f8fdfc7b603843620ff75349f4cf00a953c6e9af02cdbb171",
        "Pros Timotheon A, 'First to Timothy', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "2-timothy": Original(
        "adc3accc0d27e8c5d6af46a9c45216907dfa9bdd6f8043c55e45885afb3ab91e",
        "Pros Timotheon B, 'Second to Timothy', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "titus": Original(
        "9bf3d48e6568e087f73acabbc4a59bb22c2d5a3e9b2a0ca0344866ff0ce38f60",
        "Pros Titon, 'To Titus', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "philemon": Original(
        "fc41355ac54b5259ceb21b1814a0bf434a7aa65145b19299421826b0bea59a0d",
        "Pros Philēmona, 'To Philemon', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "hebrews": Original(
        "157570844bc58a272e2558ad7e0b3ca8224dcf0b456c149200e70703101f738e",
        "Pros Hebraious, 'To the Hebrews', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "james": Original(
        "72cece7f64eec1fd086f9a69301812a5df37f2c40e11d96f06f7b526e8767d28",
        "Iakōbou, 'Of James', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "1-peter": Original(
        "9806565bc8ec10a2e520ca8416e1e01f23221ccc07a730c9245b426e50a77e24",
        "Petrou A, 'First of Peter', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "2-peter": Original(
        "d624469aa4c3005b47aa2a104101de38735bc4996c94a89eb4a8407a285e2942",
        "Petrou B, 'Second of Peter', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "1-john": Original(
        "c9c6746ad8e75d830b2b40343379dfa44de3032eef0b7b4b5ef03626edb03af0",
        "Iōannou A, 'First of John', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "2-john": Original(
        "e7f103f251b12856fc9793fc2d67de4d4e24fcedf2366f461c7ed37eb6cc9996",
        "Iōannou B, 'Second of John', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "3-john": Original(
        "6414a062ac63092fc02182f2d8f2543a4c6a68367caea0ce22a6932cd1d3c4c5",
        "Iōannou Γ, 'Third of John', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "jude": Original(
        "26d3be7301d687ff831cf1153bff25fd09c87fa37e600c8cb0a075b6ead9058a",
        "Iouda, 'Of Jude', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "revelation": Original(
        "5c26011b529b2f1476c29ec995f00d69d10bdef382c96e295266bac41f972819",
        "Apokalypsis Iōannou, 'The Revelation of John', the title in the Greek manuscripts, set large on a pale leaf.",
    ),
    "exodus": Original(
        "fa629392913344d4ad6931d4be623e6bc5a2c517211373389233dbc2b054b6c6",
        "Shemot, 'Names', the book's Hebrew name, set large on a pale leaf.",
    ),
    "leviticus": Original(
        "5d5d9d0d73e3fa8e36f2d2ed61ea72cc4dfe3d651727ea192837fa979ae12047",
        "Vayikra, 'And he called', the book's Hebrew name, set large on a pale leaf.",
    ),
    "numbers": Original(
        "37ee50b51e348c7760806a1ac88aa35ab08867c87e9e91133f8555588b05696f",
        "Bemidbar, 'In the wilderness', the book's Hebrew name, set large on a pale leaf.",
    ),
    "deuteronomy": Original(
        "48a2998270acc27066c5ad3d55396552421454d4aeab5be60746971cd8680c2e",
        "Devarim, 'Words', the book's Hebrew name, set large on a pale leaf.",
    ),
    "joshua": Original(
        "60538e08e36637669ac00d033082ec31e07e004d5a5325236a0fe3c7e1eccdfc",
        "Yehoshua, 'The LORD saves', the book's Hebrew name, set large on a pale leaf.",
    ),
    "judges": Original(
        "86d082855325bcc4e53b063ee924079b71e387fe299f9f23faa6b874618eafc1",
        "Shofetim, 'Judges', the book's Hebrew name, set large on a pale leaf.",
    ),
    "ruth": Original(
        "d37de9baab2ebdd7aad26691194b3891681b8cf17d5aa8e3ed95444c2cbf7803",
        "Rut, 'The Book of Ruth', the book's Hebrew name, set large on a pale leaf.",
    ),
    "1-samuel": Original(
        "0607a282fa20d41d9b537ab945ccd29d1bf291353e82b79cbbf7c2f0f64e34c0",
        "Shemuel Alef, 'The First Book of Samuel', the book's Hebrew name, set large on a pale leaf.",
    ),
    "2-samuel": Original(
        "5068a8b44be16974486c4d819413275da6a46883fab2e5c8c2b15c24b5324625",
        "Shemuel Bet, 'The Second Book of Samuel', the book's Hebrew name, set large on a pale leaf.",
    ),
    "1-kings": Original(
        "c4f9dc2aa3f35352c4815fb10c3713b5a9c35261c07a7f1cf12dfb1082f370e3",
        "Melakhim Alef, 'Kings', the book's Hebrew name, set large on a pale leaf.",
    ),
    "2-kings": Original(
        "f3fe676ca476420c53a75e2451022f0fadd1be92f7b4a3a69790c481c8918ed6",
        "Melakhim Bet, 'Kings', the book's Hebrew name, set large on a pale leaf.",
    ),
    "1-chronicles": Original(
        "97eb98f598310f82ebe4a2d8314b8af6bf9d696ff4340ad1ae290514c68d3b4f",
        "Divrei HaYamim Alef, 'The events of the days', the book's Hebrew name, set large on a pale leaf.",
    ),
    "2-chronicles": Original(
        "6da95f9f6d5bad547d4d02d81c2aa9db9902478a443ee6616f5ad08014045d29",
        "Divrei HaYamim Bet, 'The events of the days', the book's Hebrew name, set large on a pale leaf.",
    ),
    "ezra": Original(
        "6c27bb3901f9423bd7a2b28d17744f53766e2452d91effbe6ca4f1f2e9803337",
        "Ezra, 'Help', the book's Hebrew name, set large on a pale leaf.",
    ),
    "nehemiah": Original(
        "76c382534bdb87b5f8f5f7ba6d534abf7627a77758d02bd01c176143c8d96bcb",
        "Nechemyah, 'The LORD comforts', the book's Hebrew name, set large on a pale leaf.",
    ),
    "esther": Original(
        "af0c65ab5cfe1f99dd70164cee8bd0931f575a1e482626803fb1b70c178ee741",
        "Ester, 'Star', the book's Hebrew name, set large on a pale leaf.",
    ),
    "job": Original(
        "4f009082c9470988bb3286dc5d60203b3526418954dbd8eb3adba67a6f8682bc",
        "Iyov, 'The Book of Job', the book's Hebrew name, set large on a pale leaf.",
    ),
    "proverbs": Original(
        "5f3b7db0f360bd57b16393abe9f627cfba8d7bfccc8857cfbe7f43d1ebbb3c19",
        "Mishlei, 'Proverbs', the book's Hebrew name, set large on a pale leaf.",
    ),
    "ecclesiastes": Original(
        "db2c004efb1472ee9323ba76f34593395cba89adc51264b6f68a907232171640",
        "Qohelet, 'The one who gathers', the book's Hebrew name, set large on a pale leaf.",
    ),
    "song-of-songs": Original(
        "b621ff6da8d688cbf9d6605cc0d76e80767858a38304d85044c9ca910339efe7",
        "Shir HaShirim, 'The Song of Songs', the book's Hebrew name, set large on a pale leaf.",
    ),
    "isaiah": Original(
        "fe35d1da6860b31131a7208ecaa32dc07e175fad38fe1791858c959ed2c77be5",
        "Yeshayahu, 'The LORD saves', the book's Hebrew name, set large on a pale leaf.",
    ),
    "jeremiah": Original(
        "71dac8055b02e97de0bafc3ce8536499b9673344b53a04817813c934239b3f25",
        "Yirmeyahu, 'The Book of Jeremiah', the book's Hebrew name, set large on a pale leaf.",
    ),
    "lamentations": Original(
        "ce4afb9b38bef6af4b7d51d4b1368524fbfe7644c9269f2b77097db12e904188",
        "Eikhah, 'How!', the book's Hebrew name, set large on a pale leaf.",
    ),
    "ezekiel": Original(
        "0442a94a25c383c6aa1ec8562d06d355e255d15e87b4cd9c36f3418f71990abc",
        "Yechezkel, 'God strengthens', the book's Hebrew name, set large on a pale leaf.",
    ),
    "daniel": Original(
        "e60fe18ffe69c3e21a45475361a57f574dd6d20c12c8754bcd924c4704db8050",
        "Daniyyel, 'God is my judge', the book's Hebrew name, set large on a pale leaf.",
    ),
    "hosea": Original(
        "3f355028e5a4597e6aedecc2c82156be8f04f4e353a437838bce687d9c13793f",
        "Hoshea, 'Salvation', the book's Hebrew name, set large on a pale leaf.",
    ),
    "joel": Original(
        "83857ea259004c121860fb6fc6f53b348649c884a6ca7bbedf8c7248f16e325d",
        "Yoel, 'The LORD is God', the book's Hebrew name, set large on a pale leaf.",
    ),
    "amos": Original(
        "f0e18c9156ad48f2f40269990d448a176ec82986d142524ed5179662da33d173",
        "Amos, 'Burden-bearer', the book's Hebrew name, set large on a pale leaf.",
    ),
    "obadiah": Original(
        "58456b83e45b86e9fc78b335f76a9c76dbb91b5615a23c168e1684d664cb7b96",
        "Ovadyah, 'Servant of the LORD', the book's Hebrew name, set large on a pale leaf.",
    ),
    "jonah": Original(
        "8157c785daeba7c21441a0c59b6c6bdd43c22fc2bbf68ef282da552a12692a1a",
        "Yonah, 'Dove', the book's Hebrew name, set large on a pale leaf.",
    ),
    "micah": Original(
        "0359f459e2a19f2b6c1ce14bb88f432c0a7a9a50f51cacf3d35dff476522a8b8",
        "Mikhah, 'Who is like the LORD?', the book's Hebrew name, set large on a pale leaf.",
    ),
    "nahum": Original(
        "717f9026eca233c8fa33b852697bbed4ed60f74f7f73b94cb715cf43b767b47d",
        "Nachum, 'Comfort', the book's Hebrew name, set large on a pale leaf.",
    ),
    "habakkuk": Original(
        "77f444e36effc2cf2cf0c285ce4f196ff3cbaab6cc48fc38129c57ece00e9da8",
        "Chavaqquq, 'The Book of Habakkuk', the book's Hebrew name, set large on a pale leaf.",
    ),
    "zephaniah": Original(
        "406b9542d4c0a57e003c0897b105819aed44f9723f194458fa02f78e8ff0693b",
        "Tsefanyah, 'The LORD has hidden', the book's Hebrew name, set large on a pale leaf.",
    ),
    "haggai": Original(
        "1e4d57a2886553541f8d4b3d08781a9a8812811ce82ed98161f152c5479c9ea7",
        "Chaggai, 'Festive', the book's Hebrew name, set large on a pale leaf.",
    ),
    "zechariah": Original(
        "587eabddfed7e2e1d4f86fa8543d04e6e6a5cc58a14b83f27b8dd98caf6d1c46",
        "Zekharyah, 'The LORD remembers', the book's Hebrew name, set large on a pale leaf.",
    ),
    "malachi": Original(
        "ddf429001d27be3333c00c772c657733e507e811e39ab5c7bc5ee7ae77ae6539",
        "Malakhi, 'My messenger', the book's Hebrew name, set large on a pale leaf.",
    ),
    # A Catena on John (Ochorus Original): eleven small clay lamps along a dark
    # ridge, one for each commentator in the book, joined by a fine gold chain
    # (a catena) under a night sky going to dawn (John 1:5). Lamps and chain sit
    # wholly below the title band; the ridge top stays above the subtitle band.
    "catena-on-john": Original(
        "3e0d936b45c4dc050bcf1dbd540270a6a8c742659b36336f8878afb9b90eb019",
        "The book's own image: a chain of voices drawn as a chain of lamps. Drawn "
        "as SVG and rendered with Chrome; generator scripts/original_grounds/catena.py.",
    ),
    # A Catena on Romans and A Catena on Matthew: the same series, each its own
    # picture. Romans: seven lamps under a wine-dark sky before dawn, the
    # morning star high (Romans 13:12) and a Roman aqueduct on the far hills.
    # Matthew: four lamps on a lakeshore, a town on a hill across the water
    # (Matthew 5:14–15). Same generator, same frame as John's.
    "catena-on-romans": Original(
        "abf40fbfd2b3f32cc1aba58c4f810cf77d31f9b81d13c6da365a4acb810f8c8c",
        "The catena series' chain of lamps, one for each voice, below a road to Rome. Drawn "
        "as SVG and rendered with Chrome; generator scripts/original_grounds/catena.py.",
    ),
    "catena-on-matthew": Original(
        "6da8bebd4055f92d8fefc251c35fa243fe8d24f53134be5345da8c16856962a3",
        "The catena series' chain of lamps, one for each voice, before a town on a hill. Drawn "
        "as SVG and rendered with Chrome; generator scripts/original_grounds/catena.py.",
    ),
    # A Catena on the Psalms (Ochorus Original): the John ground's family (night
    # going to dawn, lamps on a gold chain), with seven lamps for its seven
    # commentators and David's lyre at the middle of the chain (Psalm 57:8).
    # Lyre and lamps sit below the subtitle band.
    "catena-on-the-psalms": Original(
        "f99ab680b9c1eceb5e7dfded18794cbf6e4d04f2755c379f39b176762f5b191f",
        "The catena family's chain of lamps, here seven, around David's lyre at dawn. "
        "Drawn as SVG and rendered with Chrome; generator scripts/original_grounds/catena.py.",
    ),
    "catena-aurea-matthew": Original(
        "3ef345b918d552c73c7cfa7a518dd5975e42fbdc77e7e82470a422f05b235372",
        "The Golden Chain (2026-12): a gold chain, the Fathers' names beside it.",
    ),
    "catena-aurea-mark": Original(
        "ba9bfff81e72b5c45cbb1d89a527dc582362e7554c08647289ec052ddddf9577",
        "The Golden Chain (2026-12): a gold chain, the Fathers' names beside it.",
    ),
    "catena-aurea-luke": Original(
        "9dec6605104d6399ca28d6b6ba0b71b32a005b4448948785b27bfd143ab431b7",
        "The Golden Chain (2026-12): a gold chain, the Fathers' names beside it.",
    ),
    "catena-aurea-john": Original(
        "f101d0fa510828c7222013fd30060ec3196ff5b585cebd8e9e88b75d22fc1e62",
        "The Golden Chain (2026-12): a gold chain, the Fathers' names beside it.",
    ),
    "pilgrims-progress-teens": Original(
        "7ccc091ee60f949acaa513144dcaf2549ec3c9311f042058991c61a81664ffb1",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "a-retrospect-teens": Original(
        "51f68938359b0043addd98f6f7a51e044c0e398abf75f6837a9c4504695db3b3",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "amanda-smith-autobiography-teens": Original(
        "72462161283270feefd087f72c70b39fd5a69737e648edc9a6cbee7ff34fe236",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "talks-to-the-farmer-teens": Original(
        "e47d296f8eabc8eafd7574aeba42a333080dcf8328727770bfea69587a5b355f",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    "the-life-of-trust-teens": Original(
        "085d5f173671da00a075c78033f1e7e5a20e9f8b137ac230a7cf16d69144147a",
        "Straight Talk (2026-12): the book's own flat colour, for poster type.",
    ),
    # Learning to Pray With, Vols. 1-7 (Ochorus Originals): the series look the
    # founder picked on 2026-12-06 (mockup Q15), a two-tone paper cut drawn for
    # the `papercut` layout. Generator: scripts/original_grounds/series_covers/
    # papercut.py (built by series_covers/build.py). Replaces the night scenes
    # each volume first shipped with.
    "learning-to-pray-with-george-muller": Original(
        "170c03cb57759e9ba09e23769a7217ff2b46299110a02f18c8e2303b393d8ad5",
        "Learning to Pray With (2026-12): a two-tone paper cut, paper hills in "
        "the book's colour under a paper sun, and in front Müller's orphan house on Ashley Down, its windows lit. "
        "No likeness.",
    ),
    "learning-to-pray-with-hudson-taylor": Original(
        "f4af12b7e1125970b18a74b3de35940a07b8232e5c4710bc985f8fd7f8356369",
        "Learning to Pray With (2026-12): a two-tone paper cut, paper hills in "
        "the book's colour under a paper sun, and in front a junk on the water with one lantern burning. "
        "No likeness.",
    ),
    "learning-to-pray-with-andrew-murray": Original(
        "f4fbd73f33d89d8d9ddeac41130849da31ad55693de4cdc6d7b503157cb6fa94",
        "Learning to Pray With (2026-12): a two-tone paper cut, paper hills in "
        "the book's colour under a paper sun, and in front the mountains behind Wellington and a Cape house with one window lit. "
        "No likeness.",
    ),
    "learning-to-pray-with-susanna-wesley": Original(
        "f4eaed62e30ef4df8ef040006d5bc4b6d0042d80bfd47cb2446b90227dc664d5",
        "Learning to Pray With (2026-12): a two-tone paper cut, paper hills in "
        "the book's colour under a paper sun, and in front the Epworth rectory and church tower, two windows lit. "
        "No likeness.",
    ),
    "learning-to-pray-with-e-m-bounds": Original(
        "b45799f99c3bdc9be3e87ffba07014150fa6f556bcd2aa949e0e6edc8959b362",
        "Learning to Pray With (2026-12): a two-tone paper cut, paper hills in "
        "the book's colour under a paper sun, and in front a house among Georgia pines, one window lit. "
        "No likeness.",
    ),
    "learning-to-pray-with-praying-hyde": Original(
        "418d1789a5034ddef34b8878e559afe7263d80b7402b7d61224d749988d22063",
        "Learning to Pray With (2026-12): a two-tone paper cut, paper hills in "
        "the book's colour under a paper sun, and in front a Punjab village among palms, one doorway lit. "
        "No likeness.",
    ),
    "learning-to-pray-with-mary-slessor": Original(
        "eba06985f4c64014cb45bce2d7082bc3eb32979712561c426a97c3a338e0c9c8",
        "Learning to Pray With (2026-12): a two-tone paper cut, paper hills in "
        "the book's colour under a paper sun, and in front a mission house among the palms of Calabar, its doorway lit. "
        "No likeness.",
    ),
    # From Sinai to Nebo (Those Who Called on His Name 3, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "from-sinai-to-nebo": Original(
        "e06ead3f0c5060e36bcc5c2f1ccd616c4570ae3cc8e99f737fad5646cd1b61c2",
        "Deuteronomy 34:1-4: the view from Mount Nebo at first light, with the Jordan "
        "winding through the valley, the palms of Jericho, and a shepherd’s staff left "
        "standing on the dark rock. No likeness.",
    ),
    # Torches in the Dark (Those Who Called on His Name 4, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "torches-in-the-dark": Original(
        "dd14f8fcd63fa3a5110214a07cb3d9669a3ff59b2328bf90762d33d8a2888272",
        "Judges 7:16-20: a clay jar cracking open around a torch, with Gideon’s other "
        "torches ringing the dark hills, and a ram’s horn lying in the grass. No "
        "likeness.",
    ),
    # Your Servant Is Listening (Those Who Called on His Name 5, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "your-servant-is-listening": Original(
        "93773aa04bcbdf13ea3920775849821f4b21244c4b69a87f6f34eb9cd8035923",
        "1 Samuel 3:3-10: the lamp of God still burning in the temple at Shiloh in the "
        "hours before dawn, beside an empty sleeping mat. No likeness.",
    ),
    # From the Fields to the Caves (Those Who Called on His Name 6, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "from-the-fields-to-the-caves": Original(
        "12ec1e83ed4d74bd4b66c0a44d16b291deb46d324010ad892cc9ac621c9973fb",
        "1 Samuel 16:11 and Psalm 23: David’s flock on the hills near Bethlehem by "
        "moonlight, with his lyre and five smooth stones. No likeness.",
    ),
    # The Crown and the Broken Heart (Those Who Called on His Name 7, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "the-crown-and-the-broken-heart": Original(
        "aabf12e73dd9ade1d4cca550756e13d68af748e141298e560b8910f135ef3964",
        "2 Samuel 12 and Psalm 51: a crown lying on its side in the dust, with evening "
        "light through an arched window. No likeness.",
    ),
    # Spread Before the LORD (Those Who Called on His Name 8, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "spread-before-the-lord": Original(
        "f0acbe8ebf1ce6786221583df8f90a184de21ebf8b0a4b594955ad8429bf01d8",
        "2 Kings 19:14: Hezekiah’s letter from the king of Assyria lying open on the "
        "temple floor beside a lamp. No likeness.",
    ),
    # A Cloud the Size of a Hand (Those Who Called on His Name 9, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "a-cloud-the-size-of-a-hand": Original(
        "07389cdee6face0ab52048a66ac65628b711685f785d2ac32cd2475fd77ab46f",
        "1 Kings 18:44: a small cloud over the sea at evening, with ravens flying "
        "and fire on a stone altar on the hill.",
    ),
    # On the Watchtower (Those Who Called on His Name 10, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "on-the-watchtower": Original(
        "df90c26cde2a6c8bcc30fcb6ace13f0d0c8f4075e6dc26ee40f411c5658386b4",
        "Habakkuk 2:1: a watchtower on a hill at dusk with a lamp in its window, and a "
        "small town beyond. No likeness.",
    ),
    # Windows Toward Jerusalem (Those Who Called on His Name 11, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "windows-toward-jerusalem": Original(
        "37835d356d2121af06d1423bbf7da07e9340eaf95bfa70c65aca92b1f0a538cf",
        "Daniel 6:10: an open window looking toward a city, and two lions lying in the "
        "shadows below. No likeness.",
    ),
    # The Long Way Home (Those Who Called on His Name 12, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "the-long-way-home": Original(
        "b5698bc9d12d03d4e845323c2fabbe28958cc2b1c22619ecb7b9cb551fcfad29",
        "Nehemiah 4:21: a half-built wall under the stars, with a builder’s lantern and "
        "trowel, and the city beyond. No likeness.",
    ),
    # The God Who Hears Her (Those Who Called on His Name 13, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "the-god-who-hears-her": Original(
        "139343542fc9649ff7f70a6d16d88203f0172f91af3587bb0e483990c0947fc5",
        "Genesis 16:14: a stone well in the desert at dusk with a water jar beside it, "
        "for Hagar and the God who saw her. No likeness.",
    ),
    # Long Before Daylight (Those Who Called on His Name 14, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "long-before-daylight": Original(
        "232e7ba71e5b8817d48978c85123a48b532b943455fb2e42a05cf7861bf6708a",
        "Mark 1:35: the Sea of Galilee before sunrise, with a small boat, the morning "
        "star, and footprints going up the hill. No likeness.",
    ),
    # On the Road to Jerusalem (Those Who Called on His Name 15, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "on-the-road-to-jerusalem": Original(
        "6d29d8cc3a050075d50d1c43b9a7cb521f8dcefa104979ed9bf614e1ddace5b6",
        "Luke 9:51: a pale road winding through hills at evening toward the lit city of "
        "Jerusalem, with olive trees beside it. No likeness.",
    ),
    # The Cross and the Throne (Those Who Called on His Name 16, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "the-cross-and-the-throne": Original(
        "e06e255191f72e400d5e572c27d1a35e96288ef51850b18f75127cb9ec71cd3a",
        "Luke 24:2: an open tomb filled with light, the stone rolled aside, and three "
        "empty crosses on the hill at sunrise. No likeness.",
    ),
    # The House Where They Prayed (Those Who Called on His Name 17, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "the-house-where-they-prayed": Original(
        "275760ee17d51123da253ff10f4000bdc211842c8207b359b36cc9ed128524e6",
        "Acts 12:12–16: a house at night with lamplight in its windows and its door "
        "ajar, and a broken chain lying on the ground outside, for Peter at the gate. "
        "No likeness.",
    ),
    # Singing at Midnight (Those Who Called on His Name 18, 2026-12-26).
    # Generator: scripts/original_grounds/those_who_called_on_his_name.py.
    "singing-at-midnight": Original(
        "88f46f8c80e07f2a16c9be589997661fae824c04695a775e80e8378a38ec063b",
        "Acts 27:20–29: a small ship on a dark, heaving sea at midnight, with a lamp "
        "shining at her bow, for the God who gave Paul everyone on board. No likeness.",
    ),
    # From the River to the Mountain: Moses and Prayer (Those Who Called on His
    # Name 2, Ochorus Original, 2026-12-26): the burning bush below Horeb.
    # Generator: scripts/original_grounds/from_the_river_to_the_mountain.py.
    "from-the-river-to-the-mountain": Original(
        "4b4d5a338161570a9ab6cc1febaf23dcc3ce67034b178e7575d295c566cc2f92",
        "Exodus 3:2-5: a thorn bush burning at dusk with its leaves still green, a "
        "pair of sandals set down beside it, Mount Horeb dark behind, and a silver "
        "line of river far off. No figure and no likeness.",
    ),
    # Walking with God: Adam, Noah and the Patriarchs (Those Who Called on His
    # Name 1, Ochorus Original, 2026-12-25): one walker, two lines of footprints.
    # Generator: scripts/original_grounds/walking_with_god_in_genesis.py.
    "walking-with-god-in-genesis": Original(
        "d725a8847b3bf5525e0d6bf84ad1edb11985a86a89c2be27e537da4809889a24",
        "Genesis 5:24, 'Enoch walked with God': a robed walker with a staff on a "
        "desert flat before dawn, seen from behind, with two lines of footprints "
        "running back toward the reader, one dark and one lit. No figure of God is "
        "drawn, only the second trail. No likeness.",
    ),
}


# slug -> a ground we drew as SVG. The same promise as ORIGINAL_GROUND — an
# illustration made for the work, with no museum to re-fetch and no designed
# cover to re-crop — for the files that are vector rather than raster. Kept
# apart because every raster path (`art_url`, the webp variants, the scrim
# measure) assumes `covers/art/<slug>.jpg`; an SVG ground is served as it is.
#
# Empty since 2026-09-29: the Key Teachings trees, its only members, were
# replaced by raster grounds in ORIGINAL_GROUND. The tier and its gates stay for
# the next vector Original.
ORIGINAL_SVG_GROUND: dict[str, Original] = {}


# slug -> the scrim each SVG Original needs, MEASURED — carried into
# `art_scrim.ART_SCRIM` by `scripts/tune_art_scrim.py` on every run, because
# that script reads rasters and cannot open these. Measured the tuner's way
# (its compositing model, its AA bars plus MARGIN, its 0.30 floor) but at the
# words' real positions: such covers set their type from the top
# (`coverLayouts.TYPE_TOP`). The tuner reads those rows for a raster itself
# (`covers.ink_boxes`); it is only an SVG it cannot open. Each ground was rasterised in Chromium at 600x800, the
# text bands found on its og twin, and the strength walked up from 0.30. The
# digest in ORIGINAL_SVG_GROUND pins the input: a
# replaced tree fails that gate first, which is the cue to re-measure this.
ORIGINAL_SVG_SCRIM: dict[str, float] = {}

