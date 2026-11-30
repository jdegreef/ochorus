import { expect, test } from '@playwright/test';

/**
 * What an anonymous home page view asks the API for, with the clock in Advent.
 *
 * On 2026-11-30 the site was slow because Advent switched on the Today card's
 * calendar, which fetched the whole sermon list and four book records from the
 * API on every view, and a Bible book's record for one reading time. None of
 * that showed until the season came. The card and the calendar now read the
 * build's snapshot (routes/today-data), so this pins the season's view to the
 * date-keyed reads the snapshot cannot hold: the daily shelf and the verse.
 * Lent and Easter go through the same code; add a date here when a new season
 * gets its own fetches.
 */
const SEASON_DAYS = [
	['Advent', '2026-12-06T10:00:00'],
	['Ordinary Time', '2026-07-08T10:00:00']
] as const;

/** The most GETs to the API one anonymous home page view may make. */
const API_GET_BUDGET = 6;

for (const [season, iso] of SEASON_DAYS) {
	test(`home page in ${season} stays within its API budget`, async ({ page }) => {
		await page.clock.setFixedTime(new Date(iso));
		const gets: string[] = [];
		page.on('request', (r) => {
			if (r.method() === 'GET' && new URL(r.url()).pathname.startsWith('/api/')) gets.push(r.url());
		});
		await page.goto('/');
		await page.waitForLoadState('networkidle');

		const paths = gets.map((u) => new URL(u).pathname);
		// Book records and the sermon list come from the snapshot now.
		expect(paths.filter((p) => /^\/api\/library\/books\/[^/]+\/$/.test(p)), gets.join('\n')).toEqual([]);
		expect(paths.filter((p) => p === '/api/library/sermons/'), gets.join('\n')).toEqual([]);
		expect(gets.length, gets.join('\n')).toBeLessThanOrEqual(API_GET_BUDGET);
	});
}
