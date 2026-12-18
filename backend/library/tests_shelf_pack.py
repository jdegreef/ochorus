from django.test import SimpleTestCase

from library.shelf_pack import clip, pack


class ShelfPackTests(SimpleTestCase):
    def test_clip_ends_on_a_word_with_an_ellipsis(self):
        self.assertEqual(clip("short"), "short")
        self.assertEqual(clip("alpha beta, gamma delta", 12), "alpha beta…")

    def test_pack_tables_authors_and_topics(self):
        a = {"slug": "a", "name": "A", "bio": "b " * 300}
        rows = [
            {"slug": "x", "language": "en", "updated_at": "t", "author": a,
             "topics": [{"slug": "prayer", "title": "Prayer"}], "summary": "s"},
            {"slug": "y", "language": "en", "author": a, "topics": [], "summary": "s"},
        ]
        out = pack(rows, clip_fields=("summary",))
        self.assertEqual(list(out["authors"]), ["a"])
        self.assertLessEqual(len(out["authors"]["a"]["bio"]), 221)
        self.assertEqual(out["topics"], {"prayer": "Prayer"})
        self.assertEqual(
            out["items"][0], {"slug": "x", "author": "a", "topics": ["prayer"], "summary": "s"}
        )
        # An empty topic list is a value, not a blank: the row keeps it.
        self.assertEqual(out["items"][1]["topics"], [])
        # The input rows are not mutated.
        self.assertEqual(rows[0]["author"], a)

    def test_blank_values_are_named_once(self):
        rows = [
            {"slug": "x", "hook": "", "series": None, "modern": False, "n": 0, "author": "a"},
            {"slug": "y", "hook": "Read it", "series": None, "modern": True, "n": 3, "author": "a"},
        ]
        out = pack(rows)
        self.assertEqual(out["blank"], {"hook": "", "series": None, "modern": False})
        self.assertEqual(out["items"][0], {"slug": "x", "n": 0, "author": "a", "topics": []})
        self.assertEqual(out["items"][1]["hook"], "Read it")
