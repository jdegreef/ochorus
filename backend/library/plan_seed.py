"""Repo-owned seed data for the curated reading plans.

The plans ``manage.py seed_plans`` creates, in a module of its own for the same
reason ``topic_seed.py`` and ``language_seed.py`` are: the seed command pulls in
``django.core.management`` and ``library.models``, and this data has readers
that cannot afford that — chiefly the content digest, which must be able to see
that a plan changed.

That is not hypothetical. A plan's title and description are prerendered onto
``/plans/<slug>/``, and while this list lived inside the seed command nothing
rebuilt the reader when it changed: the pages kept the previous prose until some
unrelated commit happened to trigger a build. Exactly what
``content_sources.json``'s own note describes happening to plan and topic prose
once before.

Per-language prose lives in ``plan_translations`` (already a declared root);
this is the English definition and the structure.
"""

from __future__ import annotations

# (plan slug, source book slug, title, description[, (first, last) chapter order])
#
# A plan reads every chapter of its book unless the optional span narrows it —
# for a devotional whose Introduction and Conclusion bracket numbered days, so
# that plan day N is the chapter titled "Day N" rather than one off from it.
LAUNCH_PLANS = [
    (
        "humility-12-days",
        "humility-2",
        "Humility in 12 Days",
        "Andrew Murray's classic on the root of every virtue — one short chapter "
        "a day for twelve days.",
    ),
    (
        "the-inner-chamber-month",
        "the-inner-chamber",
        "A Month in the Inner Chamber",
        "Build a daily habit of prayer and the Word: thirty-six mornings with "
        "Andrew Murray, one chapter each day.",
    ),
    (
        "growing-in-wisdom-18-days",
        "growing-in-wisdom",
        "Growing in Wisdom in 18 Days",
        "James DeGreef's guide for students — one short reading a day for "
        "eighteen days. From discovering your purpose to building a vision for "
        "the future, each day pairs practical counsel with a Scripture, a "
        "reflection, and a prayer.",
    ),
    (
        "school-of-prayer-31-days",
        "school-of-prayer",
        "31 Days in the School of Prayer",
        "A month with Andrew Murray at the feet of the only Teacher. Each day "
        "opens one of Jesus' own words on prayer, from \u201cLord, teach us to "
        "pray\u201d to the promises of the last night, and ends in a prayer of "
        "its own. One lesson a day, about ten minutes, building toward "
        "intercession and a life of prayer.",
        (2, 32),  # Lesson 1 … Lesson 31, between the Preface and the Müller note
    ),
]


# Year-long devotionals read as plans (library/daily_books): day N is the
# book's Nth dated entry, so day 1 is the reading for 1 January whenever the
# reader begins, and the plan has as many days as the book has entries (365 or
# 366 — 364 in Thoughts for the Quiet Hour, which lacks two dates). Each day
# reads ONE entry of its month chapter (``PlanDay.entry_date``), on the book's
# day page rather than the whole month. The book page's own "Today's reading"
# still follows the calendar; this is the self-paced way through.
#   (plan slug, book slug, title, description)
_BEGIN = (
    "Begin on any day: day one is the reading for 1 January, and each day "
    "after takes the next."
)
DAILY_PLANS = [
    (
        "days-of-heaven-upon-earth-year",
        "days-of-heaven-upon-earth",
        "A Year with Days of Heaven upon Earth",
        "A. B. Simpson's year of daily devotions: a verse and a short meditation "
        f"on the fullness of Christ for every day. {_BEGIN} A minute or two a day.",
    ),
    (
        "morning-by-morning-year",
        "morning-by-morning",
        "A Year of Morning by Morning",
        "Charles Spurgeon's morning readings for the whole year: a text of "
        f"Scripture and a warm meditation to begin each day. {_BEGIN} Two "
        "minutes a day.",
    ),
    (
        "evening-by-evening-year",
        "evening-by-evening",
        "A Year of Evening by Evening",
        "Spurgeon's companion to Morning by Morning: a text and a meditation to "
        f"close each day of the year. {_BEGIN} Two minutes an evening.",
    ),
    (
        "our-daily-walk-year",
        "our-daily-walk",
        "A Year of Our Daily Walk",
        "F. B. Meyer's readings for every day of the year: a short, titled "
        "meditation and its Scripture on walking with God through ordinary "
        f"days. {_BEGIN} Two or three minutes a day.",
    ),
    (
        "thoughts-for-the-quiet-hour-year",
        "thoughts-for-the-quiet-hour",
        "A Year of Thoughts for the Quiet Hour",
        "D. L. Moody's gathering of short readings for the whole year: a verse "
        f"and a few lines from the preachers and writers he loved. {_BEGIN} "
        "A minute a day.",
    ),
    (
        "diary-of-an-old-soul-year",
        "diary-of-an-old-soul",
        "A Year with The Diary of an Old Soul",
        "George MacDonald's book of prayers in verse: one seven-line stanza for "
        f"each day of the year. {_BEGIN} A minute to read, and the day to "
        "carry it.",
    ),
    (
        "cheque-book-year",
        "cheque-book",
        "A Year with the Cheque Book of the Bank of Faith",
        "Charles Spurgeon's daily promises: one promise of God for each day of "
        f"the year, with a short word on taking it by faith. {_BEGIN} A minute "
        "or two a day.",
    ),
]


def article(slug: str) -> tuple:
    """A curated-plan item: one day reading this article."""
    return ("article", slug)


def chapters(book_slug: str, first: int, last: int) -> tuple:
    """A curated-plan item: this book's chapters ``first``..``last``, a day each."""
    return ("book", book_slug, first, last)


def reading(book_slug: str, first: int, last: int) -> tuple:
    """A curated-plan item: ONE day reading this book's chapters
    ``first``..``last`` together (``PlanDay.chapter_count``). A day never
    spans two books."""
    return ("reading", book_slug, first, last)


def readings(book_slug: str, per_day, first: int = 1) -> list[tuple]:
    """``reading`` items walking a book from chapter ``first`` on, a day per
    entry of ``per_day`` reading that many chapters (each at least one)."""
    items = []
    for n in per_day:
        if n < 1:
            raise ValueError(f"{book_slug}: a plan day reads at least one chapter, not {n}")
        items.append(reading(book_slug, first, first + n - 1))
        first += n
    return items


def plan_items(items) -> list[tuple]:
    """A curated plan's items in one shape: ``("article", slug)``,
    ``("book", slug, first, last)`` (a day per chapter), where a bare book slug
    (the whole book) has ``first``/``last`` of None, or
    ``("reading", slug, first, last)`` (one day for the run). The one place
    that reads the item forms."""
    return [("book", i, None, None) if isinstance(i, str) else i for i in items]


def plan_sources(items) -> tuple[list[str], list[str]]:
    """The (book slugs, article slugs) a curated plan's items need, in order.

    A plan exists in a language only where every one of them is published —
    the seed and the prose-coverage test both ask this, so it is said once.
    """
    sources: dict[str, list[str]] = {"book": [], "article": []}
    for kind, slug, *_ in plan_items(items):
        source = sources["article" if kind == "article" else "book"]
        if slug not in source:
            source.append(slug)
    return sources["book"], sources["article"]


