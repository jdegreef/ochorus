"""`build_owb_book`'s reading of an Open Word Bible checkout.

A tiny fake checkout stands in for the real one: only the files `Source` reads,
holding just enough sentences to show each rule. The rules are the ones the
Psalms and Genesis need that the Gospel of John did not: chapters by their
ENGLISH number, psalm titles, and verse set line by line.
"""

import json
import subprocess
import tempfile
from pathlib import Path

from django.core.management.base import CommandError
from django.test import SimpleTestCase

from library.management.commands.build_owb_book import Source
from library.text import without_verse_numbers


def layout(source: Source, chapter: int, records: list[dict]) -> str:
    """A chapter as set, verse numbers aside: what the paragraphing, line and
    heading tests are about. `VerseNumberTests` checks the numbers."""
    return without_verse_numbers(source.chapter_html(chapter, records))


def record(rid: str, refs: list[str], text: str) -> dict:
    return {
        "id": rid,
        "refs": refs,
        "renderings": {"en": {"B": text}},
        "source": {"tokens": [f"w-{rid}"]},
    }


class FakeCheckout:
    """A git repository shaped like OWB's, with the given books' sentences."""

    def __init__(self, books: dict[str, dict[str, list[dict]]], english: dict):
        self.dir = tempfile.TemporaryDirectory()
        root = self.root = Path(self.dir.name)
        (root / "data" / "hbo").mkdir(parents=True)
        (root / "data" / "headings").mkdir()
        names = {"GEN": "Genesis", "PSA": "Psalms"} | {code: code.title() for code in books}
        (root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": name} for code, name in names.items()}})
        )
        (root / "data" / "versification.json").write_text(json.dumps({"english": english}))
        for code, chapters in books.items():
            (root / "content" / code).mkdir(parents=True)
            for chapter, records in chapters.items():
                (root / "content" / code / f"{code}.{chapter}.json").write_text(
                    json.dumps({"records": records})
                )
                # Every word runs on from the one before: one paragraph a chapter.
                verses = {
                    r["refs"][0]: [{"id": r["source"]["tokens"][0], "text": "x",
                                    "lemma": "x", "after": " "}]
                    for r in records
                }
                (root / "data" / "hbo" / f"{code}.{chapter}.json").write_text(
                    json.dumps({"verses": verses})
                )
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(
            ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t",
             "commit", "-q", "--allow-empty", "-m", "fake"],
            check=True,
        )

    def close(self):
        self.dir.cleanup()


class EnglishChapterTests(SimpleTestCase):
    def test_a_verse_numbered_into_the_next_chapter_in_hebrew_stays_in_its_english_one(self):
        """Hebrew Genesis 32:1 is English 31:55, so it ends chapter 31."""
        fake = FakeCheckout(
            {"GEN": {
                "31": [record("GEN.31.54.s1", ["GEN.31.54"], "Jacob offered a sacrifice.")],
                "32": [
                    record("GEN.32.1.s1", ["GEN.32.1"], "Early in the morning Laban left."),
                    record("GEN.32.2.s1", ["GEN.32.2"], "Jacob went on his way."),
                ],
            }},
            {"GEN.32.1": ["GEN.31.55"], "GEN.32.2": ["GEN.32.1"]},
        )
        self.addCleanup(fake.close)
        chapters = Source(fake.root, "GEN").chapters()
        self.assertEqual(
            {c: [r["id"] for r in rs] for c, rs in chapters.items()},
            {31: ["GEN.31.54.s1", "GEN.32.1.s1"], 32: ["GEN.32.2.s1"]},
        )

    def test_its_heading_moves_on_with_the_passage_it_opens(self):
        """The heading OWB sets over Hebrew 32:1 opens the next English chapter."""
        fake = FakeCheckout(
            {"GEN": {"32": [
                record("GEN.32.1.s1", ["GEN.32.1"], "Early in the morning Laban left."),
                record("GEN.32.2.s1", ["GEN.32.2"], "Jacob went on his way."),
            ]}},
            {"GEN.32.1": ["GEN.31.55"], "GEN.32.2": ["GEN.32.1"]},
        )
        self.addCleanup(fake.close)
        (fake.root / "data" / "headings" / "GEN.json").write_text(
            json.dumps({"headings": {"GEN.32.1.s1": {"en": "Angels meet Jacob"}}})
        )
        source = Source(fake.root, "GEN")
        chapters = source.chapters()
        self.assertEqual(layout(source, 31, chapters[31]), "<p>Early in the morning Laban left.</p>")
        self.assertTrue(layout(source, 32, chapters[32]).startswith("<h3>Angels meet Jacob</h3>"))


