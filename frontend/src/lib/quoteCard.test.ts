import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

import { CARD_SERIF, SCRIPT_FACE, cardScript, quoteStyle, wrapLines } from './quoteCard';

const APP_CSS = readFileSync(join(process.cwd(), 'src/app.css'), 'utf-8').replace(
	/\/\*[\s\S]*?\*\//g,
	''
);

/**
 * The quote card is the one place a `var()` cannot reach.
 *
 * `ctx.font` takes a plain font shorthand, so the canvas has to restate the
 * stack that every other surface names as `--font-display`. That copy is the
 * risk these gate: the card draws the reader's own selected sentence and is
 * built to leave the site, so a drift here ships as a PNG in the wrong face,
 * on someone else's timeline, permanently.
 */
describe('quote card type', () => {
	const families = (value: string) => [...value.matchAll(/'([^']+)'/g)].map(([, f]) => f);

	it('names the same faces app.css does', () => {
		const at = APP_CSS.indexOf('--font-display:');
		// The `*-Fallback` family (e.g. 'Fraunces Fallback') is a browser-only CLS
		// device: a `local()` alias with metric overrides that stands in DURING the
		// web font's swap window. It has no font file, so the card — which
		// rasterizes real faces through fontconfig — correctly omits it, and that is
		// not drift. Everything else must still match app.css exactly.
		const token = families(APP_CSS.slice(at, APP_CSS.indexOf(';', at))).filter(
			(f) => !f.endsWith(' Fallback')
		);
		expect(token.length, '--font-display names no families').toBeGreaterThan(0);
		expect(
			families(CARD_SERIF),
			'the canvas stack has drifted from --font-display — a quote card would ship ' +
				'in a different face from the chapter it was taken out of'
		).toEqual(token);
	});

	/** Is this family a webfont the app ships, or a device face like Georgia? */
	const isWebfont = (family: string) => {
		const slug = family
			.replace(/ Variable$/, '')
			.toLowerCase()
			.replace(/ /g, '-');
		return ['@fontsource-variable', '@fontsource'].some((scope) =>
			existsSync(join(process.cwd(), 'node_modules', scope, slug))
		);
	};

	it('preloads a face for every script the stack can reach', () => {
		// `ctx.fillText` does not wait for a webfont the way the DOM does: it
		// silently paints the fallback, and the PNG keeps it. So every non-Latin
		// WEBFONT the stack names has to be loaded before the canvas draws —
		// Georgia and Times New Roman are the device tail and need nothing.
		for (const family of families(CARD_SERIF).slice(1).filter(isWebfont)) {
			expect(
				Object.values(SCRIPT_FACE),
				`${family} is in the canvas stack but nothing preloads it, so a card in ` +
					`that script draws in the device font before it arrives`
			).toContain(family);
		}
	});

	it('asks a script face only for what it has', () => {
		// The Latin card is `italic 600`. Amiri and Tiro have no italic at all and
		// Amiri ships 400 and 700 with nothing between, so the Latin style asked
		// all three for two things they have not got — a synthesised slant over a
		// synthesised bold, baked into a shareable image.
		expect(quoteStyle(null), 'Latin should keep its italic').toBe('italic 600');
		for (const script of ['arabic', 'devanagari', 'gurmukhi', 'cyrillic', 'ethiopic', 'korean']) {
			const style = quoteStyle(script);
			expect(style, `${script} would get a faked italic`).not.toContain('italic');
			expect(style, `${script} would get a synthesised weight`).toBe('400');
		}
	});

	it('sets Korean and Amharic cards for their script, not as Latin', () => {
		// Neither is in the cover table (`scriptOf` is null for both), which once
		// meant a Korean card asked for `italic 600` and preloaded nothing.
		expect(cardScript('ko')).toBe('korean');
		expect(cardScript('ja')).toBe('japanese');
		expect(cardScript('am')).toBe('ethiopic');
		expect(cardScript('ar')).toBe('arabic');
		expect(cardScript('en')).toBeNull();
		expect(cardScript('vi')).toBeNull();
	});
});

describe('wrapLines', () => {
	// One unit of width per character: enough to see where lines break.
	const ctx = { measureText: (t: string) => ({ width: t.length }) } as unknown as CanvasRenderingContext2D;

	it('wraps spaced text at spaces, as before', () => {
		expect(wrapLines(ctx, 'grace upon grace', 11)).toEqual(['grace upon', 'grace']);
	});

	it('wraps unspaced Japanese between characters, never before closing punctuation', () => {
		const lines = wrapLines(ctx, '初めに言があった。言は神と共にあった。', 9);
		expect(lines.join('')).toBe('初めに言があった。言は神と共にあった。');
		expect(lines.every((l) => l.length <= 9)).toBe(true);
		expect(lines.some((l) => /^[。、」』]/.test(l))).toBe(false);
		expect(lines.length).toBeGreaterThan(1);
	});

	it('keeps a Latin word whole inside Japanese', () => {
		expect(wrapLines(ctx, 'Ochorusの本', 7)).toEqual(['Ochorus', 'の本']);
	});
});
