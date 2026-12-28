"""In-text Scripture cross-references for the reader.

Two jobs:

* :func:`annotate_references` wraps Bible references appearing in a chapter's
  cleaned HTML in ``<a class="scripture-ref" data-ref="…">`` so the reader can
  make them tappable. A cheap regex finds *candidate* spans (for their position
  in the HTML) and ``pythonbible`` validates each one, so a capitalised word that
  merely looks like a book (``Room 3:16``) is left alone.
* :func:`lookup` resolves a reference to its verse text for the popover, from the
  **Open Word Bible**, English Balanced (OWB-B, CC0, openwordbible.org), bundled
  as ``data/bible/owb-en-b.json.gz`` (``scripts/build_owb_bible.py``) — no
  network, so it works offline and needs no external Bible API. A reference OWB
  has no verse for (the Romans doxology, which its Greek text lacks) falls back to
  the bundled public-domain **American Standard Version**, labelled as such.

Two candidate vocabularies, on purpose. Display and linking
(``annotate_references`` / ``reference_candidates``) read ``_LINKABLE``: verse
citations plus whole-chapter ones ("Romans 8"). Indexing and the chip rows
(``extract_citations`` / ``cited_references``) stay verse-only: a whole-chapter
citation is not a verse citation and must not count toward the scripture-page
floors.

English only for now; a target-language edition can layer on later. The
citation audits (:func:`misattributed` and friends) still read the ASV: they
compare an author's KJV-era quotation with the verse it cites, and the ASV is
the older wording's nearest neighbour.
"""

from __future__ import annotations

import gzip
import json
import re
from functools import cache, lru_cache
from pathlib import Path

import pythonbible as bible
from pythonbible.versions import Version

from . import bible_store

VERSION = Version.AMERICAN_STANDARD
ASV_LABEL = "American Standard Version"
#: The Bible readers see: the popover, the /scripture/ pages, the daily verse.
VERSION_LABEL = "Open Word Bible"
_BIBLE_DIR = Path(__file__).resolve().parent / "data" / "bible"
_OWB_PATH = _BIBLE_DIR / "owb-en-b.json.gz"


def owb_path(language: str = "en") -> Path:
    """The bundled OWB Balanced text for a language (``scripts/build_owb_bible.py``)."""
    return _BIBLE_DIR / f"owb-{language}-b.json.gz"


@cache
def owb_languages() -> frozenset[str]:
    """Languages with a bundled OWB text: English, plus any built with ``--language``.

    Cached: the bundles are fixed for the process, and the mined-claims audit
    asks once per row."""
    return frozenset(p.name[len("owb-") : -len("-b.json.gz")] for p in _BIBLE_DIR.glob("owb-*-b.json.gz"))


