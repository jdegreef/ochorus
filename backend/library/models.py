"""Content model for Ochorus.

A canonical work is identified by ``Book.slug``; each *language* of that work is
a separate ``Book`` row sharing the slug, keyed unique by ``(slug, language)``.
This mirrors Take Root's per-language ``Translation``/``Verse`` pattern: there is
no separate "Work" row — the shared slug is what ties translations together, and
it's what the AI-translation pipeline keys on (same slug, new language).
"""

from __future__ import annotations

from django.contrib.postgres.search import SearchVectorField
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Exists, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce

from . import fts
from .text import BLANK_TITLE_REGEX, is_blank_title


class AuthorQuerySet(models.QuerySet):
    def with_work_counts(self, language: str):
        """Annotate ``num_books`` / ``num_sermons``: published works in ``language``.

        The library's one definition of how much an author carries — used by the
        public author list (which shows the counts) and by the admin's biography
        queue (which ranks by them).

        Correlated SUBQUERIES rather than joined aggregates. Two reverse joins
        fan each other out multiplicatively — Spurgeon's 5 books × 13 sermons is
        65 intermediate rows for one author — and surviving that needed
        ``Count(distinct=True)`` plus a trailing ``.distinct()``, which forced
        Postgres to GROUP BY and de-duplicate over every selected column. That
        includes ``bio`` and ``bio_html``: the full biography HTML of every
        author, hashed and sorted, on a page the prerender crawl requests once
        per locale. A subquery counts without fanning out, so the text columns
        leave the GROUP BY entirely — there is no GROUP BY left.
        """
        from django.apps import apps

        def published_count(model_name: str, related_field: str):
            model = apps.get_model("library", model_name)
            return Coalesce(
                Subquery(
                    model.objects.filter(
                        **{related_field: models.OuterRef("pk")},
                        is_published=True,
                        language=language,
                    )
                    # order_by() clears the model's default ordering, which
                    # would otherwise be added to the subquery's GROUP BY and
                    # break the aggregate.
                    .order_by()
                    .values(related_field)
                    .annotate(n=models.Count("pk"))
                    .values("n")[:1]
                ),
                models.Value(0),
                output_field=models.IntegerField(),
            )

        return self.annotate(
            num_books=published_count("Book", "author"),
            num_sermons=published_count("Sermon", "author"),
        )

    def with_quote_count(self):
        """Annotate ``reviewed_quotes``: the quotations the author's quote page lists.

        REVIEWED only — the quote page's publication gate (``QuotePageView``),
        so a count never links to a page that 404s. No ``language``: a ``Quote``
        has none. The quote pages are English (lifted from the English works,
        each citation naming an English chapter), so it is the CALLER that
        decides a locale may link one — the reader shows the link to English
        readers only.

        A correlated subquery, for ``with_work_counts``'s reason: a joined
        ``Count`` beside its subqueries would put a GROUP BY over every
        selected column (the bio HTML included) back into the author list.
        """
        from django.apps import apps

        quote = apps.get_model("library", "Quote")
        return self.annotate(
            reviewed_quotes=Coalesce(
                Subquery(
                    quote.objects.filter(author=OuterRef("pk"), reviewed=True)
                    .order_by()
                    .values("author")
                    .annotate(n=models.Count("pk"))
                    .values("n")[:1]
                ),
                models.Value(0),
                output_field=models.IntegerField(),
            )
        )

    def listed_in_biographies(self, language: str):
        """The writers the Biographies page lists in ``language``.

        A real person (not an imprint) who hasn't been withheld from the shelf,
        with a published book or sermon in ``language`` or a bio a reader of it
        can read — the source-language bio, or a translation. The hub pages list
        the same set, so a writer on a hub is one the biographies page shows too.

        Every test is an ``Exists()``: no join fans the rows out (the join to
        ``translations`` once forced a ``.distinct()`` over every column, the
        bio HTML included), and nothing is counted — a caller that shows the
        counts adds ``with_work_counts``.
        """
        from django.apps import apps

        def published(model_name: str):
            return Exists(
                apps.get_model("library", model_name).objects.filter(
                    author=OuterRef("pk"), is_published=True, language=language
                )
            )

        translated_bio = Exists(
            AuthorTranslation.objects.filter(author=OuterRef("pk"), language=language)
            .exclude(bio="", bio_html="")
        )
        own_bio = Q(original_language=language) & (~Q(bio="") | ~Q(bio_html=""))
        return self.filter(is_imprint=False, list_in_biographies=True).filter(
            published("Book") | published("Sermon") | own_bio | translated_bio
        )


class AuthorManager(models.Manager.from_queryset(AuthorQuerySet)):
    def get_by_natural_key(self, slug):
        return self.get(slug=slug)


class Author(models.Model):
    slug = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=200)
    # Short summary (a few sentences) — used on cards, lists and SEO meta.
    bio = models.TextField(blank=True)
    # One line saying who this person was, for a place that already shows the
    # name and years beside it (the sermons shelf's preacher headings): a bio
    # often opens "Name (1897–1963) was…", which repeats both. Untranslated —
    # served only in the author's own language (`tagline_for`); others get the
    # bio.
    tagline = models.CharField(max_length=160, blank=True)
    # Long-form biography as cleaned HTML (paragraphs, <h2> sections, pull-quote
    # <blockquote>s, and <aside class="prayer"> callouts). Rendered on the author
    # page above their books. Written via the `write-biography` skill.
    bio_html = models.TextField(blank=True)
    # Self-hosted portrait (under /portraits/, B&W-processed). Every one is
    # verified free-to-use before it ships: a public-domain artwork/photo, or a
    # Creative Commons image whose credit is carried in `photo_attribution`.
    # Blank for authors with no genuinely free image (most contemporary ones) —
    # the UI falls back to an initials avatar rather than host a copyrighted
    # photo. See `library/migrations/0127_*` for the sourcing receipts.
    photo_url = models.URLField(blank=True)
    # Visible credit for the portrait, shown on the author page. Required by the
    # licence for a CC image ("<creator>, <licence>, via Wikimedia Commons");
    # left blank for a public-domain portrait, where no attribution is due.
    photo_attribution = models.TextField(blank=True)
    # The portrait's source page (the Wikimedia Commons File: page), used as the
    # href for the credit line so a reader can check the provenance and licence.
    photo_source_url = models.URLField(blank=True)
    birth_year = models.IntegerField(null=True, blank=True)
    death_year = models.IntegerField(null=True, blank=True)
    original_language = models.CharField(max_length=10, default="en")
    # A house byline rather than a human (e.g. "Ochorus Originals", which
    # authors the compiled anthologies). Kept off the Biographies shelf, whose
    # cards and schema.org ItemList both speak of Person — their works are still
    # reachable from /books and the byline's own author page.
    is_imprint = models.BooleanField(default=False)
    # A real PERSON who is part of the library through their work but is kept off
    # the Biographies shelf (e.g. a living contributor who does not want a
    # biographical presence). Unlike `is_imprint`, this makes no claim that the
    # byline isn't human — their Person markup and `same_as` stand — it only
    # withholds the card. Their books/sermons stay on /books and their own author
    # page stays reachable. Default True: everyone is listed unless withheld.
    list_in_biographies = models.BooleanField(default=True)
    # Authoritative identifiers for this PERSON — Wikipedia, Wikidata, VIAF —
    # emitted as schema.org `sameAs` in the author page's Person markup.
    #
    # This is the strongest entity signal available to the site, and the reason
    # it matters is that search and answer engines resolve ENTITIES before they
    # rank documents. On "andrew murray books" Ochorus competes with Wikipedia
    # and CCEL for the right to be recognised as a page ABOUT that man; without
    # this, the connection has to be inferred from the prose, and with it the
    # page asserts which person it is about.
    #
    # A WRONG identifier is worse than none — it tells search engines the page
    # is about somebody else — so entries are verified against the person's
    # dates before they are written, and an author nobody could confirm keeps
    # an empty list rather than a plausible guess. `tests_author_entity.py` is
    # the standing guard on shape; identity is a human check, by design.
    #
    # Never populated for an imprint (`is_imprint`): "Ochorus Originals" is a
    # house byline, not a person, and pointing it at a real one would be a
    # false claim about authorship.
    same_as = models.JSONField(default=list, blank=True)
    # Life-and-ministry milestones plotted on the author page's timeline: an
    # ordered list of {"year": int, "label": str, "key": bool} dicts (key marks
    # a turning point the timeline emphasises). Optional and progressive — an
    # author with none keeps the plain lifespan bar, so this backfills a few
    # marquee lives without a migration touching all ~90. Hand-authored (a data
    # migration / seed), NOT derived from the bio, so dates are trustworthy on a
    # page whose whole promise is trustworthy public-domain scholarship.
    milestones = models.JSONField(default=list, blank=True)
    # A short question-and-answer set shown at the FOOT of the author page, below
    # their works, and emitted as schema.org `FAQPage` markup. Each entry is a
    # ``{"q": ..., "a": ...}`` pair of PLAIN TEXT — the question a reader (or an
    # answer engine) actually asks about this person, and a grounded answer drawn
    # from the verified biography and their works. Plain text, not HTML: it is
    # rendered as escaped text and carried in JSON-LD, so it needs no sanitize
    # profile and cannot inject markup. Six-to-ten entries where present; an
    # author with none simply shows no Q&A band. Translatable via
    # ``AuthorTranslation.faq`` — an untranslated set is absent, never English,
    # exactly like the bio.
    faq = models.JSONField(default=list, blank=True)
    # "Where to start with <author>": a RANKED list of 3-5 of their books, each
    # ``{"book": <book slug>, "why": <one line, plain text>}``, best first. The
    # author page shows it as an ordered list and emits it as a schema.org
    # ItemList, the shape answer engines repeat for "best Spurgeon books".
    # English only for now: the "why" lines are English, and an untranslated set
    # is absent, never English, as with ``faq``. A slug with no published book in
    # the requested language is skipped. Hand-authored in ``authors.json`` and
    # synced every deploy (``author_sync.SYNCED_FIELDS``).
    start_with = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AuthorManager()

    class Meta:
        ordering = ["name"]

    def natural_key(self):
        return (self.slug,)

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        # The author name is baked into their chapters' and sermons' search
        # vectors (library/fts.py) — a rename must ripple into them. The
        # rebuild re-tokenises the author's whole corpus, so compare against
        # the stored name first: a bio edit costs one SELECT, not a cascade.
        update_fields = kwargs.get("update_fields")
        ripple = update_fields is None or "name" in update_fields
        if ripple and self.pk:
            old_name = (
                Author.objects.filter(pk=self.pk)
                .values_list("name", flat=True)
                .first()
            )
            ripple = old_name != self.name
        super().save(*args, **kwargs)
        if ripple:
            fts.refresh_author_works(self)

    def _localized(self, field: str, language: str, *, fallback: bool = False) -> str:
        """A translated prose field in ``language``.

        Returns ``""`` when the language has no translation, because a reader who
        asked for Swahili must never be handed English prose — an untranslated
        bio is absent, not English. Pass ``fallback=True`` only for surfaces that
        exist to show what *is* there to translate (admin, coverage, tooling).

        Reads ``self.translations.all()`` (not ``.filter()``) so a caller that
        prefetched translations pays no extra query.
        """
        if language and language != self.original_language:
            tr = next((t for t in self.translations.all() if t.language == language), None)
            if tr and getattr(tr, field):
                return getattr(tr, field)
            return getattr(self, field) if fallback else ""
        return getattr(self, field)

    def bio_for(self, language: str, *, fallback: bool = False) -> str:
        """Short bio in ``language``; ``""`` when untranslated.

        An imprint (``is_imprint``) is a house byline, not a person, so it never
        presents a biography. Withheld at this shared chokepoint rather than at
        each caller so every surface (author page, book-card mini-bio, tooling)
        agrees — the same reason ``same_as`` is "never populated for an imprint".
        """
        if self.is_imprint:
            return ""
        return self._localized("bio", language, fallback=fallback)

    def tagline_for(self, language: str) -> str:
        """The one-line tagline in ``language``; ``""`` when there is none.

        Written only in the author's own language (the language of the base
        ``bio``, as ``_localized`` reads it) and never shown in another — the
        library has no fallback for prose, so another reader gets the
        translated ``bio`` instead. Withheld for an imprint, like the bio.
        """
        if self.is_imprint or (language and language != self.original_language):
            return ""
        return self.tagline

    def bio_html_for(self, language: str, *, fallback: bool = False) -> str:
        """Long-form bio HTML in ``language``; ``""`` when untranslated.

        Withheld for an imprint, like ``bio_for`` — a byline has no biography.
        """
        if self.is_imprint:
            return ""
        return self._localized("bio_html", language, fallback=fallback)

    def faq_for(self, language: str, *, fallback: bool = False) -> list:
        """The Q&A list in ``language``; ``[]`` when untranslated.

        Rides on the same per-field localization as the bios. Two empties meet
        here: a translation whose ``faq`` is ``[]`` is falsy, so ``_localized``
        treats it as "not translated here" and skips it (the no-fallback rule);
        and in that absent, non-fallback case ``_localized`` returns its string
        sentinel ``""``, which the trailing ``or []`` normalizes back to the
        empty list this list-typed field should yield.

        Withheld for an imprint, like the bios — the editorial Q&A is part of the
        biographical surface a byline does not have.
        """
        if self.is_imprint:
            return []
        return self._localized("faq", language, fallback=fallback) or []

    def has_bio_in(self, language: str) -> bool:
        """Whether a bio exists in ``language`` — the honest test for "does this
        author have something to read here", used by the biographies page."""
        return bool(self.bio_for(language).strip() or self.bio_html_for(language).strip())


