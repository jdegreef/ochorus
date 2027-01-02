/**
 * The dashboard's trend tiles, shaped from `GET /api/admin/trends/`, its to-do
 * list and its job counts. Pure (no
 * Svelte, no fetch) so the labels, formats and which direction reads as bad
 * are unit-tested (`adminDashboard.test.ts`). Admin copy is English-only.
 */
import {
	formatDuration,
	periodTrend,
	type AdminAttentionSignals,
	type AdminTrends,
	type JobBoardStatus,
	type JobsBoard,
	type Trend
} from './library-admin';

export interface PulseTile {
	label: string;
	value: string;
	sub: string;
	trend: Trend;
	values: number[];
	labels: string[];
	format: (n: number) => string;
	href: string;
}

const nf = new Intl.NumberFormat('en');
export const num = (n: number) => nf.format(n);

/** "Nov 23" for a date (`2026-11-23`) or a moment. */
export const shortDate = (iso: string): string =>
	new Date(iso.length === 10 ? iso + 'T00:00:00' : iso).toLocaleDateString('en', {
		month: 'short',
		day: 'numeric'
	});

/** "week of Nov 23" — what each sparkline point is, for screen readers. */
export const weekLabel = (iso: string): string => `week of ${shortDate(iso)}`;

/** A rise where a rise is bad (searches that found nothing) reads red. */
const inverted = (t: Trend): Trend => (t && t.dir !== 'flat' ? { ...t, bad: t.dir === 'up' } : t);

export function pulseTiles(p: AdminTrends['pulse']): PulseTile[] {
	const labels = p.weeks.map(weekLabel);
	const tile = (
		label: string,
		s: AdminTrends['pulse']['readers'],
		format: (n: number) => string,
		href: string,
		lowerIsBetter = false
	): PulseTile => {
		const t = periodTrend(s.d7, s.d7_prev);
		return {
			label,
			value: format(s.d7),
			sub: `${format(s.d30)} in 30 days`,
			trend: lowerIsBetter ? inverted(t) : t,
			values: s.weekly,
			labels,
			format,
			href
		};
	};
	return [
		tile('Readers · 7d', p.readers, num, '/crm/engagement'),
		tile('New accounts · 7d', p.signups, num, '/crm/users'),
		tile('Reading time · 7d', p.reading_seconds, (n) => formatDuration(n), '/crm/engagement'),
		tile('Searches with no result · 7d', p.zero_searches, num, '/crm/search', true)
	];
}

/** "89 / 255" and the share as a whole percent, for a Level 1 bar. */
export function levelProgress(l: { done: number; total: number }): { pct: number; text: string } {
	const pct = l.total ? Math.round((l.done / l.total) * 100) : 0;
	return { pct, text: `${num(l.done)} / ${num(l.total)}` };
}

/** One line of "What needs you": every signal appears here once, and only here. */
export interface TodoItem {
	key: string;
	tone: 'critical' | 'waiting' | 'demand';
	/** Null where the label says it all (a live language with no books). */
	count: number | null;
	label: string;
	/** How long it has waited, or what it means. */
	detail: string;
	/** The detail reads as a warning: the oldest item is two weeks old or more. */
	late: boolean;
	action: string;
	href: string;
}

const plural = (n: number, one: string, many = `${one}s`) => (n === 1 ? one : many);

/** "oldest 12 days" — from a queue's own clock. */
const waited = (days: number): string =>
	days < 1 ? 'oldest from today' : `oldest ${num(days)} ${plural(days, 'day')}`;

/** When a stalled job's claim last moved, in whole days before `now`. */
const daysSince = (iso: string, now: number) =>
	Math.max(0, Math.floor((now - Date.parse(iso)) / 86_400_000));

/**
 * What needs someone, most urgent for readers first: broken pages, then the
 * people and jobs waiting, then the backlog, then what readers asked for.
 */
