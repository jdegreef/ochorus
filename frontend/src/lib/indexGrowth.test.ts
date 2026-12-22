/**
 * The weekly cap on new indexable pages (Google recovery plan, 2026-12-19).
 *
 * The sitemap is the list of pages we ask Google to index. The December 2026
 * core update demoted the whole site after that list (and the pages Google
 * found by crawling) roughly doubled in a month, most of it machine-made or
 * duplicate. The plan: no bulk additions until `pauseUntil`, then at most
 * `perWeek` new indexable URLs a week, counted from `baselineDate`.
 *
 * Nothing else stops a batch PR from adding a thousand pages, because every
 * other check is happy with a bigger library. This one counts the URLs in the
 * BUILT sitemap (the CI build reads the live API, so it sees the library as
 * the deploy will) and fails when the count outgrows the budget in
 * frontend/index-budget.json. Raising the budget is a one-line, deliberate
 * diff with a reason in the PR, which is the point.
 *
 * Skipped when there is no build/, as the other built-output guards are.
 */
import { describe, expect, it } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import budget from '../../index-budget.json';

const BUILD =
	[resolve(process.cwd(), 'build'), resolve(process.cwd(), 'frontend/build')].find(existsSync) ??
	'';
const SITEMAP = BUILD ? join(BUILD, 'sitemap.xml') : '';

const locsIn = (xml: string): string[] =>
	[...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);

const DAY = 86_400_000;

/** How many indexable URLs the budget allows on `today`. */
function allowedUrls(b: typeof budget, today: Date): number {
	const start = Date.parse(`${b.baselineDate}T00:00:00Z`);
	const pauseEnd = Date.parse(`${b.pauseUntil}T00:00:00Z`);
	const growthFrom = Math.max(start, pauseEnd);
	const now = today.getTime();
	// Week 1 opens the day the pause ends, so the first 300 are allowed then.
	const weeks = now < growthFrom ? 0 : Math.floor((now - growthFrom) / (7 * DAY)) + 1;
	return b.baseline + b.pauseSlack + weeks * b.perWeek;
}

describe('index budget arithmetic', () => {
	it('allows only the slack during the pause', () => {
		expect(allowedUrls(budget, new Date('2026-12-25T12:00:00Z'))).toBe(
			budget.baseline + budget.pauseSlack
		);
	});
	it('adds one week of growth from the day the pause ends, and one more each week', () => {
		const end = new Date(`${budget.pauseUntil}T00:00:00Z`).getTime();
		expect(allowedUrls(budget, new Date(end))).toBe(
			budget.baseline + budget.pauseSlack + budget.perWeek
		);
		expect(allowedUrls(budget, new Date(end + 7 * DAY))).toBe(
			budget.baseline + budget.pauseSlack + 2 * budget.perWeek
		);
	});
});

describe.skipIf(!BUILD || !existsSync(SITEMAP))('index budget', () => {
	it('the built sitemap has not outgrown the weekly cap', () => {
		const root = readFileSync(SITEMAP, 'utf8');
		const children = root.includes('<sitemapindex') ? locsIn(root) : [];
		const urls = new Set(
			children.length
				? children.flatMap((u) => {
						const file = join(BUILD, new URL(u).pathname.replace(/^\/+/, ''));
						return existsSync(file) ? locsIn(readFileSync(file, 'utf8')) : [];
					})
				: locsIn(root)
		);
		const allowed = allowedUrls(budget, new Date());
		expect(
			urls.size,
			`The sitemap lists ${urls.size} URLs; the budget allows ${allowed} today ` +
				`(baseline ${budget.baseline} on ${budget.baselineDate}, pause until ${budget.pauseUntil}, ` +
				`then ${budget.perWeek}/week). Hold the new pages back (noindex, out of the sitemap) or ` +
				`raise index-budget.json on purpose, with a reason in the PR.`
		).toBeLessThanOrEqual(allowed);
	});
});