class PsalmTests(SimpleTestCase):
    def setUp(self):
        fake = FakeCheckout(
            {"PSA": {"3": [
                record("PSA.3.1.s1", ["PSA.3.1"], "A psalm of David,"),
                record("PSA.3.2.s1", ["PSA.3.2"], "when he fled from Absalom."),
                record("PSA.3.3.s1", ["PSA.3.3"],
                       "{{divine_name:LORD|Yahweh}}, how many! \\q Many rise against me."),
                record("PSA.3.4.s1", ["PSA.3.4"], "Many say \\q there is no help."),
            ]}},
            {"PSA.3.1": [], "PSA.3.2": [], "PSA.3.3": ["PSA.3.1"], "PSA.3.4": ["PSA.3.2"]},
        )
        self.addCleanup(fake.close)
        (fake.root / "data" / "headings" / "PSA.json").write_text(
            json.dumps({"headings": {"PSA.3.1.s1": {"en": "A shield around me"}}})
        )
        self.source = Source(fake.root, "PSA")

    def html(self) -> str:
        chapter, records = next(iter(self.source.chapters().items()))
        self.assertEqual(chapter, 3, "a title stays in its own psalm")
        return layout(self.source, chapter, records)

    def test_the_title_follows_the_heading_and_opens_the_psalm_in_italics(self):
        self.assertTrue(self.html().startswith(
            "<h3>A shield around me</h3>"
            "<p><em>A psalm of David, when he fled from Absalom.</em></p>"
        ))

    def test_each_line_and_each_verse_starts_a_line_of_its_own(self):
        self.assertTrue(self.html().endswith(
            "<p>LORD, how many!<br>Many rise against me.<br>"
            "Many say<br>there is no help.</p>"
        ))

    def test_a_mixed_book_sets_only_its_verse_line_by_line(self):
        """Job's prose frame runs on; the speeches, which carry `\\q`, do not."""
        fake = FakeCheckout(
            {"JOB": {"3": [
                record("JOB.3.1.s1", ["JOB.3.1"], "After this Job spoke."),
                record("JOB.3.2.s1", ["JOB.3.2"], "He cursed the day."),
            ]}},
            {},
        )
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(json.dumps({"books": {"JOB": {"en": "Job"}}}))
        prose = Source(fake.root, "JOB")
        self.assertEqual(
            layout(prose, 3, prose.chapters()[3]),
            "<p>After this Job spoke. He cursed the day.</p>",
        )
        verse = FakeCheckout(
            {"JOB": {"3": [
                record("JOB.3.3.s1", ["JOB.3.3"], "Let the day perish, \\q and the night."),
                record("JOB.3.4.s1", ["JOB.3.4"], "Let it be darkness."),
            ]}},
            {},
        )
        self.addCleanup(verse.close)
        (verse.root / "data" / "books.json").write_text(json.dumps({"books": {"JOB": {"en": "Job"}}}))
        poem = Source(verse.root, "JOB")
        self.assertEqual(
            layout(poem, 3, poem.chapters()[3]),
            "<p>Let the day perish,<br>and the night.<br>Let it be darkness.</p>",
        )


class FusedTitleTests(SimpleTestCase):
    """Where the Hebrew counts a short title as part of verse 1 (Psalm 23)."""

    def build(self, first: str) -> str:
        fake = FakeCheckout(
            {"PSA": {"23": [record("PSA.23.1.s1", ["PSA.23.1"], first)]}}, {}
        )
        self.addCleanup(fake.close)
        source = Source(fake.root, "PSA")
        return layout(source, 23, source.chapters()[23])

    def test_the_title_sentences_are_peeled_into_italics(self):
        self.assertEqual(
            self.build("A psalm of David. \\q The LORD is my shepherd."),
            "<p><em>A psalm of David.</em></p><p>The LORD is my shepherd.</p>",
        )
        self.assertEqual(
            self.build("For the music director. Of David. I have taken refuge."),
            "<p><em>For the music director. Of David.</em></p><p>I have taken refuge.</p>",
        )

    def test_a_psalm_that_opens_in_praise_keeps_its_first_words(self):
        self.assertEqual(
            self.build("Praise the LORD! \\q Praise God in his holy place."),
            "<p>Praise the LORD!<br>Praise God in his holy place.</p>",
        )


class SpanishEditionTests(SimpleTestCase):
    """`--language es`: the same rules, the Spanish words around them."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["es"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "es": name}}})
        )
        return Source(fake.root, code, "es")

    def test_a_psalm_title_is_peeled_and_the_deity_pronoun_is_owbs_default(self):
        source = self.source("PSA", [record(
            "PSA.121.1.s1", ["PSA.121.1"],
            "Cántico de las subidas. \\q {{deity_pronoun:él|Él}} es mi ayuda.",
        )], "Salmos")
        self.assertEqual(
            layout(source, 121, source.chapters()[121]),
            "<p><em>Cántico de las subidas.</em></p><p>Él es mi ayuda.</p>",
        )

    def test_marks_endings_take_their_spanish_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "Tenían miedo."),
            record("MRK.16.8.s2", ["MRK.16.8"], "[Un breve informe.]"),
        ], "Marcos")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>Los manuscritos más antiguos de Marcos terminan en 16:8.", html)

    def test_a_language_with_no_settings_is_refused(self):
        fake = FakeCheckout({"PSA": {"1": [record("PSA.1.1.s1", ["PSA.1.1"], "x")]}}, {})
        self.addCleanup(fake.close)
        with self.assertRaises(CommandError):
            Source(fake.root, "PSA", "xx")


class VietnameseEditionTests(SimpleTestCase):
    """`--language vi`: OWB-vi's psalm titles, its pronoun for God, its notes."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["vi"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "vi": name}}})
        )
        return Source(fake.root, code, "vi")

    def test_a_fused_psalm_title_is_peeled_and_the_pronoun_is_capitalised(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "Thi thiên của Đa-vít. \\q {{divine_name:CHÚA|Gia-vê}} là Đấng chăn dắt tôi; "
            "\\q tôi tin cậy {{deity_pronoun:ngài|Ngài}}.",
        )], "Thi Thiên")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>Thi thiên của Đa-vít.</em></p>"
            "<p>CHÚA là Đấng chăn dắt tôi;<br>tôi tin cậy Ngài.</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.122.1.s1", ["PSA.122.1"],
            "Bài ca đi lên. Của Đa-vít. \\q Tôi tràn đầy niềm vui.",
        )], "Thi Thiên")
        self.assertEqual(
            layout(source, 122, source.chapters()[122]),
            "<p><em>Bài ca đi lên. Của Đa-vít.</em></p><p>Tôi tràn đầy niềm vui.</p>",
        )

    def test_marks_endings_take_their_vietnamese_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "Các bà sợ hãi."),
            record("MRK.16.8.s2", ["MRK.16.8"], "[Một đoạn kết ngắn.]"),
        ], "Mác")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>Các bản chép tay sớm nhất của sách Mác kết thúc ở 16:8.", html)
        self.assertIn("<blockquote><p>[Một đoạn kết ngắn.]", html)


