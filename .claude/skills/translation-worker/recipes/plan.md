# Translation-worker recipe: Plan

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

**Plan** — a reading plan is a per-language `Plan` row (title + description);
its days reference **books by slug** and resolve to that language's book rows
at read time, so a plan translation is **prose only — you do NOT translate or
duplicate the days**.
- Source: the English `Plan` (`slug`, language `en`) — `title`, `description`.
- Delivery is **not** a fixture file. Add your entry to
  `backend/library/data/plan_translations/<lang>.json` — creating that file if
  the language has none yet:
  `{"<slug>": {"title": "…", "description": "…", "note": ["why this wording"]}}`.
  `seed_plans` reconciles the row's title/description on every deploy to match.
  Write the `note`: it is where you record which shipped book title the card is
  quoting and which job wrote it, and it is what stops the next translator
  breaking the agreement between a plan card and the book it opens.
- **Dependency:** `seed_plans` only *creates* a plan row in a language where
  **every** source book of the plan is present and published in that language
  (a partial set is skipped, not shipped half-empty). If the plan's books
  aren't all translated yet, say so on the issue — the prose lands now but the
  row (and page) won't appear until the books do. Check the plan's
  `book_slug`s against `content/books/<slug>.<lang>.json`.
- Verify: `seed_plans` locally creates/updates the `(slug, <lang>)` row with
  the translated prose; `manage.py test library.tests.PlanTests`.
- Prerender refresh: none. `data/plan_translations/` is a content root (see
  "Reaching the static pages").
