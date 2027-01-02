"""Build a "… with the Great Commentators" book (John, Romans): a book of the
Bible in the Open Word Bible, each passage opened with a plain summary and
followed by a few short comments from the Church's teachers.

    DJANGO_DEBUG=true uv run python manage.py build_great_commentators JHN   # or ROM

Writes TWO editions of one work, from one data file, so they cannot drift:

* ``<slug>.en.json``: every comment in the words of its published edition;
* ``<slug>.en-modern.json``: the same comments in today's English, paragraph for
  paragraph (the reader's Modern/Original toggle carries a place across by
  paragraph index).

It differs from ``build_catena`` in what it is for. A catena copies whole
excerpts, oldest first, for study. This is a short, readable selection: the
comments are cut to a few sentences and each has a modern rendering, so both
wordings are kept in the data (``data/great_commentators/<CODE>/``) and a build
needs no copy of Logia. The Bible text, its passages and its layout are
``build_catena``'s, so ``library.catena`` can read a chapter of this book too.

DATA. ``chapters.json`` holds, for each chapter, its passages (``summary``,
``excerpts`` in the order they are read, ``differ`` notes) and its ending. An
excerpt's ``source`` is a Logia id, or ``sermon:<slug>`` / ``book:<slug>`` for one
taken from a sermon or book in this library; ``original`` is its wording, with
obvious scanning slips mended; ``quoted_by`` is set when one commentator is
quoted in another's book.
"""

from __future__ import annotations

import json
from functools import cached_property
from html import escape

from django.conf import settings
from django.core.management.base import CommandError

from library.contemporize import MODERN_LANGUAGE
from library.content_fixtures import (
    AUTHORS_FILE,
    BOOKS_DIR,
    SERMONS_DIR,
    book_sort_order,
    render_rows,
)
from library.corrections import settled_chapter_body
from library.management.commands import build_catena
from library.management.commands.build_catena import (
    _ELISION,
    LOGIA,
    curl_singles,
)
from library.models import Book
from library.quote_marks import convert
from library.sanitize import clean_fragment
from library.text import word_count

EDITORIAL = settings.BASE_DIR / "library" / "data" / "great_commentators"
ORIGINAL_LANGUAGE = build_catena.LANGUAGE
_ENDS_SENTENCE = tuple(".!?…”’\"'")


def curl(text: str) -> str:
    """Plain text -> escaped HTML, its single marks curled. The doubles are
    curled over the whole chapter afterwards (``convert``)."""
    return escape(curl_singles(_ELISION.sub("’", text)), quote=False)


def cut_marks(text: str) -> str:
    """An original excerpt with an ellipsis wherever it was cut mid-sentence."""
    if text[:1].islower():
        text = "… " + text
    if not text.endswith(_ENDS_SENTENCE):
        text = text.rstrip(",;:—- ") + "…"
    return text