class HindiEditionTests(SimpleTestCase):
    """`--language hi`: OWB-hi's psalm titles, which end in the danda, and its notes."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["hi"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "hi": name}}})
        )
        return Source(fake.root, code, "hi")

    def test_a_fused_psalm_title_is_peeled(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "दाऊद का भजन। \\q {{divine_name:प्रभु|याहवे}} मेरे चरवाहे हैं; "
            "\\q मुझे कभी किसी चीज़ की कमी नहीं होगी।",
        )], "भजन संहिता")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>दाऊद का भजन।</em></p>"
            "<p>प्रभु मेरे चरवाहे हैं;<br>मुझे कभी किसी चीज़ की कमी नहीं होगी।</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.122.1.s1", ["PSA.122.1"],
            "चढ़ाई का गीत। दाऊद का। \\q मेरा मन आनंद से भर गया।",
        )], "भजन संहिता")
        self.assertEqual(
            layout(source, 122, source.chapters()[122]),
            "<p><em>चढ़ाई का गीत। दाऊद का।</em></p><p>मेरा मन आनंद से भर गया।</p>",
        )

    def test_a_first_line_that_only_names_a_prayer_stays_in_the_psalm(self):
        source = self.source("PSA", [record(
            "PSA.143.1.s1", ["PSA.143.1"],
            "दाऊद का भजन। \\q हे प्रभु, मेरी प्रार्थना सुन; \\q मेरी पुकार पर कान लगा।",
        )], "भजन संहिता")
        self.assertEqual(
            layout(source, 143, source.chapters()[143]),
            "<p><em>दाऊद का भजन।</em></p>"
            "<p>हे प्रभु, मेरी प्रार्थना सुन;<br>मेरी पुकार पर कान लगा।</p>",
        )

    def test_marks_endings_take_their_hindi_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "वे डरी हुई थीं।"),
            record("MRK.16.8.s2", ["MRK.16.8"], "[एक छोटा अंत।]"),
        ], "मरकुस")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>मरकुस की सबसे पुरानी पांडुलिपियाँ 16:8 पर समाप्त होती हैं।", html)
        self.assertIn("<blockquote><p>[एक छोटा अंत।]", html)


class KoreanEditionTests(SimpleTestCase):
    """`--language ko`: OWB-ko's psalm titles and its notes."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["ko"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "ko": name}}})
        )
        return Source(fake.root, code, "ko")

    def test_a_fused_psalm_title_is_peeled(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "다윗의 시. \\q {{divine_name:주|야훼}}께서 나의 목자이시니, "
            "\\q 나는 아쉬울 것이 하나도 없다.",
        )], "시편")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>다윗의 시.</em></p>"
            "<p>주께서 나의 목자이시니,<br>나는 아쉬울 것이 하나도 없다.</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.109.1.s1", ["PSA.109.1"],
            "음악 지휘자를 위하여. 다윗의 시. \\q 제가 찬양하는 하나님, 잠잠히 계시지 마십시오.",
        )], "시편")
        self.assertEqual(
            layout(source, 109, source.chapters()[109]),
            "<p><em>음악 지휘자를 위하여. 다윗의 시.</em></p>"
            "<p>제가 찬양하는 하나님, 잠잠히 계시지 마십시오.</p>",
        )

    def test_a_first_line_that_is_not_a_title_stays(self):
        source = self.source("PSA", [record(
            "PSA.1.1.s1", ["PSA.1.1"], "복 있는 사람은 악인들의 꾀를 따르지 않는다.",
        )], "시편")
        self.assertNotIn("<em>", layout(source, 1, source.chapters()[1]))

    def test_marks_endings_take_their_korean_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "여자들은 두려워했다."),
            record("MRK.16.8.s2", ["MRK.16.8"], "[짧은 결말.]"),
        ], "마가복음")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>마가복음의 가장 오래된 사본들은 16:8에서 끝납니다.", html)
        self.assertIn("<blockquote><p>[짧은 결말.]", html)


