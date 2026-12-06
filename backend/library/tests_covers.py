"""Cover art: the ink-safe plate, the emblem, generated covers, curated art.

Moved out of the 6,500-line library/tests.py so a domain can be run — and
edited — on its own.
"""

import re
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from .models import (
    Author,
    Book,
)


class PlateMaterialTests(SimpleTestCase):
    """The ribbing that gives a generated plate a surface, and its one rule.

    `ink_safe` promises white type at the byline clears AA against this ground,
    and it computes that from the FLAT colour — the only thing it can see. So a
    material that lightens any pixel breaks the promise exactly where there is
    no headroom: on a plate already floored to 4.5:1. Measured on the library's
    floored colours, a symmetric `mix-blend-mode: overlay` grain took the worst
    pixel from 4.58 to 4.12 — below AA — at the faintest strength tried.

    Black at a low alpha cannot do that: white ink on a darker ground is higher
    contrast, never lower. These hold the drawing to that, because the failure
    is invisible — a lightening material looks like a nicer texture and quietly
    costs a book its contrast floor.
    """

    def _pattern(self, svg):
        """The one grain pattern, or a failure naming what it found instead."""
        found = re.findall(r"<pattern\b.*?</pattern>", svg, re.S)
        self.assertEqual(len(found), 1, f"expected one pattern, found {len(found)}")
        return found[0]

    def test_the_material_is_black_and_nothing_but_black(self):
        from library.covers import build_ground

        tile = self._pattern(build_ground("#7a2740"))
        fills = re.findall(r'fill="([^"]+)"', tile)
        self.assertEqual(
            fills,
            ["black"],
            "the tile paints something other than black, so it can lighten a pixel "
            "and break the contrast floor ink_safe computed from the flat plate",
        )
        # A tile that painted its whole area would be a flat wash, not a rib —
        # and the transparent remainder is half of why this can only subtract.
        rib = re.search(r'<rect[^>]*width="([\d.]+)"[^>]*height="([\d.]+)"', tile)
        period = re.search(r'<pattern[^>]*width="([\d.]+)"', tile)
        self.assertLess(
            float(rib.group(1)),
            float(period.group(1)),
            "the rib fills the tile, so the material is a flat darkening",
        )
        opacity = float(re.search(r'opacity="([\d.]+)"', tile).group(1))
        self.assertTrue(0 < opacity < 1, f"opacity {opacity} is not a partial ink")

    def test_the_material_holds_no_lightening_primitive(self):
        from library.covers import build_ground

        svg = build_ground("#7a2740")
        # A blend mode is exactly the mechanism by which a black layer ends up
        # lightening a pixel — `overlay` is what made the first attempt look
        # right and measure wrong. A filter could do it too (an `feComposite`
        # in arithmetic, an `feBlend` in screen), and a ground has no other use
        # for one, so neither may appear at all.
        self.assertNotIn("mix-blend-mode", svg)
        self.assertNotIn("<filter", svg)
        self.assertNotIn("feBlend", svg)
        self.assertNotIn("feComposite", svg)

    def test_the_material_rect_paints_nothing_of_its_own(self):
        from library.covers import build_ground

        # A paint reference that does not resolve is an error, and a dropped
        # reference falls to SVG's initial fill, which is BLACK across the whole
        # plate. Either way every generated cover breaks at once — and breaks
        # green, because no other gate looks at this element. The `none`
        # fallback degrades it to the flat plate instead.
        rect = re.search(r"<rect[^>]*url\(#grain\)[^>]*>", build_ground("#7a2740"))
        self.assertIsNotNone(rect, "the ground no longer references the material")
        self.assertIn(
            'fill="url(#grain) none"',
            rect.group(0),
            "no paint fallback, so a broken reference paints the plate black",
        )

    def test_a_plate_is_byte_identical_when_rebuilt(self):
        from library.covers import build_ground

        # The plates are committed files. Anything per-run in the material would
        # rewrite all eighteen on every regeneration and bury a real change.
        for color in ("#7a2740", "#4a7ac8", "#8ab04a"):
            with self.subTest(color=color):
                self.assertEqual(build_ground(color), build_ground(color))


class InkSafePlateTests(SimpleTestCase):
    """The legibility floor under every generated plate.

    White type on a coloured plate is the house style across both cover tiers,
    so when a plate colour is too pale the colour has to yield, not the ink. The
    numbers below are the library's real ones: 8 of 45 plate colours failed AA
    on the 23px author line, worst at 2.81:1.
    """

    PALE = ["#ca8d21", "#4996a2", "#2f9e44", "#987952", "#987652", "#ffffff"]
    ALREADY_LEGIBLE = ["#3b5bdb", "#1864ab", "#7a5c48", "#14532d", "#000000"]

    def test_pale_plates_are_darkened_until_the_byline_passes(self):
        from library.covers import AUTHOR_MIN_CONTRAST, author_ink_contrast, ink_safe

        for color in self.PALE:
            with self.subTest(color=color):
                self.assertLess(author_ink_contrast(color), AUTHOR_MIN_CONTRAST)
                self.assertGreaterEqual(
                    author_ink_contrast(ink_safe(color)), AUTHOR_MIN_CONTRAST
                )

    def test_legible_plates_are_returned_untouched(self):
        from library.covers import ink_safe

        # The floor must be a no-op on 37 of the library's 45 plate colours, or
        # it would rewrite artwork it has no business rewriting.
        for color in self.ALREADY_LEGIBLE:
            with self.subTest(color=color):
                self.assertEqual(ink_safe(color), color)

    def test_hue_survives_the_floor(self):
        from library.covers import ink_safe

        # Scaling channels, not moving through HLS: a green plate comes back a
        # deeper green. Ratios between channels are what carry the hue.
        darkened = ink_safe("#2f9e44")
        original = (0x2F, 0x9E, 0x44)
        got = tuple(int(darkened[i : i + 2], 16) for i in (1, 3, 5))
        self.assertLess(got[0], original[0])
        self.assertAlmostEqual(got[1] / got[0], original[1] / original[0], delta=0.08)
        self.assertAlmostEqual(got[2] / got[0], original[2] / original[0], delta=0.08)

    def test_blank_and_malformed_colours_fall_back_to_the_house_blue(self):
        from library.covers import ink_safe

        for value in ["", None, "#zzz", "not-a-colour"]:
            with self.subTest(value=value):
                self.assertEqual(ink_safe(value), "#3b5bdb")

    def test_the_drawn_plate_uses_the_floored_colour(self):
        from library.covers import build_ground

        # The floor is only worth anything if build_ground actually applies it.
        svg = build_ground("#ca8d21")
        self.assertIn('stop-color="#956818"', svg)
        self.assertNotIn('stop-color="#ca8d21"', svg)