class AuthorTranslation(models.Model):
    """A translated copy of an Author's prose (short ``bio`` and/or long-form
    ``bio_html``) in one language. Kept in a side-table rather than per-language
    Author rows so the Author FK graph (books, sermons) stays intact — the
    English Author is canonical and every language points at the same row.

    Populated by the AI-translate pipeline (``manage.py translate_author``).
    ``reviewed`` tracks whether a native speaker has approved the wording
    (flipped by ``approve_author_translation``); it records review state but is
    not yet surfaced in the UI, so a bio is served whether or not it's reviewed.
    """

    author = models.ForeignKey(
        Author, on_delete=models.CASCADE, related_name="translations"
    )
    language = models.CharField(max_length=10)
    # Either field may be blank: the short bio and the long bio_html are
    # translated in separate passes, and the serializer falls back per-field.
    bio = models.TextField(blank=True)
    bio_html = models.TextField(blank=True)
    # The translated Q&A set (the twin of ``Author.faq``): a list of
    # ``{"q": ..., "a": ...}`` plain-text pairs in this language. Blank until the
    # set is translated, and — like every prose field here — served only in its
    # own language, never falling back to the English original.
    faq = models.JSONField(default=list, blank=True)
    reviewed = models.BooleanField(default=False)
    # The English this was translated from has since been replaced, so the
    # wording may describe text that no longer exists. Deliberately NOT modelled
    # by clearing `reviewed`: that field also tells `seed_author_translations`
    # "an approver owns this wording, don't overwrite it", so flipping it to
    # signal staleness drops that protection and the next deploy replaces the
    # approved translation with the repo's AI text. The two facts are
    # independent — a translation can be both approved and stale.
    source_stale = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["author", "language"]
        constraints = [
            models.UniqueConstraint(
                fields=["author", "language"], name="uniq_author_translation"
            ),
        ]
        indexes = [
            # The admin language pages filter by language across all authors;
            # the unique constraint leads with author_id and cannot serve that.
            models.Index(fields=["language"], name="idx_authortr_language"),
        ]

    def __str__(self) -> str:
        return f"{self.author.slug} [{self.language}]"


#: Columns a sermon CARD never renders. SermonListSerializer emits title,
#: scripture_ref, summary, word_count and author — no body — yet every list path
#: was hauling body_html, body_text AND the tsvector, roughly 100 KB a row, to
#: draw a line of text. The chapter equivalent was found and fixed for
#: BookDetailView (see its Prefetch note, and the 2026-08-14 OOM); the same
#: lesson never reached sermons.
#:
#: One constant, not four literals: this list drifted apart once already by
#: existing in one place and not the others.
SERMON_CARD_DEFER = ("body_html", "body_text", "search_vector")


#: The book columns no CARD reads (``BookListSerializer``): the page's own Q&A,
#: about and quiz blocks and the long description. ``qa`` alone was 859 KB of
#: the English list's rows (2026-11-19). Deferred only on the list, topic and
#: series querysets, which serve nothing but cards.
BOOK_CARD_DEFER = ("description", "about_html", "qa", "quiz", "parts")


#: The author columns no CARD reads, deferred on every card queryset that
#: ``select_related("author")``s. A join builds a fresh Author per row, so a
#: list of 464 English books held 464 copies of a handful of long-form
#: biographies (``bio_html``, 1.8 MB in English alone) and their Q&A sets.
#: Measured 2026-11-19, when the web build's crawl was pushing the 512 MB API
#: to its limit. A card reads slug, name, bio, tagline, photo, years and
#: is_imprint (``AuthorSerializer``), and ``bio_for`` reads original_language.
AUTHOR_CARD_DEFER = (
    "author__bio_html",
    "author__faq",
    "author__milestones",
    "author__same_as",
    "author__photo_attribution",
    "author__photo_source_url",
)


#: What a quote's joined source rows carry that no quote card reads: the card
#: needs titles and slugs, never the bodies they sit in (nor any search vector —
#: select_related joins past the managers that would defer them).
QUOTE_SOURCE_UNSERVED = (
    "chapter__body_html", "chapter__body_text", "chapter__search_vector",
    "chapter__book__search_vector",
    "sermon__body_html", "sermon__body_text", "sermon__search_vector",
)


class SeriesManager(models.Manager):
    def get_by_natural_key(self, slug):
        return self.get(slug=slug)


class Series(models.Model):
    """A named run of separate works that belong together — *Brave for God*,
    *Rooted*, *The Key Teachings of …*.

    One row per series, language-agnostic like Author: the identity is shared,
    and each language's Book rows join it through ``Book.series``, so a language
    holding two of four volumes has a two-volume series — there is no English
    fallback here either.

    Not an edition family. The full / teens / children / Modern English forms of
    ONE work are tied by the slug convention (``serializers.sibling_editions``);
    a series is DIFFERENT works. So an edition never joins its full text's
    series, nor any series of full works — but a series made wholly of editions
    of different works (*Straight Talk*, the teen retellings) is still a series
    of different works. ``tests_fixture`` holds the line. Nor an author's shelf:
    *Key Teachings* spans authors, so a series belongs to no one.

    Whether it is ORDERED is its members' fact, not a flag: a series whose books
    carry ``series_position`` has a reading order (and a numeral on each cover);
    one whose books leave it null is a collection. ``tests_fixture`` holds a
    series to one or the other.
    """

    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Audience(models.TextChoices):
        """Who a series is written for — the /series index's groups, in this
        order. The labels are the frontend's (translated) chrome, not these."""

        YOUNG_READERS = "young_readers", "For young readers"
        TEENS = "teens", "For teens"
        ADULTS = "adults", "For adult readers"

    # Language-agnostic, like the rest of the row: an audience and an age
    # range don't change with the language a series is read in. Blank audience
    # lands a series in the index's "More book series" group; null ages draw no
    # age line (never guessed).
    audience = models.CharField(max_length=20, choices=Audience.choices, blank=True, default="")
    min_age = models.PositiveSmallIntegerField(null=True, blank=True)
    max_age = models.PositiveSmallIntegerField(null=True, blank=True)

    # The series page's selling head (the "tell and sell" redesign, 2026-11):
    # one line that promises what the series is ("A lamp that cannot be
    # bought, stolen or earned. Only given.") and the verse it is built on,
    # quoted in the wording the books themselves use. Prose, so translated in
    # SeriesTranslation like the title — and, like it, never shown in English
    # on another language's page. Blank draws nothing.
    tagline = models.CharField(max_length=200, blank=True)
    verse_text = models.CharField(max_length=400, blank=True)
    verse_ref = models.CharField(max_length=80, blank=True)
    # How many volumes the series is planned to have, when more are still to
    # come (The Lamplighters: "the first of six books"). Null = no plan stated,
    # and the page says nothing about volumes to come — never guessed.
    planned_count = models.PositiveSmallIntegerField(null=True, blank=True)
    # A daily devotional (Rooted, Daughters of the King): each volume is an
    # introduction (chapter 1), then one chapter a day for this many days, so
    # chapter n + 1 is day n and a reader's furthest chapter is the day they
    # have reached. Null = not a daily series. Drives the series page's
    # sample day and its calendar of days.
    days_per_book = models.PositiveSmallIntegerField(null=True, blank=True)

    class HeroTone(models.TextChoices):
        """Which way the hero's type reads over ``hero_image``."""

        DARK = "dark", "Dark art, light type"
        LIGHT = "light", "Light art, dark type"

    # The art behind the series page's head: a site path to a WORDLESS image
    # (a chapter plate, a cover ground, never a designed cover with a title in
    # it — the head sets the series' name over it in the reader's language).
    # Blank = the plain head with the cover fan.
    hero_image = models.CharField(max_length=300, blank=True)
    hero_tone = models.CharField(
        max_length=10, choices=HeroTone.choices, default=HeroTone.DARK
    )
    # A map of the series' world, with each volume's place on it:
    # {"image": "/illustrations/series/…-map.webp", "markers": [{"position": 1, "x": 47.5,
    # "y": 52}, …]} — x/y in percent of the image, `position` the volume's
    # series_position. Language-agnostic: a marker is labelled with its book's
    # title in the page's language, so the map needs no translation. A marker
    # whose volume is not published in a language draws nothing there. {} = no map.
    map = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SeriesManager()

    class Meta:
        ordering = ["sort_order", "title"]
        verbose_name_plural = "series"

    def natural_key(self):
        return (self.slug,)

    def __str__(self) -> str:
        return self.title

    def _localized(self, field: str, language: str) -> str:
        """A translated field in ``language``; ``""`` when it has none there.

        No English fallback — the rule every translated field here follows (see
        ``Topic._localized``). A reader on a Swahili edition who meets an
        English series name has been told the series is not in their language,
        so an untranslated series shows no series line and has no page there.

        Reads ``self.translations.all()`` so a caller that prefetched pays no
        query.
        """
        if not language or language == "en":
            return getattr(self, field)
        tr = next((t for t in self.translations.all() if t.language == language), None)
        return getattr(tr, field) if tr else ""

    def title_for(self, language: str) -> str:
        return self._localized("title", language)

    def description_for(self, language: str) -> str:
        return self._localized("description", language)

    def tagline_for(self, language: str) -> str:
        return self._localized("tagline", language)

    def verse_for(self, language: str) -> dict | None:
        """``{text, ref}`` in ``language``, or None unless it has both."""
        text, ref = self._localized("verse_text", language), self._localized("verse_ref", language)
        return {"text": text, "ref": ref} if text and ref else None


class SeriesTranslationManager(models.Manager):
    def get_by_natural_key(self, series_slug, language):
        return self.get(series__slug=series_slug, language=language)


class SeriesTranslation(models.Model):
    """A series' name (and description) in one language.

    A side-table, like ``TopicTranslation``, because a series is one identity
    across languages. Its rows ship in ``content/series.json`` after the series
    they name, and seed_books upserts them with the rest of that file.
    """

    series = models.ForeignKey(
        Series, on_delete=models.CASCADE, related_name="translations"
    )
    language = models.CharField(max_length=10)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    # Series.tagline / verse_* in this language (see there).
    tagline = models.CharField(max_length=200, blank=True)
    verse_text = models.CharField(max_length=400, blank=True)
    verse_ref = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = SeriesTranslationManager()

    class Meta:
        ordering = ["series", "language"]
        constraints = [
            models.UniqueConstraint(
                fields=["series", "language"], name="uniq_series_translation"
            ),
        ]

    def natural_key(self):
        return (*self.series.natural_key(), self.language)

    natural_key.dependencies = ["library.series"]

    def __str__(self) -> str:
        return f"{self.series.slug} [{self.language}]"


def _title_not_blank(field: str, model: str) -> models.CheckConstraint:
    """The database floor under a work's title: never only invisible
    characters (text.BLANK_TITLE_REGEX) — so .update(), bulk_create and the SQL
    editor are refused too, which save()'s guard below can't see."""
    return models.CheckConstraint(
        condition=~models.Q(**{f"{field}__regex": BLANK_TITLE_REGEX}),
        name=f"{model}_{field}_not_blank",
        violation_error_code="blank_title",
        violation_error_message="A title is required — this one shows nothing.",
    )


def _require_title(row, save_kwargs, field: str = "title") -> None:
    """Refuse to save a work whose title would show a reader nothing.

    Some forty paths write these rows (the admin import, the translate and
    contemporize commands, every build_* script, the seeds), and the fixture
    gate only covers the last. A blank title still reached production, so the
    rule lives here, where every one of them passes.

    The friendly half of the rule: a ValidationError naming the work, and the
    wider Unicode check (is_blank_title) the database constraint can't make.
    It refuses a title BECOMING blank — a new row or a retitle — not one that
    already is: migration 0180 named every such row and the constraint keeps the
    common ones out, so what's left is an exotic format character, and the
    release step's whole-row re-saves (apply_body_corrections) must never fail
    a deploy on it.
    """
    fields = save_kwargs.get("update_fields")
    if fields is not None and field not in fields:
        return
    title = getattr(row, field)
    if not is_blank_title(title):
        return
    if row.pk:
        stored = type(row).objects.filter(pk=row.pk).values_list(field, flat=True).first()
        if stored is not None and stored == title:
            return
    raise ValidationError(
        {field: f"{type(row).__name__} {row.slug!r} ({row.language}) needs a title."}
    )


class _DeferredVectorManager(models.Manager):
    """Leaves ``search_vector`` out of every row unless a query asks for it.

    Books, plans and articles are loaded whole all over the site — shelves,
    cards, the prerender's thousands of requests — and their vector (~1 KB a
    row) is read only inside search's SQL, which names the column itself and so
    doesn't need it loaded. Deferred also means ``save()`` on a loaded row
    writes only the loaded fields, so it can never put a stale vector back over
    the one fts refreshed.

    Each model names this its ``base_manager_name`` too, so a lazy FK load
    (``chapter.book``, ``day.plan``) defers it as well. A ``select_related``
    JOIN uses no manager at all: those sites say ``defer("book__search_vector")``
    themselves.
    """

    def get_queryset(self):
        return super().get_queryset().defer("search_vector")


def _touches(kwargs, fields) -> bool:
    """Whether a save() with these kwargs can change any of ``fields``."""
    update_fields = kwargs.get("update_fields")
    return update_fields is None or not set(fields).isdisjoint(update_fields)


