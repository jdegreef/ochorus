"""The split content-fixture layout (Stage 2 of the fixture architecture).

Content lives under ``library/fixtures/content/`` as one file per WORK, in
natural-key format (no integer pks — see Stage 1 / ``tests_fixture``):

    content/
      authors.json                    all Author rows (low churn, shared)
      series.json                     all Series rows (books join by natural key),
                                      then SeriesTranslations sorted by (series, language)
      books/<slug>.<language>.json    one Book row followed by its Chapters
      sermons/<slug>.<language>.json  one Sermon row
      articles/<slug>.<language>.json one Article row (no author, no chapters)
      plans.json                      Plan rows, each followed by its PlanDays

Why per work: parallel sessions add content constantly; separate files make
concurrent additions conflict-free by construction and diffs reviewable (a new
translation is one new file, not a 300-line splice into a 50 MB tail).

LOAD ORDER MATTERS. Every FK here is NOT NULL, and Django's forward-reference
deferral cannot bridge that — so ``ordered_fixture_paths()`` is the one source
of truth for ordering (authors and series first, then books, sermons, plans) and
``seed_if_empty`` passes ALL files to a single ``loaddata`` call in that order.
Within a book file the Book row precedes its Chapters; within plans.json each
Plan precedes its PlanDays.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

CONTENT_DIR = Path(__file__).resolve().parent / "fixtures" / "content"

AUTHORS_FILE = CONTENT_DIR / "authors.json"
SERIES_FILE = CONTENT_DIR / "series.json"
BOOKS_DIR = CONTENT_DIR / "books"
SERMONS_DIR = CONTENT_DIR / "sermons"
ARTICLES_DIR = CONTENT_DIR / "articles"
PLANS_FILE = CONTENT_DIR / "plans.json"



def render_rows(rows: list[dict]) -> str:
    """Byte-stable Django-fixture formatting: one record per line, indent=1.

    The one copy. `regen_fixture.py`, `normalize_english_fixture` and
    `normalize_quotes.py` each carried this expression, and a fixture writer
    that formats differently from the others rewrites every file it touches —
    turning a two-value repair into a thousand-line diff nobody can review.
    """
    return "[\n" + ",\n".join(json.dumps(r, indent=1, ensure_ascii=False) for r in rows) + "\n]\n"

APP_DIR = Path(__file__).resolve().parent
CONTENT_SOURCES_FILE = APP_DIR / "content_sources.json"


def content_roots() -> list[tuple[str, Path]]:
    """Files and directories holding content that reaches prerendered pages.

    ``(declared name, absolute path)`` pairs. The name is carried rather than
    recomputed from the path because it is what the digest keys on, and the two
    consumers must agree on it exactly — recomputing it made the digest depend
    on where the root happened to live.

    Declared in ``content_sources.json`` rather than here because the web
    build's prebuild gate and render.yaml's buildFilter need the same list, and
    a list that lives in three places drifts. See that file's note.
    """
    roots = json.loads(CONTENT_SOURCES_FILE.read_text())["roots"]
    return [(r, APP_DIR.parent / r) for r in roots]


#: Where the image build stashes the digest so serving it is a file read, not
#: an 88 MB one. Written by ``manage.py content_version --write`` in the
#: Dockerfile; absent outside a built image, where computing it is fine.
BAKED_DIGEST_FILE = APP_DIR.parent / ".content-version"


@lru_cache(maxsize=1)
def content_digest() -> str:
    """A fingerprint of the reader-visible content this build shipped with.

    Published on ``/api/health/`` so the web build can tell whether the API is
    already serving the content it is about to prerender against
    (``frontend/scripts/await-api-release.mjs``).

    Why content and not the git commit: only the API's ``rootDir`` is
    ``backend/``, so Render skips its build when a commit touches nothing there.
    A frontend-only commit therefore deploys the web service ALONE, and the API
    legitimately keeps reporting an older SHA — a build that waited for the SHA
    to match would wait for a deploy that is never coming. The narrower question
    "does the API hold the content I am about to bake into static pages?" always
    has an answer, and for a frontend-only commit the answer is yes, instantly.

    EVERY file under every root in ``content_sources.json``, by sorted relative
    path — deliberately a blunter rule than ``ordered_fixture_paths()``, because
    a JavaScript file has to reproduce it byte for byte. Blunt also means safe:
    a new kind of seed data dropped into one of those roots is covered without
    anyone remembering to widen this.

    The roots are the scope, and they are the same scope render.yaml's
    buildFilter triggers on (pinned by ``tests_fixture``) — so "the gate says
    the API has my content" and "a change here rebuilds the reader" cannot
    disagree.
    """
    # Prefer the value baked at image-build time. /api/health/ is Render's
    # LIVENESS probe, and computing this cold means reading ~90 MB off disk on
    # the first request a fresh container serves — measured at 8s cold against
    # 0.1s warm. A probe that slow is a failed deploy, not a slow endpoint. The
    # baked value cannot go stale: the image's content is immutable, and the
    # file is written from that same content during the build.
    # OBSERVED 2026-09-04 (Tier 2, #1418 -> #1420): the live API, built from
    # main's tip de849200, reported content_version b8ab6ce906715bef, while a
    # clean checkout of that same commit digests to ae3ff9ba6b344368 under BOTH
    # this function (manage.py content_version) and the JS twin
    # (frontend/scripts/await-api-release.mjs) - and the API's value had moved
    # from ae3ff9… to b8ab6c… between 13:05 and 13:20 UTC with no new commit.
    # A frontend-only web build therefore cannot match it and the gate fails
    # after its timeout, while builds that coincide with an API deploy pass.
    # Check the API build log's `content_version --write` line for what the
    # image actually baked, and from which file set.
    if BAKED_DIGEST_FILE.is_file():
        baked = BAKED_DIGEST_FILE.read_text().strip()
        if baked:
            return baked
    return compute_content_digest()


def compute_content_digest() -> str:
    """The digest, computed from the files on disk. See ``content_digest``."""
    h = hashlib.sha256()
    for label, root in sorted(content_roots()):
        if not root.exists():
            continue
        # A root may be a single FILE — `topic_seed.py`, `plan_seed.py`. Those
        # are Python, and a directory of Python is not hashable reproducibly:
        # `__pycache__` appears the moment something imports it, so the API
        # image and the web build would compute different digests for identical
        # content. Naming the file keeps the rule blunt without that trap.
        if root.is_file():
            h.update(label.encode())
            h.update(b"\0")
            h.update(hashlib.sha256(root.read_bytes()).hexdigest().encode())
            h.update(b"\0")
            continue
        for path in sorted(
            (p for p in root.rglob("*") if p.is_file()),
            key=lambda p: p.relative_to(root).as_posix(),
        ):
            h.update(f"{label}/{path.relative_to(root).as_posix()}".encode())
            h.update(b"\0")
            h.update(hashlib.sha256(path.read_bytes()).hexdigest().encode())
            h.update(b"\0")
    return h.hexdigest()[:16]


def work_filename(slug: str, language: str) -> str:
    """``<slug>.<language>.json`` — slugs are [a-z0-9-], so ``.`` is safe."""
    return f"{slug}.{language}.json"


def book_fixture_path(slug: str, language: str) -> Path:
    """The committed fixture file for a book edition (may not exist yet)."""
    return BOOKS_DIR / work_filename(slug, language)


def sermon_fixture_path(slug: str, language: str) -> Path:
    """The committed fixture file for a sermon edition (may not exist yet)."""
    return SERMONS_DIR / work_filename(slug, language)


def article_fixture_path(slug: str, language: str) -> Path:
    """The committed fixture file for an article edition (may not exist yet)."""
    return ARTICLES_DIR / work_filename(slug, language)


def book_editions() -> list[tuple[Path, str, str, dict]]:
    """Every committed book edition as ``(path, slug, language, fields)``.

    "Open the work files and pick the ``library.book`` row out of each" was
    written once per curation script, along with its own way of decoding
    ``<slug>.<language>.json`` — the same drift ``authors_by_slug`` exists to
    stop. The scripts that edit ``cover_url`` all start here.
    """
    editions = []
    for path in sorted(BOOKS_DIR.glob("*.json")):
        slug, language = path.stem.rsplit(".", 1)
        for row in json.loads(path.read_text(encoding="utf-8")):
            if row["model"] == "library.book":
                editions.append((path, slug, language, row["fields"]))
                break
    return editions


@lru_cache(maxsize=1)
def translated_bible_editions() -> frozenset[tuple[str, str]]:
    """``(slug, language)`` of every non-English book of the Bible (series
    ``the-bible``): the Open Word Bible's own text in that language, set by
    ``build_owb_book --language``. Its Scripture chapters are NOT a translation
    of the English edition's — the two are sibling renderings of the Hebrew and
    Greek — so the gates that hold a translation to its English source (markup
    in order, review notes, the verse-consistency ratchet) leave them out. Only
    the introduction and conclusion are translated from the English, and every
    Scripture quotation in them is OWB's own wording (``{{OWB:…}}`` embeds, or
    verbatim from ``owb-<lang>``)."""
    return frozenset(
        (slug, language)
        for _, slug, language, fields in book_editions()
        if language != "en" and fields.get("series") == ["the-bible"]
    )


def book_sort_order(slug: str) -> int:
    """The ``sort_order`` a build command should give the work ``slug``.

    Its committed value if any edition already ships, so a rebuild keeps it;
    otherwise one past the highest committed value. Read from the fixtures,
    never ``Max("sort_order")`` over the dev DB: a fresh worktree's DB may hold
    nothing but the book being built, and max+1 over it ships ``sort_order`` 1
    (the Pensées did).
    """
    orders = {s: f.get("sort_order") or 0 for _, s, _, f in book_editions()}
    if slug in orders:
        return orders[slug]
    return max(orders.values(), default=0) + 1


def persist_fields(path: Path, values: dict[str, str]) -> bool:
    """Rewrite string fields of a work fixture's Book/Sermon row in place,
    returning True if the file changed.

    Textual, not load-modify-dump: the committed files aren't uniformly formatted
    (``regen_fixture`` uses records at column 0 / indent=1; a few are indent=2),
    and re-serialising would rewrite a whole file whose real change is one field,
    making a one-field flip read as a content edit.

    Safe as a whole-file substitution only for keys the row alone carries —
    ``source_type``, ``cover_url``, ``cover_color``; chapters have none of them —
    so exactly one match per key is asserted rather than assumed.

    All substitutions happen in memory and the file is written once, so a key
    that isn't there raises before anything lands: patching cover_url and
    cover_color as two writes could leave a file holding the first and not the
    second.
    """
    original = text = path.read_text(encoding="utf-8")
    for key, value in values.items():
        pattern = rf'("{key}"\s*:\s*)"(?:[^"\\]|\\.)*"'
        text, n = re.subn(pattern, lambda m, v=value: m.group(1) + json.dumps(v), text)
        if n != 1:
            raise ValueError(f"{path.name}: expected exactly one {key}, found {n}")
    if text == original:
        return False
    path.write_text(text, encoding="utf-8")
    return True


def persist_field(path: Path, key: str, value: str) -> bool:
    """One field of ``persist_fields``; True if the file changed."""
    return persist_fields(path, {key: value})


def ordered_fixture_paths() -> list[Path]:
    """Every content fixture file, in the only order loaddata can load them."""
    paths: list[Path] = []
    if AUTHORS_FILE.exists():
        paths.append(AUTHORS_FILE)
    # Before books: `Book.series` is nullable, but a natural-key reference to a
    # row loaddata has not seen yet still fails to resolve.
    if SERIES_FILE.exists():
        paths.append(SERIES_FILE)
    # Articles carry no FK, so their position here is free; grouped with the
    # other per-work directories for a reader of this file.
    for d in (BOOKS_DIR, SERMONS_DIR, ARTICLES_DIR):
        if d.is_dir():
            paths.extend(sorted(d.glob("*.json")))
    if PLANS_FILE.exists():
        paths.append(PLANS_FILE)
    return paths


def iter_work_files() -> Iterator[tuple[Path, list[dict]]]:
    """Yield ``(path, rows)`` for each content fixture file, one file at a time.

    The streaming counterpart to ``load_all_rows``. The deploy seeds walk the
    corpus a file at a time so peak memory is a single work file, not the whole
    ~170 MB fixture parsed into Python objects at once. That single parsed list
    is the preDeploy allocation that spikes toward the plan's memory limit, and
    it grows with the library (691 files today), so the seeds consume this
    instead. A corrupt file still raises with its PATH named — with hundreds of
    files, "some file is broken" must never collapse into "no fixtures
    available".
    """
    for path in ordered_fixture_paths():
        try:
            rows = json.loads(path.read_text())
        except ValueError as exc:
            raise ValueError(f"corrupt content fixture {path}: {exc}") from exc
        yield path, [_current_source_type(r) for r in rows] if isinstance(rows, list) else rows


#: ``source_type`` values from before the review state was dropped (2026-12-07)
#: → the one value that replaced them. A translation PR opened before then still
#: writes ``ai_unreviewed``; the seeds read it as what it now means, and
#: ``tests_fixture`` fails the file so it gets fixed at the source.
LEGACY_SOURCE_TYPES = {"ai_unreviewed": "ai_translation", "ai_reviewed": "ai_translation"}


def _current_source_type(row):
    fields = row.get("fields") if isinstance(row, dict) else None
    if isinstance(fields, dict) and fields.get("source_type") in LEGACY_SOURCE_TYPES:
        fields["source_type"] = LEGACY_SOURCE_TYPES[fields["source_type"]]
    return row


def load_all_rows() -> list[dict]:
    """All content rows across the split layout, in load order.

    The CI gate and callers that genuinely need the whole corpus at once consume
    this; the deploy seeds stream with ``iter_work_files`` instead of holding it
    all. A corrupt file raises with its PATH named.
    """
    rows: list[dict] = []
    for _path, file_rows in iter_work_files():
        rows.extend(file_rows)
    return rows


def unexpected_files() -> list[Path]:
    """Files under content/ that the layout does NOT load.

    A fixture written to the wrong place (content/ root, a .json.new suffix, a
    nested dir) is silently invisible to loaddata AND the seeds — this is how
    the CI gate makes that loud.
    """
    sanctioned = set(ordered_fixture_paths())
    return sorted(
        p for p in CONTENT_DIR.rglob("*") if p.is_file() and p not in sanctioned
    )


def rows_by_file() -> dict[Path, list[dict]]:
    """Per-file rows, for checks that validate file-content coherence."""
    return {p: json.loads(p.read_text()) for p in ordered_fixture_paths()}


def authors_by_slug(rows: list[dict] | None = None) -> dict[str, dict]:
    """The fixture's author rows, keyed by slug — ``{slug: fields}``.

    "Pick the library.author rows out and key them by slug" was written inline
    seven times (both seed commands, migrations 0049/0051/0052/0053, the CI
    gate), so the definition of "which rows are authors" drifted per copy.
    Pass ``rows`` when you already have the whole fixture loaded — the seeds do,
    and re-reading authors.json there would be wasted I/O on every deploy.
    """
    if rows is None:
        rows = json.loads(AUTHORS_FILE.read_text())
    return {
        r["fields"]["slug"]: r["fields"]
        for r in rows
        if r.get("model") == "library.author"
    }