class CoverEmblemTests(SimpleTestCase):
    """The device that stops a shelf of generated plates reading as wallpaper.

    105 of the library's 153 editions wear a generated plate. The colour varies
    per book but the COMPOSITION doesn't, so a grid of them is twelve coloured
    slabs with nothing to tell one from another at a glance. The emblem is a
    second variable, and it is the book's own — the drawing its topic already
    wears on the topics shelf.
    """

    def test_a_book_wears_its_topics_emblem(self):
        from library.covers import emblem_for_book

        self.assertEqual(emblem_for_book("prevailing-prayer"), "praying-hands")
        self.assertEqual(emblem_for_book("confessions"), "laurel-tome")
        self.assertIsNone(emblem_for_book("a-book-in-no-topic"))

    def test_the_topic_seed_stays_the_source_of_which_books_a_topic_holds(self):
        """One list of shelf members, read by the seed AND by the generator.

        `covers.py` is deliberately Django-free — the curation scripts import it
        as a plain module — so it cannot import `seed_topics`, which pulls in
        `django.core.management`. The membership therefore lives in
        `library/topic_seed.py`, which both import. This fails if a copy is
        introduced: an emblem drawn from a second list would be right until the
        day someone edits only one of them.
        """
        from library.management.commands import seed_topics
        from library.topic_seed import TOPICS

        self.assertIs(seed_topics.TOPICS, TOPICS)

    def test_the_emblem_lands_in_the_band_the_type_reserves(self):
        """The emblem lands in the band, centred, at the size the band allows.

        It used to be fitted instead: the band between the last line of type and
        the lockup was measured and the drawing sized to what was left, because
        a four-line title pushed the type 52 units further down than a one-line
        one. Nothing in this module knows where the type ends any more — the
        browser wraps it — so the band is reserved on both sides instead.

        That the CSS reserves the SAME band is checked by `coverBand.test.ts`,
        which reads the constants below and converts them; asserting it here
        would only restate the arithmetic that defines them.
        """
        import re

        from library.covers import _EMBLEM_BOTTOM, _EMBLEM_TOP, build_ground

        found = re.search(
            r'<g transform="translate\((\d+) (\d+)\) scale\(([\d.]+)\)"',
            build_ground("#0b7285", "praying-hands"),
        )
        left, top, scale = int(found.group(1)), int(found.group(2)), float(found.group(3))
        size = scale * 48  # every emblem is drawn on a 48x48 canvas

        self.assertEqual(top, _EMBLEM_TOP)
        self.assertEqual(top + size, _EMBLEM_BOTTOM)
        self.assertEqual(left, (600 - size) / 2, "emblem is not centred on the plate")

    def test_a_plate_without_an_emblem_is_unchanged(self):
        """A book in no topic, or one whose emblem the API image is missing,
        gets the plate it had — not a broken one, and not a shifted one."""
        from library.covers import build_ground

        self.assertEqual(
            build_ground("#0b7285"),
            build_ground("#0b7285", emblem="not-an-emblem"),
        )


class GeneratedCoverTests(TestCase):
    """The two invariants of the cover generator.

    Both of these were real defects, not hypotheticals: covers were written to
    one path per SLUG while the loop ran over every language row, so the last
    language processed overwrote the rest and every locale served the same
    (English) cover under a translated title.
    """

    def setUp(self):
        self.author = Author.objects.create(slug="am", name="Andrew Murray")

    def _book(self, language, title, cover_url=""):
        return Book.objects.create(
            slug="waiting-on-god",
            language=language,
            title=title,
            author=self.author,
            cover_url=cover_url,
            cover_color="#2f6f6b",
        )

    def test_each_language_gets_its_own_cover_path(self):
        from library.management.commands.generate_covers import cover_path

        # English keeps the historic path so the covers already live don't 404.
        self.assertEqual(cover_path("waiting-on-god", "en")[0], "/covers/waiting-on-god.svg")
        self.assertEqual(cover_path("waiting-on-god", "es")[0], "/covers/es/waiting-on-god.svg")
        self.assertEqual(cover_path("waiting-on-god", "ar")[0], "/covers/ar/waiting-on-god.svg")

    def test_artwork_is_never_overwritten_even_with_force(self):
        """--force means "redraw the generated ones", never "replace the art"."""
        from library.management.commands.generate_covers import is_generated

        self.assertFalse(is_generated("/covers/godliness.jpg"))
        self.assertFalse(is_generated("/covers/baptism.png"))
        self.assertTrue(is_generated("/covers/all-of-grace.svg"))
        self.assertTrue(is_generated(""))

    def test_a_ground_carries_no_words(self):
        """The whole point of the tier, and the thing that can regress quietly.

        The generator used to composite the byline, the title, the rule and the
        subtitle into the file, which is why it could only ever set them in a
        font the device already had — an `<img>`-rendered SVG cannot reach the
        page's webfonts, so every cover in the library came out in Georgia. A
        stray `<text>` node here would put a second, worse-set title under the
        one `BookCover` draws, in the wrong language on seven locales out of
        eight.
        """
        from library.covers import build_ground

        svg = build_ground("#8a4b1f", "praying-hands")
        self.assertNotIn("<text", svg)
        self.assertNotIn("font-family", svg)


class CuratedArtFetchTests(SimpleTestCase):
    """A half-downloaded painting must not be mistaken for a whole one.

    `build_curated_covers` caches museum originals under `.cache/` and decides
    it already has one with `raw.exists()` — nothing downstream re-reads the
    bytes. So a transfer that dies mid-stream used to leave a truncated JPEG
    that every later run accepted as the painting, cropped, and committed.

    Not hypothetical: it happened while curating this batch. The Met connection
    dropped and left a 163 KB `met-437975.orig.jpg` with no end-of-image marker,
    which the next run would have shipped as Spurgeon's cover.
    """

    def test_an_interrupted_download_leaves_no_file_behind(self):
        from library.management.commands import build_curated_covers as cmd

        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "painting.orig.jpg"

            # A response that yields some bytes and then dies, which is what a
            # dropped connection looks like from up here.
            def die_partway(src, dst, *a, **kw):
                dst.write(b"\xff\xd8" + b"x" * 4096)
                raise BrokenPipeError(32, "Broken pipe")

            with (
                mock.patch.object(cmd.urllib.request, "urlopen", mock.MagicMock()),
                mock.patch.object(cmd.shutil, "copyfileobj", die_partway),
            ):
                with self.assertRaises(BrokenPipeError):
                    cmd._fetch("https://example.invalid/x.jpg", dest)

            # Nothing at all: not the truncated download the cache would trust
            # as the finished painting, and not the `.part` scratch either.
            self.assertEqual(
                [q.name for q in Path(td).iterdir()],
                [],
                "an interrupted download left a file behind",
            )