class UkrainianEditionTests(SimpleTestCase):
    """`--language uk`: OWB-uk's psalm titles and its notes."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["uk"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "uk": name}}})
        )
        return Source(fake.root, code, "uk")

    def test_a_fused_psalm_title_is_peeled(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "Псалом Давида. \\q {{divine_name:ГОСПОДЬ|Ягве}} — мій пастух; "
            "\\q я ні в чому не матиму нестачі.",
        )], "Псалми")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>Псалом Давида.</em></p>"
            "<p>ГОСПОДЬ — мій пастух;<br>я ні в чому не матиму нестачі.</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.109.1.s1", ["PSA.109.1"],
            "Для диригента хору. Давидів. Псалом. \\q Боже, якого я хвалю, не мовчи.",
        )], "Псалми")
        self.assertEqual(
            layout(source, 109, source.chapters()[109]),
            "<p><em>Для диригента хору. Давидів. Псалом.</em></p>"
            "<p>Боже, якого я хвалю, не мовчи.</p>",
        )

    def test_a_tune_in_quotation_marks_ends_inside_them(self):
        source = self.source("PSA", [record(
            "PSA.57.1.s1", ["PSA.57.1"],
            "На мелодію «Не знищ.» Давидів. \\q Будь милосердний до мене, Боже.",
        )], "Псалми")
        self.assertEqual(
            layout(source, 57, source.chapters()[57]),
            "<p><em>На мелодію «Не знищ.» Давидів.</em></p>"
            "<p>Будь милосердний до мене, Боже.</p>",
        )

    def test_a_first_line_that_is_not_a_title_stays(self):
        for text in (
            "Блаженний той чоловік, що не живе за порадою нечестивих.",
            "Хваліть {{divine_name:ГОСПОДА|Яг}}! Добре грати нашому Богові.",
        ):
            source = self.source("PSA", [record("PSA.147.1.s1", ["PSA.147.1"], text)], "Псалми")
            self.assertNotIn("<em>", layout(source, 147, source.chapters()[147]))

    def test_marks_endings_take_their_ukrainian_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "Жінки боялися."),
            record("MRK.16.8.s2", ["MRK.16.8"], "[Коротке закінчення.]"),
        ], "Від Марка")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>Найдавніші рукописи Євангелія від Марка закінчуються на 16:8.", html)
        self.assertIn("<blockquote><p>[Коротке закінчення.]", html)


class PersianEditionTests(SimpleTestCase):
    """`--language fa`: OWB-fa's psalm titles and its notes."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["fa"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "fa": name}}})
        )
        return Source(fake.root, code, "fa")

    def test_a_fused_psalm_title_is_peeled(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "مزمور داود. \\q {{divine_name:خداوند|یهوه}} شبان من است؛ "
            "\\q هرگز محتاج نخواهم شد.",
        )], "مزامیر")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>مزمور داود.</em></p>"
            "<p>خداوند شبان من است؛<br>هرگز محتاج نخواهم شد.</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.109.1.s1", ["PSA.109.1"],
            "برای رهبر سرایندگان. از داود. مزمور. \\q ای خدایی که تو را می‌ستایم، خاموش ممان.",
        )], "مزامیر")
        self.assertEqual(
            layout(source, 109, source.chapters()[109]),
            "<p><em>برای رهبر سرایندگان. از داود. مزمور.</em></p>"
            "<p>ای خدایی که تو را می‌ستایم، خاموش ممان.</p>",
        )

    def test_a_tune_in_quotation_marks_ends_inside_them(self):
        source = self.source("PSA", [record(
            "PSA.58.1.s1", ["PSA.58.1"],
            "با آهنگ «نابود مکن.» از داود. مکتام. \\q ای خدایان، آیا به‌راستی آنچه را درست است می‌گویید؟",
        )], "مزامیر")
        self.assertEqual(
            layout(source, 58, source.chapters()[58]),
            "<p><em>با آهنگ «نابود مکن.» از داود. مکتام.</em></p>"
            "<p>ای خدایان، آیا به‌راستی آنچه را درست است می‌گویید؟</p>",
        )

    def test_a_first_line_that_is_not_a_title_stays(self):
        for text in (
            "از آب‌های ژرف تو را می‌خوانم، ای {{divine_name:خداوند|یهوه}}.",
            "بر من فیض نما، ای خدا، بر من فیض نما.",
            "{{divine_name:خداوند|یهوه}} را ستایش کنید!",
        ):
            source = self.source("PSA", [record("PSA.147.1.s1", ["PSA.147.1"], text)], "مزامیر")
            self.assertNotIn("<em>", layout(source, 147, source.chapters()[147]))

    def test_marks_endings_take_their_persian_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "زنان ترسیده بودند."),
            record("MRK.16.8.s2", ["MRK.16.8"], "[پایان کوتاه.]"),
        ], "مرقس")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>کهن‌ترین نسخه‌های خطی مرقس در 16:8 پایان می‌یابند.", html)
        self.assertIn("<blockquote><p>[پایان کوتاه.]", html)


