"""Repo-owned seed data for the people FOUND IN a book (not its author).

This is the single source of truth for ``BookPerson`` membership — which bios a
book points at, and in what capacity — kept in a module of its own for the same
reason ``topic_seed.py`` is: the seed command pulls in
``django.core.management`` and ``library.models``, and this data is plain enough
that a reader of it should not have to. It is deliberately Django-free (plain
literals, string role values), so a non-Django tool could read it too.

Shape — an ordered list of works, each with an ordered list of the people in it::

    BOOK_PEOPLE = [
        ("men-who-moved-heaven", [
            ("george-whitefield", "subject"),
            ("john-wesley", "mentioned"),
        ]),
    ]

``book_slug`` is the canonical, language-agnostic work slug (the one a book file
is named for, e.g. ``men-who-moved-heaven.en.json`` → ``men-who-moved-heaven``);
ONE entry covers every language edition of that work. Each member is
``(author_slug, role)`` where ``author_slug`` is the slug of an existing
``Author`` (their bio) and ``role`` is one of ``PersonRole``'s values —
``"featured"``, ``"subject"`` or ``"mentioned"``. List position sets the display
order (``sort_order``). A member may carry a third item, the ``Chapter.order``
that tells their story — ``(author_slug, role, chapter)`` — in the anthologies
written for young readers, whose hubs open a face straight onto its chapter.

``manage.py seed_book_people`` upserts these into ``BookPerson`` on every deploy
(idempotent), tolerating a member whose author bio hasn't landed yet — it skips
the row rather than failing, so membership can be seeded slightly ahead of a
bio, the same way a topic can be seeded ahead of a book.

Populated by hand (or via the Django admin locally); the repo wins on deploy, so
keep the curation here rather than only in the database.

The Ochorus Originals are biographical anthologies — one chapter per figure — so
the people in them are the figures each gives a chapter to (``role="subject"``),
listed in the book's own chapter order. Only figures who already have a bio in
the library are listed; a chapter subject with no bio yet is left out until one
is written (linking a bio-less name would be a dead end). ``A Hidden Fire`` is
the exception to the one-chapter-per-figure shape: it is a single biography of
Simeon Nsibambi, so he is its lone subject.
"""

from __future__ import annotations

# (book_slug, [(author_slug, role), ...]). See the module docstring for the
# shape and roles.
Member = tuple[str, str] | tuple[str, str, int]

