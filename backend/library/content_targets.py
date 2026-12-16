"""The Language Content Targets: the named set of works every language should
hold, by level.

A readiness threshold (``Language.min_books`` …) asks *how many*. A target asks
*which*: Level 1 is the 255 particular works that make a complete-feeling
library in any language. With a named list a new language can be steered at
it item by item, and two languages can be compared on the same shelf.

Level 1 is chosen to be **closed**:

* every author of a Level 1 book or sermon has a Level 1 biography, so no
  author page in the set is missing its bio (imprints such as Ochorus Originals
  have no biography; ``BIO_EXCEPTIONS`` names the one author still waiting for
  an English bio);
* every Level 1 plan draws only on Level 1 books and articles, because
  ``seed_plans`` builds a plan only in a language that has all of its sources.

``tests_content_targets`` enforces both, along with "every slug is a real
published English row" and "nothing copyright-blocked".

How the set was chosen: the most-read classics first; every stream of the
tradition (fathers, medieval, Reformation, Puritan, revival, holiness,
missions, Pentecostal, 20th century); women and voices from Africa, Asia and
the African-American and Native American churches; and shorter works where
two are otherwise equal. The very long works wait for Level 2.

Level 2 (the "compact" shape the founder chose on 2026-12-16) holds all of
Level 1 and adds:

* the 33 books already translated into (nearly) every older language;
* every biography and every article, so no author page and no article link in
  a language is missing;
* the plans those books open, including the Bible plans, because
* the language's whole **Open Word Bible** (its 66 books) is on the shelf. Those
  are built from the language's OWB (``build_owb_book``), never translated, so
  they are counted (``Level.bible``) but are not translation-job items. A
  language that has no OWB yet can't finish Level 2 until it does.

Level 3 is planned, not yet named (the whole translatable catalogue). Add a
level as another ``Level`` in ``LEVELS``; the admin reads whatever is here, and
a language is shown against its *current* level, the first one it hasn't
finished (``current_level``).
"""

from __future__ import annotations

from dataclasses import dataclass

# (group label, slugs). Groups only organise the admin list; order within a
# group is the suggested working order.
Groups = tuple[tuple[str, tuple[str, ...]], ...]


@dataclass(frozen=True)
class Level:
    number: int
    name: str
    books: Groups
    sermons: Groups
    bios: Groups
    plans: tuple[str, ...]
    articles: Groups
    # Topic shelves have no English fallback, so the target is all of them.
    all_topics: bool = True
    # The language's Open Word Bible books on the shelf (every book whose
    # author is ``BIBLE_AUTHOR``). Built from the OWB, not translated.
    bible: bool = False

    def slugs(self, kind: str) -> list[str]:
        if kind == "plans":
            return list(self.plans)
        return [s for _, group in getattr(self, kind) for s in group]


