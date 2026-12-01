# Translation-worker recipe: Book chapter top-up

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

**Book chapter top-up** — the English edition grows after translations
shipped (an author adds chapters; first case: `stepping-stones-2` gained
chapters 40–43 in 2026-09, PR #3104). **This is not a queue job.**
`tests_translation_markup.test_no_translation_is_missing_whole_chapters` fails
CI the moment English has a chapter any existing translation lacks, and it is
deliberately unpinnable — so the English chapters cannot merge ahead of their
translations. Whoever adds the English chapters translates them into EVERY
existing `<slug>.<lang>.json` in the same PR:
- Translate only the new chapters (same `system_prompt(<lang>)`, `<p>`-count
  validation and scripture handling as a full book) and APPEND them to each
  existing file, keeping its formatting (`content_fixtures.render_rows` if the
  file round-trips through it, else match what's there) with
  `body_text`/`word_count` derived as in `book.md`.
- Don't touch the book row, existing chapters, `source_type` or the cover. If an
  edition is already reviewed, say in the PR that it now holds unreviewed
  chapters.
- Open `book:<slug> -> <lang>` jobs for languages WITHOUT an edition are
  unaffected — they translate from the English fixture as it stands.
- The ordinary double-ship guard still holds for queue jobs: an existing
  `<slug>.<lang>.json` means shipped.
- **Reaching prod:** `seed_books` appends the new chapters to each existing
  edition on deploy (since 2026-09-23; #3104 predated that and needed migration
  0162). The fixture change triggers the web build, but it can race the API
  release — if the prerendered contents list is stale after deploy, add a
  marker file (`frontend/prerender-refresh/README.md`). Verify by chapter count on the live API
  (`/api/library/books/<slug>/?language=<lang>`), not the fixture.
