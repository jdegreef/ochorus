import { describe, expect, it } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { shelfVerse } from './shelfVerse';

const DIR = join(__dirname, 'shelf-verses');

describe('shelf verses', () => {
	it('loads the Sermons epigraph from the locale Bible', async () => {
		const v = await shelfVerse('en', 'hearing');
		expect(v?.book).toBe('Romans');
		expect(v?.passage).toBe('10:17');
		expect(v?.text).toMatch(/^So faith comes from hearing/);
	});

	it('prints nothing for a locale with no file', async () => {
		expect(await shelfVerse('xx', 'hearing')).toBeNull();
	});

	it('every file carries every verse, non-empty', () => {
		for (const f of readdirSync(DIR)) {
			const data = JSON.parse(readFileSync(join(DIR, f), 'utf-8'));
			expect(data.hearing?.text, f).toBeTruthy();
			expect(data.hearing?.book, f).toBeTruthy();
		}
	});
});
