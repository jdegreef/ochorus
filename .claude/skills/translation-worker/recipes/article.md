# Translation-worker recipe: Article

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

**Article** — a devotional / SEO article: original site writing, **authorless**,
a single body. The simplest fixture type — like a sermon, but with no author, no
`scripture_ref`, no cover.
- Source: the English `Article` (`slug`, language `en`) — translate `h1`,
  `meta_title` (its SEO twin; if blank in the source, leave blank), `description`
  (the standfirst), and `body_html`.
- **Preserve the body markup 1:1**: `<p> <h2> <blockquote> <cite> <em> <strong>
  <ul> <ol> <li> <a>` (the rich/bio sanitize profile). Keep every `<h2>` — they
  are the on-page table of contents (ids are re-derived server-side). Keep `<a
  href>` targets unchanged.
- **`related` is not yours to translate.** It is a list of soft references
  (`[{"type","slug"}]`) that resolve to that language's book/sermon/author rows
  at read time, exactly like a plan's days — copy it **verbatim**. Copy
  `source_url` and `sort_order` from the English file too. Do **not** author
  `word_count` (derived by `Article.save()`).
- **Scripture is not yours to write.** Articles quote scripture INLINE —
  `“…” (John 3:3)`, no version label — and use `<blockquote><cite>` only for
  people (Müller, Spurgeon…), whose words you translate. Each quoted verse must
  come from that language's Bible, never a re-translation of the English
  quotation, with the citation's book name localized (Western digits, tight
  `C:V`). Where the language's `language_seed.py` Bible answers
  `library.translation.fetch_verse_text(<bible>, "John 3:3")` AND matches the
  shipped corpus's tradition (pt `porbrbsl`, lg `lug` — measured 2026-09-22),
  paste it verbatim. Where it does not (sw: `swhonen` ≠ the corpus's SUV; es:
  `spa_rv` is archaic RV1909 ≠ the corpus's modern RV), mine the shipped corpus
  per the sw/es entries in `../failure-modes.md` and flag the rest. The English is ESV/NIV-style,
  so expect clause-level mismatches the target Bible cannot carry — see the
  article entries in `../failure-modes.md`. If you cannot source a verse, note
  it for the reviewer rather than inventing one.
- Ship: write **one new file** `backend/library/fixtures/content/articles/<slug>.<lang>.json`
  holding the single translated `library.article` row, natural-key format (**no
  `pk`**, no author FK — `natural_key` is just `(slug, language)`). Set
  **`source_type: "ai_unreviewed"`**. Same canonical fixture formatting as the
  book/sermon files (`book.md`, `sermon.md`; records at column 0, `indent=1`, trailing newline);
  serialize with Django's serializer, never hand-write JSON. `seed_articles`
  upserts it on deploy.
- Review state: the row ships `ai_unreviewed` and stays so until the founder
  runs `manage.py approve_article_translation <slug> --language <lang>` (flips it
  to `ai_reviewed` and persists into the fixture — `source_type` is create-only
  in the seed). The state is **admin-only**: readers see no badge (repo
  `CLAUDE.md`; an earlier version of this line said otherwise and was wrong).
- **A `<book>-guide` article whose book already has a `<book>.<lang>.json`
  edition must AGREE with that edition** (#3987, #4360–#4370). That means three
  things:
  - The book title is exact.
  - Every chapter title the guide names is the edition's own.
  - Every `<blockquote>` or inline quote of the author is pasted verbatim from
    the edition's matching chapter, never re-translated.

  Other books the guide names take their shipped titles (collect slug → EN → lang
  titles from `content/books|sermons/*.<lang>.json`). Brief the translator with
  the edition's EN/lang chapter texts side by side.
- **No notes file for articles — yet.** `TranslationNote` kinds are
  book/sermon/bio only (`ReviewOutcome.Kind`), so `seed_translation_notes` would
  skip an `articles/` file and the coverage gate does not ask for one. Put the
  per-quote provenance (verbatim / adapted / self-rendered, and why) in the PR
  body instead, and say so. `audit_verse_consistency` likewise scans books and
  sermons only; run `verse_consistency.scan()` over your articles plus the corpus
  by hand if you want the cross-work check.
- Verify: `manage.py seed_articles` upserts the `(slug, <lang>)` row;
  `/api/library/articles/<slug>/?language=<lang>` returns 200 with
  `source_type` `ai_unreviewed`; `manage.py test library.tests_articles
  library.tests_fixture library.tests_sanitize`.
- **Prerender refresh: none**, as for every type. Also note that the localized
  `/xx/articles` index is deliberately English-only for now (see
  `articles/+page.ts`). The translation is reachable at its localized detail
  URL `/<lang>/articles/<slug>/` and through its `available_languages` hreflang
  alternates.
