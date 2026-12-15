"""Finding a person by the way readers actually type their name.

Full-text search tokenises a name the way it tokenises prose, which is wrong
for people:

* initials don't meet the name they stand for — "d l moody" asks for the
  lexeme ``d``, which "Dwight L. Moody" doesn't hold, so Moody's own author row
  never matched while R. A. Torrey's bio (which mentions "D. L. Moody") did;
* run-together initials are one opaque token — "D.L. Moody" parses as ``d.l``
  and ``moodi``, so it matched nothing of Moody's at all;
* a missing middle initial or a misspelt surname ("Charles Spurgen") is a miss.

So people are matched here, in Python, against the few hundred author names:
each query word is paired with a word of the name — exactly, as a prefix, as
an initial, or (five letters and up) as a near-spelling. What comes back says
how strongly the query names each person, so search can rank the person first,
mark an unmistakable naming as the top result, and rewrite the query for the
other types ("d l moody prayer" also searches "Dwight L Moody prayer") so a
person's books and sermons are found by the same spelling that found them.

Pure functions over ``(pk, name)`` pairs: nothing here touches the database.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass, field

#: Words a reader may put around a name that no name in the library spells out
#: ("St. Augustine", "Rev. Spurgeon", "Pastor Hsi"). Skipped when unmatched,
#: used when the name does carry them ("Brother Lawrence").
OPTIONAL = frozenset(
    {
        "st", "saint", "rev", "revd", "reverend", "dr", "mr", "mrs", "pastor",
        "father", "fr", "brother", "sister", "mother", "bishop", "the", "of",
        "by", "author", "and",
    }
)

#: Joining words inside names ("Basil of Caesarea", "Julian of Norwich"): never
#: a surname, and never enough on their own to say a query names someone.
PARTICLES = frozenset({"of", "the", "de", "von", "van", "der", "da", "la", "le", "old"})

#: Per-word match strengths. An exact word beats a prefix beats a typo beats an
#: initial — "c s lewis" is named by its surname, carried by its initials.
EXACT, PREFIX, FUZZY, INITIAL = 3.0, 2.0, 1.5, 1.0

_FUZZY_MIN_LEN = 5
_FUZZY_RATIO = 0.84
#: A looser bar for a word of a name whose OTHER word was typed in full: beside
#: "charles", "sprñutgeon" (0.78) and "speon" (0.77) are Spurgeon, though alone
#: either is too far from it to say so. Same first letter too, so the full word
#: alone doesn't carry a stranger ("charles finney" is no Charles Simeon).
_ANCHORED_RATIO = 0.75


#: Letters written more than one way in names: Arabic alef forms, tā' marbūṭa
#: and alef maqṣūra, the tatweel, and the katakana long-vowel mark (ムーディー,
#: ムーディ and ムディ are one name).
_VARIANTS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ة": "ه", "ى": "ي", "ـ": None, "ー": None})

#: Ethiopic writes a syllable as ONE character, its consonant row and vowel order
#: together (ሰ ሱ ሲ ሳ ሴ ስ ሶ ሷ are se su si sa sē s(ɨ) so swa), and readers slip
#: on the vowel: "ሉተረ" for ሉተር, "ጴጥሮሰ" for ጴጥሮስ (the admin's unanswered
#: searches, 2026-12). So a letter folds to its row's first form, the way a Latin
#: accent goes. The rows are eight code points wide from U+1200; punctuation and
#: numerals (U+1360 on) are left alone.
_ETHIOPIC_FIRST, _ETHIOPIC_LAST = 0x1200, 0x135A
_VARIANTS.update(
    {
        cp: _ETHIOPIC_FIRST + (cp - _ETHIOPIC_FIRST) // 8 * 8
        for cp in range(_ETHIOPIC_FIRST, _ETHIOPIC_LAST + 1)
        if unicodedata.category(chr(cp)) == "Lo"
    }
)


def letters(word: str) -> int:
    """How long ``word`` is for a length threshold: an Ethiopic character is a
    whole syllable, consonant and vowel, so it counts as two letters ("ሉተር" is
    as long as "lutr"). Every other character counts once."""
    return len(word) + sum(
        1 for c in word if _ETHIOPIC_FIRST <= ord(c) <= _ETHIOPIC_LAST
    )


def fold(text: str) -> str:
    """Lowercase with accents and spelling variants removed ("Frères" →
    "freres", "أوغسطينوس" → "اوغسطينوس", "ሉተር" → "ለተረ"). Combining marks go —
    Latin accents, Arabic vowel points, the Devanagari nukta — the same on both
    sides of a match, so "ज़" and "ज" spellings meet."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    unmarked = "".join(c for c in decomposed if not unicodedata.combining(c))
    # Recomposed, or Hangul stays as loose jamo and no Korean word is whole.
    return unicodedata.normalize("NFC", unmarked).translate(_VARIANTS).lower()


