import { describe, expect, it } from 'vitest';
import { unpackShelf } from './shelfPack';

describe('unpackShelf', () => {
	it('rebuilds ordinary cards from the packed shelf', () => {
		const cards = unpackShelf<
			{ slug: string; language: string; author: { name: string }; topics: unknown[] },
			{ name: string }
		>(
			{
				authors: { a: { name: 'A' } },
				topics: { prayer: 'Prayer' },
				blank: { hook: '' },
				items: [{ slug: 'x', author: 'a', topics: ['prayer'] }]
			},
			'sw'
		);
		expect(cards).toEqual([
			{
				hook: '',
				slug: 'x',
				language: 'sw',
				author: { name: 'A' },
				topics: [{ slug: 'prayer', title: 'Prayer' }]
			}
		]);
	});

	it('passes a plain list through (an API behind this build)', () => {
		const plain = [{ slug: 'x' }];
		expect(unpackShelf(plain, 'en')).toBe(plain);
	});
});
