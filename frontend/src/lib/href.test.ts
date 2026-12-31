import { describe, expect, it } from 'vitest';
import { localizeHref, withTrailingSlash } from './href';

describe('localizeHref', () => {
	it('leaves a link to a place on this page as it is', () => {
		expect(localizeHref('#plans')).toBe('#plans');
	});
});

describe('withTrailingSlash', () => {
	it('adds the slash to detail pages, which is the whole point', () => {
		expect(withTrailingSlash('/books/the-inner-chamber')).toBe('/books/the-inner-chamber/');
		expect(withTrailingSlash('/authors/andrew-murray')).toBe('/authors/andrew-murray/');
		expect(withTrailingSlash('/topics/prayer')).toBe('/topics/prayer/');
		expect(withTrailingSlash('/sermons/free-grace')).toBe('/sermons/free-grace/');
		expect(withTrailingSlash('/plans/humility')).toBe('/plans/humility/');
	});

	it('handles the chapter route (one segment deeper)', () => {
		expect(withTrailingSlash('/books/the-inner-chamber/12')).toBe('/books/the-inner-chamber/12/');
	});

	it('keeps the locale prefix and still matches the shape', () => {
		expect(withTrailingSlash('/es/books/the-inner-chamber')).toBe('/es/books/the-inner-chamber/');
		expect(withTrailingSlash('/sw/authors/andrew-murray')).toBe('/sw/authors/andrew-murray/');
		expect(withTrailingSlash('/lg/books/humility/3')).toBe('/lg/books/humility/3/');
	});

	it('is idempotent — never doubles the slash', () => {
		expect(withTrailingSlash('/books/humility/')).toBe('/books/humility/');
		expect(withTrailingSlash(withTrailingSlash('/books/humility'))).toBe('/books/humility/');
	});

	it('preserves query strings and hashes, slash before them', () => {
		expect(withTrailingSlash('/books/humility?from=home')).toBe('/books/humility/?from=home');
		expect(withTrailingSlash('/books/humility#chapter-2')).toBe('/books/humility/#chapter-2');
		expect(withTrailingSlash('/search?q=prayer')).toBe('/search?q=prayer');
	});

	it('leaves index pages alone — they resolve either way via Render rewrites', () => {
		expect(withTrailingSlash('/books')).toBe('/books');
		expect(withTrailingSlash('/biographies')).toBe('/biographies');
		expect(withTrailingSlash('/es/books')).toBe('/es/books');
		expect(withTrailingSlash('/')).toBe('/');
	});

	it('slashes the single-segment pages that prerender to <page>/index.html', () => {
		expect(withTrailingSlash('/originals')).toBe('/originals/');
		expect(withTrailingSlash('/series')).toBe('/series/');
		expect(withTrailingSlash('/es/series')).toBe('/es/series/');
	});

	it('leaves non-detail and client-only routes alone', () => {
		expect(withTrailingSlash('/content/books/humility')).toBe('/content/books/humility');
		expect(withTrailingSlash('/settings')).toBe('/settings');
		expect(withTrailingSlash('/notebook')).toBe('/notebook');
	});

	it('never touches files or external links', () => {
		expect(withTrailingSlash('/covers/humility.svg')).toBe('/covers/humility.svg');
		expect(withTrailingSlash('/books/humility/cover.jpg')).toBe('/books/humility/cover.jpg');
		expect(withTrailingSlash('https://example.com/books/x')).toBe('https://example.com/books/x');
		expect(withTrailingSlash('mailto:support@ochorus.com')).toBe('mailto:support@ochorus.com');
		expect(withTrailingSlash('#era-early')).toBe('#era-early');
	});

	it('slashes every other trailingSlash=always route — series, eras, quotes, scripture', () => {
		// The book page's series link and the biographies era links used to miss
		// the slash and land crawlers on the noindex shell.
		expect(withTrailingSlash('/series/the-school-of-prayer')).toBe('/series/the-school-of-prayer/');
		expect(withTrailingSlash('/es/series/x')).toBe('/es/series/x/');
		expect(withTrailingSlash('/biographies/era/reformation')).toBe('/biographies/era/reformation/');
		expect(withTrailingSlash('/quotes/charles-spurgeon/prayer')).toBe(
			'/quotes/charles-spurgeon/prayer/'
		);
		expect(withTrailingSlash('/scripture/john/3/16')).toBe('/scripture/john/3/16/');
		expect(withTrailingSlash('/articles')).toBe('/articles/');
		expect(withTrailingSlash('/biographies/era')).toBe('/biographies/era');
	});
});

