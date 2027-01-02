# Ochorus — conventions for Claude

Ochorus is a free reader for public-domain Christian classics — web + mobile,
multilingual. This file is the short constitution; detailed procedures live in
skills (see **Playbooks**). Keep it short — a long CLAUDE.md is a diluted one.
See also `backend/CLAUDE.md` and `frontend/CLAUDE.md`.

## Architecture (read before "fixing" the frontend)

- **SvelteKit static-adapter SPA + prerendered SEO pages**, talking to a
  *standalone* **Django REST (DRF) API**. Postgres on Supabase, deployed on
  Render. SvelteKit is **not** the server: no `+page.server.ts`, no form
  actions, no `locals`. Page data comes from the Django API via `#lib/api.ts`.
- **Phone apps**: the same reader, built a second way (`npm run app:build`, no
  prerender) and wrapped by Capacitor for iOS + Android. Native APIs only via
  `#lib/platform`; see `frontend/MOBILE.md`.
- **Auth**: a Supabase JWT (localStorage) sent as a Bearer token and validated
  by Django (`accounts.authentication.SupabaseJWTAuthentication` — lenient: a
  bad token resolves to anonymous, never a 500). Admin is gated by an email
  allowlist (`accounts.permissions.IsAdminEmail`).

## Content model (this shapes almost everything)

- Books / Sermons / Plans are **per-language rows** sharing one slug
  (`unique(slug, language)`); Topics are one row + a `TopicTranslation`
  side-table. There is **no English fallback** — a language with no row simply
  doesn't show that item.
- A **young-reader edition** is a separate same-language Book row, not a
  language variant: slug `<base>-children` / `<base>-teens`, title suffixed
  "(For Children)" / "(For Teens)", parent author kept. Nothing in the model
  joins it to the full text — the slug convention IS the link (mirrors how the
  Modern English edition is derived from slug + language, not a FK), and the
  book page's `editions` cross-link derives the full ⇄ teens ⇄ children family
  from it (`serializers.sibling_editions`). So don't reuse one of those suffixes
  for an unrelated work, and don't drop the convention without checking who
  reads it.
- AI translations ship `source_type=ai_translation` and that is final: there is
  **no review state**. The founder trusts AI translation plus AI QA, so there is
  no "unreviewed" stage, no approve command, no review queue, and no
  "awaiting native review" / AI-translation badge anywhere — reader-facing or
  admin. Don't add one back (founder decision, 2026-12-07). Search is separate:
  an AI translation's chapters (past the opening) stay out of the sitemap and
  hreflang, and the Modern English edition is `noindex` (`MODERN_EDITIONS_INDEXED`
  in `#lib/seo`) — opening those up is an SEO decision of its own. A **new**
  translated book is held out of search entirely (`noindex`, no sitemap, no
  hreflang) until the founder releases it: `library/search_hold.py`,
  `manage.py release_to_search` (founder decision 2027-01-01). Never release one
  as part of shipping the translation.

## Covers

- **A hand-made cover is frozen.** The designed rasters under `/covers/<slug>.<ext>`
  carry a judgement no data records, so nothing may redraw one: they are
  registered with their digests in `library/designed_covers.py` and two fixture
  gates fail the build if a file's bytes move or a new one goes unregistered.
  Every other cover — plate, painting, derived ground, webp variant, og twin —
  IS output, and its script may draw it again. Replacing a designed cover on
  purpose is a two-line diff: new file, new digest.
- A cover with WORDS in it serves one language. A wordless ground under
  `/covers/art/` serves them all, because `BookCover` draws the title over it per
  edition. So a translated edition never wears another edition's designed file —
  the works in `DERIVED_GROUND` keep the English cover in English and wear a crop
  of its photography everywhere else (`scripts/build_derived_grounds.py`) — except
  `ENGLISH_ON_GROUND`, designed covers that survive only at thumbnail size, whose
  English wears the crop with live type too (the file stays frozen as its source).

