/**
 * The single source of truth for the reader's **localStorage contract** — the
 * keys, record shapes, and key format shared by the offline stores
 * (`marks.svelte.ts`, `progress.ts`) and the account mirror (`readingSync.ts`).
 *
 * These three modules read and write the same localStorage entries. Keeping the
 * keys and types here — rather than declaring them independently in each file —
 * means a change to the storage shape can't silently diverge between the offline
 * cache and the sync layer (which would corrupt cross-device reading state).
 * Server (API) types stay in `readingSync.ts`; those are a different contract.
 */

// --- localStorage keys --------------------------------------------------------
export const PROGRESS_KEY = 'ochorus:progress';
export const MARKS_KEY = 'ochorus:marks';
export const ANCHOR_KEY = 'ochorus:anchors';
export const BOOKMARKS_KEY = 'ochorus:bookmarks';
export const PLANS_KEY = 'ochorus:plans';
// A plan's schedule choices — start date, reading days, reminder time — for its
// calendar view: cached here and synced to the account (planSchedules). Not
// progress; wiped with it.
export const PLAN_SCHEDULE_KEY = 'ochorus:plan-schedule';
// The "read together" groups this device joined, by plan (planTogether.svelte.ts).
// Device-only — the group lives in its link, never on the server — but it is
// who-reads-with-whom, so it goes with the reading data on sign-out.
export const PLAN_TOGETHER_KEY = 'ochorus:plan-together';
// The Notebook's own writing — notes and prayers (see journal.ts).
export const JOURNAL_KEY = 'ochorus:journal';
// Journal entries not yet confirmed by the account: id → the updatedAt last
// written. Only these ride the sign-in merge (see readingSync).
export const JOURNAL_DIRTY_KEY = 'ochorus:journal-dirty';
// The day's guided prayer while it is being written: { day, parts }.
export const DAILY_DRAFT_KEY = 'ochorus:daily-draft';
export const FAVORITES_KEY = 'ochorus:favorites';
/** The reader's own Bookshelf shelves — see customShelves.svelte.ts. */
export const SHELVES_KEY = 'ochorus:shelves';
/** Removals (un-hearts, shelf removals) the account hasn't confirmed — see removals.ts. */
export const REMOVALS_KEY = 'ochorus:removals';
// The reading-streak activity log: a JSON array of local 'YYYY-MM-DD' days the
// reader read on. Synced (union-merged) with the account like the rest.
export const ACTIVITY_KEY = 'ochorus:activity';
// When the device last successfully synced with the account (ms epoch, as a
// bare string). Tied to the signed-in session, so it's wiped on sign-out.
export const LAST_SYNC_KEY = 'ochorus:last-sync';
// The reader's measured pace (words over ms), behind every "N min read".
// Device-local — never synced — but the reader's own data all the same: on a
// shared device the next person must not inherit it. See readingPace.svelte.ts.
export const PACE_KEY = 'ochorus:reading-pace';
// The current reading sitting (its active seconds + bounds), buffered here and
// synced to the account so the admin can see time-on-site. Reader's own data —
// wiped on sign-out like the rest. See readingTime.svelte.ts.
export const SESSION_KEY = 'ochorus:reading-session';
// Device-local, never synced: what "Continue reading" needs to draw at
// hydration instead of after a round-trip (see `#lib/resumeBooks`) — the
// summaries of the books the reader has in progress, AND which in-progress
// books and sermons each language lacks. Named for books, its first contents;
// kept rather than renamed, since a new key would orphan every reader's copy
// of this one outside the sign-out wipe. It says what someone is reading, so
// it is wiped on sign-out with the rest.
export const RESUME_BOOKS_KEY = 'ochorus:resume-books';

/**
 * Works the reader took out of "Continue reading" without finishing them (the
 * card's ×): `workSlugKey` -> the record's `at` when it was removed. A work
 * stays out while its progress is no newer than that — opening it again (here
 * or on another device) brings it back. Device-local. See `#lib/progress.ts`.
 */