#: What each stored entity vector reads (library/fts.py) — the fields whose save
#: must refresh it. A book's also reads its author's name (Author.save ripples).
_BOOK_VECTOR_FIELDS = ("title", "subtitle", "description", "language", "author", "author_id")
_PLAN_VECTOR_FIELDS = ("title", "description", "language")
_ARTICLE_VECTOR_FIELDS = ("h1", "meta_title", "description", "language")


class BookManager(_DeferredVectorManager):
    def get_by_natural_key(self, slug, language):
        return self.get(slug=slug, language=language)


class Book(models.Model):
    class SourceType(models.TextChoices):
        PUBLIC_DOMAIN = "public_domain", "Public domain (original language)"
        AI_REVIEWED = "ai_reviewed", "AI translation — reviewed"
        AI_UNREVIEWED = "ai_unreviewed", "AI translation — unreviewed"

    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="books")
    # Canonical, language-agnostic identifier shared across all languages of the
    # same work (e.g. "humility"). Unique per language, not globally.
    slug = models.SlugField(max_length=160)
    language = models.CharField(max_length=10, default="en")

    title = models.CharField(max_length=300)
    subtitle = models.CharField(max_length=300, blank=True)
    # The title the COVER sets, when the full one is too long to leave the
    # cover room for anything else ("Rooted" for "Rooted – 30 Days with God for
    # Youth – Book 1": the series numeral and the subtitle already say the
    # rest). Blank = the cover sets `title`. Cover-only: the book page, search,
    # the shelf's text and the cover's accessible name all keep `title`.
    # Per-language like every other row field; `translate_book` leaves it blank,
    # so a translation sets its own full title until someone gives it a short one.
    cover_title = models.CharField(max_length=120, blank=True)
    # The name a cover sets as its BYLINE when that is not the author's: a book
    # the house wrote ABOUT one person (a Key Teachings companion, a Portraits of
    # Courage life) is by Ochorus Originals, yet its cover names the person it is
    # about, as it always has. Blank = the author's name. Cover-only, like
    # ``cover_title``: the card's author line, the book page and the schema.org
    # author all keep ``author``. Names are one row for every language (``Author``
    # has none per language), so ``translate_book`` copies it.
    cover_byline = models.CharField(max_length=120, blank=True)
    # Short summary (a few sentences) — used on cards, lists and SEO meta.
    description = models.TextField(blank=True)
    # Kept by save() + backfill_search_vectors (library/fts.py, migration 0207).
    search_vector = SearchVectorField(null=True, editable=False, serialize=False)
    # One line that sells the story rather than the cover ("Amy Carmichael
    # refused to make missions sound nice. This is what she actually saw in
    # India.") — an editor's line, on the teens hub's book cards. Per-language
    # like `description`, so a translation carries its own or none at all.
    hook = models.CharField(max_length=200, blank=True)
    # Long-form "About this work" as cleaned HTML, the twin of Author.bio_html
    # and cleaned by the same sanitizer: what the work is, the situation it was
    # written into, and who it still repays. Rendered on the book page.
    #
    # It exists because the chapters do not distinguish this page from anyone
    # else's copy of the same public-domain text — CCEL, Gutenberg and a dozen
    # reprints carry them verbatim. This is the part that is Ochorus's own, so
    # it is the part worth writing, and it is per-language for the same reason
    # every other row is: there is no English fallback.
    about_html = models.TextField(blank=True)
    # Answered Questions & Answers: a list of {"question", "answer"} objects, both
    # PLAIN TEXT (no HTML — rendered as escaped text, so no sanitize path). Like
    # `about_html`, this is Ochorus's own writing about the work, grounded strictly
    # in it: AI-drafted off-server, shipped in the fixture, per-language for the
    # same reason every other row is. The reader shows a "Questions and Answers"
    # section and the page emits FAQPage JSON-LD. Empty list = nothing shown. See
    # the `content-questions` skill for the generation pipeline.
    qa = models.JSONField(default=list, blank=True)
    # The book's PARTS, when it was published in more than one (The Pilgrim's
    # Progress: Part One, 1678; Part Two, 1684): a list of {"title",
    # "first_chapter", and optionally "year", "subtitle"} objects, PLAIN TEXT,
    # in reading order. A part runs from its `first_chapter` (a chapter
    # `order`) to the next part's. The book page heads its contents with them,
    # and a chapter whose title another chapter shares ("The First Stage" in
    # both parts) is named with its part in its <title>. Per-language like
    # every row field (the titles are words); empty = a book in one piece.
    # Fixture-owned and shape-checked by tests_book_extras.
    parts = models.JSONField(default=list, blank=True)
    # A short end-of-book quiz: a list of {"question", "options" (four),
    # "answer_index", "explanation", "chapter"} objects, PLAIN TEXT, written
    # strictly from the work's own text; `chapter` is the order of the chapter
    # that answers it. Shown where a reader finishes the book (BookFinished).
    # Per-language, no fallback; empty = no quiz. Fixture-owned.
    quiz = models.JSONField(default=list, blank=True)
    # Year the work was first published (e.g. 1885). Optional — many classics
    # are known only by era.
    publication_year = models.PositiveIntegerField(null=True, blank=True)

    source_type = models.CharField(
        max_length=20,
        choices=SourceType.choices,
        default=SourceType.PUBLIC_DOMAIN,
    )
    source_url = models.URLField(blank=True)
    # Free-text licence / attribution / rights note (e.g. "Public domain —
    # scanned by CCEL" or an edition/translation credit). Shown on the book page.
    attribution = models.TextField(blank=True)
    # Optional cover image and original PDF (used by the ochorus.com importer).
    cover_url = models.URLField(blank=True)
    pdf_url = models.URLField(blank=True)
    # Optional hex accent (e.g. "#3b5bdb") used to tint a generated cover when
    # there's no cover image.
    cover_color = models.CharField(max_length=9, blank=True)

    # The series this edition belongs to, and its volume in it — the numeral a
    # cover sets above its title. Per ROW, like cover_url: each language's
    # edition joins on its own, so a translation that has not shipped yet is
    # simply not in the series in that language. A null position inside a
    # series means the series is an unordered collection (see `Series`).
    # PROTECT: removing a series must be a decision about its books first.
    series = models.ForeignKey(
        Series,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="books",
    )
    series_position = models.PositiveSmallIntegerField(null=True, blank=True)

    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    # Translation staleness (library/translation_staleness.py, refreshed every
    # deploy). ``content_digest`` fingerprints this row's own text as of the last
    # deploy; ``english_digest`` — on a translation only — is the English
    # edition's content_digest when this translation was last (re)made. They
    # differ once the English changes and the translation doesn't. DB-only: not
    # in the fixture, so the seeds never touch them — and `serialize=False`, so
    # no dump or hand-serialized work file carries them either.
    content_digest = models.CharField(max_length=64, blank=True, default="", serialize=False)
    english_digest = models.CharField(max_length=64, blank=True, default="", serialize=False)
    # md5 of the text content_digest was computed from (hashed in SQL), so
    # refresh_translation_digests re-reads only rows whose text moved.
    digest_source = models.CharField(
        max_length=32, blank=True, default="", editable=False, serialize=False
    )
    updated_at = models.DateTimeField(auto_now=True)

    objects = BookManager()

    class Meta:
        base_manager_name = "objects"  # see _DeferredVectorManager
        ordering = ["sort_order", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["slug", "language"], name="uniq_book_slug_language"
            ),
            _title_not_blank("title", "book"),
            # Two editions of one language cannot both be volume 2. Rows with
            # no position (a collection, or no series) are exempt: NULLs are
            # distinct in a unique index. DEFERRED because seed_books saves a
            # book at a time: renumbering a series (a new volume 1, a swap)
            # passes through a moment where two rows share a number, and an
            # immediate check would abort the deploy on it.
            models.UniqueConstraint(
                fields=["series", "language", "series_position"],
                name="uniq_book_series_volume",
                deferrable=models.Deferrable.DEFERRED,
            ),
            # A volume number means nothing outside a series, and counts from 1
            # (the cover draws no ring for a missing one).
            models.CheckConstraint(
                condition=models.Q(series_position__isnull=True)
                | models.Q(series__isnull=False, series_position__gte=1),
                name="book_series_position_needs_series",
            ),
        ]
        indexes = [
            # BookListView: filter(is_published, language) then
            # order_by(sort_order, title). The unique constraint above leads
            # with `slug`, which this query does not mention, so it was a
            # sequential scan of every book in every language on the busiest
            # read in the app. Column order matches the query: equality first,
            # then the sort, so Postgres can satisfy both from the index.
            models.Index(
                fields=["language", "is_published", "sort_order", "title"],
                name="idx_book_shelf",
            ),
        ]

    def natural_key(self):
        return (self.slug, self.language)

    natural_key.dependencies = ["library.author", "library.series"]

    def __str__(self) -> str:
        return f"{self.title} ({self.language})"

    def save(self, *args, **kwargs):
        _require_title(self, kwargs)
        # The book title (and language, which picks the FTS config) is baked
        # into its chapters' search vectors (library/fts.py) — a retitle must
        # ripple. Compare against the stored row first so unrelated edits
        # (covers, sort order) don't re-tokenise the whole book; on create the
        # refresh matches zero chapter rows, so it's free either way.
        ripple = _touches(kwargs, ("title", "language", "author", "author_id"))
        if ripple and self.pk:
            old = (
                Book.objects.filter(pk=self.pk)
                .values_list("title", "language", "author_id")
                .first()
            )
            ripple = old != (self.title, self.language, self.author_id)
        super().save(*args, **kwargs)
        # The book's OWN vector is one small row, so no comparison first.
        if _touches(kwargs, _BOOK_VECTOR_FIELDS):
            fts.refresh_row("book", self)
        if ripple:
            fts.refresh_book_chapters(self)

    @property
    def chapter_count(self) -> int:
        return self.chapters.count()


class ChapterManager(models.Manager):
    def get_by_natural_key(self, slug, language, order):
        return self.get(book__slug=slug, book__language=language, order=order)


class Chapter(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="chapters")
    # 1-based position within the book.
    order = models.PositiveIntegerField()
    title = models.CharField(max_length=300, blank=True)
    # Cleaned, structured HTML (paragraphs, headings, blockquotes).
    body_html = models.TextField()
    # Answered study questions for the end of the chapter — the young-reader
    # editions' "Talk about it": a list of {"question", "answer"} objects, both
    # PLAIN TEXT (rendered escaped, so no sanitize path), the answers written for
    # the adult reading along. As `Sermon.study_questions`: agent-written,
    # grounded strictly in this chapter, shipped in the book's fixture and
    # upserted by seed_books; an empty list shows nothing.
    study_questions = models.JSONField(default=list, blank=True)
    # One or two sentences of PLAIN TEXT on what happens in this chapter,
    # grounded strictly in it: the reader's "In this chapter" note, the next
    # chapter's "Previously:" line and, when present, the chapter page's meta
    # description. Fixture-owned like `study_questions`; blank shows nothing.
    summary = models.TextField(blank=True, default="")
    # Plain text derived from body_html — what full-text search matches and
    # snippets. Kept by save(); fixture loads bypass save(), so the
    # backfill_body_text command (run on every deploy) fills any gaps.
    body_text = models.TextField(blank=True, default="")
    # Words in body_html — derived and kept by the same save() as body_text.
    # Spent on the per-chapter reading time in the TOC, the length sort on the
    # shelf, and the totals under a book and under a reading plan.
    word_count = models.PositiveIntegerField(default=0)
    # Stored tsvector (Postgres only; NULL on SQLite). Kept by save() +
    # backfill_search_vectors; GIN-indexed in migration 0041. See library/fts.py.
    search_vector = SearchVectorField(null=True, editable=False, serialize=False)
    # When this chapter's Bible citations were last indexed (see
    # ChapterCitation + the index_citations release step). Cleared by save()
    # so a body edit triggers reindexing on the next deploy.
    citations_indexed_at = models.DateTimeField(
        null=True, editable=False, serialize=False
    )

    # md5 of the corrections code's version + body_html, from the last time
    # apply_body_corrections settled this body (library/deploy_fingerprints).
    # Lets that release step skip every body it has already judged instead of
    # reading the whole corpus. DB-only, like the digests.
    corrections_key = models.CharField(
        max_length=32, blank=True, default="", editable=False, serialize=False
    )

    objects = ChapterManager()

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["book", "order"], name="uniq_chapter_book_order"
            ),
        ]
        indexes = [
            # index_citations runs on EVERY deploy and asks for the chapters it
            # has not stamped yet — `filter(citations_indexed_at__isnull=True)`.
            # In the steady state that is zero rows, but finding them was a scan
            # of the whole corpus. A PARTIAL index holds only the unstamped
            # rows, so the usual answer ("none") is an empty index lookup, and
            # the index itself stays tiny.
            models.Index(
                fields=["citations_indexed_at"],
                condition=models.Q(citations_indexed_at__isnull=True),
                name="idx_chapter_uncited",
            ),
        ]

    def natural_key(self):
        return self.book.natural_key() + (self.order,)

    natural_key.dependencies = ["library.book"]

    def __str__(self) -> str:
        return f"{self.book.slug}/{self.order} — {self.title}"

    def save(self, *args, **kwargs):
        from .text import html_to_text, word_count

        self.body_text = html_to_text(self.body_html)
        self.word_count = word_count(self.body_html)
        update_fields = kwargs.get("update_fields")
        if update_fields is None or "body_html" in update_fields:
            # A body change invalidates the citation index; the index_citations
            # release step re-scans stamp-cleared chapters on the next deploy.
            self.citations_indexed_at = None
            if update_fields is not None:
                kwargs["update_fields"] = list(update_fields) + [
                    "body_text",
                    "word_count",
                    "citations_indexed_at",
                ]
        super().save(*args, **kwargs)
        # Skip the vector rebuild when a scoped save touches no indexed field
        # (it re-tokenises the whole body — pure waste for a flag flip).
        # Both the FK name and its attname: update_fields accepts either.
        if update_fields is None or not {
            "title", "body_html", "body_text", "book", "book_id"
        }.isdisjoint(update_fields):
            fts.refresh_chapter(self)


