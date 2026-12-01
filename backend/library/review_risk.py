"""How risky is it that a reader meets a mistake in this unreviewed edition?

Reader impact (`review_impact`) says how many people an edition reaches, but
not how likely it is to be wrong. A well-read sermon whose verses were all
checked against the Bible is a smaller risk than a less-read book with twelve
verses the pipeline had to render itself and nobody has looked at.

risk = exposure × likelihood, where

- **likelihood** counts what can be wrong: each verse still unsettled (the
  pipeline rendered it itself, and no decision has been recorded), whether the
  edition was ever examined (no notes at all means nobody knows), and its size
  (more text, more places for a slip);
- **exposure** grows with the reader-impact score, on a log scale so one very
  popular book can't drown the rest of the queue.

Every point is explained in `reasons`, so the number can be trusted or argued
with. Pure, and computed from fields the queue already loaded: no query.
"""

from __future__ import annotations

import math

# Likelihood points.
PER_UNSETTLED_VERSE = 3
UNSETTLED_CAP = 36
UNEXAMINED = 15
PER_CHAPTER = 1
CHAPTER_CAP = 20
WORDS_PER_POINT = 500
WORDS_CAP = 10
BASE = 1


def _size_points(row: dict) -> tuple[int, str]:
    chapters = row.get("chapters") or 0
    if chapters:
        pts = min(CHAPTER_CAP, chapters * PER_CHAPTER)
        return pts, f"{chapters} chapters"
    words = row.get("words") or 0
    pts = min(WORDS_CAP, words // WORDS_PER_POINT)
    return pts, f"{words:,} words"


def risk(row: dict) -> dict:
    """``{"score", "likelihood", "exposure", "reasons"}`` for one queue row.

    Reads ``notes`` (self_rendered, settled), ``notes_recorded``, ``chapters`` /
    ``words`` and ``impact.score`` — the fields `AdminReviewQueueView` sets.
    """
    notes = row.get("notes") or {}
    reasons: list[str] = []
    likelihood = BASE

    unsettled = max(0, (notes.get("self_rendered") or 0) - (notes.get("settled") or 0))
    if unsettled:
        likelihood += min(UNSETTLED_CAP, unsettled * PER_UNSETTLED_VERSE)
        reasons.append(
            f"{unsettled} unverified verse{'s' if unsettled != 1 else ''} left"
        )
    if not row.get("notes_recorded"):
        likelihood += UNEXAMINED
        reasons.append("never examined (no scripture notes)")
    size, size_label = _size_points(row)
    if size:
        likelihood += size
        reasons.append(f"long ({size_label})")

    impact = (row.get("impact") or {}).get("score") or 0
    exposure = 1 + math.log1p(max(0.0, float(impact)))
    if impact:
        reasons.append("read often" if exposure >= 3 else "has readers")

    return {
        "score": round(likelihood * exposure),
        "likelihood": likelihood,
        "exposure": round(exposure, 2),
        "reasons": reasons,
    }
