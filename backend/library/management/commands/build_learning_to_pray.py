"""Build a volume of the house series *Learning to Pray With* from its
manuscript: Volume 1 is *Learning to Pray with George Müller*, Volume 2
*Learning to Pray with Hudson Taylor*, Volume 3 *Learning to Pray with
Andrew Murray*, Volume 4 *Learning to Pray with Susanna Wesley*, Volume 5
*Learning to Pray with E. M. Bounds*, Volume 6 *Learning to Pray with Praying
Hyde*.

A series for adults in which each volume follows one great man or woman of
prayer through their whole life and lets them speak in their own words. Volume 1
is an Introduction, twenty chapters in four parts (Foundations, The Life
of Faith, The Disciplines That Sustained Him, Persevering to the End), a
Conclusion and two appendices (a timeline and the sources). Every chapter opens
with a scene from Müller's life, gives the background, draws three lessons
under "What Was Happening", and ends with the same five sections
(``REQUIRED``).

Müller and his biographer A. T. Pierson are quoted from their public-domain
works (the *Narrative*, *The Life of Trust*, *Answers to Prayer* and Pierson's
*George Müller of Bristol*, all in the library). Stories that reach us only
through later retellings, such as the fog off Newfoundland, are told as such.
Scripture is quoted from the Open Word Bible (OWB), Balanced edition (CC0),
each quotation checked against ``data/bible/owb-en-b.json.gz``.

The prose is committed as Markdown under
``data/learning-to-pray-with/<slug>.md`` (Ochorus's own writing, nothing
fetched) in the closed Markdown subset of ``build_rooted.parse``, plus one
extension: a ``#### `` line is a sub-heading (``<h3>``) under a ``### ``
section (``<h2>``).

Fixture-driven: ``seed_books`` creates the book on the next deploy from
``fixtures/content/books/<slug>.en.json``. Idempotent. The series row lives in
``fixtures/content/series.json``.

Volume 2 follows the same shape in five parts (named in its Introduction) and
quotes Taylor from *A Retrospect* and his 1869 letter on the exchanged life,
with the early CIM histories (Broomhall 1915, Guinness) and Howard Taylor's
*Growth of a Soul* (1911) for the rest; later retellings (the praise meeting
for the Seventy, the Hundred's large gifts) are told as such.

Volume 3 follows the same shape in five parts (named in its Introduction) and
quotes Murray from his own books in the library (*Abide in Christ*, *With
Christ in the School of Prayer*, *Humility*, *Absolute Surrender*, *Waiting on
God*, *The Ministry of Intercession*) and his life from J. du Plessis's *The
Life of Andrew Murray of South Africa* (1919); details the sources do not
record word for word are told with care.

Volume 4 follows the same shape in five parts (named in its Introduction) and
quotes Susanna Wesley from her letters as printed in Eliza Clarke's *Susanna
Wesley* (1886) and from John Wesley's *Journal* (both in the library); family
traditions (the apron, the 1702 separation, the Maxfield story) are told as
such, and Clarke's misprinted date for the February 1725 letter is corrected.

Volume 5 follows the same shape in five parts (named in its Introduction) and
quotes Bounds from his own books in the library (*Power Through Prayer*,
*Purpose in Prayer*, *Prayer and Praying Men*, *The Possibilities*, *Reality*,
*Essentials* and *Necessity of Prayer*); his life comes from Homer W. Hodge's
introductions (1920, 1921) and Claude Chilton's foreword (1929). Details
known only from later biographers (California, Franklin, his sons' deaths)
are told as later accounts, and his Confederate service is named plainly.

Volume 6 follows John Hyde in five parts (named in its Introduction). His life
and words come from Francis McGaw's *Praying Hyde* (1923), the reminiscences of
Pengwern Jones and R. McCheyne Paterson collected by E. G. Carré (1923),
Griswold's 1912 obituary and J. Wilbur Chapman (1917), cross-checked against the
library's *Portraits of Courage* biography. The soul-a-day figures, the thirty
days and the "moved heart" are told as memories, and he dies at Northampton,
not Clifton Springs.

Volume 7 follows the same shape in five parts (named in its Introduction) and
quotes Mary Slessor from her letters as W. P. Livingstone printed them (*Mary
Slessor of Calabar*, 1916), with Mary Kingsley's eyewitness account (*Travels
in West Africa*, 1897). Sayings that later books put in her mouth ("God and one
are always a majority") are not used as hers, and the book says plainly that
she did not end twin-killing on her own.

    DJANGO_DEBUG=true uv run python manage.py build_learning_to_pray 1
    DJANGO_DEBUG=true uv run python manage.py build_learning_to_pray 2
    DJANGO_DEBUG=true uv run python manage.py build_learning_to_pray 3
    DJANGO_DEBUG=true uv run python manage.py build_learning_to_pray 4
    DJANGO_DEBUG=true uv run python manage.py build_learning_to_pray 5
    DJANGO_DEBUG=true uv run python manage.py build_learning_to_pray 6
    DJANGO_DEBUG=true uv run python manage.py build_learning_to_pray 7
"""

from __future__ import annotations

import re

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from library import covers, english_audit
from library.content_fixtures import book_sort_order
from library.corrections import settled_chapter_body
from library.ingest import clean_fragment, word_count
from library.management.commands.build_faithful_with_little import ATTRIBUTION
from library.management.commands.build_rooted import AUTHOR_SLUG, DATA_DIR, parse
from library.models import Author, Book, Chapter, Series
from library.quote_marks import convert

