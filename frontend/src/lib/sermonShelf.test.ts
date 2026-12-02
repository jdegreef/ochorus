import { describe, expect, it } from 'vitest';
import { centuriesSpanned, clockWedge, headFaces, mostPreachedBooks } from './sermonShelf';

const author = (slug: string, death: number | null, photo = true) => ({
	slug,
	name: slug,
	photo_url: photo ? `/portraits/${slug}.jpg` : '',
	birth_year: null,
	death_year: death,
	is_imprint: false
});
const sermon = (
	a: ReturnType<typeof author>,
	book: string | null = null,
	order: number | null = null
) => ({
	author: a,
	scripture_book: book,
	scripture_book_order: order
});

describe('headFaces', () => {
	it('spreads the faces across the centuries, both ends kept', () => {
		const shelf = [
			sermon(author('chrysostom', 407)),
			sermon(author('luther', 1546)),
			sermon(author('wesley', 1791)),
			sermon(author('spurgeon', 1892)),
			sermon(author('tozer', 1963)),
			sermon(author('evans', null)),
			sermon(author('nophoto', 1900, false))
		];
		const faces = headFaces(shelf, 3).map((a) => a.slug);
		expect(faces).toEqual(['chrysostom', 'spurgeon', 'evans']);
		expect(headFaces(shelf, 10).map((a) => a.slug)).not.toContain('nophoto');
	});
});

describe('centuriesSpanned', () => {
	it('counts whole centuries from the earliest death', () => {
		expect(
			centuriesSpanned([sermon(author('chrysostom', 407)), sermon(author('x', null))], 2026)
		).toBe(16);
	});
	it('says nothing for a modern shelf', () => {
		expect(centuriesSpanned([sermon(author('tozer', 1963))], 2026)).toBeNull();
		expect(centuriesSpanned([sermon(author('evans', null))], 2026)).toBeNull();
	});
});

describe('mostPreachedBooks', () => {
	const a = author('a', 1900);
	const many = (book: string, order: number, n: number) =>
		Array.from({ length: n }, () => sermon(a, book, order));
	it('lists books with a page, most first, with their art', () => {
		const shelf = [
			...many('Psalms', 19, 5),
			...many('John', 43, 9),
			...many('Romans', 45, 3),
			...many('Ruth', 8, 1)
		];
		const books = mostPreachedBooks(shelf);
		expect(books.map((b) => [b.name, b.count, b.art])).toEqual([
			['John', 9, 'gospel-of-john'],
			['Psalms', 5, 'psalms'],
			['Romans', 3, 'romans']
		]);
	});
	it('is empty when too few books qualify', () => {
		expect(mostPreachedBooks([...many('John', 43, 9)])).toEqual([]);
	});
});

describe('clockWedge', () => {
	it('draws a quarter, a half-plus and a full face', () => {
		expect(clockWedge(15)).toBe('M20 20L20 5A15 15 0 0 1 35.00 20.00Z');
		expect(clockWedge(40)).toContain(' 0 1 1 ');
		expect(clockWedge(90)).toBe('M20 5a15 15 0 1 1 0 30a15 15 0 1 1 0-30Z');
	});
});
