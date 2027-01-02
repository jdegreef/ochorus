"""Which shipped works still quote a language's OLD Bible?

Five languages switched to the Open Word Bible after works had already shipped
in them (CLAUDE.md, Sourcing): those works quote the Bible the language used
before, and are candidates for re-quoting. Nothing in the content model records
which Bible a translation quoted, so this reads the one place that does: each
work's translation notes (`fixtures/translation_notes/<kind>/<slug>.<lang>.json`),
whose rows name their `source_file` and whose `note` names the Bible.

It is an ESTIMATE and says so. A work counts as "on the old Bible" when its
notes carry at least one quotation and never name OWB. A re-quote that didn't
update its notes, or a verse kept on purpose (an author arguing from a word),
shows up here too; `manage.py requote_inventory` is the ground truth for one
work, and the Bible page says that.

The notes are part of the API image and only change with a deploy, so one
parse per language per process is cached.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

NOTES = Path(__file__).resolve().parent / "fixtures" / "translation_notes"
KINDS = ("book", "sermon", "bio")
_OWB = re.compile(r"\bOWB\b|Open Word Bible", re.I)
QUOTING = {"mined", "self_rendered"}


# The languages the founder moved to OWB everywhere (CLAUDE.md, Sourcing). Kept
# here as well as read off `Language.bible_code`, because a language's settings
# can lag the decision (Vietnamese's still named Cadman after the switch), and
# the page should say so rather than hide that language's backlog.
OWB_EVERYWHERE = frozenset({"am", "sw", "ja", "vi", "ru", "zh", "id", "fa", "tl", "ha", "pa", "ur"})


def is_owb(bible_code: str) -> bool:
    return (bible_code or "").startswith("owb-")


def quotes_owb(code: str, bible_code: str) -> bool:
    """Does this language quote OWB, by its settings or by the founder's decision?"""
    return code in OWB_EVERYWHERE or is_owb(bible_code)


def _classify(d: dict) -> tuple[int, str] | None:
    """(quotations, the Bible the notes name) for one notes file, or None when
    the work quotes no Scripture or its notes already name OWB."""
    refs = [r for r in d.get("references") or [] if r.get("status") in QUOTING]
    if not refs:
        return None
    sources = [r.get("source_file") or "" for r in refs]
    text = json.dumps(d.get("note") or "", ensure_ascii=False) + " " + " ".join(sources)
    if _OWB.search(text):
        return None
    # The most-named source that looks like a Bible, not a sibling notes file.
    named = [s for s in sources if s and not s.endswith(".json")]
    source = max(set(named), key=named.count) if named else ""
    return len(refs), source


@lru_cache(maxsize=32)
def backlog(language: str) -> tuple[dict, ...]:
    """Works in ``language`` whose notes quote Scripture and never name OWB."""
    out = []
    for kind in KINDS:
        for path in sorted((NOTES / kind).glob(f"*.{language}.json")):
            try:
                d = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if d.get("language") != language:
                continue
            got = _classify(d)
            if got is None:
                continue
            quotations, source = got
            out.append(
                {
                    "type": kind,
                    "slug": d.get("slug") or path.name.split(".")[0],
                    "quotations": quotations,
                    "source": source,
                }
            )
    out.sort(key=lambda r: (-r["quotations"], r["type"], r["slug"]))
    return tuple(out)
