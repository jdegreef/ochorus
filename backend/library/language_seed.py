"""Repo-owned seed data for the Language registry.

This dict is **not** what the translator reads at run time — that is the
``Language`` table (see ``library/languages.py``). This is the seed that puts
the built-in languages *into* that table and re-asserts their identity on every
deploy (``manage.py seed_languages``), so a fix here reaches production.

A language added from the admin ("Add a language") is absent from this file and
therefore never touched by the seed: the database owns it outright. That is the
line — repo-defined languages are configured in code, admin-defined ones in the
admin.
"""

from __future__ import annotations

# --- Target languages --------------------------------------------------------
# bible: the Take Root translation code whose wording is authoritative for
# Scripture quotations. Every code below is verified against the live API
# (GET /api/bible/<code>/JHN/1/ → 200 with verse text) EXCEPT fr, vi and ko, added
# from sessions that could not reach it; each says so in its own NOTE.
# The code is read ONLY at
# translation time — seeds and tests never hit the API — so a wrong value can't
# break the build, but it WILL garble a content job's scripture. Verify any new
# one before running its first job.
#
# Prefer a PUBLIC-DOMAIN text: this is a public-domain library, and a CC-BY
# Bible puts an attribution obligation on every quotation we render. Where that
# is unavoidable — Hindi, so far, the only licensed option — declare
# `bible_licence` and `bible_attribution` on the entry. They are not
# documentation: the readiness check reads them and refuses to launch a language
# whose licence asks for a credit that nothing is showing.

