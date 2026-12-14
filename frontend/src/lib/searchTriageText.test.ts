import { describe, expect, it } from 'vitest';
import type { SearchDecisionRow, SearchUnanswered } from './library-admin';
import { searchTriageText } from './searchTriageText';

const row = (over: Partial<SearchDecisionRow>): SearchDecisionRow =>
	({
		query: 'q',
		language: 'en',
		outcome: 'wanted',
		outcome_label: 'Wanted',
		target: '',
		note: '',
		decided_by: 'admin@example.com',
		decided_at: '2026-12-01T00:00:00Z',
		searches_since: 0,
		misses_since: 0,
		opens_since: 0,
		...over
	}) as SearchDecisionRow;

const lang = (code: string, name: string, queries: SearchUnanswered['queries']) =>
	({ code, name, native_name: name, queries, total: queries.length }) as SearchUnanswered;

describe('searchTriageText', () => {
	it('lists every tab with its counts', () => {
		const text = searchTriageText(
			[
				lang('pt', 'Portuguese', [
					{ query: 'educar filhos', count: 7 },
					{
						query: 'jejum',
						count: 3,
						reopened: row({ outcome: 'synonym', outcome_label: 'Synonym' })
					}
				]),
				lang('fr', 'French', [])
			],
			[
				row({ query: 'my utmost', misses_since: 2 }),
				row({ query: 'in his steps', misses_since: 9 }),
				row({
					query: 'humildade',
					language: 'pt',
					outcome: 'pinned',
					outcome_label: 'Pinned best match',
					target: 'topic:humility',
					searches_since: 4
				})
			]
		);
		expect(text).toContain('OPEN (2)');
		expect(text).toContain('  Portuguese (pt)\n    educar filhos — 7×\n');
		expect(text).toContain('jejum — 3× [reopened: was Synonym]');
		// A language with nothing open gets no heading.
		expect(text).not.toContain('French');
		// Wanted ranks by demand since it was marked.
		expect(text.indexOf('in his steps')).toBeLessThan(text.indexOf('my utmost'));
		expect(text).toContain('WANTED (2)');
		expect(text).toContain(
			'HANDLED (1)\n  humildade [pt] — Pinned best match → topic:humility; 4 searches, 0 misses since'
		);
	});

	it('says so when a tab is empty', () => {
		const text = searchTriageText([], []);
		expect(text).toBe(
			'Unanswered searches · 30d\n\nOPEN (0)\n  (none)\n\nWANTED (0)\n  (none)\n\nHANDLED (0)\n  (none)\n'
		);
	});
});
