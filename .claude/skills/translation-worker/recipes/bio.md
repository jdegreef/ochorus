# Translation-worker recipe: Bio

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

**Bio** — a long-form author biography. `AuthorTranslation` is **not** a
fixture model; translations ship as files, upserted by
`seed_author_translations` on every deploy.
- Source: `Author.bio_html` (the long-form HTML) and `Author.bio` (the short
  one-paragraph summary) for `slug`.
- Translate both, **preserving the bio's semantic markup 1:1**: `<h2>` section
  headings, `<blockquote>`+`<cite>` pull-quotes, and the prayer callouts
  `<aside class="prayer">` / `<aside class="prayer answered">` (the author page
  renders these via CSS keyed on the `.prayer` / `.prayer.answered` classes —
  dropping the classes loses the styling; keep the `<aside>` element too, to
  match the `write-biography` markup and the shipped en/es/lg/sw bios).
- Deliver three files under `backend/library/migrations/data/author_bios_<lang>/`:
  write the translated long-form HTML to `<slug>.html` and the translated short
  bio (plain text, one paragraph) to `<slug>.short.txt`, plus the translated
  reader Q&A (`Author.faq`) to `<slug>.faq.json`: a JSON array of `{"q","a"}`
  plain-text pairs, same count and order as the English, `ensure_ascii=False,
  indent=2` (`seed_author_translations` reads it; nearly every shipped bio has
  one). Check `wc -c` on the short bio: an empty one ships silently. One file per author
  per field — parallel bio jobs cannot collide. No new migration, no fixture.
  (Never touch a `short.json`: the two that remain are empty migration inputs.)
- `seed_author_translations` creates/updates an `AuthorTranslation`
  (`reviewed=False`). It never overwrites a `reviewed=True` row's wording, and
  only ever writes fields (a missing file/entry leaves the existing value) — so
  don't blank anything.
- Verify: `seed_author_translations` locally upserts the `(author, <lang>)`
  row with non-empty `bio_html`/`bio`; the author page renders the callouts.
- Prerender refresh: none. `migrations/data/` is a content root, so the bio
  PR's own web build rebakes the author page (see "Reaching the static pages").
