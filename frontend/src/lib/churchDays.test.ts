import { describe, expect, it } from 'vitest';
import { churchDaysOn } from './churchDays';
import { AUTHOR_DAYS } from './authorDays';

const on = (y: number, m: number, d: number) => new Date(y, m - 1, d, 12);
const keys = (date: Date, t: Parameters<typeof churchDaysOn>[1] = 'western', lang = 'en') =>
	churchDaysOn(date, t, lang).map((c) => c.key);

describe('churchDaysOn', () => {
	it('marks the days in church history, with their year and writer', () => {
		expect(churchDaysOn(on(2026, 10, 31), 'western', 'fr')).toEqual([
			{ key: 'reformation', year: 1517, href: '/authors/martin-luther' }
		]);
		expect(keys(on(2027, 5, 24))).toEqual(['aldersgate']);
		expect(keys(on(2027, 6, 13))).toEqual(['careySails']);
		expect(keys(on(2027, 6, 14))).toEqual([]);
	});

	it('links only to writers the library has', () => {
		const all = [];
		for (let i = 0; i < 366; i++)
			all.push(...churchDaysOn(new Date(2028, 0, 1 + i, 12), 'western', 'en'));
		for (const c of all.filter((c) => c.href?.startsWith('/authors/')))
			expect(AUTHOR_DAYS[c.href!.slice('/authors/'.length)], c.href).toBeDefined();
	});

	it('keeps All Saints on 1 November', () => {
		expect(churchDaysOn(on(2026, 11, 1), 'western', 'sw')).toEqual([
			{ key: 'allSaints', href: '/authors' }
		]);
	});

	it("keeps each country's Thanksgiving in the language that keeps it", () => {
		expect(keys(on(2026, 11, 26))).toEqual(['thanksgivingUs']);
		expect(keys(on(2026, 11, 26), 'western', 'es')).toEqual([]);
		expect(keys(on(2026, 10, 12))).toEqual(['thanksgivingCa']);
		expect(keys(on(2026, 11, 15), 'western', 'ko')).toEqual(['thanksgivingKr']);
		expect(keys(on(2026, 11, 22), 'western', 'ko')).toEqual([]);
	});

	it('keeps the Ethiopian new year and Meskel, a day later before a leap year', () => {
		expect(keys(on(2026, 9, 11), 'ethiopian', 'am')).toEqual(['enkutatash']);
		expect(keys(on(2026, 9, 27), 'ethiopian', 'am')).toEqual(['meskel']);
		expect(keys(on(2027, 9, 12), 'ethiopian', 'am')).toEqual(['enkutatash']);
		expect(keys(on(2027, 9, 28), 'ethiopian', 'am')).toEqual(['meskel']);
		expect(keys(on(2026, 9, 27))).toEqual([]);
	});

	it('keeps the smaller feasts by each tradition', () => {
		expect(keys(on(2027, 5, 6))).toEqual(['ascension']);
		expect(keys(on(2027, 6, 10), 'orthodox')).toEqual(['ascension']);
		expect(keys(on(2027, 5, 23))).toEqual(['trinity']);
		expect(keys(on(2027, 6, 27), 'orthodox')).toEqual([]);
		expect(keys(on(2027, 8, 6))).toEqual(['transfiguration']);
		expect(keys(on(2027, 8, 6), 'ukrainian')).toEqual(['transfiguration']);
		expect(keys(on(2027, 8, 19), 'orthodox')).toEqual(['transfiguration']);
	});
});