class ArabicEditionTests(SimpleTestCase):
    """`--language ar`: OWB-ar's psalm titles and its notes."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["ar"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "ar": name}}})
        )
        return Source(fake.root, code, "ar")

    def test_a_fused_psalm_title_is_peeled(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "مزمور لداود. \\q {{divine_name:الرب|يهوه}} راعيّ؛ "
            "\\q فلن أحتاج إلى شيء أبدًا.",
        )], "المزامير")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>مزمور لداود.</em></p>"
            "<p>الرب راعيّ؛<br>فلن أحتاج إلى شيء أبدًا.</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.109.1.s1", ["PSA.109.1"],
            "لقائد المرنّمين. لداود. مزمور. \\q يا الله الذي أسبّحه، لا تبقَ صامتًا.",
        )], "المزامير")
        self.assertEqual(
            layout(source, 109, source.chapters()[109]),
            "<p><em>لقائد المرنّمين. لداود. مزمور.</em></p>"
            "<p>يا الله الذي أسبّحه، لا تبقَ صامتًا.</p>",
        )

    def test_a_tune_in_quotation_marks_is_part_of_the_title(self):
        source = self.source("PSA", [record(
            "PSA.58.1.s1", ["PSA.58.1"],
            "لقائد المرنّمين. على لحن «لا تُهلك». لداود. مِكتام. \\q هل تنطقون بالعدل حقًّا؟",
        )], "المزامير")
        self.assertEqual(
            layout(source, 58, source.chapters()[58]),
            "<p><em>لقائد المرنّمين. على لحن «لا تُهلك». لداود. مِكتام.</em></p>"
            "<p>هل تنطقون بالعدل حقًّا؟</p>",
        )

    def test_a_first_line_that_is_not_a_title_stays(self):
        for text in (
            "سبّحوا {{divine_name:الرب|ياه}}!",
            "من المياه العميقة أناديك يا {{divine_name:رب|يهوه}}.",
            "طوبى لمن لا يسير بحسب نصيحة الأشرار.",
        ):
            source = self.source("PSA", [record("PSA.147.1.s1", ["PSA.147.1"], text)], "المزامير")
            self.assertNotIn("<em>", layout(source, 147, source.chapters()[147]))

    def test_marks_endings_take_their_arabic_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "كانت النساء خائفات."),
            record("MRK.16.8.s2", ["MRK.16.8"], "[الخاتمة القصيرة.]"),
        ], "مرقس")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>أقدم مخطوطات مرقس تنتهي عند 16:8.", html)
        self.assertIn("<blockquote><p>[الخاتمة القصيرة.]", html)


class TagalogEditionTests(SimpleTestCase):
    """`--language tl`: OWB-tl's psalm titles and Ochorus's Tagalog notes."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["tl"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "tl": name}}})
        )
        return Source(fake.root, code, "tl")

    def test_a_fused_psalm_title_is_peeled(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "Awit ni David. \\q {{divine_name:Ang PANGINOON|Si Yahweh}} ay aking pastol; "
            "\\q hindi ako kailanman mangangailangan.",
        )], "Mga Awit")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>Awit ni David.</em></p>"
            "<p>Ang PANGINOON ay aking pastol;<br>hindi ako kailanman mangangailangan.</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.109.1.s1", ["PSA.109.1"],
            "Para sa direktor ng musika. Kay David. Isang salmo. "
            "\\q O Diyos na aking pinupuri, huwag Kang manatiling tahimik.",
        )], "Mga Awit")
        self.assertEqual(
            layout(source, 109, source.chapters()[109]),
            "<p><em>Para sa direktor ng musika. Kay David. Isang salmo.</em></p>"
            "<p>O Diyos na aking pinupuri, huwag Kang manatiling tahimik.</p>",
        )

    def test_a_tune_in_quotation_marks_is_part_of_the_title(self):
        source = self.source("PSA", [record(
            "PSA.58.1.s1", ["PSA.58.1"],
            'Para sa punong mang-aawit. Sa himig na "Huwag Mong Wasakin." Ni David. '
            "Isang Miktam. \\q Talaga bang nagsasalita kayo nang makatarungan?",
        )], "Mga Awit")
        html = layout(source, 58, source.chapters()[58])
        self.assertTrue(html.startswith("<p><em>Para sa punong mang-aawit. Sa himig na "), html)
        self.assertIn("Ni David. Isang Miktam.</em></p><p>Talaga bang", html)

    def test_a_first_line_that_is_not_a_title_stays(self):
        for text in (
            "Sa tabi ng mga ilog ng Babilonia, doon kami naupo;",
            "Purihin {{divine_name:ang PANGINOON|si Yah}}!",
            "Napakapalad ng taong hindi sumusunod sa payo ng masasama.",
        ):
            source = self.source("PSA", [record("PSA.137.1.s1", ["PSA.137.1"], text)], "Mga Awit")
            self.assertNotIn("<em>", layout(source, 137, source.chapters()[137]))

    def test_marks_endings_take_their_tagalog_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "Natakot ang mga babae."),
            record("MRK.16.8.s2", ["MRK.16.8"], "[Ang maikling pangwakas.]"),
        ], "Marcos")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>Nagtatapos sa 16:8 ang pinakamatatandang manuskrito ng Marcos.", html)
        self.assertIn("<blockquote><p>[Ang maikling pangwakas.]", html)


