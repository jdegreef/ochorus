import { describe, expect, it } from 'vitest';
import { weekBook } from './homeShelves';
import type { BookSummary } from './library-public';

const hooked = (slug: string, hook: string) =>
	({
		slug,
		title: slug,
		hook,
		cover_url: `/covers/art/${slug}.jpg`,
		author: { slug: 'a', name: 'a' }
	}) as BookSummary;

describe('weekBook', () => {
	it('picks a hooked full text the page does not already show, steady through a week', () => {
		const pool = [
			hooked('a1', 'One.'),
			hooked('a2', 'Two.'),
			hooked('a3-teens', 'Teen.'),
			hooked('a4', '')
		];
		const monday = weekBook(pool, ['a1'], 7 * 100);
		expect(monday?.book.slug).toBe('a2');
		expect(weekBook(pool, ['a1'], 7 * 100 + 6)?.book.slug).toBe('a2');
		expect(weekBook([hooked('a4', '  ')], [], 0)).toBeUndefined();
	});
});