class AicImageWidthTests(SimpleTestCase):
    """The IIIF server 403s a width it would have to upscale to, so
    `_aic_image_url` asks for min(1686, the original's width) — Doré's
    Alpine Scene (1504 wide) could not be fetched at a fixed 1686."""

    def _url(self, thumbnail):
        from library.curated_art import Artwork
        from library.management.commands import build_curated_covers as cmd

        record = {"data": {"is_public_domain": True, "image_id": "abc", "thumbnail": thumbnail}}
        art = Artwork("aic", 1, "A", "T", "1900", "why")
        with mock.patch.object(cmd, "_json", return_value=record), mock.patch.object(cmd, "_verify"):
            return cmd._aic_image_url(art)

    def test_a_wide_original_is_asked_for_at_1686(self):
        self.assertIn("/full/1686,/", self._url({"width": 4000}))

    def test_a_narrower_original_is_asked_for_at_its_own_width(self):
        self.assertIn("/full/1504,/", self._url({"width": 1504}))

    def test_an_unknown_width_falls_back_to_1686(self):
        self.assertIn("/full/1686,/", self._url(None))

    def test_an_original_narrower_than_the_cover_is_refused(self):
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            self._url({"width": 480})


class CuratedArtTests(TestCase):
    """Guards on the curated-artwork manifest (library/curated_art.py)."""

    def test_susanna_wesley_biography_wears_a_landscape_not_a_portrait(self):
        """A biography's cover must never be a portrait: a face reads as a
        likeness OF the subject, and every period candidate was a DIFFERENT
        real woman. Susanna Wesley was long left on a plate for exactly that
        reason; she now wears a wordless landscape (Hobbema), which claims no
        likeness. Guard the KIND of art, not her absence — swap her to a
        portrait and this fails. (The manifest-wide grep in
        test_no_curated_cover_is_a_portrait_of_its_subject backs this up.)"""
        from library.curated_art import CURATED

        art = CURATED.get("susanna-wesley-clarke")
        self.assertIsNotNone(art, "Susanna Wesley's biography should wear curated art")
        self.assertNotIn("portrait", art.title.lower())

    def test_every_entry_records_its_provenance_and_reason(self):
        # BOTH curated tiers. `CURATED_GROUND` carries the same museum object
        # under the same licence and is shown to readers the same way; the only
        # difference is which editions wear it. An entry there with no receipt
        # is the same defect, so it is the same gate.
        from library.curated_art import CURATED, CURATED_GROUND, SOURCES

        for slug, art in {**CURATED, **CURATED_GROUND}.items():
            with self.subTest(slug=slug):
                # The id is only meaningful with the collection it belongs to —
                # two museums number their objects independently.
                self.assertIn(art.source, SOURCES, "unknown collection")
                self.assertGreater(art.object_id, 0, "needs an object id as the licence receipt")
                self.assertTrue(art.artist.strip())
                self.assertTrue(art.title.strip())
                # `why` is not decoration: it's what stops the next person
                # swapping in a prettier painting that means nothing.
                self.assertTrue(art.why.strip())
                # A focus outside 0..1 asks for a window off the edge of the
                # picture. Pillow's `crop` does not raise on that — it pads with
                # black — so the cover would ship with a bar down one side and
                # nothing anywhere would have failed.
                self.assertGreaterEqual(art.focus, 0.0, "focus is a fraction of the overflow")
                self.assertLessEqual(art.focus, 1.0, "focus is a fraction of the overflow")
                # An inset of half a side or more leaves nothing to crop.
                self.assertGreaterEqual(art.inset, 0.0, "inset is a fraction of each side")
                self.assertLess(art.inset, 0.25, "inset trims a mat, not the painting")

    def test_focus_moves_the_crop_window_along_the_overflowing_axis(self):
        """`focus` has to change PIXELS, not just be stored.

        The crop is the one place a curated painting is decided, and it reads
        `focus` through two layers — the manifest entry, then the cache key. Get
        either wrong and the value is inert: the entry keeps its number, the
        command reports success, and every cover is still a centre crop. That is
        a defect with no symptom, so this asserts the thing itself by cropping a
        picture whose left and right halves differ and reading the result back.
        """
        from PIL import Image

        from library.management.commands.build_curated_covers import CACHE, _crop_3x4

        CACHE.mkdir(parents=True, exist_ok=True)
        # Twice as wide as 3:4 needs, so a third of the width is thrown away and
        # the two ends are far apart. Left half red, right half blue.
        source = Image.new("RGB", (2400, 800), (200, 40, 40))
        source.paste(Image.new("RGB", (1200, 800), (40, 40, 200)), (1200, 0))
        written = []
        try:
            with tempfile.TemporaryDirectory() as td:
                src = Path(td) / "s.png"
                source.save(src)
                seen = {}
                for focus in (0.0, 0.5, 1.0):
                    out = _crop_3x4(src, "focus-selftest", focus)
                    written.append(out)
                    with Image.open(out) as im:
                        self.assertEqual(im.size, (600, 800))
                        seen[focus] = im.getpixel((300, 400))
            # Left edge is in the red half, right edge in the blue half. The
            # centre sits on the seam, so it is asserted only to differ from the
            # ends rather than to be a particular colour.
            self.assertGreater(seen[0.0][0], seen[0.0][2], "focus=0 should take the LEFT (red) end")
            self.assertGreater(seen[1.0][2], seen[1.0][0], "focus=1 should take the RIGHT (blue) end")
            self.assertNotEqual(seen[0.0], seen[1.0], "focus changed nothing at all")
        finally:
            for path in written:
                path.unlink(missing_ok=True)

    def test_a_scan_too_small_for_the_plate_is_refused(self):
        """A thumbnail-sized scan must not be enlarged into a soft cover."""
        from django.core.management.base import CommandError
        from PIL import Image

        from library.management.commands.build_curated_covers import CACHE, _crop_3x4

        CACHE.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s.png"
            Image.new("RGB", (900, 700), (90, 90, 90)).save(src)
            with self.assertRaisesRegex(CommandError, "too small"):
                _crop_3x4(src, "small-selftest", 0.5)
        self.assertFalse(any(CACHE.glob("small-selftest.*")), "nothing is cached")

    def test_inset_cuts_the_mat_off_every_side(self):
        """`inset` has to remove a black mat the photograph carries, not just
        be stored — and an entry without one must keep its old recipe."""
        from PIL import Image

        from library.curated_art import Artwork, crop_recipe
        from library.management.commands.build_curated_covers import CACHE, _crop_3x4

        art = Artwork("met", 1, "a", "t", "y", "w")
        self.assertEqual(crop_recipe(art), "met-1@0.50", "a zero inset must not move old recipes")
        self.assertEqual(crop_recipe(art._replace(inset=0.05)), "met-1@0.50~0.05")

        CACHE.mkdir(parents=True, exist_ok=True)
        # A 3:4 grey painting inside a 10% black mat on every side.
        source = Image.new("RGB", (750, 1000), (0, 0, 0))
        source.paste(Image.new("RGB", (600, 800), (150, 150, 150)), (75, 100))
        written = []
        try:
            with tempfile.TemporaryDirectory() as td:
                src = Path(td) / "s.png"
                source.save(src)
                plain = _crop_3x4(src, "inset-selftest", 0.5)
                trimmed = _crop_3x4(src, "inset-selftest", 0.5, 0.1)
                written += [plain, trimmed]
                self.assertNotEqual(plain, trimmed, "inset must be in the cache key")
                with Image.open(plain) as im:
                    self.assertLess(max(im.getpixel((300, 2))), 30, "the mat is there without inset")
                with Image.open(trimmed) as im:
                    for xy in ((2, 2), (300, 2), (300, 797), (597, 400)):
                        self.assertGreater(min(im.getpixel(xy)), 100, f"mat left at {xy}")
        finally:
            for path in written:
                path.unlink(missing_ok=True)

    def test_glow_lights_the_crop_and_moves_the_recipe(self):
        """`glow` has to lighten pixels where it is laid, enter the recipe (so a
        changed glow redraws), and be in the cache key (so it is not served the
        unlit crop)."""
        from PIL import Image

        from library.curated_art import Artwork, crop_recipe
        from library.management.commands.build_curated_covers import CACHE, _crop_3x4

        pool = (0.5, 0.5, 0.6, 0.3, 0.8)
        art = Artwork("met", 1, "a", "t", "y", "w")
        self.assertEqual(crop_recipe(art._replace(glow=(pool,))), "met-1@0.50+0.50,0.50,0.60,0.30,0.80")

        CACHE.mkdir(parents=True, exist_ok=True)
        written = []
        try:
            with tempfile.TemporaryDirectory() as td:
                src = Path(td) / "s.png"
                Image.new("RGB", (600, 800), (40, 40, 40)).save(src)
                plain = _crop_3x4(src, "glow-selftest", 0.5)
                lit = _crop_3x4(src, "glow-selftest", 0.5, 0.0, (pool,))
                written += [plain, lit]
                self.assertNotEqual(plain, lit, "glow must be in the cache key")
                with Image.open(plain) as a, Image.open(lit) as b:
                    self.assertGreater(sum(b.getpixel((300, 400))), sum(a.getpixel((300, 400))) + 300)
                    self.assertLess(abs(sum(b.getpixel((5, 5))) - sum(a.getpixel((5, 5)))), 15, "lit outside the pool")
        finally:
            for path in written:
                path.unlink(missing_ok=True)

    def test_every_source_can_actually_be_fetched(self):
        """A source in the manifest with no fetcher is a build that dies on a
        re-run, months after the entry was added and by someone else."""
        from library.curated_art import CURATED, CURATED_GROUND
        from library.management.commands.build_curated_covers import FETCHERS

        for slug, art in {**CURATED, **CURATED_GROUND}.items():
            with self.subTest(slug=slug):
                self.assertIn(art.source, FETCHERS, f"no fetcher for {art.source!r}")

    def test_wikidata_inception_reads_as_a_credit_year(self):
        """Wikidata dates are structured; the credit is the collection's words.
        `_verify` compares the two exactly, so the translation has to be exact."""
        from library.management.commands.build_curated_covers import _wd_year

        def inception(precision, circa=False):
            claim = {"mainsnak": {"snaktype": "value", "datavalue": {"value": {
                "time": "+1670-00-00T00:00:00Z", "precision": precision}}}}
            if circa:
                claim["qualifiers"] = {"P1480": [{"snaktype": "value", "datavalue": {
                    "value": {"id": "Q5727902"}}}]}
            return {"P571": [claim]}

        self.assertEqual(_wd_year(inception(9)), "1670")
        self.assertEqual(_wd_year(inception(8)), "1670s")
        self.assertEqual(_wd_year(inception(9, circa=True)), "c. 1670")
        self.assertEqual(_wd_year(inception(7)), "", "a century is not a year")
        self.assertEqual(_wd_year({}), "")

    def test_no_painting_is_given_to_two_works(self):
        """One museum object, one work. A painting is chosen for what it says
        about ONE book, and two books wearing it read as the same book on a
        shelf. It happened once and stood unnoticed for weeks: #1771 gave
        `spurgeon-on-prayer` the Achenbach `till-he-come` had worn since #1027,
        on the same author's shelf, and every gate stayed green."""
        from library.curated_art import CURATED, CURATED_GROUND

        seen: dict[tuple[str, int], str] = {}
        for slug, art in {**CURATED, **CURATED_GROUND}.items():
            key = (art.source, art.object_id)
            with self.subTest(slug=slug):
                self.assertIsNone(
                    seen.get(key),
                    f"{art.source} {art.object_id} ({art.title}) is already "
                    f"`{seen.get(key)}`'s painting — pick another",
                )
            seen.setdefault(key, slug)

    def test_no_painter_is_on_more_than_three_works(self):
        """At most three works per painter — `coverWall.PAINTER_CAP`, which the
        admin cover wall only FLAGGED. A flag is advice, and advice drifted: by
        2026-10-15 George Inness was on seven covers, enough that a shelf of
        American landscapes read as one man's catalogue. Four of them were
        re-picked on 2026-10-30 and the cap became this gate. The cap counts
        `CURATED` and `CURATED_GROUND` together, as the wall does; painters
        whose name a collection spells two ways count apart, which errs toward
        passing, not failing."""
        import re
        from collections import Counter
        from pathlib import Path

        from library.curated_art import CURATED, CURATED_GROUND

        wall = (Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "coverWall.ts").read_text()
        cap = int(re.search(r"PAINTER_CAP = (\d+)", wall).group(1))
        works = Counter(art.artist for art in {**CURATED, **CURATED_GROUND}.values())
        over = {artist: n for artist, n in works.items() if n > cap}
        self.assertEqual(over, {}, f"a painter is on more than {cap} works — re-pick one")

    def test_the_three_cover_tiers_answer_the_two_questions_differently(self):
        """The tier predicates, exercised on a member of each.

        Written when `CURATED_GROUND` was still empty, and it stays patched
        rather than reaching for a real member now that it has two: what is
        being tested is the PREDICATES, and a test that names a live slug goes
        quietly vacuous the day someone moves that work to another tier — which
        is exactly what happened to the `DERIVED_GROUND` row below when
        `the-inner-chamber` left it.

        The answers are the tier, stated as a truth table:

            tier             shares a ground   English keeps its designed cover
            CURATED                yes                      no
            DERIVED_GROUND         yes                      yes
            CURATED_GROUND         yes                      yes
            (none of them)         no                       no

        Row three is the new one, and it is deliberately identical to row two:
        where the ground CAME FROM is the registries' business, not these
        predicates'. If those two rows ever stop matching, one of the five call
        sites is treating a painting differently from a crop for a reason that
        does not exist.
        """
        from unittest.mock import patch

        from library.covers import keeps_english_designed, shares_a_ground
        from library.curated_art import CURATED_GROUND, Artwork

        art = Artwork("met", 1, "A Painter", "A Painting", "1650", "because")
        with patch.dict(CURATED_GROUND, {"a-designed-work": art}, clear=True):
            for slug, shared, keeps in (
                ("waiting-on-god", True, False),        # CURATED
                ("the-secret-of-guidance", True, True),  # DERIVED_GROUND
                ("jesus-himself-2", True, False),       # ENGLISH_ON_GROUND
                ("a-designed-work", True, True),        # CURATED_GROUND
                ("a-work-in-no-tier-at-all", False, False),
            ):
                with self.subTest(slug=slug):
                    self.assertIs(shares_a_ground(slug), shared)
                    self.assertIs(keeps_english_designed(slug), keeps)

    def test_credit_names_the_artist_and_the_source(self):
        from library.curated_art import credit

        c = credit("confessions")
        self.assertIn("Géricault", c)
        self.assertIn("Metropolitan Museum", c)
        self.assertIsNone(credit("a-book-with-no-curated-art"))

        # A painting used as a GROUND is credited too — same museum object,
        # same licence, same reader looking at it. The serializer is what keeps
        # the credit off the English edition, which wears its designed cover:
        # it asks only for editions whose cover_url is under /covers/art/.
        from unittest.mock import patch

        from library.curated_art import CURATED_GROUND, Artwork

        art = Artwork("met", 1, "Jan van Goyen", "A River", "1646", "because")
        with patch.dict(CURATED_GROUND, {"a-designed-work": art}, clear=True):
            g = credit("a-designed-work")
            self.assertIn("van Goyen", g)
            self.assertIn("Metropolitan Museum", g)

    def test_the_credit_reaches_the_reader(self):
        """The book detail API must actually SERVE the credit.

        It used to live in the composited SVG's `<desc>`, where nothing
        surfaced it; the painting is now a plain image with the type drawn over
        it in HTML, so the API is the only route left. A `get_artwork_credit`
        method with no field declared beside it computes a value DRF never
        emits — which is exactly what shipped for a moment here, and no test
        would have noticed.
        """
        from library.serializers import BookDetailSerializer

        self.assertIn("artwork_credit", BookDetailSerializer.Meta.fields)
        author = Author.objects.create(slug="augustine", name="Augustine of Hippo")
        painted = Book.objects.create(
            slug="confessions", language="en", title="Confessions", author=author,
            cover_url="/covers/art/confessions.jpg",
        )
        self.assertIn("Géricault", BookDetailSerializer(painted).data["artwork_credit"])

        plain = Book.objects.create(
            slug="a-book-with-no-curated-art", language="en", title="Plain", author=author,
            cover_url="/covers/plain.jpg",
        )
        self.assertIsNone(BookDetailSerializer(plain).data["artwork_credit"])

        # The manifest lists the WORK, but an edition may carry designed artwork
        # of its own — the per-language gate deliberately allows it. Crediting a
        # painter for a cover this reader isn't looking at is worse than saying
        # nothing.
        own_cover = Book.objects.create(
            slug="confessions", language="es", title="Confesiones", author=author,
            cover_url="/covers/es/confessions.jpg",
        )
        self.assertIsNone(BookDetailSerializer(own_cover).data["artwork_credit"])


