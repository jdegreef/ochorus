import { afterEach, beforeEach, describe, it, expect, vi } from 'vitest';
import { coverVariants } from './coverArt';
import { offlineBooks } from './offlineBooks.svelte';
import { savedChapters } from './offlinePartial';
import { preloaded, setPreloadFails } from '../test/app-navigation';

const KEY = 'ochorus:offline-books';

beforeEach(() => localStorage.clear());

/** Absolute form of a URL, the shape a Request carries. */
const abs = (u: string) => new URL(u, 'https://api.test').href;

/**
 * A minimal Cache API over a set of URLs. jsdom has none, and `remove()` bails
 * before touching storage without one — so the deletion behaviour under test
 * here (which entries go, which stay) is unreachable otherwise.
 */
function fakeCaches(urls: string[]): Set<string> {
	const store = new Set(urls.map(abs));
	const cache = {
		keys: async () => [...store].map((u) => new Request(u)),
		delete: async (req: Request | string) => store.delete(abs(typeof req === 'string' ? req : req.url)),
		put: async () => {},
		match: async () => undefined
	};
	vi.stubGlobal('caches', { open: async () => cache });
	return store;
}

afterEach(() => vi.unstubAllGlobals());


describe('offlineBooks tracking', () => {
	it('is supported on the website wherever the Cache API is', () => {
		expect(offlineBooks.supported).toBe(false); // jsdom has no Cache API
		fakeCaches([]);
		expect(offlineBooks.supported).toBe(true);
	});

	it('is empty on a fresh device', () => {
		expect(offlineBooks.list()).toEqual([]);
		expect(offlineBooks.has('godliness', 'en')).toBe(false);
	});

	it('reflects the stored metadata, newest first', () => {
		localStorage.setItem(
			KEY,
			JSON.stringify([
				{ slug: 'a', title: 'A', author: 'X', coverUrl: '', language: 'en', chapterCount: 3, at: 100 },
				{ slug: 'b', title: 'B', author: 'Y', coverUrl: '', language: 'en', chapterCount: 5, at: 200 }
			])
		);
		expect(offlineBooks.list().map((b) => b.slug)).toEqual(['b', 'a']);
		expect(offlineBooks.has('a', 'en')).toBe(true);
		expect(offlineBooks.has('c', 'en')).toBe(false);
	});

	it('download is a no-op without the Cache API (jsdom has none)', async () => {
		const ok = await offlineBooks.download({
			slug: 'godliness',
			title: 'Godliness',
			language: 'en',
			cover_url: '',
			author: { name: 'Catherine Booth' },
			chapters: [{ order: 1 }, { order: 2 }]
		});
		expect(ok).toBe(false);
		expect(offlineBooks.has('godliness', 'en')).toBe(false);
	});

	it('download fails quietly where the Cache API exists but refuses to open', async () => {
		// A private window or blocked storage: `caches` is there, `open` throws
		// (Sentry OCHORUS-WEB-12). BookDownloadMenu does not await the download,
		// so a throw here was an unhandled rejection.
		vi.stubGlobal('caches', {
			open: async () => {
				throw new DOMException('breaks the security policy', 'SecurityError');
			}
		});
		const ok = await offlineBooks.download({
			slug: 'godliness',
			title: 'Godliness',
			language: 'en',
			cover_url: '',
			author: { name: 'Catherine Booth' },
			chapters: [{ order: 1 }]
		});
		expect(ok).toBe(false);
		expect(offlineBooks.has('godliness', 'en')).toBe(false);
		expect(offlineBooks.active).toBeNull();
	});

	it('downloads the cover files the browser will actually ask for', () => {
		// `BookCover` requests a variant through srcset and never the original, so
		// a download that cached `cover_url` alone put nothing in the durable cache
		// that a render would hit — the variant landed in the versioned cache
		// instead, which the service worker drops on the next deploy, and the book
		// lost its cover offline. jsdom has no Cache API, so this pins the URL set
		// the download derives rather than the fetches.
		expect(coverVariants('/covers/godliness.jpg')).toEqual([
			'/covers/godliness-320.webp',
			'/covers/godliness-640.webp'
		]);
		expect(coverVariants('/covers/all-of-grace.svg')).toEqual([]);
	});
});

