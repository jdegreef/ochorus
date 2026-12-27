import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { WIDE_DEFAULTS, WIDTH_STEPS } from './pageWidth.svelte';

/** A fresh store on a window `rem` wide. */
async function storeAt(rem: number) {
	vi.resetModules();
	vi.stubGlobal('matchMedia', (q: string) => ({
		matches: rem >= Number(/min-width: (\d+)rem/.exec(q)?.[1]),
		addEventListener() {}
	}));
	const { pageWidth } = await import('./pageWidth.svelte');
	pageWidth.init();
	return pageWidth;
}

describe('the page width default', () => {
	beforeEach(() => localStorage.clear());
	afterEach(() => vi.unstubAllGlobals());

	it('widens with the screen, and leaves the width to app.css', async () => {
		for (const [rem, step] of [
			[80, 76],
			[120, 90],
			[160, 104]
		]) {
			const store = await storeAt(rem);
			expect(WIDTH_STEPS[store.idx]).toBe(step);
			expect(store.css).toBe('');
		}
	});

	it("keeps a reader's own width on any screen", async () => {
		localStorage.setItem('ochorus:page-width', '1');
		const store = await storeAt(160);
		expect(store.css).toBe('--pw: 62rem;');
	});

	it('steps from the width on screen', async () => {
		const store = await storeAt(120);
		store.step(-1);
		expect(store.css).toBe('--pw: 76rem;');
	});

	it('is the same in app.css, which draws the first paint', () => {
		const css = readFileSync(join(process.cwd(), 'src/app.css'), 'utf-8');
		for (const { minRem, idx } of WIDE_DEFAULTS) {
			expect(css).toMatch(
				new RegExp(
					`@media \\(min-width: ${minRem}rem\\) \\{\\s*:root \\{\\s*--pw: ${WIDTH_STEPS[idx]}rem;`
				)
			);
		}
	});
});