LEVEL_1 = Level(
    number=1,
    name="Level 1",
    books=(
        (
            "Start here: the gospel & first steps",
            (
                "all-of-grace",
                "the-way-to-god",
                "a-call-to-the-unconverted",
                "around-the-wicket-gate",
                "how-to-succeed-in-the-christian-life",
                "pilgrims-progress",
                "orthodoxy",
            ),
        ),
        (
            "Prayer",
            (
                "school-of-prayer",
                "the-inner-chamber",
                "power-through-prayer",
                "necessity-of-prayer",
                "purpose-in-prayer",
                "prevailing-prayer",
                "answers-to-prayer",
                "prayer-the-pulse-of-life",
            ),
        ),
        (
            "The deeper life",
            (
                "absolute-surrender",
                "humility-2",
                "waiting-on-god",
                "true-vine",
                "the-practice-of-the-presence-of-god",
                "the-pursuit-of-god",
                "the-christians-secret-of-a-happy-life-4",
                "the-imitation-of-christ",
                "the-secret-of-guidance",
            ),
        ),
        (
            "The Holy Spirit & healing",
            (
                "baptism-with-the-holy-spirit",
                "the-person-and-work-of-the-holy-spirit",
                "divine-healing",
                "ever-increasing-faith",
            ),
        ),
        (
            "Comfort in suffering",
            (
                "the-god-of-all-comfort",
                "all-things-for-good",
                "he-holds-my-tomorrows",
            ),
        ),
        (
            "The great tradition",
            (
                "confessions",
                "on-the-incarnation",
                "epistles-of-ignatius",
                "on-loving-god",
                "pensees",
                "mortification-of-sin",
                "the-bruised-reed",
                "grace-abounding",
            ),
        ),
        (
            "Lives & witness",
            (
                "a-retrospect",
                "religious-experience-and-journal",
                "at-the-masters-feet",
                "tukutendereza",
                "women-who-moved-heaven-2",
                "men-of-prayer-2",
                "men-and-women-who-gave-everything-2",
            ),
        ),
        (
            "Ochorus originals",
            (
                "growing-in-wisdom",
                "clothed-with-strength-and-dignity",
            ),
        ),
        (
            "Children",
            (
                "pilgrims-progress-children",
                "talks-to-the-farmer-children",
                "the-life-of-trust-children",
                "a-retrospect-children",
                "amanda-smith-autobiography-children",
                "the-practice-of-the-presence-of-god-children",
                "brave-for-god",
                "brave-for-god-2",
                "brave-for-god-3",
                "brave-for-god-4",
            ),
        ),
        (
            "Teens",
            (
                "pilgrims-progress-teens",
                "rooted-1",
            ),
        ),
    ),
    # Grouped by preacher.
    sermons=(
        (
            "Charles H. Spurgeon",
            (
                "the-immutability-of-god",
                "christ-precious-to-believers",
                "free-grace",
                "compel-them-to-come-in",
                "christ-crucified",
                "the-golden-key-of-prayer",
                "order-and-argument-in-prayer",
                "songs-in-the-night",
                "the-sweet-uses-of-adversity",
                "the-ravens-cry",
            ),
        ),
        (
            "John Wesley",
            (
                "salvation-by-faith",
                "the-almost-christian",
                "the-circumcision-of-the-heart",
                "the-scripture-way-of-salvation",
                "catholic-spirit",
            ),
        ),
        (
            "George Whitefield",
            (
                "the-method-of-grace",
                "marks-of-a-true-conversion",
                "walking-with-god",
                "the-lord-our-righteousness",
                "intercession-every-christians-duty",
            ),
        ),
        (
            "Jonathan Edwards",
            (
                "sinners-in-the-hands-of-an-angry-god",
                "a-divine-and-supernatural-light",
                "god-glorified-in-mans-dependence",
                "the-excellency-of-christ",
                "the-christian-pilgrim",
            ),
        ),
        (
            "Dwight L. Moody",
            (
                "christs-boundless-compassion",
                "christ-all-in-all",
                "eight-i-wills-of-christ",
                "the-dying-thief",
                "rest",
                "the-new-birth",
            ),
        ),
        (
            "Charles G. Finney",
            (
                "gods-love-for-a-sinning-world",
                "breaking-up-the-fallow-ground",
                "prevailing-prayer",
            ),
        ),
        (
            "A. B. Simpson",
            (
                "himself",
                "the-power-of-stillness",
                "the-possibilities-of-faith",
                "the-joy-of-the-lord",
            ),
        ),
        (
            "Catherine Booth",
            (
                "aggressive-christianity",
                "the-worlds-need",
                "witnessing-for-christ",
                "the-holy-ghost",
            ),
        ),
        (
            "Hudson Taylor",
            (
                "unfailing-springs",
                "blessed-adversity",
                "a-ribband-of-blue",
                "a-full-reward",
            ),
        ),
        (
            "Martin Luther",
            (
                "pauls-praise-of-christian-love",
                "of-christs-resurrection",
                "the-story-of-the-birth-of-jesus",
            ),
        ),
        (
            "John Calvin",
            (
                "enduring-persecution-for-christ",
                "all-scripture-is-given-by-inspiration",
            ),
        ),
        (
            "John Chrysostom",
            (
                "against-eutropius",
                "homily-on-the-paralytic",
            ),
        ),
        (
            "John Newton",
            (
                "behold-the-lamb-of-god",
                "unto-us-a-child-is-born",
                "i-know-that-my-redeemer-liveth",
            ),
        ),
        (
            "Robert Murray M’Cheyne",
            (
                "the-good-way-of-coming-before-the-lord",
                "why-is-god-a-stranger-in-the-land",
            ),
        ),
        (
            "J. C. Ryle",
            (
                "are-you-born-again",
                "christ-is-all",
                "do-you-pray",
            ),
        ),
        (
            "R. A. Torrey",
            (
                "every-mans-need-of-a-refuge",
                "the-greatest-sentence-ever-written",
                "the-way-of-salvation-made-plain",
            ),
        ),
        (
            "Gareth Evans",
            (
                "abiding-in-christ",
                "caleb-a-different-spirit",
                "broken-before-the-throne",
            ),
        ),
        (
            "A. W. Tozer",
            (
                "god-made-man-to-worship",
                "the-infinite-god",
                "how-to-cultivate-the-holy-spirits-companionship",
            ),
        ),
        (
            "Martyn Lloyd-Jones",
            (
                "what-is-revival",
                "the-parable-of-the-prodigal-son",
            ),
        ),
        (
            "Corrie ten Boom",
            (
                "how-to-forgive",
                "the-greatest-of-these-is-love",
            ),
        ),
        (
            "Elisabeth Elliot",
            (
                "i-keep-a-quiet-heart",
                "hearts-set-on-pilgrimage",
            ),
        ),
        (
            "William J. Seymour",
            (
                "river-of-living-water",
                "the-precious-atonement",
            ),
        ),
        (
            "Absalom Jones",
            ("thanksgiving-sermon-abolition-of-the-slave-trade",),
        ),
        (
            "Samson Occom",
            ("sermon-at-the-execution-of-moses-paul",),
        ),
    ),
    bios=(
        (
            "Authors of Level 1 books and sermons",
            (
                "charles-h-spurgeon",
                "dwight-l-moody",
                "richard-baxter",
                "r-a-torrey",
                "john-bunyan",
                "g-k-chesterton",
                "andrew-murray",
                "e-m-bounds",
                "george-muller",
                "brother-lawrence",
                "a-w-tozer",
                "hannah-whitall-smith",
                "thomas-a-kempis",
                "frederick-brotherton-meyer",
                "smith-wigglesworth",
                "thomas-watson",
                "gareth-evans",
                "augustine-of-hippo",
                "athanasius-of-alexandria",
                "ignatius-of-antioch",
                "bernard-of-clairvaux",
                "blaise-pascal",
                "john-owen",
                "richard-sibbes",
                "hudson-taylor",
                "jarena-lee",
                "sadhu-sundar-singh",
                "amanda-berry-smith",
                "john-wesley",
                "george-whitefield",
                "jonathan-edwards",
                "charles-finney",
                "a-b-simpson",
                "catherine-booth",
                "martin-luther",
                "john-calvin",
                "john-chrysostom",
                "john-newton",
                "robert-murray-mcheyne",
                "j-c-ryle",
                "martyn-lloyd-jones",
                "corrie-ten-boom",
                "elisabeth-elliot",
                "william-j-seymour",
                "absalom-jones",
                "samson-occom",
            ),
        ),
        (
            "Lives that stand on their own",
            (
                "samuel-ajayi-crowther",
                "festo-kivengere",
                "janani-luwum",
                "josephine-bakhita",
                "pandita-ramabai",
                "john-hyde",
                "amy-carmichael",
                "mary-slessor",
                "gladys-aylward",
                "susanna-wesley",
                "watchman-nee",
                "dietrich-bonhoeffer",
                "c-s-lewis",
                "william-carey",
            ),
        ),
    ),
    plans=(
        "grace-for-every-sinner",
        "new-to-the-faith",
        "humility-12-days",
        "school-of-prayer-31-days",
        "the-inner-chamber-month",
        "praying-men",
        "power-from-on-high",
        "faith-in-the-fire",
        "the-puritan-heart",
        "the-pilgrims-way",
        "growing-in-wisdom-18-days",
        "first-steps-for-teens",
        "brave-for-god-24-true-stories",
        "family-devotions-pilgrims-journey",
        "family-devotions-heroes-who-trusted-god",
    ),
    articles=(
        (
            "New to the Faith (the plan's 13 days)",
            (
                "what-is-the-gospel",
                "why-did-jesus-die",
                "what-is-grace",
                "what-is-repentance",
                "what-is-baptism",
                "who-is-the-holy-spirit",
                "what-is-the-church",
                "what-is-the-lords-supper",
                "how-to-read-the-bible-for-beginners",
                "the-morning-watch",
                "how-to-share-your-faith",
                "how-to-overcome-sin-and-temptation",
                "how-to-grow-in-your-faith",
            ),
        ),
        (
            "Big questions",
            (
                "how-to-be-born-again",
                "what-is-faith",
                "what-is-the-trinity",
                "what-is-justification-by-faith",
                "how-to-have-assurance-of-salvation",
                "is-jesus-the-only-way",
                "is-the-bible-reliable",
                "how-do-we-know-jesus-rose",
                "why-would-a-good-god-allow-suffering",
                "how-to-overcome-fear-and-anxiety-with-faith",
                "how-to-forgive-someone-who-hurt-you",
                "how-to-find-comfort-in-grief-and-loss",
            ),
        ),
        (
            "Guides to Level 1 books",
            (
                "pilgrims-progress-guide",
                "all-of-grace-guide",
                "the-way-to-god-guide",
                "augustines-confessions-guide",
                "on-the-incarnation-guide",
                "absolute-surrender-guide",
                "waiting-on-god-guide",
                "true-vine-guide",
                "power-through-prayer-guide",
                "the-imitation-of-christ-guide",
                "the-christians-secret-of-a-happy-life-guide",
                "the-god-of-all-comfort-guide",
                "he-holds-my-tomorrows-guide",
                "mortification-of-sin-guide",
                "the-bruised-reed-guide",
            ),
        ),
    ),
)