export const CONTINUE_REMOVED_KEY = 'ochorus:continue-removed';
// The reader's "Whose words?" results, by local date (see #lib/quoteGame.ts).
// Device-local, never synced, like the pace — but it says what someone has
// played and guessed, so it is wiped on sign-out with the rest.
export const QUOTE_GAME_KEY = 'ochorus:whose-words';
// New to the Faith's first-week ticks and the words it has learned
// (#lib/newFaithSteps). Device-local, never synced, but they say what someone
// has done, so wiped on sign-out too.
export const NEW_FAITH_STEPS_KEY = 'ochorus:new-faith-steps';
export const NEW_FAITH_WORDS_KEY = 'ochorus:new-faith-words';
// The day they believed, the milestones already celebrated and who sent them
// the page (#lib/newFaithLife). Device-local and personal: wiped on sign-out.
export const NEW_FAITH_LIFE_KEY = 'ochorus:new-faith-life';
// Legacy device-local sermon stores, folded into MARKS_KEY / ANCHOR_KEY under
// `sermon:`-prefixed keys when sermons joined the synced reading layer
// (roadmap #10). Kept only so the one-time migrations and the sign-out wipe
// can still find stragglers.
export const LEGACY_SERMON_MARKS_KEY = 'ochorus:sermon-marks';
export const LEGACY_SERMON_ANCHOR_KEY = 'ochorus:sermon-anchor';
// Set when a push to the account failed (offline, a server error): the device
// holds changes the account doesn't. Cleared by the next successful merge,
// which uploads the whole cache. Tied to the session, so wiped with it.
export const SYNC_OWED_KEY = 'ochorus:sync-owed';
// Unsynced reading data set aside when a session ended without the reader
// choosing to (token expiry or revocation), for the SAME account to get back
// at its next sign-in; discarded if anyone else signs in. Deliberately not in
// SIGN_OUT_DATA_KEYS — the sign-out wipe is what writes it — but erased by the
// settings "clear reading data" control. See readingSync.endSession.
export const SYNC_STASH_KEY = 'ochorus:sync-stash';

/**
 * Every key holding the *reader's own data* (positions, highlights, notes,
 * bookmarks, plan progress) — as opposed to device preferences (theme, font,
 * language). These must be wiped on sign-out: on a shared device, whatever is
 * left here gets merged into the NEXT account that signs in.
 */
export const READING_DATA_KEYS = [
	PROGRESS_KEY,
	MARKS_KEY,
	ANCHOR_KEY,
	BOOKMARKS_KEY,
	PLANS_KEY,
	PLAN_SCHEDULE_KEY,
	PLAN_TOGETHER_KEY,
	JOURNAL_KEY,
	JOURNAL_DIRTY_KEY,
	DAILY_DRAFT_KEY,
	FAVORITES_KEY,
	SHELVES_KEY,
	REMOVALS_KEY,
	ACTIVITY_KEY,
	LAST_SYNC_KEY,
	PACE_KEY,
	SESSION_KEY,
	RESUME_BOOKS_KEY,
	QUOTE_GAME_KEY,
	NEW_FAITH_STEPS_KEY,
	NEW_FAITH_WORDS_KEY,
	NEW_FAITH_LIFE_KEY,
	LEGACY_SERMON_MARKS_KEY,
	LEGACY_SERMON_ANCHOR_KEY,
	SYNC_OWED_KEY
] as const;

/**
 * The keys wiped when a SESSION ENDS (sign-out button, token expiry, sign-out in
 * another tab). Every reading store now has a server copy — bookmarks joined the
 * synced set (they push on change and ride the merge payload, like
 * marks/progress/favorites) — so a routine sign-out can safely clear them all: on
 * a shared device anything left behind would otherwise merge into the next
 * account that signs in, and the reader's own copy is on the server. Device
 * preferences (theme, font, language) are not in this set; they aren't identity
 * data and deliberately survive.
 */
export const SIGN_OUT_DATA_KEYS = READING_DATA_KEYS;

// --- Work kind ----------------------------------------------------------------
/**
 * What a slug names: a chaptered book, a sermon, an author biography, or an
 * article (the last three are single documents whose one "chapter" is order 1;
 * a bio's slug names the author). Books keep their historical bare storage
 * keys (`slug` / `slug:order`) so nobody's existing cache is invalidated;
 * the others are namespaced with a `sermon:` / `bio:` / `article:` prefix —
 * slugs never contain ':', so the prefixes are unambiguous. The server stores the same
 * distinction as a `kind` column; `readingSync` maps between prefix and column.
 */
export type WorkKind = 'book' | 'sermon' | 'bio' | 'article';
/** Every kind, for guards over data read back from storage or the server. */
export const WORK_KINDS: readonly WorkKind[] = ['book', 'sermon', 'bio', 'article'];