BOOK_PEOPLE: list[tuple[str, list[Member]]] = [
    ("a-hidden-fire", [("simeon-nsibambi", "subject")]),
    # The young-reader anthologies — one chapter per life, so each member names
    # its chapter (the hubs' "people" strip opens it). Brave for God is for ages
    # 8–12, They Were Young for 13–17; a chapter whose subject has no bio yet
    # (Eric Liddell, Patrick, Perpetua…) waits for one.
    (
        "brave-for-god",
        [
            ("samuel-ajayi-crowther", "subject", 1),
            ("mary-slessor", "subject", 2),
            ("hudson-taylor", "subject", 3),
            ("george-muller", "subject", 4),
            ("gladys-aylward", "subject", 5),
            ("amy-carmichael", "subject", 6),
        ],
    ),
    (
        "brave-for-god-2",
        [
            ("william-carey", "subject", 1),
            ("david-livingstone", "subject", 2),
            ("festo-kivengere", "subject", 3),
            ("pandita-ramabai", "subject", 4),
            ("corrie-ten-boom", "subject", 5),
        ],
    ),
    (
        "brave-for-god-3",
        [
            ("jim-elliot", "subject", 2),
            ("elisabeth-elliot", "subject", 2),
            ("sadhu-sundar-singh", "subject", 3),
            ("lottie-moon", "subject", 4),
            ("helen-roseveare", "subject", 5),
            ("simeon-nsibambi", "subject", 6),
        ],
    ),
    (
        "brave-for-god-4",
        [
            ("john-g-paton", "subject", 1),
            ("mary-jones", "subject", 2),
            ("george-liele", "subject", 3),
            ("c-t-studd", "subject", 4),
            ("lilias-trotter", "subject", 5),
            ("ida-scudder", "subject", 6),
        ],
    ),
    (
        "they-were-young-1",
        [
            ("charles-h-spurgeon", "subject", 2),
            ("samson-occom", "subject", 3),
            ("robert-murray-mcheyne", "subject", 4),
            ("billy-graham", "subject", 5),
            ("kanzo-uchimura", "subject", 6),
            ("richard-allen", "subject", 7),
        ],
    ),
    (
        "they-were-young-2",
        [
            ("josephine-bakhita", "subject", 3),
            ("john-newton", "subject", 6),
            ("sadhu-sundar-singh", "subject", 7),
        ],
    ),
    (
        "they-were-young-3",
        [
            ("augustine-of-hippo", "subject", 2),
            ("blaise-pascal", "subject", 3),
            ("isaac-watts", "subject", 4),
            ("jonathan-edwards", "subject", 5),
            ("c-s-lewis", "subject", 6),
            ("dietrich-bonhoeffer", "subject", 7),
        ],
    ),
    (
        "they-were-young-4",
        [
            ("david-brainerd", "subject", 2),
            ("william-carey", "subject", 3),
            ("amy-carmichael", "subject", 5),
            ("jim-elliot", "subject", 7),
        ],
    ),
    # Pierson's authorised memoir of Müller — like A Hidden Fire, a single
    # biography, so its subject is its lone member.
    (
        "generals-of-the-faith",
        [
            ("charles-finney", "subject"),
            ("dwight-l-moody", "subject"),
            ("a-b-simpson", "subject"),
            ("smith-wigglesworth", "subject"),
            ("william-j-seymour", "subject"),
            ("john-g-lake", "subject"),
            ("f-f-bosworth", "subject"),
            ("charles-s-price", "subject"),
        ],
    ),
    ("george-muller-of-bristol", [("george-muller", "subject")]),
    (
        "men-and-women-who-gave-everything-2",
        [
            ("william-carey", "subject"),
            ("david-livingstone", "subject"),
            ("catherine-booth", "subject"),
            ("dwight-l-moody", "subject"),
            ("pandita-ramabai", "subject"),
            ("c-t-studd", "subject"),
            ("john-stott", "subject"),
            ("helen-roseveare", "subject"),
            ("jim-elliot", "subject"),
            ("elisabeth-elliot", "subject"),
        ],
    ),
    (
        "men-of-prayer-2",
        [
            ("andrew-murray", "subject"),
            ("charles-h-spurgeon", "subject"),
            ("watchman-nee", "subject"),
            ("dwight-l-moody", "subject"),
            ("r-a-torrey", "subject"),
            ("e-m-bounds", "subject"),
            ("jonathan-edwards", "subject"),
            ("charles-finney", "subject"),
            ("rees-howells", "subject"),
            ("billy-graham", "subject"),
            ("bill-bright", "subject"),
            ("loren-cunningham", "subject"),
            ("derek-prince", "subject"),
            ("timothy-keller", "subject"),
        ],
    ),
    (
        "men-who-moved-heaven",
        [
            ("charles-h-spurgeon", "subject"),
            ("andrew-murray", "subject"),
            ("rees-howells", "subject"),
            ("hudson-taylor", "subject"),
            ("e-m-bounds", "subject"),
            ("george-muller", "subject"),
            ("john-hyde", "subject"),
            ("david-brainerd", "subject"),
            ("martin-luther", "subject"),
            ("john-wesley", "subject"),
        ],
    ),
    (
        "men-who-tended-the-flock-2",
        [
            ("john-chrysostom", "subject"),
            ("gregory-the-great", "subject"),
            ("george-herbert", "subject"),
            ("richard-baxter", "subject"),
            ("jonathan-edwards", "subject"),
            ("john-newton", "subject"),
            ("robert-murray-mcheyne", "subject"),
            ("a-w-tozer", "subject"),
            ("dietrich-bonhoeffer", "subject"),
            ("martyn-lloyd-jones", "subject"),
        ],
    ),
    (
        "tukutendereza",
        [
            ("simeon-nsibambi", "subject"),
            ("joe-church", "subject"),
            ("yosiya-kinuka", "subject"),
            ("blasio-kigozi", "subject"),
            ("william-nagenda", "subject"),
            ("erica-sabiti", "subject"),
            ("yona-kanamuzeyi", "subject"),
            ("festo-kivengere", "subject"),
            ("janani-luwum", "subject"),
            ("lawrence-barham", "subject"),
        ],
    ),
    (
        "women-who-moved-heaven-2",
        [
            ("monica-of-hippo", "subject"),
            ("teresa-of-avila", "subject"),
            ("susanna-wesley", "subject"),
            ("jeanne-guyon", "subject"),
            ("amy-carmichael", "subject"),
            ("corrie-ten-boom", "subject"),
            ("lottie-moon", "subject"),
            ("mary-slessor", "subject"),
            ("gladys-aylward", "subject"),
            ("evelyn-christenson", "subject"),
        ],
    ),
    # The house's single-subject series — Portraits of Courage (lives) and The
    # Key Teachings (companions to one teacher). Each is BY Ochorus Originals and
    # ABOUT one person, so its lone subject is who the author page files it
    # under ("Books about"); `tests_originals_series.py` keeps every volume here.
    ("c-s-lewis-a-life", [("c-s-lewis", "subject")]),
    ("c-s-lewis-a-life-teens", [("c-s-lewis", "subject")]),
    ("c-s-lewis-a-life-children", [("c-s-lewis", "subject")]),
    ("corrie-ten-boom-a-life", [("corrie-ten-boom", "subject")]),
    ("corrie-ten-boom-a-life-teens", [("corrie-ten-boom", "subject")]),
    ("corrie-ten-boom-a-life-children", [("corrie-ten-boom", "subject")]),
    ("elisabeth-elliot-a-life", [("elisabeth-elliot", "subject")]),
    ("elisabeth-elliot-a-life-teens", [("elisabeth-elliot", "subject")]),
    ("elisabeth-elliot-a-life-children", [("elisabeth-elliot", "subject")]),
    ("john-hyde-a-life", [("john-hyde", "subject")]),
    ("john-hyde-a-life-teens", [("john-hyde", "subject")]),
    ("john-hyde-a-life-children", [("john-hyde", "subject")]),
    ("key-teachings-of-a-b-simpson", [("a-b-simpson", "subject")]),
    ("key-teachings-of-a-w-tozer", [("a-w-tozer", "subject")]),
    ("key-teachings-of-amanda-berry-smith", [("amanda-berry-smith", "subject")]),
    ("key-teachings-of-andrew-murray", [("andrew-murray", "subject")]),
    ("key-teachings-of-athanasius-of-alexandria", [("athanasius-of-alexandria", "subject")]),
    ("key-teachings-of-augustine-of-hippo", [("augustine-of-hippo", "subject")]),
    ("key-teachings-of-c-s-lewis", [("c-s-lewis", "subject")]),
    ("key-teachings-of-catherine-booth", [("catherine-booth", "subject")]),
    ("key-teachings-of-charles-finney", [("charles-finney", "subject")]),
    ("key-teachings-of-charles-h-spurgeon", [("charles-h-spurgeon", "subject")]),
    ("key-teachings-of-corrie-ten-boom", [("corrie-ten-boom", "subject")]),
    ("key-teachings-of-elisabeth-elliot", [("elisabeth-elliot", "subject")]),
    ("key-teachings-of-derek-prince", [("derek-prince", "subject")]),
    ("key-teachings-of-dietrich-bonhoeffer", [("dietrich-bonhoeffer", "subject")]),
    ("key-teachings-of-dwight-l-moody", [("dwight-l-moody", "subject")]),
    ("key-teachings-of-e-m-bounds", [("e-m-bounds", "subject")]),
    ("key-teachings-of-frederick-brotherton-meyer", [("frederick-brotherton-meyer", "subject")]),
    ("key-teachings-of-g-k-chesterton", [("g-k-chesterton", "subject")]),
    ("key-teachings-of-gareth-evans", [("gareth-evans", "subject")]),
    ("key-teachings-of-george-macdonald", [("george-macdonald", "subject")]),
    ("key-teachings-of-george-whitefield", [("george-whitefield", "subject")]),
    ("key-teachings-of-hannah-whitall-smith", [("hannah-whitall-smith", "subject")]),
    ("key-teachings-of-hudson-taylor", [("hudson-taylor", "subject")]),
    ("key-teachings-of-ignatius-of-antioch", [("ignatius-of-antioch", "subject")]),
    ("key-teachings-of-jeanne-guyon", [("jeanne-guyon", "subject")]),
    ("key-teachings-of-john-bunyan", [("john-bunyan", "subject")]),
    ("key-teachings-of-john-calvin", [("john-calvin", "subject")]),
    ("key-teachings-of-john-owen", [("john-owen", "subject")]),
    ("key-teachings-of-john-wesley", [("john-wesley", "subject")]),
    ("key-teachings-of-jonathan-edwards", [("jonathan-edwards", "subject")]),
    ("key-teachings-of-julia-foote", [("julia-foote", "subject")]),
    ("key-teachings-of-martin-luther", [("martin-luther", "subject")]),
    ("key-teachings-of-martyn-lloyd-jones", [("martyn-lloyd-jones", "subject")]),
    ("key-teachings-of-r-a-torrey", [("r-a-torrey", "subject")]),
    ("key-teachings-of-richard-baxter", [("richard-baxter", "subject")]),
    ("key-teachings-of-watchman-nee", [("watchman-nee", "subject")]),
    ("mary-slessor-a-life", [("mary-slessor", "subject")]),
    ("mary-slessor-a-life-teens", [("mary-slessor", "subject")]),
    ("mary-slessor-a-life-children", [("mary-slessor", "subject")]),
    ("amy-carmichael-a-life", [("amy-carmichael", "subject")]),
    ("amy-carmichael-a-life-teens", [("amy-carmichael", "subject")]),
    ("amy-carmichael-a-life-children", [("amy-carmichael", "subject")]),
    ("david-livingstone-a-life", [("david-livingstone", "subject")]),
    ("david-livingstone-a-life-teens", [("david-livingstone", "subject")]),
    ("david-livingstone-a-life-children", [("david-livingstone", "subject")]),
    ("c-t-studd-a-life", [("c-t-studd", "subject")]),
    ("c-t-studd-a-life-teens", [("c-t-studd", "subject")]),
    ("c-t-studd-a-life-children", [("c-t-studd", "subject")]),
    ("pandita-ramabai-a-life", [("pandita-ramabai", "subject")]),
    ("pandita-ramabai-a-life-teens", [("pandita-ramabai", "subject")]),
    ("pandita-ramabai-a-life-children", [("pandita-ramabai", "subject")]),
    ("samuel-ajayi-crowther-a-life", [("samuel-ajayi-crowther", "subject")]),
    ("samuel-ajayi-crowther-a-life-teens", [("samuel-ajayi-crowther", "subject")]),
    ("samuel-ajayi-crowther-a-life-children", [("samuel-ajayi-crowther", "subject")]),
    ("watchman-nee-a-life", [("watchman-nee", "subject")]),
    ("watchman-nee-a-life-teens", [("watchman-nee", "subject")]),
]
