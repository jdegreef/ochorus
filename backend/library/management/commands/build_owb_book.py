"""Build one book of the Open Word Bible (CC0, openwordbible.org) as a library book.

The English Balanced text (OWB-B), the same wording the reader's Scripture
popover quotes (`scripts/build_owb_bible.py`), set as a reading edition: one
chapter per Bible chapter, between an introduction and a conclusion. Run it
against a checkout of https://github.com/jdegreef/open-word-bible:

    git clone https://github.com/jdegreef/open-word-bible /tmp/owb
    DJANGO_DEBUG=true uv run python manage.py build_owb_book /tmp/owb JHN

then serialize the row to `fixtures/content/books/<slug>.en.json` (book-import
skill, "Write its fixture file yourself").

SOURCE. Only OWB's DATA is read — `content/<CODE>/*.json` (the sentence
records), `data/headings/<CODE>.json`, `data/summaries/<CODE>.json` (each
chapter's one-sentence summary, which becomes `Chapter.summary`: the reader's
"In this chapter" under the title and the page's meta description), and the Greek / Hebrew word extracts
under `data/grc|hbo/` for paragraphing — never its code, so the rules below are
a small port of the ones its site builder (`scripts/build_site.py`) applies:

* **Settings** at the edition's defaults (`Language.defaults`, else the first option):
  in English a `{{setting:a|b}}` span reads `a` (see LANGUAGES below).
* **Verse, line by line.** A sentence OWB breaks into lines (`\\q`) is set
  one line to a line, and on lines of its own; prose around it runs on. In a
  book of verse (`VERSE`) every verse starts a line, a one-line verse too.
* **English chapters.** Records carry the source text's numbering, which in
  some Old Testament books differs from English Bibles (Hebrew Genesis 32:1 is
  English 31:55; Malachi 4 is Hebrew 3:19-24). A sentence goes in the ENGLISH
  chapter of its first verse, through OWB's `data/versification.json`.
* **Psalm titles** ("A psalm of David"), which English Bibles print unnumbered
  above verse 1, are the verses that map to no English number: they open the
  chapter as an italic paragraph of their own. Where the Hebrew counts a short
  title as part of verse 1 ("A psalm of David. The LORD is my shepherd"), the
  title's sentences are told by their words (`PSALM_TITLE`) and set the same way.
* **Verse numbers**, in the ENGLISH numbering, before each verse's words:
  `<sup class="v" id="v16">16</sup>` (`text.VERSE_MARKER`, the one `<sup>`
  shape the sanitizer keeps attributes on). The class is what tells it from a
  bare `<sup>16</sup>`, which is footnote residue to this library and which
  `corrections.strip_footnote_markers` removes; `body_text`, `word_count`,
  listen mode, in-chapter search and quote cards all read the prose without
  it, and the reader can hide them (a reading setting). The id makes
  `/books/<slug>/<n>#v16` land on the verse. A sentence that runs into the next
  chapter (John 7:53-8:1) stays in the chapter it starts in, so its later
  verse is labelled "8:1", with no id; a source verse English prints as two
  (Acts 19:40-41) is labelled "40–41"; a psalm title has none.
* **Single quotation marks and apostrophes** are curled here (`curl_singles`);
  `quote_marks.convert` curls only the double ones.
* **Paragraphs** open where the source text opens one: SBLGNT capitalises the
  first word of a paragraph (and of a quotation, which follows a raised dot or
  a comma, so a capital after a full stop is required, and a name, capitalised
  in the dictionary too, does not count); the Hebrew codex marks a paragraph's
  end with a pe or samekh after its last word. A section heading (`<h3>`)
  always opens one.
* **A disputed passage** (`DISPUTED`) is set apart as a `<blockquote>` after a
  note saying so, as OWB sets it.

Footnotes and the Literal and Readable levels are not carried (yet).
Quotation marks are curled the house way.

LANGUAGES. `--language es` builds the same book in another language OWB
renders in full (`LANGUAGES`): the same slug, a row of its own
(`unique(slug, language)`), the same chapters and English verse numbers, that
language's headings and summaries, and its own editorial (below). Settings take
OWB's own defaults there (`markup.DEFAULTS`: the capitalised deity pronoun,
Él / Su), as the bundled popover text (`scripts/build_owb_bible.py`) and every
work quoting `owb-<lang>` do, so the reader and the quotations agree; the
English edition keeps the lower-case pronoun it shipped with.

EDITORIAL lives beside the command in `library/data/owb/<CODE>/`: `book.json`
(slug, title, description, Q&A, and the book page's `overview` card, which
`library/bible_overview.py` reads at serialize time rather than this command),
`introduction.html` and `conclusion.html`; another language's in
`library/data/owb/<CODE>/<lang>/` (the same three files, its `book.json`
holding only the words: title, subtitle, description, Q&A, and the
cover title and chapter label where the English has one).
Both are Ochorus's own writing, deliberately not OWB's shorter
`data/intros/<CODE>.md`: longer, a reader's guide to the book's shape and
meaning, and the conclusion points into the library. `{{OWB:<record id>}}` in
either is replaced with that sentence's text, so a quotation can't drift from
the translation; any other quotation of the text must match OWB-B by hand.

The edition is created `ai_translation` (OWB is an AI-assisted translation).
Like every book, `seed_books` creates it on deploy from the fixture. Idempotent.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from library.content_fixtures import book_sort_order
from library.corrections import settled_chapter_body
from library.models import Author, Book, Chapter, Series
from library.quote_marks import assert_punctuation_only, convert, curl_singles
from library.sanitize import clean_fragment
from library.scripture_graph import BIBLE_SERIES

AUTHOR_SLUG = "open-word-bible"
#: Every book is a volume of this series, numbered by its place in the canon.
SERIES_SLUG = BIBLE_SERIES
LEVEL = "B"
SITE = "https://openwordbible.org"
EDITORIAL = Path(settings.BASE_DIR) / "library" / "data" / "owb"

#: Passages the oldest manuscripts lack, as (first verse or sentence, last
#: verse, its own note or None for DISPUTED_NOTE) — OWB's own list
#: (`build_site.DISPUTED`). Mark's two later endings begin inside 16:8, after
#: its first sentence, so that entry starts at a sentence; the note is OWB's.
DISPUTED = (
    ("JHN.7.53", "JHN.8.11", None),
    (
        "MRK.16.8.s2",
        "MRK.16.20",
        "The earliest manuscripts of Mark end at 16:8. The two endings that follow, "
        "a short one and the longer one in 16:9–20, were added later. Most Bibles "
        "print them, as here, set apart and in brackets.",
    ),
)
DISPUTED_NOTE = (
    "The earliest manuscripts of {book} do not have {ref}. Most Bibles print it, "
    "as here, set apart and in brackets."
)

#: The New Testament verses the SBLGNT numbers otherwise than English Bibles,
#: source verse -> the English verses that hold its text: OWB's hand-written
#: table (`owb/versification.py`, NEW_TESTAMENT), which `data/versification.json`
#: does not carry. Only Revelation 12:18 crosses a chapter (English 13:1).
NEW_TESTAMENT_ENGLISH = {
    "ACT.19.40": ["ACT.19.40", "ACT.19.41"],
    "2CO.13.12": ["2CO.13.12", "2CO.13.13"],
    "2CO.13.13": ["2CO.13.14"],
    "3JN.1.15": ["3JN.1.14"],
    "REV.12.18": ["REV.13.1"],
}

def english_versification(root: Path) -> dict[str, list[str]]:
    """Source verse -> the English verses that hold its text ([] for a psalm
    title), for every verse numbered otherwise in English: OWB's
    `data/versification.json` and NEW_TESTAMENT_ENGLISH. Shared with
    `build_owb_crossrefs`, so a verse lands in the same chapter in both."""
    upstream = json.loads((root / "data" / "versification.json").read_text("utf-8"))["english"]
    # The hand-copied table must not quietly overrule OWB's own data: if
    # OWB ever carries one of these verses itself, refuse until they agree.
    clash = {
        vid for vid, english in NEW_TESTAMENT_ENGLISH.items()
        if vid in upstream and upstream[vid] != english
    }
    if clash:
        raise CommandError(f"NEW_TESTAMENT_ENGLISH disagrees with OWB's versification: {sorted(clash)}")
    return upstream | NEW_TESTAMENT_ENGLISH


#: Matthew's number in the canon (OWB's `data/books.json` order, from 1): it and
#: every book after it are Greek (`data/grc/`), the ones before Hebrew (`data/hbo/`).
FIRST_NT_NUMBER = 40

#: Books that are verse throughout: every verse on a line of its own, a
#: one-line verse (which carries no `\q`) included. In every other book a
#: sentence that OWB breaks into lines of verse (`\q`) is set line by line and
#: on lines of its own, and prose runs on: so Job's speeches, a prophet's
#: oracles, the Song of the Sea, Hannah's prayer and Mary's song are verse, and
#: the narrative around them is prose.
VERSE = frozenset({"PSA", "PRO", "SNG", "LAM"})

#: Books whose chapters open with a title English Bibles print unnumbered: the
#: Psalms (see the module doc).
TITLED = frozenset({"PSA"})

#: One sentence of a psalm's title, by the few words titles are made of: "For
#: the music director.", "A psalm of David.", "Of the sons of Korah.", "A song of
#: ascents." Peeled from the front of a psalm's first verse only, and only where
#: no verse of the psalm is a title already. "Praise the LORD!" is not one:
#: English Bibles print it as the psalm's first words.
PSALM_TITLE = re.compile(
    r"(?:For the music director|(?:A |An )?(?:psalm|song|prayer|maskil|miktam|shiggaion)\b[^.!?\n]*"
    r"|Of (?:the sons of Korah|[A-Z][a-z]+))\.[ \n]*"
)


def split_psalm_title(text: str, language: str = "en") -> tuple[str, str]:
    """(the title sentences at the start of `text`, the rest)."""
    end = 0
    while m := LANGUAGES[language].psalm_title.match(text, end):
        end = m.end()
    return LANGUAGES[language].tidy(" ".join(text[:end].split())), text[end:]

_SPAN = re.compile(r"\{\{([a-z_]+):([^{}]*)\}\}")
#: A space with no Latin letter or digit beside it (see `Language.unspaced`).
_UNSPACED_JOIN = re.compile(r"(?<![A-Za-z0-9]) (?![A-Za-z0-9])")
_VERSE = re.compile(r"\\v (\d+) ?")
_LINE = re.compile(r" ?\\q ?")
_EMBED = re.compile(r"\{\{OWB:([A-Z0-9]+\.\d+\.\d+\.s\d+)\}\}")
#: Pe and samekh, the codex's paragraph signs.
_HEBREW_PARAGRAPH = re.compile("[פס]")


def verse_key(vid: str) -> tuple[int, int]:
    """(chapter, verse) of "JHN.3.16"."""
    _, chapter, verse = vid.split(".")
    return int(chapter), int(verse)


def record_key(record: dict) -> tuple[int, int, int]:
    """Bible order: the first verse, then the sentence's number within it."""
    return (*verse_key(record["refs"][0]), int(record["id"].rsplit(".s", 1)[1]))