export const SERMON_CHAPTER_ORDER = 1;
/** A biography is a single document too — its one "chapter" is order 1. */
export const BIO_CHAPTER_ORDER = 1;

const SERMON_PREFIX = 'sermon:';
const BIO_PREFIX = 'bio:';
const ARTICLE_PREFIX = 'article:';

/** Storage prefix per namespaced kind — books stay bare (cache compatibility).
 *  One table, so a new kind can't fall through to another kind's prefix. */
const PREFIX: Record<Exclude<WorkKind, 'book'>, string> = {
	sermon: SERMON_PREFIX,
	bio: BIO_PREFIX,
	article: ARTICLE_PREFIX
};

/** Progress-map key for a work (books stay bare — cache compatibility). */
export const workSlugKey = (kind: WorkKind, slug: string) =>
	kind === 'book' ? slug : PREFIX[kind] + slug;

export function parseWorkSlugKey(key: string): { kind: WorkKind; slug: string } {
	for (const [kind, prefix] of Object.entries(PREFIX) as [WorkKind, string][]) {
		if (key.startsWith(prefix)) return { kind, slug: key.slice(prefix.length) };
	}
	return { kind: 'book', slug: key };
}

/** Chapter-scoped key for a work (marks and anchors). */
export const workKey = (kind: WorkKind, slug: string, order: number) =>
	chapterKey(workSlugKey(kind, slug), order);

export function parseWorkKey(
	key: string
): { kind: WorkKind; slug: string; order: number } | null {
	const parsed = parseChapterKey(key);
	if (!parsed) return null;
	const { kind, slug } = parseWorkSlugKey(parsed.slug);
	return { kind, slug, order: parsed.order };
}

/**
 * One-time fold-in of the legacy device-local sermon stores (pre-#10, when
 * sermons lived outside the synced reading layer) into the unified keys.
 *
 * Lives HERE — not in the stores — because every reader of the unified keys
 * must run it first, *including* `readingSync.mergeOnSignIn`: a merge that
 * read `MARKS_KEY` before the fold would upload a payload without the legacy
 * sermon marks, and its response would then overwrite the folded cache —
 * permanently destroying pre-upgrade highlights (a real race: the fold used
 * to run lazily in the stores while the merge fetch was in flight).
 *
 * Idempotent and quota-safe: each legacy key is removed only after the fold
 * has durably written (a full/private-mode storage keeps the legacy copy and
 * retries next read instead of destroying the only copy).
 */
export function migrateLegacySermonState(): void {
	// `typeof localStorage` is no guard where storage is blocked: Chrome throws
	// on merely reading the property ("Access is denied for this document"),
	// typeof included (Sentry OCHORUS-WEB-13). So the reading is tried.
	try {
		if (!globalThis.localStorage) return;
	} catch {
		return;
	}
	try {
		const rawMarks = localStorage.getItem(LEGACY_SERMON_MARKS_KEY);
		if (rawMarks) {
			const store: MarksStore = JSON.parse(localStorage.getItem(MARKS_KEY) || '{}');
			for (const [slug, ms] of Object.entries(
				JSON.parse(rawMarks) as Record<string, Mark[]>
			)) {
				const key = workKey('sermon', slug, SERMON_CHAPTER_ORDER);
				if (!store[key] && Array.isArray(ms) && ms.length) store[key] = { m: ms };
			}
			localStorage.setItem(MARKS_KEY, JSON.stringify(store));
			localStorage.removeItem(LEGACY_SERMON_MARKS_KEY);
		}
	} catch {
		/* corrupt blob or quota failure — keep the legacy copy, retry later */
	}
	try {
		const rawAnchors = localStorage.getItem(LEGACY_SERMON_ANCHOR_KEY);
		if (rawAnchors) {
			const anchors: Record<string, number> = JSON.parse(
				localStorage.getItem(ANCHOR_KEY) || '{}'
			);
			for (const [slug, p] of Object.entries(
				JSON.parse(rawAnchors) as Record<string, number>
			)) {
				const key = workKey('sermon', slug, SERMON_CHAPTER_ORDER);
				if (anchors[key] == null && p > 0) anchors[key] = p;
			}
			localStorage.setItem(ANCHOR_KEY, JSON.stringify(anchors));
			localStorage.removeItem(LEGACY_SERMON_ANCHOR_KEY);
		}
	} catch {
		/* corrupt blob or quota failure — keep the legacy copy, retry later */
	}
}

