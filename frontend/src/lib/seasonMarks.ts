/**
 * The Today card's marks of the season (seasonal ideas #1 and #16): the
 * Advent wreath, one more candle each Sunday, and the forty-day ring of Lent.
 * Pure date arithmetic on the reader's local day, like the rest of the
 * Church year ($lib/liturgical), so the boundaries are tested.
 */
import { localDayNumber } from './dailyArticles';
import { adventStart, liturgicalSeason, type Tradition } from './liturgical';
import { lentWindow } from './seasonCalendar';

/** The candles' names, in lighting order: four Sundays, then Christmas. The
 *  third is the rose candle of Gaudete Sunday. */
export const CANDLES = ['hope', 'peace', 'joy', 'love', 'christ'] as const;
export type Candle = (typeof CANDLES)[number];

/**
 * How many of the wreath's five candles burn on `date`: one on Advent Sunday,
 * one more each Sunday after, and the white Christ candle from Christmas Day
 * through the twelve days. 0 outside Advent and Christmastide, and outside
 * the Western calendar, whose custom the wreath is (an Orthodox reader is in
 * the Nativity Fast; $lib/liturgical).
 */
export function wreathCandles(date: Date, t: Tradition = 'western'): number {
	if (t !== 'western') return 0;
	const season = liturgicalSeason(date, t);
	if (season === 'christmas') return 5;
	if (season !== 'advent') return 0;
	const y = date.getFullYear();
	return Math.min(4, Math.floor((localDayNumber(date) - adventStart(y)) / 7) + 1);
}

/** The newest candle's name, for the card's line. */
export const candleOf = (lit: number): Candle | null => (lit > 0 ? CANDLES[lit - 1] : null);

/**
 * Which of Lent's forty days `date` is (1–40), counting as the door calendar
 * does (Ash Wednesday to Holy Saturday, the Sundays not counted: a Sunday
 * keeps the count of the Saturday before). Null outside Lent.
 */
export function lentDay(date: Date, t: Tradition = 'western'): number | null {
	const today = localDayNumber(date);
	const w = lentWindow(date.getFullYear(), t);
	if (today < w.days[0] || today > w.days[w.days.length - 1]) return null;
	return w.days.filter((d) => d <= today).length;
}
