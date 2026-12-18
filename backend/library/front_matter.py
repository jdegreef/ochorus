"""Where a book's own text starts: past a leading run of front matter.

The Python twin of the frontend's `$lib/frontMatter` (the book page's "Begin
reading" button). The sitemap asks for it here because its book list carries
no chapter titles: it advertises one chapter per edition, and for ~70 English
classics chapter 1 is a preface, a dedication or Bunyan's apology for his
book, the page least likely to answer a search for the work. Keep the two
patterns in step; `tests_front_matter` runs the frontend test's own cases.

Deliberately narrow, as there: English titles only, never "Introduction"
(usually the author's opening argument in this library), and the WHOLE title
must be front matter.
"""

import re

FRONT_MATTER = re.compile(
    r"^(?:the\s+)?(?:short\s+)?"
    r"(?:(?:author|editor|translator|lecturer|reporter)[’']s\s+)?"
    r"(?:preface|prefatory\s+note|foreword|dedication|epistle\s+dedicatory|"
    r"apology(?:\s+for\s+his\s+book)?|advertisement(?:\s+by\s+the\s+\w+)?|"
    r"(?:an\s+advertisement|(?:the\s+)?epistle)\s+to\s+the\s+reader|to\s+the\s+reader)"
    r"(?:\s+to\s+the\s+(?:reader|\w+\s+edition))?\.?$",
    re.IGNORECASE,
)


def is_front_matter(title: str, language: str) -> bool:
    return language == "en" and bool(FRONT_MATTER.match(title.strip()))


def story_start(chapters, language: str):
    """The order of the first chapter after a leading run of front matter, or
    None when the book opens on its own text (or has nothing after it).
    ``chapters``: ``(order, title)`` pairs in reading order."""
    chapters = list(chapters)
    if not chapters:
        return None
    for order, title in chapters:
        if not is_front_matter(title, language):
            return order if order != chapters[0][0] else None
    return None


def story_starts(language: str) -> dict[str, int]:
    """``{slug: order}`` for the published books in ``language`` whose text
    starts past chapter 1; books that open on their own text are left out.
    One query, over the first few chapters of each book."""
    if language != "en":
        return {}
    from .models import Chapter

    rows = (
        Chapter.objects.filter(
            book__language=language, book__is_published=True, order__lte=6
        )
        .order_by("book__slug", "order")
        .values_list("book__slug", "order", "title")
    )
    by_book: dict[str, list] = {}
    for slug, order, title in rows:
        by_book.setdefault(slug, []).append((order, title))
    starts = {}
    for slug, chapters in by_book.items():
        start = story_start(chapters, language)
        if start is not None:
            starts[slug] = start
    return starts