export function todoItems(
	att: AdminAttentionSignals,
	board: JobsBoard | null = null,
	now = Date.now()
): TodoItem[] {
	const out: TodoItem[] = [];
	const add = (item: Omit<TodoItem, 'late'> & { late?: boolean }) =>
		out.push({ late: false, ...item });

	if (att.empty_chapters)
		add({
			key: 'empty_chapters',
			tone: 'critical',
			count: att.empty_chapters,
			label: plural(att.empty_chapters, 'empty chapter'),
			detail: 'no text for a reader to open',
			action: 'Fix',
			href: '/content/audit'
		});
	if (att.empty_books)
		add({
			key: 'empty_books',
			tone: 'critical',
			count: att.empty_books,
			label: `${plural(att.empty_books, 'book')} with no chapters`,
			detail: 'published, but opens to nothing',
			action: 'Fix',
			href: '/content/audit'
		});

	const QUEUES = {
		feedback: { one: 'message from a reader', many: 'messages from readers', action: 'Open inbox' },
		paused: { one: 'email paused mid-send', many: 'emails paused mid-send', action: 'Resume' },
		scheduled: {
			one: 'email going out within a day',
			many: 'emails going out within a day',
			action: 'Check'
		}
	};
	for (const q of att.queues) {
		const words = QUEUES[q.key];
		add({
			key: q.key,
			tone: 'waiting',
			count: q.count,
			label: words ? plural(q.count, words.one, words.many) : q.label.toLowerCase(),
			detail: q.oldest_at ? waited(q.oldest_days) : q.tone === 'stale' ? 'needs a look' : '',
			late: q.tone === 'stale',
			action: words?.action ?? 'Open',
			href: q.href
		});
	}

	const stalled = (board?.jobs ?? []).filter((j) => j.status === 'stalled');
	if (stalled.length) {
		const days = Math.max(...stalled.map((j) => daysSince(j.updated_at || j.created_at, now)));
		add({
			key: 'stalled',
			tone: 'waiting',
			count: stalled.length,
			label: `${plural(stalled.length, 'job')} stalled`,
			detail: Number.isFinite(days) ? waited(days) : '',
			late: days >= 14,
			action: 'Release',
			href: '/languages/jobs'
		});
	}

	const BACKLOG = [
		['unpublished_books', 'unpublished book', 'unpublished books', '/content/unpublished'],
		['unpublished_sermons', 'unpublished sermon', 'unpublished sermons', '/content/unpublished'],
		[
			'authors_without_bio',
			'author without a bio',
			'authors without a bio',
			'/content/authors-without-bio'
		]
	] as const;
	for (const [key, one, many, href] of BACKLOG) {
		const n = att[key];
		if (!n) continue;
		const age = att.backlog?.[key];
		add({
			key,
			tone: 'waiting',
			count: n,
			label: plural(n, one, many),
			detail: age?.oldest_at ? waited(age.oldest_days) : '',
			action: 'Review',
			href
		});
	}

	if (att.searches.zero_30d)
		add({
			key: 'searches',
			tone: 'demand',
			count: att.searches.zero_30d,
			label: `${plural(att.searches.zero_30d, 'search', 'searches')} found nothing`,
			detail: `last 30 days, ${Math.round(att.searches.zero_rate * 100)}% of searches`,
			action: 'Review',
			href: '/crm/search'
		});
	for (const l of att.languages_missing_books)
		add({
			key: `missing:${l.code}`,
			tone: 'demand',
			count: null,
			label: `${l.name} has no books`,
			detail: `${num(l.sermons)} ${plural(l.sermons, 'sermon')} so far`,
			action: 'Open',
			href: `/languages/${l.code}`
		});
	return out;
}

/** The job counts under "What is in progress". Stalled jobs are a to-do, above.
 *  No count of open PRs: the board lists open issues, and a worker closes its
 *  issue once the PR is up, so such a count would read near zero. */
export function jobTiles(board: JobsBoard): { label: string; value: number; sub: string }[] {
	const count = (s: JobBoardStatus) => board.jobs.filter((j) => j.status === s).length;
	return [
		{ label: 'Being worked on', value: count('in_progress'), sub: 'a worker has it' },
		{ label: 'Waiting to start', value: count('queued'), sub: 'in the queue' }
	];
}
