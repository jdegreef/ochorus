import { localDayNumber } from './dailyArticles';
import { liturgicalSeason, paschaDay, type Tradition } from './liturgical';

/**
 * The small gold devices the site wears through the church year: the mark
 * that closes a chapter (in place of its lozenge), and the rare mark over the
 * header's logo. Both are ornament, never information (STYLE_GUIDE §1), so
 * they are decided on mount and hidden from assistive tech by their callers.
 */
export type SeasonDevice = 'advent' | 'star' | 'cross' | 'lily' | 'flame';

/** The chapter-end device for `date`: null in Ordinary Time, where the
 *  plain lozenge stays. */
export function chapterEndDevice(date: Date, t: Tradition = 'western'): SeasonDevice | null {
	switch (liturgicalSeason(date, t)) {
		case 'advent':
			return 'advent';
		case 'christmas':
		case 'epiphany':
			return 'star';
		case 'lent':
		case 'holyWeek':
			return 'cross';
		case 'easter':
			return 'lily';
		case 'pentecost':
			return 'flame';
		default:
			return null;
	}
}

/** The logo's mark for `date`: a star through Christmastide to Epiphany, a
 *  lily in Easter week. Pentecost's flames are their own component
 *  (PentecostFlames); every other day the logo is bare, so the marks stay
 *  rare enough to be noticed. */
export function logoDevice(date: Date, t: Tradition = 'western'): 'star' | 'lily' | null {
	const season = liturgicalSeason(date, t);
	if (season === 'christmas' || season === 'epiphany') return 'star';
	const easter = paschaDay(date.getFullYear(), t);
	const today = localDayNumber(date);
	if (today >= easter && today < easter + 7) return 'lily';
	return null;
}