_POSSESSIVE = re.compile(r"['’]s\b", re.IGNORECASE)

#: Amharic writes "of" as a prefix: የሉተር is "Luther's", የጴጥሮስ "of Peter".
_AM_OF = "የ"


def bare(word: str) -> str:
    """``word`` without the Amharic possessive prefix የ, if two letters remain —
    the Amharic counterpart of the Korean particle ``strip_particle`` drops. Read
    off the word as typed (before ``fold``, which would merge የ with ይ, ያ …)."""
    return word[1:] if word.startswith(_AM_OF) and len(word) >= 3 else word


def words(text: str) -> list[str]:
    """``text`` as folded words; punctuation splits, so "D.L." is ``d``, ``l``,
    and a possessive goes ("Moody's" is ``moody``, not ``moody`` + ``s``; an
    Amharic የ-, see ``bare``).

    A word is letters, digits and the marks written on them (Devanagari vowel
    signs are marks, and must not split "मार्टिन"); a Korean word loses a
    trailing particle ("무디의" is 무디), as the Korean query does in fts."""
    from .fts import strip_particle

    return [strip_particle(fold(bare(w))) for w in _split(text)]


def _split(text: str) -> list[str]:
    """``text``'s words as typed, one for each of ``words``."""
    text = unicodedata.normalize("NFC", _POSSESSIVE.sub("", text or ""))
    return "".join(c if unicodedata.category(c)[0] in "LNM" else " " for c in text).split()


def _kept(q: str) -> str:
    """``q`` without its ``-excluded`` words and ``OR``s."""
    return " ".join(c for c in (q or "").split() if not c.startswith("-") and c != "OR")


def asked_for(q: str) -> list[str]:
    """The words of ``q`` a person could be named by: no ``-excluded`` word
    (``moody -torrey`` asks for Moody, never Torrey) and no ``OR``."""
    return words(_kept(q))


@dataclass(frozen=True)
class _Name:
    pk: object
    name: str
    tokens: tuple[str, ...]
    surname: str
    #: Matched by another name than the library's own (an alias, or the name
    #: as another language writes it).
    other: bool = False


def _surname(name: str, tokens: list[str]) -> str:
    """The last real word outside any parenthesis: "Mary Stone (Shi Meiyu)" →
    "stone"; "Basil of Caesarea" → "caesarea"; "Boethius" → "boethius"."""
    outer = words(re.sub(r"\(.*?\)", " ", name)) or tokens
    real = [t for t in outer if len(t) > 1 and t not in PARTICLES]
    return real[-1] if real else (outer[-1] if outer else "")


def _strength(typed: str, word: str) -> float:
    if typed == word:
        return EXACT
    if len(typed) == 1:
        return INITIAL if word.startswith(typed) else 0.0
    # A prefix long enough to be meant ("spurg"), not a word that happens to
    # open a name ("christ" of Christenson, "ruth" of Rutherford).
    if letters(typed) >= 4 and word.startswith(typed) and len(typed) >= 0.6 * len(word):
        return PREFIX
    if _close(typed, word, _FUZZY_RATIO):
        return FUZZY
    return 0.0


