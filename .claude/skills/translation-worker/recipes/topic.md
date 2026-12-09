# Translation-worker recipe: Topic

Part of the `translation-worker` skill (`../SKILL.md`). Read the protocol there first; this file is step 5's how-to for one job of this type.

**Topic** — a topical shelf's label. Small job, but the stakes differ from every
other type: **topic prose has NO English fallback**, so an untranslated shelf is
*hidden* from that language rather than shown in English
(`Topic.is_translated_into`). Shipping one shelf makes it appear; missing one
keeps it invisible. A language wants **all** of them — `seed_topics` has a test
pinning full per-language coverage, so a partial block fails CI.
- Source: `Topic.title` + `Topic.description` for `slug` (English row).
- Delivery is `backend/library/data/topic_translations/<lang>.json`, upserted
  by the `seed_topics` release step: `{"<slug>": {"title": …, "description": …,
  "scripture": {"reference": …, "text": …}?}}`, with optional per-entry `note`
  and language-level `_note` lists. Nothing else sticks; a hand-written DB row
  is reverted on the next deploy. CI pins the file BOTH ways — every slug must
  name a real topic, and every topic must be present (no English fallback: a
  missing entry is a shelf hidden from that language).
- Keep the title short and scannable (it's a heading, not a sentence) and the
  description to the original's one or two sentences. Follow the language's
  glossary (the `Language` row — see its admin page) so the shelf reads consistently with the
  books on it.
- **Scripture is not yours to write.** The shelf's verse lives in the entry's
  `scripture` object and must come verbatim from that language's Bible via the
  Take Root API (`fetch_verse_text`), with only the reference's book name
  localized. If you cannot fetch it, ship the shelf **without** a verse — the
  topic page renders no verse block, so the shelf is still complete. Never
  paraphrase or recall a verse from memory.
- `manage.py translate_topic --language <lang> [slug] [--scripture]` does all of
  this with an API key and writes the language file itself; in a worker session
  (no key) do the translation yourself and hand-write the JSON in the same shape.
- Verify: `manage.py seed_topics` then
  `/api/library/topics/?language=<lang>` lists the shelf with its translated
  title, and `/api/library/topics/<slug>/?language=<lang>` returns 200 (it 404s
  while untranslated).
- Prerender refresh: none. `data/topic_translations/` is a content root (see
  "Reaching the static pages").
