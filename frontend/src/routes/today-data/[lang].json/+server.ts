/**
 * The Today card's and season calendar's data for one locale, as a static
 * JSON file written at build time (#lib/todaySnapshot says why).
 */
import { error, json } from '@sveltejs/kit';
import { locales } from '#lib/paraglide/runtime.js';
import { getBookExact, listSermonPicks } from '#lib/library-public.ts';
import { ApiError } from '#lib/api.ts';
import { bibleIn } from '#lib/bible.ts';
import { DAILY_CHAPTER_PATH } from '#lib/dailyChapter.ts';
import { SEASON_DOORS, snapshotShelf, type CalendarSeason } from '#lib/seasonCalendar.ts';
import type { SnapshotShelf, TodaySnapshot } from '#lib/todaySnapshot.ts';
import type { EntryGenerator } from './$types';

export const prerender = true;

export const entries: EntryGenerator = () => locales.map((lang) => ({ lang }));

/** A locale's chapter-of-the-day lengths. A book the locale lacks is stored
 *  empty, so the page knows not to ask the API for it either. */
async function chapterWords(lang: string): Promise<TodaySnapshot['chapterWords']> {
	if (!bibleIn(lang)) return {};
	const out: TodaySnapshot['chapterWords'] = {};
	for (const [slug] of DAILY_CHAPTER_PATH) {
		try {
			const book = await getBookExact(slug, lang);
			out[slug] = Object.fromEntries(book.chapters.map((c) => [String(c.order), c.word_count ?? 0]));
		} catch (e) {
			if (!(e instanceof ApiError && e.status === 404)) throw e;
			out[slug] = {};
		}
	}
	return out;
}

export async function GET({ params }) {
	const lang = params.lang;
	if (!(locales as readonly string[]).includes(lang)) {
		error(404, `No Today data for locale '${lang}'.`);
	}
	const seasons: Record<string, SnapshotShelf> = {};
	for (const season of Object.keys(SEASON_DOORS) as CalendarSeason[]) {
		const shelf = await snapshotShelf(lang, season);
		if (shelf) seasons[season] = shelf;
	}
	const body: TodaySnapshot = {
		sermons: await listSermonPicks(lang).catch((e) => {
			if (e instanceof ApiError && e.status === 404) return [];
			throw e;
		}),
		chapterWords: await chapterWords(lang),
		seasons
	};
	return json(body);
}
