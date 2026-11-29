import { liturgicalSeason, type Season, type Tradition } from './liturgical';

/**
 * "For this season" on the empty search page: two searches the church year
 * puts first (Advent and the coming of Christ in December, the cross and
 * Good Friday in Holy Week), as one message per season holding the
 * language's own words, `|`-separated. Ordinary Time offers none.
 */
const KEY: Partial<Record<Season, string>> = {
	advent: 'search.seasonAdvent',
	christmas: 'search.seasonChristmas',
	epiphany: 'search.seasonEpiphany',
	lent: 'search.seasonLent',
	holyWeek: 'search.seasonHolyWeek',
	easter: 'search.seasonEaster',
	pentecost: 'search.seasonPentecost'
};

/** The message key of the season's searches on `date`, or null. */
export const seasonSearchKey = (date: Date, t: Tradition = 'western'): string | null =>
	KEY[liturgicalSeason(date, t)] ?? null;

/** A season's searches, from its message. */
export const seasonTerms = (message: string): string[] =>
	message
		.split('|')
		.map((s) => s.trim())
		.filter(Boolean);
