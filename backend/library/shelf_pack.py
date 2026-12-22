"""The packed shelf (``?fields=shelf`` on the book and sermon lists).

The /books and /sermons hubs prerender with their whole list INLINED into the
page (SvelteKit bakes every response a load fetched, so hydration can replay
it), and the list was most of each page: 409 KB of /books' 890 KB and 594 KB
of /sermons' 845 KB (SEO review 2026-12-18). Most of that was repetition —
the same author object on every row (52 preachers over 528 sermons), the same
topic chips, the language and two timestamps on every row — and sermon briefs
far longer than the two lines a shelf row shows.

So the hubs ask for this shape instead: each author and topic ONCE, rows that
name them by slug, and the per-row fields no shelf reads dropped. The frontend
unpacks it back into ordinary cards (``$lib/library-public`` ``unpackShelf``),
so nothing downstream of the load sees a different shape. Every other caller
keeps the plain list.
"""

#: Fields a shelf never reads: the language is the request's, ``updated_at``
#: is the sitemap's (which reads the plain list).
DROPPED = ("language", "updated_at")

#: A sermon row's brief and a preacher's fallback bio show clamped to two
#: lines on the shelf; past this they are bytes nobody sees.
BRIEF_CHARS = 220


def clip(text: str, limit: int = BRIEF_CHARS) -> str:
    """``text`` cut to ``limit`` characters on a word boundary, with an
    ellipsis when anything was cut. Unchanged when it already fits."""
    if not text or len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:—–-")
    return f"{cut}…"


#: Values a row leaves out, named once in ``blank`` instead: most cards have no
#: hook, subtitle, cover title, series or modern edition.
_BLANKS = ("", None, False)


def pack(rows: list[dict], *, clip_fields: tuple[str, ...] = ()) -> dict:
    """Serialized card rows → ``{"authors", "topics", "blank", "items"}``.

    ``authors`` maps slug → the card author (its ``bio`` clipped), ``topics``
    slug → title, and each item carries ``author`` as a slug and ``topics`` as
    a list of slugs. A field whose value is blank ("", null, false) is left out
    of the row and its blank value named once in ``blank`` (a DRF field has one
    type, so one blank per key). Fields in ``clip_fields`` are clipped.
    """
    authors: dict[str, dict] = {}
    topics: dict[str, str] = {}
    blank: dict[str, object] = {}
    items = []
    for row in rows:
        row = {k: v for k, v in row.items() if k not in DROPPED}
        author = row.get("author")
        if isinstance(author, dict):
            slug = author["slug"]
            if slug not in authors:
                a = dict(author)
                if a.get("bio"):
                    a["bio"] = clip(a["bio"])
                authors[slug] = a
            row["author"] = slug
        chips = row.get("topics") or []
        for chip in chips:
            topics.setdefault(chip["slug"], chip["title"])
        row["topics"] = [chip["slug"] for chip in chips]
        for field in clip_fields:
            if row.get(field):
                row[field] = clip(row[field])
        for key, value in list(row.items()):
            if any(value is b or (value == b and type(value) is type(b)) for b in _BLANKS):
                blank.setdefault(key, value)
                del row[key]
        items.append(row)
    return {"authors": authors, "topics": topics, "blank": blank, "items": items}
