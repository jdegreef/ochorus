import { describe, expect, it } from 'vitest';
import { turnDirection } from './chapterTurn';

const R = '/books/[slug]/[order]';
const at = (path: string, route = R) => {
	const m = path.match(/books\/([^/]+)\/(\d+)/);
	return {
		route: { id: route },
		params: m ? { slug: m[1], order: m[2] } : {},
		url: new URL(`https://ochorus.com${path}`)
	};
};
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const nav = (from: string, to: string, toRoute = R): any => ({
	from: at(from),
	to: at(to, toRoute)
});

describe('turnDirection', () => {
	it('names a turn to the next or previous chapter of one book', () => {
		expect(turnDirection(nav('/books/humility/3/', '/books/humility/4/'))).toBe('next');
		expect(turnDirection(nav('/es/books/humility/3/', '/es/books/humility/2/'))).toBe('prev');
	});
	it('is not a turn for a jump, another book, a language switch or another page', () => {
		expect(turnDirection(nav('/books/humility/3/', '/books/humility/7/'))).toBeNull();
		expect(turnDirection(nav('/books/humility/3/', '/books/holiness/4/'))).toBeNull();
		expect(turnDirection(nav('/books/humility/3/', '/es/books/humility/4/'))).toBeNull();
		expect(
			turnDirection(nav('/books/humility/3/', '/books/humility/', '/books/[slug]'))
		).toBeNull();
		expect(turnDirection({ from: null, to: at('/books/humility/1/') } as never)).toBeNull();
	});
});