SEED_LANGUAGES: dict[str, dict] = {
    "es": {
        "name": "Spanish",
        "native": "Español",
        "bible": "rv1858",
        "bible_label": "Reina-Valera (1858/1862)",
        "glossary": {
            "justification": "justificación",
            "sanctification": "santificación",
            "atonement": "expiación",
            "grace": "gracia",
            "the flesh": "la carne",
            "abide": "permanecer",
            "the Holy Spirit": "el Espíritu Santo",
            "the Lord": "el Señor",
            "godliness": "piedad",
            "intercession": "intercesión",
            "surrender": "entrega / rendición",
        },
    },
    "sw": {
        "name": "Swahili",
        "native": "Kiswahili",
        # The Open Word Bible, Swahili Balanced (CC0), bundled as
        # data/bible/owb-sw-b.json.gz (scripts/build_owb_bible.py --language
        # sw) and served offline by translation.fetch_chapter (founder
        # decision, 2026-11-19: every Swahili work quotes OWB, as Amharic does).
        # It replaced `swhonen`, a Take Root text that was never the Swahili
        # Union wording the corpus actually quoted, and for which no
        # public-domain Union text was reachable, so most verses had to be
        # mined from earlier editions or self-rendered. OWB is complete (66
        # books) and CC0, so no credit line is owed. The glossary below is for
        # the translator's own prose; a quoted verse keeps OWB's words even
        # where they differ (Rom 8 "flesh" is "asili ya dhambi" in OWB).
        "bible": "owb-sw",
        "bible_label": "Open Word Bible (OWB), Balanced",
        "glossary": {
            "justification": "kuhesabiwa haki",
            "sanctification": "utakaso",
            "atonement": "upatanisho",
            "grace": "neema",
            "the flesh": "mwili",
            "abide": "kukaa (ndani ya Kristo)",
            "the Holy Spirit": "Roho Mtakatifu",
            "the Lord": "Bwana",
            "godliness": "utauwa",
            "intercession": "maombezi",
            "surrender": "kujisalimisha",
        },
    },
    "lg": {
        "name": "Luganda",
        "native": "Luganda",
        "bible": "lug",
        "bible_label": "Open Luganda Contemporary Bible (OLCB)",
        # The second licensed Bible in the library, and it was declared as
        # public domain by omission for months. `lug` on the ebible mirror is
        # the Open Luganda Contemporary Bible (2017), and its meta.json says
        # `cc-by-sa` with attribution to Biblica, Inc. — not public domain, and
        # the old "(open)" label read as though it were.
        #
        # Measured on 2026-09-02 before this was fixed: 242 quoted spans across
        # 17 of the 18 shipped Luganda books reproduce OLCB verbatim, 2,867
        # words in total, with runs up to 34 words (Num 7:89 in
        # the-inner-chamber is character-identical bar the apostrophe form).
        # That is not chance — random 6-word runs of shipped Luganda PROSE match
        # OLCB once in 3,000. So the credit is owed on text already live.
        #
        # `_attribution_check` gates on `bible_licence` being non-blank, so
        # leaving it unset made the check that exists for exactly this case skip
        # with "Public-domain Bible — nothing to credit." The declaration was
        # the bug; the guard was fine.
        "bible_licence": "CC BY-SA 4.0",
        "bible_attribution": (
            "Scripture quotations are from the Open Luganda Contemporary Bible, "
            "© Biblica, Inc., licensed under "
            "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/)."
        ),
        "glossary": {
            "justification": "okuweebwa obutuukirivu",
            "sanctification": "okutukuzibwa",
            "atonement": "okutangirira",
            "grace": "ekisa",
            "the flesh": "omubiri",
            "abide": "okubeera (mu Kristo)",
            "the Holy Spirit": "Omwoyo Omutukuvu",
            "the Lord": "Mukama",
            "godliness": "okutya Katonda",
            "intercession": "okwegayiririra abalala",
            "surrender": "okwewaayo",
        },
    },
    "pt": {
        "name": "Portuguese",
        "native": "Português",
        # There is no standalone Almeida on Take Root; both Portuguese options
        # are Bíblia Livre editions descended from it. Chose the PUBLIC-DOMAIN
        # one — the alternative, porbr2018 ("Bíblia
        # Livre", CC BY 4.0, © 2018 Diego Santos, Mario Sérgio & Marco Teles),
        # would require carrying that attribution wherever we quote scripture.
        # porbrbsl also keeps the Almeida-tradition wording ("No princípio era o
        # Verbo" vs porbr2018's "a Palavra").
        "bible": "porbrbsl",
        "bible_label": "Bíblia Livre para o Mundo (public domain)",
        "glossary": {
            "justification": "justificação",
            "sanctification": "santificação",
            "atonement": "expiação",
            "grace": "graça",
            "the flesh": "a carne",
            "abide": "permanecer",
            "the Holy Spirit": "o Espírito Santo",
            "the Lord": "o Senhor",
            "godliness": "piedade",
            "intercession": "intercessão",
            "surrender": "entrega / rendição",
        },
    },
    "ar": {
        "name": "Arabic",
        "native": "العربية",
        # Smith–Van Dyck (1865): the standard Arabic Bible and the register
        # Arabic Christian readers expect for devotional prose. Public domain —
        # verified against Take Root's catalog (is_public_domain: true) and the
        # live API.
        "bible": "arb-vd",
        "bible_label": "Van Dyck (1865)",
        "glossary": {
            "justification": "التبرير",
            "sanctification": "التقديس",
            "atonement": "الكفّارة",
            "grace": "النعمة",
            "the flesh": "الجسد",
            "abide": "الثبات",
            "the Holy Spirit": "الروح القدس",
            "the Lord": "الرب",
            "godliness": "التقوى",
            "intercession": "الشفاعة",
            "surrender": "التسليم",
        },
    },
    "uk": {
        "name": "Ukrainian",
        "native": "Українська",
        # Kulish (1905) — the first complete Ukrainian Bible, and the only
        # complete PUBLIC-DOMAIN Ukrainian text Take Root carries. The two
        # alternatives both fail us: the Відкритий Новий Переклад is NT +
        # Psalms only, so it cannot answer an arbitrary reference, and Ohienko
        # — the text most Ukrainian churches actually read — is licensed.
        #
        # The tradeoff: Kulish predates the 1928 orthography, so it reads
        # markedly archaic (сьвіт for світ, postposed ся, "глаголав"). That is
        # a fair match for the 19th-century authors this library carries —
        # Spurgeon and Moody quoting a contemporaneous Bible — but it will read
        # old to a Ukrainian reader in a way Van Dyck does not to an Arabic one.
        # Revisit if we ever take on a licensed text.
        #
        # NOTE: John 15 renders correctly under this code in the Take Root
        # reader. Verify end-to-end before the first job with
        #   CHECK_BIBLE_CODES=1 uv run python manage.py test \
        #     library.tests_languages.LanguageSeedTableTests
        # from a network that can reach api.takeroot.bible.
        "bible": "ukr-kul",
        "bible_label": "Kulish (1905)",
        # Prose vocabulary is modern standard Ukrainian; scripture quotations
        # follow Kulish. The two diverge most at "abide" — Kulish's John 15
        # reads пробувайте в мені, where modern usage is перебувати. Prose uses
        # the modern form; quoted verses keep Kulish's wording.
        "glossary": {
            "justification": "виправдання",
            "sanctification": "освячення",
            "atonement": "спокута",
            "grace": "благодать",
            "the flesh": "тіло",
            "abide": "перебувати",
            "the Holy Spirit": "Святий Дух",
            "the Lord": "Господь",
            "godliness": "побожність",
            "intercession": "заступництво",
            "surrender": "віддання себе / повна віддача",
        },
    },
    "hi": {
        "name": "Hindi",
        "native": "हिन्दी",
        # Indian Revised Version — a formal-equivalence revision in the classical
        # register Hindi Christian readers expect, and the text most Hindi
        # churches quote. Verified against the live API (hin-irv, the obvious
        # guess and the form's old placeholder, 404s).
        #
        # CC BY-SA 4.0, © 2017-2019 Bridge Connectivity Solutions — the only
        # Hindi Bibles on Take Root are licensed (the alternative, hincv, is
        # Biblica's). Share-Alike binds derivatives of the Bible text itself, not
        # the library that quotes it, but it does want the credit line carried
        # wherever the verses are shown.
        "bible": "irvhin",
        "bible_label": "Indian Revised Version (IRV), Hindi",
        # The FIRST non-public-domain Bible in the library, and so the first
        # licence that asks for something back. `bible_licence` being non-blank
        # is what makes the readiness check demand a credit line before this
        # language can go live; `bible_attribution` is that line, and
        # frontend/src/lib/bibleCredit.ts must carry the same text (a test
        # below pins the two together).
        #
        # Left in the publisher's own wording rather than rendered into Hindi:
        # the edition name, the copyright holder and the licence are proper
        # nouns that a translation would only obscure. A native reviewer may
        # want to localize the framing around them later — that is an editorial
        # improvement, not a compliance gap.
        "bible_licence": "CC BY-SA 4.0",
        # The URI is not decoration: CC BY-SA 4.0 §3(a)(1)(A)(iii) asks for a
        # link to the licence "if supplied", and where the notice is already
        # HTML in a footer there is no reading of "reasonably practicable" that
        # excuses leaving it out.
        "bible_attribution": (
            "Scripture quotations are from the Indian Revised Version (IRV), "
            "© 2017–2019 Bridge Connectivity Solutions, licensed under "
            "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/)."
        ),
        # 8 of these 11 appear verbatim in the IRV itself (checked against
        # Eph 2, Rom 3/8, John 14/15, 1 Thess 4, 1 Tim 4, Phil 2). The three that
        # do not are where the IRV uses a verbal construction and devotional
        # prose needs a noun: "justification" follows the IRV's own root
        # (धर्मी ठहरे, Rom 5:1); "intercession" and "surrender" take the nouns
        # Hindi Christian writing uses, where the IRV has निवेदन करता है
        # (Rom 8:34) and चढ़ाओ (Rom 12:1).
        "glossary": {
            "justification": "धर्मी ठहराया जाना",
            "sanctification": "पवित्रीकरण",
            "atonement": "प्रायश्चित्त",
            "grace": "अनुग्रह",
            "the flesh": "शरीर",
            "abide": "बने रहना",
            "the Holy Spirit": "पवित्र आत्मा",
            "the Lord": "प्रभु",
            "godliness": "भक्ति",
            "intercession": "मध्यस्थता",
            "surrender": "समर्पण",
        },
    },
    "fr": {
        "name": "French",
        "native": "Français",
        # Louis Segond (1910): the standard French Protestant Bible and the
        # register French Christian readers expect for devotional prose — a fair
        # match for the 19th-century authors this library carries, who quote a
        # contemporaneous text. PUBLIC DOMAIN (verified on the ebible mirror:
        # bibles/fra_lsg/meta.json → license "public", attribution "public
        # domain", ebible id fraLSG), so no attribution obligation and no
        # bibleCredit.ts entry is owed.
        #
        # French was first added from the admin ("Add a language"), so it lived
        # only in the prod DB and its glossary/Bible were unreadable to a worker
        # session; a batch of French bios shipped self-rendering all scripture.
        # This entry adopts French into the repo seed so its identity, Bible and
        # theology glossary are re-asserted on every deploy like the built-in
        # languages, and so translation jobs have a glossary to follow.
        #
        # NOTE: `bible` is the Take Root translation code, which this (egress-
        # blocked) session CANNOT verify — api.takeroot.bible is unreachable
        # here. `fralsg` is the best guess (cf. ebible id fraLSG); alternatives
        # to try are `fra-lsg` and `fraLSG`. A wrong value cannot break the build
        # (seeds/tests never hit the API) but WILL garble a networked translation
        # run's scripture, so VERIFY before the first API-backed French job:
        #   CHECK_BIBLE_CODES=1 uv run python manage.py test \
        #     library.tests_languages.LanguageSeedTableTests
        # from a network that can reach api.takeroot.bible. Worker sessions mine
        # Segond verbatim from the ebible mirror instead (raw.githubusercontent
        # .com/gracious-tech/fetch_collection, bibles/fra_lsg/usfm), which needs
        # no Take Root code.
        "bible": "fralsg",
        "bible_label": "Louis Segond (1910)",
        # Segond's own wording where it is fixed vocabulary: "Demeurez en moi"
        # (John 15) for abide, "le Saint-Esprit", "le Seigneur". "abandon /
        # consécration" for surrender follows the French devotional tradition
        # (Guyon, Fénelon) the library carries.
        "glossary": {
            "justification": "justification",
            "sanctification": "sanctification",
            "atonement": "expiation",
            "grace": "grâce",
            "the flesh": "la chair",
            "abide": "demeurer",
            "the Holy Spirit": "le Saint-Esprit",
            "the Lord": "le Seigneur",
            "godliness": "la piété",
            "intercession": "intercession",
            "surrender": "abandon / consécration",
        },
    },
    "vi": {
        "name": "Vietnamese",
        "native": "Tiếng Việt",
        # Kinh Thánh (1925/1934), the Cadman translation: the standard Protestant
        # Vietnamese Bible, still the text most Vietnamese Protestant churches
        # read, and PUBLIC DOMAIN (ebible mirror: bibles/vie_kt/meta.json →
        # license "public", ebible id vie1934). No credit line is owed, so no
        # bibleCredit.ts entry. The alternative on the mirror, the Open
        # Vietnamese Contemporary Bible (vie_bib), is Biblica's CC BY-SA.
        #
        # Like Kulish for Ukrainian, Cadman reads old (ngươi, chẳng, luống
        # nhưng) — a fair match for the 19th-century authors this library
        # carries. Prose is modern Vietnamese; quoted verses keep Cadman.
        #
        # `bible` is the Take Root code, verified 2026-10-13 (CHECK_BIBLE_CODES):
        # Take Root names this text "vietnamese", NOT the ebible id vie1934,
        # which it does not carry. Its capital Đ arrives as U+00D0 (Ð), which
        # translation.fetch_chapter repairs. Worker sessions can also mine
        # Cadman from the ebible mirror (raw.githubusercontent.com/
        # gracious-tech/fetch_collection, bibles/vie_kt/usfm); the two differ
        # only by edition variants (nhơn/nhân), as KJV printings do.
        "bible": "vietnamese",
        "bible_label": "Kinh Thánh (Cadman, 1925)",
        # PROTESTANT register throughout, pinned because Vietnamese splits by
        # tradition: Đức Chúa Trời / Đức Thánh Linh (Protestant, and Cadman's
        # own) against Thiên Chúa / Chúa Thánh Thần (Catholic). "abide" is
        # Cadman's John 15:4 (Hãy cứ ở trong ta). "God" is not a glossary term
        # (GLOSSARY_TERMS is fixed and the admin rejects others), so the
        # Protestant Đức Chúa Trời is carried by "the Holy Spirit" / "the Lord"
        # here and by the translation-worker brief. A draft for native review.
        "glossary": {
            "justification": "sự xưng công bình",
            "sanctification": "sự nên thánh",
            "atonement": "sự chuộc tội",
            "grace": "ân điển",
            "the flesh": "xác thịt",
            "abide": "ở trong",
            "the Holy Spirit": "Đức Thánh Linh",
            "the Lord": "Chúa",
            "godliness": "sự tin kính",
            "intercession": "sự cầu thay",
            "surrender": "sự dâng mình / đầu phục",
        },
    },
    "ko": {
        "name": "Korean",
        "native": "한국어",
        # The ebible "kor" text (mirror: bibles/kor_old, all 66 books). The
        # mirror's metadata calls it "Korean Bible (1910)", but the wording is
        # the 개역 (Revised) tradition in modern spelling — 태초에 말씀이
        # 계시니라 (John 1:1), 내 안에 거하라 (John 15:4), 하나님 throughout —
        # which is the text Korean Protestant readers know. PUBLIC DOMAIN
        # (meta.json: license "public"), so no credit line is owed and no
        # bibleCredit.ts entry.
        #
        # Deliberately NOT 개역개정 (1998), the text most churches read today:
        # it is the Korean Bible Society's and licensed. Where this text and
        # 개역개정 differ, quoted verses keep this one.
        #
        # `bible` is the Take Root code, verified 2026-10-13 (CHECK_BIBLE_CODES):
        # Take Root names this text "korean", NOT the ebible id kor, which it
        # does not carry. It is the 개역 in a Baptist edition — 침례 for every
        # 세례 — which translation.fetch_chapter restores. Otherwise it matches
        # the ebible mirror (raw.githubusercontent.com/gracious-tech/
        # fetch_collection, bibles/kor_old/usfm) up to later spelling
        # (가까웠/가까왔) and the mirror's backtick quote marks.
        "bible": "korean",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "개역 성경",
        # Protestant register throughout: 하나님 (never the Catholic 하느님).
        # "abide" and "the flesh" are this Bible's own words (John 15:4 거하라;
        # Rom 8 육신). Prose is 합니다체. A draft for native review.
        "glossary": {
            "justification": "칭의",
            "sanctification": "성화",
            "atonement": "속죄",
            "grace": "은혜",
            "the flesh": "육신",
            "abide": "거하다",
            "the Holy Spirit": "성령",
            "the Lord": "주",
            "godliness": "경건",
            "intercession": "중보기도",
            "surrender": "순복",
        },
    },
    "ja": {
        "name": "Japanese",
        "native": "日本語",
        # The Open Word Bible, Japanese Balanced (CC0), bundled as
        # data/bible/owb-ja-b.json.gz (scripts/build_owb_bible.py --language
        # ja) and served offline by translation.fetch_chapter (founder
        # decision, 2026-11-19: every Japanese work quotes OWB, as Amharic
        # does). It replaced the 口語訳聖書 (Take Root `japkougo`, 1954/1955,
        # public domain), which needed the network: api.takeroot.bible was
        # often unreachable from worker sessions, so shelves shipped without a
        # verse and books self-rendered. OWB is complete (66 books) and CC0, so
        # no credit line is owed. The bundle drops the ASCII space OWB's
        # exporter puts between poetic lines (Japanese takes none); every
        # character of the wording is kept.
        "bible": "owb-ja",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # The reader cannot produce 「 」 (see Language.typography), so the
        # translation must set it. The convention every later ja book measures
        # from, until a shipped ja book exists to measure.
        "typography": (
            "Set Japanese typography in the text itself. It overrides the rules "
            "above on preserving HTML entities and keeping English name forms "
            "wherever they conflict. Every quotation is set in 「 」 — "
            "including each &quot; entity or straight or curly quote in the "
            "source, which are quotation marks, not entities to preserve — a "
            "quotation inside a quotation in 『 』, and a book title in 『 』; "
            "never leave &quot;, \" or “ ” in the Japanese. Full-width 。、！？ "
            "and （ ）, no spaces between words or after punctuation, the "
            "ellipsis as …… and the dash as ——. Verse references in Western "
            "digits with no space: ヨハネによる福音書15:4. Personal names with "
            "no conventional Japanese form are written in katakana "
            "(スポルジョン, アンドリュー・マーレー), never left in Latin letters."
        ),
        # Protestant register throughout: 神 (never the Catholic-leaning 天主),
        # 聖霊, 主. "abide" is OWB's own John 15:4 (わたしのうちにとどまりなさい),
        # with つながる kept for the shelf title キリストにつながる; and "the flesh" its Romans 8 肉. Prose is です・ます体; a quoted verse
        # keeps OWB's own wording and register. A draft for native review.
        "glossary": {
            "justification": "義認",
            "sanctification": "聖化",
            "atonement": "贖い",
            "grace": "恵み",
            "the flesh": "肉",
            "abide": "とどまる / つながる",
            "the Holy Spirit": "聖霊",
            "the Lord": "主",
            "godliness": "敬虔",
            "intercession": "とりなし",
            "surrender": "献身 / 明け渡し",
        },
    },
    "ru": {
        "name": "Russian",
        "native": "Русский",
        # The Open Word Bible, Russian Balanced (CC0), bundled as
        # data/bible/owb-ru-b.json.gz (scripts/build_owb_bible.py --language
        # ru) and served offline by translation.fetch_chapter (founder
        # decision, 2026-11-28: every Russian work quotes OWB, as Amharic,
        # Swahili, Japanese and Vietnamese do). It replaced the Synodal
        # translation (Take Root `synodal`, 1876, public domain), which needed
        # the network and served the Psalms in LXX numbering (Eng Ps 23 = Пс
        # 22), a trap every Russian job had to remember. OWB uses English
        # numbering and is complete (66 books) and CC0, so no credit line is
        # owed and no bibleCredit.ts entry.
        #
        # The ~117 Russian works shipped before the switch quote Synodal and
        # are being re-quoted to OWB; until each is, it keeps Synodal wording
        # and Synodal verse numbers.
        "bible": "owb-ru",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # Protestant register, in the shared vocabulary every Russian church
        # uses: Бог, Господь, Святой Дух. "abide" is OWB's own John 15:4
        # (пребывайте, as the Synodal's пребудьте) and "the flesh" its Romans 8
        # плоть. A draft for native review.
        "glossary": {
            "justification": "оправдание",
            "sanctification": "освящение",
            "atonement": "искупление",
            "grace": "благодать",
            "the flesh": "плоть",
            "abide": "пребывать",
            "the Holy Spirit": "Святой Дух",
            "the Lord": "Господь",
            "godliness": "благочестие",
            "intercession": "ходатайство / заступничество",
            "surrender": "предание себя Богу / посвящение",
        },
    },
    "zh": {
        "name": "Chinese (Simplified)",
        "native": "简体中文",
        # The Open Word Bible, Chinese Balanced (CC0), bundled as
        # data/bible/owb-zh-b.json.gz (scripts/build_owb_bible.py --language
        # zh) and served offline by translation.fetch_chapter (founder
        # decision, 2026-11-30: Chinese quotes OWB from its first work, as
        # Amharic, Swahili, Japanese, Vietnamese and Russian do). OWB-zh is
        # complete (66 books), uses English verse numbering and is CC0, so no
        # credit line is owed and no bibleCredit.ts entry. The Chinese Union
        # Version (Take Root `cus`, 1919, public domain) is the fallback only.
        #
        # Built with 他/你 for God (the deity_pronoun default, as the Union
        # Version prints it), not the honorific 祂/祢: OWB-zh leaves some of
        # God's pronouns outside that setting, so 祂 would switch forms mid-verse.
        # Its divine name is 上主 (not the Union Version's 耶和华) and it says 神.
        #
        # Code `zh`, not `zh-hans`: the URL prefix and the fixture file names
        # are two-letter elsewhere in the code. Search engines are told `zh-Hans`
        # in hreflang (frontend seo.hreflangTag); `<html lang>` stays `zh`.
        "bible": "owb-zh",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # smartQuotes.ts curls straight marks, but nothing supplies 《》 or the
        # full-width forms, and the reader cannot remove the spaces English
        # leaves after punctuation, so the translation sets them (see
        # Language.typography).
        "typography": (
            "Set Simplified Chinese typography in the text itself. It overrides "
            "the rules above on preserving HTML entities and keeping English name "
            "forms wherever they conflict. Quotations in mainland marks: “ ” "
            "outside, ‘ ’ inside a quotation — including each &quot; entity or "
            "straight quote in the source, which are quotation marks, not "
            "entities to preserve; never 「 」 and never a straight \". Book "
            "titles in 《 》. Full-width ，。、；：？！ and （ ）, no spaces "
            "between words or after punctuation, the ellipsis as …… and the dash "
            "as ——. Verse references in Western digits: 约翰福音 15:4. Personal "
            "names take their established Chinese forms (司布真, 慕安得烈, 戴德生, "
            "班扬, 慕迪) and otherwise a standard transliteration with the "
            "middle dot (约翰·卫斯理), never left in Latin letters. No italics "
            "for emphasis in Chinese: keep the source's <em> tags, which the "
            "reader sets upright."
        ),
        # Protestant mainland register: 神 (never 天主), 圣灵, 主. "abide" is
        # OWB's own John 15:4 (留在我里面) and "the flesh" its Romans 8 肉体;
        # 称义 is its Romans 5:1 (被称为义), 敬虔 its 1 Timothy 4:7, 代求 its
        # 1 Timothy 2:1. Mainland punctuation: “ ” and ‘ ’, 《》 for titles,
        # ……, ——. A draft for native review.
        "glossary": {
            "justification": "称义",
            "sanctification": "成圣",
            "atonement": "赎罪 / 救赎",
            "grace": "恩典",
            "the flesh": "肉体",
            "abide": "留在（基督里）/ 常在",
            "the Holy Spirit": "圣灵",
            "the Lord": "主",
            "godliness": "敬虔",
            "intercession": "代求 / 代祷",
            "surrender": "降服 / 献上自己",
        },
    },
    "id": {
        "name": "Indonesian",
        "native": "Bahasa Indonesia",
        # The Open Word Bible, Indonesian Balanced (CC0), bundled as
        # data/bible/owb-id-b.json.gz (scripts/build_owb_bible.py --language
        # id) and served offline by translation.fetch_chapter: Indonesian
        # quotes OWB from its first work, as Chinese did (the project rule:
        # OWB only). OWB-id is complete (66 books, built from OWB commit
        # f4ff809), uses English verse numbering and is CC0, so no credit line
        # is owed and no bibleCredit.ts entry.
        #
        # OWB-id says Allah for God and TUHAN (small caps in print) for the
        # divine name, as Indonesian Protestant Bibles do, and capitalises
        # God's pronouns with a hyphen (Dia, -Nya, Aku, -Ku). It sets speech
        # in straight quotes; smartQuotes.ts curls them on the page.
        "bible": "owb-id",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # Protestant register in the shared church vocabulary: Allah, TUHAN,
        # Tuhan, Roh Kudus. "abide" is OWB's own John 15:4 (Tinggallah di dalam
        # Aku) and "the flesh" its Romans 8 daging; "justification" follows
        # its Romans 5:1 (dinyatakan benar), "godliness" its 1 Timothy 4:7
        # (kesalehan) and "intercession" its 1 Timothy 2:1 (syafaat). Prose
        # addresses the reader as "Anda" and a congregation as "kalian"; a
        # quoted verse keeps OWB's own wording. A draft for native review.
        "glossary": {
            "justification": "pembenaran (dinyatakan benar)",
            "sanctification": "pengudusan",
            "atonement": "pendamaian / penebusan",
            "grace": "kasih karunia",
            "the flesh": "daging",
            "abide": "tinggal (di dalam Kristus)",
            "the Holy Spirit": "Roh Kudus",
            "the Lord": "Tuhan",
            "godliness": "kesalehan",
            "intercession": "syafaat",
            "surrender": "penyerahan diri",
        },
    },
    "fa": {
        "name": "Persian",
        "native": "فارسی",
        # The Open Word Bible, Persian Balanced (CC0), bundled as
        # data/bible/owb-fa-b.json.gz (scripts/build_owb_bible.py --language
        # fa) and served offline by translation.fetch_chapter. Persian quotes
        # OWB from its first work, as Chinese and Indonesian did (the project
        # rule: OWB only). OWB-fa is complete (66 books, built from OWB commit
        # be3ba48), uses English verse numbering and is CC0, so no credit line
        # is owed and no bibleCredit.ts entry.
        #
        # OWB-fa is standard written Persian of Iran (Dari readers read it
        # too), right to left. It says خدا for God and خداوند for the divine
        # name, مسیح for Christ, and addresses God and Jesus as تو. Its verse
        # records keep ASCII digits; showing Persian digits is a display step.
        "bible": "owb-fa",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # Each term follows OWB-fa's own Balanced wording: Romans 5:1 (پارسا
        # اعلام شده‌ایم), Hebrews 10:10 (مقدس شده‌ایم), Ephesians 2:8 (فیض),
        # Romans 8:9 (نفس for the flesh as a power), John 15:4 (بمانید),
        # 1 Timothy 4:7 (دینداری) and 2:1 (شفاعت). Prose addresses the reader
        # as شما; a quoted verse keeps OWB's own wording. A draft for native
        # review.
        "glossary": {
            "justification": "پارسا اعلام شدن (پارسا شمرده شدن)",
            "sanctification": "تقدیس",
            "atonement": "کفاره",
            "grace": "فیض",
            "the flesh": "نفس (طبیعت گناه‌آلود)",
            "abide": "ماندن (در مسیح)",
            "the Holy Spirit": "روح‌القدس",
            "the Lord": "خداوند",
            "godliness": "دینداری",
            "intercession": "شفاعت",
            "surrender": "تسلیم",
        },
    },
    "tl": {
        "name": "Tagalog",
        "native": "Tagalog",
        # The Open Word Bible, Tagalog Balanced (CC0), bundled as
        # data/bible/owb-tl-b.json.gz (scripts/build_owb_bible.py --language
        # tl) and served offline by translation.fetch_chapter. Tagalog quotes
        # OWB from its first work, as Chinese, Indonesian and Persian did (the
        # project rule: OWB only). OWB-tl is complete (66 books, 31,079 verses,
        # built from OWB commit 8be391e), uses English verse numbering and is
        # CC0, so no credit line is owed and no bibleCredit.ts entry.
        #
        # OWB-tl is standard Tagalog (the base of Filipino). It says Diyos for
        # God, PANGINOON (small caps in print) for the divine name, Jesus
        # Cristo and Banal na Espiritu, and capitalises God's pronouns (Siya,
        # Niya, Kaniya, Iyo). It sets speech in straight quotes; smartQuotes.ts
        # curls them on the page.
        "bible": "owb-tl",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # Each term follows OWB-tl's own Balanced wording: Romans 5:1
        # (inaring-matuwid), Hebrews 10:10 (ginawa tayong banal), 1 John 2:2
        # (handog ng pagtubos), Ephesians 2:8 (biyaya), Romans 8:9 (makasalanang
        # pagkatao for the flesh as a power), John 15:4 (manatili), 1 Timothy
        # 4:7 (pagkamaka-Diyos) and 2:1 (pagdulog para sa iba). Prose addresses
        # the reader as "ikaw/kayo" with the polite "po" left out, as written
        # devotional Tagalog does; a quoted verse keeps OWB's own wording. A
        # draft for native review.
        "glossary": {
            "justification": "pag-aaring-matuwid (inaring-matuwid)",
            "sanctification": "pagpapabanal",
            "atonement": "pagtubos (handog ng pagtubos)",
            "grace": "biyaya",
            "the flesh": "makasalanang pagkatao (laman)",
            "abide": "manatili (kay Cristo)",
            "the Holy Spirit": "Banal na Espiritu",
            "the Lord": "Panginoon",
            "godliness": "pagkamaka-Diyos",
            "intercession": "pamamagitan sa panalangin (pagdulog para sa iba)",
            "surrender": "pagsuko",
        },
    },
    "ha": {
        "name": "Hausa",
        "native": "Hausa",
        # The Open Word Bible, Hausa Balanced (CC0), bundled as
        # data/bible/owb-ha-b.json.gz (scripts/build_owb_bible.py --language
        # ha) and served offline by translation.fetch_chapter. Hausa quotes
        # OWB from its first work, as Chinese, Indonesian, Persian and Tagalog
        # did (the project rule: OWB only). OWB-ha is complete (66 books,
        # 31,079 verses, built from OWB commit 7a9c62e), uses English verse
        # numbering and is CC0, so no credit line is owed and no
        # bibleCredit.ts entry.
        #
        # OWB-ha is standard written Hausa (boko, Latin script) of northern
        # Nigeria and Niger, with the hooked letters (ɓ ɗ ƙ ƴ) and the glottal
        # stop written with U+02BC (adduʼa, ʼyaʼya). It says Allah for God,
        # UBANGIJI (small caps in print) for the divine name and Ubangiji for
        # "the Lord", Yesu Almasihu and Ruhu Mai Tsarki. It sets speech in
        # straight quotes; smartQuotes.ts curls them on the page.
        "bible": "owb-ha",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # Each term follows OWB-ha's own Balanced wording: Romans 5:1 (an
        # baratar da mu), Hebrews 10:10 (aka mai da mu tsarkaka), 1 John 2:2
        # (hadayar kafara), Ephesians 2:8 (alheri), Romans 8:9 and Galatians
        # 5:16 (halin mutuntaka for the flesh as a power), John 15:4 (ku
        # zauna a cikina), 1 Timothy 4:7 (ibada) and 2:1 (roƙo a madadin
        # waɗansu). Prose addresses the reader as "kai/ke" (one reader) or
        # "ku" (many); a quoted verse keeps OWB's own wording.
        "glossary": {
            "justification": "baratarwa (an baratar da mu)",
            "sanctification": "tsarkakewa",
            "atonement": "kafara (hadayar kafara)",
            "grace": "alheri",
            "the flesh": "halin mutuntaka",
            "abide": "zauna (cikin Almasihu)",
            "the Holy Spirit": "Ruhu Mai Tsarki",
            "the Lord": "Ubangiji",
            "godliness": "ibada",
            "intercession": "roƙo a madadin waɗansu",
            "surrender": "miƙa kai (ga Allah)",
        },
    },
    "pa": {
        "name": "Punjabi",
        "native": "ਪੰਜਾਬੀ",
        # The Open Word Bible, Punjabi Balanced (CC0), bundled as
        # data/bible/owb-pa-b.json.gz (scripts/build_owb_bible.py --language
        # pa) and served offline by translation.fetch_chapter. Punjabi quotes
        # OWB from its first work, as Hausa and Tagalog did (the project rule:
        # OWB only). OWB-pa is complete (66 books, 31,079 verses, built from
        # OWB commit 3081ee2), uses English verse numbering and is CC0, so no
        # credit line is owed and no bibleCredit.ts entry.
        #
        # OWB-pa is standard written Punjabi of Indian Punjab, in Gurmukhi
        # (not Shahmukhi). It says ਪਰਮੇਸ਼ੁਰ for God, ਪ੍ਰਭੂ for the divine name
        # and "the Lord" alike (never ਯਹੋਵਾਹ), ਯਿਸੂ ਮਸੀਹ and ਪਵਿੱਤਰ ਆਤਮਾ, and
        # speaks of God and Jesus in the honorific plural (ਪਰਮੇਸ਼ੁਰ … ਹਨ).
        # Sentences end in the danda (।), digits are Western. It sets speech in
        # straight quotes; smartQuotes.ts curls them on the page.
        "bible": "owb-pa",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # Each term follows OWB-pa's own Balanced wording: Romans 5:1 (ਧਰਮੀ
        # ਠਹਿਰਾਏ ਗਏ), Hebrews 10:10 (ਪਵਿੱਤਰ ਕੀਤੇ ਗਏ), 1 John 2:2 (ਪ੍ਰਾਸਚਿਤ),
        # Ephesians 2:8 (ਕਿਰਪਾ), Romans 8:9 and Galatians 5:16 (ਸਰੀਰ), John
        # 15:4 (ਬਣੇ ਰਹੋ), 1 Timothy 4:7 (ਭਗਤੀ) and 2:1 (ਸਿਫ਼ਾਰਸ਼ਾਂ). Prose
        # addresses the reader as ਤੁਸੀਂ and God in prayer as ਤੂੰ; a quoted
        # verse keeps OWB's own wording.
        "glossary": {
            "justification": "ਧਰਮੀ ਠਹਿਰਾਇਆ ਜਾਣਾ",
            "sanctification": "ਪਵਿੱਤਰੀਕਰਨ (ਪਵਿੱਤਰ ਕੀਤਾ ਜਾਣਾ)",
            "atonement": "ਪ੍ਰਾਸਚਿਤ",
            "grace": "ਕਿਰਪਾ",
            "the flesh": "ਸਰੀਰ",
            "abide": "ਬਣੇ ਰਹਿਣਾ (ਮਸੀਹ ਵਿੱਚ)",
            "the Holy Spirit": "ਪਵਿੱਤਰ ਆਤਮਾ",
            "the Lord": "ਪ੍ਰਭੂ",
            "godliness": "ਭਗਤੀ",
            "intercession": "ਦੂਜਿਆਂ ਲਈ ਪ੍ਰਾਰਥਨਾ (ਸਿਫ਼ਾਰਸ਼)",
            "surrender": "ਸਮਰਪਣ (ਪਰਮੇਸ਼ੁਰ ਦੇ ਅੱਗੇ)",
        },
    },
    "ur": {
        "name": "Urdu",
        "native": "اردو",
        # The Open Word Bible, Urdu Balanced (CC0), bundled as
        # data/bible/owb-ur-b.json.gz (scripts/build_owb_bible.py --language
        # ur) and served offline by translation.fetch_chapter. Urdu quotes OWB
        # from its first work, as Chinese, Indonesian, Persian, Tagalog and
        # Hausa did (the project rule: OWB only). OWB-ur is complete (66 books,
        # 31,079 verses, built from OWB commit 3081ee2), uses English verse
        # numbering and is CC0, so no credit line is owed and no
        # bibleCredit.ts entry.
        #
        # OWB-ur is standard written Urdu of Pakistan and India, right to left,
        # in the Perso-Arabic script (Nastaliq in print; fonts-ur.css). It says
        # خدا for God, خداوند for the divine name and "the Lord", یسوع مسیح,
        # and روح القدس; it addresses God as تو. Its verse records keep ASCII
        # digits and straight quotes.
        "bible": "owb-ur",
        # The NAME of the text, not a description: the translation prompt says
        # "use the supplied {bible_label} wording", so this is what it quotes.
        "bible_label": "Open Word Bible (OWB), Balanced",
        # Each term follows OWB-ur's own Balanced wording: Romans 3:24 and 5:1
        # (راستباز ٹھہرائے جاتے ہیں), Hebrews 10:10 (پاک کیے گئے), 1 John 2:2
        # (کفارہ), Ephesians 2:8 (فضل), Romans 8:8 and Galatians 5:17 (جسم for
        # the flesh as a power), John 15:4 (قائم رہو), 1 Timothy 4:7 (دین
        # داری) and 2:1 (شفاعتیں). Prose addresses the reader as آپ; a quoted
        # verse keeps OWB's own wording.
        "glossary": {
            "justification": "راستباز ٹھہرایا جانا",
            "sanctification": "پاکیزگی (تقدیس)",
            "atonement": "کفارہ",
            "grace": "فضل",
            "the flesh": "جسم (جسمانی فطرت)",
            "abide": "قائم رہنا (مسیح میں)",
            "the Holy Spirit": "روح القدس",
            "the Lord": "خداوند",
            "godliness": "دین داری",
            "intercession": "شفاعت",
            "surrender": "اپنے آپ کو خدا کے سپرد کرنا",
        },
    },
}
