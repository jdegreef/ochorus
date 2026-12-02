import { describe, expect, it } from 'vitest';
import { COMMIT, edgeSide, swipeProgress } from './edgeSwipe';

describe('edgeSide', () => {
	it('left edge is Back, right edge Forward', () => {
		expect(edgeSide(5, 1000, false)).toBe('back');
		expect(edgeSide(995, 1000, false)).toBe('forward');
		expect(edgeSide(500, 1000, false)).toBeNull();
	});
	it('swaps in a right-to-left page', () => {
		expect(edgeSide(995, 1000, true)).toBe('back');
		expect(edgeSide(5, 1000, true)).toBe('forward');
	});
});

describe('swipeProgress', () => {
	it('reaches 1 at the commit distance and never goes negative', () => {
		expect(swipeProgress(COMMIT)).toBe(1);
		expect(swipeProgress(-20)).toBe(0);
	});
});