class CuratedCoversSurviveForceTests(TestCase):
    """`generate_covers --force` must not redraw the curated artwork.

    This is a real regression, observed in production on 2026-08-02: a --force
    run listed pilgrims-progress, the-reformed-pastor, waiting-on-god and the
    rest and rewrote them as plain typographic plates. It did no harm THERE
    (throwaway container, and cover_url was unchanged) — but the same command
    on a developer's machine overwrites the committed artwork, and the loss is
    committable without anyone noticing, because the file still exists and the
    page still renders.

    is_generated() cannot catch this on its own: curated covers are .svg too.
    """

    def setUp(self):
        self.author = Author.objects.create(slug="jb", name="John Bunyan")

    def test_a_curated_slug_is_skipped_even_with_force(self):


        from library.curated_art import CURATED

        slug = "pilgrims-progress"
        self.assertIn(slug, CURATED, "fixture assumes this slug is curated")
        Book.objects.create(
            slug=slug, language="en", title="The Pilgrim's Progress",
            author=self.author, cover_url=f"/covers/{slug}.svg", cover_color="#6b4b2a",
        )
        out = StringIO()
        call_command("generate_covers", "--force", "--dry-run", stdout=out)
        report = out.getvalue()
        self.assertNotIn(f"{slug}.svg", report, "curated cover was redrawn by --force")
        self.assertIn("kept 1 shared-ground", report)

    def test_a_derived_slug_is_skipped_too(self):
        """The same guard, for the other tier that wears a shared ground.

        A freshly translated derived edition is the case this protects. It
        arrives from `translate_book` carrying the dangling
        `/covers/<lang>/<slug>.svg` that command writes — `is_generated` is True
        for it — and `translate_book`'s own comment recommends running
        `generate_covers <slug>` next. Without the guard that draws the flat
        coloured plate the derived tier exists to replace, and commits an SVG
        that then hard-exits `build_cover_assets`.
        """


        from library.designed_covers import DERIVED_GROUND

        slug = "jesus-himself-2"
        self.assertIn(slug, DERIVED_GROUND, "fixture assumes this slug is derived")
        Book.objects.create(
            slug=slug, language="sw", title="Yesu Mwenyewe",
            author=self.author, cover_url=f"/covers/sw/{slug}.svg", cover_color="#634836",
        )
        out = StringIO()
        call_command("generate_covers", "--force", "--dry-run", stdout=out)
        report = out.getvalue()
        self.assertNotIn(f"{slug}.svg", report, "derived edition was given a plate")
        self.assertIn("kept 1 shared-ground", report)

    def test_an_uncurated_slug_is_still_redrawn(self):
        """The guard must not turn --force into a no-op for everything else."""


        from library.curated_art import CURATED

        # A slug this test INVENTS, rather than a real uncurated book. It used
        # to name `till-he-come`, which was a fine example right up until that
        # book was given a painting — at which point the test was asserting the
        # opposite of what it means, and failed for a reason that had nothing to
        # do with the guard it exists to check. Curating another book must not
        # be able to break this again.
        slug = "a-book-nobody-has-curated"
        self.assertNotIn(slug, CURATED)
        Book.objects.create(
            slug=slug, language="en", title="Uncurated",
            author=self.author, cover_url=f"/covers/{slug}.svg", cover_color="#333",
        )
        out = StringIO()
        call_command("generate_covers", "--force", "--dry-run", stdout=out)
        self.assertIn(f"{slug}.svg", out.getvalue())


