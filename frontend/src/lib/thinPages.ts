/**
 * Which pages are too thin to ask Google to index — one rule per kind, read by
 * the page (its `noindex`) AND the sitemap (which leaves the page out), so the
 * two can never disagree.
 *
 * WHY (2026-12-18). Google demoted the whole site on Dec 14 (every non-brand
 * query fell to ~0; no manual action) after the known-pages count doubled in a
 * month; "Discovered, currently not indexed" stood at ~8k. Google judges a
 * site by its pages as a whole, so the thinnest ones drag down the rest. These
 * rules pull the pages that have little of their own — a name and one card, a
 * seven-word definition, a verse with a handful of excerpts — out of the index.
 * Each page still renders, links and is crawlable (`noindex`, never
 * `nofollow`), so readers lose nothing and the links through it still count.
 * Each rule is one number or one switch to undo.
 */

/**
 * Works an author needs in a language, when that language has no biography of
 * them, before their page there is indexed. One work makes the page a name, the
 * dates and a single card that the work's own page already is.
 */
export const AUTHOR_MIN_WORKS = 2;

/** Whether an author page in one language has enough of its own to index:
 *  a biography in that language, or at least `AUTHOR_MIN_WORKS` works. */
export const authorIndexable = (hasBio: boolean, works: number): boolean =>
	hasBio || works >= AUTHOR_MIN_WORKS;

/**
 * Whether the glossary's one-word pages (`/glossary/<term>/`) are indexed. Off:
 * a definition is a single line (seven words at the median), so each page is
 * that line plus excerpts quoted from chapters that are pages of their own.
 * The A–Z (`/glossary/`) holds every definition and stays indexed.
 */
export const GLOSSARY_TERMS_INDEXED = false;

/**
 * How many citing passages a chapter-level scripture page needs to be indexed
 * (and advertised). Deliberately ABOVE the API's build floor
 * (`scripture_graph.CHAPTER_FLOOR`, 3): that one decides whether a page is
 * worth a URL at all, this one whether it is worth a place in the index.
 */
export const SCRIPTURE_SITEMAP_FLOOR = 6;

/**
 * Whether a scripture page is indexed: a chapter-level page with at least
 * `SCRIPTURE_SITEMAP_FLOOR` citing passages. Verse pages (a verse and a few
 * excerpts) and the thin chapter pages were already left out of the sitemap;
 * they now say noindex too, rather than leaving Google to find them by link.
 */
export const scriptureIndexable = (p: { verse: number | null; citing_count: number }): boolean =>
	p.verse === null && p.citing_count >= SCRIPTURE_SITEMAP_FLOOR;
