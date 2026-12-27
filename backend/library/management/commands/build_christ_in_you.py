"""Build *Christ in You: 100 Lessons from Watchman Nee on Growing in the
Christian Life* from its manuscript.

A teaching book for adults on what Watchman Nee taught about spiritual growth:
an Introduction, one hundred short lessons in ten parts (each part opening with
its own introduction), a Conclusion and a guide to Nee's own books. Every lesson
opens with a verse and ends with ``Today``, ``More Scripture``, a prayer and
``Read next``.

Nee died in 1972 and his books are still in copyright, so the book explains his
teaching and retells his stories in our own words; it does not reproduce
passages from them. His teaching is stated at full strength, without editorial
caveats (founder's decision, 2026-12-26). Scripture is quoted from the Open Word
Bible (OWB), Balanced edition (CC0), with pronouns for God capitalised.

The prose is committed as Markdown at ``data/christ-in-you/christ-in-you.md``
(Ochorus's own writing, nothing fetched) in the closed Markdown subset of
``build_rooted.parse``.

Fixture-driven: ``seed_books`` creates the book on the next deploy from
``fixtures/content/books/christ-in-you.en.json``. Idempotent.

    DJANGO_DEBUG=true uv run python manage.py build_christ_in_you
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

SLUG = "christ-in-you"

#: Each part's name and how many lessons it holds, in order.
PARTS: list[tuple[str, int]] = [
    ("Part One: What Christ Has Done", 10),
    ("Part Two: The Normal Christian Life", 10),
    ("Part Three: Sit, Walk, Stand", 10),
    ("Part Four: Spirit, Soul and Body", 10),
    ("Part Five: Life in the Spirit", 10),
    ("Part Six: The Way of the Cross", 10),
    ("Part Seven: Changed into His Likeness", 10),
    ("Part Eight: Prayer and the Word", 10),
    ("Part Nine: Everyday Discipleship", 8),
    ("Part Ten: The Church and the Goal", 12),
]
LAST = ("Conclusion: Christ in You", "Where to Read Next")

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
    "title": "Christ in You",
    "subtitle": "100 Lessons from Watchman Nee on Growing in the Christian Life",
    "cover_url": f"/covers/art/{SLUG}.jpg",
    "description": (
        "One hundred short lessons on what Watchman Nee taught about growing in the "
        "Christian life. They begin at the cross, with the blood of Christ and our death "
        "and resurrection with Him, and go on to rest, spirit and soul, life in the "
        "Spirit, the breaking of the outer man, prayer, everyday obedience, the church "
        "and the overcomers. Each lesson opens with a verse and ends with something to do "
        "today, more Scripture and a prayer."
    ),
    "about_html": (
        "<p>Watchman Nee believed that most Christians are working hard at something God "
        "never asked them to do. They are trying to live like Christ, when God’s plan is "
        "that Christ Himself should live in them. This book sets out that message in one "
        "hundred short lessons, each of which can be read in a few minutes.</p>"
        "<p>The lessons move in ten parts, and each part has its own introduction. The "
        "first three follow what Christ has done, the normal Christian life of Romans 6 to "
        "8, and the sitting, walking and standing of Ephesians. The next three take up "
        "spirit, soul and body, life in the Holy Spirit, and the way of the cross, where "
        "the outer man is broken so that the Spirit can be released. Then come God’s "
        "dealings with Abraham, Isaac and Jacob, prayer and the Word, and everyday "
        "discipleship. The last part looks to the church, the overcomers, the coming "
        "kingdom and God’s eternal purpose.</p>"
        "<p>Nee’s more distinctive teachings are here and are stated as strongly as he "
        "stated them: the two trees of Eden, the parting of soul and spirit, the danger of "
        "passivity, authority and submission, and the firstfruits and the harvest. The book "
        "explains his teaching in our own words and retells his stories. It is not one of "
        "his own books, and every lesson points to where you can read further. Scripture is "
        "quoted from the Open Word Bible (OWB), Balanced edition, which is dedicated to the "
        "public domain.</p>"
    ),
    "qa": [
        {
            "question": "What is Christ in You about?",
            "answer": "What Watchman Nee taught about growing in the Christian life. Its center is that Christ Himself lives in the believer, so growth comes from trusting His life within and not from trying harder. One hundred short lessons follow that truth from the cross to prayer, daily obedience, the church and the return of the Lord.",
        },
        {
            "question": "Did Watchman Nee write this book?",
            "answer": "No. It is a book about his teaching, written in our own words, with the stories he told retold. Every lesson ends by pointing to a book where the subject can be followed further, nearly always one of his own, and a guide to his books is at the back.",
        },
        {
            "question": "Who was Watchman Nee?",
            "answer": "A Chinese preacher and teacher, born in 1903, who gave his life to Christ at seventeen, trained workers and helped plant hundreds of churches across China. He was arrested in 1952, was sentenced to fifteen years in 1956, and died in a labor camp in 1972, still confessing Christ.",
        },
        {
            "question": "How is each lesson laid out?",
            "answer": "Each lesson opens with a verse and explains one thing that Nee taught, often through a story he told. It ends with something to do today, two more passages of Scripture, a short prayer and a suggestion for further reading.",
        },
        {
            "question": "How should I read it?",
            "answer": "One lesson a day works well and takes a little over three months. Read the verse slowly, do the one thing the lesson suggests, and pray the prayer. If a lesson stops you, stay with it for a week before you go on.",
        },
        {
            "question": "Which of Nee’s distinctive teachings does it cover?",
            "answer": "Among others: the blood and the cross, knowing and reckoning, spirit, soul and body, the two trees, the danger of passivity, the breaking of the outer man, authority and submission, the church in each city, the overcomers, and the firstfruits and the harvest.",
        },
        {
            "question": "Which Bible translation does it use?",
            "answer": "Every Scripture is quoted from the Open Word Bible (OWB), Balanced edition, a new translation from the Hebrew and Greek that is dedicated to the public domain.",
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
        "Build Christ in You from its manuscript (dev DB); then serialize the fixture."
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
