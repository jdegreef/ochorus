"""The English welcome is written as designer blocks (emails/copy.py): an
overview of Ochorus and a "What you'll find" section, with a second heading and
dividers the flat shape can't hold.

Contract:

* an English reader gets the overview; a reader in a language not rolled out
  yet (Spanish, …) still gets their own short welcome — never the English;
* the designer opens on exactly that layout, marked "original";
* a published edit still wins, and Reset returns to the overview.
"""

from __future__ import annotations

from . import lifecycle_copy as lc
from .copy import LIFECYCLE, is_blocks
from .models import EmailSubscription
from .rendering import render_step
from .tests import SENDING, _make_profile
from .tests_lifecycle_copy import _Clean, _edit


@SENDING
class WelcomeOverviewTests(_Clean):
    def _render(self, locale="en"):
        reader = _make_profile(
            name="Sarah Reader", locale=locale, email=f"{locale}@example.com"
        )
        sub = EmailSubscription.objects.create(profile=reader)
        return render_step("welcome", reader, sub)

    def test_english_is_written_as_blocks(self):
        self.assertTrue(is_blocks(LIFECYCLE["welcome"]["en"]))

    def test_an_english_reader_gets_the_overview(self):
        email = self._render("en")
        self.assertEqual(email.subject, "Welcome to Ochorus")
        for words in (
            "Hello Sarah,",
            "free online library of classic Christian books",
            "Victoria, Canada and Kampala, Uganda",
            "What you&#x27;ll find",
            "BOOKS: the great works",
            "BIOGRAPHIES: the lives of the men and women behind the books.",
            "<em>to put the great Christian classics in the hands of readers "
            "everywhere, at no cost.</em>",
            "<strong>free to read, free to keep, with no ads and nothing to "
            "unlock.</strong>",
            "Start reading",
            "https://ochorus.test/welcome",
        ):
            self.assertIn(words, email.html)
        self.assertNotIn("{first_name}", email.html)
        self.assertNotIn("*", email.html)
        self.assertEqual(email.html.count("<hr"), 2, "two dividers")

    def test_a_language_not_rolled_out_keeps_its_own_short_welcome(self):
        email = self._render("es")
        self.assertEqual(email.subject, "Bienvenido a Ochorus")
        self.assertIn("Hola Sarah", email.html)
        self.assertNotIn("find", email.html)
        self.assertNotIn("<hr", email.html)

    def test_a_language_with_no_words_of_its_own_gets_the_overview(self):
        email = self._render("de")
        self.assertIn("What you&#x27;ll find", email.html)

    def test_the_designer_opens_on_the_overview_as_original(self):
        copy = lc.row("welcome")
        blocks = lc.working(copy, "en")["blocks"]
        self.assertEqual(blocks, LIFECYCLE["welcome"]["en"]["blocks"])
        self.assertEqual([b["type"] for b in blocks].count("divider"), 2)
        statuses = lc.statuses(copy)
        self.assertEqual({s["status"] for s in statuses.values()}, {"original"})

    def test_a_published_edit_wins_and_reset_brings_the_overview_back(self):
        _edit("welcome", "en", subject="Welcome home", text="An admin's own words.")
        lc.publish("welcome", ["en"])
        edited = self._render("en")
        self.assertEqual(edited.subject, "Welcome home")
        self.assertIn("An admin&#x27;s own words.", edited.html)

        lc.reset("welcome", "en")
        back = self._render("en")
        self.assertIn("What you&#x27;ll find", back.html)
        self.assertEqual(lc.statuses(lc.row("welcome"))["en"]["status"], "original")
