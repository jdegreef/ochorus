import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import {
	TABLE_QUESTION_BOOKS,
	loadTableQuestions,
	pickTableQuestion,
	tableQuestion
} from './tableQuestions';

const DIR = join(__dirname, 'tableQuestions');
const files = readdirSync(DIR).filter((f) => f.endsWith('.json'));
const LOCALES = JSON.parse(
	readFileSync(join(__dirname, '../../project.inlang/settings.json'), 'utf8')
).locales as string[];

describe('table questions', () => {
	it('every site language has a file, with the same four books', () => {
		expect(files.map((f) => f.replace('.json', '')).sort()).toEqual([...LOCALES].sort());
		for (const f of files) {
			const set = JSON.parse(readFileSync(join(DIR, f), 'utf8'));
			expect(Object.keys(set).sort(), f).toEqual([...TABLE_QUESTION_BOOKS].sort());
		}
	});
	it('one question per story, each a question in its own script', () => {
		for (const f of files) {
			const set = JSON.parse(readFileSync(join(DIR, f), 'utf8')) as Record<string, string[]>;
			for (const [book, qs] of Object.entries(set)) {
				expect(qs, `${f} ${book}`).toHaveLength(6);
				for (const q of qs) expect(/[?？؟]$/.test(q.trim()), `${f}: ${q}`).toBe(true);
			}
		}
	});
	it('reads by chapter order, and is null off the list', async () => {
		expect(await tableQuestion('brave-for-god', 1, 'en')).toMatch(/^Samuel/);
		expect(await tableQuestion('brave-for-god-4', 6, 'fr')).toMatch(/Ida/);
		expect(await tableQuestion('brave-for-god', 7, 'en')).toBeNull();
		expect(await tableQuestion('brave-for-god', 1, 'xx')).toBeNull();
		expect(await tableQuestion('pilgrims-progress', 1, 'en')).toBeNull();
		expect(pickTableQuestion(await loadTableQuestions('ja'), 'brave-for-god-2', 1)).toMatch(
			/ケアリー/
		);
		expect(pickTableQuestion(null, 'brave-for-god', 1)).toBeNull();
	});
});
