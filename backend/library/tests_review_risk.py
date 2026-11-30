"""The review queue's risk score: what it counts, and that it explains itself."""

from __future__ import annotations

from django.test import SimpleTestCase

from . import review_risk


def row(**kw):
    base = {
        "notes": {"self_rendered": 0, "settled": 0},
        "notes_recorded": True,
        "chapters": None,
        "words": 0,
        "impact": {"score": 0},
    }
    base.update(kw)
    return base


class RiskTests(SimpleTestCase):
    def test_a_clean_unread_short_item_is_the_floor(self):
        r = review_risk.risk(row())
        self.assertEqual((r["score"], r["reasons"]), (1, []))

    def test_unsettled_verses_count_and_settled_ones_do_not(self):
        open_ = review_risk.risk(row(notes={"self_rendered": 4, "settled": 1}))
        done = review_risk.risk(row(notes={"self_rendered": 4, "settled": 4}))
        self.assertEqual(open_["likelihood"], 1 + 3 * review_risk.PER_UNSETTLED_VERSE)
        self.assertIn("3 unverified verses left", open_["reasons"])
        self.assertEqual(done["likelihood"], 1)

    def test_never_examined_is_riskier_than_examined_and_clean(self):
        self.assertGreater(
            review_risk.risk(row(notes_recorded=False))["score"],
            review_risk.risk(row())["score"],
        )

    def test_readers_multiply_the_likelihood(self):
        quiet = review_risk.risk(row(notes_recorded=False))
        read = review_risk.risk(row(notes_recorded=False, impact={"score": 40}))
        self.assertGreater(read["score"], quiet["score"])
        self.assertEqual(read["likelihood"], quiet["likelihood"])
        self.assertIn("read often", read["reasons"])

    def test_size_is_capped(self):
        huge = review_risk.risk(row(chapters=500))
        self.assertEqual(huge["likelihood"], 1 + review_risk.CHAPTER_CAP)
        self.assertIn("long (500 chapters)", huge["reasons"])
        self.assertEqual(
            review_risk.risk(row(words=999_999))["likelihood"],
            1 + review_risk.WORDS_CAP,
        )