describe('a download is one book in one language (#1073)', () => {
	// Every cached URL already carried `?language=`, so the BYTES were always
	// per-language. Only the tracking matched on slug alone — which made the UI
	// claim a book was available offline in a language whose chapters were
	// never cached, a lie the reader could only discover once offline and could
	// not then fix.
	const entry = (slug: string, language: string, extra = {}) => ({
		slug,
		title: 'Humility',
		author: 'Andrew Murray',
		coverUrl: `/covers/${slug}.jpg`,
		language,
		chapterCount: 3,
		at: 100,
		...extra
	});

	it('does not report the Spanish edition as downloaded when English is', () => {
		localStorage.setItem(KEY, JSON.stringify([entry('humility', 'en')]));
		expect(offlineBooks.has('humility', 'en')).toBe(true);
		expect(offlineBooks.has('humility', 'es')).toBe(false);
	});

	it('tracks both editions of one book independently', () => {
		localStorage.setItem(
			KEY,
			JSON.stringify([entry('humility', 'en'), entry('humility', 'es', { at: 200 })])
		);
		expect(offlineBooks.list()).toHaveLength(2);
		expect(offlineBooks.has('humility', 'en')).toBe(true);
		expect(offlineBooks.has('humility', 'es')).toBe(true);
	});

	it('removing one edition leaves the other tracked', async () => {
		localStorage.setItem(
			KEY,
			JSON.stringify([entry('humility', 'en'), entry('humility', 'es', { at: 200 })])
		);
		fakeCaches([]);
		await offlineBooks.remove('humility', 'en');
		expect(offlineBooks.has('humility', 'en')).toBe(false);
		expect(offlineBooks.has('humility', 'es')).toBe(true);
		expect(offlineBooks.list()).toHaveLength(1);
	});

	it('leaves an unrelated book alone', async () => {
		localStorage.setItem(
			KEY,
			JSON.stringify([entry('humility', 'en'), entry('godliness', 'en', { at: 200 })])
		);
		fakeCaches([]);
		await offlineBooks.remove('humility', 'en');
		expect(offlineBooks.list().map((b) => b.slug)).toEqual(['godliness']);
	});

	it('deletes only the removed edition’s cached chapters', async () => {
		localStorage.setItem(
			KEY,
			JSON.stringify([entry('humility', 'en'), entry('humility', 'es', { at: 200 })])
		);
		const store = fakeCaches([
			'https://api.test/api/library/books/humility/?language=en',
			'https://api.test/api/library/books/humility/chapters/1/?language=en',
			'https://api.test/api/library/books/humility/?language=es',
			'https://api.test/api/library/books/humility/chapters/1/?language=es'
		]);

		await offlineBooks.remove('humility', 'en');

		// Matching the path alone would have taken the Spanish chapters with it,
		// leaving that edition tracked as downloaded with nothing behind it.
		expect([...store].every((u) => u.includes('language=es'))).toBe(true);
		expect(store.size).toBe(2);
	});

	it('keeps a cover the remaining edition still wears', async () => {
		// A wordless ground under /covers/art/ serves every language, so two
		// editions can share one file (see CLAUDE.md). Deleting it with the first
		// removal would blank the edition still downloaded.
		const shared = '/covers/art/humility.jpg';
		localStorage.setItem(
			KEY,
			JSON.stringify([
				entry('humility', 'en', { coverUrl: shared }),
				entry('humility', 'es', { coverUrl: shared, at: 200 })
			])
		);
		const store = fakeCaches([abs(shared)]);

		await offlineBooks.remove('humility', 'en');
		expect(store.has(abs(shared))).toBe(true);

		// Once the last edition wearing it goes, so does the file.
		await offlineBooks.remove('humility', 'es');
		expect(store.has(abs(shared))).toBe(false);
	});
});

