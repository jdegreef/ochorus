import { describe, expect, it } from 'vitest';
import {
	MIN_SEASON_BOOKS,
	SEASON_BOOKS,
	seasonShelfTitleKey,
	seasonShelves,
	shelfSeasonOn
} from './seasonShelf';
import type { BookSummary } from './library-public';

const book = (slug: string) =>
	({
		slug,
		title: slug,
		author: { slug: 'a', name: 'A' },
		language: 'xx'
	}) as unknown as BookSummary;

describe('seasonShelves', () => {
	it('keeps only the books a language has, in the list’s order', () => {
		const rows = seasonShelves(
			['the-everlasting-man', 'waiting-on-god', 'tell-me-the-story-4', 'x'].map(book)
		);
		expect(rows.advent?.map((b) => b.slug)).toEqual([
			'waiting-on-god',
			'the-everlasting-man',
			'tell-me-the-story-4'
		]);
	});

	it('drops a row too short to stand', () => {
		const rows = seasonShelves(SEASON_BOOKS.lent.slice(0, MIN_SEASON_BOOKS - 1).map(book));
		expect(rows.lent).toBeUndefined();
	});
});

describe('shelfSeasonOn', () => {
	const on = (y: number, m: number, d: number) => new Date(y, m - 1, d);
	it('follows the Church year', () => {
		expect(shelfSeasonOn(on(2026, 11, 29))).toBe('advent');
		expect(shelfSeasonOn(on(2027, 1, 6))).toBe('christmas');
		expect(shelfSeasonOn(on(2027, 1, 20))).toBeNull();
		expect(shelfSeasonOn(on(2027, 3, 22))).toBe('lent');
		expect(shelfSeasonOn(on(2027, 4, 10))).toBe('easter');
		expect(shelfSeasonOn(on(2027, 5, 6))).toBe('pentecost'); // Ascension
		expect(shelfSeasonOn(on(2027, 5, 23))).toBe('pentecost'); // Trinity Sunday
		expect(shelfSeasonOn(on(2027, 5, 24))).toBeNull();
		expect(shelfSeasonOn(on(2027, 1, 3), 'orthodox')).toBe('advent');
	});

	it('names the Nativity Fast', () => {
		expect(seasonShelfTitleKey('advent')).toBe('seasonShelf.advent');
		expect(seasonShelfTitleKey('advent', 'orthodox')).toBe('seasonShelf.nativityFast');
	});
});
