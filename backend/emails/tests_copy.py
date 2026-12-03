"""Every translated lifecycle email keeps the English shape (emails.copy)."""

from __future__ import annotations

import re

from django.test import SimpleTestCase

from emails.blocks import WORD_FIELDS, clean
from emails.copy import (
    COPY_DATA,
    DEFAULT_LOCALE,
    FRIEND,
    LIFECYCLE,
    is_blocks,
    step_copy,
)

PLACEHOLDER = re.compile(r"\{[a-z_]+\}")


def _placeholders(value) -> set[str]:
    text = " ".join(value) if isinstance(value, list) else str(value)
    return set(PLACEHOLDER.findall(text))


class CopyShapeTests(SimpleTestCase):
    def test_every_translation_matches_the_english_shape(self):
        for step, by_lang in LIFECYCLE.items():
            en = by_lang[DEFAULT_LOCALE]
            for lang, block in by_lang.items():
                with self.subTest(step=step, lang=lang):
                    if is_blocks(en) and not is_blocks(block):
                        # Not rolled out yet: this language still sends its own
                        # flat words, so it is held to the flat shape alone.
                        self._assert_flat_is_whole(block)
                    elif is_blocks(en):
                        self._assert_same_blocks(block, en)
                    else:
                        self._assert_same_flat(block, en)

    def _assert_same_flat(self, block, en):
        self.assertEqual(list(block), list(en), "same keys, same order")
        self.assertEqual(block["cta_path"], en["cta_path"])
        self.assertEqual(len(block["paragraphs"]), len(en["paragraphs"]))
        for key, value in en.items():
            if key == "cta_path":
                continue
            self.assertEqual(
                _placeholders(block[key]),
                _placeholders(value),
                f"placeholders in {key}",
            )
            self.assertTrue(block[key], f"{key} is empty")

    def _assert_flat_is_whole(self, block):
        for key in (
            "subject",
            "heading",
            "greeting",
            "paragraphs",
            "cta_label",
            "signoff",
        ):
            self.assertTrue(block.get(key), f"{key} is empty")

    def _assert_same_blocks(self, block, en):
        self.assertEqual(list(block), list(en), "same keys, same order")
        self.assertEqual(
            [b["type"] for b in block["blocks"]],
            [b["type"] for b in en["blocks"]],
            "same blocks",
        )
        for key in ("subject", "preheader"):
            self.assertEqual(_placeholders(block[key]), _placeholders(en[key]))
            self.assertTrue(block[key], f"{key} is empty")
        for mine, theirs in zip(block["blocks"], en["blocks"], strict=True):
            if mine["type"] == "button":
                self.assertEqual(mine["path"], theirs["path"])
            for field in WORD_FIELDS:
                if field in theirs:
                    self.assertTrue(mine.get(field), f"{mine['type']} {field} is empty")
                    self.assertEqual(
                        _placeholders(mine[field]), _placeholders(theirs[field])
                    )

    def test_blocks_written_in_code_are_ones_the_designer_keeps(self):
        # clean() is what the designer saves: a block it would drop or change
        # would make the editor open on something other than the email sent.
        for step, by_lang in LIFECYCLE.items():
            for lang, block in by_lang.items():
                if is_blocks(block):
                    with self.subTest(step=step, lang=lang):
                        self.assertEqual(clean(block["blocks"]), block["blocks"])

    def test_json_languages_cover_every_step(self):
        langs = {p.stem for p in COPY_DATA.glob("*.json")}
        self.assertTrue(langs, "no copy_data files found")
        for lang in langs:
            for step, by_lang in LIFECYCLE.items():
                with self.subTest(step=step, lang=lang):
                    self.assertIn(lang, by_lang)

    def test_every_site_language_has_its_own_copy(self):
        # The reader's languages (FRIEND lists them): none should fall back to
        # English for any email.
        for lang in FRIEND:
            for step in LIFECYCLE:
                with self.subTest(step=step, lang=lang):
                    self.assertIn(lang, LIFECYCLE[step])

    def test_lookup_uses_the_base_language(self):
        self.assertIs(step_copy("welcome", "pt-BR"), LIFECYCLE["welcome"]["pt"])
