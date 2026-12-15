"""Build *The Didache* and *The Epistle of Barnabas* from CCEL's Lightfoot text.

Both works come from J. B. Lightfoot and J. R. Harmer's *The Apostolic Fathers*
(Macmillan, 1891; public domain) as CCEL keys it (``lightfoot/fathers``, the
same source as ``build_ignatius``). The 1891 introductory note says the
translations of these two works were "based upon rough notes found among
[Lightfoot's] papers" and seen through the press by Harmer, so both names go on
the subtitle.

CCEL prints each work on one page, a ``<h2>Did. N</h2>`` / ``<h2>Barn. N</h2>``
heading over each of its short chapters (16 and 21), one ``<p>`` per verse, and
the Didache's prayers as verse tables. A short chapter is a citation unit, not a
reading one, so this command groups them into thematic reading chapters
(``DIDACHE`` / ``BARNABAS`` below), each original chapter kept as an
``<h3>Chapter N</h3>`` subhead so a reader can still find "Didache 7". Verses
split mid-sentence are rejoined; the prayers become ``<blockquote>`` lines.

The CCEL e-text carries keying slips. Each entry in ``FIXES`` was checked
against the 1891 printing (Internet Archive ``apostolicfathers00lighuoft``) and
restores what the book prints; the e-text's American spelling is left alone.

No ``catalog.py`` entry: a plain ``import_ccel`` could not reproduce the grouping.
``seed_books`` creates both books (and their authors, from ``authors.json``) on
deploy. Idempotent.

    DJANGO_DEBUG=true uv run python manage.py build_barnabas_didache
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from library import english_audit
from library.content_fixtures import book_sort_order
from library.corrections import settled_chapter_body
from library.ingest import clean_fragment, word_count
from library.management.commands.import_ccel import fetch
from library.models import Author, Book, Chapter
from library.quote_marks import convert as curl_quotes
from library.quote_marks import curl_singles

SOURCE = "https://ccel.org/ccel/lightfoot/fathers"
SUBTITLE = "Translated by J. B. Lightfoot and J. R. Harmer"

ROMAN = [
    "",
    "I",
    "II",
    "III",
    "IV",
    "V",
    "VI",
    "VII",
    "VIII",
    "IX",
    "X",
    "XI",
    "XII",
    "XIII",
    "XIV",
    "XV",
    "XVI",
    "XVII",
    "XVIII",
    "XIX",
    "XX",
    "XXI",
]


@dataclass(frozen=True)
class Work:
    slug: str
    title: str
    stem: str
    marker: str  # the CCEL chapter heading prefix, e.g. "Did."
    last: int  # the work's last original chapter
    author: str
    author_stub: dict
    groups: list[tuple[str, int, int]]  # (reading-chapter title, first, last)
    fixes: list[tuple[str, str]]
    publication_year: int
    cover_color: str
    description: str
    attribution: str
    qa: list[dict]


DIDACHE = Work(
    slug="the-didache",
    title="The Didache",
    stem="fathers.ii.xii",
    marker="Did.",
    last=16,
    author="anonymous",
    author_stub={"name": "Anonymous"},
    groups=[
        ("The Two Ways", 1, 6),
        ("Baptism, Prayer and the Thanksgiving", 7, 10),
        ("Apostles, Prophets and Teachers", 11, 13),
        ("The Lord’s Day and the Last Days", 14, 16),
    ],
    fixes=[
        ("love them that hate you that hate you,", "love them that hate you,"),
        ("and ask not back for the Father", "and ask not back; for the Father"),
        (
            "that which is thy own, ask it not back",
            "that which is thine own, ask it not back",
        ),
        ("until thou have learnt", "until thou shalt have learnt"),
        ("covet thy neighbors goods", "covet thy neighbor's goods"),
        ("say that anything is thy own", "say that anything is thine own"),
        ("foul--speaking", "foul-speaking"),
        ("for that which is evil-from whom", "for that which is evil; from whom"),
        ("Then as regarding the broken bread", "Then as regards the broken bread"),
        ("But every time prophet", "But every true prophet"),
        ("for I ama a great king", "for I am a great king"),
        ("the hour the hour in which", "the hour in which"),
    ],
    publication_year=100,
    cover_color="#4a3e2e",
    description=(
        "The oldest surviving manual of Christian practice, written in the late first or "
        "early second century and lost for centuries until a copy turned up in a "
        "Constantinople manuscript dated 1056. It sets out the two ways, of life and of "
        "death, and then gives the church’s earliest instructions outside the New "
        "Testament: how to baptize, when to fast, the Lord’s Prayer three times a day, "
        "the thanksgiving at the Lord’s table, how to welcome travelling apostles and "
        "prophets and test the false, gathering on the Lord’s Day, choosing bishops and "
        "deacons, and a closing call to watch for the Lord’s coming. Its compiler is "
        "unknown; its title credits the teaching to the twelve apostles."
    ),
    attribution=(
        "Public domain — The Teaching of the Lord to the Gentiles by the Twelve Apostles "
        "(the Didache, late first or early second century), translated by J. B. Lightfoot "
        "and J. R. Harmer, The Apostolic Fathers (1891). Text from the Christian Classics "
        "Ethereal Library, checked against the 1891 printing."
    ),
    qa=[
        {
            "question": "What is the Didache?",
            "answer": "The Didache, or Teaching of the Twelve Apostles, is a short manual of "
            "Christian life and worship from the earliest days of the church. Its first "
            "part teaches the way of life and the way of death; its second gives "
            "directions for baptism, fasting, prayer, the thanksgiving at the Lord’s "
            "table, the treatment of apostles and prophets, and the choosing of bishops "
            "and deacons, and it closes with a warning to watch for the Lord’s coming.",
        },
        {
            "question": "Who wrote the Didache, and when?",
            "answer": "No one knows who compiled it. Its full title is The Teaching of the Lord to "
            "the Gentiles by the Twelve Apostles, which credits the teaching to the "
            "apostles rather than claiming one of them wrote it. Its translators dated it "
            "to the end of the first century or the beginning of the second, because "
            "prophets still travel among the churches and the agape meal is still part "
            "of the Lord’s Supper.",
        },
        {
            "question": "What are the two ways?",
            "answer": "“There are two ways, one of life and one of death, and there is a great "
            "difference between the two ways.” The way of life is to love the God who "
            "made you and your neighbor as yourself, and the teaching spells it out: "
            "bless those who curse you, give to everyone who asks, keep from murder, "
            "adultery, theft and lies, and do not abandon the commandments of the Lord. "
            "The way of death is a list of the sins that lead away from God.",
        },
        {
            "question": "What does the Didache say about baptism?",
            "answer": "It says to baptize in the name of the Father and of the Son and of the Holy "
            "Spirit in living, that is running, water. If there is no running water, "
            "other water will do, and cold is preferred to warm; if neither is to hand, "
            "water is poured on the head three times in the threefold name. The one "
            "baptizing and the one being baptized should fast beforehand.",
        },
        {
            "question": "How did the Didache teach Christians to pray?",
            "answer": "It gives the Lord’s Prayer as the Lord commanded in His Gospel, ending “for "
            "Thine is the power and the glory for ever and ever”, and says to pray it "
            "three times a day. It also gives the thanksgivings over the cup and the "
            "broken bread, with the prayer that as the bread once scattered on the "
            "mountains became one, so the church may be gathered from the ends of the "
            "earth into God’s kingdom.",
        },
        {
            "question": "How were Christians to recognise a false prophet?",
            "answer": "A travelling apostle was to stay no more than a day or two; one who stayed "
            "three days, or asked for money, was a false prophet. Prophets were known by "
            "whether they had the ways of the Lord: one who ordered a meal in the Spirit "
            "and ate it, or taught the truth but did not do it, was false. Anyone who "
            "said in the Spirit “Give me silver” was not to be heeded.",
        },
    ],
)

BARNABAS = Work(
    slug="the-epistle-of-barnabas",
    title="The Epistle of Barnabas",
    stem="fathers.ii.xiii",
    marker="Barn.",
    last=21,
    author="barnabas",
    author_stub={"name": "Barnabas"},
    groups=[
        ("The Sacrifice and the Fast God Desires", 1, 3),
        ("The Last Times and the Covenant", 4, 4),
        ("Why the Lord Suffered in the Flesh", 5, 6),
        ("The Scapegoat and the Red Heifer", 7, 8),
        ("Circumcision and the Laws of Food", 9, 10),
        ("The Water and the Cross", 11, 12),
        ("The Heirs of the Covenant", 13, 14),
        ("The Sabbath and the Temple", 15, 16),
        ("The Way of Light", 17, 19),
        ("The Way of the Black One, and Farewell", 20, 21),
    ],
    fixes=[
        ("I Bid you greeting", "I bid you greeting"),
        ("*", ""),  # CCEL's marker for Lightfoot's obelus (a corrupt passage)
        ("saith the Lord I am full of whole", "saith the Lord? I am full of whole"),
        (
            "blood of bulls and of goats desire not",
            "blood of bulls and of goats I desire not",
        ),
        ("seen of Me. or who required", "seen of Me. For who required"),
        ("it is in vain; incense", "it is vain; incense"),
        ("Did command your fathers", "Did I command your fathers"),
        ("the fast which have chosen", "the fast which I have chosen"),
        ("shall arise another king", "shall arise a little king"),
        ("I saw the forth beast", "I saw the fourth beast"),
        ("even tablets of stone", "even tables of stone"),
        (
            "led to slaughter, as a lamb is dumb",
            "led to the slaughter, and as a lamb that is dumb",
        ),
        ("Spare My soul form the sword", "Spare My soul from the sword"),
        (
            "draw nigh unto the servant of the Lord,",
            "draw nigh unto the servant of the Lord.",
        ),
        ("into the fountains of Zion", "into the foundations of Zion"),
        ("became the head and the corner", "became the head of the corner"),
        ("evildoers gathered around Me", "evildoers gathered about Me"),
        ("What sayeth the other prophet", "What saith the other prophet"),
        ("which the Lord swear unto Abraham", "which the Lord sware unto Abraham"),
        (
            "Whatsoever shall not observe the fast",
            "Whosoever shall not observe the fast",
        ),
        ("offered upon the alter", "offered upon the altar"),
        ("The one at the alter", "The one at the altar"),
        ("they listened to Me", "they listened unto Me"),
        ("the voice of My servant. ~y And again", "the voice of My servant. And again"),
        ("Hear the words of the Lord", "Hear the word of the Lord"),
        ("circumcised in to your Lord", "circumcised to your Lord"),
        ("Behold, sayith the Lord", "Behold, saith the Lord"),
        ("thus sayith Isaiah", "thus saith Isaiah"),
        ("three hundred In the eighteen", "three hundred. In the eighteen"),
        ("Ye shall not eat seine nor", "Ye shall not eat swine nor"),
        ("such men who now not how", "such men who know not how"),
        ("cuttle fish . Thou", "cuttle fish. Thou"),
        ("gone in the council of the ungodly", "gone in the counsel of the ungodly"),
        (
            "sinners in the council of the righteous",
            "sinners in the counsel of the righteous",
        ),
        ("Ye shall everything that divideth", "Ye shall eat everything that divideth"),
        ("signify before hand", "signify beforehand"),
        ("Whenever a tree shall be bended", "Whensoever a tree shall be bended"),
        (
            "what the Lord saith, how the Son of God",
            "what the Lord saith, how that the Son of God",
        ),
        (
            "covenant which He swear to the fathers",
            "covenant which He sware to the fathers",
        ),
        ("signifyeth", "signifieth"),
        ("seventh day. this He meaneth", "seventh day. This He meaneth"),
        ("His meaning ; it is", "His meaning; it is"),
        ("there is a temple, How then", "there is a temple. How then"),
        ("For it is written And it shall", "For it is written; And it shall"),
        ("whom the Spirit hath prepared", "whom the Spirit had prepared"),
        ("coveting thy neighbors goods", "coveting thy neighbor's goods"),
        (
            "hasty with thine own tongue, for the mouth is the snare",
            "hasty with thy tongue, for the mouth is a snare",
        ),
        ("Thou shall not hesitate", "Thou shalt not hesitate"),
        ("exhalation of power", "exaltation of power"),
        ("the milk and the honey Because", "the milk and the honey? Because"),
        ("Him that made them murderers", "Him that made them, murderers"),
        ("practice these things these things", "practice these things"),
        ("faithful councilors", "faithful counsellors"),
    ],
    publication_year=100,
    cover_color="#2e4a4a",
    description=(
        "An early Christian letter, written between the fall of Jerusalem in AD 70 and the "
        "revolt under Hadrian, that reads the Law and the Prophets as pointing everywhere to "
        "Christ. The scapegoat and the red heifer, circumcision and the laws of food, the "
        "Sabbath and the temple all become pictures of the cross and of a heart made new, "
        "where God now dwells. It closes with the two ways, of light and of darkness. The "
        "church of Alexandria received it as the work of Barnabas, Paul’s companion; the "
        "letter itself never makes that claim, and its writer is unknown."
    ),
    attribution=(
        "Public domain — The Epistle of Barnabas (c. AD 70–132), traditionally ascribed to "
        "Barnabas, translated by J. B. Lightfoot and J. R. Harmer, The Apostolic Fathers "
        "(1891). Text from the Christian Classics Ethereal Library, checked against the "
        "1891 printing."
    ),
    qa=[
        {
            "question": "What is the Epistle of Barnabas?",
            "answer": "It is an early Christian letter, written to believers the writer calls his "
            "sons and daughters, that sets out to make their knowledge as perfect as their "
            "faith. Most of it shows how the Law and the Prophets point to Christ and his "
            "cross; its last chapters set out the two ways, of light and of darkness.",
        },
        {
            "question": "Did Barnabas really write it?",
            "answer": "Probably not. Clement of Alexandria, writing around AD 200, ascribed it to "
            "the Barnabas who preached with Paul among the Gentiles, but the letter never "
            "claims to be by him, and its translators judged that the writer was someone "
            "else, perhaps an unknown namesake, most likely of Alexandria. How the name "
            "came to be attached to it is not known.",
        },
        {
            "question": "When was the Epistle of Barnabas written?",
            "answer": "After the destruction of Jerusalem by Titus in AD 70, which it mentions, and "
            "almost certainly before the war under Hadrian that ended in 135, which it "
            "would hardly have passed over. Lightfoot and Harmer favoured the reign of "
            "Vespasian, AD 70 to 79; other scholars place it decades later.",
        },
        {
            "question": "How does the letter read the Old Testament?",
            "answer": "It reads the Law as having a spiritual meaning all along. The scapegoat, "
            "crowned with scarlet wool, is a type of Jesus; Moses’ outstretched arms and "
            "the bronze serpent show the cross; the forbidden foods stand for kinds of "
            "men to avoid; and the true temple is the believer’s heart, made new by the "
            "forgiveness of sins so that God dwells there.",
        },
        {
            "question": "What does the letter say about the Sabbath and the Lord’s Day?",
            "answer": "It reads the six days of creation as six thousand years, after which the "
            "Son will come and the true Sabbath rest begin. Meanwhile, it says, "
            "“we keep the eighth day for rejoicing, in the which also Jesus rose from "
            "the dead”, an early witness to Christians gathering on the first day of "
            "the week.",
        },
        {
            "question": "What is the way of light?",
            "answer": "It is the life the letter calls its readers to: love Him that made you, "
            "fear Him that created you, glorify Him that redeemed you from death; be "
            "simple in heart and rich in spirit; love your neighbour more than your own "
            "soul; give without grumbling; make peace and confess your sins. Much of it "
            "is shared, nearly word for word, with the Didache.",
        },
    ],
)

WORKS = (DIDACHE, BARNABAS)

_BLOCK = re.compile(
    r"<h2[^>]*>(.*?)</h2>|<table class=\"verse\"[^>]*>(.*?)</table>|<p[^>]*>(.*?)</p>",
    re.S,
)
_TERMINAL = re.compile(r"[.?!:)\]’”'\"]$")


def _text(fragment: str) -> str:
    t = re.sub(r"<br\s*/?>", " ", fragment)
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def _sections(work: Work) -> dict[int, list[tuple[str, str]]]:
    """Original chapter number -> blocks, each ("p", text) or ("verse", [lines])."""
    page = fetch(f"https://ccel.org/ccel/lightfoot/{work.stem}.html")
    start = page.find('class="book-content"')
    end = page.find('id="book_navbar_bottom"', start)
    if start < 0 or end < 0:
        raise CommandError(f"{work.stem}: content area not found")
    out: dict[int, list] = {}
    current = None
    head = re.compile(re.escape(work.marker) + r"\s*(\d+)$")
    for m in _BLOCK.finditer(page[start:end]):
        h2, table, para = m.groups()
        if h2 is not None:
            hm = head.match(_text(h2))
            if hm:
                current = int(hm.group(1))
                out[current] = []
            continue
        if current is None:
            continue
        if table is not None:
            lines = [_text(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", table, re.S)]
            out[current].append(("verse", [ln for ln in lines if ln]))
        elif _text(para):
            out[current].append(("p", _text(para)))
    if sorted(out) != list(range(1, work.last + 1)):
        raise CommandError(
            f"{work.slug}: expected chapters 1–{work.last}, got {sorted(out)}"
        )
    return out


def _fix(text: str, fixes: list[tuple[str, str]], used: set[str]) -> str:
    for old, new in fixes:
        if old in text:
            text = text.replace(old, new)
            used.add(old)
    return text.replace("--", "—")


def _chapter_html(blocks: list, fixes, used) -> str:
    paras: list[str] = []
    parts: list[str] = []
    for kind, content in blocks:
        if kind == "verse":
            parts.extend(f"<p>{p}</p>" for p in paras)
            paras = []
            lines = "<br/>".join(
                html.escape(_fix(ln, fixes, used), quote=False) for ln in content
            )
            parts.append(f"<blockquote><p>{lines}</p></blockquote>")
            continue
        text = _fix(content, fixes, used)
        # A verse split mid-sentence rejoins the one before it.
        if paras and (not _TERMINAL.search(paras[-1]) or text[:1].islower()):
            paras[-1] = f"{paras[-1]} {html.escape(text, quote=False)}"
        else:
            paras.append(html.escape(text, quote=False))
    parts.extend(f"<p>{p}</p>" for p in paras)
    return "".join(parts)


def _chapters(work: Work) -> list[tuple[str, str]]:
    sections = _sections(work)
    used: set[str] = set()
    covered = [n for _, lo, hi in work.groups for n in range(lo, hi + 1)]
    if covered != list(range(1, work.last + 1)):
        raise CommandError(
            f"{work.slug}: groups do not cover chapters 1–{work.last} in order"
        )
    out = []
    for title, lo, hi in work.groups:
        body = "".join(
            f"<h3>Chapter {ROMAN[n]}</h3>"
            + _chapter_html(sections[n], work.fixes, used)
            for n in range(lo, hi + 1)
        )
        out.append((title, body))
    unused = [old for old, _ in work.fixes if old not in used]
    if unused:
        raise CommandError(
            f"{work.slug}: fixes that matched nothing (source moved?): {unused}"
        )
    return out


class Command(BaseCommand):
    help = "Build The Didache and The Epistle of Barnabas (dev DB) from CCEL's Lightfoot text."

    @transaction.atomic
    def handle(self, *args, **opts):
        # book_sort_order gives an uncommitted slug "one past the committed max",
        # the SAME value for both new works, so the second one takes the next.
        next_free = book_sort_order("\0uncommitted")
        for work in WORKS:
            order = book_sort_order(work.slug)
            if order >= next_free:
                order, next_free = next_free, next_free + 1
            self._build(work, order)

    def _build(self, work: Work, sort_order: int) -> None:
        author, created = Author.objects.get_or_create(
            slug=work.author, defaults=work.author_stub
        )
        if created:
            self.stdout.write(
                f"  (created author stub {work.author!r} — real bio lives in authors.json)"
            )
        chapters = _chapters(work)
        content = {
            "author": author,
            "title": work.title,
            "subtitle": SUBTITLE,
            "description": work.description,
            "attribution": work.attribution,
            "qa": work.qa,
            "publication_year": work.publication_year,
            "cover_color": work.cover_color,
            "source_url": SOURCE,
        }
        book, was_created = Book.objects.update_or_create(
            slug=work.slug,
            language="en",
            defaults=content,
            create_defaults={
                **content,
                "source_type": Book.SourceType.PUBLIC_DOMAIN,
                "is_published": True,
                "sort_order": sort_order,
            },
        )
        book.chapters.all().delete()
        for order, (title, body) in enumerate(chapters, start=1):
            # CCEL keys straight marks; the library sets curly ones.
            body, _ = curl_quotes(
                curl_singles(clean_fragment(body)), outer_guillemets=False
            )
            body = settled_chapter_body(work.slug, order, body)
            wc = word_count(body)
            if wc < 250:
                raise CommandError(
                    f"{work.slug} ch {order} ({title!r}): only {wc} words — aborted."
                )
            Chapter.objects.create(book=book, order=order, title=title, body_html=body)
            self.stdout.write(f"  ch {order:2}: {title[:44]:44} {wc:>6} words")
        book.refresh_from_db()
        english_audit.report(self, english_audit.audit_book(book), book.slug)
        verb = "Created" if was_created else "Rebuilt"
        self.stdout.write(
            self.style.SUCCESS(f"{verb} {work.title!r} — {book.chapter_count} chapters")
        )