class JapaneseEditionTests(SimpleTestCase):
    """`--language ja`: OWB-ja's psalm titles, its notes, and no spaces."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["ja"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "ja": name}}})
        )
        return Source(fake.root, code, "ja")

    def test_a_fused_psalm_title_is_peeled_and_lines_join_with_no_space(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "ダビデの賛歌。 \\q {{divine_name:主|ヤハウェ}}はわたしの羊飼い。 "
            "\\q わたしが乏しくなることは決してない。",
        )], "詩編")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>ダビデの賛歌。</em></p>"
            "<p>主はわたしの羊飼い。<br>わたしが乏しくなることは決してない。</p>",
        )

    def test_a_title_of_several_sentences_is_peeled_whole(self):
        source = self.source("PSA", [record(
            "PSA.109.1.s1", ["PSA.109.1"],
            "音楽を導く者のために。ダビデによる。賛歌。 \\q わたしが賛美する神よ、黙っていないでください。",
        )], "詩編")
        self.assertEqual(
            layout(source, 109, source.chapters()[109]),
            "<p><em>音楽を導く者のために。ダビデによる。賛歌。</em></p>"
            "<p>わたしが賛美する神よ、黙っていないでください。</p>",
        )

    def test_a_first_line_ending_in_a_keyword_is_not_a_title(self):
        # 「歌え。」 and a vocative 「よ」 are the psalm's own words, not a title.
        source = self.source("PSA", [record(
            "PSA.33.1.s1", ["PSA.33.1"], "正しい人たちよ、主にあって喜び歌え。",
        )], "詩編")
        self.assertNotIn("<em>", layout(source, 33, source.chapters()[33]))

    def test_sentences_run_on_with_no_space(self):
        source = self.source("MRK", [
            record("MRK.4.39.s1", ["MRK.4.39"], "イエスは起き上がった。"),
            record("MRK.4.40.s1", ["MRK.4.40"], "風はやんだ。"),
        ], "マルコによる福音書")
        self.assertEqual(
            layout(source, 4, source.chapters()[4]), "<p>イエスは起き上がった。風はやんだ。</p>"
        )

    def test_marks_endings_take_their_japanese_note(self):
        source = self.source("MRK", [
            record("MRK.16.8.s1", ["MRK.16.8"], "女たちは恐ろしかった。"),
            record("MRK.16.8.s2", ["MRK.16.8"], "[短い結び。]"),
        ], "マルコによる福音書")
        html = layout(source, 16, source.chapters()[16])
        self.assertIn("<em>マルコによる福音書の最も古い写本は16:8で終わっています。", html)


class ChineseEditionTests(SimpleTestCase):
    """`--language zh`: written without spaces, so nothing joins with one."""

    def source(self, code: str, records: list[dict], name: str) -> Source:
        for r in records:
            r["renderings"]["zh"] = {"B": r["renderings"].pop("en")["B"]}
        chapter = records[0]["refs"][0].split(".")[1]
        fake = FakeCheckout({code: {chapter: records}}, {})
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {code: {"en": code, "zh": name}}})
        )
        return Source(fake.root, code, "zh")

    def test_sentences_and_verses_run_on_with_no_space(self):
        source = self.source("MRK", [
            record("MRK.4.39.s1", ["MRK.4.39"], "耶稣醒来。"),
            record("MRK.4.40.s1", ["MRK.4.40"], "风停了。"),
            record("MRK.4.41.s1", ["MRK.4.41"], "他问他们。"),
        ], "马可福音")
        self.assertEqual(
            layout(source, 4, source.chapters()[4]), "<p>耶稣醒来。风停了。他问他们。</p>"
        )

    def test_a_poetry_break_drops_its_layout_space_and_the_title_is_peeled(self):
        source = self.source("PSA", [record(
            "PSA.23.1.s1", ["PSA.23.1"],
            "大卫的诗。 \\q 牧养我的，是{{divine_name:上主|雅威}}； \\q 我永远不会有缺乏。",
        )], "诗篇")
        self.assertEqual(
            layout(source, 23, source.chapters()[23]),
            "<p><em>大卫的诗。</em></p><p>牧养我的，是上主；<br>我永远不会有缺乏。</p>",
        )

    def test_a_space_beside_latin_letters_is_kept(self):
        source = self.source("MRK", [
            record("MRK.1.1.s1", ["MRK.1.1"], "这是 Open Word Bible 的译文。"),
        ], "马可福音")
        self.assertEqual(
            layout(source, 1, source.chapters()[1]), "<p>这是 Open Word Bible 的译文。</p>"
        )


class NewTestamentTests(SimpleTestCase):
    def test_revelation_12_18_opens_english_chapter_13(self):
        """OWB's hand-kept New Testament table: SBLGNT 12:18 is English 13:1."""
        fake = FakeCheckout(
            {"REV": {"12": [
                record("REV.12.17.s1", ["REV.12.17"], "The dragon was furious."),
                record("REV.12.18.s1", ["REV.12.18"], "It stood on the sand of the sea."),
            ]}},
            {},
        )
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {"REV": {"en": "Revelation"}}})
        )
        chapters = Source(fake.root, "REV").chapters()
        self.assertEqual(
            {c: [r["id"] for r in rs] for c, rs in chapters.items()},
            {12: ["REV.12.17.s1"], 13: ["REV.12.18.s1"]},
        )

    def test_marks_later_endings_are_set_apart_from_inside_16_8(self):
        fake = FakeCheckout(
            {"MRK": {"16": [
                record("MRK.16.8.s1", ["MRK.16.8"], "They were afraid."),
                record("MRK.16.8.s2", ["MRK.16.8"], "[They gave Peter a short report.]"),
                record("MRK.16.9.s1", ["MRK.16.9"], "[He appeared first to Mary.]"),
            ]}},
            {},
        )
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(
            json.dumps({"books": {"MRK": {"en": "Mark"}}})
        )
        source = Source(fake.root, "MRK")
        html = layout(source, 16, source.chapters()[16])
        self.assertTrue(html.startswith("<p>They were afraid.</p><p><em>The earliest manuscripts of Mark end at 16:8."))
        self.assertTrue(html.endswith("</blockquote>"))
        self.assertIn("<blockquote><p>[They gave Peter a short report.]", html)


class HeadingIntoNextChapterTests(SimpleTestCase):
    def test_a_verse_numbered_into_the_next_chapter_takes_its_heading(self):
        """SBLGNT Revelation 12:18 is English 13:1: chapter 13's heading moves up to it."""
        fake = FakeCheckout(
            {"REV": {"12": [record("REV.12.18.s1", ["REV.12.18"], "It stood on the sand.")],
                     "13": [record("REV.13.1.s1", ["REV.13.1"], "A beast rose from the sea.")]}},
            {},
        )
        self.addCleanup(fake.close)
        (fake.root / "data" / "books.json").write_text(json.dumps({"books": {"REV": {"en": "Revelation"}}}))
        (fake.root / "data" / "headings" / "REV.json").write_text(
            json.dumps({"headings": {"REV.13.1.s1": {"en": "The beast from the sea"}}})
        )
        source = Source(fake.root, "REV")
        self.assertTrue(
            layout(source, 13, source.chapters()[13]).startswith(
                "<h3>The beast from the sea</h3><p>It stood on the sand."
            )
        )


