import { describe, expect, it } from 'vitest';
import { boldPad, boldStroke } from './boldCut.js';

describe('the bold cut', () => {
	it('weighs the line more the smaller the mark is drawn', () => {
		const sizes = [12, 16, 24, 32, 48, 64, 128, 512];
		const w = sizes.map(boldStroke);
		for (let i = 1; i < w.length; i++) expect(w[i]).toBeLessThanOrEqual(w[i - 1]);
		expect(boldStroke(16)).toBeGreaterThan(boldStroke(64));
	});

	it('caps the outline so a tiny mark never fills in solid', () => {
		expect(boldStroke(1)).toBe(38);
		expect(boldStroke(0)).toBe(38);
	});

	it('leaves room for the whole outline', () => {
		for (const px of [8, 16, 32, 64, 256]) expect(boldPad(px) * 2).toBeGreaterThan(boldStroke(px));
	});
});
