import { beforeEach, describe, expect, it, vi } from 'vitest';
import { EMPTY_INDEX_DATA, INDEX_COVERS, type ForIndexData } from '#lib/forIndex.ts';
import { FOR_LINKS, FOR_LOCALES } from '#lib/forLinks.ts';
import { FOR_PAGES_BY_LOCALE } from '#lib/forPages.ts';
import type { BookSummary } from '#lib/library-public.ts';

/**
 * The /for/ index's two halves of one contract, as the group pages'
 * (forLoad.test.ts): the endpoint writes the book count and each group's first
 * covers at build time, and the index load reads them — loudly while
 * building, quietly at runtime.
 */
const env = vi.hoisted(() => ({ building: false }));
vi.mock('$app/env', () => ({
	browser: true,
	dev: false,
	version: 'test',
	get building() {
		return env.building;
	}
}));
const api = vi.hoisted(() => ({
	listBooks: vi.fn(),
	listPlans: vi.fn(),
	getAudienceShelf: vi.fn(),
	getBook: vi.fn(),
	getSermon: vi.fn(),
	listSermons: vi.fn(),
	listAuthors: vi.fn(),
	getQuotePage: vi.fn()
}));
vi.mock('#lib/library-public.ts', async (orig) => ({
	...(await orig<typeof import('#lib/library-public.ts')>()),
	...api
}));

const { load } = await import('./for/+page');
const { GET } = await import('./for-shelves/index.json/+server');
const { GET: GET_LOCALE } = await import('./for-shelves/[locale]/index.json/+server');

const SNAPSHOT: ForIndexData = {
	books: 12,
	covers: { churches: [] },
	sections: { churches: ['plans'] }
};
const run = (fetch: typeof globalThis.fetch) =>
	(load as unknown as (e: { fetch: typeof fetch }) => Promise<{ index: ForIndexData }>)({ fetch });

describe('/for/ index load', () => {
	beforeEach(() => {
		env.building = false;
	});

	it('reads the snapshot', async () => {
		const fetch = vi.fn(async () => Response.json(SNAPSHOT));
		expect((await run(fetch)).index).toEqual(SNAPSHOT);
		expect(fetch).toHaveBeenCalledWith('/for-shelves/index.json');
	});

	it('shows the cards without covers at runtime — a 404, or the SPA shell answering 200', async () => {
		expect((await run(async () => new Response('', { status: 404 }))).index).toEqual(
			EMPTY_INDEX_DATA
		);
		expect((await run(async () => new Response('<!doctype html>'))).index).toEqual(
			EMPTY_INDEX_DATA
		);
	});

	it('fails the build rather than prerender without the snapshot', async () => {
		env.building = true;
		await expect(run(async () => new Response('', { status: 500 }))).rejects.toThrow(/500/);
	});
});

describe('/for/ index endpoint', () => {
	const book = (slug: string, language = 'en') =>
		({
			slug,
			language,
			title: slug,
			author: { slug: 'a', name: 'A', birth_year: null }
		}) as unknown as BookSummary;

	beforeEach(() => {
		env.building = false;
		// Only the churches page's plans are published; no guides, no files for
		// an offline pack, no sermons — so no page may claim those sections.
		const churches = FOR_PAGES_BY_LOCALE.en.find((p) => p.slug === 'churches')!;
		api.listPlans.mockResolvedValue(churches.plans.map((slug) => ({ slug })));
		api.getAudienceShelf.mockResolvedValue({ leader_guides: [] });
		api.getBook.mockImplementation(async (slug: string) => ({
			...book(slug),
			pdf_url: '',
			epub_url: ''
		}));
		api.listSermons.mockResolvedValue([]);
		api.getSermon.mockResolvedValue(null);
		api.listAuthors.mockResolvedValue([]);
		api.getQuotePage.mockRejectedValue(new Error('404'));
	});

	it("counts the language's books, fans each group's first shelf and names only the sections it shows", async () => {
		for (const locale of FOR_LOCALES) {
			const pages = FOR_PAGES_BY_LOCALE[locale];
			const picks = [...new Set(pages.flatMap((p) => p.shelves.flatMap((s) => s.picks)))];
			api.listBooks.mockResolvedValue(picks.map((s) => book(s, locale)));
			const res =
				locale === 'en'
					? await GET({ fetch } as unknown as Parameters<typeof GET>[0])
					: await GET_LOCALE({ params: { locale }, fetch } as unknown as Parameters<
							typeof GET_LOCALE
						>[0]);
			const got = (await res.json()) as ForIndexData;
			expect(got.books).toBe(picks.length);
			expect(Object.keys(got.covers).length).toBe(pages.length);
			for (const p of pages) {
				expect(got.covers[p.slug].map((b) => b.slug)).toEqual(
					p.shelves[0].picks.slice(0, INDEX_COVERS)
				);
				expect(got.sections[p.slug]).not.toContain('guides');
				expect(got.sections[p.slug]).not.toContain('offline');
				expect(got.sections[p.slug]).not.toContain('series');
			}
			if (locale === 'en') expect(got.sections.churches).toContain('plans');
		}
		expect(FOR_LINKS.length).toBeGreaterThan(0);
	});

	it('404s English under a language prefix, and an unknown language', async () => {
		for (const locale of ['en', 'xx'])
			await expect(
				GET_LOCALE({ params: { locale }, fetch } as unknown as Parameters<typeof GET_LOCALE>[0])
			).rejects.toMatchObject({ status: 404 });
	});
});