class VerseInProseTests(SimpleTestCase):
    """Outside the VERSE books, only what OWB breaks into lines is verse."""

    def build(self, code: str, records: list[dict]) -> str:
        fake = FakeCheckout({code: {"3": records}}, {})
        self.addCleanup(fake.close)
        source = Source(fake.root, code)
        return layout(source, 3, source.chapters()[3])

    def test_narrative_runs_on_and_the_song_after_it_is_set_in_lines(self):
        self.assertEqual(
            self.build("JOB", [
                record("JOB.3.1.s1", ["JOB.3.1"], "After this Job spoke."),
                record("JOB.3.2.s1", ["JOB.3.2"], "He said:"),
                record("JOB.3.3.s1", ["JOB.3.3"], "Let the day perish, \\q and the night."),
                record("JOB.3.4.s1", ["JOB.3.4"], "Let it be darkness."),
            ]),
            # The two prose verses run on; the line of verse starts a line,
            # and so does the verse after it.
            "<p>After this Job spoke. He said:<br>Let the day perish,<br>and the night.<br>Let it be darkness.</p>",
        )

    def test_prose_with_no_line_breaks_runs_on(self):
        self.assertEqual(
            self.build("JHN", [
                record("JHN.3.1.s1", ["JHN.3.1"], "There was a man."),
                record("JHN.3.2.s1", ["JHN.3.2"], "He came at night."),
            ]),
            "<p>There was a man. He came at night.</p>",
        )

    def test_a_verse_book_sets_every_verse_on_its_own_line(self):
        self.assertEqual(
            self.build("PRO", [
                record("PRO.3.1.s1", ["PRO.3.1"], "Do not forget my teaching."),
                record("PRO.3.2.s1", ["PRO.3.2"], "It will add years."),
            ]),
            "<p>Do not forget my teaching.<br>It will add years.</p>",
        )


class EmbedTests(SimpleTestCase):
    def test_a_placeholder_quotes_a_sentence_of_another_book(self):
        """From a chapter OWB splits into passage files (MAT.12.38-50.json)."""
        fake = FakeCheckout({"GEN": {"1": [record("GEN.1.1.s1", ["GEN.1.1"], "In the beginning.")]}}, {})
        self.addCleanup(fake.close)
        (fake.root / "content" / "MAT").mkdir()
        (fake.root / "content" / "MAT" / "MAT.12.38-50.json").write_text(json.dumps({"records": [
            record("MAT.12.42.s1", ["MAT.12.42"], "Someone greater than Solomon is here."),
        ]}))
        source = Source(fake.root, "GEN")
        self.assertEqual(
            source.embed("<p>{{OWB:MAT.12.42.s1}}</p>"),
            "<p>Someone greater than Solomon is here.</p>",
        )
        with self.assertRaises(CommandError):
            source.embed("{{OWB:MAT.12.43.s1}}")


class SummaryTests(SimpleTestCase):
    """OWB's chapter summaries, keyed by the source chapter, land in English ones."""

    def source(self, books, english, summaries) -> Source:
        fake = FakeCheckout(books, english)
        self.addCleanup(fake.close)
        (fake.root / "data" / "summaries").mkdir()
        for code, by_chapter in summaries.items():
            (fake.root / "data" / "summaries" / f"{code}.json").write_text(
                json.dumps({"summaries": {n: {"en": s} for n, s in by_chapter.items()}})
            )
        code = next(iter(books))
        return Source(fake.root, code)

    def test_each_chapter_takes_its_own_curled(self):
        source = self.source(
            {"PSA": {
                "1": [record("PSA.1.1.s1", ["PSA.1.1"], "How blessed.")],
                "2": [record("PSA.2.1.s1", ["PSA.2.1"], "Why do the nations rage?")],
            }},
            {},
            {"PSA": {"1": "The one who delights in God's instruction.", "2": "The \"nations\" plot."}},
        )
        self.assertEqual(
            source.chapter_summaries(),
            {1: "The one who delights in God’s instruction.", 2: "The “nations” plot."},
        )

    def test_a_chapter_hebrew_numbers_otherwise_joins_the_english_one_holding_it(self):
        """Hebrew Joel 3 is English 2:28-32; Hebrew 4 is English 3."""
        source = self.source(
            {"JOL": {
                "2": [record("JOL.2.1.s1", ["JOL.2.1", "JOL.2.2", "JOL.2.3"], "Blow the trumpet.")],
                "3": [record("JOL.3.1.s1", ["JOL.3.1", "JOL.3.2"], "I will pour out my Spirit.")],
                "4": [record("JOL.4.1.s1", ["JOL.4.1"], "In those days.")],
            }},
            {"JOL.3.1": ["JOL.2.28"], "JOL.3.2": ["JOL.2.29"], "JOL.4.1": ["JOL.3.1"]},
            {"JOL": {"2": "The day is coming.", "3": "The Spirit poured out.", "4": "The nations judged."}},
        )
        self.assertEqual(
            source.chapter_summaries(),
            {2: "The day is coming. The Spirit poured out.", 3: "The nations judged."},
        )

    def test_a_split_chapter_gives_its_summary_to_the_english_chapter_it_fills(self):
        """Hebrew Malachi 3:19-24 is all of English 4; 3:1-18 stays English 3."""
        source = self.source(
            {"MAL": {"3": [
                record("MAL.3.1.s1", ["MAL.3.1", "MAL.3.2"], "I am sending my messenger."),
                record("MAL.3.19.s1", ["MAL.3.19"], "The day is coming."),
            ]}},
            {"MAL.3.19": ["MAL.4.1"]},
            {"MAL": {"3": "A messenger, and the day."}},
        )
        self.assertEqual(
            source.chapter_summaries(), {3: "A messenger, and the day.", 4: "A messenger, and the day."}
        )

    def test_a_one_verse_shift_moves_no_summary_and_a_book_without_any_has_none(self):
        source = self.source(
            {"GEN": {
                "31": [record("GEN.31.54.s1", ["GEN.31.54"], "Jacob offered a sacrifice.")],
                "32": [
                    record("GEN.32.1.s1", ["GEN.32.1"], "Laban left."),
                    record("GEN.32.2.s1", ["GEN.32.2"], "Jacob went on."),
                    record("GEN.32.3.s1", ["GEN.32.3"], "He sent messengers."),
                ],
            }},
            {"GEN.32.1": ["GEN.31.55"], "GEN.32.2": ["GEN.32.1"], "GEN.32.3": ["GEN.32.2"]},
            {"GEN": {"31": "Jacob and Laban part.", "32": "Jacob prepares to meet Esau."}},
        )
        self.assertEqual(
            source.chapter_summaries(),
            {31: "Jacob and Laban part.", 32: "Jacob prepares to meet Esau."},
        )
        bare = self.source({"GEN": {"1": [record("GEN.1.1.s1", ["GEN.1.1"], "In the beginning.")]}}, {}, {})
        self.assertEqual(bare.chapter_summaries(), {})