class ChapterCitation(models.Model):
    """One Bible reference cited in a chapter's text, as a verse-id span.

    Spans use pythonbible's numeric verse ids (BBBCCCVVV), so range overlap
    against a query's verse ids finds a chapter that cites "John 3:14-21" when
    the reader searches "John 3:16". Populated by the index_citations release
    step from body_text; `count` records how often the same span recurs in the chapter.
    """

    chapter = models.ForeignKey(
        Chapter, on_delete=models.CASCADE, related_name="citations"
    )
    ref_text = models.CharField(max_length=80)
    start_verse_id = models.IntegerField()
    end_verse_id = models.IntegerField()
    count = models.PositiveSmallIntegerField(default=1)

    class Meta:
        indexes = [
            models.Index(
                fields=["start_verse_id", "end_verse_id"],
                name="idx_citation_span",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["chapter", "start_verse_id", "end_verse_id"],
                name="uniq_citation_chapter_span",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.chapter_id} cites {self.ref_text}"


class SermonManager(models.Manager):
    def get_by_natural_key(self, slug, language):
        return self.get(slug=slug, language=language)


class Sermon(models.Model):
    """A single sermon by an author — like a Book, but a standalone piece with no
    chapters. Grouped under the author and listed on the /sermons shelf.
    """

    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="sermons")
    # Canonical identifier shared across languages, unique per language.
    slug = models.SlugField(max_length=180)
    language = models.CharField(max_length=10, default="en")

    title = models.CharField(max_length=300)
    # The sermon's text — e.g. "John 3:16" or "Isaiah 45:22".
    scripture_ref = models.CharField(max_length=160, blank=True)
    # Provenance / translation status — shares Book's vocabulary so a machine
    # translation carries the same "awaiting native review" trust badge.
    source_type = models.CharField(
        max_length=20,
        choices=Book.SourceType.choices,
        default=Book.SourceType.PUBLIC_DOMAIN,
    )
    # When it was preached, if known (day precision optional — see year note).
    preached_on = models.DateField(null=True, blank=True)
    # An "In brief" TL;DR (2–4 sentences, plain text). AI-drafted off-server
    # and shipped in the sermon's fixture file, per the pipeline's founding
    # rule (prod holds no model credentials); blank = the reader shows none.
    summary = models.TextField(blank=True, default="")
    # "Main points": 3-5 short plain-text strings, in the sermon's own order,
    # each a point the preacher actually makes. Shown in a box under the "In
    # brief" standfirst, because a 7,000-word sermon is a wall of text to a
    # skimming reader and to an answer engine alike. Fixture-owned like
    # `summary` (drafted off-server, grounded strictly in this sermon); per
    # language like every sermon row field; [] = no box.
    main_points = models.JSONField(default=list, blank=True)
    # Answered study questions: a list of {"question", "answer"} objects, both
    # PLAIN TEXT (no HTML — rendered as escaped text, so no sanitize path). Like
    # `summary`: AI-drafted off-server, grounded strictly in this sermon, shipped
    # in the fixture; the reader shows a "Questions for reflection" section and
    # the page emits FAQPage JSON-LD. Empty list = nothing shown. See the
    # `sermon-questions` skill for the generation + review pipeline.
    study_questions = models.JSONField(default=list, blank=True)
    # Cleaned, structured HTML body (paragraphs, headings, blockquotes).
    body_html = models.TextField()
    # Plain text derived from body_html; what full-text search indexes.
    body_text = models.TextField(blank=True, default="")
    # Words in body_html — derived and kept by save(), as on Chapter.
    word_count = models.PositiveIntegerField(default=0)
    # Stored tsvector (Postgres only; NULL on SQLite). Kept by save() +
    # backfill_search_vectors; GIN-indexed in migration 0041. See library/fts.py.
    search_vector = SearchVectorField(null=True, editable=False, serialize=False)
    # As on Chapter: the last body apply_body_corrections settled.
    corrections_key = models.CharField(
        max_length=32, blank=True, default="", editable=False, serialize=False
    )
    source_url = models.URLField(blank=True)
    # Free-text rights / permission / credit note, the twin of Book.attribution.
    # Blank for a public-domain sermon (the reader then shows its generic
    # "public domain" line); set for a work used by permission, where it both
    # RECORDS the grant and REPLACES that line on the page — so a copyrighted
    # sermon is never mislabelled public domain. Fixture-owned prose, updated on
    # every deploy (in SERMON_FIELDS, not create-only).
    attribution = models.TextField(blank=True, default="")

    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    # Translation staleness (library/translation_staleness.py, refreshed every
    # deploy). ``content_digest`` fingerprints this row's own text as of the last
    # deploy; ``english_digest`` — on a translation only — is the English
    # edition's content_digest when this translation was last (re)made. They
    # differ once the English changes and the translation doesn't. DB-only: not
    # in the fixture, so the seeds never touch them — and `serialize=False`, so
    # no dump or hand-serialized work file carries them either.
    content_digest = models.CharField(max_length=64, blank=True, default="", serialize=False)
    english_digest = models.CharField(max_length=64, blank=True, default="", serialize=False)
    # md5 of the text content_digest was computed from (hashed in SQL), so
    # refresh_translation_digests re-reads only rows whose text moved.
    digest_source = models.CharField(
        max_length=32, blank=True, default="", editable=False, serialize=False
    )
    updated_at = models.DateTimeField(auto_now=True)

    objects = SermonManager()

    class Meta:
        ordering = ["sort_order", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["slug", "language"], name="uniq_sermon_slug_language"
            ),
            _title_not_blank("title", "sermon"),
        ]
        indexes = [
            # SermonListView, and the topic/author attach paths — same shape and
            # same reason as idx_book_shelf.
            models.Index(
                fields=["language", "is_published", "sort_order", "title"],
                name="idx_sermon_shelf",
            ),
        ]

    def natural_key(self):
        return (self.slug, self.language)

    natural_key.dependencies = ["library.author"]

    def __str__(self) -> str:
        return f"{self.title} — {self.author.name} ({self.language})"

    def save(self, *args, **kwargs):
        from .text import html_to_text, word_count

        _require_title(self, kwargs)
        self.body_text = html_to_text(self.body_html)
        self.word_count = word_count(self.body_html)
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "body_html" in update_fields:
            kwargs["update_fields"] = list(update_fields) + [
                "body_text",
                "word_count",
            ]
        super().save(*args, **kwargs)
        # Skip the vector rebuild when a scoped save touches no indexed field
        # (e.g. approve_sermon_translation flips only source_type).
        # Both the FK name and its attname: update_fields accepts either.
        if update_fields is None or not {
            "title", "body_html", "body_text", "scripture_ref",
            "author", "author_id", "language",
        }.isdisjoint(update_fields):
            fts.refresh_sermon(self)


class ArticleManager(_DeferredVectorManager):
    def get_by_natural_key(self, slug, language):
        return self.get(slug=slug, language=language)


class Article(models.Model):
    """A devotional / theological article — original site writing, NOT a
    public-domain work and NOT attributed to anyone.

    Articles are the SEO layer: they answer the questions people search
    ("how to trust God", "what does it mean to abide in Christ") and funnel the
    reader into the library via the ``related`` links at the end. Unlike a Book
    or Sermon there is **no author FK** — an article is simply a page on the
    site, so nothing on it claims a byline.

    Everything else follows the per-language row convention: ``slug`` is the
    canonical identifier shared across translations, unique per language, with no
    English fallback. English is where they start, but translations exist (fr,
    lg, es, pt, sw) and a translated article is simply another row on the same
    slug — so code reading articles must filter by language rather than assume
    English. This docstring said "English is the only language today" long after
    that stopped being true, and two separate callers were written to gate on
    English because of it.
    """

    # Canonical, language-agnostic identifier shared across translations.
    slug = models.SlugField(max_length=180)
    language = models.CharField(max_length=10, default="en")

    # The on-page headline — the warm, human H1, and the display title
    # everywhere the article is listed.
    h1 = models.CharField(max_length=300)
    # The SEO <title> tag, which leads with the keyword. Blank falls back to h1,
    # so a title only differs from the headline when it needs to.
    meta_title = models.CharField(max_length=300, blank=True)
    # The standfirst: a short summary shown under the H1 and reused as the meta
    # description. Like Book.description, one field serves the page and the crawl.
    description = models.TextField(blank=True)
    # Kept by save() + backfill_search_vectors (library/fts.py, migration 0207).
    search_vector = SearchVectorField(null=True, editable=False, serialize=False)
    # The article body as cleaned, structured HTML. Carries pull-quotes and
    # internal links, so it is sanitized with the RICH (bio) profile, not the
    # narrow chapter one — see backend/CLAUDE.md on the two sanitize profiles.
    body_html = models.TextField()

    # The funnel. A list of soft references to the works this article sends the
    # reader to, rendered as the "Read next" block:
    #   [{"type": "book"|"sermon"|"author", "slug": "..."}, ...]
    # Soft references (not FKs) so they are language-agnostic and survive a
    # re-import, exactly like TopicBook.book_slug.
    related = models.JSONField(default=list, blank=True)

    # Answer-first Questions and Answers: a list of {"question", "answer"}
    # objects, both PLAIN TEXT (rendered escaped, so no sanitize path), each
    # answer a short 40–60 word reply drawn strictly from the article's own body.
    # The page shows them under the standfirst-led body as "Questions and
    # Answers" and emits FAQPage JSON-LD, the same contract as Book.qa. Per
    # language like every other field: a translation without its own set shows
    # none. Empty list = nothing shown.
    qa = models.JSONField(default=list, blank=True)

    # Provenance / translation status — shares Book's vocabulary (as Sermon does)
    # so a machine translation carries the same "awaiting native review" trust
    # badge and the approve command can flip it. English originals stay
    # public_domain by default; a translated row ships ai_unreviewed until a
    # native speaker signs it off. See backend/CLAUDE.md on never presenting an
    # unreviewed translation as an original.
    source_type = models.CharField(
        max_length=20,
        choices=Book.SourceType.choices,
        default=Book.SourceType.PUBLIC_DOMAIN,
    )
    source_url = models.URLField(blank=True)

    # Reading-time source: the article's word count, derived from body_html on
    # save() (the same as Chapter/Sermon). Drives the "N min read" estimate on
    # the index cards and the article-page eyebrow. A save()-bypassing write
    # (loaddata on a fresh DB) leaves it zero until backfill_word_count fills it.
    word_count = models.PositiveIntegerField(default=0)

    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    # Translation staleness (library/translation_staleness.py, refreshed every
    # deploy). ``content_digest`` fingerprints this row's own text as of the last
    # deploy; ``english_digest`` — on a translation only — is the English
    # edition's content_digest when this translation was last (re)made. They
    # differ once the English changes and the translation doesn't. DB-only: not
    # in the fixture, so the seeds never touch them — and `serialize=False`, so
    # no dump or hand-serialized work file carries them either.
    content_digest = models.CharField(max_length=64, blank=True, default="", serialize=False)
    english_digest = models.CharField(max_length=64, blank=True, default="", serialize=False)
    # md5 of the text content_digest was computed from (hashed in SQL), so
    # refresh_translation_digests re-reads only rows whose text moved.
    digest_source = models.CharField(
        max_length=32, blank=True, default="", editable=False, serialize=False
    )
    updated_at = models.DateTimeField(auto_now=True)

    objects = ArticleManager()

    class Meta:
        base_manager_name = "objects"  # see _DeferredVectorManager
        ordering = ["sort_order", "h1"]
        constraints = [
            models.UniqueConstraint(
                fields=["slug", "language"], name="uniq_article_slug_language"
            ),
            _title_not_blank("h1", "article"),
        ]
        indexes = [
            # ArticleListView: filter(language, is_published) then
            # order_by(sort_order, h1) — same shape and reason as idx_book_shelf.
            models.Index(
                fields=["language", "is_published", "sort_order", "h1"],
                name="idx_article_shelf",
            ),
        ]

    def natural_key(self):
        return (self.slug, self.language)

    # No `dependencies`: unlike Book/Sermon, an article has no author FK to load
    # first, so it can seed in any order.

    def __str__(self) -> str:
        return f"{self.h1} ({self.language})"

    def save(self, *args, **kwargs):
        # word_count is derived from the body (there is no body_text on an
        # article), so a scoped save() that touches body_html carries it too.
        # search_vector reads only the titling, and is refreshed after.
        from .text import word_count

        _require_title(self, kwargs, "h1")
        self.word_count = word_count(self.body_html)
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "body_html" in update_fields:
            kwargs["update_fields"] = list(update_fields) + ["word_count"]
        super().save(*args, **kwargs)
        if _touches(kwargs, _ARTICLE_VECTOR_FIELDS):
            fts.refresh_row("article", self)


class PlanManager(_DeferredVectorManager):
    def get_by_natural_key(self, slug, language):
        return self.get(slug=slug, language=language)