# Bible in a Year: the Open Word Bible from Genesis to Revelation, all 1,189
# chapters in 365 days. Each entry is a book and the number of chapters each of
# its days reads (summing to the book's chapters, its introduction and
# conclusion left out), in canonical order. The runs were cut once to even the
# days' length by word count — about 2,150 words a day — without a day ever
# crossing from one book into the next, so the short letters are short days.
# A literal, not computed at seed time: day N is a public contract (readers'
# progress is keyed by it), so it must not move when a chapter's text does.
BIBLE_IN_A_YEAR = (
    ("genesis", (3, 4, 4, 5, 3, 4, 2, 2, 3, 2, 3, 2, 3, 2, 2, 3, 3)),
    ("exodus", (3, 3, 3, 3, 3, 3, 3, 3, 3, 2, 3, 3, 3, 2)),
    ("leviticus", (4, 2, 2, 3, 2, 2, 3, 3, 2, 2, 2)),
    ("numbers", (3, 2, 2, 3, 3, 2, 3, 3, 3, 3, 3, 2, 4)),
    ("deuteronomy", (2, 2, 3, 3, 3, 3, 4, 3, 4, 1, 3, 3)),
    ("joshua", (3, 3, 2, 2, 4, 4, 3, 3)),
    ("judges", (3, 3, 2, 2, 3, 3, 3, 2)),
    ("ruth", (4,)),
    ("1-samuel", (3, 3, 3, 3, 2, 2, 2, 3, 3, 3, 4)),
    ("2-samuel", (3, 4, 4, 2, 2, 3, 2, 2, 2)),
    ("1-kings", (2, 3, 2, 1, 2, 2, 2, 2, 2, 2, 2)),
    ("2-kings", (3, 2, 3, 2, 3, 2, 2, 2, 3, 3)),
    ("1-chronicles", (4, 2, 3, 3, 4, 4, 3, 4, 2)),
    ("2-chronicles", (4, 2, 3, 5, 4, 3, 3, 3, 2, 3, 2, 2)),
    ("ezra", (4, 3, 3)),
    ("nehemiah", (4, 3, 3, 3)),
    ("esther", (3, 4, 3)),
    ("job", (5, 5, 5, 6, 7, 4, 5, 5)),
    ("psalms", (10, 8, 8, 7, 5, 7, 8, 8, 7, 5, 5, 8, 5, 10, 4, 4, 9, 2, 10, 10, 10)),
    ("proverbs", (4, 5, 5, 5, 4, 4, 4)),
    ("ecclesiastes", (4, 4, 4)),
    ("song-of-songs", (8,)),
    ("isaiah", (4, 3, 3, 4, 6, 4, 4, 3, 4, 3, 3, 3, 4, 3, 5, 3, 4, 3)),
    ("jeremiah", (3, 2, 3, 3, 3, 3, 4, 2, 3, 3, 2, 2, 3, 3, 3, 3, 3, 2, 2)),
    ("lamentations", (2, 3)),
    ("ezekiel", (3, 4, 4, 3, 2, 3, 2, 2, 3, 3, 3, 3, 3, 2, 3, 2, 3)),
    ("daniel", (2, 2, 2, 3, 3)),
    ("hosea", (7, 7)),
    ("joel", (3,)),
    ("amos", (5, 4)),
    ("obadiah", (1,)),
    ("jonah", (4,)),
    ("micah", (7,)),
    ("nahum", (3,)),
    ("habakkuk", (3,)),
    ("zephaniah", (3,)),
    ("haggai", (2,)),
    ("zechariah", (6, 4, 4)),
    ("malachi", (4,)),
    ("gospel-of-matthew", (4, 3, 3, 2, 2, 3, 3, 2, 2, 2, 2)),
    ("gospel-of-mark", (3, 2, 2, 2, 2, 2, 1, 2)),
    ("gospel-of-luke", (2, 2, 2, 2, 1, 2, 2, 3, 2, 2, 2, 2)),
    ("gospel-of-john", (3, 2, 2, 2, 2, 2, 3, 2, 3)),
    ("acts-of-the-apostles", (3, 2, 2, 2, 3, 2, 2, 3, 2, 2, 3, 2)),
    ("romans", (3, 4, 2, 4, 3)),
    ("1-corinthians", (4, 4, 3, 3, 2)),
    ("2-corinthians", (4, 5, 4)),
    ("galatians", (3, 3)),
    ("ephesians", (3, 3)),
    ("philippians", (4,)),
    ("colossians", (4,)),
    ("1-thessalonians", (5,)),
    ("2-thessalonians", (3,)),
    ("1-timothy", (6,)),
    ("2-timothy", (4,)),
    ("titus", (3,)),
    ("philemon", (1,)),
    ("hebrews", (6, 4, 3)),
    ("james", (5,)),
    ("1-peter", (5,)),
    ("2-peter", (3,)),
    ("1-john", (5,)),
    ("2-john", (1,)),
    ("3-john", (1,)),
    ("jude", (1,)),
    ("revelation", (3, 5, 5, 5, 4)),
)

# The New Testament in 90 Days: the Open Word Bible from Matthew to
# Revelation, all 260 chapters, in the same shape as BIBLE_IN_A_YEAR (a book
# and the chapters each of its days reads, introduction and conclusion left
# out). Cut once by word count to even the days — about 2,200 words a day —
# without a day crossing from one book into the next. A literal for the same
# reason: day N is a public contract.
NEW_TESTAMENT_IN_90_DAYS = (
    ("gospel-of-matthew", (4, 3, 3, 2, 2, 3, 3, 2, 2, 2, 2)),
    ("gospel-of-mark", (3, 2, 2, 2, 2, 2, 1, 2)),
    ("gospel-of-luke", (2, 2, 2, 2, 2, 2, 3, 3, 2, 2, 2)),
    ("gospel-of-john", (3, 2, 2, 2, 2, 2, 3, 2, 3)),
    ("acts-of-the-apostles", (3, 3, 2, 2, 3, 3, 3, 2, 2, 3, 2)),
    ("romans", (3, 4, 2, 4, 3)),
    ("1-corinthians", (4, 4, 3, 3, 2)),
    ("2-corinthians", (4, 5, 4)),
    ("galatians", (3, 3)),
    ("ephesians", (3, 3)),
    ("philippians", (4,)),
    ("colossians", (4,)),
    ("1-thessalonians", (5,)),
    ("2-thessalonians", (3,)),
    ("1-timothy", (6,)),
    ("2-timothy", (4,)),
    ("titus", (3,)),
    ("philemon", (1,)),
    ("hebrews", (6, 4, 3)),
    ("james", (5,)),
    ("1-peter", (5,)),
    ("2-peter", (3,)),
    ("1-john", (5,)),
    ("2-john", (1,)),
    ("3-john", (1,)),
    ("jude", (1,)),
    ("revelation", (3, 5, 5, 5, 4)),
)

# The New Testament in a Year, with the Gospels woven through: the Open Word
# Bible's 27 books in an order first asked for by Canvas Church Oak Bay
# (2026-12-01) — each Gospel opens a stretch of the year and the letters
# follow it — one chapter a day, all 260, so five days a week fill 52 weeks
# (a church reads it on weekdays together, `?together=<monday>&days=weekdays`,
# and the /new-testament-in-a-year page is that link). A book and its chapter count; a
# literal for the same reason as the two above: day N is a public contract.
NEW_TESTAMENT_GOSPELS_WOVEN = (
    ("gospel-of-matthew", 28),
    ("acts-of-the-apostles", 28),
    ("romans", 16),
    ("1-corinthians", 16),
    ("2-corinthians", 13),
    ("gospel-of-mark", 16),
    ("galatians", 6),
    ("ephesians", 6),
    ("philippians", 4),
    ("colossians", 4),
    ("gospel-of-luke", 24),
    ("1-thessalonians", 5),
    ("2-thessalonians", 3),
    ("1-timothy", 6),
    ("2-timothy", 4),
    ("titus", 3),
    ("philemon", 1),
    ("gospel-of-john", 21),
    ("hebrews", 13),
    ("james", 5),
    ("1-peter", 5),
    ("2-peter", 3),
    ("1-john", 5),
    ("2-john", 1),
    ("3-john", 1),
    ("jude", 1),
    ("revelation", 22),
)

# A verse to carry through each week of a plan: one from that week's own
# readings, in reading order, as ``(book slug, English reference)``. The plan
# page quotes it at the head of the week (``PlanDetailSerializer.get_verses``),
# in the plan's language, from the bundled Open Word Bible. For the New
# Testament year that is 52: one for each week of five chapters
# (``tests_topics_plans`` checks each falls in its own week and resolves).
PLAN_WEEK_VERSES = {
    "new-testament-gospels-woven": (
        ("gospel-of-matthew", "Matthew 5:16"),
        ("gospel-of-matthew", "Matthew 6:33"),
        ("gospel-of-matthew", "Matthew 11:28"),
        ("gospel-of-matthew", "Matthew 16:24"),
        ("gospel-of-matthew", "Matthew 22:37"),
        ("gospel-of-matthew", "Matthew 28:19"),
        ("acts-of-the-apostles", "Acts 4:12"),
        ("acts-of-the-apostles", "Acts 10:43"),
        ("acts-of-the-apostles", "Acts 16:31"),
        ("acts-of-the-apostles", "Acts 20:24"),
        ("acts-of-the-apostles", "Acts 26:18"),
        ("romans", "Romans 1:16"),
        ("romans", "Romans 8:28"),
        ("romans", "Romans 12:2"),
        ("1-corinthians", "1 Corinthians 1:18"),
        ("1-corinthians", "1 Corinthians 6:19"),
        ("1-corinthians", "1 Corinthians 13:13"),
        ("1-corinthians", "1 Corinthians 15:58"),
        ("2-corinthians", "2 Corinthians 5:17"),
        ("2-corinthians", "2 Corinthians 12:9"),
        ("gospel-of-mark", "Mark 1:15"),
        ("gospel-of-mark", "Mark 8:34"),
        ("gospel-of-mark", "Mark 10:45"),
        ("galatians", "Galatians 2:20"),
        ("ephesians", "Ephesians 2:8"),
        ("philippians", "Philippians 1:6"),
        ("philippians", "Philippians 4:6"),
        ("gospel-of-luke", "Luke 2:11"),
        ("gospel-of-luke", "Luke 6:31"),
        ("gospel-of-luke", "Luke 11:9"),
        ("gospel-of-luke", "Luke 15:7"),
        ("gospel-of-luke", "Luke 19:10"),
        ("gospel-of-luke", "Luke 24:6"),
        ("1-thessalonians", "1 Thessalonians 5:16"),
        ("1-timothy", "1 Timothy 6:6"),
        ("2-timothy", "2 Timothy 3:16"),
        ("gospel-of-john", "John 1:14"),
        ("gospel-of-john", "John 3:16"),
        ("gospel-of-john", "John 11:25"),
        ("gospel-of-john", "John 15:5"),
        ("gospel-of-john", "John 20:31"),
        ("hebrews", "Hebrews 4:16"),
        ("hebrews", "Hebrews 11:1"),
        ("james", "James 1:22"),
        ("1-peter", "1 Peter 1:3"),
        ("1-peter", "1 Peter 5:7"),
        ("1-john", "1 John 4:19"),
        ("revelation", "Revelation 1:8"),
        ("revelation", "Revelation 3:20"),
        ("revelation", "Revelation 12:11"),
        ("revelation", "Revelation 14:13"),
        ("revelation", "Revelation 21:4"),
    ),
}