SERIES_SLUG = "learning-to-pray-with"
SERIES_DIR = DATA_DIR / SERIES_SLUG
CHAPTERS = 20
APPENDICES = 2

# The sections every chapter carries; a chapter missing one is a broken page.
REQUIRED = ("Then and Now", "A Prayer", "For Reflection or Discussion")
# The week's practice is named in its heading: "Practice This Week: Pray a Promise".
REQUIRED_OPENINGS = ("Practice This Week: ",)
# The lesson section ("What Was Happening", in a few chapters named for its
# place) teaches three lessons, each under its own sub-heading.
LESSONS = 3

# A ``#### `` line, which ``parse`` would refuse, travels through it as a
# marked paragraph and comes out as an <h3>.
_H3_MARK = "§H3§ "
_H3_PARA = re.compile(rf"<p>{_H3_MARK}(.+?)</p>")

#: The cover's kicker over each volume's name (the `papercut` layout, 2026-12-06):
#: the series, set small above "George Müller".
SERIES_KICKER = "Learning to Pray with"

VOLUMES: dict[int, dict[str, object]] = {
    1: {
        "slug": "learning-to-pray-with-george-muller",
        "book": {
            "publication_year": 2026,
            "title": "Learning to Pray with George Müller",
            "subtitle": "Twenty lessons from a life of answered prayer",
            "cover_title": "George Müller",
            "cover_byline": SERIES_KICKER,
            "cover_url": "/covers/art/learning-to-pray-with-george-muller.jpg",
            "cover_color": covers.ink_safe("#3a2f24"),  # a Bristol stone brown
            "description": (
                "Learn to pray by walking with George Müller, who cared for more than ten "
                "thousand orphans in Bristol without ever asking anyone but God for help. "
                "Twenty chapters follow his life from a prayer meeting in Halle to his last "
                "evening on Ashley Down: the empty orphan house, daily bread, telling no one "
                "but God, the first business of the day, the broken boiler, praying for friends "
                "for decades, and grief held in faith. Each chapter ends with a practice for "
                "the week, a prayer and questions."
            ),
            "about_html": (
                "<p>In November 1825 a restless, dishonest young student in Halle went with a "
                "friend to a prayer meeting in a private house. He had never seen anyone kneel "
                "to pray. That evening he did, and he spent the next seventy-two years learning "
                "to pray. George Müller went on to care for more than ten thousand orphans in "
                "Bristol without ever asking anyone but God for the money, and he wrote down "
                "what he asked and what God gave. This book invites you to learn alongside him. "
                "It is Volume 1 of Learning to Pray With, an Ochorus series in which each book "
                "walks with one great man or woman of prayer.</p>"
                "<p>Its twenty chapters move in four parts. Foundations shows how Müller learned "
                "to pray: his conversion, his discovery of the Bible, his decision to depend on "
                "God alone and the beginning of the orphan work. The Life of Faith follows the "
                "lean years, when the children were fed one meal at a time. The Disciplines That "
                "Sustained Him looks at the habits behind the answers: meditating on Scripture "
                "before praying, seeking God's will, praying for people by name and his five "
                "conditions of prevailing prayer. Persevering to the End follows him through "
                "giving, grief, bold faith, old age and death.</p>"
                "<p>Every chapter opens with a scene from Müller's life, draws out three lessons, "
                "brings them into the reader's own life, and ends with a practice for the week, "
                "a written prayer and five questions for reflection or discussion. Müller and "
                "his biographer A. T. Pierson are quoted from their own writings, and stories "
                "that come to us only through later retellings are told as such. A timeline and "
                "a list of sources are at the back. Scripture is quoted from the Open Word Bible "
                "(OWB), Balanced edition, which is dedicated to the public domain.</p>"
            ),
            "qa": [
                {
                    "question": "What is Learning to Pray with George Müller about?",
                    "answer": "How George Müller learned to pray, and how we can learn from him. Twenty chapters follow his life from his conversion in 1825 to his death in 1898 and draw lessons on specific prayer, praying God's promises, daily dependence, meditating on Scripture before praying, seeking God's will, praying for others by name, giving, grief and persevering to the end.",
                },
                {
                    "question": "What is the Learning to Pray With series?",
                    "answer": "A series of books on prayer, each built around one great man or woman of prayer. Each book follows one life from beginning to end, lets the person speak in their own words, and turns what they learned into practices for today. This first volume walks with George Müller.",
                },
                {
                    "question": "How is each chapter laid out?",
                    "answer": "Each chapter opens with a scene from Müller's life and its background, draws out three lessons under What Was Happening, brings them into the present in Then and Now, and ends with a practice for the week, a written prayer and five questions for reflection or discussion.",
                },
                {
                    "question": "How should I read it?",
                    "answer": "One chapter a week works best. Read the chapter early in the week, do the practice each day, and come back to the questions at the end of the week. The book asks you to keep a prayer journal from the first chapter, writing down what you ask and what God does.",
                },
                {
                    "question": "Can I read it with a small group?",
                    "answer": "Yes. The five questions at the end of every chapter are written to start a conversation, and the weekly practices can be shared and reported on when the group meets.",
                },
                {
                    "question": "Are the stories about Müller true?",
                    "answer": "Wherever possible Müller speaks for himself, from his own Narrative and from Pierson's 1899 biography. A few popular stories, such as the fog that lifted at sea, come to us only through later retellings, and the book says so plainly when it tells them.",
                },
                {
                    "question": "Which Bible translation does it use?",
                    "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Where Müller quotes Scripture in his own words, his wording is kept.",
                },
            ],
        },
    },
    2: {
        "slug": "learning-to-pray-with-hudson-taylor",
        "book": {
            "publication_year": 2026,
            "title": "Learning to Pray with Hudson Taylor",
            "subtitle": "Twenty lessons from a life of faith in China",
            "cover_title": "Hudson Taylor",
            "cover_byline": SERIES_KICKER,
            "cover_url": "/covers/art/learning-to-pray-with-hudson-taylor.jpg",
            "cover_color": covers.ink_safe("#2a2433"),  # river water before dawn
            "description": (
                "Learn to pray by walking with Hudson Taylor, who founded the China Inland "
                "Mission and asked no one but God for its workers and its money. Twenty "
                "chapters follow his life from his mother's prayer behind a locked door to his "
                "last days in Changsha: the last half-crown, the becalmed ship, one solitary "
                "cash, the surrender on Brighton beach, the exchanged life, a summer of graves "
                "and praying for the Seventy and the Hundred. Each chapter ends with a practice "
                "for the week, a prayer and questions."
            ),
            "about_html": (
                "<p>One June afternoon in 1849, a mother far from home locked herself "
                "in a room and resolved not to leave it until God answered her prayers for her "
                "son. That same afternoon, in Barnsley, seventeen-year-old Hudson Taylor picked up "
                "a gospel tract and came to faith in Christ. He spent the rest of his life "
                "learning “to move man, through God, by prayer alone,” and the China "
                "Inland Mission he founded grew to hundreds of workers without ever asking anyone "
                "but God for help. This book invites you to learn alongside him. It is Volume 2 "
                "of Learning to Pray With, an Ochorus series in which each book walks with one "
                "great man or woman of prayer.</p>"
                "<p>Its twenty chapters move in five parts. Learning at Home follows his "
                "conversion, his surrender and his early tests of faith in Hull and London. "
                "Learning in China follows the voyage, the lonely first years, the robbery, the "
                "Ningbo convert who asked why he had not come sooner, one solitary cash and his "
                "marriage to Maria Dyer. A Mission Born in Prayer covers his years of burden in "
                "England, the Sunday on Brighton beach and the Lammermuir party. The Secret of "
                "Rest follows the exchanged life of 1869 and the grief of 1870. Enlarging the "
                "Tent follows the appeals for the Eighteen, the Seventy and the Hundred, and his "
                "last years.</p>"
                "<p>Every chapter opens with a scene from Taylor's life, draws out three lessons, "
                "brings them into the reader's own life, and ends with a practice for the week, "
                "a written prayer and five questions for reflection or discussion. Taylor speaks "
                "in his own words from A Retrospect and his letters, and stories that come to us "
                "only through later retellings are told as such. A timeline and a list of "
                "sources are at the back. Scripture is quoted from the Open Word Bible (OWB), "
                "Balanced edition, which is dedicated to the public domain.</p>"
            ),
            "qa": [
                {
                    "question": "What is Learning to Pray with Hudson Taylor about?",
                    "answer": "How Hudson Taylor learned to pray, and how we can learn from him. Twenty chapters follow his life from his conversion in 1849 to his death in 1905 and draw lessons on persevering prayer, surrender, trusting God for daily needs, praying for the lost, making needs known to God alone, resting in Christ, grief, and praying boldly for great things.",
                },
                {
                    "question": "What is the Learning to Pray With series?",
                    "answer": "A series of books on prayer, each built around one great man or woman of prayer. Each book follows one life from beginning to end, lets the person speak in their own words, and turns what they learned into practices for today. This second volume walks with Hudson Taylor; the first walks with George Müller.",
                },
                {
                    "question": "How is each chapter laid out?",
                    "answer": "Each chapter opens with a scene from Taylor's life and its background, draws out three lessons under What Was Happening, brings them into the present in Then and Now, and ends with a practice for the week, a written prayer and five questions for reflection or discussion.",
                },
                {
                    "question": "How should I read it?",
                    "answer": "One chapter a week works best. Read the chapter early in the week, do the practice each day, and come back to the questions at the end of the week. Keeping a prayer journal alongside the book will help you see God's answers over the twenty weeks.",
                },
                {
                    "question": "Can I read it with a small group?",
                    "answer": "Yes. The five questions at the end of every chapter are written to start a conversation, and the weekly practices can be shared and reported on when the group meets.",
                },
                {
                    "question": "Are the stories about Taylor true?",
                    "answer": "Wherever possible Taylor speaks for himself, from A Retrospect and his letters, with help from early public-domain histories of the China Inland Mission. A few popular stories, such as the praise meeting before the Seventy arrived, come to us only through later retellings, and the book says so plainly when it tells them.",
                },
                {
                    "question": "Which Bible translation does it use?",
                    "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Where Taylor quotes Scripture in his own words, his wording is kept.",
                },
            ],
        },
    },
    3: {
        "slug": "learning-to-pray-with-andrew-murray",
        "book": {
            "publication_year": 2026,
            "title": "Learning to Pray with Andrew Murray",
            "subtitle": "Twenty lessons from a lifetime in the school of prayer",
            "cover_title": "Andrew Murray",
            "cover_byline": SERIES_KICKER,
            "cover_url": "/covers/art/learning-to-pray-with-andrew-murray.jpg",
            "cover_color": covers.ink_safe("#24302a"),  # Wellington's mountains before sunrise
            "description": (
                "Learn to pray by walking with Andrew Murray, the South African pastor who "
                "wrote With Christ in the School of Prayer and Abide in Christ. Twenty chapters "
                "follow his life from his father's Friday evenings of prayer in Graaff-Reinet to "
                "his last days in Wellington: the revival he tried to stop, the years he lost "
                "his voice, the school of prayer, humility, absolute surrender, waiting on God "
                "and the sin of prayerlessness. Each chapter ends with a practice for the week, "
                "a prayer and questions."
            ),
            "about_html": (
                "<p>On Friday evenings in Graaff-Reinet, a Scottish minister shut himself in "
                "his study to plead with God for revival, and his children stood outside the "
                "door and listened. One of them, Andrew Murray, grew up to become one of the "
                "best-loved teachers of prayer the church has known. He led a revival he had "
                "first tried to stop, lost his voice for two years, wrote With Christ in the "
                "School of Prayer, and at eighty-three urged a gathering of ministers to repent "
                "of the sin of prayerlessness. When he died in 1917, his biographer wrote that "
                "he was gone, praying. This book invites you to learn alongside him. It is "
                "Volume 3 of Learning to Pray With, an Ochorus series in which each book walks "
                "with one great man or woman of prayer.</p>"
                "<p>Its twenty chapters move in five parts. A Home of Prayer follows his "
                "childhood, his school years in Aberdeen, his new birth in Utrecht and his first "
                "lonely years on the frontier. Revival follows his marriage, the Worcester "
                "conference of 1860, the revival in the prayer meetings and Abide in Christ. The "
                "School of Suffering follows him to Wellington and through the silent years and "
                "his healing. The School of Prayer opens his best-known book, from the secret "
                "place to praying in Jesus' name, and ends with humility. Abiding to the End "
                "follows absolute surrender, waiting on God, the ministry of intercession and "
                "his last years.</p>"
                "<p>Every chapter opens with a scene from Murray's life, draws out three lessons, "
                "brings them into the reader's own life, and ends with a practice for the week, "
                "a written prayer and five questions for reflection or discussion. Murray speaks "
                "in his own words from his books, and his life is told from J. du Plessis's 1919 "
                "biography. A timeline and a list of sources are at the back. Scripture is quoted "
                "from the Open Word Bible (OWB), Balanced edition, which is dedicated to the "
                "public domain.</p>"
            ),
            "qa": [
                {
                    "question": "What is Learning to Pray with Andrew Murray about?",
                    "answer": "How Andrew Murray learned to pray, and how we can learn from him. Twenty chapters follow his life from his boyhood in Graaff-Reinet in the 1830s to his death in Wellington in 1917 and draw lessons on praying families, revival, abiding in Christ, praying for workers, suffering, the secret place, faith, praying in Jesus' name, humility, surrender, waiting on God, intercession and finishing well.",
                },
                {
                    "question": "What is the Learning to Pray With series?",
                    "answer": "A series of books on prayer, each built around one great man or woman of prayer. Each book follows one life from beginning to end, lets the person speak in their own words, and turns what they learned into practices for today. This third volume walks with Andrew Murray.",
                },
                {
                    "question": "How is each chapter laid out?",
                    "answer": "Each chapter opens with a scene from Murray's life and its background, draws out three lessons under What Was Happening, brings them into the present in Then and Now, and ends with a practice for the week, a written prayer and five questions for reflection or discussion.",
                },
                {
                    "question": "How should I read it?",
                    "answer": "One chapter a week works best. Read the chapter early in the week, do the practice each day, and come back to the questions at the end of the week. Murray's own books are free to read for anyone who wants to go further.",
                },
                {
                    "question": "Can I read it with a small group?",
                    "answer": "Yes. The five questions at the end of every chapter are written to start a conversation, and the weekly practices can be shared and reported on when the group meets.",
                },
                {
                    "question": "Are the stories about Murray true?",
                    "answer": "Murray speaks for himself from his own books, and the story of his life comes from J. du Plessis's biography of 1919, written by a younger colleague with access to his letters. Where the sources do not record a detail word for word, the book says so and tells it with care.",
                },
                {
                    "question": "Which Bible translation does it use?",
                    "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Where Murray quotes Scripture in his own words, his wording is kept.",
                },
            ],
        },
    },
    4: {
        "slug": "learning-to-pray-with-susanna-wesley",
        "book": {
            "publication_year": 2026,
            "title": "Learning to Pray with Susanna Wesley",
            "subtitle": "Twenty lessons from a life of prayer in a crowded house",
            "cover_title": "Susanna Wesley",
            "cover_byline": SERIES_KICKER,
            "cover_url": "/covers/art/learning-to-pray-with-susanna-wesley.jpg",
            "cover_color": covers.ink_safe("#2e2a33"),  # Epworth rectory at dusk, one window lit
            "description": (
                "Learn to pray by walking with Susanna Wesley, the mother of John and Charles "
                "Wesley, who found time for God in a crowded, poor and often troubled rectory. "
                "Twenty chapters follow her life from her father's house in London to her "
                "deathbed at the Foundery: the fire at Epworth, an hour with each child, the "
                "kitchen meetings, her letters to her sons, years of sorrow and dryness, and a "
                "new assurance at seventy. Each chapter ends with a practice, a prayer and "
                "questions."
            ),
            "about_html": (
                "<p>In a rectory in the Lincolnshire marshes, a mother of nineteen children "
                "kept her hours of prayer in the middle of a crowded, poor and often unhappy "
                "household. Susanna Wesley taught her children to pray before they could "
                "kneel, gave each of them an evening alone with her every week, and filled her "
                "kitchen with two hundred neighbors on Sunday nights. Her sons John and Charles "
                "would help to change a nation, but she learned to pray long before they did, "
                "and she was still learning at seventy. This book invites you to learn alongside "
                "her. It is Volume 4 of Learning to Pray With, an Ochorus series in which each "
                "book walks with one great man or woman of prayer.</p>"
                "<p>Its twenty chapters move in five parts. A Daughter of Spital Yard follows her "
                "girlhood in London, the rule she made for her time, her first years of marriage "
                "and her children's first prayers. Through Fire and Prison follows a quarrel of "
                "conscience, her husband's imprisonment, her letters to her eldest son and the "
                "fire that destroyed the rectory. Praying for More follows a missionary story, "
                "an evening with each child and the kitchen meetings. The Long Night follows her "
                "sorrows over her daughters, her counsel to John, a season of dryness and her "
                "husband's death. Light at Evening follows her last years in London, her new "
                "assurance and her death.</p>"
                "<p>Every chapter opens with a scene from Susanna's life, draws out three "
                "lessons, brings them into the reader's own life, and ends with a practice for "
                "the week, a written prayer and five questions for reflection or discussion. "
                "Susanna speaks in her own words from her letters, and her life is told from "
                "Eliza Clarke's 1886 biography and John Wesley's Journal. A timeline and a list "
                "of sources are at the back. Scripture is quoted from the Open Word Bible (OWB), "
                "Balanced edition, which is dedicated to the public domain.</p>"
            ),
            "qa": [
                {
                    "question": "What is Learning to Pray with Susanna Wesley about?",
                    "answer": "How Susanna Wesley learned to pray, and how we can learn from her. Twenty chapters follow her life from her girlhood in London in the 1670s to her death at the Foundery in 1742 and draw lessons on a rule of life, teaching children to pray, praying through poverty and fire, praying for each person by name, opening the home, grief, spiritual dryness, letting go, assurance and finishing with praise.",
                },
                {
                    "question": "What is the Learning to Pray With series?",
                    "answer": "A series of books on prayer, each built around one great man or woman of prayer. Each book follows one life from beginning to end, lets the person speak in their own words, and turns what they learned into practices for today. This fourth volume walks with Susanna Wesley.",
                },
                {
                    "question": "How is each chapter laid out?",
                    "answer": "Each chapter opens with a scene from Susanna's life and its background, draws out three lessons under What Was Happening, brings them into the present in Then and Now, and ends with a practice for the week, a written prayer and five questions for reflection or discussion.",
                },
                {
                    "question": "How should I read it?",
                    "answer": "One chapter a week works best. Read the chapter early in the week, do the practice each day, and come back to the questions at the end of the week. Susanna's letters are free to read in Eliza Clarke's biography for anyone who wants to go further.",
                },
                {
                    "question": "Can I read it with a small group?",
                    "answer": "Yes. The five questions at the end of every chapter are written to start a conversation, and the weekly practices can be shared and reported on when the group meets.",
                },
                {
                    "question": "Are the stories about Susanna Wesley true?",
                    "answer": "Susanna speaks for herself from her letters, which her children kept, and the story of her life comes from Eliza Clarke's biography of 1886 and John Wesley's Journal. A few well-known family stories, such as her praying with her apron over her head, come only from later tradition, and the book says so plainly when it tells them.",
                },
                {
                    "question": "Which Bible translation does it use?",
                    "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Where Susanna or her sons quote Scripture in their own words, their wording is kept.",
                },
            ],
        },
    },
    5: {
        "slug": "learning-to-pray-with-e-m-bounds",
        "book": {
            "publication_year": 2026,
            "title": "Learning to Pray with E. M. Bounds",
            "subtitle": "Twenty lessons from a life given to the business of praying",
            # The papercut layout sets the name under the series; the no-break
            # space keeps the initials together when the name wraps.
            "cover_title": "E.\u00a0M. Bounds",
            "cover_byline": SERIES_KICKER,
            "cover_url": "/covers/art/learning-to-pray-with-e-m-bounds.jpg",
            "cover_color": covers.ink_safe("#1f2a36"),  # a lamp in a window before dawn
            "description": (
                "Learn to pray by walking with E. M. Bounds, the Missouri lawyer, prisoner of "
                "war, chaplain, pastor and editor who spent his last years rising at four in the "
                "morning to pray. Twenty chapters follow his life from the frontier to a quiet "
                "house in Washington, Georgia: a call to preach, a refused oath, a ruined town, "
                "grief, obscurity, much time with God, and books that were published only after "
                "he died. Each chapter ends with a practice, a prayer and questions."
            ),
            "about_html": (
                "<p>In a small town in Georgia, an old man rose at four o'clock every morning to "
                "pray, and then sat down to write about prayer. Few people outside his church knew "
                "his name. E. M. Bounds had been a lawyer, a prisoner of war, an army chaplain, a "
                "city pastor and the editor of a church paper, and he gave his last seventeen "
                "years to what he called the business of praying. Only one of his books on "
                "prayer was published while he lived; today they are read all over the world. "
                "This book invites you to learn alongside him. It is Volume 5 of Learning to "
                "Pray With, an Ochorus series in which each book walks with one great man or "
                "woman of prayer.</p>"
                "<p>Its twenty chapters move in five parts. A Frontier and a War follows his "
                "boyhood in Missouri, his years as a young lawyer, his call to preach, the oath "
                "he would not take and his service as a chaplain. Rebuilding on Our Knees follows "
                "a small prayer meeting in a ruined town, his city pulpits, his first marriage "
                "and its grief, a second family and the editor's desk. The Business of Praying "
                "follows his move into obscurity and the habits he built there: early rising, "
                "much time with God, praying the promises and never giving up. A Voice for a "
                "Praying Church follows the three great burdens of his books: prayer for those "
                "who lead, prayer joined to a holy life, and tears for the lost. Ready When He Is "
                "Ready follows his last years, his death and the books that outlived him.</p>"
                "<p>Every chapter opens with a scene from Bounds's life, draws out three lessons, "
                "brings them into the reader's own life, and ends with a practice for the week, a "
                "written prayer and five questions for reflection or discussion. Bounds speaks in "
                "his own words from his books, and his life is told from the memories of Homer W. "
                "Hodge and Claude Chilton, who knew him. A timeline and a list of sources are at "
                "the back. Scripture is quoted from the Open Word Bible (OWB), Balanced edition, "
                "which is dedicated to the public domain.</p>"
            ),
            "qa": [
                {
                    "question": "What is Learning to Pray with E. M. Bounds about?",
                    "answer": "How E. M. Bounds learned to pray, and how we can learn from him. Twenty chapters follow his life from his birth in Missouri in 1835 to his death in Georgia in 1913 and draw lessons on surrender, prayer in trouble, praying for those who lead, the family altar, early rising, much time with God, pleading the promises, persistence, holy living, praying for the lost and finishing well.",
                },
                {
                    "question": "What is the Learning to Pray With series?",
                    "answer": "A series of books on prayer, each built around one great man or woman of prayer. Each book follows one life from beginning to end, lets the person speak in their own words, and turns what they learned into practices for today. This fifth volume walks with E. M. Bounds.",
                },
                {
                    "question": "How is each chapter laid out?",
                    "answer": "Each chapter opens with a scene from Bounds's life and its background, draws out three lessons under What Was Happening, brings them into the present in Then and Now, and ends with a practice for the week, a written prayer and five questions for reflection or discussion.",
                },
                {
                    "question": "How should I read it?",
                    "answer": "One chapter a week works best. Read the chapter early in the week, do the practice each day, and come back to the questions at the end of the week. Bounds's own books on prayer are free to read for anyone who wants to go further.",
                },
                {
                    "question": "Can I read it with a small group?",
                    "answer": "Yes. The five questions at the end of every chapter are written to start a conversation, and the weekly practices can be shared and reported on when the group meets.",
                },
                {
                    "question": "Are the stories about E. M. Bounds true?",
                    "answer": "Bounds speaks for himself from his books, and the story of his life comes from Homer W. Hodge and Claude Chilton, who knew him and wrote about him soon after his death. A few details, such as his journey to California and his wound at Franklin, come only from later biographers, and the book says so plainly when it tells them.",
                },
                {
                    "question": "Which Bible translation does it use?",
                    "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Where Bounds quotes Scripture in his own words, his wording is kept.",
                },
            ],
        },
    },
    6: {
        "slug": "learning-to-pray-with-praying-hyde",
        "book": {
            "publication_year": 2026,
            "title": "Learning to Pray with Praying Hyde",
            "subtitle": "Twenty lessons from a life of prayer in the Punjab",
            "cover_title": "Praying Hyde",
            "cover_byline": SERIES_KICKER,
            "cover_url": "/covers/art/learning-to-pray-with-praying-hyde.jpg",
            "cover_color": covers.ink_safe("#2a2418"),  # a lamp in a mud-walled room at night
            "description": (
                "Learn to pray by walking with John Hyde, the slow-spoken, half-deaf American "
                "missionary whom his friends in India called Praying Hyde. Twenty chapters follow "
                "his life from a minister's home in Illinois to the villages of the Punjab: a "
                "settled call, a stinging letter, ten slow years, a prayer union, the prayer room "
                "at Sialkot, souls named one by one, the garment of praise, and a death full of "
                "thanksgiving. Each chapter ends with a practice, a prayer and questions."
            ),
            "about_html": (
                "<p>At the conventions in Sialkot, in the Punjab, a tall American missionary "
                "spent whole nights on his face in a room set apart for prayer. He was slow of "
                "speech, partly deaf and shy, and for his first ten years in India his work "
                "seemed to bear little fruit. Yet his friends came to call him Praying Hyde, and "
                "his prayers for people by name changed lives across the Punjab. This book "
                "invites you to learn to pray alongside him. It is Volume 6 of Learning to Pray "
                "With, an Ochorus series in which each book walks with one great man or woman "
                "of prayer.</p>"
                "<p>Its twenty chapters move in five parts. Called on His Knees follows a "
                "father's prayer for workers, a call settled in prayer, a letter on the ship and "
                "a sin that had not been taken away. The Slow Years follows a decade of quiet "
                "work and a small prayer union with a half-hour rule. The Prayer Room follows the "
                "Sialkot conventions, where Hyde learned to put the Holy Spirit first and to "
                "carry the burden of souls. Souls and Praise follows the years of fruit around "
                "Moga: the one who was missing, a rebuke in the middle of a prayer, the garment "
                "of praise and a prodigal's tears. Victory follows him to the cross, through "
                "his last week of intercession in England and to a death full of praise.</p>"
                "<p>Every chapter opens with a scene from Hyde's life, draws out three lessons, "
                "brings them into the reader's own life, and ends with a practice for the week, a "
                "written prayer and five questions for reflection or discussion. Hyde and his "
                "friends speak in their own words from the memoirs of Francis McGaw, Pengwern "
                "Jones and R. McCheyne Paterson, who knew him. A timeline and a list of sources "
                "are at the back. Scripture is quoted from the Open Word Bible (OWB), Balanced "
                "edition, which is dedicated to the public domain.</p>"
            ),
            "qa": [
                {
                    "question": "What is Learning to Pray with Praying Hyde about?",
                    "answer": "How John Hyde learned to pray, and how we can learn from him. Twenty chapters follow his life from his birth in Illinois in 1865 to his death in Massachusetts in 1912 and draw lessons on praying for workers, settling a call in prayer, dealing with sin, slow years, the Holy Spirit's leading, intercession behind the scenes, praying for people by name, thanksgiving, the cross and dying well.",
                },
                {
                    "question": "What is the Learning to Pray With series?",
                    "answer": "A series of books on prayer, each built around one great man or woman of prayer. Each book follows one life from beginning to end, lets the person speak in their own words, and turns what they learned into practices for today. This sixth volume walks with John Hyde.",
                },
                {
                    "question": "How is each chapter laid out?",
                    "answer": "Each chapter opens with a scene from Hyde's life and its background, draws out three lessons under What Was Happening, brings them into the present in Then and Now, and ends with a practice for the week, a written prayer and five questions for reflection or discussion.",
                },
                {
                    "question": "How should I read it?",
                    "answer": "One chapter a week works best. Read the chapter early in the week, do the practice each day, and come back to the questions at the end of the week. A full biography of Hyde is free to read for anyone who wants to know more of his story.",
                },
                {
                    "question": "Can I read it with a small group?",
                    "answer": "Yes. The five questions at the end of every chapter are written to start a conversation, and the weekly practices can be shared and reported on when the group meets.",
                },
                {
                    "question": "Are the stories about Praying Hyde true?",
                    "answer": "They come from the memoirs of friends who knew him, Francis McGaw, Pengwern Jones and R. McCheyne Paterson, and from records of his church. Some famous details, such as the soul a day and the doctor who found his heart moved, rest on a single friend's memory, and the book says so plainly. It also corrects the common mistake that he died at Clifton Springs.",
                },
                {
                    "question": "Which Bible translation does it use?",
                    "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Where Hyde or his friends quote Scripture in their own words, their wording is kept.",
                },
            ],
        },
    },
    7: {
        "slug": "learning-to-pray-with-mary-slessor",
        "book": {
            "publication_year": 2026,
            "title": "Learning to Pray with Mary Slessor",
            "subtitle": "Twenty lessons from a life of answered prayer",
            "cover_title": "Mary Slessor",
            "cover_byline": SERIES_KICKER,
            "cover_url": "/covers/art/learning-to-pray-with-mary-slessor.jpg",
            "cover_color": covers.ink_safe("#22301f"),  # a lamp-lit mission house in the forest
            "description": (
                "Learn to pray by walking with Mary Slessor, the Dundee mill girl who became a "
                "missionary in Calabar, in what is now Nigeria, and lived for forty years among "
                "the people of Okoyong and the Enyong Creek. Twenty chapters follow her life from "
                "a drunkard's home to a mud-walled house in the forest: a long prayer for her "
                "father, grief, danger, empty years, twins saved and lost, and a faith she called "
                "one long record of answered prayer. Each chapter ends with a practice, a prayer "
                "and questions."
            ),
            "about_html": (
                "<p>Sitting on a log in a forest clearing, with her rescued children working "
                "around her and nothing in the house but breakfast, an old Scotswoman wrote that "
                "her life was one long daily, hourly record of answered prayer. Mary Slessor had "
                "been a mill girl in Dundee, the daughter of a drunken father. She spent nearly "
                "forty years in Calabar, in what is now Nigeria, living among the people she "
                "served, standing between them and the poison ordeal, sheltering twins and their "
                "mothers, and talking to her Father in heaven about all of it. This book invites "
                "you to learn alongside her. It is Volume 7 of Learning to Pray With, an Ochorus "
                "series in which each book walks with one great man or woman of prayer.</p>"
                "<p>Its twenty chapters move in five parts. A Weaver's Faith follows her "
                "childhood in Dundee, her conversion, her years at the loom and her call to "
                "Africa. Learning Calabar follows her first years on the coast, the people "
                "praying to a God they did not know, the deaths of her mother and sisters, and "
                "the prayer she asked of her friends. Into Okoyong follows her years alone in the "
                "forest: courage, confrontation, peacemaking and a broken engagement laid on the "
                "altar. Empty Fields follows the long years with little to show. The Pillar Leads "
                "follows her last and most fruitful years along the Enyong Creek, her guidance, "
                "her small prayers and her death.</p>"
                "<p>Every chapter opens with a scene from her life, draws out three lessons, "
                "brings them into the reader's own life, and ends with a practice for the week, a "
                "written prayer and five questions for reflection or discussion. Mary Slessor "
                "speaks in her own words from the letters W. P. Livingstone printed in 1916, "
                "beside the eyewitness account of Mary Kingsley. A timeline and a list of sources "
                "are at the back. Scripture is quoted from the Open Word Bible (OWB), Balanced "
                "edition, which is dedicated to the public domain.</p>"
            ),
            "qa": [
                {
                    "question": "What is Learning to Pray with Mary Slessor about?",
                    "answer": "How Mary Slessor learned to pray, and how we can learn from her. Twenty chapters follow her life from her birth in Aberdeen in 1848 to her death in Nigeria in 1915 and draw lessons on unanswered prayer, praying at work, asking for prayer, waiting, intercession, grief, courage, peacemaking, surrender, faithfulness in empty years, guidance, small things and finishing well.",
                },
                {
                    "question": "What is the Learning to Pray With series?",
                    "answer": "A series of books on prayer, each built around one great man or woman of prayer. Each book follows one life from beginning to end, lets the person speak in their own words, and turns what they learned into practices for today. This seventh volume walks with Mary Slessor.",
                },
                {
                    "question": "How is each chapter laid out?",
                    "answer": "Each chapter opens with a scene from Mary Slessor's life and its background, draws out three lessons under What Was Happening, brings them into the present in Then and Now, and ends with a practice for the week, a written prayer and five questions for reflection or discussion.",
                },
                {
                    "question": "How should I read it?",
                    "answer": "One chapter a week works best. Read the chapter early in the week, do the practice each day, and come back to the questions at the end of the week. A prayer journal helps, because many of the practices ask you to write down what you pray for and what happens.",
                },
                {
                    "question": "Can I read it with a small group?",
                    "answer": "Yes. The five questions at the end of every chapter are written to start a conversation, and the weekly practices can be shared and reported on when the group meets.",
                },
                {
                    "question": "Are the stories about Mary Slessor true?",
                    "answer": "Mary Slessor speaks for herself from her letters, as W. P. Livingstone printed them in 1916, and Mary Kingsley's account of her visit is an eyewitness record. Sayings that later books attribute to her without a source are not used as hers, and the book says plainly that the killing of twins was banned by the Efik rulers and British consuls before she arrived.",
                },
                {
                    "question": "Which Bible translation does it use?",
                    "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Where Mary Slessor quotes Scripture in her own words, her wording is kept.",
                },
            ],
        },
    },
}