class EditionInkRowTests(SimpleTestCase):
    """The scrim follows each edition's words, and the gate measures them there.

    A translated title wraps longer and lands lower: on Brave for God the
    Luganda and Swahili subtitles sat at y539-595, 20 of 26 editions set white
    type on pale art, and a gate measuring the English rows passed. So the band
    over the title block hangs off `.middle` (`covers.middle_band_alpha`), and
    each edition is measured at its own lines under its own band
    (`covers.painting_contrast`). These plant the failure it exists to catch.
    """

    # Swahili Brave for God 2 as the generator measured it: its subtitle lines,
    # and the `.middle` block the band hangs off.
    LOW_SUBTITLE = [(137, 539, 463, 567), (141, 567, 459, 595)]
    LOW_MIDDLE = (200, 595)

    def _ground(self):
        """A dark painting with one WHITE stripe, under the translated subtitle
        and clear of every fixed strip (subtitle 519-543, mark 664-747)."""
        from PIL import Image, ImageDraw

        from library.covers import H, W

        image = Image.new("RGB", (W, H), (20, 24, 30))
        ImageDraw.Draw(image).rectangle([0, 560, W, 600], fill=(255, 255, 255))
        return image

    def _edition(self, key="sw/planted"):
        return {
            "key": key,
            "rows": {"subtitle": self.LOW_SUBTITLE},
            "middle": self.LOW_MIDDLE,
            "subtitle": True,
        }

    def test_a_pale_ground_under_a_long_translated_subtitle_fails(self):
        from library.covers import painting_contrast

        # An English edition, its subtitle in the old strip: nothing wrong there.
        english = {
            "key": "planted",
            "rows": {"subtitle": [(93, 519, 507, 543)]},
            "middle": (284, 543),
            "subtitle": True,
        }
        got, bar, _ = painting_contrast(self._ground(), 0.3, "planted", [english])["subtitle"]
        self.assertGreaterEqual(got, bar)
        # The translation's own lines lie over the stripe, and it is found.
        got, bar, key = painting_contrast(
            self._ground(), 0.3, "planted", [english, self._edition()]
        )["subtitle"]
        self.assertLess(got, bar)
        self.assertEqual(key, "sw/planted")

    def test_the_band_goes_where_the_block_goes(self):
        from library.covers import _BAND_SUBTITLE, middle_band_alpha

        # At y580 the English block has ended and the band is fading; the
        # Swahili block ends at 595, so y580 is under its subtitle's darkest foot.
        self.assertLess(middle_band_alpha(580, (284, 543), True), 0.5)
        self.assertAlmostEqual(middle_band_alpha(580, self.LOW_MIDDLE, True), _BAND_SUBTITLE)
        # And nothing outside its shoulders.
        self.assertEqual(middle_band_alpha(40, self.LOW_MIDDLE, True), 0.0)
        self.assertEqual(middle_band_alpha(790, self.LOW_MIDDLE, True), 0.0)

    def test_the_halo_counts_and_only_by_its_floor(self):
        """The gate lays `cover_halo.HALO` over each line it measures: the
        least the halo darkens the paint beside a glyph. Counted, a line reads
        darker than the bands alone leave it — and by exactly that floor, so the
        tuner can lower a band only as far as the halo really carries."""
        from unittest import mock

        from PIL import Image

        from library import cover_halo
        from library.covers import _LINEAR, _inked, ink_contrast

        plate = Image.new("RGB", (600, 800), (200, 200, 200))
        rows = {"subtitle": [(100, 540, 500, 566)]}
        with_halo = ink_contrast(plate, "planted", rows)["subtitle"][0]
        with mock.patch.dict(cover_halo.HALO, {}, clear=True):
            bare = ink_contrast(plate, "planted", rows)["subtitle"][0]
        self.assertGreater(with_halo, bare)
        c = round(200 * (1 - cover_halo.HALO["subtitle"]))
        lum = lambda t: 0.2126 * t[0] + 0.7152 * t[1] + 0.0722 * t[2]  # noqa: E731
        expected = (lum([_inked(0.90)[c]] * 3) + 0.05) / (lum([_LINEAR[c]] * 3) + 0.05)
        self.assertAlmostEqual(with_halo, expected, places=2)

    def test_a_short_block_clamps_its_stops_as_a_browser_does(self):
        # A one-line block is shorter than the subtitle foot's ramp: those stops
        # fall before the top shoulder's last one, and CSS clamps a stop to the
        # one before it rather than reordering. The foot therefore starts where
        # the shoulder ends — which is what `middle_band_alpha` must say too.
        from library.covers import _BAND_SUBTITLE, middle_band_alpha

        self.assertAlmostEqual(middle_band_alpha(410, (400, 420), True), _BAND_SUBTITLE)
        self.assertEqual(middle_band_alpha(399 - 72, (400, 420), True), 0.0)

    def test_every_framed_edition_is_its_own_plate(self):
        from library.covers import painting_editions

        books = [
            {"slug": "planted", "language": "en", "cover_url": "/covers/art/planted.jpg"},
            {"slug": "planted", "language": "sw", "cover_url": "/covers/art/planted.jpg"},
            # A laid-out edition records nothing; a plate is not a painting.
            {"slug": "planted", "language": "ar", "cover_url": "/covers/art/planted.jpg"},
            {"slug": "plated", "language": "en", "cover_url": "/covers/plated.svg"},
        ]
        manifest = {
            "twins": {
                "planted": {"rows": {"title": [[118, 306, 482, 369]]}, "middle": [306, 369]},
                "sw/planted": {
                    "rows": {"subtitle": [list(b) for b in self.LOW_SUBTITLE]},
                    "middle": list(self.LOW_MIDDLE),
                },
                "ar/planted": {},
                "plated": {"rows": {"title": [[0, 700, 600, 800]]}, "middle": [700, 800]},
            }
        }
        editions = painting_editions(books, manifest)
        self.assertEqual(list(editions), ["planted"])
        self.assertEqual(
            [(e["key"], e["middle"], e["subtitle"]) for e in editions["planted"]],
            [("planted", (306, 369), False), ("sw/planted", self.LOW_MIDDLE, True)],
        )

    def test_a_measured_edition_is_measured_at_its_lines(self):
        from library.covers import ink_boxes

        boxes = {
            name: [box for n, box, _o, _b in ink_boxes("planted", self._edition()["rows"]) if n == name]
            for name in ("byline", "title", "subtitle", "mark")
        }
        # Title and subtitle at its own lines only — the English strips are
        # nowhere in particular on this cover, and no band is over them.
        self.assertEqual(boxes["subtitle"], self.LOW_SUBTITLE)
        self.assertEqual(boxes["title"], [])
        # The byline and the mark never move, so their strips always count.
        self.assertEqual(boxes["byline"], [(26, 102, 574, 130)])
        self.assertEqual(boxes["mark"], [(26, 664, 574, 747)])


