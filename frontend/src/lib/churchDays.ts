import { localDayNumber } from './dailyArticles';
import { dayNumber, paschaDay, type Tradition } from './liturgical';

/**
 * The church's days of the year that the home dashboard's "On this day" line
 * marks beside the writers' birthday candles (OnThisDay): days in church
 * history that a writer of the library made, All Saints, Reformation Day,
 * each country's Thanksgiving in the language that keeps it, the Ethiopian
 * feasts for readers on the Ethiopian calendar, and the smaller feasts of
 * the year (Ascension, Trinity Sunday, the Transfiguration).
 *
 * Only well-attested days, as with the birthdays ($lib/authorDays). Each is a
 * message key (`churchDay.<key>`) and, where it has one, a page to go to.
 */
export type ChurchDayKey =
	| 'reformation'
	| 'aldersgate'
	| 'careySails'
	| 'spurgeonConverted'
	| 'taylorSails'
	| 'allSaints'
	| 'thanksgivingUs'
	| 'thanksgivingCa'
	| 'thanksgivingKr'
	| 'enkutatash'
	| 'meskel'
	| 'ascension'
	| 'trinity'
	| 'transfiguration';

export interface ChurchDay {
	key: ChurchDayKey;
	/** The year a day in church history happened, for its line. */
	year?: number;
	/** Unlocalized path: an author's page, or the writers' wall. */
	href?: string;
}

/** Days in church history, by month and day, each its writer's. */
const HISTORY: readonly {
	key: ChurchDayKey;
	m: number;
	d: number;
	year: number;
	author: string;
}[] = [
	{ key: 'spurgeonConverted', m: 1, d: 6, year: 1850, author: 'charles-h-spurgeon' },
	{ key: 'aldersgate', m: 5, d: 24, year: 1738, author: 'john-wesley' },
	{ key: 'careySails', m: 6, d: 13, year: 1793, author: 'william-carey' },
	{ key: 'taylorSails', m: 9, d: 19, year: 1853, author: 'hudson-taylor' },
	{ key: 'reformation', m: 10, d: 31, year: 1517, author: 'martin-luther' }
];

const isLeap = (y: number) => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;

/** The `n`th `weekday` (0 = Sunday) of month `m` (0-based) in `y`, as a day number. */
function nthWeekday(y: number, m: number, weekday: number, n: number): number {
	const first = dayNumber(y, m, 1);
	const offset = (weekday - new Date(first * 86_400_000).getUTCDay() + 7) % 7;
	return first + offset + (n - 1) * 7;
}

/** The church's days on `date`, for a reader of `lang` keeping `t`. */
export function churchDaysOn(date: Date, t: Tradition, lang: string): ChurchDay[] {
	const y = date.getFullYear();
	const m = date.getMonth();
	const d = date.getDate();
	const today = localDayNumber(date);
	const pascha = paschaDay(y, t);
	const days: ChurchDay[] = [];

	for (const h of HISTORY)
		if (h.m === m + 1 && h.d === d)
			days.push({ key: h.key, year: h.year, href: `/authors/${h.author}` });
	if (m === 10 && d === 1) days.push({ key: 'allSaints', href: '/authors' });

	// Thanksgiving in the language whose readers keep it: the fourth Thursday
	// of November (US) and second Monday of October (Canada) in English, and
	// the Korean church's Thanksgiving Sunday, the third Sunday of November.
	if (lang === 'en' && today === nthWeekday(y, 10, 4, 4)) days.push({ key: 'thanksgivingUs' });
	if (lang === 'en' && today === nthWeekday(y, 9, 1, 2)) days.push({ key: 'thanksgivingCa' });
	if (lang === 'ko' && today === nthWeekday(y, 10, 0, 3)) days.push({ key: 'thanksgivingKr' });

	if (t === 'ethiopian') {
		// The Ethiopian year begins a day later before a Gregorian leap year.
		const late = isLeap(y + 1) ? 1 : 0;
		if (m === 8 && d === 11 + late) days.push({ key: 'enkutatash' });
		if (m === 8 && d === 27 + late) days.push({ key: 'meskel' });
	}

	if (today === pascha + 39) days.push({ key: 'ascension' });
	// Trinity Sunday is the West's; in the East, Pentecost itself is Trinity Day.
	if (t === 'western' && today === pascha + 56) days.push({ key: 'trinity' });
	// The Transfiguration: 6 August, or 19 August on the Julian and Ethiopian calendars.
	const julian = t === 'orthodox' || t === 'ethiopian';
	if (m === 7 && d === (julian ? 19 : 6)) days.push({ key: 'transfiguration' });
	return days;
}
