import { browser } from '$app/environment';
import { readingSync } from './readingSync';
import { readingActivity } from './readingActivity.svelte';
import { storageHealth } from './storageHealth.svelte';
import { undo, UNDO_MS } from './undo.svelte';
import { addPending, clearPending } from './removals';
import {
	PROGRESS_KEY,
	CONTINUE_REMOVED_KEY,
	ANCHOR_KEY,
	migrateLegacySermonState,
	workKey,
	workSlugKey,
	baseEdition,
	furthestOf,
	isFinishedNow,
	lastFinishOf,
	parseWorkSlugKey,
	type FinishFields,
	type WorkKind,
	type ProgressRecord,
	type ProgressMap
} from './reading-schema';

/** Guarded localStorage write: never throws (a quota error here runs inside the
 * reader's per-chapter effect), and flags storageHealth so the reader is warned
 * their place/notes may not persist rather than losing them silently. */
function safeSet(key: string, value: string): void {
	try {
		localStorage.setItem(key, value);
	} catch {
		storageHealth.fail();
	}
}

/**
 * Reading progress, stored in localStorage (keyed by work — bare slug for
 * books, `sermon:slug` for sermons) as the offline cache. When signed in,
 * every change is also mirrored to the account via `readingSync` so the
 * reader's place follows them across devices.
 *
 * A record captures the exact resume point: the last `order` (chapter) opened
 * plus the `paragraph_index` scrolled to within it (sermons are single
 * documents — their order is always 1), so "Continue reading" can deep-link
 * straight back to the spot.
 */
function read(): ProgressMap {
	if (!browser) return {};
	try {
		return JSON.parse(localStorage.getItem(PROGRESS_KEY) || '{}');
	} catch {
		return {};
	}
}

function write(map: ProgressMap) {
	if (browser) safeSet(PROGRESS_KEY, JSON.stringify(map));
}

function readRemoved(): Record<string, number> {
	if (!browser) return {};
	try {
		return JSON.parse(localStorage.getItem(CONTINUE_REMOVED_KEY) || '{}') || {};
	} catch {
		return {};
	}
}

function writeRemoved(map: Record<string, number>) {
	if (browser) safeSet(CONTINUE_REMOVED_KEY, JSON.stringify(map));
}

/**
 * Every work's progress, less the unfinished ones the reader took out of
 * "Continue reading" (the card's ×) and has not opened since. The resume
 * surfaces (the strip, the home hero, /reading's list, the widget) read this;
 * the Bookshelf and stats still read `allProgress`, so nothing is lost.
 */
export function resumableProgress(): ReturnType<typeof allProgress> {
	const removed = readRemoved();
	return allProgress().filter((p) => {
		const at = removed[workSlugKey(p.kind, p.slug)];
		return at == null || p.at > at || isFinishedNow(p);
	});
}

/**
 * Take a work out of "Continue reading" WITHOUT finishing it, with a short
 * Undo. Its progress is kept; reading it again brings it back.
 */
export function offerRemoveFromContinue(slug: string, kind: WorkKind = 'book'): void {
	if (!browser) return;
	const key = workSlugKey(kind, slug);
	const rec = read()[key];
	if (!rec) return;
	const removed = readRemoved();
	removed[key] = rec.at;
	writeRemoved(removed);
	window.dispatchEvent(new CustomEvent('ochorus:sync'));
	undo.offer({
		restore: () => {
			const now = readRemoved();
			delete now[key];
			writeRemoved(now);
			window.dispatchEvent(new CustomEvent('ochorus:sync'));
		}
	});
}

/** All in-progress works, newest first — powers the "Continue reading" lists. */
export function allProgress(): (ProgressRecord & { slug: string; kind: WorkKind })[] {
	return Object.entries(read())
		.map(([key, r]) => ({ ...parseWorkSlugKey(key), ...r }))
		.sort((a, b) => b.at - a.at);
}

export function getProgress(slug: string, kind: WorkKind = 'book'): number | null {
	return read()[workSlugKey(kind, slug)]?.order ?? null;
}

export function getProgressRecord(slug: string, kind: WorkKind = 'book'): ProgressRecord | null {
	return read()[workSlugKey(kind, slug)] ?? null;
}