/**
 * The guard that would have caught this bug in the first place.
 *
 * `withTrailingSlash` being correct does not prove the SITE is correct — a link
 * only benefits if it is actually routed through the wrapper, and a URL can also
 * be hand-written in prose (one was: an author bio cross-linked another author
 * without the slash). Asserting on the built HTML tests the property we actually
 * care about, independent of how any given link is constructed.
 *
 * Skipped when there is no build/ — `npm run test` is run without one locally.
 */
import { locales } from '#lib/paraglide/runtime.js';
import { existsSync, readdirSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

// Resolve from the working directory (vitest runs with cwd = frontend/, as CI
// does) rather than import.meta.url, which vitest rewrites during transform —
// that silently made this guard skip, which is worse than not having it.
const BUILD =
	[resolve(process.cwd(), 'build'), resolve(process.cwd(), 'frontend/build')].find(existsSync) ??
	'';
// Locales are DERIVED, never hardcoded. This listed es|sw|lg, and when
// Portuguese was wired in as a fifth locale the guard silently stopped covering
// /pt/ — a guard that quietly narrows is the very failure this change exists to
// prevent.
const LOCALE_PREFIX = locales.filter((l) => l !== 'en').join('|');
// A path segment cannot contain `?` or `#`, and the URL can END at one as well
// as at the closing quote. The old class allowed `?`, so `/sermons/slug/?p=43`
// — a CORRECTLY slashed link with a query — was read as the two-segment
// `/sermons/slug/<?p=43>` and reported. Nothing had linked a one-segment detail
// route with a query from a prerendered page until the quote cards did.
//
// The terminator matters as much as the class, and makes this STRICTER than
// what it replaces: `/sermons/slug?p=1` is genuinely bare and the old pattern
// missed it, because it only ever looked for a closing quote.
//
// Every slashed route shape, not just the five detail sections: series, eras,
// articles, quotes and scripture pages (and the slashed index pages) link to a
// 404 now that the host has no 200 catch-all, so a bare link to one is as much
// a bug as a bare book link. Mirrors isSlashedPath (#lib/canonicalRedirect).
const BARE_DETAIL = new RegExp(
	`href="(?:/(?:${LOCALE_PREFIX}))?/(?:` +
		`(?:books|authors|topics|sermons|plans|series|articles|quotes|scripture|biographies/era)/[^"/.?#]+(?:/[^"/.?#]+){0,2}` +
		`|articles|authors|originals|quotes|scripture|series|teens|young-readers` +
		`)["?#]`,
	'g'
);

// `withFileTypes` rather than a `statSync` per entry: the directory read
// already knows what each entry is, and asking again costs a syscall per file.
// Over the built site (~2,450 HTML files, climbing with the library) the walk
// measured 1,000ms against 35ms — a 29x difference, and a fifth of the old 5s
// budget burned before a single file was read. Not the whole flake story on its
// own (see the timeout note below), but there is no reason to pay it. Same
// pattern as langChoice.test.ts.
function htmlFiles(dir: string, out: string[] = []): string[] {
	for (const e of readdirSync(dir, { withFileTypes: true })) {
		const p = join(dir, e.name);
		if (e.isDirectory()) htmlFiles(p, out);
		else if (e.name.endsWith('.html')) out.push(p);
	}
	return out;
}

describe.skipIf(!BUILD)('built output', () => {
	// Covers prose as well as components: the build pulls author and book prose
	// from the API, so a hand-written link in a biography is caught here exactly
	// like one in a template. That is how the Swahili and Luganda copies of the
	// John Wesley cross-link were found (ochorus#466).
	// The load-bearing half of the flake fix. Reading and matching the built
	// HTML — ~87MB across ~2,450 files — costs about 0.4s against a warm page
	// cache and about 8s against a cold one, so the default 5s was a cliff the
	// faster walk above does NOT clear on its own: the first run on a fresh
	// checkout or a CI runner is the cold case, every time.
	//
	// Unlike every other test here this one's cost scales with the LIBRARY (one
	// page per work per locale), so it also gets slower as the project succeeds.
	// By the end of 2026 CI runners took 14 to 30s reading one file at a time,
	// and the old 30s limit failed two unrelated content PRs in one day. The
	// files are now read a batch at a time, so a cold disk works in parallel,
	// and the limit still fails loudly on a genuine hang.
	it('contains no bare (non-slash) detail-route links', { timeout: 120_000 }, async () => {
		const offenders: string[] = [];
		const files = htmlFiles(BUILD);
		const BATCH = 64;
		for (let i = 0; i < files.length; i += BATCH) {
			const batch = files.slice(i, i + BATCH);
			const pages = await Promise.all(batch.map((f) => readFile(f, 'utf8')));
			pages.forEach((html, j) => {
				const hits = html.match(BARE_DETAIL);
				if (hits)
					offenders.push(`${batch[j].replace(BUILD, '')}: ${[...new Set(hits)].join(', ')}`);
			});
		}
		expect(offenders).toEqual([]);
	});
});
