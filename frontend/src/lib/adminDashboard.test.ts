import { describe, expect, it } from 'vitest';
import {
	jobTiles,
	levelProgress,
	pulseTiles,
	shortDate,
	todoItems,
	weekLabel
} from './adminDashboard';
import type { AdminAttentionSignals, JobBoardRow, JobsBoard } from './library-admin';

const series = (d7: number, d7_prev: number, weekly = [1, 2]) => ({
	d7,
	d7_prev,
	d30: d7 * 4,
	d30_prev: d7_prev * 4,
	weekly
});
const pulse = {
	readers: series(120, 100),
	signups: series(5, 0),
	reading_seconds: series(7200, 3600),
	zero_searches: series(40, 30),
	weeks: ['2026-11-16', '2026-11-23']
};

describe('pulseTiles', () => {
	const tiles = pulseTiles(pulse);

	it('shows the last 7 days against the 7 before', () => {
		expect(tiles[0]).toMatchObject({ label: 'Readers · 7d', value: '120', sub: '480 in 30 days' });
		expect(tiles[0].trend).toEqual({ dir: 'up', text: '+20%' });
		expect(tiles[1].trend).toEqual({ dir: 'up', text: 'new' });
	});

	it('formats reading time as a duration', () => {
		expect(tiles[2].value).toBe('2h');
	});

	it('reads more failed searches as bad, fewer as good', () => {
		expect(tiles[3].trend?.bad).toBe(true);
		const fewer = pulseTiles({ ...pulse, zero_searches: series(10, 30) });
		expect(fewer[3].trend?.bad).toBe(false);
	});

	it('labels each point by its week', () => {
		expect(tiles[0].labels).toEqual([weekLabel('2026-11-16'), weekLabel('2026-11-23')]);
		expect(weekLabel('2026-11-23')).toBe('week of Nov 23');
	});
});

describe('levelProgress', () => {
	it('rounds the share and survives an empty target', () => {
		expect(levelProgress({ done: 89, total: 255 })).toEqual({ pct: 35, text: '89 / 255' });
		expect(levelProgress({ done: 0, total: 0 }).pct).toBe(0);
	});
});

describe('shortDate', () => {
	it('formats a date or a moment as "Mon D"', () => {
		expect(shortDate('2026-11-23')).toBe('Nov 23');
		expect(shortDate('2026-11-23T15:00:00')).toBe('Nov 23');
	});
});

const signals = (extra: Partial<AdminAttentionSignals> = {}): AdminAttentionSignals => ({
	unpublished_books: 0,
	unpublished_sermons: 0,
	authors_without_bio: 0,
	empty_chapters: 0,
	empty_books: 0,
	languages_missing_books: [],
	searches: { total_30d: 0, zero_30d: 0, zero_rate: 0 },
	scope: null,
	queues: [],
	...extra
});
const job = (extra: Partial<JobBoardRow>): JobBoardRow => ({
	kind: 'translation',
	type: 'book',
	slug: 'humility',
	language: 'sw',
	title: 'Humility',
	number: 1,
	url: 'u',
	status: 'queued',
	pr_url: null,
	created_at: '2026-12-01T00:00:00Z',
	updated_at: '2026-12-01T00:00:00Z',
	...extra
});
const board = (jobs: JobBoardRow[]): JobsBoard => ({ configured: true, github: 'ok', jobs });

describe('todoItems', () => {
	it('is empty when nothing waits', () => {
		expect(todoItems(signals())).toEqual([]);
	});

	it('lists each signal once, what readers hit first', () => {
		const items = todoItems(
			signals({
				empty_books: 1,
				unpublished_books: 9,
				backlog: {
					unpublished_books: { count: 9, oldest_at: 'x', oldest_days: 5, tone: 'fresh' },
					unpublished_sermons: { count: 0, oldest_at: null, oldest_days: 0, tone: 'fresh' },
					authors_without_bio: { count: 0, oldest_at: null, oldest_days: 0, tone: 'fresh' }
				},
				searches: { total_30d: 100, zero_30d: 26, zero_rate: 0.26 },
				languages_missing_books: [{ code: 'fr', name: 'French', sermons: 1 }],
				queues: [
					{
						key: 'feedback',
						label: 'Feedback waiting for triage',
						href: '/crm/feedback',
						count: 1,
						oldest_at: 'x',
						oldest_days: 38,
						tone: 'stale'
					}
				]
			}),
			board([job({ status: 'stalled', updated_at: '2026-12-25T00:00:00Z' }), job({})]),
			Date.parse('2026-12-27T01:00:00Z')
		);
		expect(items.map((i) => i.key)).toEqual([
			'empty_books',
			'feedback',
			'stalled',
			'unpublished_books',
			'searches',
			'missing:fr'
		]);
		expect(items[1]).toMatchObject({
			label: 'message from a reader',
			detail: 'oldest 38 days',
			late: true
		});
		expect(items[2]).toMatchObject({ count: 1, label: 'job stalled', detail: 'oldest 2 days' });
		expect(items[3]).toMatchObject({ label: 'unpublished books', detail: 'oldest 5 days' });
		expect(items[5]).toMatchObject({ count: null, detail: '1 sermon so far' });
	});

	it('still lists the backlog from an API that sends no ages', () => {
		expect(todoItems(signals({ authors_without_bio: 2 }))[0]).toMatchObject({
			count: 2,
			label: 'authors without a bio',
			detail: ''
		});
	});
});

describe('jobTiles', () => {
	it('counts claimed, in review and queued jobs', () => {
		const tiles = jobTiles(
			board([job({}), job({ status: 'in_progress', pr_url: 'p' }), job({ status: 'stalled' })])
		);
		expect(tiles.map((t) => t.value)).toEqual([1, 1, 1]);
	});
});