@cache
def _owb(language: str = "en") -> tuple[dict[int, str], dict[int, int]]:
    """(verse id -> text, joined verse id -> the id holding its text), whole.

    For the offline commands that walk a whole book (``build_catena``) and for
    tests. It holds the Bible in memory for the life of the process (~11 MB for
    English, ~18 MB for Amharic), so nothing on a request path calls it: the
    lookups below read the on-disk copy instead (``bible_store``).
    """
    with gzip.open(_OWB_PATH if language == "en" else owb_path(language), "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    verses = {int(k): v for k, v in data["verses"].items()}
    joined = {int(k): int(v) for k, v in data["joined"].items()}
    return verses, joined


def owb_verse(verse_id: int, language: str = "en") -> tuple[int, str] | None:
    """(id the text is printed under, text) for one verse id, or None.

    Where OWB prints two verses as one (Psalm 13:5-6) both ids answer with the
    first's id, so a caller walking a range can print the text once.
    ``language`` picks another bundled OWB text (Amharic: ``"am"``).
    """
    name = _owb_store_name(language)
    joined = bible_store.joined_to(name, verse_id)
    first = verse_id if joined is None else joined
    text = bible_store.text(name, first)
    return (first, text) if text else None


def owb_chapter_verses(base: int, language: str = "en") -> list[tuple[int, str]]:
    """(verse id, text) for every verse OWB prints in the chapter whose verse
    ids are ``base + n``, in order — a joined verse is not one of them."""
    return bible_store.between(_owb_store_name(language), base, base + 1000)


def _owb_store_name(language: str) -> str:
    name = f"owb-{language}"
    if not bible_store.has(name):
        # What reading the bundle answered for a language with none.
        raise FileNotFoundError(owb_path(language))
    return name


def _asv_text(verse_id: int) -> str:
    # From disk, not pythonbible: its ASV module costs ~15 MB once imported,
    # and the sermon page asks this on every request. The store holds what
    # ``bible.get_verse_text(verse_id, version=VERSION)`` returns, verse by verse.
    return bible_store.text(bible_store.ASV, verse_id) or ""


def verse_text(verse_id: int) -> str:
    """The reader's text for one verse id (OWB), or ""."""
    found = owb_verse(verse_id)
    return found[1] if found else ""


def reader_verse(verse_id: int) -> tuple[str, str]:
    """(text, Bible label) for a page about one verse: OWB, else the ASV for a
    verse OWB's Greek or Hebrew lacks (the Romans doxology), so a page that
    existed before OWB keeps existing, under the label of what it shows.
    ("", "") when neither has it."""
    if text := verse_text(verse_id):
        return text, VERSION_LABEL
    if text := _asv_text(verse_id):
        return text, ASV_LABEL
    return "", ""

# The chapter, Arabic ("3") or ROMAN ("iii"). Victorian devotional prose writes
# the chapter in roman numerals — "Colossians iii. 11", "Luke ii. 10" — and 690
# such citations sit across 23 of our English works, most of which use no other
# form. Reading only Arabic left those readers with no tappable reference at all
# and hid the same citations from `audit_citations`.
#
# Spelled as a real roman numeral (1-199 covers Psalms' 150) rather than
# `[ivxlc]+`, which also matches English words built from those letters — "civil",
# "ill", "lily". pythonbible would reject them anyway, but every junk candidate
# is a permanent entry in the unbounded `_first_reference` cache below.
_ROMAN = r"(?=[ivxlc])c?(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})"

# A numbered book's prefix: "1 John", and the "I John" / "First John" / "1st
# John" Victorian prose writes. Without it "I John 3" matched as "John 3" —
# the Gospel. pythonbible reads every one of these forms.
# "I. John iv. 17" and "II. Cor. v. 17": older prose puts a period after the
# roman numeral, and without it here the candidate started at "John" — the
# Gospel's verse, shown with full confidence (see `_numbered_prefix`).
# "1John iii. 16" and "1Cor 13:4": the digit set tight against its book, only
# where the book is one that takes a number (a footnote's "2Luke" is not).
_GLUED_NUMBER = r"[1-3](?=(?:Sam|Ki|Kgs|Chr|Cor|Th|Tim|Pet|Jn|Jo?hn)[a-z]*\b)"
_BOOK_PREFIX = (
    r"(?:(?:[1-3](?:st|nd|rd)?|I{1,3}|First|Second|Third)\s+|I{1,3}\.\s*"
    rf"|{_GLUED_NUMBER})?"
)
# The books that take one. A "Book c." followed by "1 Corinthians" is a LIST of
# citations ("Romans 8. 1 Corinthians 13"), not the verse "Romans 8:1".
_NUMBERED = "|".join(
    sorted({b.title[2:] for b in bible.Book if b.title[0] in "123"}, key=len, reverse=True)
)
_NEXT_BOOK = rf"\d{{1,3}}(?!\d)\s+(?:{_NUMBERED})\b"

# A "Book chapter:verse[-verse]" candidate: an optional book prefix, a
# capitalised word (+ optional trailing period for abbreviations), then the
# chapter:verse. Deliberately loose — pythonbible does the real validation.
# A PERIOD separator ("Luke ii. 10") is not a verse when the number after it
# starts the next numbered book.
_VERSE_REF = (
    rf"{_BOOK_PREFIX}[A-Z][A-Za-z]+\.?\s+"
    rf"(?:\d{{1,3}}|{_ROMAN})"
    rf"\s*(?::|\.(?!\s*{_NEXT_BOOK}))\s*\d{{1,3}}(?:\s*[-–]\s*\d{{1,3}})?"
)
# Every candidate starts with a digit or a capital; checking that first skips
# the full match attempt at every lower-case word boundary (~3x faster).
_CANDIDATE = re.compile(rf"\b(?=[1-3A-Z])({_VERSE_REF})")

# A CHAPTER-ONLY citation ("Romans 8", "Psalm 23", "Romans 9-11"). Linked,
# never popover-only (see `annotate_references`), and much stricter than
# `_CANDIDATE`, since bare "Name number" is common prose: FULL book names only
# (no "Am 5"), an Arabic chapter only, never followed by a verse (":"/"." +
# digit, unless that digit starts the next numbered book). pythonbible rejects
# chapters a book lacks ("John 25") and reads a single-chapter book's number as
# a verse ("Jude 24" → 1:24), which is how those books are cited.
_BOOK_NAMES = "|".join(
    sorted(
        {re.escape(re.sub(r"^[1-3] ", "", b.title)) for b in bible.Book}
        | {"Psalm", "Song of Solomon"},
        key=len,
        reverse=True,
    )
)
_CHAPTER_REF = (
    rf"{_BOOK_PREFIX}(?:{_BOOK_NAMES})\s+\d{{1,3}}(?:\s*[-–]\s*\d{{1,3}})?\b"
    rf"(?!\s*:\s*\d)(?!\s*\.\s*(?!{_NEXT_BOOK})\d)"
)
# Both forms in one pass; the verse form is tried first at each position, so
# "Romans 8:28" is always the verse citation, never "Romans 8".
_LINKABLE = re.compile(rf"\b(?=[1-3A-Z])(?:{_VERSE_REF}|(?P<chapter>{_CHAPTER_REF}))")
_TAG_SPLIT = re.compile(r"(<[^>]+>)")
_ANCHOR_OPEN = re.compile(r"<a[\s>]", re.I)
_ANCHOR_CLOSE = re.compile(r"</a\s*>", re.I)
# Cheap pre-filter before the real regex runs. It used to be `":" in html`, but a
# roman-numeral citation separates with a PERIOD ("Luke ii. 10"), so that test
# skipped exactly the 23 works this module was widened to read. A digit is the
# one thing every reference must contain, and most prose paragraphs have none, so
# it prunes about as well.
_HAS_DIGIT = re.compile(r"\d")
_MAX_VERSES = 25


# A roman-numeral book prefix with a period, "I. John" / "iii. John" / "II.Cor.":
# pythonbible reads "I John" but not the period, and then finds "John" alone —
# so "I. John iv. 17" opened John 4:17 and "III. John 2" the whole of John 2.
_ROMAN_PREFIX = re.compile(r"\b(I{1,3}|i{1,3})\.\s*(?=[A-Z])")
_ROMAN_VALUE = {"i": "1", "ii": "2", "iii": "3"}


# pythonbible reads neither "1John" nor "1 Jn", and then finds "John" (or
# nothing): "1John iii. 16" opened the Gospel's John 3:16.
_GLUED_PREFIX = re.compile(rf"\b({_GLUED_NUMBER})")
_NUMBERED_JN = re.compile(r"\b([1-3]|I{1,3}) Jn\b\.?\s*(?=\d|[ivxlc]+\b)")


def _numbered_prefix(text: str) -> str:
    """``text`` with "I. John", "1John" and "1 Jn" spelled "1 John" (likewise
    the other numbered books)."""
    if "." in text:
        text = _ROMAN_PREFIX.sub(lambda m: _ROMAN_VALUE[m.group(1).lower()] + " ", text)
    text = _GLUED_PREFIX.sub(r"\1 ", text)
    return _NUMBERED_JN.sub(r"\1 John ", text)


# ~8k distinct candidates corpus-wide; 4096 thrashed (23% hits), so this needs
# to be big enough to hold the corpus — but not unbounded, which let junk
# candidates ratchet worker RSS for the process's lifetime (one of the
# allocations behind the 2026-08-14 OOM).
@lru_cache(maxsize=8192)
def _first_reference(text: str):
    """The first valid Bible reference in ``text``, or None."""
    numbered = _numbered_prefix(text)
    for candidate in (numbered, text) if numbered != text else (text,):
        # The text as written second: "III. John 14:6" heading a sermon's third
        # point is the Gospel, not a verse 3 John lacks.
        try:
            refs = bible.get_references(candidate)
        except Exception:
            continue
        if refs and _valid(refs[0]):
            return refs[0]
    return None


def _valid(ref) -> bool:
    """Whether every verse ``ref`` names exists (pythonbible parses "3 John
    14:6" without checking that 3 John has one chapter)."""
    try:
        return bool(bible.convert_reference_to_verse_ids(ref))
    except Exception:
        return False


# Short forms pythonbible doesn't know but readers' texts (and the reader's own
# reference parser, frontend ``biblePassage.ts``) use: "— Ro 15:5" in a daily
# reading, "Mt 5:3" in 32 works. Expanded only where a reference is LOOKED UP
# (the popover, its chapter link), never where one is found in prose, so which
# spans get linked and counted stays exactly as it was. Ex, Ez, Jam and Phi are
# the Cheque Book's and Our Daily Walk's ("Ex. 33:14", "Ez. xxxvi. 27",
# "— Jam 1:2-3", "— Phi 4:5-6"), so a roman chapter counts too.
_LOOKUP_ALIASES = re.compile(
    r"\b(Ro|Mt|Mk|Lk|Revelations|Ex|Ez|Jam|Phi)\b\.?(?=\s*(?:\d|[ivxlc]+\b))"
)
# "Gen1:3", a typesetting slip in a daily reading's excerpt: the book glued to
# its chapter. Only where a reference is looked up, like the aliases above.
_GLUED_CHAPTER = re.compile(r"\b([A-Z][a-z]{1,}\.?)(\d{1,3}\s*:)")
_LOOKUP_ALIAS_NAMES = {
    "Ro": "Romans",
    "Mt": "Matthew",
    "Mk": "Mark",
    "Lk": "Luke",
    "Revelations": "Revelation",
    "Ex": "Exodus",
    "Ez": "Ezekiel",
    "Jam": "James",
    "Phi": "Philippians",
}


def _lookup_reference(text: str):
    """``_first_reference`` for a reference someone asked to READ: also
    accepts the short forms in ``_LOOKUP_ALIASES``."""
    # Unglue first: the aliases need a word boundary, which "Ro15:5" lacks.
    unglued = _GLUED_CHAPTER.sub(r"\1 \2", text)
    return _first_reference(
        _LOOKUP_ALIASES.sub(lambda m: _LOOKUP_ALIAS_NAMES[m.group(1)], unglued)
    )


def omitted_reference(ref_text: str) -> str | None:
    """The formatted reference when ``ref_text`` names real verse numbers that
    no bundled Bible prints, else None.

    Matthew 17:21, Mark 7:16, Luke 17:36, Acts 8:37: the KJV-era classics quote
    them, but OWB and the ASV follow manuscripts that lack them. The popover says
    so instead of "couldn't be loaded", which read as a broken site.
    """
    ref = _lookup_reference(ref_text)
    # The 66-book canon only: an Apocrypha quote (Wisdom, Ecclus.) has no text
    # here for a different reason, and the omitted-verse note would mislead.
    if ref is None or ref.book.value > 66:
        return None
    ids = bible.convert_reference_to_verse_ids(ref)[:_MAX_VERSES]
    if not ids or any(owb_verse(v) is not None or _asv_text(v) for v in ids):
        return None
    return bible.format_scripture_references([ref])


# An epigraph's attribution: a dash, then the reference ("— Isaiah 43:1 (BSB)").
# A devotional opens on its key verse this way; a citation in running prose does
# not wear the dash, so only an attributed verse becomes the day's key verse.
_EPIGRAPH = re.compile(r"[—–]\s*" + _CANDIDATE.pattern)
# How far into a chapter an epigraph may sit: the verse and its attribution.
EPIGRAPH_WINDOW = 600


def epigraph_reference(text: str) -> str:
    """The reference a chapter's opening epigraph is attributed to, as written
    ("Isaiah 43:1", "1 Peter 3:3–4"), or "" when the chapter opens otherwise.

    Reads only the first ``EPIGRAPH_WINDOW`` characters, and keeps only a span
    ``pythonbible`` accepts — "— Room 3:16" is not a verse. English book names
    only, as everywhere in this module: a translated chapter yields "".
    """
    for m in _EPIGRAPH.finditer(text[:EPIGRAPH_WINDOW]):
        ref = re.sub(r"\s*([:–-])\s*", r"\1", " ".join(m.group(1).split()))
        if _first_reference(ref) is not None:
            return ref
    return ""


def _text_runs(parts: list[str]):
    """``(index, text)`` for each text part of ``_TAG_SPLIT`` output that sits
    outside any ``<a>`` and holds a digit — the only text a reference can be in.
    Shared by the wrapper and the candidate collector so they read the same
    text and can never disagree about what is a reference."""
    anchor_depth = 0
    for i, part in enumerate(parts):
        if i % 2 == 1:  # a tag: exactly <a …> / </a>, never <aside>, <abbr>…
            if _ANCHOR_OPEN.match(part):
                anchor_depth += 1
            elif _ANCHOR_CLOSE.match(part):
                anchor_depth = max(0, anchor_depth - 1)
        elif not anchor_depth and _HAS_DIGIT.search(part):
            yield i, part


def annotate_references(html: str, links: dict[str, str] | None = None) -> str:
    """Wrap valid Bible references in tappable anchors, in text only.

    Splits on tags so attribute values are never touched, and skips text inside
    an existing ``<a>`` so references already linked aren't double-wrapped.

    ``links`` maps a raw reference candidate (the ``data-ref`` value) to the URL
    of its scripture page, for candidates that have one. When given, a matching
    anchor also carries an ``href`` — a real, crawlable link to the reverse
    index — while the ``data-ref`` and ``class`` keep the reader's popover
    working (its click handler calls ``preventDefault``). Candidates absent from
    the map stay popover-only, as before. Build the map from
    :func:`reference_candidates` + ``scripture_graph.scripture_links`` so a link
    is emitted only where the page was actually built (never a 404); scripture.py
    stays free of the graph/DB layer, which imports it.

    A chapter-only citation is wrapped only when it has a page; unlinked it
    stays plain text.
    """
    if not html or not _HAS_DIGIT.search(html):
        return html

    def repl(match: re.Match) -> str:
        candidate = match.group(0)
        href = links.get(candidate) if links else None
        if not href and (match.group("chapter") or _first_reference(candidate) is None):
            return candidate
        href_attr = f' href="{href}"' if href else ""
        return f'<a class="scripture-ref"{href_attr} data-ref="{candidate}">{candidate}</a>'

    parts = _TAG_SPLIT.split(html)
    for i, part in _text_runs(parts):
        parts[i] = _LINKABLE.sub(repl, part)
    return "".join(parts)


def reference_candidates(html: str) -> list[str]:
    """The distinct RAW reference candidates in text, first-appearance order.

    The very spans :func:`annotate_references` may wrap — the raw matched text
    that becomes ``data-ref`` — so a caller can resolve them to page URLs and
    feed the result back in as ``links``. Reads the same text runs and validates
    with pythonbible, as the wrapper does.
    """
    if not html or not _HAS_DIGIT.search(html):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for _, part in _text_runs(_TAG_SPLIT.split(html)):
        for match in _LINKABLE.finditer(part):
            candidate = match.group(0)
            if candidate in seen or _first_reference(candidate) is None:
                continue
            seen.add(candidate)
            out.append(candidate)
    return out


def cited_references(html: str, limit: int = 8) -> list[str]:
    """Distinct Bible references cited in cleaned HTML, first-appearance order.

    The VERSE candidate regex + pythonbible validation, run over the text
    between tags — not the chapter-only form ``annotate_references`` also
    links (see the module docstring). Each hit is rendered in canonical
    form ("Jn 3:16" and "John 3:16" collapse to one chip) and deduped, capped
    at ``limit`` so a citation-dense sermon yields an index, not a wall.
    """
    if not html or not _HAS_DIGIT.search(html):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for i, part in enumerate(_TAG_SPLIT.split(html)):
        if i % 2 == 1 or not _HAS_DIGIT.search(part):
            continue
        for match in _CANDIDATE.finditer(part):
            ref = _first_reference(match.group(1))
            if ref is None:
                continue
            try:
                display = bible.format_scripture_references([ref])
            except Exception:
                display = match.group(1)
            if display in seen:
                continue
            seen.add(display)
            out.append(display)
            if len(out) >= limit:
                return out
    return out


@lru_cache(maxsize=4096)
def reference_verse_ids(text: str) -> frozenset:
    """Every ASV verse id referenced by ``text`` (empty if it isn't a reference).

    Used by search to match a scripture query against a sermon's ``scripture_ref``
    by verse *overlap* — so "John 3:16" finds a sermon on "John 3:14-21", and
    abbreviations ("Jn 3:16") and chapter-only queries ("John 3") resolve too.
    An en dash reads as a hyphen: pythonbible takes only a hyphen for a range,
    and "John 1:29–51" (a title, or a query a phone has typed) would otherwise
    be its first verse alone. Not an em dash, which in prose is a pause ("John
    3:16—God so loved"), never a range.
    """
    try:
        refs = bible.get_references(text.replace("\u2013", "-"))
    except Exception:
        return frozenset()
    ids: set[int] = set()
    for ref in refs:
        try:
            ids.update(bible.convert_reference_to_verse_ids(ref))
        except Exception:
            continue
    return frozenset(ids)


@lru_cache(maxsize=4096)
def lookup(ref_text: str) -> dict | None:
    """Resolve a reference to verse text for the popover, or None.

    The Open Word Bible; the ASV, whole, when it has a verse OWB lacks
    (Romans 16:20-27 runs into the doxology OWB's Greek ends before), so one
    popover never mixes two Bibles under one label nor drops a verse unsaid.
    """
    ref = _lookup_reference(ref_text)
    if ref is None:
        return None
    all_ids = bible.convert_reference_to_verse_ids(ref)
    verse_ids = all_ids[:_MAX_VERSES]
    verses, version = [], VERSION_LABEL
    if any(owb_verse(v) is None and _asv_text(v) for v in verse_ids):
        version = ASV_LABEL
        verses = [{"number": v % 1000, "text": t} for v in verse_ids if (t := _asv_text(v))]
    else:
        seen = set()
        for vid in verse_ids:
            found = owb_verse(vid)
            if found is None or found[0] in seen:
                continue
            seen.add(found[0])
            # Numbered as printed, unless OWB joined it to the previous
            # chapter's last verse (Isaiah 64:1 into 63:19).
            same_chapter = found[0] // 1000 == vid // 1000
            verses.append({"number": (found[0] if same_chapter else vid) % 1000, "text": found[1]})
    if not verses:
        return None
    return {
        "reference": bible.format_scripture_references([ref]),
        "verses": verses,
        "version": version,
        # A whole chapter ("Psalm 119") is cut to the first verses; say so, or
        # the popover passes off a fragment as the chapter.
        "truncated": len(all_ids) > _MAX_VERSES,
    }


def owb_passage(ref_text: str, language: str) -> tuple[object, str] | None:
    """(reference, text) of an ENGLISH reference in ``language``'s bundled OWB,
    or None: no parseable reference, no OWB for the language, or a verse that
    OWB lacks. A verse OWB prints joined to its neighbour is printed once.

    For the Today card outside English (``daily_readings.owb_verse_for``): the
    translated devotionals quote their language's old Bible, and Ochorus's
    Scripture is the OWB, so the day's reference is read from the English
    edition and its words from the reader's OWB."""
    if language not in owb_languages():
        return None
    ref = _lookup_reference(ref_text)
    if ref is None:
        return None
    texts, seen = [], set()
    for vid in bible.convert_reference_to_verse_ids(ref)[:_MAX_VERSES]:
        found = owb_verse(vid, language)
        if found is None:
            return None
        if found[0] not in seen:
            seen.add(found[0])
            texts.append(found[1].strip())
    return (ref, " ".join(texts)) if texts else None


def chapter_of(ref_text: str) -> tuple[int, int] | None:
    """(canonical book number, English chapter) the reference's text is in.

    What the popover's "Read the whole chapter" needs: the Bible book's reader
    chapters follow English numbering (``build_owb_book`` places each sentence
    by ``versification.json``), and pythonbible's are English too, so the pair
    names the reader's chapter with no remapping. "Romans 8:38-9:2" starts in
    8. A verse OWB joins to the previous chapter's last (Isaiah 64:1 inside
    63:19) is in THAT chapter, where the reader prints it. None for text that
    isn't a parseable English reference. Uncached: ``_first_reference`` is.
    """
    ref = _lookup_reference(ref_text)
    if ref is None:
        return None
    try:
        first = bible.convert_reference_to_verse_ids(ref)[0]
    except Exception:
        return (ref.book.value, ref.start_chapter)
    printed = owb_verse(first)
    vid = printed[0] if printed and printed[0] // 1000000 == first // 1000000 else first
    return (vid // 1000000, (vid // 1000) % 1000)


@lru_cache(maxsize=512)
def book_of(ref_text: str) -> tuple[str, int] | None:
    """(display name, canonical order) of the Bible book a reference is in.

    Powers the sermons page's book facet: "Malachi 3:6" -> ("Malachi", 39).
    None when the text isn't a parseable English reference (e.g. the localized
    refs on translated sermons — those still match the plain text filter).
    """
    ref = _first_reference(ref_text)
    if ref is None:
        return None
    return (ref.book.title, ref.book.value)


def extract_citations(text: str) -> list[dict]:
    """Every Bible reference cited in plain text, as indexable verse-id spans.

    Returns [{"ref": "John 3:16", "start": 43003016, "end": 43003016,
    "offset": 118, "count": 2}, ...] — one entry per distinct verse span, with
    the character offset of its FIRST occurrence (for snippet centring) and how
    often it recurs. Spans use pythonbible's numeric verse ids (BBBCCCVVV), so
    a (start, end) pair covers a reference even when it crosses a chapter
    boundary; range overlap against a query's ids is exact because ids in the
    numeric gaps between chapters do not correspond to real verses and can
    never be queried.
    """
    found: dict[tuple[int, int], dict] = {}
    for m in _CANDIDATE.finditer(text or ""):
        ref = _first_reference(m.group(1))
        if ref is not None and ref.start_chapter is None:
            # A period after a FULL book name ("Matthew. 1:23") detaches the
            # numbers and pythonbible falls back to the whole book — a span of
            # 28 chapters for a single-verse citation. Retry without the
            # period; if it still parses book-only, skip: citation rows must
            # come from explicit chapter:verse text, never whole books.
            ref = _first_reference(m.group(1).replace(". ", " ", 1))
        if ref is None or ref.start_chapter is None:
            continue
        try:
            ids = bible.convert_reference_to_verse_ids(ref)
        except Exception:
            continue
        if not ids:
            continue
        key = (ids[0], ids[-1])
        entry = found.get(key)
        if entry:
            entry["count"] += 1
        else:
            found[key] = {
                "ref": m.group(1).strip(),
                "start": ids[0],
                "end": ids[-1],
                "offset": m.start(1),
                "count": 1,
            }
    return sorted(found.values(), key=lambda e: e["offset"])


# ── Citation accuracy ──────────────────────────────────────────────────────
# Does the text a book QUOTES actually say what the reference it CITES says?
#
# This is the defect class translators kept finding by hand and no scanner
# caught: `the-way-to-god` alone cites Luke xvii. 10 for Luke 18:10, John xiv. 5
# for 14:6, Exod. xx. 2 for 20:3 and Matt. xxvi. 23 for 26:33. Unlike a spacing
# artifact it survives translation intact — worse, the translation-worker
# convention is to reproduce the printed reference verbatim, so one wrong
# citation becomes six.
#
# Compared against the ASV, which is not the KJV these books quote. So the
# measure is deliberately not "are these the same string".

_WORD = re.compile(r"[a-z]+")

# Function words carry no evidence about WHICH verse this is: every verse has
# them, so counting them drags every score toward the middle and flattens the
# gap the check depends on.
_STOP = frozenset(
    """the and of to in that he for his it with is was be as not but they them
    him her their this these those a an i you ye thou thee thy thine we us our
    my me shall will unto upon into out up down by from at on all any are were
    have hath had do did doth done which who whom what when where then than so
    if or nor yet also there here now O""".lower().split()
)


def _tokens(text: str) -> frozenset[str]:
    return frozenset(w for w in _WORD.findall(text.lower()) if len(w) > 2 and w not in _STOP)


@lru_cache(maxsize=256)
def _book_verses(book, chapter_hint: int) -> tuple[tuple[int, frozenset[str]], ...]:
    """Every verse of a book as (verse_id, content tokens).

    Keyed with a chapter hint only so callers in different chapters share the
    cache entry; the book is what actually determines the result.
    """
    out = []
    try:
        chapters = bible.get_number_of_chapters(book)
    except Exception:
        return ()
    for ch in range(1, chapters + 1):
        try:
            n = bible.get_number_of_verses(book, ch)
        except Exception:
            continue
        for v in range(1, n + 1):
            vid = bible.get_verse_id(book, ch, v)
            try:
                text = bible.get_verse_text(vid, version=VERSION)
            except Exception:
                continue
            if text:
                out.append((vid, _tokens(text)))
    return tuple(out)


def _bigrams(text: str) -> frozenset[tuple[str, str]]:
    """Adjacent word pairs of the raw text — stopwords KEPT, unlike _tokens.

    The tiebreak below needs word ORDER, and the little words are most of the
    order. "give ear" vs "ear give" is the whole distinction here.
    """
    words = _WORD.findall(text.lower())
    return frozenset(zip(words, words[1:], strict=False))


def _phrase_fit(verse_text: str, quote: str) -> float:
    """How much of the quote's word ORDER survives in the verse."""
    q = _bigrams(quote)
    if not q:
        return 0.0
    return len(q & _bigrams(verse_text)) / len(q)


def _overlap(verse: frozenset[str], quote: frozenset[str]) -> float:
    """Containment, whichever way round fits — never symmetric similarity.

    Both asymmetries occur and each breaks one direction:

    * a quotation runs PAST the verse it cites (two verses quoted, the first
      cited), so the quote is the larger set — verse-in-quote holds;
    * a quotation takes only the speech and leaves the narrative frame behind
      ("Though all shall be offended…" against a verse that opens "But Peter
      answered and said unto him"), so the verse is the larger set —
      quote-in-verse holds.

    Symmetric overlap/union halves the score in both, which is what a wrong
    citation looks like. Taking the better direction keeps the two apart.
    """
    if not verse or not quote:
        return 0.0
    hit = len(verse & quote)
    return max(hit / len(verse), hit / len(quote))


# A citation is only reported when the quote barely covers the verse it cites
# AND some other verse in the same book covers far better. The second half is
# what keeps this precise: an author's loose paraphrase also scores low, but it
# does not match a different verse — so it stays silent. Tuned against the
# seven known misprints in `the-way-to-god` and a full-corpus false-positive
# sweep; see tests_english_audit.
CITED_MAX = 0.34
RIVAL_MIN = 0.60
RIVAL_MARGIN = 0.30

# A cross-book rival is a bigger claim than a same-book one — "you cited the
# wrong book entirely" rather than "a digit slipped" — and it is drawn from
# ~31,000 verses instead of one book's few hundred, so a spurious high scorer is
# far likelier. It therefore has to clear a higher bar. Set above RIVAL_MIN and
# checked against a full-corpus sweep for a false-positive wave; see
# tests_citations. Set at 0.65 rather than higher because 0.75 rejected a
# CONFIRMED misattribution — "He takes up the isles like a very little thing"
# scores 0.67 against Isaiah 40:15, the verse it plainly is. The rival margin
# and the content floor are what hold precision, not this number alone.
CROSS_BOOK_RIVAL_MIN = 0.65

# Scores this close count as a dead heat and go to the phrase-order tiebreak.
_TIE = 1e-9

# A rival verse needs this many content words to be considered ACROSS books.
# `_overlap` takes containment whichever way round fits, so a verse that reduces
# to one or two content words scores 1.00 against anything containing them:
# Mark 9:40, "For he that is not against us is for us", is {against} after
# stopwords, and it beat the real answer for a quote containing the word
# "against". Harmless inside one book — a few hundred verses, and the thresholds
# were tuned with it present — but across ~31,000 verses a degenerate match is a
# certainty. Applied to BOTH passes: `talks-to-the-farmer` ch12 quotes Pilate's
# "how many charges they bring against you" and the same-book search answered
# "Mark 9:40" on the strength of the single word "against". A verse this thin
# cannot be a right answer in either direction. Deliberately the same floor the
# quote itself must clear above.
_MIN_RIVAL_TOKENS = 4


def misattributed(quote: str, ref_text: str) -> str | None:
    """The reference this quote actually matches, if the cited one is wrong.

    Returns a formatted reference ("Luke 18:10") when the quoted text plainly
    belongs to a different verse of the same book, else None. Same-book only:
    it is the misprint shape that occurs (a digit or a numeral mis-set), and
    scanning all 66 books per candidate would trade the precision this check
    exists for against recall it does not need.
    """
    # pythonbible reads a range only across an ASCII hyphen: given
    # "Acts 4:31-35" it returns five verses, given the en-dash these books
    # actually typeset it silently returns one. That difference is not cosmetic
    # — it turns every passage citation into a reported misprint, which is most
    # of what the first corpus sweep found in Wesley.
    ref = _first_reference(ref_text.replace("–", "-").replace("—", "-"))
    if ref is None or ref.start_chapter is None:
        return None
    try:
        cited_ids = bible.convert_reference_to_verse_ids(ref)
    except Exception:
        return None
    if not cited_ids:
        return None
    # A comma list is the third way these citations name more than one verse
    # ("Matt. 7:13,14", "Rom. iii. 10, 23", "Psa. 126:5,6") and pythonbible
    # keeps only the first, so a quotation of the second verse read as a
    # misprint. Same fault as the en-dash above; found the same way, by reading
    # the corpus sweep against the actual fixture text.
    extra = []
    for part in ref_text.split(",")[1:]:
        part = part.strip().rstrip(".")
        if part.isdigit():
            try:
                extra.append(bible.get_verse_id(ref.book, ref.start_chapter, int(part)))
            except Exception:
                continue
    cited_ids = tuple(cited_ids) + tuple(extra)

    q = _tokens(quote)
    # Too short to judge: "Fear not" carries two content words and appears in
    # scores of verses. Four is low, but the commandments and the confessions
    # are short — "Thou shalt have no other gods before me" is four — and the
    # rival margin below is what actually discriminates, not length.
    if len(q) < 4:
        return None

    # Best-fitting verse WITHIN the citation, not the union of them. A union
    # was the first attempt and it is wrong for a range: "Acts 4:31-35" unions
    # five verses, a quotation of one of them covers a fifth of that, and the
    # check reports a passage citation as a misprint. Wesley alone produced
    # dozens of those. Scoring each verse and keeping the best asks the question
    # that matters — is what they quoted anywhere in what they cited.
    cited_best = 0.0
    seen = False
    for vid in cited_ids:
        try:
            toks = _tokens(bible.get_verse_text(vid, version=VERSION) or "")
        except Exception:
            continue
        if not toks:
            continue
        seen = True
        cited_best = max(cited_best, _overlap(toks, q))
    if not seen or cited_best > CITED_MAX:
        return None

    best_book, best_id, best = ref.book, None, 0.0
    for vid, toks in _book_verses(ref.book, ref.start_chapter):
        if vid in cited_ids or len(toks) < _MIN_RIVAL_TOKENS:
            continue
        score = _overlap(toks, q)
        if score > best:
            best_id, best = vid, score

    # Nothing in the cited book fits either. Before giving up, look across the
    # canon — because the misprint shape this check was built for is not the
    # only one that occurs. Every one of the five confirmed misattributions in
    # `talks-to-the-farmer` names the wrong BOOK ("Who can stand before his
    # cold?" cited to Job 37:22, which is Psalm 147:17), so a same-book search
    # could not have found any of them; worse, it still returned the best
    # in-book near-miss on three, reporting a confident wrong answer where
    # silence would have been better.
    #
    # Only runs when the same-book search has already failed, so the cost falls
    # on the small set of citations that are already suspicious, never on the
    # common path. `misattributed` is called only by `audit_citations`, an
    # offline command, so caching the whole canon costs the API nothing.
    # Widening only when the same-book search FAILS is not enough, and the two
    # cases it misses are the ones that matter most. "Who can stand before his
    # cold?" is Psalm 147:17 at 1.00, but Job 41:10 ("Who then is he that can
    # stand before me?") scores 0.67 inside the cited book — over RIVAL_MIN, so
    # a fail-only widening never runs and the check answers "Job 41:10",
    # confidently and wrongly. Same for Jeremiah 7:28, where Jeremiah 13:15
    # scores 0.60 against Isaiah 1:2's 1.00.
    #
    # So take the GLOBAL best and let the thresholds decide. Only citations that
    # already scored below CITED_MAX get here, so the canon scan falls on the
    # suspicious few; `misattributed` is called only by `audit_citations`, an
    # offline command, so caching the canon costs the API nothing.
    ties = [(best_book, best_id)] if best_id is not None else []
    for book in bible.Book:
        if book == ref.book:
            continue
        # Fixed hint so each book shares one cache entry: the hint exists only
        # to let callers in different chapters share, and here there is no
        # chapter to speak of.
        for vid, toks in _book_verses(book, 1):
            if len(toks) < _MIN_RIVAL_TOKENS:
                continue
            score = _overlap(toks, q)
            if score > best + _TIE:
                best_book, best_id, best, ties = book, vid, score, [(book, vid)]
            elif score >= best - _TIE and best_id is not None:
                ties.append((book, vid))

    if best_id is None:
        return None

    # Token-set overlap is order-blind, and across 31,000 verses that produces
    # real ties between genuine parallels. "Hear, O heavens, and give ear, O
    # earth" is Isaiah 1:2 — but Deuteronomy 32:1 ("Give ear, ye heavens … let
    # the earth hear") contains every one of its content words, so both score
    # 1.00 and canon order alone would hand it to Deuteronomy. Word ORDER is
    # what separates them, so break ties on adjacent-pair overlap.
    if len(ties) > 1:
        best_book, best_id = max(
            ties,
            key=lambda bv: (
                _phrase_fit(bible.get_verse_text(bv[1], version=VERSION) or "", quote),
                bv[0] == ref.book,  # a same-book answer wins a genuine dead heat
            ),
        )
    # A cross-book winner is the bigger claim, drawn from a far larger pool, so
    # it clears a higher bar than a same-book one.
    floor = RIVAL_MIN if best_book == ref.book else CROSS_BOOK_RIVAL_MIN
    if best < floor or best - cited_best < RIVAL_MARGIN:
        return None
    return f"{best_book.title} {best_id // 1000 % 1000}:{best_id % 1000}"


# ── A sermon that opens on its own text ────────────────────────────────────
# Over half the sermons begin with a <blockquote> of the text the preacher
# announced, in his own Bible's wording. The sermon page also sets that text
# above the body, from the house Bible, so a reader met one verse twice in two
# translations, back to back (design review #12). This says when the body's
# copy IS the text, so the page can drop its own and keep the preacher's: the
# sermon argues from his wording, and the body is what bookmarks count in.
#
# Conservative: a false yes hides the verse the sermon is built on, a false no
# only shows it twice. Compared against the ASV — the KJV these sermons quote is
# far closer to it than to the OWB the page prints, the reason `misattributed`
# uses it too.

_LEADING_QUOTE = re.compile(r"^\s*<blockquote\b[^>]*>(.*?)</blockquote>", re.S | re.I)
_REF_ANCHOR = re.compile(r'<a class="scripture-ref"[^>]*\bdata-ref="([^"]*)"[^>]*>.*?</a>', re.S)
_TAG = re.compile(r"<[^>]+>")
#: Share of the quote's content words found in the text's verses.
TEXT_OVERLAP = 0.6
#: The lower bar when the quote also cites the text itself ("—JOHN i. 17").
CITED_TEXT_OVERLAP = 0.25
#: Share of the TEXT's content words an uncited quote must carry, so one verse
#: quoted from a longer text ("Luke 15", a whole chapter) does not stand in for it.
TEXT_COVERAGE = 0.25
#: More content words than this is the opening of the sermon, not its text
#: (a whole read passage — the Prodigal Son, 1 Kings 19 — is ~150).
MAX_EPIGRAPH_TOKENS = 400


def opens_with_text(body_html: str, ref_text: str) -> bool:
    """Whether ``body_html`` opens with a quotation of its sermon's text ``ref_text``.

    True only when the body's FIRST element is a ``<blockquote>`` holding verse
    words (a bare "Matthew 11:28" repeats nothing) of epigraph size, the text is
    one passage in one chapter (a text of two passages is never stood in for by
    a quote of one), and either the quote cites the text itself (at least half
    its verses) and a quarter of its words are the text's, or most of its words
    are the text's and it carries a fair share of the text. A citation alone is not enough: a homily
    headed "Spoken in Antioch … 1 Tim. vi. 17" cites the text and quotes none
    of it. English book names and an English Bible, as everywhere in this
    module: a translated sermon answers False and keeps both.
    """
    m = _LEADING_QUOTE.match(body_html or "")
    return bool(m and ref_text) and _quote_is_text(m.group(1), ref_text)


# Keyed on the quote, not the body, so the cache holds epigraphs rather than
# whole sermons; the detail endpoint asks on every request.
@lru_cache(maxsize=2048)
def _quote_is_text(quote_html: str, ref_text: str) -> bool:
    text_ids = reference_verse_ids(ref_text)
    if not text_ids or len({vid // 1000 for vid in text_ids}) != 1:
        return False
    quote = annotate_references(quote_html)
    words = _tokens(_TAG.sub(" ", _REF_ANCHOR.sub(" ", quote)))
    if len(words) < 2 or len(words) > MAX_EPIGRAPH_TOKENS:
        return False
    verse_words = frozenset().union(*(_tokens(_asv_text(vid)) for vid in text_ids))
    if not verse_words:
        return False
    shared = len(words & verse_words)
    share = shared / len(words)
    # Cites the text itself — at least half its verses, so "Luke 15" is not
    # stood in for by a quote of 15:11 — and quotes some of it.
    cited = frozenset().union(*(reference_verse_ids(r) for r in _REF_ANCHOR.findall(quote)))
    if len(cited & text_ids) * 2 >= len(text_ids) and share >= CITED_TEXT_OVERLAP:
        return True
    # Uncited: most of the quote is the text, and it carries a fair share of it.
    return share >= TEXT_OVERLAP and shared / len(verse_words) >= TEXT_COVERAGE


#: A verse is found by its words only from this many words typed: "for God so
#: loved", not "prayer" (every verse with the word) or "the lord" (thousands).
QUOTED_MIN_WORDS = 3
#: More verses than this holding the words in a row, and they are a common
#: phrase ("the love of god"), not a verse being quoted.
QUOTED_MAX_VERSES = 3


@lru_cache(maxsize=4096)
def quoted_reference(text: str) -> str | None:
    """The verse ``text`` quotes, as a reference ("John 3:16"), or None.

    Search's way in for a reader who remembers the words and not the address:
    "for god so loved the world", "be still and know", "love is patient". The
    words must stand in a row in the OWB or the ASV (bible_store.phrase); a
    reference typed outright is left to ``reference_verse_ids``.
    """
    words = re.findall(r"[A-Za-z]+", text or "")
    if len(words) < QUOTED_MIN_WORDS or reference_verse_ids(text):
        return None
    found = bible_store.phrase(words, limit=QUOTED_MAX_VERSES + 1)
    if not found or len(found) > QUOTED_MAX_VERSES:
        return None
    try:
        return bible.format_scripture_references(bible.convert_verse_ids_to_references([found[0]]))
    except Exception:
        return None