class VerseNumberTests(SimpleTestCase):
    """Each ENGLISH verse is numbered once, before its first words."""

    def build(self, code: str, chapters: dict[str, list[dict]], english: dict, chapter: int) -> str:
        fake = FakeCheckout({code: chapters}, english)
        self.addCleanup(fake.close)
        source = Source(fake.root, code)
        return source.chapter_html(chapter, source.chapters()[chapter])

    def test_each_verse_is_numbered_once_with_an_anchor(self):
        html = self.build("JHN", {"3": [
                record("JHN.3.16.s1", ["JHN.3.16"], "God loved the world."),
                # A second sentence of the same verse: no second number.
                record("JHN.3.16.s2", ["JHN.3.16"], "He gave his Son."),
                # A sentence over two verses: the second numbered mid-sentence.
                record("JHN.3.17.s1", ["JHN.3.17", "JHN.3.18"], "He came \\v 18 to save."),
            ]}, {}, 3)
        self.assertTrue(html.startswith('<p><sup class="v" id="v16">16</sup>God loved the world.'))
        self.assertEqual(html.count('<sup class="v"'), 3)
        self.assertIn('<sup class="v" id="v17">17</sup>He came <sup class="v" id="v18">18</sup>to save.', html)

    def test_english_numbering_ranges_and_other_chapters(self):
        html = self.build("ISA", {"63": [
            record("ISA.63.18.s1", ["ISA.63.18"], "Our enemies trampled it."),
            # Hebrew 63:19 holds English 63:19 and 64:1.
            record("ISA.63.19.s1", ["ISA.63.19"], "Tear open the heavens."),
        ]}, {"ISA.63.19": ["ISA.63.19", "ISA.64.1"]}, 63)
        self.assertIn('<sup class="v" id="v19">19\u2013' + '64:1</sup>Tear', html)

    def test_two_source_verses_english_prints_as_one_are_numbered_once(self):
        """SBLGNT Revelation 12:18 and 13:1 are both English 13:1."""
        html = self.build("REV", {
            "12": [record("REV.12.18.s1", ["REV.12.18"], "It stood on the sand.")],
            "13": [record("REV.13.1.s1", ["REV.13.1"], "A beast rose from the sea.")],
        }, {}, 13)
        self.assertEqual(html.count('<sup class="v"'), 1)
        self.assertTrue(html.startswith('<p><sup class="v" id="v1">1</sup>It stood'))

    def test_a_verse_spilling_into_the_next_is_numbered_by_the_new_one(self):
        """Hebrew 1 Kings 18:34 is English 18:33b-34: it carries the 34."""
        html = self.build("1KI", {"18": [
            record("1KI.18.33.s1", ["1KI.18.33"], "He laid the wood."),
            record("1KI.18.34.s1", ["1KI.18.34"], "Fill four jars."),
        ]}, {"1KI.18.34": ["1KI.18.33", "1KI.18.34"]}, 18)
        self.assertIn('<sup class="v" id="v33">33</sup>He laid', html)
        self.assertIn('<sup class="v" id="v34">34</sup>Fill', html)

    def test_a_psalm_title_has_no_number(self):
        html = self.build("PSA", {"3": [
            record("PSA.3.1.s1", ["PSA.3.1"], "A psalm of David."),
            record("PSA.3.2.s1", ["PSA.3.2"], "LORD, how many are my foes!"),
        ]}, {"PSA.3.1": [], "PSA.3.2": ["PSA.3.1"]}, 3)
        self.assertTrue(html.startswith('<p><em>A psalm of David.</em></p><p><sup class="v" id="v1">1</sup>LORD'))
