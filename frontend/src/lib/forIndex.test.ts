import { describe, expect, it } from 'vitest';
import { FOR_CHROME } from './forChrome';
import { FOR_BANDS, isIndexData } from './forIndex';
import { FOR_LINKS, FOR_LOCALES } from './forLinks';

describe('/for/ index bands', () => {
	const banded = FOR_BANDS.flatMap((b) => [...b.slugs]);

	it('puts every group in exactly one band', () => {
		expect([...banded].sort()).toEqual(FOR_LINKS.map((l) => l.slug).sort());
		expect(new Set(banded).size).toBe(banded.length);
	});

	it('keeps FOR_LINKS order within a band', () => {
		const order = FOR_LINKS.map((l) => l.slug);
		for (const b of FOR_BANDS) {
			const idx = b.slugs.map((s) => order.indexOf(s));
			expect(idx).toEqual([...idx].sort((x, y) => x - y));
		}
	});

	it('names every band in every page language', () => {
		for (const locale of FOR_LOCALES)
			for (const b of FOR_BANDS) expect(FOR_CHROME[locale].index.bands[b.key].heading).toBeTruthy();
	});
});

describe('isIndexData', () => {
	it('accepts a snapshot and rejects anything else', () => {
		expect(isIndexData({ books: 3, covers: {}, sections: {} })).toBe(true);
		expect(isIndexData({ books: 3, covers: {} })).toBe(false);
		expect(isIndexData([])).toBe(false);
		expect(isIndexData('<!doctype html>')).toBe(false);
		expect(isIndexData({ covers: {} })).toBe(false);
	});
});