/** Record which chapter is open. Keeps the best-known paragraph position: the
 * device-local anchor, else (same chapter, e.g. fresh device after a sync) the
 * synced paragraph_index — so opening a chapter never clobbers the resume point
 * before the reader has restored it. */
export function saveProgress(
	slug: string,
	order: number,
	language = 'en',
	kind: WorkKind = 'book'
): void {
	if (!browser) return;
	const map = read();
	const key = workSlugKey(kind, slug);
	const prev = map[key];
	// A paragraph index only means something in the text it was measured on:
	// carry the old record's paragraph only when it was in this language, or an
	// English place would open the Spanish edition at the same index.
	const paragraph_index =
		getScrollAnchor(slug, order, kind, language) ??
		(prev && prev.order === order && prev.language === language ? prev.paragraph_index : 0);
	// `at` is when the POSITION last changed, not when the book was last
	// opened. A bare open of the same spot used to re-stamp it "now", which
	// made this device's untouched place look newer than another device's real
	// reading — and, pushed on sign-in, overwrote it on the server. The record
	// is left alone until the reader actually moves.
	if (prev && prev.order === order && prev.paragraph_index === paragraph_index && prev.language === language) {
		readingActivity.recordToday();
		return;
	}
	const now = Date.now();
	const restarting = prev != null && startsAgain(prev, order);
	// Opening the NEXT chapter (or any before it) is reading on and moves the
	// furthest; jumping further ahead is a peek, which only reading that chapter
	// to its end (`markReached`) turns into progress. A reread starts a new
	// read-through, so its furthest starts again at the chapter it is on.
	const before = prev && !restarting ? furthestOf(prev) : order;
	const furthest = order <= before + 1 ? Math.max(before, order) : before;
	// The finish stamps ride forward unchanged — the first completion is
	// history and is never cleared by reading. Starting again only adds
	// `restarted_at`, which is what makes the work in progress again.
	const rec: ProgressRecord = {
		order,
		paragraph_index,
		language,
		at: now,
		finished_at: prev?.finished_at ?? null,
		...(prev?.last_finished_at != null ? { last_finished_at: prev.last_finished_at } : {}),
		...(restarting
			? { restarted_at: restartStamp(prev, now) }
			: prev?.restarted_at != null
				? { restarted_at: prev.restarted_at }
				: {}),
		furthest
	};
	map[key] = rec;
	write(map);
	readingSync.pushProgress(kind, slug, rec);
	// Opening/advancing a chapter is the "read today" signal for the streak.
	readingActivity.recordToday();
}

/**
 * Does opening chapter `order` start a finished work AGAIN?
 *
 * Only reading on does: the work is finished now, the chapter the reader last
 * opened was opened AFTER that finish, and this is the chapter straight after
 * it. So a reread from chapter 1 turns into "in progress" the moment the
 * reader goes on to chapter 2 — while opening any one chapter of a finished
 * book (looking something up, a link from search, a verse) leaves it
 * finished. (Reading on is the same signal that moves `furthest`; a jump is a
 * peek there too.) A single-document work (a sermon, a bio) has no next
 * chapter, so it is never restarted this way; the book page's "Read again"
 * restarts explicitly (`restartWork`).
 */
export function startsAgain(
	prev: Pick<ProgressRecord, 'order' | 'at'> & FinishFields,
	order: number
): boolean {
	if (!isFinishedNow(prev)) return false;
	const finished = lastFinishOf(prev) ?? 0;
	return prev.at > finished && order === prev.order + 1;
}

/**
 * The stamp that starts a finished work again: now, or just after its latest
 * finish when that came from a device whose clock runs ahead of this one's —
 * else the restart would sort before the finish and the work stay finished
 * (`markFinished` holds a finish after a restart the same way).
 */
function restartStamp(prev: FinishFields, now: number): number {
	return Math.max(now, (lastFinishOf(prev) ?? 0) + 1);
}

/**
 * "Read again" — the reader chose to start a finished work over from chapter
 * `order`. Its place moves there, a new read-through begins (`restarted_at`,
 * `furthest` back to that chapter) and it is in progress again everywhere.
 * The first completion (`finished_at`) is kept: seals, the year in books and
 * the finished count don't lose it. A no-op unless the work is finished now.
 */