class Plan(models.Model):
    """A curated, daily-cadence reading plan: one chapter per day, in order.

    Like books, plans are addressed by ``slug`` + ``language`` so the same plan
    can exist per translation. Days reference chapters by (book_slug,
    chapter_order) rather than FK — the same soft-reference convention the
    reading app uses, so plans survive book re-imports.
    """

    slug = models.SlugField(max_length=160)
    language = models.CharField(max_length=10, default="en")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    # Kept by save() + backfill_search_vectors (library/fts.py, migration 0207).
    search_vector = SearchVectorField(null=True, editable=False, serialize=False)
    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PlanManager()

    class Meta:
        base_manager_name = "objects"  # see _DeferredVectorManager
        ordering = ["sort_order", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["slug", "language"], name="uniq_plan_slug_language"
            ),
            _title_not_blank("title", "plan"),
        ]

    def natural_key(self):
        return (self.slug, self.language)

    def __str__(self) -> str:
        return f"{self.title} ({self.language})"

    def save(self, *args, **kwargs):
        _require_title(self, kwargs)
        super().save(*args, **kwargs)
        if _touches(kwargs, _PLAN_VECTOR_FIELDS):
            fts.refresh_row("plan", self)


class PlanDayManager(models.Manager):
    def get_by_natural_key(self, slug, language, day):
        return self.get(plan__slug=slug, plan__language=language, day=day)


class PlanDay(models.Model):
    """One day's reading: a book chapter OR an article, never both — or, in a
    year-long devotional's plan, one dated entry of a month chapter.

    Both are soft references in the plan's own language (see ``Plan``). A book
    day sets ``book_slug`` + ``chapter_order``; an article day sets
    ``article_slug`` and leaves the other two empty; an entry day is a chapter
    day that also sets ``entry_date``. A chapter day may read a run of its
    book's chapters (``chapter_count``, ``chapter_orders``). The check
    constraints hold those shapes in the DB, and ``kind`` names them, so
    nothing downstream has to guess.
    """

    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="days")
    # 1-based day within the plan.
    day = models.PositiveIntegerField()
    book_slug = models.SlugField(max_length=160, blank=True, default="")
    chapter_order = models.PositiveIntegerField(null=True, blank=True)
    article_slug = models.SlugField(max_length=180, blank=True, default="")
    # A year-long devotional's day (library/daily_readings): the one dated
    # entry, as "MM-DD", that this day reads out of ``chapter_order``'s month
    # chapter. Blank on every other day, which reads the whole chapter.
    entry_date = models.CharField(max_length=5, blank=True, default="")
    # How many chapters the day reads, from ``chapter_order`` on, in its one
    # book: 1 everywhere but a plan that reads several a day (Bible in a Year,
    # three or four chapters of Genesis on day 1). A day never spans two books,
    # so one book slug and a run of orders say all of it.
    chapter_count = models.PositiveSmallIntegerField(default=1)

    objects = PlanDayManager()

    class Meta:
        ordering = ["day"]
        constraints = [
            models.UniqueConstraint(fields=["plan", "day"], name="uniq_plan_day"),
            models.CheckConstraint(
                condition=(
                    (
                        models.Q(article_slug="", chapter_order__isnull=False)
                        & ~models.Q(book_slug="")
                    )
                    | (
                        models.Q(book_slug="", chapter_order__isnull=True)
                        & ~models.Q(article_slug="")
                    )
                ),
                name="planday_chapter_xor_article",
            ),
            # A devotional's entry day is a chapter day that reads one entry
            # of it: never on an article day.
            models.CheckConstraint(
                condition=models.Q(entry_date="")
                | (
                    models.Q(article_slug="", chapter_order__isnull=False)
                    & ~models.Q(book_slug="")
                ),
                name="planday_entry_is_a_chapter_day",
            ),
            # Several chapters only on a plain chapter day: an article or a
            # devotional's entry is one reading, and no day reads none.
            models.CheckConstraint(
                condition=models.Q(chapter_count=1)
                | (
                    models.Q(chapter_count__gt=1, article_slug="", entry_date="")
                    & ~models.Q(book_slug="")
                ),
                name="planday_chapter_run_is_a_chapter_day",
            ),
        ]

    @property
    def kind(self) -> str:
        """"entry" (one dated entry of a devotional's month chapter),
        "article" or "chapter" — what this day reads. The one place that asks."""
        if self.entry_date:
            return "entry"
        return "article" if self.article_slug else "chapter"

    @property
    def chapter_orders(self) -> range:
        """The chapter orders this day reads, in order — empty on an article
        day. One for every day but a multi-chapter one (``chapter_count``)."""
        if self.chapter_order is None:
            return range(0)
        return range(self.chapter_order, self.chapter_order + self.chapter_count)

    def natural_key(self):
        return self.plan.natural_key() + (self.day,)

    natural_key.dependencies = ["library.plan"]

    def __str__(self) -> str:
        target = self.article_slug or f"{self.book_slug}/{self.chapter_order}"
        return f"{self.plan_id} day {self.day} → {target}"


class Quote(models.Model):
    """One sourced sentence from a work, for the author's quote page.

    THE POINT IS THE SOURCING. Quote queries are large and are served today by
    aggregators that publish unattributed — often misattributed — lines. The one
    thing they cannot fake is the citation, so every row here points at the exact
    work, chapter and PARAGRAPH the sentence came from, and the card shows it.
    A quote whose source cannot be named has no business on the page.

    `paragraph` indexes the body's TOP-LEVEL CHILDREN, which is the unit the
    reader's `?p=` jump counts — not the <p> elements alone. Any chapter with an
    <h2> makes those two disagree, and the reader would land in the wrong place.

    `reviewed` is the publication gate and mirrors the translation pipeline's
    trust model: extraction is mechanical plus judgement, and neither is a human
    saying "yes, print this under his name". Nothing reaches a reader until
    `approve_quotes` runs. The public serializer filters on it.
    """

    #: Stable identity for the seed: author slug + a hash of the normalised text,
    #: so re-running extraction updates a row rather than duplicating it, and a
    #: reworded quote is a new row rather than a silent edit of an approved one.
    #: It is also the quote's PERMANENT public address — the per-quote page will
    #: be served at it — so a text REPAIR must keep this slug (edit the row in
    #: place), and only a genuinely new quotation earns a fresh hash. The
    #: extraction skill states the rule; seed_quotes never rewrites the slug (it
    #: is the match key), and tests_quotes guards the edit-in-place path.
    slug = models.SlugField(max_length=80, unique=True)
    author = models.ForeignKey(Author, on_delete=models.CASCADE, related_name="quotes")
    text = models.TextField()
    # Exactly one of these carries the source; a quote with neither is unsourced
    # and the fixture gate rejects it.
    chapter = models.ForeignKey(
        "Chapter", on_delete=models.CASCADE, null=True, blank=True, related_name="quotes"
    )
    sermon = models.ForeignKey(
        Sermon, on_delete=models.CASCADE, null=True, blank=True, related_name="quotes"
    )
    paragraph = models.PositiveIntegerField()
    reviewed = models.BooleanField(default=False)
    # The devotional themes this sentence is filed under — what powers the
    # "Quotes on Prayer" and "Andrew Murray Quotes on Prayer" pages. A quote may
    # sit under several themes; the tags are curated in `quote_seed.py` where the
    # sentence is visible, and (unlike `reviewed`) re-asserted every deploy, so a
    # re-tag ships. Public pages still filter on `reviewed`, so a tagged-but-
    # unreviewed quote reaches no reader.
    topics = models.ManyToManyField(
        "QuoteTopic", related_name="quotes", blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["slug"]

    def natural_key(self):
        return (self.slug,)

    def __str__(self) -> str:
        return f"{self.author.slug}: {self.text[:48]}"


class QuoteTopic(models.Model):
    """A devotional theme a quotation can be filed under — e.g. "Prayer".

    DELIBERATELY A SEPARATE VOCABULARY from ``Topic`` (the shelves of works).
    A quote theme is finer and more numerous than a book shelf, and the two
    audiences differ: ``Topic`` is "which books are about prayer", this is
    "the memorable lines on prayer". Reusing ``Topic`` would either strand
    themes that hold no books as empty rows on the ``/topics`` browse, or force
    every theme to double as a book shelf. Membership is a plain M2M from
    ``Quote`` (``Quote.topics``), tagged in ``quote_seed.py``.

    English-only in practice, exactly as the quotes are: the sentences are lifted
    from English works and every citation names an English chapter. ``title`` is
    the standalone label ("Prayer", "The Holy Spirit"); the page composes
    "Quotes on …" from it, lowercasing a leading article for the running form.
    """

    slug = models.SlugField(max_length=80, unique=True)
    title = models.CharField(max_length=120)
    # A one-line description shown on the topic page and its index card, and used
    # as the page's meta description.
    blurb = models.TextField(blank=True)
    # A themed Scripture epigraph shown on the topic page — the same furniture
    # the work-topic pages carry (public-domain wording).
    scripture_ref = models.CharField(max_length=120, blank=True)
    scripture_text = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "title"]

    def natural_key(self):
        return (self.slug,)

    def __str__(self) -> str:
        return self.title


class Topic(models.Model):
    """A curated topical shelf — a themed grouping of works (e.g. "On Prayer").

    A topic is language-agnostic: unlike Book/Plan there is a *single* Topic row
    per subject, and its members are referenced by canonical ``book_slug`` (a
    soft reference, like PlanDay), so one topic serves every language and each
    reader sees the members that exist in their language. Prose (title,
    description) is translated in a side-table (``TopicTranslation``), the same
    pattern Author uses, and falls back to the English original per field.
    """

    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    # SEO overrides for the topic page's <title> and <meta description>. Both
    # optional: when blank the reader falls back to "<title> — Ochorus" and to
    # `description`. English lives here; per-language values ride
    # `TopicTranslation` like the prose above, so a locale with no override
    # keeps its localized default (the no-fallback rule of `_localized`).
    seo_title = models.CharField(max_length=200, blank=True)
    meta_description = models.CharField(max_length=320, blank=True)
    # A themed Scripture epigraph shown on the topic page (public-domain wording).
    scripture_ref = models.CharField(max_length=120, blank=True)
    scripture_text = models.TextField(blank=True)
    # Answered Questions & Answers about the shelf: a list of {"question",
    # "answer"} objects, both PLAIN TEXT (no HTML — rendered as escaped text, so
    # no sanitize path). Ochorus's own writing about the topic, grounded in it;
    # translated in the side-table like the prose above. The reader shows a
    # "Questions and Answers" section and the page emits FAQPage JSON-LD. Empty
    # list = nothing shown. See the `content-questions` skill.
    qa = models.JSONField(default=list, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "title"]

    def __str__(self) -> str:
        return self.title

    def _localized(self, field: str, language: str, *, fallback: bool = False) -> str:
        """A translated prose field in ``language``.

        Returns ``""`` when untranslated rather than the English original — see
        ``Author._localized``. Pass ``fallback=True`` for admin/coverage surfaces.

        Reads ``self.translations.all()`` (not ``.filter()``) so a caller that
        prefetched translations pays no extra query.
        """
        if language and language != "en":
            tr = next((t for t in self.translations.all() if t.language == language), None)
            if tr and getattr(tr, field):
                return getattr(tr, field)
            return getattr(self, field) if fallback else ""
        return getattr(self, field)

    def title_for(self, language: str, *, fallback: bool = False) -> str:
        return self._localized("title", language, fallback=fallback)

    def description_for(self, language: str, *, fallback: bool = False) -> str:
        return self._localized("description", language, fallback=fallback)

    def seo_title_for(self, language: str, *, fallback: bool = False) -> str:
        return self._localized("seo_title", language, fallback=fallback)

    def meta_description_for(self, language: str, *, fallback: bool = False) -> str:
        return self._localized("meta_description", language, fallback=fallback)

    def scripture_ref_for(self, language: str, *, fallback: bool = False) -> str:
        return self._localized("scripture_ref", language, fallback=fallback)

    def scripture_text_for(self, language: str, *, fallback: bool = False) -> str:
        return self._localized("scripture_text", language, fallback=fallback)

    def qa_for(self, language: str, *, fallback: bool = False) -> list:
        """The editorial Q&A list in ``language``; ``[]`` when untranslated.

        Rides the same per-field localization as the prose accessors above, like
        ``Author.faq_for``: ``_localized`` treats an empty ``qa`` as "not
        translated here" (the no-fallback rule) and, in that absent non-fallback
        case, returns its string sentinel ``""`` — which the trailing ``or []``
        normalizes back to the empty list this list-typed field should yield.
        """
        return self._localized("qa", language, fallback=fallback) or []

    def is_translated_into(self, language: str) -> bool:
        """Whether this shelf has a usable title in ``language``.

        A topic is a curatorial label; without a translated title there is
        nothing honest to render, so untranslated shelves are omitted from a
        locale rather than shown in English. Its books stay reachable through
        the catalogue, search and their author pages.
        """
        return bool(self.title_for(language).strip())


