"""Downloadable editions (library/book_export.py): the EPUB endpoint and the
parts both formats share.

What these guard is shape — that a download is a readable EPUB, carries the
rights line and (for a machine translation) the review notice, and is only
served for an edition we have vetted. Whether it LOOKS right on a Kindle is a
human check on a device.
"""

from __future__ import annotations

import io
import tempfile
import zipfile
from pathlib import Path
from unittest import mock

from django.test import TestCase, override_settings
from lxml import etree

from . import book_export, export_policy
from .models import Author, Book, Chapter, Series

PILOT = frozenset({("pilot-book", "en")})


@override_settings(PUBLIC_SITE_URL="https://ochorus.test")
@mock.patch.object(export_policy, "EXPORT_EDITIONS", PILOT)
@mock.patch.object(book_export, "load_cover", lambda url: None)
class EpubTests(TestCase):
    def setUp(self):
        author = Author.objects.create(
            slug="a-writer", name="A. Writer", birth_year=1847, death_year=1929,
            bio="A. Writer was a pastor.\n\nHe wrote books.",
        )
        self.book = Book.objects.create(
            author=author, slug="pilot-book", language="en", title="Pilot & Book",
            publication_year=1890, about_html="<p>Why it matters.</p>",
        )
        Chapter.objects.create(
            book=self.book, order=1, title="First",
            body_html="<p>One&nbsp;line<br>and <i>another</i>.</p><blockquote><p>Q</p></blockquote>",
        )
        Chapter.objects.create(book=self.book, order=2, title="", body_html="<p>Two.</p>")

    def _get(self, slug="pilot-book", **headers):
        return self.client.get(f"/api/library/books/{slug}/download.epub", **headers)

    def _zip(self, response) -> zipfile.ZipFile:
        return zipfile.ZipFile(io.BytesIO(response.content))

    def test_serves_a_well_formed_epub(self):
        res = self._get()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "application/epub+zip")
        self.assertIn('filename="pilot-book.epub"', res["Content-Disposition"])
        z = self._zip(res)
        first = z.infolist()[0]
        # The spec: mimetype first, stored, exact bytes.
        self.assertEqual(first.filename, "mimetype")
        self.assertEqual(first.compress_type, zipfile.ZIP_STORED)
        self.assertEqual(z.read("mimetype"), b"application/epub+zip")
        for name in z.namelist():
            if name.endswith((".xhtml", ".opf", ".ncx", ".xml")):
                etree.fromstring(z.read(name))  # raises if not well-formed

    def test_a_chapter_ends_with_its_questions_then_their_answers(self):
        # A young readers' book (its series says so) asks first, answers apart.
        series = Series.objects.create(slug="stories", title="Stories", audience="young_readers")
        Book.objects.filter(pk=self.book.pk).update(series=series)
        Chapter.objects.filter(order=1).update(
            study_questions=[{"question": "Why run?", "answer": "To reach the <light>."}]
        )
        ch1 = self._zip(self._get()).read("OEBPS/chapter-001.xhtml").decode()
        etree.fromstring(ch1.encode())
        talk = ch1[ch1.index('<div class="talk">'):]
        self.assertLess(talk.index("Talk about it together"), talk.index("Why run?"))
        self.assertLess(talk.index("Why run?"), talk.index("Notes for grown-ups"))
        self.assertIn("To reach the &lt;light&gt;.", talk)
        # Chapter 2 has none, so no heading; the print edition says the same.
        self.assertNotIn("talk", self._zip(self._get()).read("OEBPS/chapter-002.xhtml").decode())
        printed = book_export.render_print_html(book_export.build_edition(self.book))
        self.assertEqual(printed.count('<div class="talk">'), 1)

    def test_the_voice_follows_the_readers_rule(self):
        # Slug suffix AND a trailing "(…)" in any language; a series for young
        # readers; else reflection — so a lookalike title is not a retelling.
        def voice(slug, title, audience=""):
            series = mock.Mock(audience=audience) if audience else None
            return book_export.question_voice(mock.Mock(slug=slug, title=title, series=series))

        self.assertEqual(voice("a-retrospect-children", "Rétrospective (Pour enfants)"), "young")
        self.assertEqual(voice("c-s-lewis-a-life-children", "C. S. Lewis (Para niños)"), "young")
        self.assertEqual(voice("all-of-grace-teens", "Tout par grâce (Pour ados)"), "teens")
        self.assertEqual(voice("divine-songs-for-children", "Divine Songs for Children"), "reflect")
        self.assertEqual(voice("rooted-1", "Rooted – Book 1", "young_readers"), "young")
        self.assertEqual(voice("faithful-with-little", "Faithful with Little"), "reflect")

    def test_any_other_book_answers_beneath_each_question(self):
        # An adult book reads like the sermon page: "Questions for reflection",
        # each answer straight after its question, not a children's heading.
        Chapter.objects.filter(order=1).update(
            study_questions=[{"question": "Why give?", "answer": "Because He gave."}]
        )
        printed = book_export.render_print_html(book_export.build_edition(self.book))
        self.assertIn("Questions for reflection", printed)
        self.assertNotIn("Talk about it together", printed)
        self.assertNotIn("Notes for grown-ups", printed)
        talk = printed[printed.index('<div class="talk">'):]
        self.assertLess(talk.index("Why give?"), talk.index("Because He gave."))

    def test_a_teens_edition_speaks_to_the_reader(self):
        Chapter.objects.filter(order=1).update(study_questions=[{"question": "Q?", "answer": "A."}])
        Book.objects.filter(pk=self.book.pk).update(slug="pilot-book-teens", title="Pilot (For Teens)")
        ed = book_export.build_edition(Book.objects.get(pk=self.book.pk))
        printed = book_export.render_print_html(ed)
        self.assertIn("Questions to think about", printed)
        self.assertIn("One way to answer", printed)

    def test_chapters_contents_and_back_matter(self):
        z = self._zip(self._get())
        names = z.namelist()
        self.assertIn("OEBPS/chapter-001.xhtml", names)
        self.assertIn("OEBPS/about.xhtml", names)
        ch1 = z.read("OEBPS/chapter-001.xhtml").decode()
        self.assertIn("<br/>", ch1)
        self.assertIn("<i>another</i>", ch1)
        # A blank chapter title gets a numbered one, in the nav too.
        self.assertIn("Chapter 2", z.read("OEBPS/nav.xhtml").decode())
        colophon = z.read("OEBPS/colophon.xhtml").decode()
        self.assertIn("public domain", colophon)
        self.assertIn("https://ochorus.test/books/pilot-book/", colophon)
        self.assertNotIn("AI translation", colophon)
        # The book closes on the house mark, inline, and the manifest says so
        # (EPUB 3 wants properties="svg" on a document holding inline SVG).
        self.assertIn('<p class="mark"><svg xmlns="http://www.w3.org/2000/svg"', colophon)
        opf = z.read("OEBPS/content.opf").decode()
        self.assertIn('href="colophon.xhtml" media-type="application/xhtml+xml" properties="svg"', opf)
        self.assertNotIn('href="title.xhtml" media-type="application/xhtml+xml" properties="svg"', opf)
        self.assertIn("Pilot &amp; Book", z.read("OEBPS/content.opf").decode())
        ochorus = z.read("OEBPS/about-ochorus.xhtml").decode()
        self.assertIn("About Ochorus", ochorus)
        self.assertIn('href="https://ochorus.test/"', ochorus)

    def test_a_translation_is_credited_as_one(self):
        self.book.source_type = Book.SourceType.AI_TRANSLATION
        self.book.save()
        z = self._zip(self._get())
        colophon = z.read("OEBPS/colophon.xhtml").decode()
        self.assertNotIn("awaiting review", colophon)  # no review state any more
        # Its words are new: only the original is public domain.
        self.assertIn("original text of this book is in the public domain", colophon)
        self.assertNotIn("The text of this book is in the public domain", colophon)
        self.assertIn("This translation was prepared", z.read("OEBPS/content.opf").decode())

    def test_an_in_copyright_book_never_claims_public_domain(self):
        # A living author's book shared with permission carries its © line as
        # the rights statement — never the public-domain one (Gareth Evans).
        self.book.attribution = "© A. Writer. Shared free on Ochorus with the author's permission."
        self.book.save()
        z = self._zip(self._get())
        colophon = z.read("OEBPS/colophon.xhtml").decode()
        opf = z.read("OEBPS/content.opf").decode()
        self.assertNotIn("public domain", colophon)
        self.assertNotIn("public domain", opf)
        self.assertIn("© A. Writer.", colophon)
        self.assertIn("This edition was prepared by Ochorus", colophon)
        self.assertIn("<dc:rights>© A. Writer.", opf)
        # And its translation: new words, still not public domain.
        self.book.source_type = Book.SourceType.AI_TRANSLATION
        self.book.save()
        colophon = self._zip(self._get()).read("OEBPS/colophon.xhtml").decode()
        self.assertNotIn("public domain", colophon)
        self.assertIn("This translation was prepared by Ochorus", colophon)

    def test_same_content_same_bytes_and_a_304(self):
        first = self._get()
        self.assertEqual(first.content, self._get().content)
        again = self._get(HTTP_IF_NONE_MATCH=first["ETag"])
        self.assertEqual(again.status_code, 304)
        self.assertEqual(again.content, b"")

    def test_a_new_release_changes_the_tag(self):
        tag = self._get()["ETag"]
        with override_settings(RELEASE_COMMIT="abc123"):
            again = self._get(HTTP_IF_NONE_MATCH=tag)
        self.assertEqual(again.status_code, 200)
        self.assertNotEqual(again["ETag"], tag)

    def test_not_in_the_pilot_is_404(self):
        Book.objects.create(author=self.book.author, slug="other", language="en", title="O")
        self.assertEqual(self._get("other").status_code, 404)

    def test_unpublished_is_404(self):
        self.book.is_published = False
        self.book.save()
        self.assertEqual(self._get().status_code, 404)

    def test_other_language_is_404(self):
        res = self.client.get("/api/library/books/pilot-book/download.epub?language=es")
        self.assertEqual(res.status_code, 404)

    def test_detail_payload_flags_it(self):
        from .serializers import BookDetailSerializer

        self.assertEqual(
            BookDetailSerializer(self.book).data["epub_url"],
            "/api/library/books/pilot-book/download.epub?language=en",
        )
        other = Book.objects.create(author=self.book.author, slug="other", language="en", title="O")
        self.assertEqual(BookDetailSerializer(other).data["epub_url"], "")

    def test_print_html_carries_every_chapter(self):
        html = book_export.render_print_html(book_export.build_edition(self.book))
        self.assertIn('id="ch1"', html)
        self.assertIn('id="ch2"', html)
        self.assertIn("Why it matters.", html)
        # "About Ochorus" sits between the title page and the contents.
        self.assertLess(html.index('class="ochorus"'), html.index('class="contents"'))

    def test_a_licensed_bible_is_credited_on_the_rights_page(self):
        # hi quotes the IRV (CC BY-SA 4.0): the credit has to travel with the
        # download, as it does in the reader's footer.
        from .language_seed import SEED_LANGUAGES

        credit = SEED_LANGUAGES["hi"]["bible_attribution"]
        self.assertIn(credit, book_export.bible_credit("hi"))
        self.assertEqual(book_export.bible_credit("en"), "")
        colophon = self._zip(self._get()).read("OEBPS/colophon.xhtml").decode()
        self.assertNotIn("Scripture quotations are from", colophon)
        self.book.language = "hi"
        self.book.save()
        with mock.patch.object(export_policy, "EXPORT_EDITIONS", {("pilot-book", "hi")}):
            colophon = self._zip(self.client.get(
                "/api/library/books/pilot-book/download.epub?language=hi"
            )).read("OEBPS/colophon.xhtml").decode()
        self.assertIn("Indian Revised Version", colophon)

    def test_an_unknown_death_year_is_not_printed_as_living(self):
        author = self.book.author
        author.birth_year, author.death_year = 1343, None
        author.save()
        bio = self._zip(self._get()).read("OEBPS/about-author.xhtml").decode()
        self.assertNotIn('class="dates"', bio)
        author.birth_year = 1938  # a living author keeps the open range
        author.save()
        bio = self._zip(self._get()).read("OEBPS/about-author.xhtml").decode()
        self.assertIn("1938–<", bio)

    def test_a_short_biography_follows_about_ochorus(self):
        z = self._zip(self._get())
        bio = z.read("OEBPS/about-author.xhtml").decode()
        self.assertIn("About the Author", bio)
        self.assertIn("1847–1929", bio)
        self.assertIn("<p>A. Writer was a pastor.</p><p>He wrote books.</p>", bio)
        self.assertIn('href="https://ochorus.test/authors/a-writer/"', bio)
        opf = z.read("OEBPS/content.opf").decode()
        # Reading order: About Ochorus, then the author, then the work itself.
        self.assertLess(opf.index('idref="ochorus"'), opf.index('idref="author"'))
        self.assertLess(opf.index('idref="author"'), opf.index('idref="about"'))
        html = book_export.render_print_html(book_export.build_edition(self.book))
        self.assertLess(html.index('class="ochorus"'), html.index('class="author-page"'))
        self.assertLess(html.index('class="author-page"'), html.index('class="contents"'))

    def test_a_translation_reads_the_translated_bio_and_never_falls_back(self):
        from .models import AuthorTranslation

        es = Book.objects.create(author=self.book.author, slug="pilot-book", language="es", title="Libro")
        self.assertEqual(book_export.author_bio(es), "")  # no English fallback
        AuthorTranslation.objects.create(author=self.book.author, language="es", bio="Fue pastor.")
        self.assertEqual(book_export.author_bio(es), "Fue pastor.")

    def test_a_written_export_bio_wins_over_the_short_one(self):
        text = "He was born.\n\nHe preached.\n\nHe died."
        with tempfile.TemporaryDirectory() as d, mock.patch.object(book_export, "EXPORT_BIOS_DIR", Path(d)):
            (Path(d) / "a-writer.en.txt").write_text(text + "\n", encoding="utf-8")
            self.assertEqual(book_export.author_bio(self.book), text)
            # Per language: an English file never speaks for Spanish.
            es = Book.objects.create(author=self.book.author, slug="pilot-book", language="es", title="Libro")
            self.assertEqual(book_export.author_bio(es), "")

    def test_an_imprint_has_no_biography_page(self):
        self.book.author.is_imprint = True
        self.book.author.save()
        self.assertNotIn("OEBPS/about-author.xhtml", self._zip(self._get()).namelist())

    def test_a_translation_imprint_has_its_page_and_its_own_rights(self):
        # The Open Word Bible is a byline, not a person: no About the Author,
        # but a page about the translation in its place, and a colophon that
        # credits its licence rather than calling the edition Ochorus's
        # translation.
        imprint = self.book.author
        imprint.slug, imprint.name, imprint.is_imprint = "open-word-bible", "Open Word Bible", True
        imprint.save()
        self.book.source_type = Book.SourceType.AI_TRANSLATION
        self.book.attribution = "Scripture from the Open Word Bible: dedicated to the public domain under CC0 1.0."
        self.book.save()
        z = self._zip(self._get())
        names = z.namelist()
        self.assertNotIn("OEBPS/about-author.xhtml", names)
        page = z.read("OEBPS/about-translation.xhtml").decode()
        self.assertIn("About the Translation", page)
        self.assertIn('href="https://openwordbible.org/"', page)
        opf = z.read("OEBPS/content.opf").decode()
        self.assertLess(opf.index('idref="ochorus"'), opf.index('idref="translation"'))
        self.assertLess(opf.index('idref="translation"'), opf.index('idref="about"'))
        self.assertIn("<dc:rights>Scripture from the Open Word Bible", opf)
        colophon = z.read("OEBPS/colophon.xhtml").decode()
        self.assertIn("CC0 1.0", colophon)
        self.assertIn("This edition was prepared by Ochorus", colophon)
        self.assertNotIn("awaiting review", colophon)
        self.assertNotIn("This translation was prepared by Ochorus", colophon)
        html = book_export.render_print_html(book_export.build_edition(self.book))
        self.assertLess(html.index('class="ochorus"'), html.index('id="author-top"'))
        self.assertLess(html.index('id="author-end"'), html.index('class="contents"'))
        # No English fallback: a language it has no page in gets no page and the
        # generic back matter — but its text is still set as the imprint's.
        lg = Book.objects.create(author=imprint, slug="pilot-book", language="lg", title="Ekitabo")
        settings = book_export.imprint_page(lg)
        self.assertNotIn("title", settings)
        self.assertNotIn("edition", settings)
        self.assertTrue(settings["verse_lines"])
        # A language with its own page gets that page, in its own words.
        es = Book.objects.create(author=imprint, slug="pilot-book", language="es", title="Libro")
        self.assertEqual(book_export.imprint_page(es)["title"], "Acerca de la traducción")

    def test_a_translation_imprints_verse_is_set_line_by_line(self):
        ch = self.book.chapters.get(order=1)
        prose = "And the king said to him, " * 12
        ch.body_html = (
            "<h3>Two ways</h3><p>How blessed is the one<br/>who walks <em>not</em> astray,</p><p>Prose.</p>"
            f"<p>{prose}<br/>A line of song.</p>"
        )
        ch.save()
        Chapter.objects.create(book=self.book, order=3, title="Last", body_html="<p>End.</p>")
        Chapter.objects.create(book=self.book, order=4, title="Conclusion", body_html="<p>Fin.</p>")
        plain = book_export.build_edition(self.book)
        self.assertNotIn('class="lines"', plain.chapters[0].body)  # a classic's <br/> stays a <br/>
        self.book.author.slug, self.book.author.is_imprint = "open-word-bible", True
        self.book.author.save()
        ed = book_export.build_edition(self.book)
        self.assertIn(
            '<p class="lines"><span class="line">How blessed is the one</span>'
            '<span class="line">who walks <em>not</em> astray,</span></p><p>Prose.</p>',
            ed.chapters[0].body,
        )
        # A run longer than any line of verse is the prose leading into it.
        self.assertIn(
            f'<span class="prose">{prose}</span><span class="line">A line of song.</span>',
            ed.chapters[0].body,
        )
        # Its chapters run on between the first two and the last, which keep their page.
        html = book_export.render_print_html(ed)
        self.assertIn('<body class="verse-set">', html)
        self.assertIn('<section class="part" id="ch1">', html)
        self.assertIn('<section class="part run-on opens" id="ch2">', html)
        self.assertIn('<section class="part run-on" id="ch3">', html)
        self.assertIn('<section class="part" id="ch4">', html)

    def test_an_author_page_that_spills_onto_a_second_page_fails_the_pdf(self):
        from .management.commands import export_book

        ed = book_export.build_edition(self.book)
        html = book_export.render_print_html(ed)
        self.assertLess(html.index('id="author-top"'), html.index('id="author-end"'))
        export_book._check_author_page(ed, "x.pdf", {"author-top": 4, "author-end": 4, "ch1": 6})
        export_book._check_author_page(ed, "x.pdf", {"ch1": 5})  # no bio page
        with self.assertRaises(export_book.AuthorPageOverflow):
            export_book._check_author_page(ed, "x.pdf", {"author-top": 4, "author-end": 5})

    def test_print_contents_carries_page_numbers_when_given(self):
        ed = book_export.build_edition(self.book)
        numbered = book_export.render_print_html(ed, pages={"about": 4, "ch1": 5, "ch2": 9})
        self.assertIn('<span class="pg">9</span>', numbered)
        # The first pass reserves the column empty, so the layout can't move.
        self.assertIn('<span class="pg"></span>', book_export.render_print_html(ed))