export function restartWork(slug: string, order: number, kind: WorkKind = 'book'): void {
	if (!browser) return;
	const map = read();
	const key = workSlugKey(kind, slug);
	const prev = map[key];
	if (!prev || !isFinishedNow(prev)) return;
	const now = Date.now();
	const rec: ProgressRecord = {
		...prev,
		order,
		paragraph_index: 0,
		at: now,
		restarted_at: restartStamp(prev, now),
		furthest: order
	};
	delete rec.pct;
	map[key] = rec;
	write(map);
	readingSync.pushProgress(kind, slug, rec);
	window.dispatchEvent(new CustomEvent('ochorus:sync'));
}

/**
 * Whether chapter `order` is new ground — no place in the work yet, or past
 * the furthest chapter reached — read from the record as it was BEFORE this
 * visit's saveProgress. A chapter behind the furthest, or the one the reader's
 * place is in, is a return. One jumped ahead to and left stays new ground
 * until reading reaches it (`furthest` only moves a chapter at a time; a jump
 * is a peek).
 */
export function isNewGround(rec: Pick<ProgressRecord, 'order' | 'furthest'> | null, order: number): boolean {
	return rec == null || (order > furthestOf(rec) && order !== rec.order);
}

/**
 * The reader got to the end of chapter `order`: it now counts as reached, even
 * if they arrived by jumping ahead. A no-op unless that moves the furthest.
 */
export function markReached(slug: string, order: number, kind: WorkKind = 'book'): void {
	if (!browser) return;
	const map = read();
	const rec = map[workSlugKey(kind, slug)];
	if (!rec || furthestOf(rec) >= order) return;
	rec.furthest = order;
	write(map);
	readingSync.pushProgress(kind, slug, rec);
}

/** Has the reader finished this work? */
/**
 * A book's started / finished state, read from ONE parse of the progress map —
 * for a page that asks about many books at once (a series card, a series page)
 * rather than paying a localStorage read + JSON.parse per question.
 */
export function bookProgressReader(): (slug: string) => { started: boolean; finished: boolean } {
	const map = read();
	return (slug) => {
		const r = map[workSlugKey('book', slug)];
		return { started: r != null, finished: r != null && isFinishedNow(r) };
	};
}

/** When each book was last read (ms; 0 for never), from one parse of the map. */
export function bookReadTimes(): (slug: string) => number {
	const map = read();
	return (slug) => map[workSlugKey('book', slug)]?.at ?? 0;
}

/** Is this work finished NOW (finished, and not started again since)? */
export function isFinished(slug: string, kind: WorkKind = 'book'): boolean {
	const rec = getProgressRecord(slug, kind);
	return rec != null && isFinishedNow(rec);
}

/**
 * Mark a work finished — reaching the end of the last chapter / single document,
 * or an explicit tap. Idempotent: already-finished is a no-op, so the readers
 * can call it freely on every scroll-to-the-end without re-pushing. Requires an
 * existing progress record (there always is one — the reader saves a position on
 * open before anything can finish); a work with no position can't be finished.
 * Returns true when it flipped a work to finished (so a caller can offer Undo).
 */
export function markFinished(slug: string, kind: WorkKind = 'book'): boolean {
	if (!browser) return false;
	const map = read();
	const key = workSlugKey(kind, slug);
	const rec = map[key];
	if (!rec || isFinishedNow(rec)) return false;
	// The first completion stays in `finished_at` (history); finishing a
	// reread records the new one beside it. Either lands after the restart,
	// even one from a device whose clock runs ahead of this one's (else the
	// reread could never be finished here).
	const at = Math.max(Date.now(), (rec.restarted_at ?? 0) + 1);
	if (rec.finished_at == null) rec.finished_at = at;
	else rec.last_finished_at = at;
	write(map);
	// Not debounced: a discrete action, and coalescing it with scroll saves is a
	// hazard for the un-finish direction (see readingSync.setFinished).
	readingSync.setFinished(kind, slug, rec, true);
	window.dispatchEvent(new CustomEvent('ochorus:sync'));
	return true;
}

/**
 * Mark finished AND offer a short Undo — the one "I'm done with this" action
 * behind both auto-detection (reaching the end in a reader) and the explicit
 * taps (the dashboard card). Silent when the work is already finished
 * (`markFinished` is a no-op, so no misleading Undo appears). Returns whether
 * it finished the work just now — the chapter reader celebrates on that.
 */