# Curated plans that walk through SEVERAL works in order. An item is a book
# slug (the whole book, chapter by chapter), ``chapters(slug, first, last)``
# (a span of one book) or ``article(slug)`` (one day reading that article).
# Days are numbered sequentially across the items. A plan is created only in a
# language where EVERY source book and article is present and published (so a
# partially-translated set is skipped, not shipped half-empty).
#   (plan slug, title, description, [ordered items])
CURATED_PLANS = [
    (
        "school-of-prayer",
        "Foundations in Prayer",
        "Four weeks laying the foundations of prayer with three guides: Andrew "
        "Murray on how the Lord himself teaches us to pray, D. L. Moody on "
        "prevailing prayer, and Hannah Buyinza on prayer as the daily pulse of "
        "the Christian life.",
        [
            # Lessons 1-4 of With Christ in the School of Prayer (chapter 1 is
            # the Preface). Until 2026-11 these four days read
            # `lord-teach-us-to-pray-2`, a retired paraphrase of the same
            # lessons (corrections.RETIRED_BOOKS); migration 0210 moved the
            # live days, keeping their numbers.
            chapters("school-of-prayer", 2, 5),
            "prevailing-prayer",
            "prayer-the-pulse-of-life",
        ],
    ),
    (
        "deeper-life-in-christ",
        "The Deeper Life: Christ in You",
        "Not more effort, but a Person: the secret of the deeper life is Christ "
        "himself living within. Andrew Murray opens with the wonder of Jesus "
        "himself, then unfolds the indwelling life, and Hudson Taylor closes in "
        "the rest of union and communion with the Beloved.",
        [
            "jesus-himself-2",
            "the-masters-indwelling",
            "union-and-communion",
        ],
    ),
    (
        "grace-for-every-sinner",
        "The Way to God: Grace for Every Sinner",
        "A month on the oldest good news there is. Richard Baxter's tender call "
        "to the unconverted, D. L. Moody on the way to God, and Charles "
        "Spurgeon's All of Grace — the plainest of guides to how a sinner is "
        "saved, and how to know it.",
        [
            "a-call-to-the-unconverted",
            "the-way-to-god",
            "all-of-grace",
        ],
    ),
    (
        "faith-in-the-fire",
        "The God of All Comfort: Faith in the Fire",
        "For the days that are hard to pray through. Hannah Whitall Smith on the "
        "God of all comfort, and Gareth Evans on trusting the One who holds our "
        "tomorrows — a five-week walk into settled peace when life is uncertain.",
        [
            "the-god-of-all-comfort",
            "he-holds-my-tomorrows",
        ],
    ),
    (
        "power-from-on-high",
        "Power from on High: The Holy Spirit",
        "Four weeks with R. A. Torrey on the Spirit-filled life: first the "
        "baptism with the Holy Spirit and the power it brings for service, then "
        "the fuller study of the Person and work of the Spirit who indwells "
        "every believer.",
        [
            "baptism-with-the-holy-spirit",
            "the-person-and-work-of-the-holy-spirit",
        ],
    ),
    (
        "everything-for-christ",
        "Everything for Christ: A Life Poured Out",
        "What does whole-hearted surrender cost, and what does it yield? David "
        "Brainerd's searching missionary diary, followed by the stories of men "
        "and women who gave everything for the sake of the gospel — a call to "
        "consecration told through lives that answered it.",
        [
            "life-and-diary-of-david-brainerd",
            "men-and-women-who-gave-everything-2",
        ],
    ),
    (
        "praying-men",
        "Praying Men: A School of Prayer with E. M. Bounds",
        "Seven weeks in the furnace of intercession with the great apostle of "
        "prayer. E. M. Bounds begins with the preacher's own need of power, then "
        "unfolds the purpose that makes prayer prevail, and the necessity that "
        "makes it the whole business of the Christian life.",
        [
            "power-through-prayer",
            "purpose-in-prayer",
            "necessity-of-prayer",
        ],
    ),
    (
        "the-puritan-heart",
        "The Puritan Heart",
        "Eight weeks with three masters of the inner life. Richard Sibbes binds "
        "up the bruised reed, John Owen wages war on the sin that still dwells "
        "within, and Thomas Watson rests the whole struggle on the promise that "
        "all things work together for good.",
        [
            "the-bruised-reed",
            "mortification-of-sin",
            "all-things-for-good",
        ],
    ),
    (
        "christ-our-healer",
        "Christ Our Healer",
        "Six weeks on Christ as Saviour, Sanctifier, Healer, and Coming King. "
        "A. B. Simpson lays out the fourfold gospel and its ministry of healing, "
        "and Andrew Murray closes with a month of meditations on the Lord who "
        "still heals the body as a pledge of the life to come.",
        [
            "the-fourfold-gospel",
            "the-gospel-of-healing",
            "divine-healing",
        ],
    ),
    (
        "pursuit-of-holiness",
        "The Pursuit of Holiness",
        "Nine weeks on being wholly the Lord's. Andrew Murray traces our "
        "holiness to our union with the Holy One, William Law calls us to a life "
        "devout in every ordinary hour, and John Wesley sets out plainly what "
        "Christian perfection is — and is not.",
        [
            "holy-in-christ",
            "a-serious-call",
            "plain-account-christian-perfection",
        ],
    ),
    (
        "send-the-fire",
        "Send the Fire: Praying for Revival",
        "How revival comes, and how to pray it down. Charles Finney's lectures "
        "on the conditions of revival, R. A. Torrey on the baptism with the Holy "
        "Spirit that empowers it, and the sermons through which God shook New "
        "England under Jonathan Edwards.",
        [
            "revival-lectures",
            "baptism-with-the-holy-spirit",
            "selected-sermons-edwards",
        ],
    ),
    (
        "the-pilgrims-way",
        "The Pilgrim's Way",
        "The road home, in three classics. Charles Spurgeon meets the seeker at "
        "the wicket gate, John Bunyan's immortal allegory follows the pilgrim "
        "the whole way to the Celestial City, and Bunyan's own testimony shows "
        "the grace that abounded to the chief of sinners.",
        [
            "around-the-wicket-gate",
            "pilgrims-progress",
            "grace-abounding",
        ],
    ),
    (
        "waiting-on-god-trust",
        "Waiting on God: A Life of Trust",
        "Ten weeks in the school of trust. Andrew Murray teaches the daily "
        "discipline of waiting on God, F. B. Meyer opens the secret of being "
        "guided by him, and George Müller's astonishing life of faith shows what "
        "such trust receives.",
        [
            "waiting-on-god",
            "the-secret-of-guidance",
            "the-life-of-trust",
        ],
    ),
    (
        "women-of-faith",
        "Women of Faith",
        "A longer journey with three remarkable women. Hannah Whitall Smith "
        "opens the secret of a happy life, and the autobiographies of Amanda "
        "Berry Smith and Julia A. J. Foote — two Black women who preached the "
        "gospel across the nineteenth-century world — show that secret lived out "
        "at great cost.",
        [
            "the-christians-secret-of-a-happy-life-4",
            "amanda-smith-autobiography",
            "a-brand-plucked-from-the-fire",
        ],
    ),
    (
        "voices-of-the-early-church",
        "Voices of the Early Church",
        "The first Christian centuries in their own words. Clement of Rome "
        "writes from the church at Rome while the apostles' own generation "
        "still lived, Ignatius of Antioch sends his letters on the road to "
        "martyrdom, and Athanasius of Alexandria sets out the heart of the "
        "faith — why God himself became man — in On the Incarnation. Short "
        "daily readings over about four months.",
        [
            "first-epistle-of-clement",
            "epistles-of-ignatius",
            "on-the-incarnation",
        ],
    ),
    (
        "new-to-the-faith",
        "New to the Faith",
        "Five and a half weeks for anyone just beginning with Christ. Charles "
        "Spurgeon meets you at the wicket gate with the plainest help there is "
        "for trusting Jesus; then R. A. Torrey, writing for new believers, shows "
        "how to begin right — assurance, the Holy Spirit, the church, the Bible, "
        "prayer and witness. Short articles along the way answer the questions "
        "every new Christian asks: what the gospel is, why Jesus died, what "
        "baptism and the Lord\u2019s Supper mean, and how to keep growing.",
        [
            article("what-is-the-gospel"),
            chapters("around-the-wicket-gate", 1, 2),  # Awakening; Jesus only
            article("why-did-jesus-die"),
            chapters("around-the-wicket-gate", 3, 4),  # faith in Him; faith very simple
            article("what-is-grace"),
            chapters("around-the-wicket-gate", 5, 8),  # fears, difficulties, hindrances
            article("what-is-repentance"),
            chapters("around-the-wicket-gate", 9, 11),  # … to those who have believed
            chapters("how-to-succeed-in-the-christian-life", 1, 2),  # confessing Christ
            article("what-is-baptism"),
            chapters("how-to-succeed-in-the-christian-life", 3, 4),  # assurance; the Spirit
            article("who-is-the-holy-spirit"),
            chapters("how-to-succeed-in-the-christian-life", 5, 6),  # church membership
            article("what-is-the-church"),
            article("what-is-the-lords-supper"),
            article("how-to-read-the-bible-for-beginners"),
            chapters("how-to-succeed-in-the-christian-life", 7, 9),  # Bible study; prayer
            article("the-morning-watch"),
            chapters("how-to-succeed-in-the-christian-life", 10, 10),  # working for Christ
            article("how-to-share-your-faith"),
            chapters("how-to-succeed-in-the-christian-life", 11, 13),  # missions … amusements
            article("how-to-overcome-sin-and-temptation"),
            chapters("how-to-succeed-in-the-christian-life", 14, 15),  # persecution; guidance
            article("how-to-grow-in-your-faith"),
        ],
    ),
    (
        "faithful-with-little",
        "Faithful With Little: Money and the Heart",
        "Three weeks with what the whole Bible says about money, one short "
        "chapter a day. God owns it all; the heart behind the wallet; honest "
        "work, planning and debt; giving like God; and treasure that lasts, "
        "with John Wesley, George Müller, Charles Spurgeon and A. W. Tozer "
        "along the way. Each day ends with one thing to practise, and the "
        "book's thirty key verses make a companion month of reading.",
        [
            chapters("faithful-with-little", 1, 22),  # Introduction … Conclusion; not the appendices
        ],
    ),
    (
        # The /advent/ hub's plan (frontend #lib/advent.ts names its four weeks,
        # so keep the days in sevens: waiting, the prophets, the incarnation,
        # the story). Four weeks, the longest Advent can be: begun on Advent
        # Sunday, the last days fall in Christmastide, where the Presentation
        # belongs anyway.
        "advent-with-the-classics",
        "Advent with the Classics",
        "Four weeks for Advent, one reading a day. Andrew Murray teaches the "
        "waiting heart to look for the coming of the Lord; Justin Martyr shows "
        "how the prophets foretold the manner and the place of His birth, and the "
        "forerunner who would go before Him; Athanasius, Gregory of Nyssa and "
        "Sadhu Sundar Singh ask why God became man; and Jesse Lyman Hurlbut "
        "tells the Christmas story, from the angel at the golden altar to Simeon "
        "in the temple, with George Whitefield’s sermon on the true way of "
        "keeping Christmas. About five minutes a day.",
        [
            # Week 1 — waiting for the Lord
            chapters("waiting-on-god", 30, 30),  # For the Coming of His Son
            chapters("waiting-on-god", 28, 28),  # In Holy Expectancy
            chapters("waiting-on-god", 12, 13),  # In Humble Fear and Hope; Patiently
            chapters("waiting-on-god", 27, 27),  # Quietly
            chapters("waiting-on-god", 19, 19),  # In Times of Darkness
            chapters("waiting-on-god", 18, 18),  # For His Light in the Heart
            # Week 2 — promised by the prophets
            chapters("the-first-apology", 31, 35),  # the prophets; Moses; manner, place
            chapters("dialogue-with-trypho", 49, 49),  # Elijah, the forerunner
            chapters("dialogue-with-trypho", 32, 32),  # two advents
            # Week 3 — the Word made flesh
            chapters("on-the-incarnation", 8, 9),  # the Word visits the earth
            chapters("on-the-incarnation", 14, 14),  # the portrait restored
            chapters("the-great-catechism", 16, 16),  # the love of God for man
            chapters("the-great-catechism", 29, 30),  # no shame in birth; why so late
            chapters("reality-and-religion", 4, 4),  # The Incarnation
            # Week 4 — the Christmas story
            chapters("hurlbuts-life-of-christ", 4, 8),  # Zechariah … the manger
            chapters("selected-sermons-whitefield", 16, 16),  # keeping Christmas
            chapters("hurlbuts-life-of-christ", 9, 9),  # Simeon and Anna
        ],
    ),
    (
        "first-steps-for-teens",
        "Starting Out: Faith for Teens",
        "A first walk with Jesus, for teenage readers. Charles Spurgeon meets "
        "you at the gate with the plainest of help for anyone finding their way "
        "to Christ; then the true stories of men and women who gave him "
        "everything show what that life becomes — two short books over about "
        "three weeks.",
        [
            "around-the-wicket-gate",
            "men-and-women-who-gave-everything-2",
        ],
    ),
    # Whole-series plans: a series read end to end, one chapter a day, its
    # volumes in their order (a collection in the order its writers lived).
    (
        "brave-for-god-24-true-stories",
        "Brave for God: 24 True Stories",
        "Three and a half weeks of true stories for young readers, one each day: "
        "all four books of Brave for God, twenty-four ordinary people from every "
        "part of the world who trusted God and were made brave.",
        [
            "brave-for-god",
            "brave-for-god-2",
            "brave-for-god-3",
            "brave-for-god-4",
        ],
    ),
    (
        # Was "the-key-teachings-four-teachers" until migration 0172 reshaped its books
        # and moved the plan (a new slug fences stale devices' old day numbers).
        "key-teachings-four-teachers",
        "The Key Teachings: Four Teachers",
        "Twelve weeks with four teachers, one short chapter a day, each ending in "
        "questions and a prayer: Richard Baxter on the saints' everlasting rest, "
        "Jonathan Edwards on the beauty of God and true religion, A. B. Simpson "
        "on Christ our Saviour, Sanctifier, Healer and Coming King, and Watchman "
        "Nee on the normal Christian life.",
        [
            "key-teachings-of-richard-baxter",
            "key-teachings-of-jonathan-edwards",
            "key-teachings-of-a-b-simpson",
            "key-teachings-of-watchman-nee",
        ],
    ),
    (
        "rooted-three-months-books-1-3",
        "Rooted: Three Months with God — Books 1–3",
        "Three months with God for readers aged 9 to 12: the first three books "
        "of Rooted — Planted, Following Jesus and Growing Fruit — one short "
        "devotion a day on who God is and the good news of Jesus, walking with "
        "Him from the manger to the empty tomb, and growing the fruit of the "
        "Spirit.",
        [
            "rooted-1",
            "rooted-2",
            "rooted-3",
        ],
    ),
    (
        "rooted-three-months-books-4-6",
        "Rooted: Three Months with God — Books 4–6",
        "Three more months with God for readers aged 9 to 12: the last three "
        "books of Rooted — Strong in the Storm, Branching Out and Bearing Fruit "
        "— one short devotion a day on standing firm when life is hard, loving "
        "the people around you, and God's purpose for your life.",
        [
            "rooted-4",
            "rooted-5",
            "rooted-6",
        ],
    ),
    (
        "daughters-of-the-king-three-months",
        "Daughters of the King: Three Months with God",
        "Three months with God for girls aged 9 to 12: all three books of "
        "Daughters of the King — Beloved, Brave and Growing Up — one short "
        "devotion a day on who you are in Christ, courage to speak and serve, "
        "and growing up with wisdom.",
        [
            "daughters-of-the-king-1",
            "daughters-of-the-king-2",
            "daughters-of-the-king-3",
        ],
    ),
    (
        "sons-of-the-king-three-months",
        "Sons of the King: Three Months with God",
        "Three months with God for boys aged 9 to 12: all three books of Sons "
        "of the King — Strong, Faithful and Growing Up — one short devotion a "
        "day on who you are in Christ, being someone who can be trusted, and "
        "growing up with wisdom.",
        [
            "sons-of-the-king-1",
            "sons-of-the-king-2",
            "sons-of-the-king-3",
        ],
    ),
    (
        "anchored-two-months",
        "Anchored: Two Months with God for Teens",
        "Two months with God for readers aged 13 to 17: both books of Anchored "
        "— Is It True? Who Am I? and Real Life — one devotion a day on the "
        "honest questions of faith, who you are in Christ, and following Jesus "
        "through worry, screens, friendships, home and grief. Each day ends with "
        "a pointer to one chapter of a classic.",
        [
            "anchored-1",
            "anchored-2",
        ],
    ),
    (
        "they-were-young-two-weeks",
        "They Were Young: Two Weeks of True Stories",
        "Two weeks of true stories for readers aged 13 to 17: both books of They "
        "Were Young — Called and Tested — one life a day, from Spurgeon in a "
        "snowstorm and Richard Allen in Delaware to Patrick, Perpetua and the "
        "Uganda Martyrs, each ending with questions to think through.",
        [
            "they-were-young-1",
            "they-were-young-2",
        ],
    ),
    # Family devotions: the young-reader editions read aloud, one short chapter
    # a night — each carries its own verse and prayer, and ends with three
    # questions to talk about (`Chapter.study_questions`), so a night's reading
    # is a whole five-minute devotion.
    (
        "family-devotions-pilgrims-journey",
        "Family Devotions: The Pilgrim’s Journey",
        "Five-minute family devotions for children and the grown-ups who read "
        "with them, about three and a half weeks of nights. Read one short "
        "chapter aloud: first Bunyan’s pilgrim on the road to the Celestial "
        "City, then Spurgeon’s pictures from the farm. Each ends with a prayer "
        "and three questions to talk about together.",
        [
            "pilgrims-progress-children",
            "talks-to-the-farmer-children",
        ],
    ),
    (
        "family-devotions-heroes-who-trusted-god",
        "Family Devotions: Heroes Who Trusted God",
        "Five weeks of five-minute family devotions: true stories of three "
        "people who trusted God for everything, read aloud one short chapter a "
        "night — George Müller and his orphans, Hudson Taylor on his way to "
        "China, and Amanda Smith, born into slavery, who prayed for a pair of "
        "shoes. Each ends with a prayer and three questions to talk about "
        "together.",
        [
            "the-life-of-trust-children",
            "a-retrospect-children",
            "amanda-smith-autobiography-children",
        ],
    ),
    (
        "family-devotions-brave-and-faithful",
        "Family Devotions: Brave and Faithful",
        "Five weeks of five-minute family devotions: the true stories of three "
        "brave women, read aloud one short chapter a night — Mary Slessor, the "
        "Scottish mill girl who rescued twin babies in Nigeria; Pandita Ramabai, "
        "who built a home for India’s widows and girls; and Corrie ten Boom, "
        "who hid Jewish neighbours in the war and learned to forgive. Each ends "
        "with a prayer and three questions to talk about together.",
        [
            "mary-slessor-a-life-children",
            "pandita-ramabai-a-life-children",
            "corrie-ten-boom-a-life-children",
        ],
    ),
    (
        "family-devotions-talking-with-god",
        "Family Devotions: Talking with God All Day",
        "Twelve nights of five-minute family devotions with Brother Lawrence, "
        "the clumsy kitchen helper who learned to talk with God among the pots "
        "and pans. Read one short chapter aloud: how a bare winter tree turned "
        "him to God, how he did every job for God’s love, and what he did when "
        "he got things wrong. Each ends with a prayer and three questions to "
        "talk about together.",
        [
            "the-practice-of-the-presence-of-god-children",
        ],
    ),
    (
        "family-devotions-boy-from-osogun",
        "Family Devotions: The Boy from Osogun",
        "Twelve nights of five-minute family devotions with Samuel Ajayi "
        "Crowther, the Yoruba boy sold as a slave who grew up to give his "
        "people the Bible in their own language. Read one short chapter aloud: "
        "the slave ship stopped at sea, the day he found his mother again, the "
        "Lord’s Prayer in Yoruba for the Queen, and the kind slaves who fed "
        "him when he was a prisoner. Each ends with a prayer and three "
        "questions to talk about together.",
        [
            "samuel-ajayi-crowther-a-life-children",
        ],
    ),
    # Advent, 1–25 December: eighteen Old Testament promise stories from Tell Me
    # the Story Books 1–3, then Book 4's Christmas stories, so that day 24 is the
    # birth in Bethlehem and day 25 the shepherds.
    (
        "tell-me-the-christmas-story",
        "Tell Me the Christmas Story: An Advent Plan",
        "An Advent calendar of Bible stories for children and the grown-ups who "
        "read with them: one five-minute story a night from 1 to 25 December. "
        "It begins with the promises God made, to Eve, to Abraham, to Moses, to "
        "David and through Isaiah, and follows them all the way to the angel's "
        "visit, Mary's yes, the birth in Bethlehem on Christmas Eve and the "
        "shepherds on Christmas Day. Start on 1 December. Each story ends with "
        "a prayer and three questions to talk about together.",
        [
            chapters("tell-me-the-story-1", 2, 2),  # God Makes Everything
            chapters("tell-me-the-story-1", 4, 4),  # The Snake's Trick (Genesis 3:15)
            chapters("tell-me-the-story-1", 7, 7),  # The Rainbow Promise
            chapters("tell-me-the-story-1", 9, 11),  # Abram Sets Out … Sarah Laughs
            chapters("tell-me-the-story-1", 13, 13),  # God Will Provide
            chapters("tell-me-the-story-1", 16, 16),  # A Stairway to Heaven
            chapters("tell-me-the-story-1", 22, 22),  # "I Am Joseph!"
            chapters("tell-me-the-story-2", 3, 3),  # The Bush That Didn't Burn Up
            chapters("tell-me-the-story-2", 5, 5),  # The Night of the Passover
            chapters("tell-me-the-story-2", 7, 7),  # Bread from Heaven
            chapters("tell-me-the-story-2", 11, 11),  # A Tent for God
            chapters("tell-me-the-story-2", 13, 13),  # The Snake on the Pole
            chapters("tell-me-the-story-2", 15, 15),  # Rahab and the Red Cord
            chapters("tell-me-the-story-2", 22, 22),  # Boaz the Redeemer
            chapters("tell-me-the-story-3", 4, 4),  # The Shepherd Boy Chosen
            chapters("tell-me-the-story-3", 19, 19),  # The Promise of a Child
            chapters("tell-me-the-story-4", 2, 8),  # Zechariah … Born in Bethlehem, the shepherds
        ],
    ),
    # Lent into Easter: 29 nights from the Sunday three weeks before Easter (7 March
    # in 2027). Holy Week cannot run one story a weekday (Thursday night to Friday
    # holds six), so only the three days that matter most are anchored: night 20 is
    # Good Friday ("It Is Finished"), 21 Holy Saturday ("Laid in the Tomb"), 22
    # Easter Sunday ("He Is Risen!"); then a week of Easter stories to the ascension.
    (
        "tell-me-the-easter-story",
        "Tell Me the Easter Story: A Plan for Easter",
        "Twenty-nine nights of Bible stories for children and the grown-ups who "
        "read with them, one five-minute story a night. It begins with the "
        "promises that point to the cross: the lamb God provides, the Passover, "
        "the snake on the pole, Jonah's three days and the Good Shepherd. Then it "
        "walks with Jesus to Jerusalem, through the Last Supper, the garden and "
        "the cross, to the empty tomb, and on through Easter week to the "
        "ascension. Start on the Sunday three weeks before Easter, and Good "
        "Friday, Holy Saturday and Easter Sunday fall on their own stories. Each "
        "story ends with a prayer and three questions to talk about together.",
        [
            chapters("tell-me-the-story-1", 4, 4),  # The Snake's Trick (Genesis 3:15)
            chapters("tell-me-the-story-1", 13, 13),  # God Will Provide
            chapters("tell-me-the-story-2", 5, 5),  # The Night of the Passover
            chapters("tell-me-the-story-2", 13, 13),  # The Snake on the Pole
            chapters("tell-me-the-story-3", 17, 17),  # Jonah Runs Away (three days, Matthew 12:40)
            chapters("tell-me-the-story-3", 19, 19),  # The Promise of a Child (Isaiah 53)
            chapters("tell-me-the-story-9", 2, 2),  # The Shepherd's Song (John 10:11)
            chapters("tell-me-the-story-6", 2, 2),  # The Shining Mountain
            chapters("tell-me-the-story-5", 22, 22),  # Lazarus, Come Out!
            chapters("tell-me-the-story-6", 3, 5),  # Mary's Gift, the King on a Donkey, the temple
            chapters("tell-me-the-story-6", 7, 23),  # foot-washing … Good Friday (14), Easter (16) … ascension
        ],
    ),
    # The Open Word Bible's books, a chapter a day. Chapter 1 of each edition is
    # its introduction and the last its conclusion, so the spans start at 2.
    (
        "john-in-21-days",
        "The Gospel of John in 21 Days",
        "Three weeks with the fourth Gospel in the Open Word Bible, a chapter a "
        "day: the Word made flesh, seven signs, the “I am” sayings, the long "
        "farewell in the upper room, the cross as the hour of glory, and "
        "breakfast by the lake.",
        [chapters("gospel-of-john", 2, 22)],
    ),
    # The same 21 days through the book of the same name, which already sets
    # each passage of the Open Word Bible beside its commentators, so no day
    # pairs it with gospel-of-john. A chapter is a whole chapter of John
    # (1,300–3,100 words, median ~2,250). The Introduction (order 1) and "The
    # Voices and Their Books" (23) are left out, as with the Bible plans, so day
    # N reads John N. (Until 2026-12-31 these days read A Catena on John.)
    (
        "john-with-the-great-commentators",
        "John with the Great Commentators",
        "Three weeks in the Gospel of John, a chapter a day, with the teachers of "
        "sixteen centuries. Each passage opens with a few plain words, then gives "
        "the Gospel in the Open Word Bible, then a handful of short comments from "
        "Augustine, Chrysostom, Calvin, Matthew Henry, Wesley, J. C. Ryle, "
        "Maclaren and others, from “The Word became flesh” to breakfast by the "
        "lake. Every day ends with a question and a prayer. About ten minutes a "
        "day.",
        [chapters("john-with-the-great-commentators", 2, 22)],
    ),
    # Its Romans sibling, built the same way: day N reads Romans N (1,500–3,300
    # words). "romans-with-luther" stays beside it as the one-voice walk.
    (
        "romans-with-the-great-commentators",
        "Romans with the Great Commentators",
        "Sixteen days in Paul’s letter to the Romans, a chapter a day, with the "
        "teachers of sixteen centuries. Each passage opens with a few plain words, "
        "then gives the letter in the Open Word Bible, then a handful of short "
        "comments from Chrysostom, Augustine, Luther, Calvin, Matthew Henry’s "
        "Commentary, Wesley, Hodge, Spurgeon and others, from “I am not ashamed "
        "of the gospel” to Paul’s last greetings. Where they differ, the day says "
        "so fairly. Every day ends with a question and a prayer. About ten minutes "
        "a day.",
        [chapters("romans-with-the-great-commentators", 2, 17)],
    ),
    (
        "psalms-in-150-days",
        "The Psalms in 150 Days",
        "A psalm a day for five months in the Open Word Bible, set line by line: "
        "the Bible’s own prayer book of praise and lament, trust and thanks, from "
        "“How blessed is the one” to “Let every creature that breathes praise "
        "the LORD!”",
        [chapters("psalms", 2, 151)],
    ),
    (
        "proverbs-in-a-month",
        "Proverbs in a Month",
        "A chapter of Proverbs for every day of the month in the Open Word Bible: "
        "thirty-one chapters of wisdom for ordinary life, from the fear of the "
        "LORD as the beginning of knowledge to the woman of strength.",
        [chapters("proverbs", 2, 32)],
    ),
    # The seasons in Scripture (Open Word Bible, chapter order N+1 is chapter
    # N). Advent: 25 days, 1 December to Christmas Day — the promises, then the
    # birth on day 24 (Christmas Eve). The /advent/ hub offers it beside
    # advent-with-the-classics (#lib/advent ADVENT_SCRIPTURE_PLAN).
    (
        "advent-in-scripture",
        "Advent in Scripture",
        "Twenty-five days from 1 December to Christmas Day, one chapter a day "
        "in the Open Word Bible. The promises come first: the serpent crushed, "
        "the blessing to Abraham, the star out of Jacob, David's everlasting "
        "throne, and Isaiah's child, servant and light, with Jeremiah's Branch, "
        "Micah's Bethlehem and Malachi's messenger. Then the Word made flesh, "
        "Gabriel and Mary, Joseph's dream, the birth on Christmas Eve and the "
        "wise men on Christmas Day. About three minutes a day.",
        [
            chapters("genesis", 4, 4),  # Genesis 3: the first promise
            chapters("genesis", 13, 13),  # Genesis 12: in you all the families of the earth
            chapters("numbers", 25, 25),  # Numbers 24: a star out of Jacob
            chapters("2-samuel", 8, 8),  # 2 Samuel 7: a throne forever
            chapters("psalms", 3, 3),  # Psalm 2: you are my Son
            chapters("isaiah", 3, 3),  # Isaiah 2: the mountain of the LORD
            chapters("isaiah", 8, 8),  # Isaiah 7: Immanuel
            chapters("isaiah", 10, 10),  # Isaiah 9: to us a child is born
            chapters("isaiah", 12, 12),  # Isaiah 11: the shoot of Jesse
            chapters("isaiah", 36, 36),  # Isaiah 35: the desert shall blossom
            chapters("isaiah", 41, 41),  # Isaiah 40: comfort my people
            chapters("isaiah", 43, 43),  # Isaiah 42: my chosen servant
            chapters("isaiah", 53, 53),  # Isaiah 52: how beautiful the feet
            chapters("isaiah", 54, 54),  # Isaiah 53: the suffering servant
            chapters("isaiah", 61, 61),  # Isaiah 60: arise, shine
            chapters("isaiah", 62, 62),  # Isaiah 61: good news to the poor
            chapters("jeremiah", 24, 24),  # Jeremiah 23: the righteous Branch
            chapters("micah", 6, 6),  # Micah 5: from Bethlehem
            chapters("zechariah", 10, 10),  # Zechariah 9: your king comes
            chapters("malachi", 4, 4),  # Malachi 3: my messenger
            chapters("gospel-of-john", 2, 2),  # John 1: the Word made flesh
            chapters("gospel-of-luke", 2, 2),  # Luke 1: Gabriel, Mary and Zechariah
            chapters("gospel-of-matthew", 2, 2),  # Matthew 1: Joseph's dream
            chapters("gospel-of-luke", 3, 3),  # Luke 2: the birth, the shepherds
            chapters("gospel-of-matthew", 3, 3),  # Matthew 2: the wise men
        ],
    ),
    # Lent: forty readings for the forty days, Ash Wednesday to Holy Saturday
    # without the Sundays — read Monday to Saturday (the plan calendar's
    # "Mon–Sat") and day 39 is Good Friday, day 40 Holy Saturday. The road to
    # the cross, the Passion in Matthew, Mark and Luke, the letters on what it
    # did, then Holy Week through John.
    (
        "lent-the-road-to-the-cross",
        "Lent: The Road to the Cross",
        "Forty readings for the forty days of Lent in the Open Word Bible. Begin "
        "on Ash Wednesday and read Monday to Saturday, resting on the Sundays, "
        "and Good Friday and Holy Saturday fall on their own chapters. From the "
        "call to return with all your heart, through the lamb, the Passover and "
        "the suffering servant, to Jesus setting his face toward Jerusalem; the "
        "Passion in Matthew, Mark and Luke; what the cross accomplished, in "
        "Hebrews, Romans, Philippians and Peter; and Holy Week day by day in "
        "John. About five minutes a day.",
        [
            chapters("joel", 3, 3),  # Joel 2: rend your hearts (Ash Wednesday)
            chapters("psalms", 52, 52),  # Psalm 51: a clean heart
            chapters("genesis", 4, 4),  # Genesis 3: the fall
            chapters("genesis", 23, 23),  # Genesis 22: the LORD will provide a lamb
            chapters("exodus", 13, 13),  # Exodus 12: the Passover
            chapters("leviticus", 17, 17),  # Leviticus 16: the Day of Atonement
            chapters("psalms", 23, 23),  # Psalm 22: why have you forsaken me
            chapters("isaiah", 54, 54),  # Isaiah 53: wounded for our transgressions
            chapters("gospel-of-mark", 9, 9),  # Mark 8: take up your cross
            chapters("gospel-of-mark", 10, 10),  # Mark 9: the transfiguration
            chapters("gospel-of-mark", 11, 11),  # Mark 10: a ransom for many
            chapters("gospel-of-luke", 14, 14),  # Luke 13: Jerusalem, Jerusalem
            chapters("gospel-of-luke", 16, 16),  # Luke 15: the lost found
            chapters("gospel-of-luke", 19, 19),  # Luke 18: going up to Jerusalem
            chapters("gospel-of-luke", 20, 20),  # Luke 19: the King on the road
            chapters("gospel-of-john", 11, 11),  # John 10: the good shepherd lays down his life
            chapters("gospel-of-john", 12, 12),  # John 11: Lazarus
            chapters("gospel-of-mark", 12, 12),  # Mark 11: the temple cleansed
            chapters("gospel-of-mark", 13, 13),  # Mark 12: the rejected stone
            chapters("gospel-of-mark", 14, 14),  # Mark 13: keep watch
            chapters("gospel-of-matthew", 26, 26),  # Matthew 25: the bridegroom comes
            chapters("gospel-of-matthew", 27, 27),  # Matthew 26: the Last Supper and Gethsemane
            chapters("gospel-of-matthew", 28, 28),  # Matthew 27: the cross
            chapters("gospel-of-mark", 15, 15),  # Mark 14: the anointing and the arrest
            chapters("gospel-of-mark", 16, 16),  # Mark 15: the crucifixion
            chapters("gospel-of-luke", 23, 23),  # Luke 22: the cup of the new covenant
            chapters("gospel-of-luke", 24, 24),  # Luke 23: Father, forgive them
            chapters("hebrews", 10, 10),  # Hebrews 9: once for all
            chapters("hebrews", 11, 11),  # Hebrews 10: a new and living way
            chapters("romans", 6, 6),  # Romans 5: while we were still sinners
            chapters("philippians", 3, 3),  # Philippians 2: obedient to death
            chapters("1-peter", 3, 3),  # 1 Peter 2: by his wounds
            chapters("2-corinthians", 6, 6),  # 2 Corinthians 5: reconciled to God
            chapters("isaiah", 51, 51),  # Isaiah 50: a face set like flint
            chapters("gospel-of-john", 13, 13),  # John 12: the hour has come (Monday)
            chapters("gospel-of-john", 14, 14),  # John 13: the foot-washing (Tuesday)
            chapters("gospel-of-john", 18, 18),  # John 17: the Lord's prayer for his own (Wednesday)
            chapters("gospel-of-john", 19, 19),  # John 18: the garden and the arrest (Maundy Thursday)
            chapters("gospel-of-john", 20, 20),  # John 19: It is finished (Good Friday)
            chapters("lamentations", 4, 4),  # Lamentations 3: his mercies are new (Holy Saturday)
        ],
    ),
    # Easter: its octave, Easter Sunday to the Sunday after, in the
    # resurrection chapters.
    (
        "easter-the-risen-lord",
        "Easter: The Risen Lord",
        "Eight days from Easter Sunday to the Sunday after, one resurrection "
        "chapter a day in the Open Word Bible: the empty tomb and Mary in the "
        "garden, the road to Emmaus, the great commission, the young man at the "
        "tomb, breakfast by the lake, Paul on the firstfruits of the dead, "
        "baptism into new life, and the living one among the lampstands. About "
        "four minutes a day.",
        [
            chapters("gospel-of-john", 21, 21),  # John 20: the empty tomb
            chapters("gospel-of-luke", 25, 25),  # Luke 24: the road to Emmaus
            chapters("gospel-of-matthew", 29, 29),  # Matthew 28: go and make disciples
            chapters("gospel-of-mark", 17, 17),  # Mark 16: he is not here
            chapters("gospel-of-john", 22, 22),  # John 21: breakfast by the lake
            chapters("1-corinthians", 16, 16),  # 1 Corinthians 15: the firstfruits
            chapters("romans", 7, 7),  # Romans 6: raised to walk in newness of life
            chapters("revelation", 2, 2),  # Revelation 1: the living one
        ],
    ),
    # Holy Week day by day, Palm Sunday to Holy Saturday, in the Open Word
    # Bible (chapter order N+1 is chapter N): the week's own events on the
    # day each happened, then Easter: The Risen Lord takes up the story.
    (
        "holy-week-day-by-day",
        "Holy Week, Day by Day",
        "Seven days from Palm Sunday to Holy Saturday, one Gospel chapter a "
        "day in the Open Word Bible, each on the day it happened: the King "
        "rides into Jerusalem, the temple is cleansed and the fig tree "
        "withers, the questions in the temple courts, the anointing at Bethany "
        "and the price of betrayal, the washing of the disciples' feet, the "
        "cross, and the long Sabbath in the tomb. Begin on Palm Sunday. About "
        "five minutes a day.",
        [
            chapters("gospel-of-matthew", 22, 22),  # Matthew 21: the King comes
            chapters("gospel-of-mark", 12, 12),  # Mark 11: the temple cleansed
            chapters("gospel-of-mark", 13, 13),  # Mark 12: questions in the temple
            chapters("gospel-of-matthew", 27, 27),  # Matthew 26: Bethany, betrayal
            chapters("gospel-of-john", 14, 14),  # John 13: the feet washed
            chapters("gospel-of-john", 20, 20),  # John 19: the cross
            chapters("gospel-of-luke", 24, 24),  # Luke 23: laid in the tomb
        ],
    ),
    # The Twelve Days of Christmas, 25 December to 5 January: the whole of
    # On the Incarnation (57 short sections), several a day, so the season
    # after Christmas has a reading of its own in every language that has it.
    (
        "twelve-days-of-christmas",
        "The Twelve Days of Christmas",
        "Twelve days from Christmas Day to the eve of Epiphany with Athanasius, "
        "reading the whole of On the Incarnation a few sections at a time: why "
        "the Word made the world, how we fell into death, why God Himself had "
        "to come, the cross and the empty tomb, what the prophets foretold, and "
        "the answer to those who scoff. Begin on 25 December. About ten minutes "
        "a day.",
        readings("on-the-incarnation", [4, 4, 4, 4, 4, 5, 4, 3, 6, 5, 6, 8]),
    ),
    # The Week of Prayer for Christian Unity, 18 to 25 January: eight days of
    # Andrew Murray on praying together and the prayer of Christ for his church.
    (
        "week-of-prayer-for-unity",
        "A Week of Prayer for Christian Unity",
        "Eight days of prayer with Andrew Murray, for the week from 18 to 25 "
        "January when Christians everywhere pray for the unity Christ asked "
        "for: the prayer He taught us to pray together, prayer and love, the "
        "power of united prayer, prayer for labourers, the Spirit who prays in "
        "us, Christ our intercessor and high priest, and the ministry of "
        "intercession. About ten minutes a day.",
        [
            chapters("school-of-prayer", 5, 5),  # The Model Prayer
            chapters("school-of-prayer", 15, 15),  # Prayer and Love
            chapters("school-of-prayer", 16, 16),  # The Power of United Prayer
            chapters("school-of-prayer", 10, 10),  # Prayer Provides Labourers
            chapters("school-of-prayer", 26, 26),  # The Holy Spirit and Prayer
            chapters("school-of-prayer", 27, 27),  # Christ the Intercessor
            chapters("school-of-prayer", 28, 28),  # Christ the High Priest
            chapters("school-of-prayer", 31, 31),  # The Ministry of Intercession
        ],
    ),
    # The Bible's story in sixty chapters, a chapter a day (Open Word Bible:
    # chapter order N+1 is chapter N, after each book's introduction).
    (
        "the-story-of-the-bible",
        "The Story of the Bible",
        "Two months through the one story the whole Bible tells, a single "
        "chapter a day in the Open Word Bible: creation and the fall, the "
        "promise to Abraham, the Passover and the sea, the law and the land, "
        "David and the promise of a king, the prophets, exile and return; then "
        "Jesus born, teaching, crucified and risen, the Spirit poured out on "
        "the church, and the new creation where God dwells with his people. "
        "Sixty key chapters, about four minutes each.",
        [
            chapters("genesis", 2, 2),  # Genesis 1: creation
            chapters("genesis", 3, 3),  # Genesis 2: the garden
            chapters("genesis", 4, 4),  # Genesis 3: the fall, and the first promise
            chapters("genesis", 8, 8),  # Genesis 7: the flood
            chapters("genesis", 12, 12),  # Genesis 11: Babel
            chapters("genesis", 13, 13),  # Genesis 12: the call of Abram
            chapters("genesis", 16, 16),  # Genesis 15: the covenant with Abram
            chapters("genesis", 23, 23),  # Genesis 22: the LORD will provide
            chapters("genesis", 29, 29),  # Genesis 28: Jacob's ladder
            chapters("genesis", 38, 38),  # Genesis 37: Joseph sold
            chapters("genesis", 51, 51),  # Genesis 50: God meant it for good
            chapters("exodus", 4, 4),  # Exodus 3: the burning bush
            chapters("exodus", 13, 13),  # Exodus 12: the Passover
            chapters("exodus", 15, 15),  # Exodus 14: through the sea
            chapters("exodus", 21, 21),  # Exodus 20: the Ten Commandments
            chapters("exodus", 41, 41),  # Exodus 40: glory fills the tabernacle
            chapters("leviticus", 17, 17),  # Leviticus 16: the Day of Atonement
            chapters("numbers", 15, 15),  # Numbers 14: the refusal at the border
            chapters("deuteronomy", 7, 7),  # Deuteronomy 6: Hear, O Israel
            chapters("joshua", 2, 2),  # Joshua 1: be strong and courageous
            chapters("joshua", 7, 7),  # Joshua 6: Jericho
            chapters("judges", 3, 3),  # Judges 2: the cycle of the judges
            chapters("ruth", 2, 2),  # Ruth 1: where you go I will go
            chapters("1-samuel", 9, 9),  # 1 Samuel 8: give us a king
            chapters("1-samuel", 17, 17),  # 1 Samuel 16: David anointed
            chapters("1-samuel", 18, 18),  # 1 Samuel 17: David and Goliath
            chapters("2-samuel", 8, 8),  # 2 Samuel 7: the promise to David
            chapters("psalms", 24, 24),  # Psalm 23: the LORD is my shepherd
            chapters("psalms", 52, 52),  # Psalm 51: David's confession
            chapters("1-kings", 9, 9),  # 1 Kings 8: the temple dedicated
            chapters("1-kings", 19, 19),  # 1 Kings 18: Elijah on Carmel
            chapters("2-kings", 18, 18),  # 2 Kings 17: Israel exiled
            chapters("isaiah", 54, 54),  # Isaiah 53: the suffering servant
            chapters("2-kings", 26, 26),  # 2 Kings 25: Jerusalem falls
            chapters("jeremiah", 32, 32),  # Jeremiah 31: the new covenant
            chapters("ezekiel", 38, 38),  # Ezekiel 37: the valley of dry bones
            chapters("daniel", 7, 7),  # Daniel 6: the lions' den
            chapters("ezra", 2, 2),  # Ezra 1: the return
            chapters("nehemiah", 9, 9),  # Nehemiah 8: the law read again
            chapters("malachi", 5, 5),  # Malachi 4: the sun of righteousness
            chapters("gospel-of-luke", 2, 2),  # Luke 1: the angel's announcements
            chapters("gospel-of-luke", 3, 3),  # Luke 2: the birth of Jesus
            chapters("gospel-of-matthew", 4, 4),  # Matthew 3: the baptism
            chapters("gospel-of-matthew", 5, 5),  # Matthew 4: the temptation
            chapters("gospel-of-matthew", 6, 6),  # Matthew 5: the Sermon on the Mount
            chapters("gospel-of-john", 4, 4),  # John 3: born again
            chapters("gospel-of-luke", 16, 16),  # Luke 15: the lost found
            chapters("gospel-of-john", 12, 12),  # John 11: Lazarus raised
            chapters("gospel-of-luke", 23, 23),  # Luke 22: the Last Supper
            chapters("gospel-of-mark", 16, 16),  # Mark 15: the cross
            chapters("gospel-of-john", 21, 21),  # John 20: the empty tomb
            chapters("gospel-of-luke", 25, 25),  # Luke 24: the road to Emmaus
            chapters("acts-of-the-apostles", 2, 2),  # Acts 1: the ascension
            chapters("acts-of-the-apostles", 3, 3),  # Acts 2: Pentecost
            chapters("acts-of-the-apostles", 10, 10),  # Acts 9: Saul on the Damascus road
            chapters("romans", 9, 9),  # Romans 8: no condemnation
            chapters("1-corinthians", 16, 16),  # 1 Corinthians 15: the resurrection hope
            chapters("ephesians", 3, 3),  # Ephesians 2: one new people
            chapters("revelation", 22, 22),  # Revelation 21: all things new
            chapters("revelation", 23, 23),  # Revelation 22: the river of life
        ],
    ),
    (
        "bible-in-a-year",
        "The Bible in a Year",
        "The whole Bible in the Open Word Bible, Genesis to Revelation in "
        "order: all 1,189 chapters in 365 days. Most days read two to four "
        "chapters, about ten minutes, cut so each day is a similar length and "
        "keeps to one book; the Psalms come several at a time and the shortest "
        "letters take a day of their own. Through the law and the history, the "
        "poets and the prophets, the Gospels, the letters and the new creation.",
        # first=2: an Open Word Bible edition's chapter 1 is its introduction.
        [item for slug, per_day in BIBLE_IN_A_YEAR for item in readings(slug, per_day, 2)],
    ),
    (
        "new-testament-in-90-days",
        "The New Testament in 90 Days",
        "The whole New Testament in the Open Word Bible, Matthew to Revelation "
        "in order: all 260 chapters in 90 days. Most days read two to four "
        "chapters, about ten minutes, cut so each day is a similar length and "
        "keeps to one book; the shortest letters take a day of their own. "
        "Through the four Gospels, the church's first days in Acts, the letters "
        "of Paul and the apostles, and the new heaven and new earth.",
        # first=2: an Open Word Bible edition's chapter 1 is its introduction.
        [
            item
            for slug, per_day in NEW_TESTAMENT_IN_90_DAYS
            for item in readings(slug, per_day, 2)
        ],
    ),
    (
        "new-testament-gospels-woven",
        "The New Testament in a Year: the Gospels Woven Through",
        "The whole New Testament in the Open Word Bible, one chapter a day, "
        "five days a week: 260 chapters fill a year and leave the weekends to "
        "catch up. Each Gospel opens a stretch of the year and the letters "
        "follow it, so the life of Jesus is never more than a few months "
        "away. About four minutes a day.",
        # first=2: an Open Word Bible edition's chapter 1 is its introduction.
        [chapters(slug, 2, n + 1) for slug, n in NEW_TESTAMENT_GOSPELS_WOVEN],
    ),
    # Scripture with the classics: a Romans chapter of the Open Word Bible,
    # then (most days after) the chapter of Luther's teaching that grew from
    # it. A day reads one thing, so the pair is two days, not one.
    (
        "romans-with-luther",
        "Romans with Luther",
        "Four weeks through Paul's letter to the Romans in the Open Word Bible, "
        "with Martin Luther beside it. Most chapters of Romans are followed by "
        "the part of Luther's teaching they set alight: the righteousness of God "
        "in Romans 1, faith alone with Abraham, baptism in Romans 6, righteous "
        "and a sinner at once in Romans 7, no condemnation in Romans 8, the "
        "bound will, the Word heard, the Christian's calling, the two kingdoms "
        "and the freedom of a Christian, with a short article on justification "
        "by faith along the way. Twenty-eight days, about five minutes each.",
        [
            chapters("romans", 2, 2),  # Romans 1
            chapters("key-teachings-of-martin-luther", 3, 3),  # The Righteousness of God (Romans 1:17)
            chapters("romans", 3, 3),  # Romans 2
            chapters("romans", 4, 4),  # Romans 3
            article("what-is-justification-by-faith"),  # Romans 3:28, 4:5, 5:1
            chapters("romans", 5, 5),  # Romans 4
            chapters("key-teachings-of-martin-luther", 4, 4),  # Faith Alone (Abraham believed, Romans 4)
            chapters("romans", 6, 6),  # Romans 5
            chapters("key-teachings-of-martin-luther", 5, 5),  # The Theology of the Cross
            chapters("romans", 7, 7),  # Romans 6
            chapters("key-teachings-of-martin-luther", 12, 12),  # I Am Baptised (Romans 6)
            chapters("romans", 8, 8),  # Romans 7
            chapters("key-teachings-of-martin-luther", 21, 21),  # Righteous and a Sinner at Once (Romans 7:14)
            chapters("romans", 9, 9),  # Romans 8
            chapters("key-teachings-of-martin-luther", 6, 6),  # Law and Gospel (Romans 8:1)
            chapters("romans", 10, 10),  # Romans 9
            chapters("key-teachings-of-martin-luther", 8, 8),  # The Bondage of the Will
            chapters("romans", 11, 11),  # Romans 10
            chapters("key-teachings-of-martin-luther", 9, 9),  # The Word Alone (faith comes by hearing, Romans 10:17)
            chapters("romans", 12, 12),  # Romans 11
            chapters("romans", 13, 13),  # Romans 12
            chapters("key-teachings-of-martin-luther", 11, 11),  # Holy Work in Ordinary Places (a living sacrifice)
            chapters("romans", 14, 14),  # Romans 13
            chapters("key-teachings-of-martin-luther", 19, 19),  # Two Kingdoms (Romans 13:1)
            chapters("romans", 15, 15),  # Romans 14
            chapters("key-teachings-of-martin-luther", 7, 7),  # Lord of All, Servant of All (the weak and the strong)
            chapters("romans", 16, 16),  # Romans 15
            chapters("romans", 17, 17),  # Romans 16
        ],
    ),
]