class PrintFontTests(TestCase):
    def test_the_print_page_embeds_static_fonts_that_exist(self):
        # A variable web font makes Chrome draw every glyph as a Type 3
        # picture — twice the PDF. The page must use the bundled static files.
        import re

        css = book_export._print_fonts_css()
        files = re.findall(r"url\(fonts/([^)]+)\)", css)
        self.assertTrue(files)
        for name in files:
            self.assertTrue((book_export.PRINT_FONTS / name).is_file(), f"{name} is missing")


class PilotTests(TestCase):
    def test_every_pilot_language_has_back_matter(self):
        keys = set(book_export.STRINGS["en"])
        for _slug, lang in export_policy.EXPORT_EDITIONS:
            self.assertIn(lang, book_export.STRINGS)
            self.assertEqual(set(book_export.STRINGS[lang]), keys, f"{lang} back matter is incomplete")

    def test_every_stored_pdf_edition_links_its_bucket_file(self):
        # book-pdfs.yml uploads each to PDF_STORAGE_URL under export_filename;
        # ?download= makes Supabase send it as an attachment, since a
        # cross-origin <a download> is ignored.
        for slug, lang in sorted(export_policy.STORED_PDF_EDITIONS):
            name = book_export.export_filename(mock.Mock(slug=slug, language=lang), "pdf")
            self.assertEqual(
                _fixture_fields(slug, lang).get("pdf_url"),
                f"{export_policy.PDF_STORAGE_URL}{name}?download={name}",
                f"{slug} ({lang})",
            )

    def test_english_classics_are_public_domain_texts(self):
        # Their back matter says "in the public domain", so each must be a
        # published, public-domain English row that Ochorus didn't write.
        from .content_fixtures import authors_by_slug, book_editions
        from .corrections import COPYRIGHT_BLOCKED_SLUGS
        from .serializers import _edition_base_slug

        editions = {(slug, lang): fields for _path, slug, lang, fields in book_editions()}
        imprints = {slug for slug, a in authors_by_slug().items() if a.get("is_imprint")}
        for slug in sorted(export_policy.ENGLISH_CLASSICS):
            fields = editions.get((slug, "en"))
            self.assertIsNotNone(fields, f"{slug} has no English fixture")
            self.assertTrue(fields["is_published"], f"{slug} is not published")
            self.assertEqual(fields["source_type"], Book.SourceType.PUBLIC_DOMAIN, slug)
            self.assertFalse(
                book_export.is_in_copyright(mock.Mock(attribution=fields.get("attribution", ""))),
                f"{slug} is in copyright",
            )
            self.assertNotIn(slug, COPYRIGHT_BLOCKED_SLUGS)
            self.assertNotIn(fields["author"][0], imprints, f"{slug} is by an Ochorus imprint")
            self.assertNotIn(fields.get("series"), (["key-teachings"], ["portraits-of-courage"]), slug)
            # A retelling is a suffixed slug whose full work exists; a real
            # title like divine-songs-for-children has no such sibling.
            base = _edition_base_slug(slug)
            self.assertFalse(base != slug and (base, "en") in editions, f"{slug} is an Ochorus retelling")

    def test_every_translation_imprint_edition_has_its_page(self):
        # An imprint in IMPRINT_PAGES prints its page in place of a biography:
        # each exportable edition by it needs one in its own language, complete.
        from .content_fixtures import authors_by_slug

        authors = authors_by_slug()
        for slug, entry in book_export.IMPRINT_PAGES.items():
            self.assertTrue(authors[slug].get("is_imprint"), f"{slug} is not an imprint")
            for page in entry["pages"].values():
                self.assertEqual(set(page), {"title", "name", "html", "more", "edition"}, slug)
        for slug, lang in sorted(export_policy.EXPORT_EDITIONS):
            author = _fixture_fields(slug, lang)["author"][0]
            if author not in book_export.IMPRINT_PAGES:
                continue
            self.assertIn(lang, book_export.IMPRINT_PAGES[author]["pages"], f"{slug} ({lang})")
            if book_export.IMPRINT_PAGES[author].get("run_on") and lang == "en":
                # The PDF runs on every chapter but the first and last, which
                # build_owb_book makes the introduction and the conclusion.
                titles = [r["fields"]["title"] for r in _fixture_rows(slug, lang) if r["model"] == "library.chapter"]
                self.assertEqual((titles[0], titles[-1]), ("Introduction", "Conclusion"), slug)

    def test_held_works_stay_out(self):
        self.assertFalse(export_policy.HELD_ESV & export_policy.ENGLISH_CLASSICS)

    def test_every_exportable_edition_has_a_one_page_export_bio(self):
        # The About the Author page: three or four paragraphs on one A5 page.
        # The ceiling is loose — export_book fails a PDF whose bio runs past its
        # page — but it stops a bio_html pasted in by mistake.
        # An imprint (Ochorus Originals) is a publisher, not a person: its
        # editions have no About the Author page (author_bio), so no bio file.
        from .content_fixtures import authors_by_slug

        imprints = {slug for slug, a in authors_by_slug().items() if a.get("is_imprint")}
        authors = {
            (_fixture_fields(slug, lang)["author"][0], lang)
            for slug, lang in export_policy.EXPORT_EDITIONS
        }
        wanted = {f"{author}.{lang}.txt" for author, lang in authors if author not in imprints}
        for name in sorted(wanted):
            path = book_export.EXPORT_BIOS_DIR / name
            self.assertTrue(path.is_file(), f"no export bio at {path.name}")
            text = path.read_text(encoding="utf-8").strip()
            self.assertIn(book_export._bio_paragraphs(text).count("<p>"), (3, 4), f"{name}: three or four paragraphs")
            self.assertLessEqual(len(text), 1900, f"{name} is too long for one page")
        # And no file for an author or language with nothing to download: a typo
        # in a name would otherwise sit there unread while the short bio prints.
        stray = {p.name for p in book_export.EXPORT_BIOS_DIR.glob("*.txt")} - wanted
        self.assertFalse(stray, f"export bios no edition uses: {sorted(stray)}")

    def test_export_bios_were_checked_against_the_current_long_bio(self):
        # Each export bio is a short retelling of the author's long bio in its
        # own language (authors.json bio_html; author_bios_<lang>/<slug>.html).
        # When that moves (a corrected date, a new fact) the short copy may be
        # wrong: re-read it against the new long bio, then update its digest
        # in export_bios/sources.json — the designed_covers.py pattern.
        import hashlib
        import json

        from .content_fixtures import AUTHORS_FILE

        english = {
            r["fields"]["slug"]: r["fields"].get("bio_html", "")
            for r in json.loads(AUTHORS_FILE.read_text(encoding="utf-8"))
        }
        translated = book_export.Path(book_export.settings.BASE_DIR) / "library" / "migrations" / "data"
        pinned = json.loads((book_export.EXPORT_BIOS_DIR / "sources.json").read_text(encoding="utf-8"))
        files = sorted(p.name for p in book_export.EXPORT_BIOS_DIR.glob("*.txt"))
        self.assertEqual(sorted(pinned), files, "sources.json must list every export bio")
        for name in files:
            slug, lang, _ = name.split(".")
            # A language with no long bio of its own is written from the English.
            long_bio = translated / f"author_bios_{lang}" / f"{slug}.html"
            source = long_bio.read_text(encoding="utf-8") if lang != "en" and long_bio.is_file() else english[slug]
            digest = hashlib.sha256(source.encode()).hexdigest()[:16]
            self.assertEqual(pinned[name], digest, f"{name}: its author's long bio changed — re-check it")