export function offerFinish(slug: string, kind: WorkKind = 'book'): boolean {
	if (!markFinished(slug, kind)) return false;
	undo.offer({ restore: () => unmarkFinished(slug, kind), kind: 'finished' });
	return true;
}

/**
 * "I've already read this" — finish a book the reader never opened on this
 * device (read on paper, or before Ochorus), straight from the Bookshelf's To
 * read shelf. It gets a record at its last chapter, stamped finished, and a
 * short Undo like any other finish.
 *
 * The account only hears about it once the Undo has lapsed. The server can
 * clear a finish but never forget a position, so pushing at once would make an
 * Undo leave the book on the Reading shelf at its last chapter, not back where
 * it was. Held back, an Undo simply deletes the local record and there is
 * nothing to forget. (A tab closed inside those few seconds leaves the finish
 * local-only until the next sign-in merge carries it up.)
 *
 * A work that already has a record goes through the ordinary `offerFinish`.
 */
export function offerFinishUnopened(
	slug: string,
	lastOrder: number,
	language: string,
	kind: WorkKind = 'book'
): void {
	if (!browser) return;
	const map = read();
	const key = workSlugKey(kind, slug);
	if (map[key]) {
		offerFinish(slug, kind);
		return;
	}
	const now = Date.now();
	const rec: ProgressRecord = {
		order: Math.max(1, lastOrder),
		paragraph_index: 0,
		language,
		at: now,
		finished_at: now,
		furthest: Math.max(1, lastOrder)
	};
	map[key] = rec;
	write(map);
	window.dispatchEvent(new CustomEvent('ochorus:sync'));
	const push = setTimeout(() => readingSync.setFinished(kind, slug, rec, true), UNDO_MS);
	undo.offer({
		kind: 'finished',
		restore: () => {
			clearTimeout(push);
			const m = read();
			delete m[key];
			write(m);
			window.dispatchEvent(new CustomEvent('ochorus:sync'));
		}
	});
}

/**
 * Take a work off the reader's shelf — the Bookshelf's "Remove from shelf" for
 * a book being read or finished. Drops its position here and on the account,
 * which keeps a tombstone so another device still holding the position can't
 * merge it back (reading.models.Removal). Until the account confirms, the
 * removal waits in removals.ts and rides the next merge.
 *
 * Highlights, notes, bookmarks and the reading streak are untouched: this
 * removes the book from the shelf, not the reading that happened in it.
 * Returns the removed record, for `restoreWork` (Undo).
 */
export function removeWork(slug: string, kind: WorkKind = 'book'): ProgressRecord | null {
	if (!browser) return null;
	const map = read();
	const key = workSlugKey(kind, slug);
	const rec = map[key];
	if (!rec) return null;
	delete map[key];
	write(map);
	const at = addPending('progress', kind, slug);
	readingSync.removeProgress(kind, slug, at);
	window.dispatchEvent(new CustomEvent('ochorus:sync'));
	return rec;
}

/**
 * Undo `removeWork`: put the record back, stamped NOW. The account may already
 * hold the tombstone, and it only yields to a write newer than the removal —
 * so the restored position is re-pushed with a fresh clock (its chapter,
 * paragraph and any finish carried unchanged), which lifts the tombstone.
 */
export function restoreWork(slug: string, rec: ProgressRecord, kind: WorkKind = 'book'): void {
	if (!browser) return;
	clearPending('progress', kind, slug);
	const map = read();
	const restored: ProgressRecord = { ...rec, at: Date.now() };
	map[workSlugKey(kind, slug)] = restored;
	write(map);
	readingSync.pushProgress(kind, slug, restored);
	window.dispatchEvent(new CustomEvent('ochorus:sync'));
}

/** Un-finish a work — an explicit "not done after all" / Undo. Clears the stamp
 *  and, while online, tells the server to clear it too (a live-only signal, like
 *  un-favoriting; the sign-in merge never carries it). On a reread it clears
 *  only the reread's finish, back to reading again — the first completion
 *  stands (the server applies the same rule; see _upsert_progress). */
