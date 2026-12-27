import { describe, expect, it } from 'vitest';
import { cutText } from './strings';

describe('cutText', () => {
	it('cuts to the length', () => {
		expect(cutText('hello', 3)).toBe('hel');
		expect(cutText('hi', 3)).toBe('hi');
	});

	it('never leaves half an emoji', () => {
		expect(cutText('ab😀', 3)).toBe('ab');
		expect(cutText('ab😀', 4)).toBe('ab😀');
		expect(cutText('ab😀c', 4)).toBe('ab😀');
	});
});