class CoverTests(TestCase):
    def setUp(self):
        book_export._cover_bytes.cache_clear()

    @override_settings(PUBLIC_SITE_URL="https://ochorus.test")
    def test_a_failed_fetch_is_not_cached(self):
        import requests

        ok = mock.Mock(content=b"jpeg", raise_for_status=lambda: None)
        with mock.patch.object(book_export.Path, "is_file", return_value=False), mock.patch.object(
            book_export.requests, "get", side_effect=[requests.ConnectionError("down"), ok]
        ) as get:
            self.assertIsNone(book_export.load_cover("/covers/x.jpg"))
            cover = book_export.load_cover("/covers/x.jpg")
        self.assertEqual(cover.data, b"jpeg")
        self.assertEqual(get.call_args.args[0], "https://ochorus.test/covers/x.jpg")

    def test_webp_and_blank_have_no_cover(self):
        self.assertIsNone(book_export.load_cover(""))
        self.assertIsNone(book_export.load_cover("/covers/x.webp"))

    def test_a_wordless_ground_exports_its_twin(self):
        # A painting or plate has no title in its pixels; the site draws one
        # over it. The image of the cover as the site shows it is the twin.
        def edition(url, lang="es"):
            return mock.Mock(slug="x", language=lang, cover_url=url)

        self.assertEqual(book_export.cover_image_url(edition("/covers/art/x.jpg")), "/covers/es/x.png")
        self.assertEqual(book_export.cover_image_url(edition("/covers/x.svg", "en")), "/covers/x.png")
        self.assertEqual(book_export.cover_image_url(edition("/covers/x.jpg", "en")), "/covers/x.jpg")

    def test_a_bundled_cover_needs_no_network(self):
        slug, lang = next(iter(export_policy.EXPORT_PILOT))
        book = mock.Mock(slug=slug, language=lang, cover_url=_fixture_cover_url(slug, lang))
        with mock.patch.object(book_export, "load_cover", side_effect=AssertionError("fetched")):
            cover = book_export.edition_cover(book)
        self.assertIsNotNone(cover)

    def test_every_pilot_edition_bundles_the_cover_the_site_shows(self):
        # The API image has no frontend/static, and fetching the cover from the
        # site failed in production — so each exportable edition carries a
        # committed copy, and it must be the file the site serves today.
        for slug, lang in sorted(export_policy.EXPORT_EDITIONS):
            book = mock.Mock(slug=slug, language=lang, cover_url=_fixture_cover_url(slug, lang))
            bundled = book_export.bundled_cover_path(book)
            self.assertIsNotNone(bundled, f"{slug} ({lang}) has no raster cover to bundle")
            fix = f"run: manage.py export_book {slug} --language {lang}"
            self.assertTrue(bundled.is_file(), f"{bundled.name} is missing — {fix}")
            self.assertEqual(
                bundled.read_bytes(),
                book_export.site_cover_file(book).read_bytes(),
                f"{bundled.name} is stale — {fix}",
            )