class MiddleBandCssTests(SimpleTestCase):
    """The band in `cover-type.css` is the band `covers.scrimmed` measures.

    It is anchored to a box whose height varies, so both sides state it as the
    same STOPS, and `middle_band_alpha` evaluates them as a browser does. This
    compares the stylesheet with `middle_band_stops()` itself — not with a copy
    of its arithmetic — so changing either side without the other fails here:
    the contrast gate would otherwise go on measuring a band nobody ships.
    """

    CSS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "components" / "cover-type.css"

    def _rule(self, selector):
        css = self.CSS.read_text()
        match = re.search(r"\n" + re.escape(selector) + r" \{(.*?)\n\}", css, re.S)
        self.assertIsNotNone(match, f"{selector} is gone from cover-type.css")
        return match.group(1)

    def _stops(self, rule):
        out = []
        for alpha, pos in re.findall(r"rgb\(var\(--scrim-rgb, 0 0 0\) / ([\d.]+)\) ([^,\n]+?),?\n", rule):
            if pos == "0":
                out.append(("top", 0.0, float(alpha)))
            elif pos == "100%":
                out.append(("bottom", 0.0, float(alpha)))
            elif m := re.fullmatch(r"calc\(100% - ([\d.]+)cqw\)", pos):
                out.append(("bottom", float(m.group(1)), float(alpha)))
            else:
                out.append(("top", float(pos.removesuffix("cqw")), float(alpha)))
        return out

    def test_the_stylesheet_draws_the_stops_the_gate_measures(self):
        from library.covers import middle_band_stops

        base = ".cover-plate.over-art .cover-type .middle::after"
        sub = ".cover-plate.over-art.has-subtitle .cover-type .middle::after"
        for selector, subtitle in ((base, False), (sub, True)):
            want = [(a, float(c), float(al)) for a, c, al in middle_band_stops(subtitle)]
            self.assertEqual(self._stops(self._rule(selector)), want, selector)

    def test_the_band_reaches_its_shoulders_and_the_plate_edges(self):
        from library.covers import _BAND_FEATHER

        rule = self._rule(".cover-plate.over-art .cover-type .middle::after")
        self.assertIn(f"inset: -{_BAND_FEATHER}cqw calc(-1 * var(--type-pad-x));", rule)

    def test_the_band_is_never_opaque(self):
        from library.covers import middle_band_stops

        for subtitle in (False, True):
            self.assertLess(max(a for _p, _c, a in middle_band_stops(subtitle)), 0.9)


