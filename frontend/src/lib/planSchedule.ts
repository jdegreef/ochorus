/**
 * A reading plan laid out on real dates: which day of the plan falls on which
 * date for a reader starting on a given day and reading on chosen weekdays.
 * Pure, so the schedule (and the calendar file built from it) is unit-tested
 * apart from the page.
 */
import { localToday } from './streak';

/** Which weekdays a reader reads on. */
export const READING_DAYS = ['daily', 'weekdays', 'monsat'] as const;
export type ReadingDays = (typeof READING_DAYS)[number];

/** Each rule's catalogue key, for the controls that choose one. */
export const READING_DAY_LABELS: Record<ReadingDays, string> = {
	daily: 'plans.everyDay',
	weekdays: 'plans.weekdays',
	monsat: 'plans.monSat'
};

/** Does `rule` read on this date? (getDay: 0 = Sunday … 6 = Saturday.) */
export const readsOn = (date: Date, rule: ReadingDays): boolean => {
	const wd = date.getDay();
	if (rule === 'weekdays') return wd >= 1 && wd <= 5;
	if (rule === 'monsat') return wd !== 0;
	return true;
};

/** The local date a `YYYY-MM-DD` string (localToday's format) names, or null. */
export const parseIsoDay = (s: string): Date | null => {
	const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
	if (!m) return null;
	const d = new Date(+m[1], +m[2] - 1, +m[3]);
	return localToday(d) === s ? d : null;
};

/**
 * Each item (a plan's days still to read, in order) on its date: the first on
 * the first reading day on or after `start`, each next on the following one.
 */
export function schedulePlan<T>(items: T[], start: Date, rule: ReadingDays): { item: T; date: Date }[] {
	const out: { item: T; date: Date }[] = [];
	const cur = new Date(start.getFullYear(), start.getMonth(), start.getDate());
	for (const item of items) {
		while (!readsOn(cur, rule)) cur.setDate(cur.getDate() + 1);
		out.push({ item, date: new Date(cur) });
		cur.setDate(cur.getDate() + 1);
	}
	return out;
}

/** The date a plan of `dayCount` readings ends on, from `start` on `rule`. */
export function planEndDate(dayCount: number, start: Date, rule: ReadingDays): Date {
	const days = schedulePlan(Array.from({ length: Math.max(1, dayCount) }), start, rule);
	return days[days.length - 1].date;
}

/**
 * Plans written for a pace other than every day: the church's New Testament
 * year is 260 chapters, five a week for 52 weeks, with the weekend to catch
 * up. The plan page (and its prerender) lays such a plan out at its own pace
 * until the reader chooses another.
 */
export const PLAN_DEFAULT_RULE: Readonly<Record<string, ReadingDays>> = {
	'new-testament-gospels-woven': 'weekdays'
};

/** How many readings a week each rule makes: the size of a "week" of the plan. */
export const READS_PER_WEEK: Readonly<Record<ReadingDays, number>> = { daily: 7, weekdays: 5, monsat: 6 };

/** The days a plan is read on: its group's, else the reader's choice, else
 *  the pace it was written for, else every day. */
export const planRule = (
	slug: string,
	chosen?: ReadingDays | null,
	group?: { rule: ReadingDays } | null
): ReadingDays => group?.rule ?? chosen ?? PLAN_DEFAULT_RULE[slug] ?? 'daily';

/**
 * A plan's readings on their dates, as the plan page and its calendar both
 * show them. In a group every day keeps the group's date, read or not, and
 * only the ones still ahead are listed. Otherwise the days still to read run
 * from today (a started plan) or from the start the reader chose, on `rule`.
 */
export function planDates<T extends { day: number }>(
	days: T[],
	o: {
		today: Date;
		started: boolean;
		done: ReadonlySet<number>;
		rule: ReadingDays;
		/** A chosen `YYYY-MM-DD` start for a plan not yet started; a past one gives way to today. */
		start?: string | null;
		group?: { start: string; rule: ReadingDays } | null;
	}
): { item: T; date: Date }[] {
	const todayIso = localToday(o.today);
	const groupStart = o.group ? parseIsoDay(o.group.start) : null;
	if (o.group && groupStart)
		return schedulePlan(days, groupStart, o.group.rule).filter((s) => localToday(s.date) >= todayIso);
	const chosen = !o.started && o.start && o.start >= todayIso ? parseIsoDay(o.start) : null;
	return schedulePlan(
		days.filter((d) => !o.done.has(d.day)),
		chosen ?? o.today,
		o.rule
	);
}

/** The date a plan of `dayCount` readings ends on, from `start` on `rule`. */
export function planEndDate(dayCount: number, start: Date, rule: ReadingDays): Date {
	const days = schedulePlan(Array.from({ length: Math.max(1, dayCount) }), start, rule);
	return days[days.length - 1].date;
}

/**
 * The first day of the week where the browser can't say (no Intl week info:
 * Firefox, older WebKit), for the site's own languages — what Intl gives
 * where it can (planSchedule.test checks they agree), so every engine starts
 * a reader's week on the same day. Anything else falls back to Monday.
 */
export const WEEK_START_FALLBACK: Readonly<Record<string, number>> = {
	en: 0,
	pt: 0,
	am: 0,
	hi: 0,
	ko: 0,
	ja: 0,
	ar: 6
};

/**
 * The locale's first day of the week (0 = Sunday … 6 = Saturday): Sunday for
 * en-US, Monday for most of the world. Intl's week info where the browser has
 * it, else WEEK_START_FALLBACK by language, else Monday.
 */
export function weekStart(lang: string): number {
	try {
		const loc = new Intl.Locale(lang) as Intl.Locale & {
			getWeekInfo?: () => { firstDay: number };
			weekInfo?: { firstDay: number };
		};
		const first = (loc.getWeekInfo?.() ?? loc.weekInfo)?.firstDay;
		if (first) return first % 7; // Intl counts Monday 1 … Sunday 7
		return WEEK_START_FALLBACK[loc.language] ?? 1;
	} catch {
		// An unknown tag: fall through.
	}
	return 1;
}

/** A day in a month grid, with its `YYYY-MM-DD` key computed once. */
export interface GridDay {
	date: Date;
	iso: string;
}

/**
 * The weeks of a month as rows of seven days, starting on `firstDay`, padded
 * with the neighbouring months' days so every row is whole.
 */
export function monthGrid(year: number, month: number, firstDay = 1): GridDay[][] {
	const first = new Date(year, month, 1);
	const lead = (first.getDay() - firstDay + 7) % 7;
	const cur = new Date(year, month, 1 - lead);
	const weeks: GridDay[][] = [];
	do {
		const week: GridDay[] = [];
		for (let i = 0; i < 7; i++) {
			week.push({ date: new Date(cur), iso: localToday(cur) });
			cur.setDate(cur.getDate() + 1);
		}
		weeks.push(week);
	} while (cur.getMonth() === month);
	return weeks;
}
