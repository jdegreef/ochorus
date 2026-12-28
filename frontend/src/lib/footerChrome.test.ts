import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { contrastRatio } from './coverArt';

const read = (f: string) => readFileSync(join(process.cwd(), f), 'utf-8');
const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const FOOTER = read('src/lib/components/SiteFooter.svelte');
const FAB = read('src/lib/components/FeedbackFab.svelte');

describe('the floating feedback button and the footer', () => {
	it('steps aside once the band carrying "Send feedback" is reached', () => {
		expect(FOOTER).toMatch(/footerFeedback\.reached\s*=/);
		expect(FOOTER).toMatch(/<div class="footer-band[^"]*"[^>]*bind:this=\{band\}/);
		expect(FAB).toMatch(/!footerFeedback\.reached \|\| focused/);
	});

	it('the band keeps the "Send feedback" entry', () => {
		const band = FOOTER.slice(FOOTER.indexOf('<div class="footer-band'));
		expect(band.slice(0, band.indexOf('<!-- Bible credit'))).toContain("t('feedback.send')");
	});
});

/*
 * The hills footer (footer ideas 1, 9, 10, 12 and 20, 2026-12-28), which took
 * over from design #3's one band. These pin its shape, so a future addition is
 * a decision, not a drift back to the five-band footer before it.
 */
describe('the hills footer', () => {
	it('has four link groups, all through linkColumn', () => {
		const groups = [...FOOTER.matchAll(/\{@render linkColumn\('([\w-]+)'/g)].map((m) => m[1]);
		expect(groups).toEqual([
			'footer-read-heading',
			'footer-start-heading',
			'footer-look-heading',
			'footer-about-heading'
		]);
		expect(FOOTER).not.toMatch(/<nav aria-labelledby="footer-/);
	});

	it('links the A–Z once in every language, with the hubs or without them', () => {
		expect(FOOTER).toMatch(/\{#if !hubs\.length\}\s*<li><a href=\{pageHref\(AZ_INDEX_DEST\.href\)\}/);
		expect(FOOTER).toMatch(/\{#if hubs\.length\}\s*\{#snippet lookList\(\)\}[\s\S]{0,120}AZ_INDEX_DEST\.href/);
	});

	const token = (name: string) => FOOTER.match(new RegExp(`\\t${name}: (#[0-9a-f]{6});`))?.[1] ?? '';

	it('runs the painted front hill into the ground with no seam', () => {
		const hills = read('src/lib/components/FooterHills.svelte');
		expect(token('--bg')).toMatch(/^#/);
		expect(hills).toMatch(new RegExp(`\\.ground \\{\\s*fill: ${token('--bg')};`));
	});

	it('keeps every ink at 4.5:1 on its own grounds', () => {
		// The footer deepens .night-band's grounds, so that band's own
		// measurement (libraryPalette.test.ts) doesn't cover it.
		const css = read('src/app.css');
		const night = css.slice(css.search(/@media screen \{\s*\.night-band \{/));
		const inherited = (name: string) => night.match(new RegExp(`${name}: (#[0-9a-f]{6});`))?.[1] ?? '';
		const inks = [inherited('--text'), inherited('--accent'), inherited('--gold'), token('--muted')];
		for (const ground of ['--bg', '--surface', '--surface-2'].map(token)) {
			for (const ink of inks) {
				expect(contrastRatio(rgb(ink), rgb(ground)), `${ink} on ${ground}`).toBeGreaterThanOrEqual(4.5);
			}
			expect(contrastRatio(rgb(inherited('--border-strong')), rgb(ground))).toBeGreaterThanOrEqual(3);
		}
	});

	it('links the /for/ hub once instead of every audience page', () => {
		expect(FOOTER).toContain('forIndexPath(forLang)');
		expect(FOOTER).not.toMatch(/forPath\(|FOR_LINKS|forFamilyLinks/);
	});

	it('draws no generic library cards — only a personal next step', () => {
		expect(FOOTER).not.toContain("t('seals.nextBooks')");
		expect(FOOTER).not.toContain("t('seals.nextPlans')");
		expect(FOOTER).toMatch(/pageShowsBook\(path, item\.slug\)/);
	});
});

describe('language switcher', () => {
	const GENERATOR = read('scripts/fetch-live-locales.mjs');

	it('bakes each live language\'s book count from the API at build time', () => {
		expect(GENERATOR).toMatch(/row\?\.book_count/);
		expect(GENERATOR).toContain('export const LIVE_LOCALE_BOOKS');
	});

	it('prints the count beside the autonym, and nothing for a language with none', () => {
		expect(FOOTER).toContain("import { LIVE_LOCALE_BOOKS } from '#lib/live-locales.generated.ts'");
		expect(FOOTER).toMatch(/\{#if LIVE_LOCALE_BOOKS\[l\.code\]\}/);
	});

	// Not a <select>: one that switches on `change` jumps language on the first
	// arrow key, does nothing before hydration, and drops the per-page links to
	// every locale's home. Real links, the click recorded through choose().
	it('lists real links to each locale home, switching through lang.choose()', () => {
		expect(FOOTER).not.toMatch(/<select\s/);
		expect(FOOTER).toMatch(/href=\{localizeHref\('\/', \{ locale: l\.code/);
		expect(FOOTER).toMatch(/isUnmodifiedPrimaryClick\(e\)[\s\S]{0,120}lang\.choose\(l\.code\)/);
	});
});
