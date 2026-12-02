import { describe, expect, it } from 'vitest';
import type { PlanDay } from './library-public';
import { groupPlanDays } from './planGroups';
import { PLAN_LEADS, leadKeys, planMovements } from './planMovements';

/** The plan's books and day counts, as plan_seed.NEW_TESTAMENT_GOSPELS_WOVEN lists them. */
const WOVEN: [string, number][] = [
	['gospel-of-matthew', 28],
	['acts-of-the-apostles', 28],
	['romans', 16],
	['1-corinthians', 16],
	['2-corinthians', 13],
	['gospel-of-mark', 16],
	['galatians', 6],
	['ephesians', 6],
	['philippians', 4],
	['colossians', 4],
	['gospel-of-luke', 24],
	['1-thessalonians', 5],
	['2-thessalonians', 3],
	['1-timothy', 6],
	['2-timothy', 4],
	['titus', 3],
	['philemon', 1],
	['gospel-of-john', 21],
	['hebrews', 13],
	['james', 5],
	['1-peter', 5],
	['2-peter', 3],
	['1-john', 5],
	['2-john', 1],
	['3-john', 1],
	['jude', 1],
	['revelation', 22]
];
const days: PlanDay[] = [];
for (const [book, n] of WOVEN)
	for (let i = 0; i < n; i++)
		days.push({
			day: days.length + 1,
			book_slug: book,
			chapter_order: i + 2,
			book_title: book,
			chapter_title: `${book} ${i + 1}`,
			word_count: 500
		});

describe('planMovements', () => {
	const slug = 'new-testament-gospels-woven';
	const groups = groupPlanDays(days);
	it('cuts the New Testament year into the four Gospels’ stretches', () => {
		const m = planMovements(slug, groups);
		expect(m.map((x) => [x.lead.bookSlug, x.first, x.last, x.groups.length])).toEqual([
			['gospel-of-matthew', 1, 101, 5],
			['gospel-of-mark', 102, 137, 5],
			['gospel-of-luke', 138, 183, 7],
			['gospel-of-john', 184, 260, 10]
		]);
		expect(leadKeys(m).size).toBe(PLAN_LEADS[slug].length);
	});
	it('has none for a plan that declares no leads, or does not open on one', () => {
		expect(planMovements('school-of-prayer', groups)).toEqual([]);
		expect(planMovements(slug, groups.slice(1))).toEqual([]);
	});
});