// --- Highlights & notes -------------------------------------------------------
/**
 * A highlight/note: a character range inside one paragraph of a chapter.
 * `p` = top-level block index in `.reading`; `s`/`e` index that paragraph's text
 * content (layout-independent). `e === -1` means "to the paragraph's end".
 */
export interface Mark {
	id: string;
	p: number;
	s: number;
	e: number;
	note?: string;
	/** Highlight colour key (see HIGHLIGHT_COLORS); absent = the default gold. */
	color?: string;
	/**
	 * The EDITION this mark's offsets were measured against — the content
	 * language, with Modern English as its own edition (`en-modern`). Absent on
	 * anything written before editions were tagged; see `markInEdition`.
	 */
	lang?: string;
	/**
	 * The text this segment covered when it was made (first QUOTE_MAX chars) —
	 * how it is found again after a repair shifts the chapter's text. Absent on
	 * marks made before this was stored. See `#lib/markAnchor`.
	 */
	q?: string;
}

/**
 * An edition is a content language, plus `en-modern` for the Modern English
 * text — the same strings the chapter reader uses to fetch a chapter, so a
 * mark's `lang` and the text it was made against can never drift apart.
 *
 * `{p, s, e}` offsets index one edition's characters. A book's editions share a
 * slug and chapter order (that IS the content model: per-language rows under
 * one slug), so the storage key alone cannot tell them apart — which is how a
 * highlight made in the original text came to be painted across the middle of
 * the modern text's words, and why removing it there deleted the real one.
 */

/**
 * The Modern English edition's content language. Mirrors the backend's single
 * `MODERN_LANGUAGE` constant (library/contemporize.py) — there is exactly one
 * modern edition, and it is English.
 */
export const MODERN_EDITION = 'en-modern';

/**
 * A book chapter's path in the Modern English edition (unlocalized). The
 * edition has its own prerendered address — indexable there, where the old
 * `?edition=modern` flag canonicalized to the original and never was.
 */
export const modernChapterPath = (slug: string, order: number) => `/books/${slug}/modern/${order}`;

// --- Bible chapter URL segments -----------------------------------------------
// Here rather than in a module of their own because `bookChapterPath` needs them
// and this file must import nothing (the build scripts load it under bare Node;
// nodeLoadable.test.ts).

/**
 * Bible-book chapter URLs follow the Bible's own numbering (bug #15).
 *
 * A Bible book (the `the-bible` series) is stored as an Introduction at
 * chapter order 1, the book's chapters at 2..N+1, and a Conclusion at N+2 —
 * so `/books/leviticus/15/` used to open Leviticus 14 while
 * `/scripture/leviticus/15/` opened Leviticus 15. The stored order is a public
 * contract that reading progress, highlights, bookmarks and plans key on, so it
 * does not move. Only the URL segment does:
 *
 *   order 1     ↔ `introduction`
 *   order k+1   ↔ `k`             (Leviticus 15 is /books/leviticus/15/)
 *   order N+2   ↔ `conclusion`
 *
 * Every other book keeps `segment === String(order)`. Build chapter paths with
 * `chapterSegment` (reading-schema's `bookChapterPath` does), and read the
 * route param back with `chapterOrder`. The counts are the same in every
 * language that has the Bible (bibleChapterUrls.test.ts holds them to the
 * fixtures).
 */