## Sourcing (be reasonable, not rigid)

- The **reader's classics** — the book/sermon texts themselves — are public
  domain. That's the product and the legal footing for reproducing whole works;
  keep it.
- **Everything around them — author photos, cover art, supplementary images —
  does NOT have to be strictly public domain.** Freely-licensed (Creative
  Commons; the `Author.photo_attribution` + `photo_source_url` fields exist to
  carry the credit and show it on the page), offered for reuse, or plainly
  low-risk is fine. Use judgement; don't default to a monogram or skip a good
  image out of excess PD-purism. Reserve the caution for what's actually risky —
  clearly commercial, watermarked/stock, or an image someone is actively
  policing. When it's a genuine judgement call, surface it to the founder rather
  than silently dropping the asset. (Founder steer, 2026-09-15.)
- **English Scripture is the Open Word Bible, Balanced** (CC0), bundled as
  `backend/library/data/bible/owb-en-b.json.gz` (`scripts/build_owb_bible.py`):
  the verse popover, `/scripture/` pages, daily verse and benedictions. A NEW
  Ochorus Original quotes it too, tagged `(OWB)`. The existing house books
  (Rooted, Daughters/Sons of the King, Anchored, Tell Me the Story, Real
  Questions, The Big Story, They Were Young) **keep the BSB on purpose**, and so
  does a further volume of one of those series: their teaching is written
  around the BSB's wording. Don't re-quote them. (Founder decision, 2026-10-25.)
- **Amharic, Swahili, Japanese, Vietnamese, Russian, Simplified Chinese, Indonesian, Persian, Tagalog, Hausa, Punjabi and Urdu quote OWB everywhere**: Originals and classics
  alike, plus the site's own Scripture in those languages (footer blessings,
  About verses, topic-shelf verses; for Vietnamese the site's own Scripture is
  not switched yet; Russian's is). The text is the language's **OWB
  Balanced** (CC0), bundled as `backend/library/data/bible/owb-<lang>-b.json.gz`
  (`scripts/build_owb_bible.py --language <lang>`); the Bible codes are
  `owb-am`, `owb-sw`, `owb-ja`, `owb-vi`, `owb-ru`, `owb-zh`, `owb-id`, `owb-fa`, `owb-tl`, `owb-ha`, `owb-pa` and `owb-ur`, and `translation.fetch_verse_text("owb-sw",
  ref)` reads one offline. The works shipped before the switch (Amharic's 1962
  quotes, © UBS; Swahili's Union wording; Japanese's 口語訳) are being re-quoted
  to OWB (Vietnamese's Cadman 1925 quotes too, and Russian's Synodal ones — OWB-ru
  uses English verse numbering, so a re-quote also moves Synodal's LXX Psalm numbers), and the Amharic credit line
  goes once the last Amharic book is.
  Swahili's earlier split (Originals OWB, classics Union, 33 Originals left on
  Union) is superseded. (Founder decisions: Amharic 2026-11-18; Swahili and
  Japanese 2026-11-19; Vietnamese 2026-11-21; Russian 2026-11-28; Chinese,
  from its launch, 2026-11-30; Indonesian, from its launch, 2026-12-10;
  Persian, from its launch, 2026-12-14; Tagalog, from its launch,
  2026-12-16; Hausa, Punjabi and Urdu, from their launch, 2027-01-01.)
- **French sermons quote OWB** (`owb-fr`; owner decision 2026-12-10): the five
  Segond-quoting sermons of #11371 were re-quoted. Other French works are
  unchanged.
- **Arabic quotes OWB everywhere** (`owb-ar`): all 100 Arabic sermons were
  re-quoted from the Van Dyck (owner decision 2026-12-16), and so were all 108
  Arabic books, one book per PR (owner decision 2026-12-17; the last, #12882,
  merged 2026-12-18). New Arabic work quotes `owb-ar`, not the Van Dyck.

## The fixture (now a friendly edge)

