import { describe, expect, it } from 'vitest';
import {
	AUTHOR_MIN_WORKS,
	authorIndexable,
	SCRIPTURE_SITEMAP_FLOOR,
	scriptureIndexable
} from './thinPages';

describe('thin pages', () => {
	it('indexes an author page with a bio, or enough works', () => {
		expect(authorIndexable(true, 0)).toBe(true);
		expect(authorIndexable(false, AUTHOR_MIN_WORKS)).toBe(true);
		expect(authorIndexable(false, AUTHOR_MIN_WORKS - 1)).toBe(false);
	});

	it('indexes only chapter-level scripture pages over the floor', () => {
		expect(scriptureIndexable({ verse: null, citing_count: SCRIPTURE_SITEMAP_FLOOR })).toBe(true);
		expect(scriptureIndexable({ verse: null, citing_count: SCRIPTURE_SITEMAP_FLOOR - 1 })).toBe(
			false
		);
		expect(scriptureIndexable({ verse: 4, citing_count: 99 })).toBe(false);
	});
});
