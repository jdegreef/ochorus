# Translation-worker recipe: Book

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

**Book** — the full recipe lives in the translate-book skill plus these
worker specifics that shipped ~11 editions:
- Prep per-chapter JSON from the English fixture/DB rows; write the language's
  `system_prompt(<lang>)` (from `library/translation.py`) to a file.
- One translator subagent per chapter (batch by ranges only with an explicit
  "do it YOURSELF, sequentially — do NOT spawn subagents or watchers"
  instruction; over-delegating agents stall). Each writes
  `{"title","body_html"}` JSON, `ensure_ascii=False`.
  **The concurrent-subagent cap is 20** (measured 2026-09-02: chapters 21 and 22
  of a two-book batch failed to launch with "Concurrent subagent limit reached").
  So a book over ~20 chapters — `divine-healing` (32), `holy-in-christ` (33),
  `cheque-book` (13 but paired with another book) — must **stage the dispatch**:
  send ≤20, and launch the rest as running agents complete and free slots (they
  write to the scratchpad, not a branch, so staging costs nothing). Don't try to
  raise it mid-run; just queue the overflow.
  **When many workers run at once, the ACCOUNT's concurrent-usage limit (HTTP
  429) binds long before 20** (2026-11-11/12 batches): 50 workers × ~20
  subagents lost 17 workers at launch; 25 workers capped at 8 mostly held, but
  4+ still hit 429s. Cap a worker at **≤6 concurrent translator subagents**.
  Give each translator a **private subdirectory** (`work/<unit>/`) for its
  helper scripts — generic names (`build.py`, `check.py`) collided again — and
  have it write each finished unit to a durable `out/` (not `/tmp`) as it goes,
  so a 429'd agent resumes via SendMessage with nothing lost.
- **Validate before anything ships:** every chapter's `<p>` count equals the
  source's; JSON parses; title/body non-empty. Re-dispatch only the gaps.
- Translate book metadata (title/subtitle/description) too.
- **If the new edition will be downloadable** (you are also adding
  `(slug, lang)` to `export_policy.EXPORT_PILOT`, or the job says so) and
  `backend/library/export_bios/<author-slug>.<lang>.txt` doesn't exist yet,
  write it in this job: the one-page "About the Author" for the PDF/EPUB,
  3–4 paragraphs, written from that author's long bio in this language
  (`migrations/data/author_bios_<lang>/<slug>.html`; if none, translate the
  English export bio). Add its source digest to `export_bios/sources.json`
  and render the PDF to confirm it fits one page — the `book-export` skill
  (Pre-flight) has the rules. `PilotTests` fails the PR without it. It is
  AI-written and outside the review dashboard: say so in the PR.
