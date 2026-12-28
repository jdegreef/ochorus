/**
 * The Sermons shelf's head and ways in (design: sermons 30 ideas, 2026-11-30),
 * built from the shelf the page already loads — no request of their own.
 * Pure, so the route stays markup and these stay tested (sermonShelf.test.ts).
 */
import type { SermonSummary } from '#lib/library-public.ts';
import { bibleBookSlug, sermonCountsByBook, SERMONS_ON_FLOOR } from '#lib/sermonsOn.ts';

type Shelf = Pick<SermonSummary, 'author' | 'scripture_book' | 'scripture_book_order'>[];
type Preacher = SermonSummary['author'];

/** The distinct preachers on a shelf, in first-seen order. */
function preachers(sermons: Shelf): Preacher[] {
	const m = new Map<string, Preacher>();
	for (const s of sermons) if (!m.has(s.author.slug)) m.set(s.author.slug, s.author);
	return [...m.values()];
}

/**
 * Faces for the shelf's head: up to `n` preachers with a portrait, spread
 * evenly across the centuries (oldest first, by death year, the living last),
 * so the fan reads as the whole span — Chrysostom to today — and not as one
 * crowded Victorian decade. Ties by slug, so the prerender and the hydrated
 * page agree.
 */
export function headFaces(sermons: Shelf, n = 8): Preacher[] {
	const withFace = preachers(sermons)
		.filter((a) => a.photo_url)
		.sort((a, b) => {
			const x = a.death_year ?? 9999;
			const y = b.death_year ?? 9999;
			return x - y || (a.slug < b.slug ? -1 : a.slug > b.slug ? 1 : 0);
		});
	if (withFace.length <= n) return withFace;
	// n evenly spaced picks over the sorted list, always both ends.
	return Array.from(
		{ length: n },
		(_, i) => withFace[Math.round((i * (withFace.length - 1)) / (n - 1))]
	);
}

/**
 * Whole centuries between the earliest preacher's death and `year` — 16 for
 * Chrysostom (d. 407) in 2026. Null under 2: "1 century" says nothing a
 * reader would notice, and a young translated shelf may be all moderns.
 */
export function centuriesSpanned(sermons: Shelf, year: number): number | null {
	let first = Infinity;
	for (const a of preachers(sermons))
		if (a.death_year != null && a.death_year < first) first = a.death_year;
	if (!Number.isFinite(first)) return null;
	const n = Math.floor((year - first) / 100);
	return n >= 2 ? n : null;
}

export interface PreachedBook {
	/** Canonical position, Genesis = 1. */
	position: number;
	/** The book as this shelf's sermons name it ("John", "Juan"). */
	name: string;
	count: number;
	/** The Bible edition's slug (`gospel-of-john`): its ground under
	 *  /covers/art carries the book's Hebrew or Greek name, which serves every
	 *  language's shelf alike. */
	art: string;
}

/**
 * The books preached most on this shelf, most first: only books with a
 * /sermons/on/ page (SERMONS_ON_FLOOR), so every tile is a real link. Ties in
 * canonical order. Empty when fewer than `min` qualify — two lonely tiles are
 * not a shelf, and the full list below still serves.
 */
export function mostPreachedBooks(sermons: Shelf, n = 6, min = 3): PreachedBook[] {
	const names = new Map<number, string>();
	for (const s of sermons)
		if (s.scripture_book_order != null && s.scripture_book && !names.has(s.scripture_book_order))
			names.set(s.scripture_book_order, s.scripture_book);
	const books = [...sermonCountsByBook(sermons)]
		.filter(([, c]) => c >= SERMONS_ON_FLOOR)
		.map(([position, count]) => ({
			position,
			count,
			name: names.get(position) ?? '',
			art: bibleBookSlug(position) ?? ''
		}))
		.filter((b) => b.name && b.art)
		.sort((a, b) => b.count - a.count || a.position - b.position)
		.slice(0, n);
	return books.length >= min ? books : [];
}

/**
 * The wedge of a clock face filled to `minutes` of an hour, as an SVG path on
 * a 40×40 box centred at (20, 20), radius 15 — the "Short on time?" tiles.
 * A full hour or more is the whole disc (an arc can't close on itself).
 */
export function clockWedge(minutes: number): string {
	const frac = Math.min(1, Math.max(0, minutes / 60));
	if (frac >= 1) return 'M20 5a15 15 0 1 1 0 30a15 15 0 1 1 0-30Z';
	const a = 2 * Math.PI * frac;
	const x = (20 + 15 * Math.sin(a)).toFixed(2);
	const y = (20 - 15 * Math.cos(a)).toFixed(2);
	return `M20 20L20 5A15 15 0 ${frac > 0.5 ? 1 : 0} 1 ${x} ${y}Z`;
}

/** Where a quotation hangs in the flat list: after this row of every page. */
export const QUOTE_AFTER_ROW = 8;