LEVEL_2 = Level(
    number=2,
    name="Level 2",
    books=LEVEL_1.books
    + (
        (
            "More on prayer & the deeper life",
            (
                "ministry-of-intercession",
                "prayer-and-praying-men",
                "spurgeon-on-prayer",
                "a-short-and-easy-method-of-prayer",
                "jesus-himself-2",
                "the-masters-indwelling",
                "holy-in-christ",
                "union-and-communion",
                "purity-of-heart",
                "godliness",
                "the-unselfishness-of-god",
                "cheque-book",
            ),
        ),
        (
            "Teaching & ministry",
            (
                "the-fundamental-doctrines-of-the-christian-faith",
                "the-fourfold-gospel",
                "how-to-bring-men-to-christ",
                "the-reformed-pastor",
                "gleanings-among-the-sheaves",
                "first-epistle-of-clement",
                "susanna-wesley-clarke",
            ),
        ),
        (
            "Gareth Evans",
            (
                "feasting-at-the-table",
                "the-key-in-my-hand",
                "soar-like-the-eagle-3",
                "stepping-stones-2",
            ),
        ),
        (
            "More Ochorus originals",
            (
                "men-who-moved-heaven",
                "rise-up-men-of-god-2",
                "key-teachings-of-a-b-simpson",
                "key-teachings-of-gareth-evans",
                "key-teachings-of-richard-baxter",
                "key-teachings-of-watchman-nee",
            ),
        ),
        (
            "More for children & teens",
            (
                "tell-me-the-story-1",
                "daughters-of-the-king-1",
                "they-were-young-1",
                "talks-to-the-farmer-teens",
            ),
        ),
    ),
    sermons=LEVEL_1.sermons,
    bios=LEVEL_1.bios
    + (
        (
            "Every other biography",
            (
                "william-booth",
                "jeanne-guyon",
                "richard-allen",
                "simeon-nsibambi",
                "david-brainerd",
                "lemuel-haynes",
                "william-law",
                "clement-of-rome",
                "cyprian-of-carthage",
                "john-cassian",
                "anselm-of-canterbury",
                "erica-sabiti",
                "julia-foote",
                "joe-church",
                "yosiya-kinuka",
                "blasio-kigozi",
                "william-nagenda",
                "yona-kanamuzeyi",
                "lawrence-barham",
                "rees-howells",
                "gregory-the-great",
                "george-herbert",
                "christmas-evans",
                "monica-of-hippo",
                "teresa-of-avila",
                "lottie-moon",
                "evelyn-christenson",
                "david-livingstone",
                "c-t-studd",
                "john-stott",
                "helen-roseveare",
                "jim-elliot",
                "billy-graham",
                "bill-bright",
                "loren-cunningham",
                "derek-prince",
                "timothy-keller",
                "alexander-maclaren",
                "isaac-watts",
                "jesse-lyman-hurlbut",
                "f-f-bosworth",
                "john-g-lake",
                "john-r-mott",
                "billy-sunday",
                "charles-s-price",
                "john-foxe",
                "arthur-t-pierson",
                "george-macdonald",
                "john-milton",
                "julian-of-norwich",
                "maria-w-stewart",
                "zilpha-elaw",
                "fanny-jackson-coppin",
                "kateri-tekakwitha",
                "kanzo-uchimura",
                "soonderbai-powar",
                "phillis-wheatley",
                "old-elizabeth",
                "catherine-ferguson",
                "mary-prince",
                "nancy-prince",
                "harriet-tubman",
                "tiyo-soga",
                "pastor-hsi",
                "virginia-broughton",
                "krupabai-satthianadhan",
                "dora-yu",
                "mary-stone",
                "francis-de-sales",
                "catherine-of-siena",
                "jeremy-taylor",
                "henry-scougal",
                "philip-doddridge",
                "cyril-of-jerusalem",
                "ignatius-of-loyola",
                "boethius",
                "basil-of-caesarea",
                "gregory-of-nazianzus",
                "justin-martyr",
                "clement-of-alexandria",
                "gregory-of-nyssa",
                "tertullian",
                "john-henry-newman",
                "irenaeus-of-lyons",
                "origen-of-alexandria",
                "eusebius-of-caesarea",
                "lactantius",
                "minucius-felix",
                "polycarp",
                "hermas",
                "theophilus-of-antioch",
                "hippolytus-of-rome",
                "jerome",
                "william-wilberforce",
                "samuel-rutherford",
                "john-flavel",
                "thomas-boston",
                "william-guthrie",
                "henry-drummond",
                "phillips-brooks",
                "frances-ridley-havergal",
                "john-g-paton",
                "mary-jones",
                "george-liele",
                "lilias-trotter",
                "ida-scudder",
                "ludwig-nommensen",
                "kyai-sadrach",
                "john-sung",
                "kathryn-kuhlman",
                "leonard-ravenhill",
            ),
        ),
    ),
    plans=LEVEL_1.plans
    + (
        "school-of-prayer",
        "deeper-life-in-christ",
        "cheque-book-year",
        "voices-of-the-early-church",
        "week-of-prayer-for-unity",
        "twelve-days-of-christmas",
        "family-devotions-talking-with-god",
        # These read the Bible itself, so they wait on the OWB shelf.
        "john-in-21-days",
        "proverbs-in-a-month",
        "psalms-in-150-days",
        "new-testament-in-90-days",
        "new-testament-gospels-woven",
        "the-story-of-the-bible",
        "bible-in-a-year",
        "advent-in-scripture",
        "lent-the-road-to-the-cross",
        "holy-week-day-by-day",
        "easter-the-risen-lord",
    ),
    articles=LEVEL_1.articles
    + (
        (
            "Every other article",
            (
                "a-brand-plucked-from-the-fire-guide",
                "a-call-to-the-unconverted-guide",
                "a-retrospect-guide",
                "a-serious-call-guide",
                "a-short-and-easy-method-of-prayer-guide",
                "amanda-smith-autobiography-guide",
                "can-i-be-a-christian-and-have-doubts",
                "days-of-heaven-upon-earth-guide",
                "divine-healing-guide",
                "do-i-have-to-go-to-church",
                "do-science-and-faith-contradict",
                "epistles-of-ignatius-guide",
                "essentials-of-prayer-guide",
                "feasting-at-the-table-guide",
                "first-epistle-of-clement-guide",
                "freedom-of-the-will-guide",
                "gleanings-among-the-sheaves-guide",
                "godliness-guide",
                "grace-abounding-guide",
                "holy-in-christ-guide",
                "how-to-be-content",
                "how-to-deal-with-guilt-and-shame",
                "how-to-find-gods-will-for-your-life",
                "how-to-find-rest-for-your-soul",
                "how-to-hear-gods-voice",
                "how-to-honor-god-with-your-money",
                "how-to-know-if-god-is-calling-you-to-ministry",
                "how-to-love-your-enemies",
                "how-to-memorize-scripture",
                "how-to-overcome-anger",
                "how-to-overcome-doubt",
                "how-to-pray-for-revival",
                "how-to-pray-so-god-answers",
                "how-to-pray-the-psalms",
                "how-to-tell-your-family-you-became-a-christian",
                "how-to-trust-god-in-suffering",
                "how-to-wait-on-god",
                "how-to-walk-in-humility",
                "is-it-normal-to-feel-this-way-as-a-new-christian",
                "jesus-himself-2-guide",
                "life-experience-gospel-labours-guide",
                "life-of-antony-guide",
                "ministry-of-intercession-guide",
                "necessity-of-prayer-guide",
                "personal-revival-reviving-a-cold-heart",
                "prayer-and-praying-men-guide",
                "prevailing-prayer-guide",
                "purity-of-heart-guide",
                "purpose-in-prayer-guide",
                "religious-affections-guide",
                "religious-experience-and-journal-guide",
                "revival-and-repentance-breaking-up-the-fallow-ground",
                "revival-lectures-guide",
                "selected-sermons-whitefield-guide",
                "sermons-on-several-occasions-guide",
                "sinners-in-the-hands-of-an-angry-god-explained",
                "soar-like-the-eagle-guide",
                "talks-to-the-farmer-guide",
                "ten-commandments-guide",
                "the-cost-of-following-jesus",
                "the-fourfold-gospel-guide",
                "the-fundamental-doctrines-of-the-christian-faith-guide",
                "the-inner-chamber-guide",
                "the-key-in-my-hand-guide",
                "the-life-and-diary-of-david-brainerd-guide",
                "the-life-of-trust-guide",
                "the-marks-of-a-true-revival",
                "the-masters-indwelling-guide",
                "the-old-books-behind-c-s-lewis",
                "the-person-and-work-of-the-holy-spirit-guide",
                "the-power-of-persistent-prayer",
                "the-priesthood-of-all-believers",
                "the-reformed-pastor-guide",
                "the-secret-of-guidance-guide",
                "the-unselfishness-of-god-guide",
                "things-as-they-are-guide",
                "till-he-come-guide",
                "way-into-holiest-guide",
                "what-are-the-spiritual-gifts",
                "what-does-it-mean-to-abide-in-christ",
                "what-does-the-bible-say-about-heaven",
                "what-does-the-bible-say-about-the-end-times",
                "what-if-i-sin-again-after-becoming-a-christian",
                "what-is-biblical-fasting",
                "what-is-intercessory-prayer",
                "what-is-revival-and-how-does-it-begin",
                "what-is-sanctification",
                "what-is-spiritual-warfare",
                "what-is-surrender-to-god",
                "what-is-the-baptism-of-the-holy-spirit",
                "what-is-the-fruit-of-the-spirit",
                "what-is-the-great-commission",
                "what-is-the-kingdom-of-god",
                "what-is-the-love-of-god",
                "what-is-worship",
                "what-makes-a-godly-leader",
                "what-was-the-great-awakening",
                "why-do-we-long-for-something-more",
                "why-humility-matters",
            ),
        ),
    ),
    bible=True,
)

LEVELS: tuple[Level, ...] = (LEVEL_1, LEVEL_2)

# Author of the Open Word Bible's books (``Level.bible``).
BIBLE_AUTHOR = "open-word-bible"


def level_by_number(number: int) -> Level | None:
    return next((lv for lv in LEVELS if lv.number == number), None)


# Authors of Level 1 works who have no English biography yet, so the closure
# rule can't hold for them until one is written. Remove a name once its bio
# lands, and add it to LEVEL_1.bios.
BIO_EXCEPTIONS: frozenset[str] = frozenset({"hannah-buyinza"})

KINDS = ("bios", "books", "sermons", "plans", "articles")