def _cover_assets():
    import importlib.util

    path = Path(__file__).resolve().parent.parent / "scripts" / "build_cover_assets.py"
    spec = importlib.util.spec_from_file_location("build_cover_assets", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CoverAssetPlanTests(SimpleTestCase):
    """A cover run for one work must not change another work's cover.

    `build_cover_assets` repoints EVERY edition row it disagrees with, and
    `paint_covers` runs it for whichever work is being painted — so any row
    where the generator and the committed fixture disagree turns up as a diff
    in an unrelated PR. That happened on 2026-10-10: the generator spelled
    "English" as `language == "en"`, moved the `en-modern` rows of
    `humility-2` and `the-inner-chamber` to the wordless ground, and the
    session painting a Spurgeon cover reverted them by hand.
    """

    def test_the_committed_fixture_is_what_the_generator_writes(self):
        repoints, _ = _cover_assets().plan()
        self.assertEqual(
            [(r.slug, r.language, r.current, r.wants) for r in repoints],
            [],
            "build_cover_assets would repoint these rows — the generator and the "
            "fixture disagree, so every cover run would rewrite them",
        )

    def test_every_english_edition_of_a_designed_work_keeps_its_cover(self):
        from unittest.mock import patch

        from library.covers import wears_designed_english
        from library.curated_art import CURATED_GROUND, Artwork

        art = Artwork("met", 1, "A Painter", "A Painting", "1650", "because")
        with patch.dict(CURATED_GROUND, {"a-designed-work": art}, clear=True):
            for slug, language, keeps in (
                ("a-designed-work", "en", True),
                ("a-designed-work", "en-modern", True),
                ("a-designed-work", "es", False),
                ("waiting-on-god", "en", False),  # CURATED: no designed cover
                ("waiting-on-god", "en-modern", False),
            ):
                with self.subTest(slug=slug, language=language):
                    self.assertIs(wears_designed_english(slug, language), keeps)

    def test_a_scoped_run_refuses_to_move_another_works_row(self):
        module = _cover_assets()
        other = module.Repoint(
            Path("x.json"), "another-work", "en-modern", "/covers/a.jpg", "/covers/art/a.jpg"
        )
        with (
            mock.patch.object(module, "plan", return_value=([other], set())),
            mock.patch.object(module, "persist_field") as persist,
            mock.patch.object(
                module, "book_editions", return_value=[(Path("x.json"), "my-work", "fr", {})]
            ),
            mock.patch("sys.argv", ["build_cover_assets.py", "--works", "my-work"]),
        ):
            with self.assertRaises(SystemExit) as caught:
                module.main()
        self.assertIn("another-work [en-modern]", str(caught.exception))
        persist.assert_not_called()

    def test_a_scoped_run_still_repoints_its_own_works(self):
        module = _cover_assets()
        mine = module.Repoint(
            Path("x.json"), "my-work", "fr", "/covers/fr/my-work.svg", "/covers/art/my-work.jpg"
        )
        with (
            mock.patch.object(module, "plan", return_value=([mine], set())),
            mock.patch.object(module, "persist_field") as persist,
            mock.patch.object(
                module, "book_editions", return_value=[(Path("x.json"), "my-work", "fr", {})]
            ),
            mock.patch("sys.argv", ["build_cover_assets.py", "--works", "my-work"]),
            mock.patch("builtins.print"),
            # `plan` is mocked to no sources, so the real write would replace the
            # committed tones.json with `{}` on every test run.
            mock.patch.object(module, "write_tones", return_value=False),
        ):
            module.main()
        persist.assert_called_once_with(Path("x.json"), "cover_url", "/covers/art/my-work.jpg")


class MedallionTests(SimpleTestCase):
    """A biography's portrait medallion (`library/medallions.py`): every entry
    is cut and listed, and what is on disk is what the table cuts today."""

    def test_every_medallion_is_cut_from_its_entry_and_listed(self):
        import re
        import sys
        from pathlib import Path

        from library.medallions import MEDALLIONS

        backend = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(backend / "scripts"))
        from build_medallions import OUT, TS, medallion_bytes

        on_disk = {p.stem for p in OUT.glob("*.webp")}
        self.assertEqual(on_disk, set(MEDALLIONS), "run `uv run python scripts/build_medallions.py`")
        listed = set(re.findall(r"^\t'([^']+)',$", TS.read_text(), re.M))
        self.assertEqual(listed, set(MEDALLIONS), "coverMedallions.ts disagrees with library/medallions.py")
        stale = [s for s, m in MEDALLIONS.items() if (OUT / f"{s}.webp").read_bytes() != medallion_bytes(m)]
        self.assertEqual(stale, [], "a medallion no longer matches its entry — re-run build_medallions.py")

    def test_the_withheld_portraits_stay_withheld(self):
        # Founder decision (2026-11): no photo of uncertain copyright on a cover.
        from library.medallions import MEDALLIONS

        for base in ("c-s-lewis-a-life", "corrie-ten-boom-a-life", "elisabeth-elliot-a-life"):
            for slug in (base, f"{base}-teens", f"{base}-children"):
                self.assertNotIn(slug, MEDALLIONS)