/** Chapters of each Bible book, by its slug, in canonical order. */
export const BIBLE_CHAPTER_COUNTS: Readonly<Record<string, number>> = {
	'genesis': 50,
	'exodus': 40,
	'leviticus': 27,
	'numbers': 36,
	'deuteronomy': 34,
	'joshua': 24,
	'judges': 21,
	'ruth': 4,
	'1-samuel': 31,
	'2-samuel': 24,
	'1-kings': 22,
	'2-kings': 25,
	'1-chronicles': 29,
	'2-chronicles': 36,
	'ezra': 10,
	'nehemiah': 13,
	'esther': 10,
	'job': 42,
	'psalms': 150,
	'proverbs': 31,
	'ecclesiastes': 12,
	'song-of-songs': 8,
	'isaiah': 66,
	'jeremiah': 52,
	'lamentations': 5,
	'ezekiel': 48,
	'daniel': 12,
	'hosea': 14,
	'joel': 3,
	'amos': 9,
	'obadiah': 1,
	'jonah': 4,
	'micah': 7,
	'nahum': 3,
	'habakkuk': 3,
	'zephaniah': 3,
	'haggai': 2,
	'zechariah': 14,
	'malachi': 4,
	'gospel-of-matthew': 28,
	'gospel-of-mark': 16,
	'gospel-of-luke': 24,
	'gospel-of-john': 21,
	'acts-of-the-apostles': 28,
	'romans': 16,
	'1-corinthians': 16,
	'2-corinthians': 13,
	'galatians': 6,
	'ephesians': 6,
	'philippians': 4,
	'colossians': 4,
	'1-thessalonians': 5,
	'2-thessalonians': 3,
	'1-timothy': 6,
	'2-timothy': 4,
	'titus': 3,
	'philemon': 1,
	'hebrews': 13,
	'james': 5,
	'1-peter': 5,
	'2-peter': 3,
	'1-john': 5,
	'2-john': 1,
	'3-john': 1,
	'jude': 1,
	'revelation': 22,
};

/** A Bible book's front and back matter: one Introduction before its chapters,
 *  one Conclusion after (build_owb_book). bible.ts counts with these too. */
export const BIBLE_INTRO_CHAPTERS = 1;
export const BIBLE_CLOSING_CHAPTERS = 1;

export const INTRODUCTION_SEGMENT = 'introduction';
export const CONCLUSION_SEGMENT = 'conclusion';

const bibleCount = (slug: string): number | undefined =>
	Object.hasOwn(BIBLE_CHAPTER_COUNTS, slug) ? BIBLE_CHAPTER_COUNTS[slug] : undefined;

/** Is `slug` a Bible book, whose chapter URLs follow the Bible's numbering? */
export const isBibleBookSlug = (slug: string): boolean => bibleCount(slug) !== undefined;

/**
 * The reader slug of the Bible book at canonical position `order` (1 Genesis …
 * 66 Revelation), or null past the 66 (the apocrypha the scripture index also
 * knows). `BIBLE_CHAPTER_COUNTS` is listed in canonical order, the order the
 * scripture pages number their books in (pythonbible), so the position is the
 * whole key: the slugs differ (`john` there, `gospel-of-john` here).
 */
export function bibleBookSlugAt(order: number): string | null {
	const slugs = Object.keys(BIBLE_CHAPTER_COUNTS);
	return Number.isInteger(order) && order >= 1 && order <= slugs.length ? slugs[order - 1] : null;
}

/** Where the library's Bible prints chapter `chapter` of the book at canonical
 *  position `order` (unlocalized, no trailing slash), or the book itself when
 *  `chapter` is null; null for a book the library's Bible doesn't have. */
export function bibleTextPath(order: number, chapter: number | null): string | null {
	const slug = bibleBookSlugAt(order);
	if (!slug) return null;
	if (chapter === null) return `/books/${slug}`;
	if (chapter < 1 || chapter > BIBLE_CHAPTER_COUNTS[slug]) return null;
	return bookChapterPath(slug, chapter + BIBLE_INTRO_CHAPTERS, false);
}

/** The URL segment for stored chapter `order` of book `slug`. */
export function chapterSegment(slug: string, order: number): string {
	const n = bibleCount(slug);
	if (n === undefined) return String(order);
	if (order <= BIBLE_INTRO_CHAPTERS) return INTRODUCTION_SEGMENT;
	if (order > n + BIBLE_INTRO_CHAPTERS) return CONCLUSION_SEGMENT;
	return String(order - BIBLE_INTRO_CHAPTERS);
}

/** The chapter number a reader is shown for stored chapter `order`: on a
 *  Bible book the Bible's own number (Genesis 23, not the stored 24 that counts
 *  the Introduction), null for its Introduction or Conclusion; elsewhere the
 *  order itself. */
export function chapterNumber(slug: string, order: number): number | null {
	const n = bibleCount(slug);
	if (n === undefined) return order;
	const k = order - BIBLE_INTRO_CHAPTERS;
	return k >= 1 && k <= n ? k : null;
}

/** How many numbered chapters book `slug` has, given its `stored` count: a
 *  Bible book's own count (50 for Genesis, not 52), else `stored`. */
export const chapterTotal = (slug: string, stored: number): number => bibleCount(slug) ?? stored;

