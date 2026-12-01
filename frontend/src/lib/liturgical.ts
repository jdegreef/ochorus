/**
 * The season of the Church year a date falls in — the Western calendar
 * (Gregorian Easter), as most of the library's own authors kept it. Shown as a
 * quiet line under the home hero's date: the dashboard is visited daily, and
 * the year it is set in is the Church's as much as the civil one.
 *
 * Pure date arithmetic on the reader's local calendar day; no data, no clock
 * beyond the Date passed in, so the boundaries are tested rather than trusted.
 */
import { localDayNumber } from './dailyArticles';

export type Season = 'advent' | 'christmas' | 'epiphany' | 'lent' | 'holyWeek' | 'easter' | 'pentecost' | 'ordinary';

/** The liturgical colour each season is vested in — the hero's dot wears it. */
export type SeasonColour = 'violet' | 'white' | 'red' | 'green';

export const SEASON_COLOUR: Record<Season, SeasonColour> = {
	advent: 'violet',
	christmas: 'white',
	epiphany: 'white',
	lent: 'violet',
	holyWeek: 'red',
	easter: 'white',
	pentecost: 'red',
	ordinary: 'green'
};

/** A calendar day as a whole number, so a season boundary is a comparison. */
export const dayNumber = (y: number, m: number, d: number) => Date.UTC(y, m, d) / 86_400_000;

/** Easter Sunday of `year` (Gregorian; the anonymous "Meeus/Jones/Butcher"
 *  computus), as a day number. */
export function easterDay(year: number): number {
	const a = year % 19;
	const b = Math.floor(year / 100);
	const c = year % 100;
	const d = Math.floor(b / 4);
	const e = b % 4;
	const f = Math.floor((b + 8) / 25);
	const g = Math.floor((b - f + 1) / 3);
	const h = (19 * a + b - d - g + 15) % 30;
	const i = Math.floor(c / 4);
	const k = c % 4;
	const l = (32 + 2 * e + 2 * i - h - k) % 7;
	const m = Math.floor((a + 11 * h + 22 * l) / 451);
	const month = Math.floor((h + l - 7 * m + 114) / 31) - 1;
	const day = ((h + l - 7 * m + 114) % 31) + 1;
	return dayNumber(year, month, day);
}

/** The first Sunday of Advent: four Sundays before Christmas, i.e. the Sunday
 *  falling between November 27 and December 3. */
export function adventStart(year: number): number {
	const christmasEve = dayNumber(year, 11, 24);
	const weekday = new Date(christmasEve * 86_400_000).getUTCDay();
	return christmasEve - weekday - 21;
}

/**
 * The calendar a reader's church keeps. The library's own authors mostly kept
 * the Western one, but readers of four of its languages mostly do not, and in
 * some years their Easter is five weeks after the West's (2027: 28 March and
 * 2 May).
 *
 * - `western`: Gregorian Easter, Christmas on 25 December.
 * - `orthodox`: the Julian calendar (Russian Orthodox): Christmas on 7 January,
 *   Theophany on 19 January, the forty-day Nativity Fast from 28 November,
 *   Great Lent from Clean Monday, Easter by the Julian Paschalion.
 * - `ukrainian`: the Revised Julian fixed feasts the Orthodox Church of Ukraine
 *   and the Greek Catholics moved to in 2023 (Christmas on 25 December, the
 *   Nativity Fast from 15 November), with the Orthodox Easter.
 * - `ethiopian`: the Ethiopian Orthodox Tewahedo year: the Fast of the
 *   Prophets from 25 November, Genna on 7 January, Timkat on 19 January (20th
 *   in a Gregorian leap year), the fifty-five days of Abiy Tsom, Fasika on the
 *   Orthodox Easter.
 */
export type Tradition = 'western' | 'orthodox' | 'ukrainian' | 'ethiopian';

export const TRADITIONS: readonly Tradition[] = ['western', 'orthodox', 'ukrainian', 'ethiopian'];

/** The calendar each language's readers mostly keep, where it isn't the
 *  Western one. Arabic stays Western by default: its readers are split (the
 *  Copts keep 7 January, most Levant churches 25 December), so Settings asks. */
const LANGUAGE_TRADITION: Readonly<Record<string, Tradition>> = {
	ru: 'orthodox',
	uk: 'ukrainian',
	am: 'ethiopian'
};

export const defaultTradition = (lang: string): Tradition => LANGUAGE_TRADITION[lang] ?? 'western';

/** Orthodox Easter Sunday of `year` (the Julian Paschalion, Meeus's Julian
 *  algorithm), moved onto the Gregorian calendar, as a day number. */