def _close(typed: str, word: str, ratio: float) -> bool:
    """Whether ``typed`` is a misspelling of ``word``: both long enough to judge,
    and at least ``ratio`` alike."""
    return (
        letters(typed) >= _FUZZY_MIN_LEN
        and letters(word) >= _FUZZY_MIN_LEN
        and difflib.SequenceMatcher(None, typed, word).ratio() >= ratio
    )


def _initials(typed: str, tokens: tuple[str, ...], free: list[int]) -> list[int]:
    """Name words a run of initials stands for, in order — "dl" over "Dwight
    L. Moody" is [0, 1] — or [] when ``typed`` isn't this person's initials (and
    so is an ordinary word: "on" in "moody on prayer")."""
    if not (2 <= len(typed) <= 3 and typed.isalpha()) or typed in OPTIONAL:
        return []
    run: list[int] = []
    for letter in typed:
        nxt = next(
            (j for j in free if j not in run and (not run or j > run[-1])
             and tokens[j].startswith(letter)),
            None,
        )
        if nxt is None:
            return []
        run.append(nxt)
    return run


@dataclass
class PersonMatch:
    """How a query names one person."""

    pk: object
    name: str
    #: The name's surname as folded ("moody"), for a snippet to centre on.
    surname: str
    #: Found by the surname, not only by a first name ("john").
    by_surname: bool
    #: Found through another name (an alias, or another language's spelling).
    other: bool
    score: float
    #: Every word of the query is part of the name (or a skippable honorific):
    #: the query is this person's name, not a name plus other words.
    whole: bool
    #: The query words the name consumed, and those it left (the rest of the
    #: query: "prayer" in "moody prayer") — folded, as ``words`` gives them.
    used: list[int] = field(default_factory=list)
    rest: list[str] = field(default_factory=list)
    #: ``rest`` as the reader typed it, for a text search to look for: folded,
    #: "oración" and "ጸሎት" would be words no text holds.
    rest_typed: list[str] = field(default_factory=list)

    @property
    def named(self) -> bool:
        """The query unmistakably IS this person's name — the top-result test.

        Two or more name words and nothing else, so "d l moody", "dwight moody"
        and "c. s. lewis" qualify, while a lone surname ("moody", "sunday",
        "law") doesn't: one word may as well be the subject as the person.
        """
        return self.whole and len(self.used) >= 2


