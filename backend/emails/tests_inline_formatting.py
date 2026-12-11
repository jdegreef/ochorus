"""``**bold**`` and ``*italic*`` in a text block (emails.blocks.inline_html):
the only markup a writer can produce, applied after escaping."""

from __future__ import annotations

from django.test import SimpleTestCase

from .blocks import inline_html


class InlineFormattingTests(SimpleTestCase):
    def test_bold_and_italic(self):
        self.assertEqual(
            inline_html("A **bold** and an *italic* word."),
            "A <strong>bold</strong> and an <em>italic</em> word.",
        )

    def test_spans_several_words_and_punctuation(self):
        self.assertEqual(
            inline_html("here: **free to read, free to keep.**"),
            "here: <strong>free to read, free to keep.</strong>",
        )

    def test_anything_typed_stays_text(self):
        self.assertEqual(
            inline_html('<b>hi</b> & "you" **<i>x</i>**'),
            "&lt;b&gt;hi&lt;/b&gt; &amp; &quot;you&quot; <strong>&lt;i&gt;x&lt;/i&gt;</strong>",
        )

    def test_a_lone_asterisk_is_left_as_written(self):
        for text in (
            "5 * 3 * 2",
            "Terms apply*",
            "* a list item",
            "**",
            "a ** b",
            "snake*case*name",
        ):
            with self.subTest(text=text):
                self.assertNotIn("<", inline_html(text))

    def test_line_breaks_are_kept_as_br(self):
        # A <br>, not a bare newline: some mail apps ignore white-space:pre-line
        # and would run "Grace and peace," and the signature together.
        self.assertEqual(
            inline_html("Grace and peace,\n*The team*"),
            "Grace and peace,<br><em>The team</em>",
        )

    def test_italic_and_bold_work_against_cjk_text(self):
        self.assertEqual(
            inline_html("使命は*世界中の読者*です"), "使命は<em>世界中の読者</em>です"
        )
        self.assertEqual(inline_html("我们的*使命*是"), "我们的<em>使命</em>是")
        self.assertEqual(inline_html("免费**阅读**"), "免费<strong>阅读</strong>")

    def test_bold_italic_nests_properly(self):
        self.assertEqual(
            inline_html("***Free forever***"), "<strong><em>Free forever</em></strong>"
        )

    def test_a_span_may_cross_a_line_break(self):
        self.assertEqual(inline_html("**two\nlines**"), "<strong>two<br>lines</strong>")
