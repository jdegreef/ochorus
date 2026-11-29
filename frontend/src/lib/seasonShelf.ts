/**
 * "For this season" (seasonal idea #4): a row of books chosen for the season
 * of the Church year, on the home page. Hand-picked lists of works, kept only
 * where the reader's language has them, so every language gets a row of its
 * own books and none is shown an English stand-in (CLAUDE.md: no fallback).
 *
 * The rows are cut at build time with the rest of the home snapshot
 * ($lib/homeShelves); which one shows is decided in the browser, on the
 * reader's own date and church calendar.
 */
import { localDayNumber } from './dailyArticles';
import { liturgicalSeason, paschaDay, type Season, type Tradition } from './liturgical';
import type { BookSummary, CoverBook } from './library-public';
import { toCoverBook } from './library-public';

export type ShelfSeason = 'advent' | 'christmas' | 'lent' | 'easter' | 'pentecost';

/** Each season's books, best first. Widely translated works are on every
 *  list, so a smaller language still fills its row. */
export const SEASON_BOOKS: Readonly<Record<ShelfSeason, readonly string[]>> = {
	advent: [
		'waiting-on-god',
		'on-the-incarnation',
		'the-everlasting-man',
		'hurlbuts-life-of-christ',
		'the-god-of-all-comfort',
		'tell-me-the-story-4',
		'the-glory-of-christ',
		'purity-of-heart'
	],
	christmas: [
		'on-the-incarnation',
		'hurlbuts-life-of-christ',
		'the-everlasting-man',
		'tell-me-the-story-4',
		'the-glory-of-christ',
		'on-loving-god',
		'the-way-to-god',
		'the-imitation-of-christ'
	],
	lent: [
		'mortification-of-sin',
		'humility-2',
		'the-imitation-of-christ',
		'the-death-of-death-in-the-death-of-christ',
		'grace-abounding',
		'the-bruised-reed',
		'purity-of-heart',
		'confessions'
	],
	easter: [
		'the-glory-of-christ',
		'on-the-incarnation',
		'the-normal-christian-life',
		'pilgrims-progress',
		'abide-in-christ',
		'the-christians-secret-of-a-happy-life-4',
		'ever-increasing-faith',
		'days-of-heaven-upon-earth'
	],
	pentecost: [
		'power-from-on-high-new-testament',
		'the-person-and-work-of-the-holy-spirit',
		'on-the-holy-spirit',
		'spurgeon-on-the-holy-spirit',
		'the-pursuit-of-god',
		'prevailing-prayer',
		'power-through-prayer',
		'baptism-with-the-holy-spirit'
	]
};

/** A row needs this many books in the language, or it isn't shown. */
export const MIN_SEASON_BOOKS = 3;
const MAX_SEASON_BOOKS = 6;

/** Each season's row for one language: the listed books it has, in order. */
export function seasonShelves(
	books: readonly BookSummary[]
): Partial<Record<ShelfSeason, CoverBook[]>> {
	const bySlug = new Map(books.map((b) => [b.slug, b]));
	const out: Partial<Record<ShelfSeason, CoverBook[]>> = {};
	for (const [season, slugs] of Object.entries(SEASON_BOOKS) as [
		ShelfSeason,
		readonly string[]
	][]) {
		const row = slugs.flatMap((s) => bySlug.get(s) ?? []).slice(0, MAX_SEASON_BOOKS);
		if (row.length >= MIN_SEASON_BOOKS) out[season] = row.map(toCoverBook);
	}
	return out;
}

const SHELF_OF: Readonly<Record<Season, ShelfSeason | null>> = {
	advent: 'advent',
	christmas: 'christmas',
	epiphany: 'christmas',
	lent: 'lent',
	holyWeek: 'lent',
	easter: 'easter',
	pentecost: 'pentecost',
	ordinary: null
};

/**
 * The row for `date`: the season's, with the Spirit's from Ascension Day
 * (Easter + 39) to Trinity Sunday (Easter + 56), so Pentecost's row has more
 * than its one day. None in Ordinary Time.
 */
export function shelfSeasonOn(date: Date, t: Tradition = 'western'): ShelfSeason | null {
	const today = localDayNumber(date);
	const pascha = paschaDay(date.getFullYear(), t);
	if (today >= pascha + 39 && today <= pascha + 56) return 'pentecost';
	return SHELF_OF[liturgicalSeason(date, t)];
}

/** The row's title key; outside the West the fast before Christmas is the
 *  Nativity Fast. */
export const seasonShelfTitleKey = (s: ShelfSeason, t: Tradition = 'western') =>
	s === 'advent' && t !== 'western' ? 'seasonShelf.nativityFast' : `seasonShelf.${s}`;
