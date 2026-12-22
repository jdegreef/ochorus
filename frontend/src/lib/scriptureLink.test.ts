import { describe, expect, it } from 'vitest';

import { scriptureLinkHref } from './scriptureLink';

describe('scriptureLinkHref', () => {
	it('sends a verse to its indexed chapter page, anchored', () => {
		expect(scriptureLinkHref({ book: 'john', chapter: 3, verse: 16 })).toBe(
			'/scripture/john/3/#v16'
		);
	});
	it('leaves a whole-chapter reference on the chapter page', () => {
		expect(scriptureLinkHref({ book: 'romans', chapter: 8, verse: null })).toBe(
			'/scripture/romans/8/'
		);
	});
});