def place(rid: str) -> tuple[int, int, int]:
    """Where a verse ("MRK.16.8", before its sentences) or a sentence
    ("MRK.16.8.s2") stands, to compare with DISPUTED's ends."""
    vid, _, sentence = rid.partition(".s")
    return (*verse_key(vid), int(sentence or 0))


def disputed_entry(record: dict) -> tuple[str, str, str | None] | None:
    """The DISPUTED passage a sentence is part of, or None: one whose own place,
    or any later verse it runs into, falls inside the passage."""
    book = record["id"].split(".")[0]
    places = [place(record["id"]), *(place(v) for v in record["refs"][1:])]
    for entry in DISPUTED:
        first, last, _ = entry
        if first.startswith(book + ".") and any(
            place(first) <= p and p[:2] <= verse_key(last) for p in places
        ):
            return entry
    return None


def choose(m: re.Match, language: str = "en") -> str:
    """A setting span at the option the edition shows (`Language.defaults`)."""
    options = m[2].split("|")
    index = LANGUAGES[language].defaults.get(m[1], 0)
    return options[index] if index < len(options) else options[0]


def plain(text: str, lines: bool = False, language: str = "en") -> str:
    """A rendering with every setting at its default. Its poetry lines run
    together, or with `lines` are kept apart by a newline."""
    text = _SPAN.sub(lambda m: choose(m, language), text)
    tidy = LANGUAGES[language].tidy
    if not lines:
        return tidy(curl_singles(" ".join(_LINE.sub(" ", text).split())))
    return "\n".join(tidy(curl_singles(" ".join(line.split()))) for line in _LINE.split(text))


def heading_text(heading: str, language: str = "en") -> str:
    """A section heading, capitalised: OWB sets Psalm 121's as "the LORD guards
    your going and coming", lower case where its divine-name setting begins it."""
    text = plain(heading, language=language)
    return text[:1].upper() + text[1:]


def verses_of(record: dict, lines: bool = False, language: str = "en") -> list[tuple[str, str]]:
    """[(verse id, text)] for one sentence, split at its verse markers. A
    record's markers follow its refs in order. `lines` as for `plain`."""
    parts = _VERSE.split(record["renderings"][language][LEVEL])
    texts = [parts[0], *parts[2::2]]
    if len(texts) != len(record["refs"]):
        raise CommandError(
            f"{record['id']}: {len(texts)} verse parts for refs {record['refs']}"
        )
    return [
        (vid, plain(text, lines, language))
        for vid, text in zip(record["refs"], texts, strict=True)
    ]


@dataclass(frozen=True)
class Language:
    """What the edition of one language prints around OWB's text."""

    #: The chapters before and after the Bible's own.
    introduction: str
    conclusion: str
    #: The language's name in the attribution, and the attribution.
    attribution: str
    #: OWB's note on a passage the oldest manuscripts lack, and the passages
    #: with a note of their own (DISPUTED's third field), by first id.
    disputed_note: str
    own_notes: dict
    #: The title sentences of a psalm (see PSALM_TITLE).
    psalm_title: re.Pattern
    #: Setting -> the option a span shows (else the first): see the module doc.
    defaults: dict = field(default_factory=dict)
    #: Whether the language quotes « » outside (`quote_marks.convert`).
    outer_guillemets: bool = False
    #: Written without spaces between words (Chinese): sentences and verses
    #: join bare, and OWB's layout space around a poetry break is dropped
    #: wherever no Latin letter or digit stands beside it — the rule the
    #: bundled popover text follows (`scripts/build_owb_bible.py`).
    unspaced: bool = False

    @property
    def space(self) -> str:
        """What stands between two sentences or verses run together."""
        return "" if self.unspaced else " "

    def tidy(self, text: str) -> str:
        return _UNSPACED_JOIN.sub("", text) if self.unspaced else text