class InkMatchesGroundTests(SimpleTestCase):
    """Dark or light ink on a framed painting is a hand list (`INK_DARK`);
    this is the measurement that keeps the list honest (cover idea #27).

    It picks nothing. It fails when the list and the picture disagree: a
    dark-ink ground that is not pale where the title lands, or a pale ground
    set in white ink that nobody chose (`PALE_GROUND_WHITE_INK`)."""

    def _framed_grounds(self):
        import json

        from library.covers import OG_MANIFEST

        twins = json.loads(OG_MANIFEST.read_text())["twins"]
        art = OG_MANIFEST.parent / "art"
        for slug, twin in sorted(twins.items()):
            ground = art / f"{slug}.jpg"
            if "/" in slug or not (twin.get("layout") or "").startswith("framed"):
                continue
            if ground.is_file():
                yield slug, ground

    def test_ink_agrees_with_the_ground(self):
        from library.covers import (
            DARK_INK_FLOOR,
            INK_DARK,
            PALE_GROUND,
            PALE_GROUND_WHITE_INK,
            title_band_luminance,
        )

        dim, unchosen, seen, checked = [], [], set(), 0
        for slug, ground in self._framed_grounds():
            seen.add(slug)
            checked += slug in INK_DARK
            lum = title_band_luminance(ground)
            if slug in INK_DARK and lum < DARK_INK_FLOOR:
                dim.append(f"{slug} ({lum:.2f})")
            if (
                slug not in INK_DARK
                and lum >= PALE_GROUND
                and slug not in PALE_GROUND_WHITE_INK
            ):
                unchosen.append(f"{slug} ({lum:.2f})")
        self.assertGreater(checked, 10, "found no dark-ink grounds to measure")
        self.assertEqual(
            dim,
            [],
            f"set in dark ink but darker than {DARK_INK_FLOOR} behind the title — "
            "take it out of INK_DARK (both copies) or lighten the ground",
        )
        self.assertEqual(
            unchosen,
            [],
            f"paler than {PALE_GROUND} behind the title but set in white ink — "
            "move it to INK_DARK, or add it to covers.PALE_GROUND_WHITE_INK",
        )
        self.assertEqual(
            sorted(PALE_GROUND_WHITE_INK - seen),
            [],
            "PALE_GROUND_WHITE_INK names a work that is no longer a framed ground",
        )


class VolumeCoverFieldsTests(SimpleTestCase):
    """`translate_book` reads a new edition's cover name and series from its own
    words (`covers.volume_cover_fields`), so its cover is never the English
    series name over a long translated title."""

    def test_the_name_ends_the_title(self):
        from library.covers import volume_cover_fields

        self.assertEqual(
            volume_cover_fields(
                "tell-me-the-story", "Raconte-moi l’histoire – Livre 2 : Sortis d’Égypte", "", "Raconte-moi l’histoire"
            ),
            {"cover_title": "Sortis d’Égypte", "cover_byline": "Raconte-moi l’histoire"},
        )
        self.assertEqual(
            volume_cover_fields("they-were-young", "ወጣቶች ነበሩ – መጽሐፍ 1፦ የተጠሩ", "", "ወጣቶች ነበሩ")["cover_title"],
            "የተጠሩ",
        )

    def test_anchored_takes_the_subtitles_head(self):
        from library.covers import volume_cover_fields

        def name(subtitle):
            return volume_cover_fields("anchored", "Anchored – Book 1", subtitle, "Anchored")["cover_title"]

        self.assertEqual(name("Is It True? Who Am I? Honest questions"), "Is It True?")
        self.assertEqual(name("Est-ce vrai ? Qui suis-je ?"), "Est-ce vrai ?")
        self.assertEqual(name("Real Life: faith for the mind, the screen"), "Real Life")
        self.assertEqual(name("La vraie vie : la foi"), "La vraie vie")

    def test_learning_to_pray_with_is_named_by_its_subject(self):
        from library.covers import volume_cover_fields

        self.assertEqual(
            volume_cover_fields(
                "learning-to-pray-with", "Learning to Pray with George Müller", "", "Learning to Pray with"
            ),
            {"cover_title": "George Müller", "cover_byline": "Learning to Pray with"},
        )
        # A title that does not open with the English series leaves the name
        # for the translator, rather than setting the whole title as the name.
        self.assertEqual(
            volume_cover_fields("learning-to-pray-with", "Apprendre à prier avec George Müller", "", "Apprendre")[
                "cover_title"
            ],
            "",
        )

    def test_other_books_are_left_alone(self):
        from library.covers import volume_cover_fields

        self.assertEqual(volume_cover_fields("rooted", "Rooted – Book 1: Planted", "", "Rooted"), {})
