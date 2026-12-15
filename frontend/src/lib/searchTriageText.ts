import type { SearchDecisionRow, SearchUnanswered } from './library-admin';

/**
 * The admin Search page's triage lists (Open, Wanted, Handled) as plain text,
 * for its "Copy list" button.
 *
 * The zero-result searches are the best evidence of what to add to the library,
 * and they are readable only behind the admin login. This is the hand-off: one
 * paste carries every list (with its counts) into a planning conversation or a
 * document, instead of a screenshot per tab.
 */
export function searchTriageText(
	open: SearchUnanswered[],
	decided: SearchDecisionRow[],
	title = 'Unanswered searches · 30d'
): string {
	const lines: string[] = [title, ''];

	const openLangs = open.filter((l) => l.queries.length > 0);
	const openTotal = openLangs.reduce((n, l) => n + l.queries.length, 0);
	lines.push(`OPEN (${openTotal})`);
	if (openTotal === 0) lines.push('  (none)');
	for (const lang of openLangs) {
		lines.push(`  ${lang.name} (${lang.code})`);
		for (const q of lang.queries) {
			const reopened = q.reopened ? ` [reopened: was ${q.reopened.outcome_label}]` : '';
			lines.push(`    ${q.query} — ${q.count}×${reopened}`);
		}
	}

	const wanted = decided
		.filter((d) => d.outcome === 'wanted')
		.sort((a, b) => b.misses_since - a.misses_since);
	lines.push('', `WANTED (${wanted.length})`);
	if (wanted.length === 0) lines.push('  (none)');
	for (const d of wanted) {
		lines.push(`  ${d.query} [${d.language}] — ${d.misses_since} misses since marked`);
	}

	const handled = decided.filter((d) => d.outcome !== 'wanted');
	lines.push('', `HANDLED (${handled.length})`);
	if (handled.length === 0) lines.push('  (none)');
	for (const d of handled) {
		const target = d.target ? ` → ${d.target}` : '';
		lines.push(
			`  ${d.query} [${d.language}] — ${d.outcome_label}${target}; ${d.searches_since} searches, ${d.misses_since} misses since`
		);
	}

	return lines.join('\n') + '\n';
}
