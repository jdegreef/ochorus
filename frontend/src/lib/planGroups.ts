/**
 * The plan page's day list, given a shape: the days grouped by the book they
 * read, and each long group cut into weeks — so a 96-day plan reads as three
 * books of five weeks, not one flat column of 96 rows.
 *
 * Pure, so the grouping is unit-tested apart from the page.
 */
import type { PlanDay } from './library-public';

/** A run of consecutive days reading the same book. */
export interface PlanGroup {
	/** Stable across renders: the book and the day the run starts on. */
	key: string;
	/** Empty for a run that opens on article days, before any book. */
	bookSlug: string;
	bookTitle: string;
	days: PlanDay[];
	first: number;
	last: number;
}

/** A group's days, in sevens. */
const WEEK = 7;

/**
 * Consecutive runs by book. An article day reads between a book's chapters,
 * so it stays in the run it sits in; only articles before any book open a run
 * of their own. A book read again later opens a second run — the list follows
 * the plan's order, which is the order the reader meets them.
 */
export function groupPlanDays(days: PlanDay[]): PlanGroup[] {
	const groups: PlanGroup[] = [];
	for (const d of days) {
		const cur = groups.at(-1);
		const reading = d.article_slug ? '' : d.book_slug;
		if (!cur || (reading && cur.bookSlug && reading !== cur.bookSlug)) {
			groups.push({
				key: `${reading || 'articles'}-${d.day}`,
				bookSlug: reading,
				bookTitle: reading ? d.book_title : '',
				days: [d],
				first: d.day,
				last: d.day
			});
			continue;
		}
		// A run that opened on articles takes the first book it meets.
		if (!cur.bookSlug && reading) {
			cur.bookSlug = reading;
			cur.bookTitle = d.book_title;
		}
		cur.days.push(d);
		cur.last = d.day;
	}
	return groups;
}

/** A week of the day list: its days and the number it is called by. */
export interface PlanWeek {
	number: number;
	days: PlanDay[];
}

/**
 * A group's days cut into weeks. Read every day, a week is seven of the
 * group's own days, counted from the group's first ("Week 2" of Romans).
 * Read on fewer days (`perWeek` 5 or 6), a week is a week of the PLAN — days
 * 1–5, 6–10 … whichever book they fall in — and keeps the plan's number, so
 * "we're on week 12" means the same on the page as on a printed schedule.
 */
export function weeksOf(days: PlanDay[], perWeek = WEEK): PlanWeek[] {
	const weeks: PlanWeek[] = [];
	if (perWeek >= WEEK) {
		for (let i = 0; i < days.length; i += WEEK) weeks.push({ number: i / WEEK + 1, days: days.slice(i, i + WEEK) });
		return weeks;
	}
	for (const d of days) {
		const number = Math.floor((d.day - 1) / perWeek) + 1;
		const cur = weeks.at(-1);
		if (cur?.number === number) cur.days.push(d);
		else weeks.push({ number, days: [d] });
	}
	return weeks;
}