/**
 * The stored chapter order a URL segment names, or `null` for one that names
 * no chapter (a word on an ordinary book, `0`, a Bible chapter past the end).
 */
export function chapterOrder(slug: string, segment: string): number | null {
	const n = bibleCount(slug);
	if (n !== undefined) {
		if (segment === INTRODUCTION_SEGMENT) return BIBLE_INTRO_CHAPTERS;
		if (segment === CONCLUSION_SEGMENT) return n + BIBLE_INTRO_CHAPTERS + BIBLE_CLOSING_CHAPTERS;
	}
	if (!/^[1-9]\d*$/.test(segment)) return null;
	const k = Number(segment);
	if (n === undefined) return k;
	return k <= n ? k + BIBLE_INTRO_CHAPTERS : null;
}

/** A book chapter's path (unlocalized) in the original or the Modern edition —
 *  the one place that choice is spelled. */
export const bookChapterPath = (slug: string, order: number, modern: boolean) =>
	modern ? modernChapterPath(slug, order) : `/books/${slug}/${chapterSegment(slug, order)}`;

/** The plain-language edition behind an edition tag (`en-modern` → `en`). */
export const baseEdition = (edition: string): string =>
	edition === MODERN_EDITION ? 'en' : edition;

/**
 * Does this mark belong to `edition`?
 *
 * An untagged mark counts as the BASE edition of whatever is being read, so
 * untagged marks stay visible in the plain-language edition and never bleed
 * into a `-modern` one. No key migration, no rewrite of the reader's own data:
 * marks are separated within the entry they already share.
 *
 * That rule is a guess for one cohort, and knowingly so. The `?edition=modern`
 * reader shipped before marks were tagged, so a highlight made on the modern
 * text in that window is untagged too, and this treats it as the original's —
 * it shows there, mispositioned, and not on the modern text where it was made.
 * Nothing recorded which text those offsets came from, so no rule can place
 * them correctly; this one is chosen because the overwhelming majority of
 * untagged marks predate the modern edition entirely. Marks made from here on
 * carry their edition and are unaffected.
 */
export const markInEdition = (m: Mark, edition: string): boolean =>
	(m.lang ?? baseEdition(edition)) === edition;

/**
 * The highlight palette. Keys are stored on marks (locale-independent) and map
 * to CSS via `mark.range-mark[data-color="…"]` in app.css. The first entry is
 * the default — a mark with no `color` renders as gold, so existing highlights
 * are unaffected.
 */
export const HIGHLIGHT_COLORS = ['gold', 'blue', 'green', 'rose'] as const;
export type HighlightColor = (typeof HIGHLIGHT_COLORS)[number];
export const DEFAULT_HIGHLIGHT: HighlightColor = 'gold';

/** All marks for one chapter. */
export interface ChapterMarks {
	m: Mark[];
	/**
	 * Deletion tombstones: `{ group id -> deleted-at ms }`. A removed mark is
	 * recorded here and sent with every sync so the server (which now unions
	 * marks instead of replacing) can't let a stale device resurrect it. Absent
	 * when the chapter has never had a deletion.
	 */
	d?: Record<string, number>;
}

/** `workKey(kind, slug, order)` -> ChapterMarks. */
export type MarksStore = Record<string, ChapterMarks>;

// --- Bookmarks ----------------------------------------------------------------
/**
 * A saved place in a book: a chapter (`order`) + a paragraph index (`p`) within
 * it, with a short `snippet` and the chapter `title` captured at save time.
 * Distinct from `ProgressRecord` (the single auto-saved resume point) and from
 * `Mark` (a text-range highlight).
 *
 * `title` is a CACHE, not the truth: it is frozen at save time and nothing
 * reconciles it, so a chapter retitled since then leaves it quoting text that
 * no longer exists. Render the live title from the loaded work and fall back to
 * this only when that work isn't loaded — see `TocDrawer` and the notebook.
 * (`marks` and `progress` store no title at all, for exactly this reason; the
 * snapshot earns its place here because a bookmark list has to read offline.)
 */
export interface Bookmark {
	id: string;
	order: number;
	p: number;
	snippet: string;
	title: string;
	at: number;
}

/** book slug -> that book's bookmarks. */
export type BookmarksStore = Record<string, Bookmark[]>;