class Command(build_catena.Command):
    help = "Build a Bible book with the great commentators, in its original and Modern English editions."

    def add_arguments(self, parser):
        parser.add_argument("code", choices=sorted(p.name for p in EDITORIAL.iterdir()), help="the book, e.g. JHN")

    def handle(self, *args, **opts):
        self.read(opts["code"])
        for language in (ORIGINAL_LANGUAGE, MODERN_LANGUAGE):
            rows = self.rows(language)
            path = BOOKS_DIR / f"{self.meta['slug']}.{language}.json"
            path.write_text(render_rows(rows), "utf-8")
            words = sum(r["fields"]["word_count"] for r in rows[1:])
            self.stdout.write(f"wrote {path.name}: {len(rows) - 1} chapters, {words} words")

    def read(self, code: str) -> None:
        self.code = code
        self.folder = EDITORIAL / code
        self.meta = json.loads((self.folder / "book.json").read_text("utf-8"))
        self.speakers = {v["id"]: v for v in self.meta["voices"]}
        self.load_owb(code)
        self.data = json.loads((self.folder / "chapters.json").read_text("utf-8"))
        planned = [(p["title"], verse_key_of(p["start"])) for c in self.data for p in c["passages"]]
        actual = [(title, verses[0]) for title, verses in self.passages()]
        if planned != actual:
            raise CommandError("chapters.json no longer matches the Open Word Bible's passages")

    @cached_property
    def verses_of(self) -> dict[tuple[int, int], list[tuple[int, int]]]:
        """{a passage's first verse: all its verses}."""
        return {verses[0]: verses for _, verses in self.passages()}

    # --- a chapter ------------------------------------------------------------

    def excerpt(self, e: dict, modern: bool, met: set[str]) -> str:
        """One comment under its speaker's name. A speaker is introduced in full
        the first time they speak in a chapter, and by date after that."""
        who = self.speakers[e["voice"]]
        label = who["date"] if e["voice"] in met else who["place"]
        met.add(e["voice"])
        if e.get("quoted_by"):
            label += f", quoted by {self.speakers[e['quoted_by']]['name']}"
        text = e["modern"] if modern else cut_marks(e["original"])
        return f"<p><strong>{escape(who['name'])}</strong> · <em>{escape(label)}</em></p>\n<p>{curl(text)}</p>"

    def passage(self, p: dict, modern: bool, met: set[str]) -> str:
        """The summary, the Bible text in blocks each followed by the comments on
        it, and any note on where the commentators differ."""
        verses = self.verses_of[verse_key_of(p["start"])]

        def index(ref) -> int:  # a verse OWB omits (5:4) falls back to the one before
            return max(n for n, v in enumerate(verses) if v <= verse_key_of(ref))

        out = [f"<h3>{escape(curl_singles(p['title']))}</h3>", f"<p><em>In short:</em> {curl(p['summary'])}</p>"]
        position = 0
        for e in sorted(p["excerpts"], key=lambda e: index(e["to"])):
            end = index(e["to"])
            if end >= position:
                out.append(self.text_block(self.code, verses[position : end + 1]))
                position = end + 1
            out.append(self.excerpt(e, modern, met))
        if position < len(verses):
            out.append(self.text_block(self.code, verses[position:]))
        for d in p["differ"]:
            text = d.get("modern", d["text"]) if modern else d["text"]
            lead = d.get("lead", "Where they differ")
            out.append(f"<h4>{lead}: {curl(d['title'])}</h4>\n<p>{curl(text)}</p>")
        return "\n".join(out)

    def ending(self, c: dict, modern: bool) -> str:
        prayer = c["prayer"]
        out = [
            f"<h3>To take to heart</h3>\n<p>{curl(c['heart'])}</p>",
            f"<h3>A question to think over</h3>\n<p>{curl(c['question'])}</p>",
            f"<h3>A prayer</h3>\n<blockquote><p>{curl(prayer['modern'] if modern else cut_marks(prayer['original']))}</p>"
            f"<p>— {escape(prayer['author'])}, <em>{escape(prayer['work'])}</em></p></blockquote>",
        ]
        if c.get("sermon"):
            sermon = json.loads((SERMONS_DIR / f"{c['sermon']}.en.json").read_text("utf-8"))[0]["fields"]
            out.append(
                "<h3>Hear it preached</h3>\n"
                f"<p>In the Ochorus library: <em>{curl(sermon['title'])}</em>, "
                f"a sermon by {escape(self.author_names[sermon['author'][0]])} on {escape(sermon['scripture_ref'])}.</p>"
            )
        return "\n".join(out)

    @cached_property
    def author_names(self) -> dict[str, str]:
        rows = json.loads(AUTHORS_FILE.read_text("utf-8"))
        return {r["fields"]["slug"]: r["fields"]["name"] for r in rows}

    # --- the book -------------------------------------------------------------

    def bodies(self, modern: bool) -> list[tuple[str, str, str]]:
        """[(chapter title, HTML, summary)]: introduction, the chapters, the voices."""
        note = json.loads((self.folder / "edition.json").read_text("utf-8"))
        language = MODERN_LANGUAGE if modern else ORIGINAL_LANGUAGE
        intro = (self.folder / "introduction.html").read_text("utf-8").replace("{edition}", note[language])
        out = [("Introduction", intro, "")]
        for c in self.data:
            met: set[str] = set()
            html = "\n".join([self.passage(p, modern, met) for p in c["passages"]] + [self.ending(c, modern)])
            names = [v["name"] for v in self.meta["voices"] if v["id"] in met]
            title = self.books[self.code][2].format(n=c["chapter"])
            out.append((title, html, f"{c['summary']} {self.voices_sentence(names)}"))
        voices = (self.folder / "voices.html").read_text("utf-8").replace("{bible}", self.bible_note())
        out.append(("The Voices and Their Books", voices, ""))
        return out

    def attribution(self) -> str:
        sources = {e["source"].partition(":")[0] for c in self.data for p in c["passages"] for e in p["excerpts"]}
        works = "sermons and books" if "book" in sources else "sermons"
        return (
            f"Commentary excerpts from Logia ({LOGIA}, CC0) and from {works} in the Ochorus library, "
            f"each from a public-domain edition; {self.scripture_credit()}"
        )

    def rows(self, language: str) -> list[dict]:
        """The edition as fixture rows: the book, then its chapters."""
        meta, modern = self.meta, language == MODERN_LANGUAGE
        book = {
            "author": [self.author_slug],
            "slug": meta["slug"],
            "language": language,
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "cover_title": "",
            "cover_byline": "",
            "description": meta["description_modern" if modern else "description"],
            "hook": "",
            "about_html": "",
            "qa": [] if modern else meta["qa"],
            "parts": [],
            "quiz": [],
            "publication_year": None,
            "source_type": Book.SourceType.AI_TRANSLATION.value if modern else Book.SourceType.PUBLIC_DOMAIN.value,
            "source_url": f"{LOGIA}/",
            "attribution": self.attribution(),
            "cover_url": meta["cover_url"],
            "pdf_url": "",
            "cover_color": meta["cover_color"],
            "series": None,
            "series_position": None,
            "sort_order": book_sort_order(meta["slug"]),
            "is_published": True,
            "created_at": meta["created"],
            "updated_at": meta["created"],
        }
        rows = [{"model": "library.book", "fields": book}]
        for order, (title, html, summary) in enumerate(self.bodies(modern), start=1):
            curled, _ = convert(clean_fragment(html), outer_guillemets=False)
            body = settled_chapter_body(meta["slug"], order, curled)
            rows.append({
                "model": "library.chapter",
                "fields": {
                    "book": [meta["slug"], language],
                    "order": order,
                    "title": title,
                    "summary": summary,
                    "body_html": body,
                    "study_questions": [],
                    "word_count": word_count(body),
                },
            })
        return rows


def verse_key_of(ref) -> tuple[int, int]:
    """A reference from the data, "3:16" or [3, 16], as (chapter, verse)."""
    if isinstance(ref, str):
        ref = ref.split(":")
    return int(ref[0]), int(ref[1])
