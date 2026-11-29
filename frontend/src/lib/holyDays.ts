/**
 * The holy days the home hero greets (seasonal ideas #3, #9, #10, #11, #13,
 * #14, #15, #27): on each, the greeting gives way to the day's own words and
 * a verse from the reader's Bible ($lib/feast-verses, one small file per
 * locale, loaded only on such a day).
 *
 * Every day follows the reader's church calendar ($lib/liturgical): a
 * Russian reader's Christmas Eve is 6 January, their Easter week the Orthodox
 * one. Pure date arithmetic on the reader's local day and hour.
 */
import { localDayNumber } from './dailyArticles';
import {
	christmasDay,
	dayNumber,
	epiphanyDay,
	januaryChristmas,
	paschaDay,
	type Tradition
} from './liturgical';

export type HolyDay =
	| 'christmasEve'
	| 'christmas'
	| 'newYearsEve'
	| 'newYear'
	| 'epiphany'
	| 'goodFriday'
	| 'holySaturday'
	| 'easter'
	| 'pentecost'
	| 'lunarNewYear';

/** The verse each day reads (a key of a feast-verses file); none on Holy
 *  Saturday, the day of silence. */
export type FeastVerse =
	'birth' | 'glory' | 'mercies' | 'arise' | 'finished' | 'risen' | 'tongues' | SevenWord;

/** The seven last words from the cross, in the order they are kept. */
export const SEVEN_WORDS = [
	'forgive',
	'paradise',
	'behold',
	'forsaken',
	'thirst',
	'finished',
	'commend'
] as const;
export type SevenWord = (typeof SEVEN_WORDS)[number];

export const HOLY_DAY_VERSE: Readonly<Record<HolyDay, FeastVerse | null>> = {
	christmasEve: 'birth', // Luke 2:11
	christmas: 'glory', // Luke 2:14
	newYearsEve: 'mercies', // Lamentations 3:22–23
	newYear: 'mercies',
	epiphany: 'arise', // Isaiah 60:1
	goodFriday: 'finished', // John 19:30
	holySaturday: null,
	easter: 'risen', // Matthew 28:6
	pentecost: 'tongues', // Acts 2:6
	lunarNewYear: 'mercies'
};

/**
 * The Lunar New Year (Seollal, Tết), for the languages whose readers keep it.
 * Its date follows the moon, so it is written down rather than computed: the
 * new moon's day in Korea and Vietnam, which agree in these years.
 */
const LUNAR_NEW_YEAR: Readonly<Record<number, [number, number]>> = {
	2027: [1, 6],
	2028: [0, 26],
	2029: [1, 13],
	2030: [1, 3],
	2031: [0, 23],
	2032: [1, 11],
	2033: [0, 31],
	2034: [1, 19],
	2035: [1, 8],
	2036: [0, 28]
};
const LUNAR_LANGS = new Set(['ko', 'vi']);

/** From this hour Christmas Eve and New Year's Eve are their evening. */
export const EVENING_HOUR = 16;

/**
 * The holy day `date` is for a reader of `lang` keeping `t`, or null. Easter
 * is its whole first week (the Paschal greeting is said all Bright Week);
 * Christmas Eve and New Year's Eve begin in the late afternoon.
 */
export function holyDay(date: Date, t: Tradition = 'western', lang = 'en'): HolyDay | null {
	const y = date.getFullYear();
	const today = localDayNumber(date);
	const evening = date.getHours() >= EVENING_HOUR;
	const pascha = paschaDay(y, t);

	// A January Christmas's Eve is 6 January, which in the West is Epiphany.
	const christmas = christmasDay(januaryChristmas(t) && today > dayNumber(y, 0, 7) ? y + 1 : y, t);
	if (today === christmas) return 'christmas';
	if (today === christmas - 1 && evening) return 'christmasEve';
	if (today === dayNumber(y, 0, 1)) return 'newYear';
	if (today === dayNumber(y, 11, 31) && evening) return 'newYearsEve';
	if (today === epiphanyDay(y, t)) return 'epiphany';
	if (today === pascha - 2) return 'goodFriday';
	if (today === pascha - 1) return 'holySaturday';
	if (today >= pascha && today < pascha + 7) return 'easter';
	if (today === pascha + 49) return 'pentecost';
	const lunar = LUNAR_NEW_YEAR[y];
	if (lunar && LUNAR_LANGS.has(lang) && today === dayNumber(y, lunar[0], lunar[1]))
		return 'lunarNewYear';
	return null;
}

/**
 * Good Friday's verse at `date`'s hour. Through the three hours, noon to
 * three, when darkness covered the land, the seven last words are read one
 * after another, each for a seventh of the time (Luke 23:34 at noon, Luke
 * 23:46 at the ninth hour's approach); before and after, "It is finished".
 */
export function goodFridayVerse(date: Date): FeastVerse {
	const minutes = (date.getHours() - 12) * 60 + date.getMinutes();
	if (minutes < 0 || minutes >= 180) return 'finished';
	return SEVEN_WORDS[Math.floor((minutes * SEVEN_WORDS.length) / 180)];
}

/** The verse a holy day reads at `date`. */
export const holyDayVerse = (d: HolyDay, date: Date): FeastVerse | null =>
	d === 'goodFriday' ? goodFridayVerse(date) : HOLY_DAY_VERSE[d];

/** A holy day's title key. Epiphany is Theophany in the Orthodox churches. */
export function holyDayTitleKey(d: HolyDay, t: Tradition = 'western'): string {
	if (d === 'epiphany' && t !== 'western') return 'holyDay.theophany';
	return `holyDay.${d}`;
}

/** The quiet days: the hero lays down its ornaments and its colour. */
export const isQuietDay = (d: HolyDay | null) => d === 'goodFriday' || d === 'holySaturday';

export interface FeastVerseText {
	book: string;
	passage: string;
	text: string;
}
type VerseFile = { bible: string } & Record<FeastVerse, FeastVerseText>;

const FILES = import.meta.glob<VerseFile>('./feast-verses/*.json', { import: 'default' });

/** The verse in `lang`'s Bible, or null (a locale with no file, a failed load). */
export async function feastVerse(lang: string, key: FeastVerse): Promise<FeastVerseText | null> {
	const load = FILES[`./feast-verses/${lang}.json`];
	if (!load) return null;
	try {
		return (await load())[key] ?? null;
	} catch {
		return null;
	}
}
