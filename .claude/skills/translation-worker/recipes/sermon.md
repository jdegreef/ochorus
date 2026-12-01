# Translation-worker recipe: Sermon

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

**Sermon** — same shape, smaller: single body instead of chapters; translate
`title`, `scripture_ref` (localize the Bible book name, keep chapter:verse),
and `body_html` (preserve ALL tags 1:1 — blockquote/h2/br/i, hymn stanzas);
write one new file `content/sermons/<slug>.<lang>.json` holding the single
translated Sermon row (natural-key format — `"author": ["author-slug"]`, no
`pk`; copy source_url/sort_order/preached_on **and `attribution`** from the English file — the
permission credit stays in English, verbatim; drop it and the page labels a by-permission sermon
public domain, which `SermonPermissionCreditTests` now fails); `seed_sermons` upserts it on deploy.
Same canonical formatting as the book file (`book.md`) — half the drifted fixtures are
sermons, so "same shape, smaller" was evidently not enough.
- **Look for the sermon inside an already-translated book first.** Many queue
  sermons also ship as a chapter of a sermon collection (2026-10-14: Whitefield's
  *The Lord Our Righteousness* = `selected-sermons-whitefield` ch14, Finney's
  *The Spirit of Prayer* = `revival-lectures` ch8, both ≥99.7% text match). If
  `<book>.<lang>.json` exists, port that chapter's translation — diff the two
  ENGLISH bodies and carry each difference over — instead of retranslating;
  two independent renderings of one sermon on one site is the worse outcome.
