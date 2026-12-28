"""Build *Faith at Work through Love: 100 Lessons from John Wesley on the
Christian Life* from its manuscript.

A teaching book for adults on what John Wesley taught: an Introduction, one
hundred short lessons in ten parts (each part opening with its own
introduction), a Conclusion and a guide to Wesley's own works. It has the same
shape as ``build_christ_in_you``: every lesson opens with a verse and ends with
``Today``, ``More Scripture``, a prayer and ``Read next``.

Wesley's works are public domain, so the lessons quote him; his words keep the
spelling and the lower-case pronouns they were printed with. Scripture is quoted
from the Open Word Bible (OWB), Balanced edition (CC0), with pronouns for God
capitalised.

The prose is committed as Markdown at
``data/faith-at-work-through-love/faith-at-work-through-love.md`` (Ochorus's own
writing, nothing fetched) in the closed Markdown subset of
``build_rooted.parse``.

Fixture-driven: ``seed_books`` creates the book on the next deploy from
``fixtures/content/books/faith-at-work-through-love.en.json``. Idempotent.

    DJANGO_DEBUG=true uv run python manage.py build_faith_at_work_through_love
"""

from __future__ import annotations

import re

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from library import english_audit
from library.content_fixtures import book_sort_order
from library.corrections import settled_chapter_body
from library.ingest import clean_fragment, word_count
from library.management.commands.build_faithful_with_little import ATTRIBUTION
from library.management.commands.build_rooted import AUTHOR_SLUG, DATA_DIR, parse
from library.models import Author, Book, Chapter
from library.quote_marks import convert

SLUG = "faith-at-work-through-love"

#: Each part's name and how many lessons it holds, in order.
PARTS: list[tuple[str, int]] = [
    ("Part One: Awake to God", 10),
    ("Part Two: Saved by Faith", 10),
    ("Part Three: Born of God", 10),
    ("Part Four: Prayer and the Means of Grace", 10),
    ("Part Five: Perfect in Love", 10),
    ("Part Six: The Mind of Christ", 10),
    ("Part Seven: Everyday Discipleship", 10),
    ("Part Eight: Money, Work and Mercy", 10),
    ("Part Nine: Evangelism and Mission", 10),
    ("Part Ten: Together to the End", 10),
]
LAST = ("Conclusion: Go On", "Where to Read Next")

#: How every lesson ends; one missing any of these is a broken page.
REQUIRED = ("Today:", "More Scripture", "Prayer:", "Read next")


def outline() -> tuple[list[str], list[dict[str, object]]]:
    """The titles every chapter must open with, and the book's ``parts``."""
    want = ["Introduction: "]
    parts: list[dict[str, object]] = []
    lesson = 0
    for name, count in PARTS:
        parts.append({"title": name, "first_chapter": len(want) + 1})
        want.append(f"Introduction to {name.split(':')[0]}")
        for _ in range(count):
            lesson += 1
            want.append(f"Lesson {lesson}: ")
    parts.append({"title": "Conclusion", "first_chapter": len(want) + 1})
    return [*want, *LAST], parts


