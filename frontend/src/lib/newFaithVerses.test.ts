import { describe, expect, it } from 'vitest';
import { passageHref } from './bible';
import { HOLD_VERSES, TRUTHS, truthVerses } from './newFaithVerses';
import { WORDS_KEY, knownWords } from './newFaithSteps';

describe('HOLD_VERSES', () => {
	it('is ten distinct verses, each with a line for someone new', () => {
		expect(HOLD_VERSES).toHaveLength(10);
		expect(new Set(HOLD_VERSES.map((v) => v.reference)).size).toBe(10);
		for (const v of HOLD_VERSES) expect(v.why.length, v.reference).toBeGreaterThan(10);
	});

	it('quote the Open Word Bible (owb-en-b) word for word', async () => {
		const { readFileSync } = await import('node:fs');
		const { gunzipSync } = await import('node:zlib');
		const { resolve } = await import('node:path');
		const owb = JSON.parse(
			gunzipSync(
				readFileSync(resolve(__dirname, '../../../backend/library/data/bible/owb-en-b.json.gz'))
			).toString('utf8')
		) as { verses: Record<string, string> };
		const text = Object.values(owb.verses).join(' ').replace(/'/g, '’');
		for (const v of HOLD_VERSES) expect(text, v.reference).toContain(v.text);
	});

	it('link into the library’s Bible at the verse', () => {
		const eph = HOLD_VERSES.find((v) => v.reference === 'Ephesians 2:8-9')!;
		expect(passageHref(eph)).toMatch(/ephesians.*#v8$/);
	});
});

describe('TRUTHS', () => {
	it('are three of the ten, in order', () => {
		expect(truthVerses().map((v) => v?.reference)).toEqual([...TRUTHS]);
	});
});

describe('knownWords', () => {
	it('toggles a word on this device', () => {
		localStorage.clear();
		knownWords.load();
		knownWords.toggle('adoption');
		expect(knownWords.list).toEqual(['adoption']);
		expect(JSON.parse(localStorage.getItem(WORDS_KEY)!)).toEqual(['adoption']);
		knownWords.toggle('adoption');
		expect(knownWords.list).toEqual([]);
	});
});
