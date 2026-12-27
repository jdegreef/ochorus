// The day's three picks — the verse, the devotional reading for this date and
// the sermon of the day — fetched and chosen together, for everything that
// shows "today" in one piece (the home page's Today card first). One
// function, so no two of them can disagree about what today's verse is.
//
// The verse and the reading come from the dated devotionals' shelf
// (`getDailyShelf`). Ochorus's Scripture is the Open Word Bible (CLAUDE.md),
// so the shelf only supplies the day's references, and the verse is shown in
// the OWB's words, tagged OWB: in English the first one the Scripture API
// knows; elsewhere the first one the shelf has the reader's OWB for (its
// `verse`, beside a translated excerpt that quotes an older Bible). Only a
// language with no OWB shows the devotional's own quotation. The sermon is
// `pickDailySermon`'s. Chosen with the caller's LOCAL date: every caller is
// client-side for that reason.

import { getBook, getDailyShelf, listSermonPicks, type DailyEntry, type SermonPick } from '#lib/library-public.ts';
import { bibleIn } from '#lib/bible.ts';
import { pickDailyChapter, type DailyChapter } from '#lib/dailyChapter.ts';
import { dateKey } from '#lib/dailyDate.ts';
import { pickDailySermon } from '#lib/dailySermon.ts';
import { pickToday, startsMidSentence, trimUnpairedQuotes, type Verse } from '#lib/todayCard.ts';
import { lookupScripture } from '#lib/scripture.svelte.ts';
import { contentLang } from '#lib/reading.ts';
import { readTodaySnapshot } from '#lib/todaySnapshot.ts';

export type TodayPicks = {
	reading: DailyEntry | null;
	/** The verse, and the language its words are in. */
	verse: (Verse & { lang: string }) | null;
	sermon: SermonPick | null;
	/** The chapter of the day (#lib/dailyChapter), where the language has the
	 *  Bible (`bibleIn`); `word_count` when the book's contents could be fetched. */
	chapter: (DailyChapter & { word_count?: number }) | null;
};

/** How many of the shelf's references English tries in the OWB. */
const OWB_TRIES = 3;

/** The day's verse in the OWB: in English the first candidate the Scripture
 *  API has (looked up together), elsewhere the first the shelf sent the OWB's
 *  words for; null when there is none. Only where the shelf sends no OWB at
 *  all (a language without one) is the first candidate's own quotation used.
 *  A candidate that starts mid-sentence gives way to one that stands alone. */
async function verseOf(verses: (Verse & { from: DailyEntry })[], lang: string): Promise<TodayPicks['verse']> {
	if (lang !== 'en') {
		if (verses.some((v) => v.from.verse !== undefined)) {
			const held = verses.filter((v) => v.from.verse);
			const v = held.find((v) => !startsMidSentence(v.from.verse!)) ?? held[0];
			return v
				? { text: trimUnpairedQuotes(v.from.verse!), ref: `${v.ref} · OWB`, lang: contentLang(v.from.book.language) }
				: null;
		}
		const v = verses[0];
		return v ? { text: v.text, ref: v.ref, lang: contentLang(v.from.book.language) } : null;
	}
	const found = await Promise.all(verses.slice(0, OWB_TRIES).map((v) => lookupScripture(v.ref)));
	const hits = found.flatMap((r) =>
		r?.verses.length ? [{ text: r.verses.map((v) => v.text).join(' '), reference: r.reference }] : []
	);
	const hit = hits.find((h) => !startsMidSentence(h.text)) ?? hits[0];
	return hit
		? { text: trimUnpairedQuotes(hit.text), ref: `${hit.reference} · OWB`, lang: 'en' }
		: null;
}

/**
 * The verse alone for the local date of `day` — what the home-screen widget
 * stores for the next few days (#lib/widgetSync), chosen exactly as
 * `loadTodayPicks` chooses it, so the widget and the Today card agree. Null
 * when the language has none, or the fetch failed.
 */
export async function loadDayVerse(day: Date, lang: string): Promise<TodayPicks['verse']> {
	const readings = await getDailyShelf(dateKey(day), lang).then((r) => r.readings, () => []);
	return verseOf(pickToday(readings, day).verses, lang);
}

/**
 * Today's picks in `lang` for the local date of `now`. A failed fetch leaves
 * that pick null (a language with no devotional has no verse or reading, one
 * with no sermon no sermon) rather than failing the whole day.
 */
export async function loadTodayPicks(now: Date, lang: string): Promise<TodayPicks> {
	const [readings, sermons, chapter] = await Promise.all([
		getDailyShelf(dateKey(now), lang).then((r) => r.readings, () => []),
		readTodaySnapshot(lang).then((snap) => snap?.sermons ?? listSermonPicks(lang)).catch(() => []),
		chapterOf(now, lang)
	]);
	const { reading, verses } = pickToday(readings, now);
	return { reading, verse: await verseOf(verses, lang), sermon: pickDailySermon(sermons, now), chapter };
}

/** The chapter of the day where `lang` has the Bible, with its length from the
 *  book's contents. The pick never waits on that fetch's success: without it
 *  the chapter is still offered, only with no reading time. */
async function chapterOf(now: Date, lang: string): Promise<TodayPicks['chapter']> {
	if (!bibleIn(lang)) return null;
	const pick = pickDailyChapter(now, lang);
	// The build's lengths (#lib/todaySnapshot) spare the page a whole Bible
	// book's record from the API for one number.
	const stored = (await readTodaySnapshot(lang))?.chapterWords?.[pick.slug];
	const word_count = stored
		? stored[String(pick.order)]
		: (await getBook(pick.slug, lang).then((b) => b.chapters, () => [])).find((c) => c.order === pick.order)
				?.word_count;
	return word_count ? { ...pick, word_count } : pick;
}