// --- Reading position ---------------------------------------------------------
/** The resume point for a book: last chapter opened + paragraph within it. */
export interface ProgressRecord {
	order: number;
	paragraph_index: number;
	language: string;
	at: number;
	/**
	 * When the reader FINISHED this work (epoch ms), or null/absent while it is
	 * still in progress. Set by reaching the end of the last chapter (books) or
	 * the single document (sermons, bios), or an explicit "mark as finished".
	 * A finished work drops out of "Continue reading" and onto the finished /
	 * history shelf. Reopening it does not clear this — only an explicit
	 * un-finish does. Synced with the account: finishing unions across devices
	 * (earliest wins), like the streak; see readingSync / reading views.
	 *
	 * It is the FIRST completion, and it is history: seals, the year in books,
	 * bookplates and the "finished" count read it, so starting the book again
	 * never takes a completion away. Whether the work is finished NOW — the
	 * Continue lists, the shelves, the book page's verb — is `isFinishedNow`,
	 * which also weighs `restarted_at` and `last_finished_at`.
	 */
	finished_at?: number | null;
	/**
	 * When the reader started this finished work AGAIN (epoch ms) — a reread
	 * (see `saveProgress` for what counts). While it is later than the last
	 * finish the work is in progress again. Synced; the account keeps the
	 * latest any device reports, so a device still holding the old finish
	 * can't re-mark it finished.
	 */
	restarted_at?: number | null;
	/**
	 * When a REREAD was finished (epoch ms): a finish after `restarted_at`.
	 * `finished_at` keeps the first completion (earliest wins), so the latest
	 * one lives here. Synced; the account keeps the latest.
	 */
	last_finished_at?: number | null;
	/**
	 * How far through the whole book this place is, 0–100, by words (the
	 * reader's own "N% through" figure, stored when it saves the place). The
	 * lists that show progress have only the book's chapter count, so without
	 * it each surface estimated its own number. Device-local: the account keeps
	 * no percent, so a record synced from another device goes without one until
	 * it is read here. See `workPercent`.
	 */
	pct?: number;
	/**
	 * The furthest chapter the reader has REACHED, where `order` is only the
	 * one last opened: opening the next chapter or reading one to its end
	 * advances it, a peek ahead from the contents or a search doesn't — so
	 * Continue can come back from a peek. Absent on records from before it
	 * existed: read as `order` (see `furthestOf`). Synced; the account keeps
	 * the highest any device reports.
	 */
	furthest?: number;
}

/** The furthest chapter reached; a record from before it was kept, its `order`. */
export function furthestOf(rec: Pick<ProgressRecord, 'order' | 'furthest'>): number {
	return rec.furthest ?? rec.order;
}

/**
 * The chapter "Continue" opens: the one last opened, unless that was a peek
 * past the furthest chapter reached — then back to the furthest. (The reader
 * restores the paragraph there from its own anchor.)
 */
export function resumeOrderOf(rec: Pick<ProgressRecord, 'order' | 'furthest'>): number {
	return Math.min(rec.order, furthestOf(rec));
}

export type FinishFields = Pick<ProgressRecord, 'finished_at' | 'restarted_at' | 'last_finished_at'>;

/** When the reader most recently finished this work (ms), or null if never. */
export function lastFinishOf(rec: FinishFields): number | null {
	const first = rec.finished_at ?? null;
	const last = rec.last_finished_at ?? null;
	if (first == null) return last;
	return last == null ? first : Math.max(first, last);
}

/**
 * Is the work finished NOW — finished, and not started again since? The
 * status every "where am I" surface reads (Continue, shelves, the book page).
 * History (seals, the year in books, counts) reads `finished_at` instead.
 */
export function isFinishedNow(rec: FinishFields): boolean {
	const finished = lastFinishOf(rec);
	return finished != null && !(rec.restarted_at != null && rec.restarted_at > finished);
}

/** `workSlugKey(kind, slug)` -> ProgressRecord. */
export type ProgressMap = Record<string, ProgressRecord>;

// --- Chapter-scoped key -------------------------------------------------------
/** localStorage sub-key for a chapter (marks and anchors both use this). Slugs
 *  never contain ':' so the last ':' separates slug from order. */
export const chapterKey = (slug: string, order: number) => `${slug}:${order}`;

export function parseChapterKey(key: string): { slug: string; order: number } | null {
	const i = key.lastIndexOf(':');
	if (i < 0) return null;
	const order = Number(key.slice(i + 1));
	if (!Number.isFinite(order)) return null;
	return { slug: key.slice(0, i), order };
}