class People:
    """The author names one search matches against (built once per request)."""

    def __init__(self, rows):
        """``rows``: ``(pk, name)``, or ``(pk, other_name, name)`` for a name the
        person is also known by (library/search_aliases.py), matched like any
        other but reported — and rewritten — as ``name``."""
        self._names = []
        for pk, spelt, *display in rows:
            tokens = words(spelt)
            if tokens:
                name = display[0] if display else spelt
                self._names.append(
                    _Name(pk, name, tuple(tokens), _surname(spelt, tokens), bool(display))
                )

    def match(self, q: str) -> list[PersonMatch]:
        """Everyone the query names, strongest first.

        A person matches when the query holds their surname (exactly, as a
        prefix, or misspelt) — or a first name typed in full ("dwight") — and
        every single-letter word of the query is one of their initials: "d l
        moody" names Dwight L. Moody, not every Moody.
        """
        typed = asked_for(q)
        if not typed:
            return []
        raw = _split(_kept(q))
        found = [m for n in self._names if (m := self._match_one(typed, raw, n))]
        found.sort(key=lambda m: (-m.whole, -m.score, m.name))
        # One answer per person: the best of their names.
        seen: set = set()
        return [m for m in found if not (m.pk in seen or seen.add(m.pk))]

    def _match_one(
        self, typed: list[str], raw: list[str], person: _Name
    ) -> PersonMatch | None:
        free = list(range(len(person.tokens)))  # name words not yet used
        used: list[int] = []
        rest: list[str] = []
        score = 0.0
        surname_hit = False
        full_word_hit = False
        for i, t in enumerate(typed):
            best, best_j = 0.0, -1
            for j in free:
                s = _strength(t, person.tokens[j])
                # Of equal strengths, the earlier name word: initials read in order.
                if s > best:
                    best, best_j = s, j
            if best == 0.0:
                if len(t) == 1:
                    return None  # an initial this person doesn't have
                run = _initials(t, person.tokens, free)
                if run:  # "dl moody", "CH Spurgeon": initials typed together
                    for j in run:
                        free.remove(j)
                    used.append(i)
                    score += INITIAL * len(run)
                else:
                    rest.append((i, t))
                continue
            if t in PARTICLES:
                # "of" in "catherine of siena" belongs to the name, but never
                # counts as naming anyone: "the great" is not Gregory the Great.
                if best == EXACT:
                    free.remove(best_j)
                else:
                    rest.append((i, t))
                continue
            free.remove(best_j)
            used.append(i)
            score += best
            word = person.tokens[best_j]
            if word == person.surname and best >= FUZZY:
                surname_hit = True
            if best == EXACT and letters(t) >= 3 and t not in PARTICLES:
                full_word_hit = True
        if full_word_hit:
            # A name word typed in full anchors a rougher spelling of another.
            for i, t in list(rest):
                j = next(
                    (j for j in free if t[0] == person.tokens[j][0]
                     and _close(t, person.tokens[j], _ANCHORED_RATIO)),
                    None,
                )
                if j is None:
                    continue
                free.remove(j)
                rest.remove((i, t))
                used.append(i)
                score += FUZZY
                surname_hit = surname_hit or person.tokens[j] == person.surname
        if not (surname_hit or full_word_hit):
            return None
        # A first name alone ("john") is a weak naming; a surname, a strong one.
        if surname_hit:
            score += EXACT
        # An honorific is skippable before the name ("st augustine", "rev
        # spurgeon"); after it, it is something else asked for ("moody mother").
        first = min(used)
        rest = [(i, t) for i, t in rest if not (t in OPTIONAL and i < first)]
        whole = not rest
        # Covering more of the name is a better match: "dwight l moody" over a
        # "dwight moody" that left the initial unread.
        score += len(used) / len(person.tokens)
        return PersonMatch(
            pk=person.pk,
            name=person.name,
            surname=person.surname,
            by_surname=surname_hit,
            other=person.other,
            score=score,
            whole=whole,
            used=used,
            rest=[t for _, t in rest],
            rest_typed=[raw[i] for i, _ in rest],
        )

    def rewrite(self, q: str, found: list[PersonMatch] | None = None) -> str | None:
        """``q`` with the person it names spelt as the library spells them.

        For the types that match an author by the name baked into their vector
        (books, chapters, sermons): "d.l. moody prayer" → "dwight l moody
        prayer". None when there is nothing to rewrite — no one is named by two
        or more words, the naming is a tie, the query uses websearch syntax, or
        the typed name already is the library's spelling.
        """
        if re.search(r"(^|\s)-|\bOR\b|\"", q):
            return None  # websearch syntax: rewriting would drop its operators
        top = strongest(self.match(q) if found is None else found)
        if top is None:
            return None
        rewritten = " ".join([*words(top.name), *top.rest_typed])
        return None if words(rewritten) == words(q) else rewritten


def strongest(found: list[PersonMatch]) -> PersonMatch | None:
    """The person a query names by two or more words — or by one word of
    another name of theirs ("Муді", "Lutero"), which no text of the library's
    spells — when nobody ties: "john w…" between two Johns names no one."""
    strong = [m for m in found if len(m.used) >= 2 or (m.other and m.by_surname)]
    if not strong:
        return None
    top = strong[0]
    if len(strong) > 1 and (strong[1].whole, strong[1].score) == (top.whole, top.score):
        return None
    return top