def manuscript_chapters(text: str) -> list[tuple[str, str]]:
    """``parse`` with ``#### `` sub-headings carried through as ``<h3>``."""
    marked = "\n".join(
        _H3_MARK + line[5:] if line.startswith("#### ") else line
        for line in text.splitlines()
    )
    return [
        (title, _H3_PARA.sub(r"<h3>\1</h3>", body)) for title, body in parse(marked)
    ]


def check_shape(chapters: list[tuple[str, str]]) -> None:
    """Introduction, twenty chapters, Conclusion, two appendices — each chapter in full shape."""
    titles = [title for title, _ in chapters]
    if (
        len(titles) != CHAPTERS + 2 + APPENDICES
        or not titles[0].startswith("Introduction")
        or not titles[1 + CHAPTERS].startswith("Conclusion")
        or not all(t.startswith("Appendix") for t in titles[2 + CHAPTERS :])
    ):
        raise CommandError(
            f"manuscript is not Introduction, {CHAPTERS} chapters, Conclusion, {APPENDICES} appendices: {titles}"
        )
    for title, body in chapters:
        if _H3_MARK in body:
            raise CommandError(f"{title!r}: a sub-heading outside its own line.")
    for title, body in chapters[1 : 1 + CHAPTERS]:
        missing = [label for label in REQUIRED if f"<h2>{label}</h2>" not in body]
        missing += [label for label in REQUIRED_OPENINGS if f"<h2>{label}" not in body]
        if body.count("<h3>") < LESSONS:
            missing.append(f"{LESSONS} lessons")
        if missing:
            raise CommandError(f"{title!r}: missing {missing}.")