describe('a download brings the code that renders it (#1140)', () => {
	// `PRECACHE` holds only the entry chunks, so the chapter route's own module
	// is fetched the first time a chapter is opened. A reader who downloaded a
	// book without ever opening one had its text and none of the code that draws
	// it — offline, the worker served the SPA shell correctly and the shell then
	// 500'd on a module it had never seen.
	const book = {
		slug: 'godliness',
		title: 'Godliness',
		language: 'en',
		cover_url: '',
		author: { name: 'Catherine Booth' },
		chapters: [{ order: 3 }, { order: 4 }]
	};

	beforeEach(() => {
		preloaded.length = 0;
		vi.stubGlobal('fetch', async () => new Response('{}', { status: 200 }));
		Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
	});

	it('preloads the chapter route’s module', async () => {
		fakeCaches([]);
		const ok = await offlineBooks.download(book);

		expect(ok).toBe(true);
		// A concrete path matching `/books/[slug]/[order]`, with the trailing
		// slash the route declares.
		expect(preloaded).toEqual(['/books/godliness/3/']);
	});

	it('still records the download when the preload fails', async () => {
		// The module is a bonus: the chapters are already cached by that point,
		// so a failure there must not lose the download.
		fakeCaches([]);
		setPreloadFails(true);
		const ok = await offlineBooks.download(book);
		setPreloadFails(false);

		expect(ok).toBe(true);
		expect(offlineBooks.has('godliness', 'en')).toBe(true);
	});

	it('asks for nothing when the book has no chapters', async () => {
		fakeCaches([]);
		await offlineBooks.download({ ...book, slug: 'empty', chapters: [] });
		expect(preloaded).toEqual([]);
	});
});

describe('a download says it is saved only when it is', () => {
	const book = {
		slug: 'godliness',
		title: 'Godliness',
		language: 'en',
		cover_url: '',
		author: { name: 'Catherine Booth' },
		chapters: [{ order: 1 }, { order: 2 }, { order: 3 }]
	};
	/** A cache that really stores, and refuses the URLs `full` matches. */
	function workingCache(full: (url: string) => boolean) {
		const store = new Set<string>();
		vi.stubGlobal('caches', {
			open: async () => ({
				keys: async () => [...store].map((u) => new Request(u)),
				delete: async (req: Request | string) =>
					store.delete(abs(typeof req === 'string' ? req : req.url)),
				put: async (url: string) => {
					if (full(url)) throw new DOMException('full', 'QuotaExceededError');
					store.add(abs(url));
				},
				match: async (url: string) => (store.has(abs(url)) ? new Response('{}') : undefined)
			})
		});
		return store;
	}

	beforeEach(() => {
		vi.stubGlobal('fetch', async () => new Response('{}', { status: 200 }));
		Object.defineProperty(navigator, 'onLine', { value: true, configurable: true });
	});

	it('is not saved, or listed, when storage refused everything', async () => {
		workingCache(() => true);
		expect(await offlineBooks.download(book)).toBe(false);
		expect(offlineBooks.has('godliness', 'en')).toBe(false);
		expect(offlineBooks.list()).toEqual([]);
	});

	it('is partial when a chapter failed, and a second download completes it', async () => {
		let failing = true;
		workingCache((u) => failing && u.includes('/chapters/2/'));
		expect(await offlineBooks.download(book)).toBe(false);
		expect(offlineBooks.has('godliness', 'en')).toBe(false);
		expect(savedChapters(offlineBooks.entry('godliness', 'en')!)).toBe(2);

		failing = false;
		expect(await offlineBooks.download(book)).toBe(true);
		expect(offlineBooks.has('godliness', 'en')).toBe(true);
	});

	it('keeps a complete book complete when a repeat download loses the network', async () => {
		workingCache(() => false);
		await offlineBooks.download(book);
		vi.stubGlobal('fetch', async () => Promise.reject(new TypeError('offline')));
		expect(await offlineBooks.download(book)).toBe(true);
	});

	it('verify corrects an entry whose chapters are gone', async () => {
		const store = workingCache(() => false);
		await offlineBooks.download(book);
		await offlineBooks.verify('godliness', 'en');
		expect(offlineBooks.has('godliness', 'en')).toBe(true);

		store.delete([...store].find((u) => u.includes('/chapters/3/'))!);
		await offlineBooks.verify('godliness', 'en');
		expect(offlineBooks.entry('godliness', 'en')?.missing).toBe(1);
		expect(offlineBooks.has('godliness', 'en')).toBe(false);
	});
});