# Plans that have been withdrawn from the shelf, each with the plan(s) that
# took its place. ``seed_plans`` DELETES every row of a retired slug, in every
# language, on each deploy — dropping a tuple from the lists above is not
# enough on its own, because the seed only ever creates and reconciles, so the
# old row would stay live in prod forever.
#
# Deleting is safe because a Plan row holds nothing a seed cannot rebuild: its
# prose and days are derived from the lists above, and readers' progress is
# keyed by slug in the reading app, not by FK. That progress (and a saved
# heart) is carried to the successor plan(s) by a migration (reading 0032 for
# the series plans below) and, for progress, on the device by
# ``frontend/src/lib/planMoves.ts``. A retired slug may never
# return to LAUNCH_PLANS / DAILY_PLANS / CURATED_PLANS (``tests_topics_plans`` checks), so a
# stale device that syncs its old day numbers onto one ticks nothing.
#   {retired slug: (successor plan slugs)}
RETIRED_PLANS = {
    # 2026-10: the young-reader series read as ONE plan per series (Rooted as two
    # halves), not one plan per book. The combined plans read every chapter,
    # each book's Introduction and Conclusion included.
    **{
        f"rooted-book-{n}-30-days": ("rooted-three-months-books-1-3",)
        for n in (1, 2, 3)
    },
    **{
        f"rooted-book-{n}-30-days": ("rooted-three-months-books-4-6",)
        for n in (4, 5, 6)
    },
    "rooted-six-months-with-god": (
        "rooted-three-months-books-1-3",
        "rooted-three-months-books-4-6",
    ),
    **{
        f"daughters-of-the-king-book-{n}-30-days": ("daughters-of-the-king-three-months",)
        for n in (1, 2, 3)
    },
    **{
        f"sons-of-the-king-book-{n}-30-days": ("sons-of-the-king-three-months",)
        for n in (1, 2, 3)
    },
}


def all_plan_sources() -> dict[str, tuple[list[str], list[str]]]:
    """Every plan slug → the (book slugs, article slugs) it needs, launch,
    devotional and curated alike: what ``seed_plans`` waits on before building it anywhere."""
    sources = {slug: ([book], []) for slug, book, *_ in LAUNCH_PLANS + DAILY_PLANS}
    sources.update({slug: plan_sources(items) for slug, _title, _desc, items in CURATED_PLANS})
    return sources