class Command(BaseCommand):
    help = "Build a volume of Learning to Pray With from its manuscript (dev DB); then serialize the fixture."

    def add_arguments(self, parser):
        parser.add_argument("volume", type=int)

    @transaction.atomic
    def handle(self, *args, **opts):
        volume = opts["volume"]
        if volume not in VOLUMES:
            raise CommandError(f"no volume {volume}; known: {sorted(VOLUMES)}")
        meta = VOLUMES[volume]
        slug = meta["slug"]
        try:
            author = Author.objects.get(slug=AUTHOR_SLUG)
        except Author.DoesNotExist as exc:
            raise CommandError(
                f"author {AUTHOR_SLUG!r} not found — seed authors.json first."
            ) from exc
        try:
            series = Series.objects.get(slug=SERIES_SLUG)
        except Series.DoesNotExist as exc:
            raise CommandError(
                f"series {SERIES_SLUG!r} not found — load series.json first."
            ) from exc

        chapters = manuscript_chapters((SERIES_DIR / f"{slug}.md").read_text())
        check_shape(chapters)

        content = {
            "author": author,
            "attribution": ATTRIBUTION,
            "source_url": "",
            "series": series,
            "series_position": volume,
            **meta["book"],
        }
        book, created = Book.objects.update_or_create(
            slug=slug,
            language="en",
            defaults=content,
            create_defaults={
                **content,
                "source_type": Book.SourceType.PUBLIC_DOMAIN,
                "is_published": True,
                "sort_order": book_sort_order(slug),
            },
        )
        book.chapters.all().delete()

        total = 0
        for order, (title, body) in enumerate(chapters, start=1):
            body, _ = convert(clean_fragment(body), outer_guillemets=False)
            body = settled_chapter_body(slug, order, body)
            title, _ = convert(title, outer_guillemets=False)
            wc = word_count(body)
            total += wc
            Chapter.objects.create(book=book, order=order, title=title, body_html=body)
            self.stdout.write(f"  ch {order}: {title[:56]:56} {wc:>4} words")

        book.refresh_from_db()
        english_audit.report(self, english_audit.audit_book(book), book.slug)
        verb = "Created" if created else "Rebuilt"
        self.stdout.write(
            self.style.SUCCESS(
                f"{verb} {book.title!r} — {book.chapter_count} chapters, {total} words"
            )
        )