export function unmarkFinished(slug: string, kind: WorkKind = 'book'): void {
	if (!browser) return;
	const map = read();
	const key = workSlugKey(kind, slug);
	const rec = map[key];
	if (!rec || !isFinishedNow(rec)) return;
	if (rec.restarted_at != null) rec.last_finished_at = null;
	else rec.finished_at = rec.last_finished_at = null;
	write(map);
	readingSync.setFinished(kind, slug, rec, false);
	window.dispatchEvent(new CustomEvent('ochorus:sync'));
}

/**
 * The account's synced position in a work — what another device last pushed —
 * or null when there is none, or the reader is offline or signed out. The
 * route-facing name for `readingSync.fetchProgress`, so surfaces keep going
 * through this module for everything progress-shaped.
 */
export function fetchSyncedProgress(slug: string, kind: WorkKind = 'book'): Promise<ProgressRecord | null> {
	return readingSync.fetchProgress(kind, slug);
}

/**
 * Store the reader's by-words "% through the book" on the work's record, for
 * the surfaces that can't compute it (see ProgressRecord.pct). Only while the
 * record names this chapter, and never a new `at`: it describes the place, it
 * doesn't move it.
 */
export function saveProgressPercent(
	slug: string,
	order: number,
	pct: number,
	kind: WorkKind = 'book'
): void {
	if (!browser) return;
	const map = read();
	const rec = map[workSlugKey(kind, slug)];
	const rounded = Math.round(pct);
	// Not while peeking past the furthest chapter: the figure would describe a
	// place Continue doesn't go back to.
	if (!rec || rec.order !== order || rec.order > furthestOf(rec) || rec.pct === rounded) return;
	rec.pct = rounded;
	write(map);
	// Debounced like any position push, so it rides the next one; the account
	// takes it for the same position (see _upsert_progress).
	readingSync.pushProgress(kind, slug, rec);
}

/**
 * In-chapter scroll position, anchored to a paragraph index rather than a pixel
 * offset so it survives font-size / measure changes. Keyed by `slug:order`
 * (books) / `sermon:slug:1` (sermons). The anchor for the *current* chapter is
 * also folded into the work's progress record so a resume lands on the exact
 * paragraph.
 *
 * Each anchor carries the language of the text it indexes (Modern English
 * counts as English — its paragraphs match the original's), so a place saved
 * in one edition is not applied to another. A bare number is an anchor saved
 * before that, which still restores anywhere until it is next overwritten.
 */
type Anchor = number | { p: number; lang: string };
type AnchorMap = Record<string, Anchor>;

function readAnchors(): AnchorMap {
	if (!browser) return {};
	migrateLegacySermonState();
	try {
		return JSON.parse(localStorage.getItem(ANCHOR_KEY) || '{}');
	} catch {
		return {};
	}
}

/** The saved paragraph for a chapter — in `language`'s text when given. */
export function getScrollAnchor(
	slug: string,
	order: number,
	kind: WorkKind = 'book',
	language?: string
): number | null {
	const a = readAnchors()[workKey(kind, slug, order)];
	if (a === undefined) return null;
	if (typeof a === 'number') return a;
	return language === undefined || a.lang === baseEdition(language) ? a.p : null;
}

export function saveScrollAnchor(
	slug: string,
	order: number,
	paragraphIndex: number,
	kind: WorkKind = 'book',
	language?: string
): void {
	if (!browser) return;
	const map = readAnchors();
	if (paragraphIndex <= 0) {
		delete map[workKey(kind, slug, order)];
	} else {
		map[workKey(kind, slug, order)] =
			language === undefined ? paragraphIndex : { p: paragraphIndex, lang: baseEdition(language) };
	}
	safeSet(ANCHOR_KEY, JSON.stringify(map));

	// Keep the work's resume point in step with where we actually are — when
	// it moved. A restore lands on the paragraph the record already names and
	// fires the same save; that is not reading, and must not re-stamp `at`
	// (see saveProgress).
	const progress = read();
	const rec = progress[workSlugKey(kind, slug)];
	const p = Math.max(0, paragraphIndex);
	if (rec && rec.order === order && rec.paragraph_index !== p) {
		rec.paragraph_index = p;
		rec.at = Date.now();
		write(progress);
		readingSync.pushProgress(kind, slug, rec);
	}
}
