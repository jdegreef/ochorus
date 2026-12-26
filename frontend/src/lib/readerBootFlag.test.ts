import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { READER_PREFS_KEY, WIDE_SCREEN_MIN } from './readerPrefs.svelte';
import { EARLY_RESUME_JS } from './earlyResume';

/**
 * app.html's boot script flags, before first paint, a chapter that will open
 * in page mode (`data-reader-paged`), so app.css holds the prerendered
 * scrolling column back until the chapter has mounted instead of painting it
 * narrow and snapping it to the two-column spread. And a search page opened on
 * a query (`data-search-q`), so its type tabs' row is held from the start.
 * Run those lines of the real script against this test's location and storage.
 */
const html = readFileSync(join(process.cwd(), 'src/app.html'), 'utf-8');
const reader =
	/try \{\s*\/\/ A chapter that will open in page mode[\s\S]*?\} catch \(e\) \{\}/.exec(html)?.[0];
const search =
	/\/\/ A search page opened on a query[\s\S]*?setAttribute\('data-search-q', ''\);/.exec(
		html
	)?.[0];
const css = readFileSync(join(process.cwd(), 'src/app.css'), 'utf-8');

const root = () => document.documentElement;

function run(block: string | undefined, path: string, width = 1366): void {
	root().removeAttribute('data-reader-paged');
	root().removeAttribute('data-search-q');
	history.replaceState(null, '', path);
	Object.defineProperty(window, 'innerWidth', { configurable: true, value: width });
	new Function(block!)();
}

const paged = () => root().hasAttribute('data-reader-paged');
const searchQ = () => root().hasAttribute('data-search-q');

describe('the reader boot flag', () => {
	afterEach(() => {
		localStorage.clear();
		history.replaceState(null, '', '/');
	});

	it('is in app.html, reading the key and width readerPrefs uses', () => {
		expect(reader).toBeTruthy();
		expect(reader).toContain(`'${READER_PREFS_KEY}'`);
		expect(reader).toContain(`>= ${WIDE_SCREEN_MIN}`);
		// …and the chapter URLs earlyResume treats as chapters.
		const chapter = String.raw`\/books\/([^/]+)\/(?:modern\/)?(\d+|introduction|conclusion)\/?$`;
		expect(EARLY_RESUME_JS).toContain(chapter);
		expect(reader).toContain(chapter.replace('([^/]+)', '[^/]+'));
		expect(css).toContain(
			'html[data-reader-paged]:not([data-reader-ready]) article.reading-article'
		);
	});

	it('holds a wide screen that never chose (page mode is its default)', () => {
		run(reader, '/books/pilgrims-progress/1/');
		expect(paged()).toBe(true);
		run(reader, '/es/books/pilgrims-progress/modern/introduction');
		expect(paged()).toBe(true);
	});

	it('leaves a phone, a reader who chose scrolling, and other pages alone', () => {
		run(reader, '/books/pilgrims-progress/1/', 390);
		expect(paged()).toBe(false);
		localStorage.setItem(READER_PREFS_KEY, JSON.stringify({ paged: false }));
		run(reader, '/books/pilgrims-progress/1/');
		expect(paged()).toBe(false);
		localStorage.clear();
		run(reader, '/books/pilgrims-progress/');
		expect(paged()).toBe(false);
		run(reader, '/sermons/abiding-in-christ/');
		expect(paged()).toBe(false);
	});

	it('holds a phone whose reader chose page mode', () => {
		localStorage.setItem(READER_PREFS_KEY, JSON.stringify({ paged: true }));
		run(reader, '/books/pilgrims-progress/3/', 390);
		expect(paged()).toBe(true);
	});

	it('survives unreadable prefs', () => {
		localStorage.setItem(READER_PREFS_KEY, '{not json');
		expect(() => run(reader, '/books/pilgrims-progress/1/')).not.toThrow();
	});
});

describe('the search boot flag', () => {
	afterEach(() => history.replaceState(null, '', '/'));

	it('marks a search page opened on a query, in any locale', () => {
		expect(search).toBeTruthy();
		run(search, '/search?q=faith');
		expect(searchQ()).toBe(true);
		run(search, '/sw/search/?type=books&q=imani');
		expect(searchQ()).toBe(true);
	});

	it('leaves an empty search and other pages alone', () => {
		run(search, '/search');
		expect(searchQ()).toBe(false);
		run(search, '/search?q=');
		expect(searchQ()).toBe(false);
		run(search, '/books?q=faith');
		expect(searchQ()).toBe(false);
		run(search, '/search?scope=book:pilgrims-progress&q=faith');
		expect(searchQ()).toBe(false);
	});
});
