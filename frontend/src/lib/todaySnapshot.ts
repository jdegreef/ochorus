// What the home page's Today card and season calendar read, written at build
// time as one static file per locale (routes/today-data/[lang].json).
//
// Before this (2026-11-30) every home page view asked the live API for it:
// the sermon picks list, a whole Bible book's record for one chapter's
// reading time, and in Advent four more book records for the calendar's
// doors. Those were the slowest calls on the page (up to 5.6 s each under
// load) and each held the API's single worker. The same data from the static
// host arrives in tens of milliseconds and costs the API nothing.
//
// It is as fresh as the last web build, like every prerendered shelf beside
// it. A reader with no snapshot (the phone app prerenders nothing, a file that
// is missing or fails) gets null, and each caller falls back to the live API.

import { IS_APP } from '#lib/platform/index.ts';
import type { SermonPick } from '#lib/library-public.ts';

/** A season shelf as stored: what `seasonCalendar.resolveDoors` reads. */
export interface SnapshotShelf {
	sermons: { slug: string; title: string; scripture_ref: string }[];
	books: {
		slug: string;
		title: string;
		has_modern_edition?: boolean;
		chapters: { order: number; title: string }[];
	}[];
}

export interface TodaySnapshot {
	/** Every sermon in the locale as a pick row (`?fields=pick`). */
	sermons: SermonPick[];
	/** Word counts of the chapter-of-the-day path's chapters, by Bible book
	 *  slug then reader chapter order; absent where the locale has no Bible. */
	chapterWords: Record<string, Record<string, number>>;
	/** The season calendars' shelves, by season, where the season has doors. */
	seasons: Record<string, SnapshotShelf>;
}

const once = new Map<string, Promise<TodaySnapshot | null>>();

/** This locale's snapshot, fetched once per page session; null when there is
 *  none (see the module comment). A failure is not remembered. */
export function readTodaySnapshot(lang: string): Promise<TodaySnapshot | null> {
	if (IS_APP || typeof window === 'undefined') return Promise.resolve(null);
	let got = once.get(lang);
	if (!got) {
		got = fetch(`/today-data/${lang}.json`)
			.then((r) => (r.ok ? (r.json() as Promise<TodaySnapshot>) : null))
			.then((s) => (s && Array.isArray(s.sermons) ? s : null))
			.catch(() => null);
		got.then((s) => {
			if (!s) once.delete(lang);
		});
		once.set(lang, got);
	}
	return got;
}