export function orthodoxEasterDay(year: number): number {
	const a = year % 4;
	const b = year % 7;
	const c = year % 19;
	const d = (19 * c + 15) % 30;
	const e = (2 * a + 4 * b - d + 34) % 7;
	const month = Math.floor((d + e + 114) / 31) - 1;
	const day = ((d + e + 114) % 31) + 1;
	// Julian → Gregorian: 13 days from 1900 to 2099, a day more each century
	// not divisible by 400.
	const drift = Math.floor(year / 100) - Math.floor(year / 400) - 2;
	return dayNumber(year, month, day) + drift;
}

/** Easter Sunday of `year` as `t` keeps it. */
export const paschaDay = (year: number, t: Tradition = 'western'): number =>
	t === 'western' ? easterDay(year) : orthodoxEasterDay(year);

/** Whether `t` keeps Christmas in January (the Julian 25 December). */
export const januaryChristmas = (t: Tradition) => t === 'orthodox' || t === 'ethiopian';

/** Christmas Day of civil `year` as `t` keeps it: 25 December, or for the
 *  Julian traditions the 7 January that opens `year`. */
export const christmasDay = (year: number, t: Tradition = 'western'): number =>
	januaryChristmas(t) ? dayNumber(year, 0, 7) : dayNumber(year, 11, 25);

/** Epiphany / Theophany / Timkat in civil `year`. */
export function epiphanyDay(year: number, t: Tradition = 'western'): number {
	if (!januaryChristmas(t)) return dayNumber(year, 0, 6);
	const leap = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
	return dayNumber(year, 0, t === 'ethiopian' && leap ? 20 : 19);
}

/** The first day of the fast before Christmas (Advent, the Nativity Fast, the
 *  Fast of the Prophets) that ends in December or January after `year`'s
 *  autumn. */
export function fastStart(year: number, t: Tradition = 'western'): number {
	if (t === 'western') return adventStart(year);
	if (t === 'ukrainian') return dayNumber(year, 10, 15);
	return dayNumber(year, 10, t === 'ethiopian' ? 25 : 28);
}

/** How many days before Easter Lent begins: Ash Wednesday (46), Clean Monday
 *  (48), or the Monday that opens Ethiopia's fifty-five days. */
const LENT_DAYS: Readonly<Record<Tradition, number>> = { western: 46, orthodox: 48, ukrainian: 48, ethiopian: 55 };

export function lentStart(year: number, t: Tradition = 'western'): number {
	return paschaDay(year, t) - LENT_DAYS[t];
}

export function liturgicalSeason(date: Date, t: Tradition = 'western'): Season {
	const y = date.getFullYear();
	const today = localDayNumber(date);
	const easter = paschaDay(y, t);

	if (januaryChristmas(t)) {
		const christmas = christmasDay(y, t);
		const epiphany = epiphanyDay(y, t);
		if (today >= fastStart(y, t) || today < christmas) return 'advent';
		if (today < epiphany) return 'christmas';
		if (today === epiphany) return 'epiphany';
	} else {
		if (today >= fastStart(y, t) && today <= dayNumber(y, 11, 24)) return 'advent';
		if (today >= dayNumber(y, 11, 25) || today <= dayNumber(y, 0, 5)) return 'christmas';
		if (today === dayNumber(y, 0, 6)) return 'epiphany';
	}
	if (today >= lentStart(y, t) && today < easter - 7) return 'lent';
	if (today >= easter - 7 && today < easter) return 'holyWeek';
	if (today >= easter && today < easter + 49) return 'easter';
	if (today === easter + 49) return 'pentecost';
	return 'ordinary';
}

/** The message key that names `season` in `t`: the fast before Christmas is
 *  Advent only in the West. */
export function seasonLabelKey(season: Season, t: Tradition = 'western'): string {
	if (season === 'advent' && t !== 'western') return 'liturgical.nativityFast';
	return `liturgical.${season}`;
}

/** The three great feasts the site marks in its own chrome, each on its day. */
export type Feast = 'christmas' | 'easter' | 'pentecost';

/**
 * Today's great feast, if it is one: Christmas Day, Easter Sunday or Whit
 * Sunday (Easter + 49), each as `t` keeps it — the single DAY, not the season
 * around it, so the touches it draws (a star over the home hero, sunrise
 * light, flames on the logo) stay rare enough to be noticed. Null on every
 * other day.
 */
export function feastDay(date: Date, t: Tradition = 'western'): Feast | null {
	const y = date.getFullYear();
	const today = localDayNumber(date);
	const easter = paschaDay(y, t);
	if (today === christmasDay(y, t)) return 'christmas';
	if (today === easter) return 'easter';
	if (today === easter + 49) return 'pentecost';
	return null;
}