def _fixture_rows(slug: str, language: str) -> list[dict]:
    import json

    from .content_fixtures import book_fixture_path

    return json.loads(book_fixture_path(slug, language).read_text(encoding="utf-8"))


def _fixture_fields(slug: str, language: str) -> dict:
    return next(r["fields"] for r in _fixture_rows(slug, language) if r["model"] == "library.book")


def _fixture_cover_url(slug: str, language: str) -> str:
    return _fixture_fields(slug, language)["cover_url"]


STATIC = Path(__file__).resolve().parents[2] / "frontend" / "static"
PLATE = "/illustrations/the-princess-and-the-goblin/come.jpg"
FIGURE = (
    f'<figure><img alt="A lady holds out her hands" decoding="async" height="600" '
    f'loading="lazy" src="{PLATE}" width="458"/><figcaption>“Come.”</figcaption></figure>'
)


@override_settings(PUBLIC_SITE_URL="https://ochorus.test")
@mock.patch.object(export_policy, "EXPORT_EDITIONS", PILOT)
@mock.patch.object(book_export, "load_cover", lambda url: None)
class IllustrationTests(TestCase):
    """In-book pictures travel inside the download, never as a link out of it."""

    def test_an_image_is_bundled_at_a_relative_path(self):
        images: dict = {}
        out = book_export.to_xhtml(f"<p>a</p>{FIGURE}<p>b</p>", images)
        rel = PLATE.removeprefix("/")
        self.assertIn(f'src="{rel}"', out)
        self.assertNotIn("loading=", out)
        self.assertNotIn("decoding=", out)
        self.assertEqual(list(images), [rel])
        self.assertEqual(images[rel].media_type, "image/jpeg")

    def test_an_unbundled_or_webp_image_is_dropped_and_its_caption_kept(self):
        for src in (
            "/illustrations/nowhere/missing.jpg",
            "/illustrations/the-princess-and-the-goblin/come.webp",
        ):
            with self.subTest(src=src):
                images: dict = {}
                out = book_export.to_xhtml(FIGURE.replace(PLATE, src), images)
                self.assertNotIn("<img", out)
                self.assertIn("“Come.”", out)
                self.assertEqual(images, {})

    def test_the_epub_carries_the_image_in_its_manifest_and_zip(self):
        author = Author.objects.create(slug="a-writer", name="A. Writer")
        book = Book.objects.create(
            author=author, slug="pilot-book", language="en", title="Pilot", publication_year=1890,
        )
        Chapter.objects.create(book=book, order=1, title="One", body_html=f"<p>a</p>{FIGURE}")
        z = zipfile.ZipFile(io.BytesIO(self.client.get(
            "/api/library/books/pilot-book/download.epub").content))
        rel = PLATE.removeprefix("/")
        self.assertEqual(z.read(f"OEBPS/{rel}"), (STATIC / rel).read_bytes())
        opf = z.read("OEBPS/content.opf").decode()
        self.assertIn(f'href="{rel}" media-type="image/jpeg"', opf)
        chapter = z.read("OEBPS/chapter-001.xhtml").decode()
        self.assertIn(f'src="{rel}"', chapter)
        etree.fromstring(chapter.encode())  # still well-formed XHTML

    def test_every_exportable_illustration_is_bundled_and_matches_the_site(self):
        """The API image can't read frontend/static: each picture an exportable
        edition shows must have its committed copy, byte for byte the site's."""
        import json
        import re

        from .content_fixtures import book_fixture_path

        problems = []
        for slug, lang in sorted(export_policy.EXPORT_EDITIONS):
            path = book_fixture_path(slug, lang)
            text = path.read_text() if path.is_file() else ""
            if "<img" not in text:
                continue
            for row in json.loads(text)[1:]:
                for src in re.findall(r'<img[^>]*\ssrc="([^"]+)"', row["fields"].get("body_html", "")):
                    site = STATIC / src.lstrip("/")
                    bundled = book_export.bundled_illustration_path(src)
                    if not bundled.is_file():
                        problems.append(f"{path.name}: no bundled copy of {src}")
                    elif not site.is_file() or site.read_bytes() != bundled.read_bytes():
                        problems.append(f"{path.name}: bundled {src} differs from the site's")
        self.assertEqual(problems, [], "\n".join(problems))