class TopicTranslation(models.Model):
    """A translated copy of a Topic's title/description in one language.

    Kept in a side-table (rather than per-language Topic rows) so a topic stays
    a single subject across languages; the serializers fall back per-field to
    the English original when a translation is missing.
    """

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="translations"
    )
    language = models.CharField(max_length=10)
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    # Translated SEO overrides — the side-table twins of Topic.seo_title /
    # Topic.meta_description, surfaced by seo_title_for() / meta_description_for().
    # Blank until a locale ships one; readers fall back to the localized default,
    # not the English override (the no-fallback rule).
    seo_title = models.CharField(max_length=200, blank=True)
    meta_description = models.CharField(max_length=320, blank=True)
    scripture_ref = models.CharField(max_length=120, blank=True)
    scripture_text = models.TextField(blank=True)
    # Translated Q&A — the side-table twin of Topic.qa, surfaced by qa_for().
    # Empty until a translation ships; readers fall back to nothing, not English.
    qa = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["topic", "language"]
        constraints = [
            models.UniqueConstraint(
                fields=["topic", "language"], name="uniq_topic_translation"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.topic.slug} [{self.language}]"


class TopicBook(models.Model):
    """Membership of a work in a topic, by canonical ``book_slug``.

    A soft reference (like PlanDay) rather than an FK, so it's language-agnostic
    and survives book re-imports. A work may belong to several topics.
    """

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="entries")
    book_slug = models.SlugField(max_length=160)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["topic", "book_slug"], name="uniq_topic_book"
            ),
        ]
        indexes = [
            # BookDetailSerializer asks "which shelves is this book on?" on
            # every book page — a lookup by book_slug alone. The unique
            # constraint leads with topic_id, so it cannot serve it.
            models.Index(fields=["book_slug"], name="idx_topicbook_slug"),
        ]

    def __str__(self) -> str:
        return f"{self.topic.slug} ⊃ {self.book_slug}"


class TopicSermon(models.Model):
    """Membership of a sermon in a topic, by canonical ``sermon_slug``.

    The sermon companion to ``TopicBook`` — same soft-reference, language-
    agnostic pattern, so a topic lists a sermon slug and each language shows it
    if that sermon exists there.
    """

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="sermon_entries"
    )
    sermon_slug = models.SlugField(max_length=160)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["topic", "sermon_slug"], name="uniq_topic_sermon"
            ),
        ]
        indexes = [
            # The sermon counterpart of idx_topicbook_slug.
            models.Index(fields=["sermon_slug"], name="idx_topicsermon_slug"),
        ]

    def __str__(self) -> str:
        return f"{self.topic.slug} ⊃ {self.sermon_slug}"


class TopicArticle(models.Model):
    """Membership of an article in a topic, by canonical ``article_slug``.

    The article companion to ``TopicBook``/``TopicSermon`` — same soft-reference,
    language-agnostic pattern. This is what makes the funnel bidirectional: a
    topic page lists the articles about it, and (via ``_topic_chips``) an article
    shows which topics it belongs to.
    """

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="article_entries"
    )
    article_slug = models.SlugField(max_length=180)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["topic", "article_slug"], name="uniq_topic_article"
            ),
        ]
        indexes = [
            # The article counterpart of idx_topicbook_slug: the article detail
            # serializer asks "which topics is this article on?" by article_slug.
            models.Index(fields=["article_slug"], name="idx_topicarticle_slug"),
        ]

    def __str__(self) -> str:
        return f"{self.topic.slug} ⊃ {self.article_slug}"


class PersonRole(models.TextChoices):
    """How a person relates to a book they are named in but did not write.

    A curated distinction, not a derived one — it says why this bio hangs off
    this work, and lets the page phrase it ("the subject of" vs "mentioned in").
    """

    FEATURED = "featured", "Featured"      # a central figure of the book
    SUBJECT = "subject", "Subject"         # the book is largely about them
    MENTIONED = "mentioned", "Mentioned"   # a notable figure who appears in it


class BookPerson(models.Model):
    """A person FOUND IN a book — a bio the work points at, not its author.

    An anthology or biography names people who have their own author page (a
    bio), and this links the two so the book can offer "people in this book" and
    the bio can offer "appears in". It is deliberately NOT ``Book.author``:
    authorship says who wrote the work, this says who it is about or who walks
    through it, and a work has one of the first and any number of the second.

    Modelled like ``TopicBook``: a soft ``book_slug`` reference rather than an FK
    to a per-language ``Book`` row, so ONE row covers every language edition of
    the work (the person is the same in all of them) and it survives a book
    re-import. The ``person`` end IS an FK, because an ``Author`` is canonical and
    language-agnostic already (its prose lives in ``AuthorTranslation``) — the
    same reason ``Book.author`` is an FK. A person with no bio in the reader's
    language simply isn't shown there, the usual no-English-fallback rule.
    """

    book_slug = models.SlugField(max_length=160)
    person = models.ForeignKey(
        Author, on_delete=models.CASCADE, related_name="featured_in_books"
    )
    role = models.CharField(
        max_length=20, choices=PersonRole.choices, default=PersonRole.FEATURED
    )
    sort_order = models.PositiveIntegerField(default=0)
    # In an anthology that gives each figure a chapter (Brave for God, They Were
    # Young), the ``Chapter.order`` that tells this person's story — so the
    # young-reader hubs can open a face straight onto its story, in whatever
    # language the book is in. Null for a person the work only mentions, or a
    # single biography (the whole book is theirs).
    chapter = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            # Leads with book_slug, so it also serves BookDetail's "who is in
            # this book?" lookup (filter by book_slug alone) — no separate
            # single-column index needed, unlike TopicBook whose unique index
            # leads with topic_id. The reverse lookup ("what does this person
            # appear in?") goes through person_id, which the FK indexes for free.
            models.UniqueConstraint(
                fields=["book_slug", "person"], name="uniq_book_person"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.book_slug} ▷ {self.person.slug} ({self.role})"


class _TypedSearchManager(models.Manager):
    """Searches a reader finished typing — the default view of the log."""

    def get_queryset(self):
        return super().get_queryset().filter(superseded=False)


#: How long after a search a longer one that extends it still counts as the
#: same reader typing on. Search-as-you-type fires on a short debounce, so a
#: whole word lands well inside this; two strangers extending each other's
#: query in the same language within it is rare enough to ignore at this scale.
TYPEAHEAD_SECONDS = 15


def extends(earlier: str, later: str) -> bool:
    """``later`` is ``earlier`` typed further ("pra" → "prayer"), case-folded."""
    a, b = earlier.casefold(), later.casefold()
    return len(a) < len(b) and b.startswith(a)


class SearchQueryLog(models.Model):
    """One executed library search — anonymous by design (no user, ever).

    Written fail-open by SearchView and read only by analytics (the admin
    search report, attention and language-health signals, popular searches).
    Search-as-you-type logs every pause in typing, so "pra", "pray" and
    "prayer" arrive as three searches. When the longer one lands, the
    fragments it extends are marked ``superseded`` (see :meth:`record`), and
    the default manager hides them — so every report counts what readers
    actually searched for, and a prefix that matched nothing isn't a fake
    zero-result. ``all_rows`` still sees everything (pruning needs it). Rows
    older than 180 days are pruned by the trim_search_log release step.
    """

    query = models.CharField(max_length=200)
    language = models.CharField(max_length=10)
    # Capped at search.MAX_RESULTS (30) — zero vs nonzero is the meaningful
    # signal; don't average this expecting true match counts.
    result_count = models.PositiveIntegerField()
    # A "did you mean" hint was offered (only computed for zero-result queries).
    suggested = models.BooleanField(default=False)
    # A later search in the same language extended this one within
    # TYPEAHEAD_SECONDS — a keystroke on the way, not a search in its own right.
    superseded = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = _TypedSearchManager()
    all_rows = models.Manager()

    class Meta:
        ordering = ["-created_at"]
        # Internal lookups (deletes, related access) see every row, hidden or not.
        base_manager_name = "all_rows"
        indexes = [
            # Both the popular-searches endpoint and the admin search report
            # filter on created_at AND language. `created_at` alone is indexed
            # (db_index on the field), which makes the window cheap but still
            # reads every language's rows inside it.
            models.Index(fields=["language", "created_at"], name="idx_searchlog_lang_at"),
        ]

    def __str__(self) -> str:
        return f"{self.query!r} [{self.language}] → {self.result_count}"

    @classmethod
    def record(cls, query: str, language: str, result_count: int, suggested: bool):
        """Log one search, and retire the fragments it was typed from.

        The window holds a handful of rows (one language, a few seconds), so the
        prefix test runs in Python rather than as SQL string surgery.
        """
        from datetime import timedelta

        row = cls.objects.create(
            # One space between words: "behold  the lamb " is the same search.
            query=" ".join(query.split())[:200],
            language=language[:10],
            result_count=result_count,
            suggested=suggested,
        )
        recent = cls.objects.filter(
            language=row.language,
            created_at__gte=row.created_at - timedelta(seconds=TYPEAHEAD_SECONDS),
        ).exclude(pk=row.pk)
        fragments = [pk for pk, text in recent.values_list("pk", "query") if extends(text, row.query)]
        if fragments:
            cls.objects.filter(pk__in=fragments).update(superseded=True)
        return row


def fold_query(query: str) -> str:
    """A search as the admin reports group it: case-folded, one space between
    words. The key a triage decision is stored under, so "Esperando en Dios" and
    "esperando en dios " are one decision."""
    return " ".join(query.split()).lower()[:200]


class SearchDecision(models.Model):
    """What an admin decided about one search that found nothing, in one language.

    The admin Search page lists unanswered searches; without somewhere to record
    "this one's handled", every visit re-lists the same queries and the list
    trains its reader to skim it. A decision moves a query from the Open list to
    Handled (or Wanted). Undo deletes the row. Keyed on the folded query
    (:func:`fold_query`) and language, because a gap is per language: there is
    no English fallback.
    """

    class Outcome(models.TextChoices):
        #: The work exists in another language and a translation job was filed.
        TRANSLATE = "translate", "Translation queued"
        #: Not in the library in any language — the import shopping list.
        WANTED = "wanted", "Wanted"
        #: Not something Ochorus will carry (in copyright, off-topic, spam).
        OUT_OF_SCOPE = "out_of_scope", "Out of scope"
        #: The library has it under another word: readers' searches for the
        #: query run on ``target`` instead (search_triage.rules).
        SYNONYM = "synonym", "Synonym"
        #: Results came back but nobody opened one: ``target`` ("topic:prayer")
        #: leads the results as the best match.
        PINNED = "pinned", "Pinned best match"

    query = models.CharField(max_length=200)
    language = models.CharField(max_length=10)
    outcome = models.CharField(max_length=20, choices=Outcome.choices)
    #: What the outcome points at: the work a translation was queued for or the
    #: pinned page ("book:waiting-on-god"), or a synonym's word. Blank otherwise.
    target = models.CharField(max_length=200, blank=True)
    note = models.CharField(max_length=300, blank=True)
    decided_by = models.EmailField(blank=True)
    decided_at = models.DateTimeField()

    class Meta:
        ordering = ["-decided_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["query", "language"], name="uniq_searchdecision_query_lang"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.query!r} [{self.language}] → {self.outcome}"


class SearchClickLog(models.Model):
    """A search result a reader actually opened — anonymous, like the query log.

    The question ``SearchQueryLog`` cannot answer. A query that returns forty
    matches and a query that returns the RIGHT match are indistinguishable
    there: both are "found something". The zero-result report therefore sees
    only the loudest failure, while a query answered with forty near-misses
    looks like a success. This is the other half — what got opened, from which
    position, and of which kind.

    Deliberately NOT a foreign key to a ``SearchQueryLog`` row. Handing the
    browser a row id to post back would make an analytics table writable by
    anything that can guess an integer; keying on the query text instead keeps
    both tables independent and anonymous, and they still join in aggregate,
    which is all the report needs.

    Pruned by the same ``trim_search_log`` release step.
    """

    query = models.CharField(max_length=200)
    language = models.CharField(max_length=10)
    #: Which kind of hit was opened — one of library.search's types.
    result_type = models.CharField(max_length=20)
    #: How far down the rendered list the opened result sat, 1-based.
    #:
    #: Read it as "did they have to hunt", not as a relevance rank, and don't
    #: average it across views. The merged list is ordered by TYPE first (books
    #: before passages, see the frontend's GROUP_ORDER), so a sermon can't be
    #: position 1 whenever a book matched; and with a type facet selected the
    #: same column becomes the rank within that one type. The signal this table
    #: exists for is whether a result was opened at all — that part is exact.
    position = models.PositiveSmallIntegerField()
    #: WHICH result was opened, as the search page keys its rows ("book:humility",
    #: "chapter:humility:3"). What lets readers' choices shape the ranking
    #: (search.click_choices): the result most often opened for a query rises
    #: within its kind. Blank on rows from before it was recorded.
    result_key = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["language", "query"], name="searchclick_lang_query")]

    def __str__(self) -> str:
        return f"{self.query!r} [{self.language}] → {self.result_type} #{self.position}"


