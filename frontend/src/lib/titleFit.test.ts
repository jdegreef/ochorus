import { describe, expect, it } from 'vitest';
import { longestWordEm } from './titleFit';

describe('longestWordEm', () => {
	it('sizes the longest word, ~0.66em a Latin or Cyrillic letter', () => {
		expect(longestWordEm('Ebyalondebwa mu Binywa')).toBe(8);
		expect(longestWordEm('Foundations in Prayer')).toBe(7.3);
		expect(longestWordEm('Реформированный пастор')).toBe(9.9);
	});
	it('breaks at hyphens and dashes, where a line may wrap', () => {
		expect(longestWordEm('Martyn Lloyd-Jones')).toBe(4);
		expect(longestWordEm('Rooted – 30 Days')).toBe(4);
	});
	it('counts wider letters wider: Hangul and Ethiopic', () => {
		expect(longestWordEm('이그나티우스의 편지')).toBe(7);
		expect(longestWordEm('እግዚአብሔርን መምሰል')).toBe(6.3);
	});
	it('counts Devanagari by code point, ~0.36em each', () => {
		expect(longestWordEm('स्वीकारोक्तियाँ')).toBe(5.4);
	});
	it('counts Gurmukhi by code point, ~0.45em each', () => {
		expect(longestWordEm('ਪਰਮੇਸ਼ੁਰ ਦੀ ਉਡੀਕ')).toBe(3.7);
	});
	it('is 0 for scripts that wrap anywhere, and for no title', () => {
		expect(longestWordEm('内室祷告')).toBe(0);
		expect(longestWordEm('祈りの部屋')).toBe(0);
		expect(longestWordEm('')).toBe(0);
		expect(longestWordEm(undefined)).toBe(0);
	});
});