- Ship: write **one new file** `backend/library/fixtures/content/books/
  <slug>.<lang>.json` — the translated Book row first, then its Chapters, in
  natural-key format (NO `pk` keys; `"author"` is `["author-slug"]`, each
  chapter's `"book"` is `["<slug>", "<lang>"]`). Serialize with Django
  (`django.core.serializers.serialize("json", objs,
  use_natural_primary_keys=True, use_natural_foreign_keys=True)`) — never
  hand-write pks, never `json.dumps`. **Write it in the canonical fixture
  format** — records at column 0, `indent=1`, trailing newline, i.e.
  `"[\n" + ",\n".join(json.dumps(r, indent=1, ensure_ascii=False) for r in rows) + "\n]\n"`
  (`library.content_fixtures.render_rows`). The serializer hands you one long line,
  so this step is yours; improvising it is how 43 translation fixtures ended up
  in three different near-miss formats (measured 2026-08-28 — harmless, since
  the prose textconv hides whitespace, but don't add a 44th).
  *(`authors.json` is the one file that is NOT this format — it is `indent=2`.
  Books, sermons and `plans.json` all are.)* Copy source_url/sort_order from the
  English file; `source_type=ai_translation`; `pdf_url` empty; **no `body_text`** (it is
  derived on deploy, and `tests_fixture.BodyTextNotStoredTests` fails a row that
  carries one — `manage.py rederive_body_text --write` drops it). **Set
  `word_count` with `library.text.word_count(body_html)`, NOT a split of the
  plain text** — the canonical count tokenises `body_html` (tags→space) and a
  fixture row never passes through `save()`, so a naive count disagrees and fails
  `tests_fixture` ("N rows carry a word_count their own body_html does not
  give"). Easiest reliable path: build the row on the DB's cloned English
  `Sermon`/`Book` object and let `serializers.serialize(..., natural keys)`
  emit it — the format then matches a shipped file byte-for-byte except the
  timestamps (seed re-sets those, so set a clean `…T00:00:00Z`, don't clone the
  DB's microsecond value). **Never copy `cover_url`** — it is
  per-language (`/covers/<lang>/<slug>.svg`), and copying the English one puts
  the English title on a translated card. Run `uv run python
  scripts/localize_covers.py <slug>` after writing the file: it draws the cover
  in this language (typographic plate, or the curated painting under the new
  title) and repoints the row. The `CoverAssetTests` guard on per-language
  covers fails the PR if you skip it.
  **Then run `cd frontend && npm run og:covers`** and commit what it writes.
  A share card carries the book's title in its PIXELS, so it is per edition:
  the new row needs `static/covers/<lang>/<slug>.png`, and only that script
  draws one with type on it (`localize_covers`' own `ensure_og_twin` writes a
  WORDLESS crop, and only at the root path). `CoverAssetTests` fails the PR
  without it. This is the one step that touches files outside the work's own:
  the new card, and a key in the shared `static/covers/og-manifest.json` —
  so two translation jobs running at once CAN conflict there, on one line of
  JSON each. **Splice only your own entry** into main's raw manifest; never
  commit the unrelated regen churn a run leaves behind (`git checkout` the other
  cards). The other shared files no longer need a splice (measured over the 14
  days to 2026-11-20, these were the repo's most-conflicted files):
  - **English slips you repair → a NEW file**, not a block in `corrections.py`:
    `backend/library/data/body_corrections/<work-slug>.<lang>-<job>.json`,
    `{"why": "...", "replacements": [["old", "new"], ...]}`. It loads after every
    block in the module (same effect as appending one) and cannot conflict.
    `tests_fixture.BodyCorrectionDropInTests` holds the shape.
  - **A `series.json` translation row → its sorted place** by (series,
    language), never EOF. `tests_fixture.SeriesFileOrderTests` fails otherwise.
  - **The verse baseline → re-pin only your language, never hand-merge it:**
    `audit_verse_consistency --update-baseline --language <lang>`. On a merge
    conflict there, `git checkout origin/main -- backend/library/data/verse_consistency_baseline.json`
    and re-run the same command on the merged tree (add `--absorb` again only
    if your PR absorbed conflicts on purpose; it re-checks against main's pin).
  Full regens only via `backend/scripts/regen_fixture.py`.
  Verify `seed_books` recreates the rows locally; run `manage.py test library`
  (which includes the fixture + file-coherence gates).
  **If the book has a DESIGNED English cover (a `/covers/<slug>.<ext>` raster in
  `designed_covers.py`, words baked into the pixels), the first translation of it
  needs a WORDLESS GROUND, and `localize_covers` alone will NOT make one — it
  draws a flat typographic plate and three gates then fail** (measured shipping
  the first such book, `feasting-at-the-table` → lg, 2026-09-02):
  `CoverAssetTests.test_a_translated_designed_work_has_a_ground`,
  `.test_every_painting_still_carries_white_type`, and the frontend
  `coverOgManifest.test.ts`. The full chain, in order:
  1. Add the slug to `DERIVED_GROUND` in `library/designed_covers.py` with a
     `Ground(top, bottom, inset, lift, sky=…, source=<sha256 of the cover jpg>)`
     — a words-free band (fractions of height) that clears the byline, title,
     any rule AND the Ochorus/ministry mark at the foot. No rule finds these
     numbers; LOOK at the cover (Read the jpg) and pick the band, then eyeball
     the output — my first `bottom` dipped into the Ochorus wordmark. (If nothing
     croppable survives losing the words, use `CURATED_GROUND` + a painting
     instead.)
  2. `uv run python scripts/build_derived_grounds.py <slug> --force` (draws
     `/covers/art/<slug>.jpg`; `--force` because it skips an existing file).
  3. `uv run python scripts/localize_covers.py <slug> --force` — now it repoints
     the row to the shared `/covers/art/<slug>.jpg` ground (title drawn per
     edition), NOT a per-language plate.
  4. `uv run python scripts/build_cover_assets.py` (webp variants) — it also
     WARNS if the old per-language plate SVG is now a leftover; delete that
     `static/covers/<lang>/<slug>.svg`.
  5. `uv run python scripts/tune_art_scrim.py` — a new ground has no measured
     scrim, so white title type fails legibility; this writes `library/
     art_scrim.py` + `frontend/src/lib/coverScrim.ts` (only your slug is added).
  6. `cd frontend && npm run og:covers` for the titled twin + manifest entry.
  **`og:covers` needs frontend `node_modules` (playwright + sharp)**, which a
  fresh worktree lacks. Run `npm ci` in the worktree (~10 s) rather than
  symlinking the main checkout's: that tree is often stale, and the script then
  dies on a font package it lacks (`@fontsource/amatic-sc/700.css`, 2026-11-01).
  If Playwright then says its browser "doesn't exist", the lockfile moved its
  version: `npx playwright install chromium-headless-shell`.
- **The scratchpad does not survive a session restart, and a stalled claim gets
  reclaimed.** A two-book pt job (#6872/#6873, 2026-11) lost 32 finished
  chapters twice when its session was resumed days later. Only what was already
  in the worktree survived. Meanwhile other sessions correctly reclaimed both
  stale claims and shipped the books (#7516, #7726), so the original session's
  copy became a duplicate. Once a book validates, build its fixture into the
  worktree and ship it the same day. When resuming, re-run the double-ship check
  before doing anything else.
- Scripture: if `api.takeroot.bible` is reachable, use `scripture_context()`
  for authoritative wording; if egress-blocked (the current default), render
  quotations conservatively in the language's reverent biblical register and
  note that in the PR + issue comment.