class Language(models.Model):
    """A content language the site knows about, and whether readers can see it.

    Before this table, "what languages exist" was spread across FOUR places that
    had to agree by hand: the translator's ``LANGUAGES`` (Bible + glossary), the
    frontend's UI locale list, its ``ADVERTISED_LOCALES``, and a
    ``LANGUAGE_NAMES`` display map that had drifted far enough to be missing
    Arabic while carrying five languages with no content at all. This row is the
    identity; the seed re-asserts it from ``library/language_seed.py`` each
    deploy. The translator's dict is gone — its Bible and glossary are fields
    below, so the row an admin creates is the row a translation job reads.

    ``status`` is the switch. Only ``LIVE`` languages are advertised to readers
    and to search engines. Because the reader is a *prerendered static site* —
    UI catalogues, pages, ``sitemap.xml`` and hreflang are all produced at build
    time — flipping this field cannot by itself change what a reader sees: a
    build has to run. The go-live action therefore changes status AND triggers a
    deploy; nothing here should imply an instant switch.

    There is deliberately no ``retired`` state and no review gate: taking a
    language back down is a status change to ``DRAFT`` (the next build stops
    advertising it), and translations go live wearing their "awaiting native
    review" badge rather than waiting on an approval step.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"  # known, not offered to readers
        TRANSLATING = "translating", "Translating"  # work in progress
        LIVE = "live", "Live"  # advertised: sitemap, hreflang, switcher

    code = models.CharField(max_length=10, primary_key=True)
    name = models.CharField(max_length=60, help_text="English name, e.g. Swahili")
    native_name = models.CharField(max_length=60, help_text="e.g. Kiswahili")
    # The Take Root translation code whose wording is authoritative for Scripture
    # in this language. Blank for the source language.
    bible_code = models.CharField(max_length=32, blank=True)
    bible_label = models.CharField(max_length=120, blank=True)
    # What that Bible is published under, and the credit its licence obliges us
    # to show. Blank means public domain — the norm here, and what every Bible in
    # the library was until Hindi. The IRV is CC BY-SA 4.0: Share-Alike binds
    # derivatives of the Bible text, not a library that quotes it, but BY still
    # wants the credit carried wherever the verses appear. Recording it as data
    # rather than a comment is what lets the readiness check refuse to launch a
    # language whose obligation nothing is discharging.
    bible_licence = models.CharField(
        max_length=60, blank=True, help_text="Blank for a public-domain text."
    )
    bible_attribution = models.CharField(
        max_length=300, blank=True, help_text="Credit line shown to readers."
    )
    # English term -> its rendering in this language, covering
    # translation.GLOSSARY_TERMS. It lives on the row rather than in code
    # because it is what makes a language added from the admin *translatable*:
    # the translate_* commands read this, so creating a row is enough to start
    # work. Repo-defined languages have theirs re-asserted from
    # library/language_seed.py each deploy.
    glossary = models.JSONField(default=dict, blank=True)
    # Typography the translation must set in the stored text itself, appended to
    # the translator's prompt. Only for a language whose marks the reader cannot
    # supply: smartQuotes.ts swaps one straight mark for one curly one, so
    # Japanese 「 」 has to come from the translation. Blank adds no rule.
    typography = models.TextField(blank=True)
    # Right-to-left script (Arabic, Hebrew…). The reader's paged mode honours it.
    rtl = models.BooleanField(default=False)
    # The language content is authored in — English. Exempt from every readiness
    # check, and never a translation target.
    is_source = models.BooleanField(default=False)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    # --- Readiness thresholds -------------------------------------------------
    # Per-language and admin-editable rather than one global constant: a language
    # with a big catalogue behind it should clear a higher bar than a first
    # beachhead language, and that judgement belongs to whoever is launching it.
    # 0 disables a check.
    min_books = models.PositiveIntegerField(default=5)
    # Stays 0 deliberately. A first launch stands on books and biographies; a
    # language with those and no sermons is still a good place to read, so
    # requiring them would block a launch on a format that isn't load-bearing.
    min_sermons = models.PositiveIntegerField(default=0)
    min_bios = models.PositiveIntegerField(default=3)
    # One translated plan. This defaulted to 0 on the stated grounds that "no
    # non-English language has ever had a published reading plan" — which was
    # simply wrong, read off a database that had not had `seed_plans` run.
    # Every live language has translated plans (lg 5, sw 3, es 2, pt 1), so the
    # premise for exempting them never held.
    min_plans = models.PositiveIntegerField(default=1)
    # Topic prose has no English fallback, so an untranslated shelf is hidden
    # rather than English — requiring all of them keeps the shelf page whole.
    require_all_topics = models.BooleanField(default=True)
    # The UI catalogue must be complete and translated: a missing message key or
    # a declared English placeholder renders in English, which is the least
    # visible way English leaks into a locale.
    require_complete_ui = models.BooleanField(default=True)
    went_live_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code}) — {self.status}"

    @property
    def is_live(self) -> bool:
        return self.status == self.Status.LIVE

    def natural_key(self):
        return (self.code,)


class LanguageHealthSnapshot(models.Model):
    """One language's health score on one day, so the admin page can show
    whether the work is moving it.

    Written by the scoreboard itself (``admin_views.health.record_snapshots``),
    on every deploy and whenever the page is opened, upserting today's row, so
    a day with any activity gets exactly one point and no extra cron service is
    needed. ``score_version`` is the formula that produced the row: the trend
    only compares rows scored the same way, so a change to the weights or a
    signal starts a fresh line instead of drawing a fake jump.

    ``language`` is the code, not a FK: a snapshot is history and outlives a
    registry row being renamed or removed.
    """

    language = models.CharField(max_length=10)
    date = models.DateField()
    score_version = models.PositiveSmallIntegerField()
    health = models.PositiveSmallIntegerField()
    readiness = models.FloatField()
    coverage = models.FloatField()
    review = models.FloatField()
    engagement = models.FloatField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["language", "date"], name="uniq_health_snapshot_language_date"
            )
        ]
        ordering = ["language", "date"]

    def __str__(self) -> str:
        return f"{self.language} {self.date}: {self.health}"


class ReviewOutcome(models.Model):
    """A reviewer's decision about one AI translation, and who made it.

    Deliberately a side-table rather than new values on ``Book.source_type`` /
    ``AuthorTranslation.reviewed``. Those two fields are load-bearing elsewhere:
    ``source_type`` drives the reader's "awaiting native review" badge and is
    create-only in ``seed_books`` / ``seed_sermons`` (so a deploy cannot walk an
    approval backwards), and ``reviewed`` tells ``seed_author_translations`` that
    an approver owns the wording. Neither can express "a human read this and it
    needs work" without breaking what already depends on them.

    So the approve path still flips the original field — nothing downstream
    changes — and this table records the decision *around* it: the outcome, the
    reason, the reviewer, the timestamp. That is what makes an approval
    undoable and auditable, and what gives a rejection somewhere to live
    instead of looking identical to "nobody has opened it yet".
    """

    class Kind(models.TextChoices):
        BOOK = "book", "Book"
        SERMON = "sermon", "Sermon"
        BIO = "bio", "Author bio"

    class Outcome(models.TextChoices):
        APPROVED = "approved", "Approved"
        NEEDS_WORK = "needs_work", "Needs work"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    # Natural key of the reviewed row, matching the fixture convention: a book
    # and a sermon may legitimately share a slug, which is why `kind` is part of
    # the uniqueness constraint rather than the slug alone.
    slug = models.SlugField(max_length=200)
    language = models.CharField(max_length=10)
    outcome = models.CharField(max_length=12, choices=Outcome.choices)
    note = models.TextField(blank=True)
    reviewer = models.EmailField(blank=True)
    decided_at = models.DateTimeField(auto_now_add=True)
    # Maker-checker: a reviewer who only holds ``review:act`` records a
    # *provisional* decision that does NOT flip ``source_type`` — the item stays
    # in the queue until someone with ``review:approve`` (or a super admin)
    # confirms it, which does the flip. ``confirmed_at`` unset ⇒ provisional;
    # ``reviewer`` stays the original proposer, ``confirmed_by`` is the approver
    # (they may differ — the two-person value of the workflow). A decision made
    # directly by an approver is confirmed on the spot (both set to them).
    confirmed_by = models.EmailField(blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-decided_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "slug", "language"], name="uniq_review_outcome"
            ),
        ]
        indexes = [models.Index(fields=["outcome", "language"])]

    @property
    def is_provisional(self) -> bool:
        """Recorded but not yet confirmed by an approver (so not applied)."""
        return self.confirmed_at is None

    def __str__(self) -> str:
        return f"{self.kind}:{self.slug} [{self.language}] {self.outcome}"


class AuditDismissal(models.Model):
    """An admin's acknowledgement that one advisory quality finding is accepted
    as-is — the content audit's "known-accepted list", made durable and undoable.

    The quality checks are heuristics with false positives: a legitimately short
    foreword trips ``tiny_chapters``, a chapter that ends on a scripture
    reference trips ``mid_sentence_splits``, a deliberate refrain trips
    ``duplicate_titles``. Without somewhere to record "a human looked and this is
    fine", every re-run re-lists the same accepted findings and the page trains
    its reader to ignore it. This table subtracts them and keeps a count so the
    check still shows the acceptance was a decision, not an oversight.

    Integrity findings are real structural defects and are deliberately NOT
    dismissible — they are fixed, not accepted (the dismiss endpoint rejects any
    check that is not a quality key).
    """

    #: The quality check key (e.g. ``giant_chapters``), matching the audit payload.
    #: Named ``check_key`` because ``check`` shadows ``Model.check()`` (E020); the
    #: API exposes it as ``check``. A bare CharField rather than TextChoices on
    #: purpose: the check catalogue is the shape of the audit payload, which lives
    #: in the view (``DISMISSIBLE_CHECKS``), and every write is validated against
    #: it there — so the enum has no second home to keep in sync on the model.
    check_key = models.CharField(max_length=40)
    #: Natural key of the flagged edition — a book is a per-language ROW sharing a
    #: slug, so language is part of the identity, not decoration.
    book = models.SlugField(max_length=200)
    language = models.CharField(max_length=10)
    #: The tail of the finding's identity: the chapter ``order`` for chapter-shaped
    #: checks, or the duplicated title for ``duplicate_titles``. Stringified so one
    #: column serves every check shape without a nullable-int/​nullable-text pair.
    #: Sized to the largest thing it can hold — a title (``Chapter.title`` /
    #: ``Book.title`` are max_length=300) — so accepting a long duplicate title
    #: can't overflow the column.
    ref = models.CharField(max_length=300)
    note = models.TextField(blank=True)
    reviewer = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["check_key", "book", "language", "ref"],
                name="uniq_audit_dismissal",
            ),
        ]
        indexes = [models.Index(fields=["check_key"])]

    def __str__(self) -> str:
        return f"{self.check_key}:{self.book} [{self.language}] {self.ref}"



class AuditScan(models.Model):
    """One run of the content audit: when, why, how much it read, what it found.

    The audit page used to know only its own cached scan ("Scanned 4 minutes
    ago"), so nobody could say whether the library was checked last night, how
    much of it a scan covered, or when an integrity defect first appeared. One
    row per recorded scan answers all three, and is what the nightly alert
    compares against (``library.content_audit``).

    Deliberately small: per-check TOTALS only, never the findings themselves —
    the findings are recomputed on demand, and a row a night for 180 days is
    what the retention rule keeps. The totals cover EVERY check so a per-check
    trend can be drawn from this table alone.
    """

    class Trigger(models.TextChoices):
        #: The nightly run (``manage.py audit_scan``, from the email cron).
        SCHEDULE = "schedule", "Scheduled"
        #: An admin pressed Re-run on the audit page.
        MANUAL = "manual", "Manual"

    class Alert(models.TextChoices):
        #: Not evaluated — manual scans never alert (see ``content_audit``).
        NOT_EVALUATED = "", "Not evaluated"
        #: Compared with the previous scheduled scan; no integrity check rose.
        NONE = "none", "Nothing worsened"
        SENT = "sent", "Alert sent"
        #: Something worsened but email is off / no recipient may be mailed.
        SKIPPED = "skipped", "Alert skipped"
        #: Something worsened and every send failed — the next scan retries.
        FAILED = "failed", "Alert failed"

    started_at = models.DateTimeField(db_index=True)
    duration_ms = models.PositiveIntegerField(default=0)
    trigger = models.CharField(max_length=10, choices=Trigger.choices)
    #: Book rows (one per language edition) and chapter rows the scan read.
    editions_scanned = models.PositiveIntegerField(default=0)
    chapters_scanned = models.PositiveIntegerField(default=0)
    #: ``ContentRevision`` at scan time — tells "content changed" from "the
    #: heuristics changed" when a total moves.
    content_revision = models.BigIntegerField(default=0)
    #: ``{check: total}`` for every integrity check.
    integrity = models.JSONField(default=dict)
    #: ``{check: open total}`` for every quality check — net of accepted
    #: findings, i.e. what the page's tiles show.
    quality = models.JSONField(default=dict)
    #: ``{check: accepted}`` — findings hidden by an ``AuditDismissal``, so the
    #: raw count (open + accepted) is recoverable for a trend.
    quality_accepted = models.JSONField(default=dict)
    alert = models.CharField(max_length=10, choices=Alert.choices, blank=True, default="")
    #: Which checks worsened / why a send was skipped or failed. Short.
    alert_note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [models.Index(fields=["trigger", "-started_at"])]

    def __str__(self) -> str:
        return f"audit scan {self.started_at:%Y-%m-%d %H:%M} ({self.trigger})"


class TranslationNote(models.Model):
    """One scripture reference in one translation, and where its wording came from.

    The translation pipeline already works this out and writes it into a pull
    request body, where it is invisible to the person who has to act on it. A
    verse recovered verbatim from our own shipped corpus needs no review; a verse
    the translator had to render itself is the actual review task, and there is
    currently no field anywhere that says which is which.

    Not a fixture model, and deliberately not part of the content file: content
    ships as one file per work so parallel translation jobs cannot collide, and
    threading review metadata into those files would reintroduce exactly that
    conflict. Upserted by the pipeline instead, like ``AuthorTranslation``.
    """

    class Status(models.TextChoices):
        MINED = "mined", "Mined verbatim from our corpus"
        SELF_RENDERED = "self_rendered", "Rendered by the translator — unverified"

    kind = models.CharField(max_length=10, choices=ReviewOutcome.Kind.choices)
    slug = models.SlugField(max_length=200)
    language = models.CharField(max_length=10)
    reference = models.CharField(max_length=64)
    status = models.CharField(max_length=16, choices=Status.choices)
    # Which shipped file the wording was taken from, for a mined verse. Free of
    # a FK on purpose: the source may be a book in another language's fixture,
    # and a dangling reference must never block a translation from shipping.
    source_file = models.CharField(max_length=200, blank=True)
    # Where in the body it appears, so the reviewer can be taken straight there.
    block_index = models.PositiveIntegerField(null=True, blank=True)
    # Provenance for the whole translation, repeated per row so a single query
    # answers "which job produced this, and how".
    job_issue = models.PositiveIntegerField(null=True, blank=True)
    pull_request = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["kind", "slug", "language", "block_index", "reference"]
        indexes = [models.Index(fields=["kind", "slug", "language"])]

    def __str__(self) -> str:
        return f"{self.reference} [{self.language}] {self.status}"


class VerseReview(models.Model):
    """A reviewer's decision about ONE flagged scripture quotation.

    `ReviewOutcome` records the same thing for a whole work, and that is the
    granularity that made the backlog immovable: 187 translations are
    `ai_unreviewed` and none is approved, because approving one means answering
    "is this 35-chapter book right, yes or no" with no way to work the specific
    lines. `TranslationNote` already says WHICH lines — a verse the translator
    rendered itself, rather than recovered verbatim from our corpus, is the
    actual review task — but nothing could record that a reviewer had settled
    one, so the list was read-only advice.

    A SEPARATE TABLE, and not a field on `TranslationNote`, for a reason that is
    not stylistic: `seed_translation_notes` re-seeds by `delete()` then
    `bulk_create()`, so a decision stored there would not merely be walked back
    on the next deploy — it would be destroyed. Keyed by the same natural key so
    the two join at read time, and the notes can be rebuilt from the repo as
    often as the pipeline likes without touching a human judgement.

    Keyed per TRANSLATION — (kind, slug, language, reference) — not per
    (language, reference) across the corpus. #972 proposed the latter, on the
    grounds that one verse is re-flagged in every book so one decision should
    settle them all. The shipped notes do not bear that out: 1,570 flagged
    quotations span 1,517 distinct (language, reference) pairs and only 48 pairs
    recur at all, so grouping would collapse 3% of the work — and a rendering
    right in one book can still be wrong in another.

    Nor is it keyed per SITE, which would be the ideal: 33 rows across three
    files flag the same reference twice in one work at genuinely different
    blocks (`the-way-to-god.pt` quotes Ephesians 3:19b at block 0 and again at
    block 22), and one decision covers both. There is no key that would separate
    them — 984 of the 1,570 flagged notes carry no `block_index` at all, so for
    two thirds of the corpus the site is simply not recorded. The reviewer is
    shown each occurrence and its wording, so nothing is hidden; the judgement
    is one per verse per translation, and the counts are computed over DISTINCT
    references so a work can actually reach "settled".
    """

    class Outcome(models.TextChoices):
        APPROVED = "approved", "Rendering is right"
        NEEDS_WORK = "needs_work", "Needs work"

    kind = models.CharField(max_length=10, choices=ReviewOutcome.Kind.choices)
    slug = models.SlugField(max_length=200)
    language = models.CharField(max_length=10)
    reference = models.CharField(max_length=64)
    outcome = models.CharField(max_length=12, choices=Outcome.choices)
    note = models.TextField(blank=True)
    reviewer = models.EmailField(blank=True)
    decided_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["kind", "slug", "language", "reference"]
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "slug", "language", "reference"],
                name="uniq_verse_review",
            ),
        ]
        # The review screen asks "which of THIS translation's verses are
        # settled", once per item it lists.
        indexes = [models.Index(fields=["kind", "slug", "language"])]

    def __str__(self) -> str:
        return f"{self.reference} [{self.language}] {self.outcome}"


class AdminAction(models.Model):
    """Who changed what, from the admin dashboard.

    Nothing recorded this. Eight endpoints under ``/api/admin/`` mutate the
    library or its configuration — a language created, its Bible code or
    glossary edited, its readiness bar moved, a language taken live, a
    translation job filed, an author created, a document published or taken
    down — and afterwards the only evidence any of it happened was the changed
    row itself.
    "Who took Hindi live, and when?" had no answer.

    Not a replacement for ``ReviewOutcome``, which already records a review
    decision far better than this could: the outcome, the reason, the reviewer,
    and enough to undo it. That is workflow STATE, and the review screen reads
    it. This is the flat, append-only record of every admin write including
    those, so that one table answers "what has been done here" without a reader
    having to know which workflow owned which decision.

    Append-only by intent — nothing updates or deletes a row — which is what
    makes it worth reading. It is also why it stores the actor's email as text
    rather than a foreign key: the record must survive the account.
    """

    class Action(models.TextChoices):
        LANGUAGE_CREATE = "language.create", "Language created"
        LANGUAGE_SETTINGS = "language.settings", "Language settings changed"
        LANGUAGE_THRESHOLDS = "language.thresholds", "Readiness thresholds changed"
        LANGUAGE_GO_LIVE = "language.go_live", "Language taken live"
        TRANSLATION_JOB = "translation.job", "Translation job filed"
        CONTENT_EDIT_JOB = "content.edit_job", "Content edit job filed"
        AUTHOR_CREATE = "author.create", "Author created"
        CONTENT_PUBLISH = "content.publish", "Document published"
        CONTENT_UNPUBLISH = "content.unpublish", "Document unpublished"
        REVIEW_DECIDE = "review.decide", "Review decision recorded"
        REVIEW_UNDO = "review.undo", "Review decision undone"
        TRANSLATION_MARK_CURRENT = (
            "translation.mark_current",
            "Translation confirmed current with its English",
        )
        AUDIT_DISMISS = "audit.dismiss", "Audit finding accepted as known"
        AUDIT_RESTORE = "audit.restore", "Audit finding acceptance undone"
        ROLE_GRANT = "role.grant", "Admin access granted"
        ROLE_REVOKE = "role.revoke", "Admin access revoked"
        BROADCAST_CREATE = "broadcast.create", "Broadcast created"
        BROADCAST_EDIT = "broadcast.edit", "Broadcast edited"
        BROADCAST_DELETE = "broadcast.delete", "Broadcast deleted"
        BROADCAST_SEND = "broadcast.send", "Broadcast sent"
        BROADCAST_SCHEDULE = "broadcast.schedule", "Broadcast scheduled"
        BROADCAST_CANCEL = "broadcast.cancel", "Broadcast canceled"
        BROADCAST_TEST = "broadcast.test", "Broadcast test sent"
        BROADCAST_PAUSE = "broadcast.pause", "Broadcast paused"
        BROADCAST_RESUME = "broadcast.resume", "Broadcast resumed"
        EMAIL_DIRECT = "email.direct", "Email sent to a reader"
        EMAIL_TEMPLATE_SAVE = "email.template_save", "Email template saved"
        EMAIL_TEMPLATE_DELETE = "email.template_delete", "Email template deleted"
        EMAIL_TRANSLATION_REQUEST = "email.translation_request", "Email translation requested"
        EMAIL_TRANSLATION_DRAFT = "email.translation_draft", "Email translation draft checked for"
        EMAIL_TRANSLATION_APPROVE = "email.translation_approve", "Email translation approved"
        EMAIL_AUTO_SETTINGS = "email.auto_settings", "Automatic email settings changed"
        EMAIL_AUTO_BUILD = "email.auto_build", "Automatic email built by hand"
        EMAIL_IMAGE_UPLOAD = "email.image_upload", "Email image uploaded"
        EMAIL_LIFECYCLE_EDIT = "email.lifecycle_edit", "Automated email edited"
        EMAIL_LIFECYCLE_PUBLISH = "email.lifecycle_publish", "Automated email published"
        EMAIL_LIFECYCLE_RESET = "email.lifecycle_reset", "Automated email reset"
        EMAIL_AUTOMATION_SAVE = "email.automation_save", "Automation saved"
        EMAIL_AUTOMATION_DELETE = "email.automation_delete", "Automation deleted"
        EMAIL_AUTOMATION_SWITCH = "email.automation_switch", "Automation switched on or off"
        EMAIL_AUTOMATION_TEST = "email.automation_test", "Automation test run sent"
        FEEDBACK_TRIAGE = "feedback.triage", "Reader feedback triaged"
        SEARCH_DECIDE = "search.decide", "Unanswered search triaged"
        SEARCH_UNDO = "search.undo", "Search triage undone"
        USER_DELETE = "user.delete", "Reader account deleted"
        # Privacy-sensitive READS — the only GETs this log records (see
        # ``audit.record_read``). A reader's email in the clear, or the reader
        # list leaving the building, is worth a row; a dashboard refresh is not.
        USER_VIEW = "user.view", "Reader's record opened with their email shown"
        USER_EXPORT = "user.export", "Reader list exported"
        DEPLOY_NOW = "deploy.now", "Deploy train started by hand"
        CHORE_MARK = "chore.mark", "Owed chore ticked or unticked"

    action = models.CharField(max_length=32, choices=Action.choices)
    #: Who, by email — the identity `IsAdminEmail` gates on. Blank only when a
    #: DEBUG-mode request carried no token at all.
    actor = models.EmailField(blank=True)
    #: What it acted on, in the shape the rest of the codebase names things:
    #: "language:sw", "book:humility:es", "author:andrew-murray". Free text
    #: because the targets are of different kinds and this table only has to be
    #: readable, never joined.
    target = models.CharField(max_length=200, blank=True)
    #: Whatever the endpoint thought was worth keeping — the fields that
    #: changed, the outcome, the count. Small by construction: a summary, not a
    #: copy of the request.
    detail = models.JSONField(default=dict, blank=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-at"]
        indexes = [
            models.Index(fields=["-at"], name="idx_adminaction_at"),
            models.Index(fields=["action", "-at"], name="idx_adminaction_action"),
            # One object's whole history: the activity screen can filter to a
            # single target, and this keyset-paginates it by descending id.
            models.Index(fields=["target", "-id"], name="idx_adminaction_target"),
        ]

    def __str__(self) -> str:
        return f"{self.action} {self.target} by {self.actor or 'unknown'}"


class JobHeartbeat(models.Model):
    """When each scheduled job last ran, and whether it worked.

    The email cron (``send_email_cron`` and the steps it chains), the nightly
    content audit and the deploy's ``release`` chain run outside any request,
    so nothing recorded them: a cron that stopped, or a step that started
    failing every tick, was invisible until a reader noticed the missing
    email. One row per job, updated in place — this table never grows — and
    read by the admin's System status page (``admin_views.status``).

    Written through :func:`library.heartbeat.beat`, never directly.
    """

    #: The job's stable name, e.g. ``"send_lifecycle_emails"`` or ``"release"``.
    name = models.CharField(max_length=60, unique=True)
    last_started_at = models.DateTimeField(null=True, blank=True)
    last_finished_at = models.DateTimeField(null=True, blank=True)
    #: The last run that finished without raising.
    last_ok_at = models.DateTimeField(null=True, blank=True)
    #: The last run's outcome: blank when it succeeded, else the error's text.
    last_error = models.TextField(blank=True)
    runs = models.PositiveIntegerField(default=0)

    def __str__(self) -> str:
        return f"{self.name} (last ok {self.last_ok_at})"


class ContentRevision(models.Model):
    """A monotonic counter of reader-visible content changed THROUGH the API.

    The prerendered reader and the public API's ETags both need to know when
    admin-borne content changed *without a deploy* — an import publish, a review
    approval, a language go-live. The repo content digest can't see those: it
    hashes files on disk, and those actions touch only the DB (library/http_cache
    spells this out). So every such mutation bumps this counter, through the one
    channel in ``library/invalidation.py``; the counter drives the deploy hook (so
    the static site rebuilds) and will key the public ETag (so a conditional
    request stops answering 304 the moment content changes).

    One row (``pk=1``). ``deploy_fired_*`` record the last hook fire so a burst of
    approvals coalesces into few rebuilds without leaving a change un-deployed.
    """

    revision = models.BigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    deploy_fired_at = models.DateTimeField(null=True, blank=True)
    deploy_fired_revision = models.BigIntegerField(default=0)

    def __str__(self) -> str:
        return f"content revision {self.revision}"

    @classmethod
    def bump(cls) -> int:
        """Increment the revision atomically and return the new value."""
        cls.objects.get_or_create(pk=1)
        # F() so two concurrent mutations can't both read N and write N+1.
        cls.objects.filter(pk=1).update(revision=models.F("revision") + 1)
        return cls.objects.values_list("revision", flat=True).get(pk=1)

    @classmethod
    def load(cls) -> ContentRevision:
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @classmethod
    def current(cls) -> int:
        """The revision as a single read, without creating the row.

        For the read path (the ETag, on every public request) — one SELECT, and
        no row yet means nothing has changed through the API, i.e. revision 0."""
        return cls.objects.values_list("revision", flat=True).first() or 0


def card_author_translations(language):
    """The ``author__translations`` prefetch a card needs: this language's row
    only, without the long-form ``bio_html`` and ``faq``.

    ``Author._localized`` reads only the requested language from the prefetch,
    so the other languages were pure cost: a list loaded all 838 translated
    biographies (8.7 MB of text, measured 2026-11-19) to show one short bio.
    Pair it with ``.defer(*AUTHOR_CARD_DEFER)`` on the card queryset.
    """
    from django.db.models import Prefetch

    return Prefetch(
        "author__translations",
        queryset=AuthorTranslation.objects.filter(language=language).only(
            "id", "author_id", "language", "bio"
        ),
    )