- Content lives in `backend/library/fixtures/content/` — **one file per work**:
  `authors.json`, `books/<slug>.<language>.json` (book row then its chapters),
  `sermons/<slug>.<language>.json`, `plans.json`. Natural-key format: **no
  integer pks**; a book's `"author"` is `["author-slug"]`, a chapter's
  `"book"` is `["slug", "lang"]`. See `library/content_fixtures.py`.
- **Adding a work = writing ONE NEW FILE** (serialize with Django's serializer,
  `use_natural_primary_keys=True, use_natural_foreign_keys=True`; book row
  first, then chapters). No splicing, no pk math, no tail conflicts — parallel
  sessions cannot collide. New authors are appended to `authors.json`.
- CI (`tests_fixture`) rejects pk rows, duplicate identities, dangling refs,
  and files whose name/contents disagree; the seeds hard-fail on old-format
  rows. Full regens only via `backend/scripts/regen_fixture.py` — a
  fixture→fixture round trip (it never reads your dev DB, so it can't ship a
  new work; write the file). It is **byte-stable**: on a healthy fixture it
  changes nothing, so any diff it leaves is real. `--normalize` does the old
  full reformat (~every file). Adding a content model means adding it to the
  script's `MODELS` too — `tests_fixture` fails until you do.
- Because seeds re-upsert every deploy, any field a workflow owns after creation
  (review state, hand-edits) must be **create-only** in the seed — else a deploy
  reverts it. See `backend/CLAUDE.md`.

## Working agreements

- Each task gets its own branch off `origin/main` — a local git **worktree**, or
  the session's `claude/ochorus-dev-*` branch. Never the shared checkout, never
  a Dropbox path. One PR per feature.
- **One job per branch: suffix the session branch, `claude/ochorus-dev-<id>-<job>`.**
  Two sessions were once given the same `claude/ochorus-dev-*` name, so the
  second one's book landed on the branch of the first one's open sermon PR and
  the two shipped together under a sermon-shaped title — one-PR-per-feature is
  not achievable from inside a session when the branch is shared. If you do land
  on someone else's branch: **rebase onto their commits, never force-push over
  them**, and settle whether your own file survived with `md5` against
  `git show HEAD:<path>` — a rebase that replaces your file with theirs leaves
  the tree *clean*, so `git status` will tell you nothing is wrong.
- `main` moves fast (many parallel sessions). Fetch and reconcile right before
  merging; expect fixture / migration conflicts. Squash-merge when CI is green
  ("merge when CI passes" is a standing instruction; where the user is steering,
  wait for their go-ahead).
- **Shared files have conflict-free channels; use them.** English body slips →
  a NEW `backend/library/data/body_corrections/<slug>.<tag>.json`, not a block at
  the end of `corrections.py`. A `series.json` translation row → its sorted
  (series, language) place. The verse baseline → `audit_verse_consistency
  --update-baseline --language <lang>`, and on a conflict take main's copy and
  re-run it (never hand-merge a derived file). `og-manifest.json` → splice only
  your own entry. Divergent migration leaves → a merge migration.
- Run `/simplify`, then `/code-review high` for logic-bearing changes, before
  requesting merge — and fold the findings in.

## Shorthands

- **"pq"** = "process the translation queue" — run the
  `.claude/skills/translation-worker` skill exactly as if the user had typed the
  full phrase (one job per run, end to end).

## Playbooks (don't duplicate them here)

- **founder-kit skills**: `dev-setup`, `deploy`, `verify-local`,
  `ship-content-fix`, `translate-book`, `book-qa`.
- **in-repo `.claude/skills/`**: `translation-worker`, `content-edit-worker`
  (the admin book page's "Fix title" queue), `book-import`, `sermon-import`,
  `english-qa`, `contemporize-book`, `write-biography`, `quote-extraction`,
  `write-article`, `page-design` (page anatomy + the design-consistency backlog), `book-export`
  (a book's free PDF + EPUB downloads).