LANGUAGES = {
    "en": Language(
        introduction="Introduction",
        conclusion="Conclusion",
        attribution=(
            "Scripture from the Open Word Bible ({site}), English, Balanced level, "
            "commit {commit}: dedicated to the public domain under CC0 1.0. "
            "The introduction and conclusion are by Ochorus."
        ),
        disputed_note=DISPUTED_NOTE,
        own_notes={first: note for first, _, note in DISPUTED if note},
        psalm_title=PSALM_TITLE,
    ),
    "es": Language(
        introduction="Introducción",
        conclusion="Conclusión",
        attribution=(
            "Escrituras de la Open Word Bible ({site}), en español, nivel Equilibrado, "
            "commit {commit}: dedicada al dominio público bajo CC0 1.0. "
            "La introducción y la conclusión son de Ochorus."
        ),
        disputed_note=(
            "Los manuscritos más antiguos de {book} no tienen {ref}. La mayoría de las "
            "Biblias lo imprimen, como aquí, aparte y entre corchetes."
        ),
        own_notes={"MRK.16.8.s2": (
            "Los manuscritos más antiguos de Marcos terminan en 16:8. Los dos finales "
            "que siguen, uno breve y el más largo de 16:9–20, se añadieron después. La "
            "mayoría de las Biblias los imprimen, como aquí, aparte y entre corchetes."
        )},
        psalm_title=re.compile(
            r"(?:Al director del coro|(?:Un |Una )?(?:[Ss]almo|[Cc]ántico|[Cc]anto|[Oo]ración"
            r"|[Mm]asquil|[Mm]ictam|[Ss]igaión)\b[^.!?\n]*"
            r"|De (?:los hijos de Coré|[A-ZÁÉÍÓÚ][a-záéíóúñ]+))\.[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
        outer_guillemets=True,
    ),
    "ru": Language(
        introduction="Введение",
        conclusion="Заключение",
        attribution=(
            "Священное Писание по Open Word Bible ({site}), русский перевод, уровень "
            "«Сбалансированный», коммит {commit}: передано в общественное достояние "
            "по CC0 1.0. Введение и заключение написаны Ochorus."
        ),
        # A Russian book name declines; set the passage apart instead.
        disputed_note=(
            "{ref}: этого отрывка нет в древнейших рукописях. Большинство изданий "
            "Библии печатают его, как и здесь, отдельно и в скобках."
        ),
        own_notes={"MRK.16.8.s2": (
            "Древнейшие рукописи Евангелия от Марка заканчиваются на 16:8. Два "
            "окончания, которые следуют далее, краткое и более длинное в 16:9–20, "
            "были добавлены позже. Большинство изданий Библии печатают их, как и "
            "здесь, отдельно и в скобках."
        )},
        # A tune named in quotation marks (Psalm 57: На мотив «Не губи.») ends
        # its sentence inside them.
        psalm_title=re.compile(
            r"(?:(?:Руководителю хора|На (?!мотив «)[^.!?\n]*"
            r"|(?:[Пп]салом|[Пп]еснь|[Пп]есня|[Мм]олитва|[Мм]аскиль|[Мм]ихтам"
            r"|[Шш]иггайон|[Хх]валебная песнь)\b[^.!?\n]*"
            r"|(?:[Сс]ыновей Корея|Давида|Асафа|Соломона|Моисея|Емана|Ефана|Идифуна))\."
            r"|На мотив «[^»\n]*»)[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
        outer_guillemets=True,
    ),
    # OWB's own Ukrainian notes (`i18n/uk.json` disputed_note, disputed_note_mark).
    # OWB's disputed note names John in the genitive (Євангелія від Івана), and
    # a Ukrainian book name declines, so the passage is set apart as ru's is.
    "uk": Language(
        introduction="Вступ",
        conclusion="Висновок",
        attribution=(
            "Святе Письмо за Open Word Bible ({site}), українською, рівень "
            "«Збалансований», коміт {commit}: передано в суспільне надбання за "
            "CC0 1.0. Вступ і висновок написав Ochorus."
        ),
        disputed_note=(
            "{ref}: цього уривка немає в найдавніших рукописах. Більшість Біблій "
            "друкують цей текст, як і тут, виокремлюючи його квадратними дужками."
        ),
        own_notes={"MRK.16.8.s2": (
            "Найдавніші рукописи Євангелія від Марка закінчуються на 16:8. Два "
            "наступні закінчення, коротке і довше (16:9–20), додано пізніше. "
            "Більшість Біблій друкують їх, як і тут, виокремлюючи квадратними дужками."
        )},
        # "Для диригента хору.", "Давидів.", "Псалом Давида.", "Пісня сходжень.",
        # "Маскіл синів Корея.", "На ґіттіт.", "За Єдутуном.": one sentence
        # each. A tune named in quotation marks (Psalm 57: На мелодію «Не
        # знищ.») ends its sentence inside them.
        psalm_title=re.compile(
            r"(?:(?:Для (?:диригента хору|Єдутуна|сопілок)|За Єдутуном"
            r"|Зі струнними інструментами|На (?!мелодію «)[^.!?\n]*"
            r"|(?:[Пп]салом|[Пп]існя|[Мм]олитва|[Мм]аскіл|[Мм]іктам|[Шш]іґґайон)\b[^.!?\n]*"
            r"|(?:[Сс]инів Корея|Давид(?:ів|ова|а)|Асаф(?:а|ів)|Соломонів))\."
            r"|На мелодію «[^»\n]*»)[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
        outer_guillemets=True,
    ),
    "fr": Language(
        introduction="Introduction",
        conclusion="Conclusion",
        attribution=(
            "Écritures tirées de l’Open Word Bible ({site}), en français, niveau Équilibré, "
            "commit {commit} : dédiée au domaine public sous CC0 1.0. "
            "L’introduction et la conclusion sont d’Ochorus."
        ),
        disputed_note=(
            "Les manuscrits les plus anciens de {book} n’ont pas {ref}. La plupart des "
            "Bibles le donnent, comme ici, à part et entre crochets."
        ),
        own_notes={"MRK.16.8.s2": (
            "Les manuscrits les plus anciens de Marc s’arrêtent en 16:8. Les deux finales "
            "qui suivent, une courte et la plus longue en 16:9–20, ont été ajoutées plus tard. "
            "La plupart des Bibles les donnent, comme ici, à part et entre crochets."
        )},
        psalm_title=re.compile(
            r"(?:Au chef de chœur|(?:Un |Une )?(?:[Pp]saume|[Cc]antique|[Cc]hant|[Pp]rière"
            r"|[Mm]askil|[Mm]iktam|[Ss]higgayon)\b[^.!?\n]*"
            r"|De(?:s fils de Coré| [A-ZÉ][a-zéè]+))\.[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
        outer_guillemets=True,
    ),
    "pt": Language(
        introduction="Introdução",
        conclusion="Conclusão",
        attribution=(
            "Escrituras da Open Word Bible ({site}), em português, nível Equilibrado, "
            "commit {commit}: dedicada ao domínio público sob CC0 1.0. "
            "A introdução e a conclusão são de Ochorus."
        ),
        disputed_note=(
            "Os manuscritos mais antigos de {book} não têm {ref}. A maioria das Bíblias "
            "o traz, como aqui, à parte e entre colchetes."
        ),
        own_notes={"MRK.16.8.s2": (
            "Os manuscritos mais antigos de Marcos terminam em 16:8. Os dois finais que "
            "seguem, um breve e o mais longo, em 16:9–20, foram acrescentados depois. A "
            "maioria das Bíblias os traz, como aqui, à parte e entre colchetes."
        )},
        psalm_title=re.compile(
            r"(?:Para o mestre de música|(?:Um |Uma )?(?:[Ss]almo|[Cc]ântico|[Oo]ração"
            r"|[Mm]asquil|[Mm]ictão|[Ss]igaiom)\b[^.!?\n]*"
            r"|D(?:os filhos de Corá|e [A-ZÁÉ][a-záéã]+))\.[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
    "sw": Language(
        introduction="Utangulizi",
        conclusion="Hitimisho",
        attribution=(
            "Maandiko kutoka Open Word Bible ({site}), kwa Kiswahili, kiwango cha Uwiano, "
            "commit {commit}: imetolewa kwa umma chini ya CC0 1.0. "
            "Utangulizi na hitimisho vimeandikwa na Ochorus."
        ),
        disputed_note=(
            "Nakala za zamani zaidi za {book} hazina {ref}. Biblia nyingi huichapisha, "
            "kama hapa, peke yake na ndani ya mabano."
        ),
        own_notes={"MRK.16.8.s2": (
            "Nakala za zamani zaidi za Marko zinaishia 16:8. Miisho miwili inayofuata, "
            "mmoja mfupi na mrefu zaidi katika 16:9–20, iliongezwa baadaye. Biblia "
            "nyingi huichapisha, kama hapa, peke yake na ndani ya mabano."
        )},
        psalm_title=re.compile(
            r"(?:Kwa kiongozi wa kwaya|(?:[Zz]aburi|[Ww]imbo|[Mm]aombi|[Mm]askili|[Mm]ikitamu"
            r"|[Ss]higaioni)\b[^.!?\n]*"
            r"|(?:Ya|Wa) (?:wana wa Kora|[A-Z][a-z]+))\.[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB's own Amharic notes (`i18n/am.json` disputed_note, disputed_note_mark).
    "am": Language(
        introduction="መግቢያ",
        conclusion="ማጠቃለያ",
        attribution=(
            "ቅዱሳት መጻሕፍት ከOpen Word Bible ({site})፣ በአማርኛ፣ «ሚዛናዊ» ደረጃ፣ "
            "commit {commit}፦ በCC0 1.0 ለሕዝብ ይዞታ የተሰጠ። "
            "መግቢያውና ማጠቃለያው በOchorus የተጻፉ ናቸው።"
        ),
        disputed_note=(
            "የ{book} ቀደምት የእጅ ጽሑፎች {ref} የላቸውም። "
            "አብዛኞቹ መጽሐፍ ቅዱሶች እንደዚህ በቅንፍ ለይተው ያትሙታል።"
        ),
        own_notes={"MRK.16.8.s2": (
            "የማርቆስ ወንጌል ቀደምት የእጅ ጽሑፎች በ16:8 ያበቃሉ። ቀጥለው የሚመጡት ሁለት "
            "መደምደሚያዎች፣ አጭሩና በ16:9–20 ያለው ረጅሙ፣ በኋላ የተጨመሩ ናቸው። "
            "አብዛኞቹ መጽሐፍ ቅዱሶች እንደዚህ በቅንፍ ለይተው ያትሟቸዋል።"
        )},
        # "ለመዘምራን አለቃ።", "የዳዊት መዝሙር።", "የመውጣት መዝሙር።", "የዳዊት።",
        # "በሸሚኒት።": one Ethiopic sentence each, ending in ።.
        psalm_title=re.compile(
            r"(?:ለመዘምራን አለቃ|[^።!?\n]*(?:መዝሙር|ጸሎት|ማስኪል|ሚክታም|ቅኔ)"
            r"|የ\S+(?: ልጆች)?|በ\S+)።[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
        outer_guillemets=True,
    ),
    # OWB's own Vietnamese notes (`i18n/vi.json` disputed_note, disputed_note_mark),
    # with the book left to {book}. Quotation marks are “ ” as in English.
    "vi": Language(
        introduction="Lời Giới Thiệu",
        conclusion="Lời Kết",
        attribution=(
            "Kinh Thánh trích từ Open Word Bible ({site}), tiếng Việt, cấp độ Cân bằng, "
            "commit {commit}: được hiến tặng vào phạm vi công cộng theo CC0 1.0. "
            "Lời giới thiệu và lời kết do Ochorus biên soạn."
        ),
        disputed_note=(
            "Các bản chép tay sớm nhất của sách {book} không có {ref}. Phần lớn các bản "
            "Kinh Thánh vẫn in đoạn này, như ở đây, tách riêng trong ngoặc vuông."
        ),
        own_notes={"MRK.16.8.s2": (
            "Các bản chép tay sớm nhất của sách Mác kết thúc ở 16:8. Hai đoạn kết theo "
            "sau, một đoạn ngắn và đoạn dài hơn ở 16:9–20, được thêm vào về sau. Phần lớn "
            "các bản Kinh Thánh vẫn in hai đoạn này, như ở đây, tách riêng trong ngoặc vuông."
        )},
        # "Cho nhạc trưởng.", "Thi thiên của Đa-vít.", "Lời cầu nguyện của
        # Đa-vít.", "Bài ca đi lên.", "Của con cháu Cô-ra.", "Bài Mát-kin.": one
        # sentence each.
        psalm_title=re.compile(
            r"(?:Cho nhạc trưởng|(?:Bài |Lời )?(?:[Tt]hi thiên|[Bb]ài ca|[Cc]ầu nguyện"
            r"|[Mm]át-kin|[Mm]ích-tam|[Ss]i-ga-giôn)\b[^.!?\n]*"
            r"|Của (?:con cháu Cô-ra|[A-ZĐ][^\s.,]*))\.[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB's own Korean notes (`i18n/ko.json` disputed_note, disputed_note_mark),
    # with the book left to {book}. Quotation marks are “ ” as in English.
    # Korean writes no capitals, so the pronoun setting changes nothing; the
    # default is kept to match the bundled text (`scripts/build_owb_bible.py`).
    "ko": Language(
        introduction="서론",
        conclusion="결론",
        attribution=(
            "성경 본문은 Open Word Bible({site}), 한국어, 균형 수준, "
            "commit {commit}: CC0 1.0에 따라 퍼블릭 도메인에 헌정됨. "
            "서론과 결론은 Ochorus가 썼습니다."
        ),
        disputed_note=(
            "{book}의 가장 오래된 사본들에는 {ref}이 없습니다. 대부분의 성경은 "
            "여기처럼 이 부분을 대괄호로 구분해 싣습니다."
        ),
        own_notes={"MRK.16.8.s2": (
            "마가복음의 가장 오래된 사본들은 16:8에서 끝납니다. 그 뒤에 이어지는 두 "
            "결말, 곧 짧은 결말과 16:9–20의 긴 결말은 나중에 덧붙여졌습니다. 대부분의 "
            "성경은 여기처럼 이 부분을 대괄호로 구분해 싣습니다."
        )},
        # "음악 지휘자를 위하여.", "현악기에 맞추어.", "다윗의 시.", "고라 자손의
        # 마스길.", "올라가며 부르는 노래.", "하나님의 사람 모세의 기도.": one
        # sentence each, ending in its keyword.
        psalm_title=re.compile(
            r"[^.!?\n\"“”]{0,30}(?:시|노래|기도|마스길|믹담|식가욘|위하여|맞추어)\.[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB's own Japanese notes (`i18n/ja.json` disputed_note, disputed_note_mark),
    # with the book left to {ref}, which names it (as zh). OWB-ja quotes in 「 」 itself, so
    # `quote_marks.convert` finds nothing to curl. Written without spaces, as
    # the bundled text is (`scripts/build_owb_bible.NO_SPACE_LANGUAGES`).
    # Japanese has no capitals, so the pronoun setting changes nothing; the
    # default is kept to match the bundled text.
    "ja": Language(
        introduction="はじめに",
        conclusion="おわりに",
        attribution=(
            "聖書本文はOpen Word Bible（{site}）、日本語、標準訳、"
            "commit {commit}：CC0 1.0によりパブリックドメインに献呈されています。"
            "「はじめに」と「おわりに」はOchorusが書いたものです。"
        ),
        disputed_note=(
            "最も古い写本には{ref}がありません。多くの聖書はここと同じように、"
            "かっこで区別して載せています。"
        ),
        own_notes={"MRK.16.8.s2": (
            "マルコによる福音書の最も古い写本は16:8で終わっています。そのあとに続く"
            "二つの結び、短い結びと16:9–20の長い結びは、後から加えられたものです。"
            "多くの聖書はここと同じように、かっこで区別して載せています。"
        )},
        # "音楽を導く者のために。", "ダビデの賛歌。", "ダビデによる。", "都に上る歌。",
        # "アサフのマスキル。", "神の人モーセの祈り。", "歌、賛歌。", "賛美。": one
        # sentence each, ending in its keyword. No quotation mark and no "よ"
        # (a vocative) before it, so a first line like 「主よ、……歌え。」 stays.
        psalm_title=re.compile(
            r"[^。！？\n「」よ]{0,14}(?:のために|による|賛歌|歌|祈り|賛美|マスキル|ミクタム|シガヨン)。[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
        unspaced=True,
    ),
    # OWB's own Hindi notes (`i18n/hi.json` disputed_note, disputed_note_mark),
    # with the book left to {book}. Hindi writes no capitals, so OWB-hi sets
    # no pronoun for God apart; the default is kept to match the bundled text.
    "hi": Language(
        introduction="भूमिका",
        conclusion="उपसंहार",
        attribution=(
            "पवित्रशास्त्र Open Word Bible ({site}) से, हिन्दी, संतुलित स्तर, "
            "commit {commit}: CC0 1.0 के अंतर्गत सार्वजनिक डोमेन को समर्पित। "
            "भूमिका और उपसंहार Ochorus ने लिखे हैं।"
        ),
        disputed_note=(
            "{book} की सबसे पुरानी पांडुलिपियों में {ref} नहीं है। अधिकांश बाइबलें "
            "इसे छापती हैं, जैसे यहाँ, कोष्ठक में अलग करके।"
        ),
        own_notes={"MRK.16.8.s2": (
            "मरकुस की सबसे पुरानी पांडुलिपियाँ 16:8 पर समाप्त होती हैं। उसके बाद के "
            "दो अंत, एक छोटा और 16:9–20 वाला लंबा अंत, बाद में जोड़े गए। अधिकांश "
            "बाइबलें इन्हें छापती हैं, जैसे यहाँ, कोष्ठक में अलग करके।"
        )},
        # "संगीत-निर्देशक के लिए।", "दाऊद का भजन।", "चढ़ाई का गीत।", "दाऊद का।",
        # "कोरह के पुत्रों का मस्कील।", "दाऊद का भजन, जब …।": one sentence each,
        # ending in the danda. No comma may come before the keyword, so a first
        # line that only mentions one (Psalm 143's "हे प्रभु, मेरी प्रार्थना
        # सुन; …") is left in the psalm.
        psalm_title=re.compile(
            r"(?:संगीत-निर्देशक के लिए"
            r"|[^।!?\n,;]*(?:भजन|गीत|प्रार्थना|मस्कील|मिक्ताम|शिग्गायोन)(?:,[^।!?\n]*)?"
            r"|[^।!?\n,;]* का(?:,[^।!?\n]*)?)।[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB's own Chinese notes (`i18n/zh.json` disputed_note, disputed_note_mark),
    # with the book left to {ref}. The deity pronoun stays at OWB's first
    # option, 他/你: OWB-zh sets some pronouns for God outside that setting, so
    # 祂/祢 would switch forms mid-verse (as `scripts/build_owb_bible.py` says).
    "zh": Language(
        introduction="导言",
        conclusion="结语",
        attribution=(
            "经文出自 Open Word Bible（{site}），简体中文，“均衡”级别，"
            "commit {commit}：以 CC0 1.0 贡献给公共领域。导言和结语由 Ochorus 撰写。"
        ),
        disputed_note="最早的抄本没有{ref}。大多数圣经都像这里一样印出这段，并用括号隔开。",
        own_notes={"MRK.16.8.s2": (
            "马可福音最早的抄本到16:8结束。后面的两个结尾，一个短的和16:9–20较长的"
            "一个，是后来加上的。大多数圣经都像这里一样印出它们，并用括号隔开。"
        )},
        # "交给指挥。", "大卫的诗。", "大卫的。", "一首诗。", "上行之诗。",
        # "按“不要毁坏”的曲调。", "用弦乐器。": one sentence each, ending in 。.
        psalm_title=re.compile(
            r"(?:交给指挥|用(?:弦乐器|笛)|作记念用|给耶杜顿|按[^。！？\n]*"
            r"|[^。！？\n，“”]{0,12}(?:诗|歌|祷告|马斯基勒|米克坦|示迦约)"
            r"|[^。！？\n，“”]{1,10}的)(?:，[^。！？\n]*)?。[ \n]*"
        ),
        unspaced=True,
    ),
    # OWB's own Indonesian notes (`i18n/id.json` disputed_note, disputed_note_mark),
    # with the book left to {book}. OWB-id capitalises God's pronouns with a
    # hyphen (-Nya, -Mu, Engkau): the second option, as the bundled popover
    # text (`scripts/build_owb_bible.py --language id`) is built.
    "id": Language(
        introduction="Pendahuluan",
        conclusion="Penutup",
        attribution=(
            "Kitab Suci dari Open Word Bible ({site}), bahasa Indonesia, tingkat Seimbang, "
            "commit {commit}: dipersembahkan ke domain publik di bawah CC0 1.0. "
            "Pendahuluan dan penutup ditulis oleh Ochorus."
        ),
        disputed_note=(
            "Naskah-naskah {book} yang paling tua tidak memuat {ref}. Kebanyakan Alkitab "
            "mencetaknya, seperti di sini, terpisah dalam kurung siku."
        ),
        own_notes={"MRK.16.8.s2": (
            "Naskah-naskah Markus yang paling tua berakhir pada 16:8. Dua penutup "
            "sesudahnya, satu yang pendek dan yang lebih panjang dalam 16:9–20, "
            "ditambahkan kemudian. Kebanyakan Alkitab mencetaknya, seperti di sini, "
            "terpisah dalam kurung siku."
        )},
        # "Untuk pemimpin musik.", "Mazmur Daud.", "Dari bani Korah.", "Nyanyian
        # ziarah.", "Menurut gitit.", "Dengan alat-alat musik bertali.", "Dengan
        # lagu "Jangan Binasakan."": one sentence each. "Dari" takes only a
        # psalmist's name, so a first line such as Psalm 130's "Dari air yang
        # dalam aku berseru" stays in the psalm.
        psalm_title=re.compile(
            r"(?:(?:Untuk (?:pemimpin musik|suling|Yedutun|peringatan)"
            r"|Dengan (?:alat-alat |alat )?musik bertali"
            r"|Menurut [^.!?\n]*"
            r"|(?:Mazmur|Maskil|Miktam|Syigayon|Doa|Nyanyian)\b[^.!?\n]*"
            r"|Dari (?:bani Korah|Daud|Asaf|Salomo|Musa|Heman|Etan|hamba)\b[^.!?\n]*)\.[ \n]*"
            r"|Dengan lagu [\"“][^\"”]*[\"”][ \n]*)"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB's own Persian notes (`i18n/fa.json` disputed_note, disputed_note_mark),
    # with the book left to {book}. OWB-fa quotes in « » itself. Persian writes
    # no capitals, so the pronoun setting changes nothing; the default is kept
    # to match the bundled text (`scripts/build_owb_bible.py --language fa`).
    "fa": Language(
        introduction="مقدمه",
        conclusion="سخن پایانی",
        attribution=(
            "متن کتاب‌مقدس از Open Word Bible ({site})، فارسی، سطح متعادل، "
            "commit {commit}: تحت CC0 1.0 به مالکیت عمومی تقدیم شده است. "
            "مقدمه و سخن پایانی را Ochorus نوشته است."
        ),
        disputed_note=(
            "کهن‌ترین نسخه‌های خطی {book} {ref} را ندارند. بیشتر کتاب‌مقدس‌ها، "
            "مانند این‌جا، آن را جدا و درون قلاب چاپ می‌کنند."
        ),
        own_notes={"MRK.16.8.s2": (
            "کهن‌ترین نسخه‌های خطی مرقس در 16:8 پایان می‌یابند. دو پایانی که پس از "
            "آن می‌آیند، یکی کوتاه و دیگری بلندتر در 16:9 تا 20، بعدها افزوده شدند. "
            "بیشتر کتاب‌مقدس‌ها، مانند این‌جا، آنها را جدا و درون قلاب چاپ می‌کنند."
        )},
        # "برای رهبر سرایندگان.", "مزمور داود.", "از داود.", "سرود درجات.",
        # "مسکیل.", "بر گتیت.", "دعای موسی، مرد خدا.": one sentence each. "از"
        # takes only a psalmist's name, so Psalm 130's "از آب‌های ژرف تو را
        # می‌خوانم" stays in the psalm; "بر" takes one word, so "بر من فیض نما"
        # stays too. A tune named in quotation marks (Psalm 57: با آهنگ «نابود
        # مکن.») ends its sentence inside them.
        psalm_title=re.compile(
            r"(?:(?:برای (?:رهبر سرایندگان|نی‌ها|یادآوری|آموختن|یدوتون)"
            r"|با سازهای زهی[^.!?\n]*"
            r"|بر (?!من\b)[^\s.!?،؛\n]+"
            r"|(?:مزمور|مزموری|سرود|مسکیل|مکتام|شگایون|دعای)\b[^.!?\n]*"
            r"|از (?:داود|آساف|سلیمان|موسی|پسران قورح|هیمان|ایتان)\b[^.!?\n]*)\."
            r"|با آهنگ «[^»\n]*»)[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB's own Arabic notes (`i18n/ar.json` disputed_note, disputed_note_mark),
    # with the book left to {book} and "printed Gospels" widened to printed
    # Bibles, since the note serves every book. OWB-ar quotes in « » itself.
    # Arabic writes no capitals, so the pronoun setting changes nothing; the
    # default is kept to match the bundled text (`build_owb_bible.py --language ar`).
    "ar": Language(
        introduction="مقدمة",
        conclusion="خاتمة",
        attribution=(
            "النص الكتابي من Open Word Bible ({site})، بالعربية، المستوى المتوازن، "
            "commit {commit}: مُهدى إلى الملك العام بموجب CC0 1.0. "
            "المقدمة والخاتمة من إعداد Ochorus."
        ),
        disputed_note=(
            "أقدم مخطوطات {book} لا تحتوي على {ref}. ومعظم طبعات الكتاب المقدس "
            "تثبتها، كما هنا، مميَّزة بين قوسين."
        ),
        own_notes={"MRK.16.8.s2": (
            "أقدم مخطوطات مرقس تنتهي عند 16:8. والخاتمتان اللتان تليانها، قصيرة "
            "وأخرى أطول في 16:9–20، أُضيفتا لاحقًا. ومعظم طبعات الكتاب المقدس "
            "تثبتهما، كما هنا، مميَّزتين بين قوسين."
        )},
        # "لقائد المرنّمين.", "مزمور لداود.", "لداود.", "ترنيمة المصاعد.",
        # "قصيدة تأمّل لآساف.", "على الجتّية.", "على لحن «لا تُهلك».": one
        # sentence each. "ل" takes only a psalmist's name (or "للتذكير",
        # "للتعليم"), and no first line of a psalm opens with "على", "مع" or
        # one of the title words, so a psalm's own first words stay in it.
        psalm_title=re.compile(
            r"(?:(?:لقائد المرنّمين"
            r"|مع آلات? وترية[^.!?؟\n]*"
            r"|على (?:لحن «[^»\n]*»|[^.!?؟«\n]+)"
            r"|(?:مزمور|نشيد|ترنيمة|قصيدة|مِكتام|شجّايون|صلاة|تسبيحة)\b[^.!?؟\n]*"
            r"|ل(?:داود|آساف|سليمان|بني قورح|موسى|هيمان|إيثان|يدوثون|عبد|لتذكير|لتعليم)\b[^.!?؟\n]*)\.)[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB-tl's i18n carries no note on disputed passages, so these are
    # Ochorus's Tagalog of the English notes, with the book left to {book}.
    # OWB-tl capitalises God's pronouns (Siya, Mo, Iyo): the second option, as
    # the bundled popover text (`scripts/build_owb_bible.py --language tl`) is built.
    "tl": Language(
        introduction="Panimula",
        conclusion="Pangwakas",
        attribution=(
            "Kasulatan mula sa Open Word Bible ({site}), Tagalog, antas na Balanse, "
            "commit {commit}: inialay sa pampublikong domain sa ilalim ng CC0 1.0. "
            "Ang panimula at pangwakas ay isinulat ng Ochorus."
        ),
        disputed_note=(
            "Wala sa pinakamatatandang manuskrito ng {book} ang {ref}. Inililimbag ito "
            "ng karamihan ng mga Bibliya, gaya rito, nang nakahiwalay at nasa loob ng panaklong."
        ),
        own_notes={"MRK.16.8.s2": (
            "Nagtatapos sa 16:8 ang pinakamatatandang manuskrito ng Marcos. Idinagdag "
            "lamang sa kalaunan ang dalawang pangwakas na kasunod nito, isang maikli at "
            "ang mas mahaba sa 16:9–20. Inililimbag ang mga ito ng karamihan ng mga "
            "Bibliya, gaya rito, nang nakahiwalay at nasa loob ng panaklong."
        )},
        # "Para sa punong mang-aawit.", "Awit ni David.", "Ng mga anak ni Kora.",
        # "Isang awit ng pag-akyat.", "Sa gitit.", "Sa saliw ng mga instrumentong
        # may kuwerdas.", "Sa himig na "Huwag Mong Wasakin."": one sentence each.
        # "Sa" takes only a tune or instrument word, so a first line such as
        # Psalm 137's "Sa tabi ng mga ilog ng Babilonia" stays in the psalm, and
        # "Ni", "Ng", "Kay" take only a psalmist (or "lingkod").
        psalm_title=re.compile(
            r"(?:(?:Para (?:sa (?:punong mang-aawit|direktor ng musika|mga plauta|pag-aalaala)|kay Jedutun)"
            r"|Ayon kay Jedutun|Upang (?:ipaalaala|ituro)"
            r"|Sa (?:saliw ng )?(?:mga )?instrumentong may kuwerdas[^.!?\n]*"
            r"|Sa (?:gitit|Mut-laben|sheminit|Jedutun|shoshanim|alamot|yonat|mahalat|shushan|Ayelet)[^.!?\n]*"
            r"|(?:Isang )?(?:[Aa]wit|[Ss]almo|Maskil|Miktam|Shigaion|[Pp]analangin)\b[^.!?\n]*"
            r"|(?:Ni|Ng|Kay) (?:David|Solomon|Asaf|Moises|Heman|Etan|mga anak ni Kora|lingkod)\b[^.!?\n]*)\.[ \n]*"
            r"|Sa himig na [\"“][^\"”]*[\"”][ \n]*)"
        ),
        defaults={"deity_pronoun": 1},
    ),
    # OWB's own Hausa notes (`i18n/ha.json` disputed_note, disputed_note_mark),
    # with the book left to {book}. Hausa psalm titles: "Domin shugaban
    # mawaƙa.", "Zaburar Dawuda.", "Ta ʼyaʼyan Kora.", "Waƙar hawa zuwa
    # Urushalima.", "Maskil na Asaf.": one sentence each. "Ta" takes only a
    # psalmist's name and a full stop, so Psalm 34's "Ta Dawuda, lokacin da …"
    # is peeled by nothing, as the English peels nothing there.
    "ha": Language(
        introduction="Gabatarwa",
        conclusion="Kammalawa",
        attribution=(
            "Nassi daga Open Word Bible ({site}), Hausa, matakin Daidaitacce, "
            "commit {commit}: an sadaukar da shi ga jamaʼa a ƙarƙashin CC0 1.0. "
            "Ochorus ne ya rubuta gabatarwa da kammalawa."
        ),
        disputed_note=(
            "Rubuce-rubucen hannu na {book} mafi daɗewa ba su da {ref}. Yawancin "
            "Littattafai Masu Tsarki suna buga shi, kamar a nan, a ware cikin baka."
        ),
        own_notes={"MRK.16.8.s2": (
            "Rubuce-rubucen hannu na Markus mafi daɗewa sun ƙare a 16:8. Ƙarshe biyu "
            "da ke biye, gajere ɗaya da kuma mai tsawo a 16:9–20, an ƙara su daga "
            "baya. Yawancin Littattafai Masu Tsarki suna buga su, kamar a nan, a "
            "ware cikin baka."
        )},
        psalm_title=re.compile(
            r"(?:Domin shugaban mawaƙa"
            r"|(?:Zaburar?|Waƙar?|Adduʼar?|Maskil|Miktam|Shiggayon)\b[^.!?\n]*"
            r"|Ta (?:ʼyaʼyan Kora|Dawuda|Sulemanu|Asaf|Musa|Heman|Etan))\.[ \n]*"
        ),
        defaults={"deity_pronoun": 1},
    ),
}


class Source:
    """One book's data, read from an OWB checkout."""

    def __init__(self, root: Path, code: str, language: str = "en"):
        if language not in LANGUAGES:
            raise CommandError(f"no edition settings for {language!r} (LANGUAGES)")
        self.root, self.code, self.language = root, code, language
        files = sorted((root / "content" / code).glob(f"{code}.*.json"))
        if not files:
            raise CommandError(f"no content/{code}/ in {root}")
        records = [
            r for f in files for r in json.loads(f.read_text("utf-8"))["records"]
        ]
        missing = [
            r["id"] for r in records if LEVEL not in r["renderings"].get(language, {})
        ]
        if missing:
            raise CommandError(
                f"{len(missing)} sentences have no {language}-{LEVEL}: {missing[:5]}"
            )
        self.records = sorted(records, key=record_key)
        self.by_id = {r["id"]: r for r in self.records}
        #: Other books' chapters an introduction quotes, read once each.
        self._elsewhere: dict[tuple[str, str], dict[str, dict]] = {}
        headings = root / "data" / "headings" / f"{code}.json"
        self.headings = (
            {
                rid: h[language]
                for rid, h in json.loads(headings.read_text("utf-8"))[
                    "headings"
                ].items()
                if language in h
            }
            if headings.exists()
            else {}
        )
        # Source chapter -> its English summary, curled the house way as the
        # text is. Keyed by the SOURCE numbering; `chapter_summaries` places
        # each in its English chapter.
        summaries = root / "data" / "summaries" / f"{code}.json"
        #: OWB used to key a summary by the SOURCE chapter; it now keys them "by
        #: chapter number as readers see it (NIV numbering…)", as its file's
        #: description says. Then `chapter_summaries` takes them as they are.
        self.english_keyed = summaries.exists() and "as readers see it" in json.loads(
            summaries.read_text("utf-8")
        ).get("description", "")
        self.summaries = (
            {
                int(n): convert(
                    curl_singles(s[language]), outer_guillemets=LANGUAGES[language].outer_guillemets
                )[0]
                for n, s in json.loads(summaries.read_text("utf-8"))["summaries"].items()
                if s.get(language)
            }
            if summaries.exists()
            else {}
        )
        books = json.loads((root / "data" / "books.json").read_text("utf-8"))["books"]
        self.name = books[code][language]
        #: The book's place in the canon (Genesis 1, Revelation 66): OWB's own order.
        self.number = list(books).index(code) + 1
        self.greek = self.number >= FIRST_NT_NUMBER
        # Source verse -> its English verses, for the verses numbered otherwise
        # in English ([] for a psalm title). See the module doc.
        self.english = {
            vid: english
            for vid, english in english_versification(root).items()
            if vid.startswith(f"{code}.")
        }
        self.carry_headings_forward()
        self.check_disputed_starts()
        self.commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def english_chapter(self, vid: str) -> int:
        """The English chapter a source verse is printed in. A psalm title has
        no English verse and stays in its own chapter."""
        english = self.english.get(vid, [vid])
        return verse_key(english[0] if english else vid)[0]

    def is_title(self, record: dict) -> bool:
        """A sentence that is all psalm title: no verse of it has an English
        number. Only in a TITLED book: elsewhere (Numbers, 1 Samuel,
        1 Chronicles) an unnumbered verse is a merge, not a title."""
        return self.code in TITLED and all(self.english.get(vid) == [] for vid in record["refs"])

    def check_disputed_starts(self) -> None:
        """A passage that starts at a SENTENCE (Mark's endings, at MRK.16.8.s2)
        must start at the bracketed text OWB sets apart; if OWB re-splits the
        verse, the id would point at the Gospel's own last words instead."""
        for first, _, _ in DISPUTED:
            if ".s" in first and first in self.by_id:
                text = plain(self.by_id[first]["renderings"][self.language][LEVEL], language=self.language)
                if not text.startswith("["):
                    raise CommandError(f"{first} no longer opens the bracketed passage: {text[:60]!r}")

    def carry_headings_forward(self) -> None:
        """Keep a heading with the passage it opens when English renumbers a
        verse across a chapter break, either way:

        * a verse numbered into the chapter BEFORE (Hebrew Genesis 32:1 is
          English 31:55) gives its heading to the next sentence, since the
          passage goes on in the next chapter;
        * a verse numbered into the chapter AFTER (SBLGNT Revelation 12:18 is
          English 13:1) takes the heading of the sentence after it, since it
          now opens that chapter.

        Only where the other sentence has no heading of its own."""
        for r, after in zip(self.records, self.records[1:], strict=False):
            source = verse_key(r["refs"][0])[0]
            english = self.english_chapter(r["refs"][0])
            if r["id"] in self.headings and english < source and after["id"] not in self.headings:
                self.headings[after["id"]] = self.headings.pop(r["id"])
            elif (
                english > source
                and r["id"] not in self.headings
                and after["id"] in self.headings
                and self.english_chapter(after["refs"][0]) == english
            ):
                self.headings[r["id"]] = self.headings.pop(after["id"])

    def chapters(self) -> dict[int, list[dict]]:
        """{English chapter: its sentences}, each in the chapter it starts in."""
        out: dict[int, list[dict]] = {}
        for r in self.records:
            out.setdefault(self.english_chapter(r["refs"][0]), []).append(r)
        return out

    def chapter_summaries(self) -> dict[int, str]:
        """{English chapter: its summary}. OWB keys a summary by the SOURCE
        chapter, so where the Hebrew numbers chapters otherwise an English
        chapter takes the summary of the source chapter most of its verses come
        from, then that of any source chapter printed wholly inside it:

        * Hebrew Numbers 17:1-15 is English 16:36-50 and 17:16-28 English 17,
          so English 16 keeps Numbers 16's and English 17 takes Hebrew 17's;
        * Hebrew Joel 3 is English 2:28-32, so Joel 2 carries both its own
          summary and Hebrew 3's, and English Joel 3 is Hebrew 4;
        * Hebrew Malachi 3:19-24 is all of English Malachi 4, which takes
          Hebrew 3's summary, as English 3 does;
        * a one-verse shift (Hebrew Genesis 32:1 is English 31:55) moves nothing.
        """
        if self.english_keyed:
            chapters = set(self.chapters())
            return {n: s for n, s in self.summaries.items() if n in chapters}
        # English chapter -> Counter(source chapter -> verses), and back.
        into: dict[int, Counter] = {}
        spread: dict[int, set[int]] = {}
        for r in self.records:
            for vid in r["refs"]:
                if self.english.get(vid) == []:
                    continue  # a psalm title: no English verse to count
                source, english = verse_key(vid)[0], self.english_chapter(vid)
                into.setdefault(english, Counter())[source] += 1
                spread.setdefault(source, set()).add(english)
        out: dict[int, str] = {}
        for english, sources in sorted(into.items()):
            main = sources.most_common(1)[0][0]
            whole = sorted(s for s in sources if s != main and spread[s] == {english})
            parts = [self.summaries[s] for s in sorted([main, *whole]) if s in self.summaries]
            if parts:
                out[english] = LANGUAGES[self.language].space.join(parts)
        return out

    def _words(self, chapter: int) -> list[dict]:
        folder = "grc" if self.greek else "hbo"
        path = self.root / "data" / folder / f"{self.code}.{chapter}.json"
        if not path.exists():
            return []
        return [
            w
            for verse in json.loads(path.read_text("utf-8"))["verses"].values()
            for w in verse
        ]

    def paragraph_starts(self, chapter: int, records: list[dict]) -> set[str]:
        """The ids of the sentences that open a paragraph (see the module doc)."""
        chapters = {verse_key(v)[0] for r in records for v in r["refs"]}
        order = [w for c in sorted(chapters) for w in self._words(c)]
        by_id = {w["id"]: w for w in order}
        before = {b["id"]: a for a, b in zip(order, order[1:], strict=False)}
        starts = set()
        for i, r in enumerate(records):
            first = r["source"]["tokens"][0]
            word, prev = by_id.get(first), before.get(first)
            if (
                i == 0
                or prev is None
                or _HEBREW_PARAGRAPH.search(prev["after"])
                or (
                    word
                    and word["text"][:1].isupper()
                    and word["lemma"][:1].islower()
                    and prev["after"].strip().endswith(".")
                )
            ):
                starts.add(r["id"])
        return starts

    def chapter_html(self, chapter: int, records: list[dict]) -> str:
        starts = self.paragraph_starts(chapter, records)
        out: list[str] = []
        # The paragraph in hand: (text, is a line of verse) per verse.
        para: list[tuple[str, bool]] | None = None
        in_disputed = False
        every_line = self.code in VERSE
        space = LANGUAGES[self.language].space

        title: list[str] = []
        #: English (chapter, verse)s already numbered — see `verse_number`.
        numbered: set[tuple[int, int]] = set()

        def close():
            """End the paragraph in hand, if any. Two verses run on only when
            neither is verse; otherwise each starts a line of its own."""
            nonlocal para
            if para:
                parts = [para[0][0]]
                for (_, before), (text, line) in zip(para, para[1:], strict=False):
                    parts += ["<br>" if every_line or before or line else space, text]
                out.append("<p>" + "".join(parts) + "</p>")
            para = None

        def close_title():
            if title:
                out.append("<p><em>" + space.join(title) + "</em></p>")
                title.clear()

        # A psalm whose title shares its first verse (see PSALM_TITLE).
        peel = self.code in TITLED and not any(self.is_title(r) for r in records)
        for r in records:
            if self.is_title(r):
                # A psalm's title follows its heading and precedes its first line.
                close()
                heading = self.headings.get(r["id"])
                if heading and not title:
                    out.append(f"<h3>{escape(heading_text(heading, self.language), quote=False)}</h3>")
                title.extend(escape(text, quote=False) for _, text in verses_of(r, language=self.language))
                continue
            close_title()
            disputed = disputed_entry(r) is not None
            heading = self.headings.get(r["id"])
            if heading or disputed != in_disputed:
                close()
            # The passage's heading above its note, so the note and the
            # bracketed text it explains stay together.
            if in_disputed and not disputed:
                out.append("</blockquote>")
            if heading:
                out.append(f"<h3>{escape(heading_text(heading, self.language), quote=False)}</h3>")
            if disputed and not in_disputed:
                out.append(
                    f"<p><em>{escape(self.disputed_note(r), quote=False)}</em></p><blockquote>"
                )
            in_disputed = disputed
            verses = verses_of(r, lines=True, language=self.language)
            texts = [text for _, text in verses]
            if peel:
                peel = False
                heading_title, texts[0] = split_psalm_title(texts[0], self.language)
                if heading_title:
                    close()
                    title.append(escape(heading_title, quote=False))
                    close_title()
            if para is None or r["id"] in starts:
                close()
                para = []
            # Verse if OWB broke the sentence into lines, as set (not the raw
            # text, where a line break can sit in a setting not taken).
            line = every_line or any("\n" in t for t in texts)
            # A verse the peeled title used up whole leaves nothing to set.
            para.extend(
                (self.verse_number(vid, chapter, numbered) + escape(text, quote=False).replace("\n", "<br>"), line)
                for (vid, _), text in zip(verses, texts, strict=True)
                if text
            )
        close()
        if in_disputed:
            out.append("</blockquote>")
        return "".join(out)

    def verse_number(self, vid: str, chapter: int, numbered: set[tuple[int, int]]) -> str:
        """The marker set before a source verse's words in English `chapter`:
        its English number, "c:v" where that is another chapter (no anchor
        then), a range where English prints it as more than one verse, nothing
        for a psalm title. See the module doc."""
        # Once per ENGLISH verse: a verse of two sentences, or two source
        # verses English prints as one (SBLGNT Revelation 12:18 and 13:1 are
        # both English 13:1), is numbered where it starts; a source verse that
        # spills into the next English one (Hebrew 1 Kings 18:34 is English
        # 18:33b-34) is numbered by the verses it starts.
        english = [
            key for key in map(verse_key, self.english.get(vid, [vid])) if key not in numbered
        ]
        if not english:
            return ""
        numbered.update(english)
        (c, v), (c2, last) = english[0], english[-1]
        label = f"{v}" if c == chapter else f"{c}:{v}"
        if c2 != c:  # Hebrew Isaiah 63:19b is English 64:1
            label += f"\u2013{c2}:{last}"
        elif last != v:
            label += f"\u2013{last}"
        anchor = f' id="v{v}"' if c == chapter else ""
        return f'<sup class="v"{anchor}>{label}</sup>'

    def disputed_note(self, record: dict) -> str:
        first, last, note = disputed_entry(record)
        language = LANGUAGES[self.language]
        if note:
            return language.own_notes[first]
        (c1, v1, _), (c2, v2) = place(first), verse_key(last)
        span = f"{c1}:{v1}–" + (str(v2) if c1 == c2 else f"{c2}:{v2}")
        return language.disputed_note.format(book=self.name, ref=f"{self.name} {span}")

    def sentence(self, rid: str) -> dict:
        """Any sentence of OWB by id: this book's, or another's (an introduction
        quoting Matthew on Solomon), read from that book's chapter file."""
        if rid in self.by_id:
            return self.by_id[rid]
        code, chapter = rid.split(".")[:2]
        if (code, chapter) not in self._elsewhere:
            # A chapter is one file, or several by passage (MAT.12.38-50.json).
            folder = self.root / "content" / code
            files = [*folder.glob(f"{code}.{chapter}.json"), *folder.glob(f"{code}.{chapter}.*.json")]
            self._elsewhere[code, chapter] = {
                r["id"]: r for f in files for r in json.loads(f.read_text("utf-8"))["records"]
            }
        found = self._elsewhere[code, chapter].get(rid)
        if found is None or LEVEL not in found["renderings"].get(self.language, {}):
            raise CommandError(
                f"editorial quotes unknown sentence {rid} (or one with no {self.language}-{LEVEL})"
            )
        return found

    def embed(self, html: str) -> str:
        """Replace each {{OWB:<record id>}} with that sentence's text, from this
        book or any other, so a quotation can't drift from the translation."""

        def text(m: re.Match) -> str:
            return escape(
                LANGUAGES[self.language].space.join(
                    t for _, t in verses_of(self.sentence(m[1]), language=self.language)
                ),
                quote=False,
            )

        return _EMBED.sub(text, html)


class Command(BaseCommand):
    help = "Build one book of the Open Word Bible (Balanced) from an OWB checkout."

    def add_arguments(self, parser):
        parser.add_argument(
            "owb", type=Path, help="a checkout of the open-word-bible repo"
        )
        parser.add_argument("code", help="the book's USFM code, e.g. JHN")
        parser.add_argument(
            "--language", default="en", choices=sorted(LANGUAGES), help="the edition (default: en)"
        )

    def handle(self, *args, **opts):
        code = opts["code"].upper()
        editorial = EDITORIAL / code
        if not editorial.is_dir():
            raise CommandError(f"no editorial in {editorial}")
        meta = json.loads((editorial / "book.json").read_text("utf-8"))
        lang = opts["language"]
        language = LANGUAGES[lang]
        if lang != "en":
            # The slug and colour are the English edition's; the words are its own.
            editorial = editorial / lang
            if not editorial.is_dir():
                raise CommandError(f"no editorial in {editorial}")
            words = json.loads((editorial / "book.json").read_text("utf-8"))
            meta = {**words, "slug": meta["slug"], "cover_color": meta["cover_color"]}
        source = Source(opts["owb"].resolve(), code, lang)

        # (title, body, summary): the introduction and conclusion are Ochorus's
        # own and carry no summary; each Bible chapter carries OWB's.
        bodies = [
            (
                language.introduction,
                source.embed((editorial / "introduction.html").read_text("utf-8")),
                "",
            )
        ]
        # "Psalm 23", not "Psalms 23": a chapter of the book can have its own label.
        label = meta.get("chapter_label", source.name)
        summaries = source.chapter_summaries()
        # An edition may shorten one of OWB's summaries (`"summaries": {"12": …}`
        # in its book.json): a wordier language can run past the reader's
        # 420-character card (tests_book_extras), and OWB's own text is kept
        # everywhere else.
        for chapter, summary in meta.get("summaries", {}).items():
            if int(chapter) not in summaries:
                raise CommandError(f"{code} {lang}: no OWB summary for chapter {chapter} to replace")
            summaries[int(chapter)] = summary
        bodies += [
            (
                f"{label} {chapter}",
                source.chapter_html(chapter, records),
                summaries.get(chapter, ""),
            )
            for chapter, records in sorted(source.chapters().items())
        ]
        bodies.append(
            (
                language.conclusion,
                source.embed((editorial / "conclusion.html").read_text("utf-8")),
                "",
            )
        )
        with transaction.atomic():
            self._write(meta, source, bodies)

    def _write(self, meta: dict, source: Source, bodies: list[tuple[str, str, str]]) -> None:
        try:
            author = Author.objects.get(slug=AUTHOR_SLUG)
        except Author.DoesNotExist:
            raise CommandError(
                f"author {AUTHOR_SLUG!r} not in the DB — loaddata authors.json first."
            ) from None
        try:
            series = Series.objects.get(slug=SERIES_SLUG)
        except Series.DoesNotExist:
            raise CommandError(
                f"series {SERIES_SLUG!r} not in the DB — loaddata series.json first."
            ) from None
        slug = meta["slug"]
        content = {
            "series": series,
            "series_position": source.number,
            "author": author,
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "cover_title": meta.get("cover_title", ""),
            "description": meta["description"],
            "qa": meta["qa"],
            "cover_color": meta["cover_color"],
            "source_url": f"{SITE}/read/#{source.code.lower()}",
            "attribution": LANGUAGES[source.language].attribution.format(
                site=SITE, commit=source.commit[:12]
            ),
        }
        book, _ = Book.objects.update_or_create(
            slug=slug,
            language=source.language,
            defaults=content,
            create_defaults={
                **content,
                "source_type": Book.SourceType.AI_TRANSLATION,
                "is_published": True,
                "sort_order": book_sort_order(slug),
            },
        )
        book.chapters.all().delete()
        total = 0
        for order, (title, body, summary) in enumerate(bodies, start=1):
            cleaned = clean_fragment(body)
            curled, _ = convert(cleaned, outer_guillemets=LANGUAGES[source.language].outer_guillemets)
            assert_punctuation_only(cleaned, curled, f"{slug} {title}")
            chapter = Chapter.objects.create(
                book=book,
                order=order,
                title=title,
                body_html=settled_chapter_body(slug, order, curled),
                summary=summary,
            )
            total += chapter.word_count
        self.stdout.write(
            f"built {slug}: {len(bodies)} chapters, {total} words (OWB {source.commit[:12]})"
        )