BOOK: dict[str, object] = {
    "publication_year": 2026,
    "title": "Faith at Work through Love",
    "subtitle": "100 Lessons from John Wesley on the Christian Life",
    "cover_url": f"/covers/art/{SLUG}.jpg",
    "description": (
        "One hundred short lessons on what John Wesley taught about the Christian life. "
        "They begin with waking up to God and being saved by faith, and go on to the new "
        "birth, prayer, perfect love, the Sermon on the Mount, everyday discipleship, "
        "money and mercy, evangelism and mission, and life together. Each lesson opens "
        "with a verse, quotes Wesley in his own words, and ends with something to do "
        "today, more Scripture and a prayer."
    ),
    "about_html": (
        "<p>John Wesley was pulled from a burning house at the age of five, and he spent "
        "his life going back for other people. He preached in fields and marketplaces for "
        "more than fifty years, gave away nearly everything he earned, and gathered the "
        "poor into small companies that helped one another to heaven. This book sets out "
        "what he taught in one hundred short lessons, each of which can be read in a few "
        "minutes.</p>"
        "<p>The title comes from Galatians 5:6, a verse he loved. The lessons move in ten "
        "parts, and each part has its own introduction. The first three follow the soul as "
        "it wakes, finds Christ by faith and is born of God. The next three take up prayer "
        "and the means of grace, the heart filled with love, and the mind of Christ in the "
        "Sermon on the Mount. Then come everyday discipleship, the use of money and the "
        "works of mercy, and evangelism and mission. The last part is about walking "
        "together to the end of the road.</p>"
        "<p>Wesley speaks for himself in every lesson, in passages from his sermons, "
        "letters, <em>Journal</em> and other works, kept as they were printed. The rest is in "
        "our own words, and each lesson points to where you can read further. Scripture is "
        "quoted from the Open Word Bible (OWB), Balanced edition, which is dedicated to the "
        "public domain.</p>"
    ),
    "qa": [
        {
            "question": "What is Faith at Work through Love about?",
            "answer": "What John Wesley taught about the Christian life. We are saved by faith, as a gift. God then fills the heart with love, and that love goes to work in prayer, holiness, care for the poor and telling others about Christ. One hundred short lessons follow that road from beginning to end.",
        },
        {
            "question": "Did John Wesley write this book?",
            "answer": "No. It is a book about his teaching, but he is quoted in every lesson. The passages come from his sermons, letters, Journal and other works, and they keep the wording and spelling they were printed with. The rest is written in our own words.",
        },
        {
            "question": "Who was John Wesley?",
            "answer": "An English clergyman, born at Epworth in 1703, who found assurance of forgiveness at a meeting in Aldersgate Street in 1738. He preached across Britain and Ireland for more than fifty years, much of the time in the open air, and founded the Methodist societies. He died in London in 1791.",
        },
        {
            "question": "How is each lesson laid out?",
            "answer": "Each lesson opens with a verse and explains one thing that Wesley taught, with a passage in his own words. It ends with something to do today, two more passages of Scripture, a short prayer and a suggestion of what to read next from Wesley.",
        },
        {
            "question": "How should I read it?",
            "answer": "One lesson a day works well and takes a little over three months. Do the one thing the lesson suggests before you go to bed. If a lesson takes hold of you, stay there until you have done what it says. Wesley would also want you to read it with a friend.",
        },
        {
            "question": "What does it cover on mission and evangelism?",
            "answer": "Ten lessons follow Wesley into the fields and the coal villages. They cover his words about the world being his parish, plain speaking, offering Christ, going to those who need you most, facing opposition, and how the gospel spreads from one person to another.",
        },
        {
            "question": "Which Bible translation does it use?",
            "answer": "Every Scripture that opens or closes a lesson is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain. Wesley’s own quotations keep the wording he used.",
        },
    ],
}


def check_shape(chapters: list[tuple[str, str]]) -> None:
    """Every chapter where the outline puts it, and every lesson in full shape."""
    want, _ = outline()
    titles = [title for title, _ in chapters]
    if len(titles) != len(want) or any(
        not title.startswith(opening)
        for title, opening in zip(titles, want, strict=True)
    ):
        raise CommandError(f"manuscript does not follow the outline: {titles}")
    for title, body in chapters:
        if not title.startswith("Lesson "):
            continue
        missing = [label for label in REQUIRED if f"<strong>{label}" not in body]
        if missing or not re.match(r"<blockquote>", body):
            raise CommandError(f"{title!r}: missing {missing or 'its opening verse'}.")


class Command(BaseCommand):
    help = (
        "Build Faith at Work through Love from its manuscript (dev DB); then "
        "serialize the fixture."
    )

    @transaction.atomic
    def handle(self, *args, **opts):
        try:
            author = Author.objects.get(slug=AUTHOR_SLUG)
        except Author.DoesNotExist as exc:
            raise CommandError(
                f"author {AUTHOR_SLUG!r} not found — seed authors.json first."
            ) from exc

        chapters = parse((DATA_DIR / SLUG / f"{SLUG}.md").read_text())
        check_shape(chapters)

        content = {
            "author": author,
            "attribution": ATTRIBUTION,
            "source_url": "",
            "parts": outline()[1],
            **BOOK,
        }
        book, created = Book.objects.update_or_create(
            slug=SLUG,
            language="en",
            defaults=content,
            create_defaults={
                **content,
                "source_type": Book.SourceType.PUBLIC_DOMAIN,
                "is_published": True,
                "sort_order": book_sort_order(SLUG),
            },
        )
        book.chapters.all().delete()

        total = 0
        for order, (title, body) in enumerate(chapters, start=1):
            body, _ = convert(clean_fragment(body), outer_guillemets=False)
            body = settled_chapter_body(SLUG, order, body)
            title, _ = convert(title, outer_guillemets=False)
            total += word_count(body)
            Chapter.objects.create(book=book, order=order, title=title, body_html=body)

        book.refresh_from_db()
        english_audit.report(self, english_audit.audit_book(book), book.slug)
        verb = "Created" if created else "Rebuilt"
        self.stdout.write(
            self.style.SUCCESS(
                f"{verb} {book.title!r} — {book.chapter_count} chapters, {total} words"
            )
        )
