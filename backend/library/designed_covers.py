"""The hand-made covers — the ones nothing may redraw — and what we derive from
them for the translations.

THE RULE
A designed cover is a raster under ``/covers/<slug>.<ext>`` with its words baked
into the pixels: a photograph, a layout, a title set by a person. It is not
output. Every other cover in the library is drawn by a machine and can be drawn
again — a plate ground from ``covers.build_ground``, a webp variant from
``build_cover_assets``, an og twin from ``ensure_og_twin`` — and each of those
tools decides what a book should look like from its data. A designed cover
carries a judgement no data records, so **it is frozen**: the file that is
committed is the file that ships, and a tool that would rewrite it has a bug.

``DESIGNED`` below is that promise written down — one entry per cover, keyed by
the URL a fixture row wears, valued by the SHA-256 of the committed bytes. Two
gates in ``tests_fixture`` hold it up:

* ``test_designed_covers_are_never_changed`` recomputes every digest, so an
  overwrite, a re-compression or a well-meaning "optimisation pass" fails the
  build naming the file it touched.
* ``test_every_designed_cover_is_registered`` fails a row wearing a designed
  raster that has no entry here, so a NEW hand-made cover has to be written
  down — which is the moment its immutability starts.

Registering a cover is therefore how you protect it, and the digest is not
busywork: it is the difference between "this file exists" (which the older gates
already checked, and which stayed green for months over a stale generation of
share cards) and "this file is the one we drew".

CHANGING ONE ON PURPOSE is a two-line diff — replace the file, update its digest
— and the gate exists to make that deliberate rather than incidental. Nothing
here forbids a redesign; it forbids a redesign nobody noticed.

THE HAZARD THIS WAS WRITTEN FOR IS REAL, not hypothetical.
``localize_covers.ensure_og_twin`` writes ``/covers/<slug>.png``, and two
designed covers — ``baptism-with-the-holy-spirit`` and
``prayer-the-pulse-of-life`` — ARE ``.png`` files at exactly that path. Only an
``if dest.exists()`` stands between the twin writer and a hand-made cover, so
deleting either file and re-running a curation script would have replaced a
designed cover with a machine crop of itself, silently. ``ensure_og_twin`` now
asks this module first.

THAT GUARD IS A LOCAL BACKSTOP, NOT THE PROTECTION. ``/covers/<slug>.png`` has
a SECOND writer — ``frontend/scripts/generate-cover-og.mjs`` — which cannot
import a Python registry and still decides by extension. The digest gate is
what covers both, and every writer after them: it is content-addressed, so it
does not care which tool moved the bytes or what language that tool was written
in. A guard at a call site can only defend the call sites you thought of.

WHY THE TRANSLATIONS NEEDED SOMETHING ELSE
The words are IN these files, so a designed cover cannot serve a Swahili
edition: a scrim is not an eraser, and the prototypes that tried came out with
the English title legible above the translated one (see
``scripts/localize_covers.py``). For sixteen of these works the English edition
therefore wore a photograph while every other language wore a flat coloured
plate — the shelf said, in the one place a reader looks first, that the
translations were the lesser edition.

``DERIVED_GROUND`` is the answer, and it changes nothing about the file it reads
from. For each of those works ``scripts/build_derived_grounds.py`` crops the
band of the designed cover that carries PHOTOGRAPHY AND NO WORDS — below the
title, above the ministry mark, inside the hairline frame — and composes it into
a wordless ground under ``covers/art/``. That is the tier ``BookCover`` already
draws a per-language title over, so every translated edition gets the work's own
artwork with its own title on it, and the English row keeps pointing at the
untouched designed cover.

When a designed cover has no picture that survives losing its words — a void
behind a doorway, a blur behind a mark — there is nothing to crop, and the work
takes a museum painting as its ground instead (``curated_art.CURATED_GROUND``).
Same shape, different source; ``covers.keeps_english_designed`` is true of both.

So a work in ``DERIVED_GROUND`` deliberately wears TWO covers: the hand-made one
in English, and its wordless sibling everywhere else. That is not the drift
``test_translated_editions_wear_their_own_cover`` guards against — the point of
that rule is that no edition wears another edition's WORDS, and a ground with no
words in it cannot.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import NamedTuple

#: Every hand-made cover, by the ``cover_url`` its row wears → SHA-256 of the
#: committed file. Add an entry when you add a cover; change one only when you
#: mean to replace the artwork.
DESIGNED: dict[str, str] = {
    "/covers/a-cloud-the-size-of-a-hand.jpg":
        "524677f9f2555b9940844e6cfe660adb3756709d99b32188c29363b89a4eaac2",
    "/covers/a-retrospect-children.jpg":
        "df182354203c95fb652f66605aca61511ebf76b1c2f3a4f1dc4930249cfde4c7",
    "/covers/a-retrospect-teens.jpg":
        "4b6813f19ad8ca22775338f4ed812187306dd7e3b9a9f497a36f27aa6ea0f444",
    "/covers/after-his-heart.jpg":
        "0baf2b5d33ec0648750b6ee6c22d514fdf2f67851f3085b478e91de0f8609c24",
    "/covers/am/after-his-heart.jpg":
        "cfe56beb8cc9586cca0889c54e80173ba44064e988c8dc91589c3d3e50b76e73",
    "/covers/amanda-smith-autobiography-children.jpg":
        "8a499dcd89376c202a5eaf63356f33b66b350eff6555b59f7992585a94ded811",
    "/covers/amanda-smith-autobiography-teens.jpg":
        "e8edd6cb79044d4d6ee9d5552e641256c0b4f75a35c6e6c7488b43cb475cb5fc",
    "/covers/ar/after-his-heart.jpg":
        "822674146a6c7651a0f015c266749c22867758d523ea59107b4a742e79b7d04c",
    "/covers/baptism-with-the-holy-spirit.png":
        "d7a50b3b4aef331a353c928d60f5a0a4db8328429a9e024e80dab6f11a8d9667",
    "/covers/clothed-with-strength-and-dignity.jpg":
        "818722e5ec6ae8ad955eb88481552b54c8822084238e62af8957274f18a54fe4",
    "/covers/coram-deo.jpg":
        "2cb6003addec9d315c00064002fe3a22e8161e8706c95fff903980ddf3cd80eb",
    "/covers/es/after-his-heart.jpg":
        "52e53b28b864797b0d9b98d049d38a751807b89d6bd04738f73a48fb012a77e1",
    "/covers/feasting-at-the-table.jpg":
        "75428579274b21090f44604464e1608fa54321307892f01791ac7b1f46a28713",
    "/covers/fr/after-his-heart.jpg":
        "233c790b4d8f6ab502a09e2727a01cbc2cdea73ce8ebff907c231d714f3e7e42",
    "/covers/fr/coram-deo.jpg":
        "03638b4d3a02acdfe901d0f4146fb24609b6a17172d52c50e34ee100e4e1fedc",
    "/covers/from-sinai-to-nebo.jpg":
        "7b70d6c7d59081068bf88baa8fffcf2b616e8ab56c7e5cc64145530d2b01b47d",
    "/covers/from-the-fields-to-the-caves.jpg":
        "aec0ed97120ee25a1221057f9ab976990fd7cf6c9d5681ef84786af540578653",
    "/covers/from-the-river-to-the-mountain.jpg":
        "4755011203dc059d2796ab5230792c54a17cedb497d79350b8df3ae3fd84bf18",
    "/covers/godliness.jpg":
        "50b72ef83e3f24780d1274148d034ea55317bb5c2d36c1b339d2213c80593dd1",
    "/covers/great-things.jpg":
        "cf97b96d611e0a0d3b12b1574d70157f4157f78b44c31c05f8da0de26c5940dd",
    "/covers/he-holds-my-tomorrows.jpg":
        "ecc94170eec003af3df0a6cd7de73321f752a18120abba82b96f6e77c8eaf433",
    "/covers/hi/after-his-heart.jpg":
        "8dbfa89aa450438fab3659f556bf33f280a83867bf1c6622476bb02e686ef41f",
    "/covers/hide-it-post-it-say-it.jpg":
        "08f4d112692f1b1eafbffc61562afec383dedc1763b29e8db32842797853f6b6",
    "/covers/humility-2.jpg":
        "d1a0e7653d874c4df65e1a37e4963724028584faa66ce51d69892acdfa6cc997",
    "/covers/ja/after-his-heart.jpg":
        "b59038380d749f3edf1f2f4709ecaf0d32b1523e93c628d54f8755340226cc72",
    "/covers/jesus-himself-2.jpg":
        "e40e84e7b60120827a09351a7dc152c7d78a7bab62246cb50382f825ebd29c13",
    "/covers/ko/after-his-heart.jpg":
        "7d646e07874e8e1b53308957c60448d1e830850959650dc629914bcf8ffc97f9",
    "/covers/lg/after-his-heart.jpg":
        "3d4f12032bfb36e2fa4959b01865364df8846d2f1ccb2ece0dad6db5825edf34",
    "/covers/long-before-daylight.jpg":
        "e6420c921ef58d41f986ea0253c315782331b9780a791ca802bd252367e58601",
    "/covers/lord-teach-us-to-pray-2.jpg":
        "d1a60e268eb163232e075407d5b3ca24ee2caf70b056dce1f02ad048117c6da0",
    "/covers/men-and-women-who-gave-everything-2.jpg":
        "40ae45aab2c1e92e509dc5b655d7ca07c53f42988a3a0907581f2e4591807bca",
    "/covers/men-of-prayer-2.jpg":
        "3be5d85a8b6ab71b7b8d0d7d88a43e10d1d39dddbe52382c57eea5fa25db4ac1",
    "/covers/men-who-moved-heaven.jpg":
        "46b871cd0fe570bf38f6f6fe628064d7643d5d5baee2f77777331c347fd4ab99",
    "/covers/men-who-tended-the-flock-2.jpg":
        "e051d1a0e83eb33f8254ef9a68fbe79c2cc6f0ba3b271a0a10de15a77a5eb1b5",
    "/covers/on-the-road-to-jerusalem.jpg":
        "25be33368aa2ae22f3deb250f28dd16f273269e49492cb4ceaf9c41b119e1f4b",
    "/covers/on-the-watchtower.jpg":
        "4547e80301a825b8fa173bd6aeaa5aba716ee5ce396ed342733a8d0b76588929",
    "/covers/pilgrims-progress-children.jpg":
        "9250c3a997cdeff08f92539bc745ab5ee7adb483788d16e610c2b924125c98fe",
    "/covers/pilgrims-progress-teens.jpg":
        "5e38bc71fc780ffdba0c2c3ee3df4276c2f47e5f6f6d9323667005641a3df66a",
    "/covers/prayer-the-pulse-of-life.png":
        "29030df615f17c8cf480f36a1bf738c14a7407cf9cc51c0e178cc480386cc3e1",
    "/covers/pt/after-his-heart.jpg":
        "4f61c6cb474cd4090ca63f7ca2d4cf61d0753dc05fa7d739154a153660b66092",
    "/covers/pt/coram-deo.jpg":
        "858a46dcca9cdfeb798084f2df50e829c2e417bde4654bbc4964d8bcecf32fea",
    "/covers/purity-of-heart.jpg":
        "f3659ad885cb95c3bf8f0d954d45c078c709674407fd560fcc4cf96d1bd60554",
    "/covers/rise-up-men-of-god-2.jpg":
        "183c80450cd76f8c3522bdae6a8ca1490896ba71656cefbd645b741387237d31",
    "/covers/ru/after-his-heart.jpg":
        "0d6470e66fc41d165f2ae30b6899d5039f2632ca8b6523964c1d8e5309270d8c",
    "/covers/singing-at-midnight.jpg":
        "5a2c723cfc42f8ffd11638231c956cad1b395d2ddc94eda331acc99d59e93ea8",
    "/covers/soar-like-the-eagle-3.jpg":
        "2db8925dd6782464cd895d241508324b7955d9678acf8f6afd33d4c4a5d2c107",
    "/covers/spread-before-the-lord.jpg":
        "025179821007bdf123e30f4a45422ca00847c86a6045c1ad002debf5cfcc375f",
    "/covers/stepping-stones-2.jpg":
        "f3564c524858961bbe55d4a7b900f70b88589a349ca8ad56f9b94ef92bce15da",
    "/covers/sw/after-his-heart.jpg":
        "6e03225d7943c09472d11cd60d65916fe9bc75ce586a44fe3dc979b5e259a1af",
    "/covers/sw/coram-deo.jpg":
        "91f0361c55a0a40bb5218c762b3732f63381190e452ba026c0c011fb6a809a25",
    "/covers/talks-to-the-farmer-teens.jpg":
        "476d31c3de2cf2a401fe72bc31f1faa26b96128a0834610a7f7a9ea257591d2c",
    "/covers/talks-to-the-farmer.jpg":
        "120ca61d19bce6c692bc1bc8c9eecc38543224945496fbb427f0c1ecdbf6ed48",
    "/covers/the-christians-secret-of-a-happy-life-4.jpg":
        "d9b9836cb2eaa1cd8d669cb3f2fc880ed884c0ab020e13afb7fde2e6ea2685e5",
    "/covers/the-cross-and-the-throne.jpg":
        "7c79df516b7ea92caead7c94eddee1967eaaff9c4aee5dddd7a25498629d0424",
    "/covers/the-crown-and-the-broken-heart.jpg":
        "f44c0113fcedc7f983c271228a913ab64e1468a559643e6f222e8dcbcd0322e6",
    "/covers/the-god-of-all-comfort.jpg":
        "d2917c2f827ac26b0570ef7995dfe2c7bc0560ad81e4ccf1937dbc265b1a9dcd",
    "/covers/the-god-who-hears-her.jpg":
        "120b3854e6b9b9a5180933a9e46117c5fcbd4ab865e5c9dfac5ef138d9a43483",
    "/covers/the-house-where-they-prayed.jpg":
        "d69e4d03353442265eefbfeebb17604658b62a4294757a0b604184142b8a23f1",
    "/covers/the-inner-chamber.jpg":
        "524abc40f0fb242aaba695875851382a6d98481799a6178304d47c8befbde671",
    "/covers/the-key-in-my-hand.jpg":
        "3e1a5e8c26072334f96a3a1039808ab24d0e749aad148613c23948c987fb1b62",
    "/covers/the-life-of-trust-children.jpg":
        "71984f6a7041ad1bd19388512f88044e57e62efc49823a2f38bc2c2c7e834ba1",
    "/covers/the-life-of-trust-teens.jpg":
        "65c2b20e3fa9bdd79b0ae99354579b4a81ade87f573cba9e7d9db495bbe892cf",
    "/covers/the-long-way-home.jpg":
        "09815613f48b8542cbda8d691d76c808c2a5610d76e7e17afea2189d84013357",
    "/covers/the-masters-indwelling.jpg":
        "389d6f2248dd21120d79be7def954bebe8ed895a93b0517eefa45e6ee8715949",
    "/covers/the-person-and-work-of-the-holy-spirit.jpg":
        "854342772afb4da0ac470fdc3b92b253794051942e82bde23a3681388c7bab60",
    "/covers/the-secret-of-guidance.jpg":
        "a990801a9928f654ed2da0760f6d7c0a64d974e24d72d3ff9485fc05ac4ddfc6",
    "/covers/the-unselfishness-of-god.jpg":
        "da76ca7d2a047bac2463d0ab58af54f40d987ce0bf5127001d102d553f8f4078",
    "/covers/torches-in-the-dark.jpg":
        "1814e7946e64210d5866f8992274863933db21f02dd18dc6e1b6dbdace66b312",
    "/covers/uk/after-his-heart.jpg":
        "81399fcd692fb69348564b2cd0d8a4ff3e16549be2272fb4ebd6a1656bbbe508",
    "/covers/vi/after-his-heart.jpg":
        "b57b6ec5c4fbb0195cbb546a85234a0808ceecd9d721e557e671d14eb7b92f54",
    "/covers/walking-with-god-in-genesis.jpg":
        "f5463b85334f59b261d30b005d9200394b2ea658d5a237e23386adc1c3ce58f0",
    "/covers/windows-toward-jerusalem.jpg":
        "efba5559078fc8daab27b1829d2199aeb0b0871e831c698db34512f5b70d9ec4",
    "/covers/women-who-moved-heaven-2.jpg":
        "471f2e18290bd563bab4220c6664aea4adebbcc06e1c07749f9843ef805cad0f",
    "/covers/yes-in-him.jpg":
        "d57f952e449776126472c5a0783da9528eba92e54ce2d48e1d0c4e51702ad26b",
    "/covers/your-servant-is-listening.jpg":
        "2028ee5dc623ce0a69409f6296e697784ce1a231b09b33bc27bd0c13318e812d",
}


class Erase(NamedTuple):
    """A box of lettering to paint out of a designed cover before it is cropped.

    Fractions of the designed cover, like ``Ground``'s band. Only the INK in the
    box is repainted — pixels darker (or lighter) than their neighbourhood —
    from the picture around it, so a sky keeps its gradient and a stone its
    edge. That makes it an eraser for thin type over a quiet ground — a
    subtitle, a ministry URL, a hairline — and not for a title set over a
    subject: ``localize_covers`` learned that a scrim cannot hide one, and a
    repaint of a subject is a guess about what was behind it.

    It exists because a band is a rectangle and type is not. The eagle on
    ``soar-like-the-eagle-3`` flies between the lines of its own title, so no
    rectangle holds the bird without letters; erasing the letters around it is
    the only crop in which the translations keep the book's picture.
    """

    x0: float
    y0: float
    x1: float
    y1: float
    #: "dark" for ink darker than what it is set on, "light" for lighter, "any"
    #: for a mark drawn in both — the Ochorus lockup prints white on a dark
    #: photograph and grey on a pale one.
    ink: str = "dark"
    #: Erase only type-thin ink (the default), leaving any broad shape the
    #: contrast test also catches — a branch, the bright side of a page edge.
    #: False erases everything it finds, for a hairline that touches such a
    #: shape and would otherwise be kept as part of it.
    thin: bool = True


class Ground(NamedTuple):
    """How one designed cover is cropped into a wordless ground.

    The recipe lives here rather than in the script that draws it, for the
    reason ``curated_art.CURATED`` does: what a work's artwork should be is
    catalogue knowledge, and a script is a thing you run. Keeping it here also
    means there is ONE table keyed by these fourteen slugs instead of two that a
    hand-written consistency check has to hold together.

    No rule finds these numbers, which is why they are written down one work at
    a time: the ministry mark sits at 78% on one cover and over the subject on
    the next, and ``jesus-himself-2`` has a hairline rule at 0.594 that a crop
    from 0.56 quietly included.
    """

    #: The words-free band, as fractions of the designed cover's height. Every
    #: one of these excludes the byline, the title, any rule, and the Ochorus or
    #: garethevansministries.org mark at the foot — or ``erase`` paints the
    #: lettering it cannot exclude out of it first.
    top: float
    bottom: float
    #: How far in from each side, clearing the designed cover's own hairline
    #: frame — `BookCover` draws a frame of its own, and two of them a few
    #: pixels apart is worse than either. A full-bleed photograph takes the 0.02
    #: that only trims the edge.
    inset: float
    #: Gamma on the band, against the art scrim's 36-64% black. 1.0 leaves it
    #: alone. The curated tier needs none because a museum landscape is
    #: daylight; these are ministry photographs chosen to be moody.
    lift: float
    #: The brightest a pixel may come out, out of 255. The lift cannot help a
    #: blown highlight — a gamma leaves 255 at 255 — so a ground whose sun or
    #: bare white key sits where the title goes needs its top end brought down
    #: before any scrim strength the stylesheet can draw will carry white type.
    peak: int = 255
    #: How much of the band's top the out-of-focus extension is built from. The
    #: default suits a photograph whose top is already background; a silhouette
    #: against a sunset wants less, or its subject blurs upward into the sky it
    #: was cut out of.
    sky: float = 0.35
    #: How much of the plate's height, at the foot, continues the band's bottom
    #: out of focus instead of showing it. `BookCover` centres the title and
    #: sets the Ochorus mark at the foot, so a band that ends on its subject —
    #: two walkers, a key in a hand — puts the mark on top of it. A foot lifts
    #: the subject into the clear space between the two.
    foot: float = 0.0
    #: Lettering painted out before the crop (see ``Erase``), which is what
    #: lets a band reach past a subtitle or a URL instead of stopping at it.
    erase: tuple[Erase, ...] = ()
    #: Pools of warm light laid over the finished ground, each (centre x,
    #: centre y, radius x, radius y) in fractions of the plate and a strength
    #: 0-1 at the centre, easing to nothing at the rim. For a ground set in
    #: DARK ink (`covers.INK_DARK`): there is no scrim to lift the words off the
    #: picture, so the picture is made light where they land instead — a sun
    #: behind the title, spread far enough to pale the branches it reaches.
    #: Several pools may be laid, in order (`curated_art.Artwork.glow` takes the
    #: same tuple): a light from the top and foot edges as well as one behind the
    #: title lets the photograph show between them.
    glow: tuple[tuple[float, float, float, float, float], ...] = ()
    #: A mist of this colour (r, g, b) laid over the top of the finished ground,
    #: solid behind the byline and the title and gone by the middle, with a
    #: lighter one at the foot behind the mark. For a photograph set in DARK
    #: ink from the TOP (`TYPE_TOP`): the words land on the mist, and the
    #: picture shows clear below it. The founder's pick for The Key in My Hand
    #: (option 3 of 20, 2026-12-28), after the bright Amazon edition.
    mist: tuple[int, int, int] | None = None
    #: A last grade on the finished ground, as (brightness, saturation,
    #: contrast) — `ImageEnhance` factors, 1.0 leaving each alone — followed by
    #: an unsharp mask. For a photograph the founder found soft and hazy: these
    #: are crops of 420-500px designed covers, enlarged, and they come out of
    #: the crop flatter than the covers they were cut from (Gareth Evans' five,
    #: style 30 of the 2026-12-09 mockups). The contrast gate measures the
    #: graded file, so a brighter ground asks the scrim for what it needs.
    grade: tuple[float, float, float] | None = None
    #: A closer crop of the finished ground, as (scale, x, y): magnified
    #: ``scale`` times and placed the way CSS's ``background-position`` places
    #: an oversized image — x and y 0-1, 0 the left or top edge, 1 the right or
    #: bottom. For a subject the band leaves small (Gareth Evans' walkers, his
    #: open Bible) or one the type would sit on (Soar's eagle, moved below the
    #: title). It magnifies a source only 420-500px wide, so keep it modest.
    zoom: tuple[float, float, float] | None = None
    #: The ``DESIGNED`` digest of the cover this ground was actually cut from.
    #:
    #: WHY A GROUND RECORDS ITS SOURCE. Replacing a hand-made cover is meant to
    #: be a two-line diff — new file, new digest — and for the eleven
    #: English-only works it is. For these fourteen it cannot be: the ground and
    #: the og twin were cut from the OLD artwork, and every gate stays green
    #: over them. ``test_designed_covers_are_never_changed`` re-reads whatever
    #: digest you just wrote, the twin-staleness gate deliberately skips
    #: designed rasters, and both writers bail on ``dest.exists()``. Every
    #: translated edition would keep the retired photograph, silently.
    #:
    #: So this pins what the committed ground was MADE FROM, the way
    #: ``og-manifest.json`` pins what a share card was made from — and for the
    #: same reason, which that file learned the hard way: existence was never
    #: what went wrong, staleness was.
    source: str = ""


#: The works whose translations wear a ground cropped from the designed English
#: cover of the same name, and the crop that makes it. Only works that HAVE
#: translations are here — a work read in one language needs no language-neutral
#: ground, and drawing one nobody points at is how a file with no reader gets
#: committed.
#:
#: NOT every translated work with a designed cover, which is what membership
#: here looks like from the outside. Two of them had nothing croppable left
#: once the words were gone — a black doorway and a blur — and take a museum
#: painting instead (``curated_art.CURATED_GROUND``). So the rule is "designed
#: cover, and translations, AND a picture in it that survives losing the
#: words", and ``test_a_translated_designed_work_has_a_ground`` accepts either
#: table.
#:
#: The designed cover each is cut from is NOT restated here: it is
#: ``designed_url(slug)``, derived from ``DESIGNED`` above, so replacing one of
#: those files with a different extension stays the two-line diff this module
#: advertises rather than quietly needing a third edit here.
#
#: WHERE A SUBJECT SHOULD LAND DEPENDS ON THE AUTHOR'S LAYOUT
#: (``coverLayouts.AUTHOR_LAYOUT``), not only on the framed composition. Framed:
#: clear of the centred title and of the mark at ~0.9. R. A. Torrey's
#: ``diagonal`` shows only the top ~40% of the ground, so his doves are lifted
#: there with a large ``foot``. Andrew Murray's ``wash`` fades the top into
#: paper, so his subjects stay LOW. Spurgeon's ``band`` shows the lower half.
#: Render the real cover before trusting a crop (see the level-up-cover skill).
#:
#: The Ochorus mark at a designed cover's foot is erased with one box —
#: ``Erase(0.36, 0.82, 0.64, 0.935, "any", thin=False)`` — rather than cropped
#: above: the lockup's quill reaches up to ~0.83, and it prints white on a dark
#: photograph and grey on a pale one.
DERIVED_GROUND: dict[str, Ground] = {
    # THE YOUNG-READER EDITIONS (`-children` / `-teens`) are set over their
    # parent work's curated painting, darkened by the design — so their lifts
    # are heavier than a photograph's. The picture runs from under the title to
    # above the OCHORUS wordmark, with the rule and the "FOR CHILDREN" / "FOR
    # TEENS" line painted out of it (light type over a painting: thin strokes
    # the eraser takes cleanly). Where each subject lands follows the author's
    # layout (`coverLayouts.AUTHOR_LAYOUT`), not the framed composition.
    #
    # Chen Hongshou's autumn river — the crane and the Daoist on the bank. Hudson
    # Taylor's `rail` shows the ground whole and unshaded beside the title, so
    # the inset is the widest that still keeps the figure (x ~0.78-0.84), the
    # band stops where the scroll's own dark border begins (~0.895), and a small
    # foot lifts the bank off the bottom edge.
    "a-retrospect-children": Ground(0.502, 0.89, 0.14, 1.35, foot=0.10, erase=(
        Erase(0.20, 0.555, 0.80, 0.575, "light"),
        Erase(0.10, 0.598, 0.90, 0.638, "light"),
    ),
        source="df182354203c95fb652f66605aca61511ebf76b1c2f3a4f1dc4930249cfde4c7",
    ),
    # A night sea: the breaking wave and the moon's track on the water, from
    # under "Smith" to above the wordmark. Framed, so the 0.20 inset crops IN
    # (the edges are near-black sea) and the wave sits below the centred title;
    # a small foot keeps the rocks out from under the mark. Nearly black as
    # designed, so the heaviest lift of these.
    "amanda-smith-autobiography-children": Ground(0.567, 0.92, 0.20, 1.80, foot=0.08, erase=(
        Erase(0.20, 0.598, 0.80, 0.618, "light"),
        Erase(0.10, 0.640, 0.90, 0.680, "light"),
    ),
        source="8a499dcd89376c202a5eaf63356f33b66b350eff6555b59f7992585a94ded811",
    ),
    "baptism-with-the-holy-spirit": Ground(0.41, 0.84, 0.11, 1.15, foot=0.40,
        source="d7a50b3b4aef331a353c928d60f5a0a4db8328429a9e024e80dab6f11a8d9667",
    ),
    "clothed-with-strength-and-dignity": Ground(0.41, 0.83, 0.10, 1.45, foot=0.10,
        source="818722e5ec6ae8ad955eb88481552b54c8822084238e62af8957274f18a54fe4",
    ),
    # The open Bible on the wooden table, from just under the lower title rule
    # (~0.455) to just above the frame's foot (~0.945). The designed cover's own
    # hairline frame (x ~0.08 and ~0.92) and its Ochorus mark (~0.80-0.87) sit
    # INSIDE that band, and cropping around them — the old 0.07 inset and 0.83
    # foot — left a stripe of the frame down the left edge and the top of the
    # mark along the bottom. Erased instead, the crop takes the whole spread
    # full-bleed, at the least magnification this cover allows.
    "feasting-at-the-table": Ground(0.47, 0.93, 0.02, 1.15, sky=0.25, erase=(
        Erase(0.06, 0.45, 0.10, 0.95, "light", thin=False),
        Erase(0.90, 0.45, 0.94, 0.95, "light", thin=False),
        Erase(0.36, 0.79, 0.64, 0.885, "light"),
    ),
        zoom=(1.5, 0.62, 1.0),
        grade=(1.14, 1.28, 1.14),
        source="75428579274b21090f44604464e1608fa54321307892f01791ac7b1f46a28713",
    ),
    "he-holds-my-tomorrows": Ground(0.40, 0.915, 0.02, 1.10, sky=0.20, foot=0.04,
        zoom=(1.12, 0.5, 0.85),
        grade=(1.08, 1.28, 1.14),
        source="ecc94170eec003af3df0a6cd7de73321f752a18120abba82b96f6e77c8eaf433",
    ),
    # Below the rule at 0.594 there is only 18% of the cover left, which at the
    # usual inset came out five parts blur to one part picture; the wide inset
    # crops IN to the cross's stem. At 0.22 that landed the sharp band at a
    # third of the plate — the note this replaces — and the rest stayed blur.
    # 0.38 is the same lever taken to where it ENDS: a band this narrow is
    # taller than 4:3 once widened, so it fills the plate and there is no blurred
    # extension at all. What it costs is width, and what it buys is that a
    # translated reader sees the wall's real texture rather than a teal wash.
    # The cross does not survive either crop; it is behind the title.
    "jesus-himself-2": Ground(0.60, 0.82, 0.38, 1.80,
        source="e40e84e7b60120827a09351a7dc152c7d78a7bab62246cb50382f825ebd29c13",
    ),
    # A true silhouette: nearly black before the scrim, so the heaviest lift
    # here and still the darkest ground of the fourteen.
    "lord-teach-us-to-pray-2": Ground(0.44, 0.84, 0.03, 2.50,
        source="d1a60e268eb163232e075407d5b3ca24ee2caf70b056dce1f02ad048117c6da0",
    ),
    # The stream, the path and the pilgrim resting on the bank, from under
    # "Progress" to above the wordmark, the rule and subtitle painted off the
    # white water. Bunyan's `band` shows only the middle ~44% of the ground, so
    # the foot is what centres the sharp band in that window.
    "pilgrims-progress-children": Ground(0.563, 0.92, 0.05, 1.80, foot=0.30, erase=(
        Erase(0.20, 0.578, 0.80, 0.598, "light"),
        Erase(0.10, 0.620, 0.90, 0.660, "light"),
    ),
        source="9250c3a997cdeff08f92539bc745ab5ee7adb483788d16e610c2b924125c98fe",
    ),
    # The whole stream between the title (~0.20) and the URL (~0.93), with the
    # "Walking by Faith" subtitle painted out of the water. The last recipe
    # cropped IN to the centre 40% to avoid a blurred extension, which cost a
    # 3.3x enlargement of a 443px source — every stone came out soft. This one
    # is 1.4x and still needs no extension. 0.03 clears the rounded corners.
    "stepping-stones-2": Ground(0.21, 0.92, 0.03, 1.15,
        erase=(Erase(0.18, 0.63, 0.80, 0.73, "light"),),
        zoom=(1.15, 0.5, 0.75),
        grade=(1.10, 1.28, 1.14),
        source="f3564c524858961bbe55d4a7b900f70b88589a349ca8ad56f9b94ef92bce15da",
    ),
    "talks-to-the-farmer": Ground(0.48, 0.93, 0.09, 1.45,
        erase=(Erase(0.36, 0.82, 0.64, 0.935, "any", thin=False),),
        source="120ca61d19bce6c692bc1bc8c9eecc38543224945496fbb427f0c1ecdbf6ed48",
    ),
    # Green seedling leaves rising out of a dark ground, from under the subtitle
    # to above the wordmark; 0.10 clears the hairline frame (~0.03) and crops in
    # far enough that the leaves fill Spurgeon's `band` window, which the foot
    # centres them in. (The children's edition wore a pixel-identical designed
    # cover and this same crop until 2026-10-30; it now has a drawn ground of
    # its own, `curated_art.ORIGINAL_GROUND`, so the two can be told apart.)
    # A golden sunset with an eagle. The bird flies between the lines of the
    # title, so the old crop settled for the sky below the subtitle — and the
    # translations of "Soar Like the Eagle" had no eagle. The ends of "LIKE
    # THE" and "EAGLE" and the subtitle are erased instead, and the band starts
    # just above the bird so it flies ABOVE the translated title, not behind
    # it; the foot continues the haze under the mark. The sun sits where the
    # title goes, so its top end is brought down (`peak`).
    "soar-like-the-eagle-3": Ground(
        0.217, 0.87, 0.07, 1.0, sky=0.4, foot=0.19, erase=(
        Erase(0.33, 0.215, 0.66, 0.315),
        Erase(0.375, 0.325, 0.62, 0.435),
        Erase(0.19, 0.56, 0.79, 0.63),
        ),
        zoom=(1.6, 0.38, 0.0),
        grade=(1.00, 1.28, 1.05),
        source="2db8925dd6782464cd895d241508324b7955d9678acf8f6afd33d4c4a5d2c107",
    ),
    "the-god-of-all-comfort": Ground(0.51, 0.93, 0.15, 1.10,
        erase=(Erase(0.36, 0.82, 0.64, 0.935, "any", thin=False),),
        source="d2917c2f827ac26b0570ef7995dfe2c7bc0560ad81e4ccf1937dbc265b1a9dcd",
    ),
    # A key held out in two hands. The whole photograph down to above "Opening
    # Heaven" (~0.69), with the byline and the title painted out of the
    # wrists, so the band is cut from the TOP of the cover and the key lands
    # between the subtitle and the Ochorus mark. A zoom below 1 draws it at
    # 0.88 about the key's centre so the bow clears the subtitle and the blade
    # the mark. Set in dark ink over a cream `mist`, bright like the Amazon
    # edition, rather than white over a wash (founder, 2026-12-28).
    "the-key-in-my-hand": Ground(0.0, 0.69, 0.0, 1.0,
        erase=(
            Erase(0.28, 0.035, 0.72, 0.095, "dark"),
            Erase(0.12, 0.125, 0.88, 0.225, "dark"),
        ),
        zoom=(0.88, 0.48, 0.75),
        grade=(1.08, 1.0, 1.02),
        mist=(248, 239, 232),
        source="3e1a5e8c26072334f96a3a1039808ab24d0e749aad148613c23948c987fb1b62",
    ),
    # A wooded river at dusk, from under "of Trust" to above the wordmark, the
    # subtitle (and on teens its rule) painted out of the trees. Müller's
    # `split` shows only the middle half of the ground, unshaded and full
    # height, so the 0.22 inset crops IN — a taller sharp band and less blur in
    # that panel, at the cost of the figures on the right bank, which fall
    # outside the panel at any inset. Very dark as designed: a heavy lift.
    "the-life-of-trust-children": Ground(0.567, 0.925, 0.22, 2.20, foot=0.10, erase=(
        Erase(0.08, 0.607, 0.92, 0.650, "light"),
    ),
        source="71984f6a7041ad1bd19388512f88044e57e62efc49823a2f38bc2c2c7e834ba1",
    ),
    # A dusk seascape: the band between the lower title rule (~0.57) and the
    # Ochorus wordmark on the water (~0.88) is pure sunset over sea — sky
    # gradient into the sun's glow, no words. Full-bleed photo, so inset 0.02.
    "the-masters-indwelling": Ground(0.58, 0.83, 0.02, 1.12, sky=0.30,
        source="389d6f2248dd21120d79be7def954bebe8ed895a93b0517eefa45e6ee8715949",
    ),
    # The title and byline fill the top and middle over two jumping figures; the
    # words-free picture is the band BELOW the title (~0.56) and above the Ochorus
    # mark at the foot (~0.86) — wet sand, the sunset's reflection and the lower
    # silhouettes. inset 0.05 clears the cover's white hairline frame; the band is
    # a silhouette against a sunset, so a shallow sky extension (0.22) keeps the
    # figures from blurring up into the sky, and a slight lift carries white type.
    "the-person-and-work-of-the-holy-spirit": Ground(0.41, 0.82, 0.10, 1.00, foot=0.45,
        source="854342772afb4da0ac470fdc3b92b253794051942e82bde23a3681388c7bab60",
    ),
    # The staircase and title fill the middle; the words-free picture is the
    # luminous band ABOVE the title — the radiant gate, the cross and the sunlit
    # clouds — from just inside the frame (~0.05) to just above "The Secret of"
    # (~0.26). The band is very bright (a central light-shaft), so lift 0.5 pulls
    # the sky down to a teal-gold dusk that carries white type (scrim 0.60); the
    # top is cloud, so a shallow sky extension.
    "the-secret-of-guidance": Ground(0.05, 0.26, 0.10, 0.5, sky=0.28,
        source="a990801a9928f654ed2da0760f6d7c0a64d974e24d72d3ff9485fc05ac4ddfc6",
    ),
    "the-unselfishness-of-god": Ground(0.44, 0.74, 0.09, 1.15, sky=0.15,
        erase=(Erase(0.15, 0.30, 0.85, 0.47),),
        source="da76ca7d2a047bac2463d0ab58af54f40d987ce0bf5127001d102d553f8f4078",
    ),
}

#: ``DESIGNED`` re-indexed by slug — the key every OTHER cover registry uses
#: (``CURATED``, ``emblem_for_book``, ``art_url``, ``cover_path``), so a caller
#: holding a slug does not have to guess at an extension to ask a question here.
#: Two of these covers are ``.png`` and twenty-five are ``.jpg``, which is
#: exactly the detail a second copy gets wrong the first time one is replaced.
#:
#: A re-index, not a second source of truth: every ``DESIGNED`` key is
#: ``/covers/<slug>.<ext>`` and the stems are unique.
#: Only covers directly under ``/covers/`` are indexed. A translated edition is
#: allowed designed artwork of ITS own one day, at ``/covers/<lang>/<slug>.<ext>``
#: (two gates say so explicitly), and that file's stem is the same slug — so
#: indexing it here would let ``/covers/sw/humility-2.jpg`` silently win the key
#: belonging to ``/covers/humility-2.jpg`` and hand every consumer the wrong
#: cover. ``test_designed_covers_index_cleanly`` fails on a collision rather
#: than letting one entry quietly replace another.
DESIGNED_BY_SLUG: dict[str, str] = {
    url.removeprefix("/covers/").rsplit(".", 1)[0]: url
    for url in DESIGNED
    if "/" not in url.removeprefix("/covers/")
}


#: Works whose ENGLISH edition wears its derived ground too, with its title set
#: by ``BookCover``, instead of the designed cover (2026-10-29, at the founder's
#: request to redo the low-resolution designed covers).
#:
#: These designed covers survive only at the thumbnail size the old WordPress
#: site served (424x600 or 443x668), and no larger original exists anywhere the
#: repo can reach: ochorus.com is this app now, and the history holds only the
#: machine twins. At that size the words baked into the pixels are what read
#: soft, on a phone first. The translations already wore the same photograph
#: with live type, which is sharp at any size, so English now does too. The
#: designed file is NOT retired: it stays registered and frozen above, as the
#: source ``build_derived_grounds`` cuts the ground from, and replacing it with
#: a real high-resolution original later is still the two-line diff (and
#: dropping the work from this set puts English back on it).
#:
#: `humility-2` sits here too but wears a museum painting
#: (`curated_art.CURATED_GROUND`) rather than its crop, which stretched a strip
#: of the 443px original into visible banding (2026-11-01).
#:
#: Left on their designed covers: ``baptism-with-the-holy-spirit`` and
#: ``prayer-the-pulse-of-life`` (their designed file IS the English twin path,
#: ``/covers/<slug>.png``), ``the-inner-chamber`` (no croppable picture; its
#: ground is a museum painting, which would change the book, not sharpen it),
#: ``the-secret-of-guidance`` (568x852, effectively full size).
#:
#: The nine English young-reader covers joined on 2026-11-29 (cover ideas #2
#: and #23, approved by the founder): full-size, but an older generation, with
#: an OCHORUS text wordmark where every other cover carries the lockup, while
#: their own translations already wore the painting with live type and the
#: edition ribbon. Their files stay frozen as the source of the crop. The five
#: of them that are Straight Talk books (``*-teens``) left this tier on
#: 2026-12 for the series' own drawn ground (`curated_art.ORIGINAL_GROUND`);
#: their designed files stay frozen and unworn.
ENGLISH_ON_GROUND: frozenset[str] = frozenset({
    "a-retrospect-children",
    "amanda-smith-autobiography-children",
    "pilgrims-progress-children",
    "the-life-of-trust-children",
    "clothed-with-strength-and-dignity",
    "feasting-at-the-table",
    "godliness",
    "he-holds-my-tomorrows",
    "humility-2",
    "jesus-himself-2",
    "lord-teach-us-to-pray-2",
    "men-and-women-who-gave-everything-2",
    "men-of-prayer-2",
    "men-who-moved-heaven",
    "men-who-tended-the-flock-2",
    "purity-of-heart",
    "rise-up-men-of-god-2",
    "soar-like-the-eagle-3",
    "stepping-stones-2",
    "talks-to-the-farmer",
    "the-christians-secret-of-a-happy-life-4",
    "the-god-of-all-comfort",
    "the-key-in-my-hand",
    "the-masters-indwelling",
    "the-person-and-work-of-the-holy-spirit",
    "the-unselfishness-of-god",
    "women-who-moved-heaven-2",
})

def is_designed(cover_url: str) -> bool:
    """Is this URL a registered hand-made cover — one no tool may rewrite?

    Asked by ``ensure_og_twin`` before it writes. Not a guess from the
    extension: a ``.png`` under ``/covers/`` is a designed cover for two works
    and a generated og twin for thirty, and only the registry can tell those
    apart.
    """
    return cover_url in DESIGNED


def digest(path: Path) -> str:
    """The SHA-256 of a file, as ``DESIGNED`` records it."""
    return hashlib.sha256(path.read_bytes()).hexdigest()
