/**
 * The split sitemap's invariants.
 *
 * Not "does it emit XML" — the things that would break QUIETLY. A per-locale
 * child that dropped its `hreflang` alternates, a section that claimed URLs in
 * the wrong locale, or an unknown section resolving to something instead of
 * nothing all still produce a valid-looking sitemap, and Search Console would
 * be weeks reporting the damage.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { BIBLE_CHAPTERS_INDEXED } from '#lib/seo.ts';
import {
	loc,
	resetSitemapData,
	sectionEntries,
	sectionLocale,
	sections,
	sitemapData,
	urlXml,
	urlsetXml,
	SCRIPTURE_SITEMAP_FLOOR
} from './sitemap';
import type { Entry, SitemapData } from './sitemap';

// `build()` reads the live catalogue; drive it with an empty API surface so the
// only rows it sees are the scripture ones this suite cares about. Hoisted by
// vitest, so it governs `sitemapData()` everywhere in this file — harmless to
// the pure-function tests above, which never call it.
// Pinned, so the author test doesn't turn vacuous when the registry changes.
// English books, empty unless a test fills it (most cases want the Swahili-only
// library below); reset by each such test.
const english = vi.hoisted(() => ({ books: [] as unknown[] }));
// Whether the Swahili Humility was WRITTEN in Swahili (public_domain); an AI
// translation unless a test says so, reset by each such test.
const swahili = vi.hoisted(() => ({ original: false, bible: [] as unknown[] }));
// English sermons, empty unless a test fills it; reset by each such test.
const englishSermons = vi.hoisted(() => ({ rows: [] as unknown[] }));

vi.mock('#lib/advertised-locales.ts', () => ({
	ADVERTISED_LOCALES: ['en', 'es', 'sw'],
	UNADVERTISED_LOCALES: []
}));

vi.mock('#lib/library-public.ts', () => {
	const empty = async () => [];
	const author = (slug: string) => ({ slug, name: slug, photo_url: '', birth_year: null });
	return {
		MODERN_EDITION: 'en-modern',
		// The young readers' hub has something in English, Swahili and an
		// unadvertised locale; the teens' hub has nothing anywhere.
		listAudienceLanguages: async () => ({ young_readers: ['en', 'sw', 'xx'], teens: [] }),
		// The young readers' hub lists a leader's guide in English and Swahili;
		// the Swahili one is dated. Spanish (no hub there) is never asked.
		getAudienceShelf: async (audience: string, l = 'en') => {
			if (audience !== 'young_readers') throw new Error(`teens hub asked for ${l}`);
			if (l === 'es') throw new Error('asked for a locale the hub is not in');
			const pp = { slug: 'pilgrims-progress-children', updated_at: l === 'sw' ? '2026-09-20T00:00:00Z' : undefined };
			return { leader_guides: l === 'en' || l === 'sw' ? [pp] : [] };
		},
		// One article in English and Swahili, none in Spanish.
		listArticles: async (l = 'en') =>
			l === 'en'
				? [{ slug: 'how-to-pray', updated_at: '2026-09-01T00:00:00Z', topics: [{ slug: 'prayer', title: 'Prayer' }] }]
				: l === 'sw'
					? [{ slug: 'how-to-pray', updated_at: '2026-09-15T00:00:00Z', topics: [] }]
					: [],
		// Two writers with an English bio; Murray's Swahili presence is two
		// books (no bio there), enough to index his page there (#lib/thinPages).
		listAuthors: async (l = 'en') =>
			l === 'en' ? [{ ...author('andrew-murray'), bio: 'A life.' }, { ...author('e-m-bounds'), bio: 'A life.' }] : [],
		// Two Modern English editions — never listed while MODERN_EDITIONS_INDEXED is off.
		listBooks: async (l = 'en') =>
			l === 'en-modern'
				? [
						{ slug: 'humility', chapter_count: 2, updated_at: '2026-09-10T10:00:00Z', source_type: 'ai_translation' },
						{ slug: 'grace', chapter_count: 3, updated_at: '2026-09-10T10:00:00Z', source_type: 'ai_translation' }
					]
				: l === 'sw'
				? [
						{
							slug: 'humility',
							chapter_count: 2,
							author: author('andrew-murray'),
							updated_at: '2026-08-25T10:00:00Z',
							source_type: swahili.original ? 'public_domain' : 'ai_translation',
							topics: [{ slug: 'prayer', title: 'Maombi' }],
							series: { slug: 'rooted', title: 'Rooted', position: 1, total: 2 }
						},
						{
							slug: 'with-christ',
							author: author('andrew-murray'),
							updated_at: '2026-09-02T10:00:00Z',
							topics: [],
							series: null
						},
						...swahili.bible
					]
				: l === 'en'
					? english.books
					: [],
		// A place hub in English and Swahili, none in Spanish.
		listHubs: async (l = 'en') =>
			l === 'en' || l === 'sw'
				? [{ kind: 'place', slug: 'wales', region: null, members: ['andrew-murray'], name: 'Wales', label: 'Wales' }]
				: [],
		listPlans: async (l = 'en') =>
			l === 'sw' ? [{ slug: 'humility-in-12', covers: [{ slug: 'humility' }] }] : [],
		listQuoteAuthors: empty,
		listQuoteTopics: empty,
		listQuoteTopicPages: empty,
		// Swahili has the Bible series (and the hub); English and Spanish have none.
		listSeries: async (l = 'en') => (l === 'sw' ? [{ slug: 'rooted' }, { slug: 'the-bible' }] : []),
		listSermons: async (l = 'en') => (l === 'en' ? englishSermons.rows : []),
		// Indexable in Swahili; on the Spanish shelf but below the API's works
		// floor, so served there yet not advertised.
		listTopics: async (l = 'en') =>
			l === 'sw'
				? [{ slug: 'prayer', indexable: true }]
				: l === 'es'
					? [{ slug: 'prayer', indexable: false }]
					: [],
		// Pilgrim's Progress opens on Bunyan's apology; its story starts at 2.
		listStoryStarts: async (l = 'en') => (l === 'en' ? { 'pilgrims-progress': 2 } : {}),
		listScripturePages: async () => [
			{ book: 'romans', chapter: 8, verse: null, citing_count: 40 },
			{ book: 'jude', chapter: 1, verse: null, citing_count: 3 },
			{ book: 'romans', chapter: 8, verse: 28, citing_count: 12 },
			{ book: 'genesis', chapter: 1, verse: 26, citing_count: 5 }
		]
	};
});

const entry = (byLocale: Record<string, string>, lastmod?: string): Entry => ({
	byLocale: new Map(Object.entries(byLocale)),
	lastmod
});

const chapter = entry({ en: '/books/humility/1/', sw: '/books/humility/1/' });

const data = (over: Partial<SitemapData> = {}): SitemapData => ({
	pages: [],
	authors: [],
	books: [],
	sermons: [],
	scripture: [],
	quotes: [],
	glossary: [],
	articles: [],
	chapters: [],
	openings: [],
	modern: [],
	bible: [],
	guides: [],
	...over
});

describe('a per-locale child sitemap', () => {
	it('claims only that locale’s URLs', () => {
		const xml = urlXml(chapter, 'sw');
		expect(xml).toContain(`<loc>${loc('sw', '/books/humility/1/')}</loc>`);
		expect(xml).not.toContain(`<loc>${loc('en', '/books/humility/1/')}</loc>`);
	});

	it('still lists EVERY alternate on the URL it does claim', () => {
		// The split narrows which URLs a file claims, never the hreflang set each
		// one carries. Trimming the alternates to the file's own locale would
		// dismantle the multilingual signalling the split was supposed to leave
		// untouched — and the sitemap would still look perfectly well-formed.
		const xml = urlXml(chapter, 'sw');
		expect(xml).toContain(`hreflang="en" href="${loc('en', '/books/humility/1/')}"`);
		expect(xml).toContain(`hreflang="sw" href="${loc('sw', '/books/humility/1/')}"`);
		expect(xml).toContain(`hreflang="x-default" href="${loc('en', '/books/humility/1/')}"`);
	});

	it('emits nothing for an entry that has no row in that locale', () => {
		expect(urlXml(entry({ en: '/books/only-english/1/' }), 'sw')).toBe('');
	});

	it('leaves no blank line where a skipped entry would have been', () => {
		const xml = urlsetXml(
			[entry({ en: '/a/' }), entry({ sw: '/b/' }), entry({ en: '/c/' })],
			'en'
		);
		expect(xml).not.toMatch(/\n\n/);
		expect([...xml.matchAll(/<loc>/g)]).toHaveLength(2);
	});
});

describe('images', () => {
	const withImages = (): Entry => ({
		byLocale: new Map([
			['en', '/books/x/'],
			['sw', '/books/x/']
		]),
		images: new Map([
			['en', 'https://ochorus.com/covers/x.png'],
			['sw', 'https://ochorus.com/covers/sw/x.png']
		])
	});

	it('puts each edition’s image on its own locale’s row only', () => {
		// The Swahili page is about the Swahili cover; claiming the English card
		// for it would tell an image index the wrong title belongs to the page.
		const sw = urlXml(withImages(), 'sw');
		expect(sw).toContain('<image:loc>https://ochorus.com/covers/sw/x.png</image:loc>');
		expect(sw).not.toContain('/covers/x.png');
		expect(urlXml(withImages()).match(/<image:image>/g)).toHaveLength(2);
	});

	it('emits no image element for a row that has none', () => {
		expect(urlXml(entry({ en: '/books/y/' }))).not.toContain('image:');
	});

	it('declares the image namespace the rows use', () => {
		expect(urlsetXml([withImages()])).toContain(
			'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"'
		);
	});

	it('escapes an ampersand rather than ending the document', () => {
		const e = withImages();
		e.images!.set('en', 'https://cdn.example/x.png?a=1&b=2');
		expect(urlXml(e, 'en')).toContain('?a=1&amp;b=2');
	});
});

describe('urlXml without a locale filter', () => {
	it('emits one row per locale, as the flat sitemap did', () => {
		expect([...urlXml(chapter).matchAll(/<loc>/g)]).toHaveLength(2);
	});

	it('carries lastmod as a bare date when there is one, and omits it otherwise', () => {
		expect(
			urlXml(entry({ en: '/books/x/' }, '2026-08-25T19:55:13Z'))
		).toContain('<lastmod>2026-08-25</lastmod>');
		expect(urlXml(entry({ en: '/books/x/' }))).not.toContain('<lastmod>');
	});
});

describe('sections', () => {
	it('does not advertise chapters in ANY locale', () => {
		// Chapters were pulled from the advertised set (a large "Discovered –
		// currently not indexed" pile — see sections()). The index links only the
		// per-type children below, so no `chapters-<locale>` child — for any
		// locale — is enumerated, prerendered, or submitted to Google.
		expect(sections().some((s) => s.startsWith('chapters-'))).toBe(false);
	});

	it('advertises only each edition’s opening chapter, in one chapters child', () => {
		// The one chapter per book that came back (see sections()): not the full
		// per-locale set, which stays unlisted.
		expect(sections()).toContain('chapters');
		const d = data({ chapters: [chapter, entry({ en: '/books/humility/2/' })], openings: [chapter] });
		expect(sectionEntries(d, 'chapters')).toEqual([chapter]);
		expect(sectionLocale('chapters')).toBeUndefined();
	});

	// The per-locale chapter machinery is kept INTACT so a restore is one line
	// (re-add the `chapters-${l}` spread to sections()). These two guard that it
	// still resolves — a `chapters-<locale>` section still maps to its locale and
	// still selects the chapters that locale has — so the reversal stays cheap.
	it('still resolves a chapter section to that locale, and a type section to none', () => {
		expect(sectionLocale('chapters-sw')).toBe('sw');
		expect(sectionLocale('modern')).toBeUndefined();
	});

	it('still selects only the chapters a locale actually has', () => {
		const d = data({ chapters: [chapter, entry({ en: '/books/solo/1/' })] });
		expect(sectionEntries(d, 'chapters-sw')).toHaveLength(1);
		expect(sectionEntries(d, 'chapters-en')).toHaveLength(2);
	});

	it('refuses an unknown section rather than serving an empty one', () => {
		// The route 404s on null. An empty `<urlset>` would be a 200 that
		// Search Console could accept and index as a valid, contentless sitemap.
		expect(sectionEntries(data(), 'chapters-zz')).toBeNull();
		expect(sectionEntries(data(), 'nonsense')).toBeNull();
	});

	it('gives the Modern English edition its own section, carrying only English', () => {
		const d = data({ modern: [entry({ en: '/books/humility/modern/1/' })] });
		expect(sections()).toContain('modern');
		expect(sectionEntries(d, 'modern')).toHaveLength(1);
		expect(sectionLocale('modern')).toBeUndefined();
	});

	it('splits books, the Bible, sermons and authors into one child per language', () => {
		// Search Console reports indexing per sitemap: a mixed-language child
		// can't say whether the Spanish shelf is indexing.
		for (const type of ['books', 'bible', 'sermons', 'authors']) {
			expect(sections()).not.toContain(type);
			// The Bible's children are listed only while its chapters are indexed.
			const listed = type !== 'bible' || BIBLE_CHAPTERS_INDEXED;
			for (const l of ['en', 'es', 'sw']) expect(sections().includes(`${type}-${l}`)).toBe(listed);
		}
		const both = entry({ en: '/books/psalms/23/', sw: '/books/psalms/23/' });
		const d = data({ bible: [both, entry({ en: '/books/psalms/24/' })] });
		expect(sectionEntries(d, 'bible-en')).toHaveLength(2);
		expect(sectionEntries(d, 'bible-sw')).toEqual([both]);
		expect(sectionEntries(d, 'bible-es')).toEqual([]);
		expect(sectionLocale('bible-sw')).toBe('sw');
		expect(sectionLocale('books-es')).toBe('es');
	});

	it('claims only its own language’s URLs but keeps every alternate', () => {
		const both = entry({ en: '/books/humility/', sw: '/books/humility/' });
		const xml = urlsetXml([both], sectionLocale('books-sw'));
		expect([...xml.matchAll(/<loc>/g)]).toHaveLength(1);
		expect(xml).toContain(`<loc>${loc('sw', '/books/humility/')}</loc>`);
		expect(xml).toContain('hreflang="en"');
	});

	it('refuses a per-language child for a language that is not advertised', () => {
		expect(sectionEntries(data(), 'books-zz')).toBeNull();
	});

	it('gives the leader’s guides their own section', () => {
		const d = data({ guides: [entry({ en: '/books/pilgrims-progress-children/guide/' })] });
		expect(sections()).toContain('guides');
		expect(sectionEntries(d, 'guides')).toHaveLength(1);
		expect(sectionLocale('guides')).toBeUndefined();
	});

	it('gives the scripture graph its own section, carrying only English', () => {
		// These pages exist in English alone (citations parse against English book
		// names), so a second locale here would be a false alternate.
		const d = data({ scripture: [entry({ en: '/scripture/romans/8/' })] });
		expect(sectionEntries(d, 'scripture')).toHaveLength(1);
		expect(sections()).toContain('scripture');
		expect(urlXml(d.scripture[0])).not.toContain('hreflang="sw"');
	});

	it('gives the glossary its own section, carrying only English', () => {
		const d = data({ glossary: [entry({ en: '/glossary/wherefore/' })] });
		expect(sections()).toContain('glossary');
		expect(sectionEntries(d, 'glossary')).toHaveLength(1);
		expect(urlXml(d.glossary[0])).not.toContain('hreflang="sw"');
	});

	it('routes topics and plans into pages, so no section goes unserved', () => {
		// Every entry `build()` produces has to reach exactly one section; a type
		// that reached none would vanish from the sitemap without any error.
		const d = data({ pages: [entry({ en: '/topics/prayer/' })] });
		expect(sectionEntries(d, 'pages')).toHaveLength(1);
	});

	it('gives the articles their own section, carrying only English', () => {
		// The Articles hub, each article and each topic shelf get their own child
		// (not folded into pages) so Search Console reports them on their own line.
		// English only, like the quotes and scripture shelves.
		const d = data({ articles: [entry({ en: '/articles/prayer/' })] });
		expect(sections()).toContain('articles');
		expect(sectionEntries(d, 'articles')).toHaveLength(1);
		expect(urlXml(d.articles[0])).not.toContain('hreflang="sw"');
	});
});

describe('build() scripture entries', () => {
	// The verse-level trim lives in build(), which the injected-data tests above
	// never touch — so it needs a test that actually runs build(). Re-advertising
	// the ~557 thin verse pages is exactly the kind of change that would pass
	// every other check and only surface as a fresh "Discovered – currently not
	// indexed" pile in Search Console weeks later.
	beforeEach(() => resetSitemapData());

	it('advertises the hub and chapter-level pages but not verse-level ones', async () => {
		const { scripture } = await sitemapData();
		const urls = scripture.map((e) => e.byLocale.get('en'));
		expect(urls).toContain('/scripture/');
		expect(urls).toContain('/scripture/romans/8/');
		// Verse pages stay prerendered and crawlable (their own route entry
		// generator + the chapter page's verse links) — just not advertised here.
		expect(urls).not.toContain('/scripture/romans/8/28/');
		expect(urls).not.toContain('/scripture/genesis/1/26/');
	});

	it('does not advertise a chapter page below the sitemap floor', async () => {
		const { scripture } = await sitemapData();
		const urls = scripture.map((e) => e.byLocale.get('en'));
		expect(SCRIPTURE_SITEMAP_FLOOR).toBeGreaterThan(3);
		// Three citing passages clears the API's build floor, so the page
		// exists — it is just not promised.
		expect(urls).not.toContain('/scripture/jude/1/');
	});
});

describe('build() chapter entries', () => {
	beforeEach(() => resetSitemapData());

	it('advertises no translated chapter', async () => {
		// The mock's only books are Swahili, so an English-only rule leaves both
		// chapter lists empty — a Swahili chapter here is the regression.
		const { chapters, openings } = await sitemapData();
		expect(chapters).toEqual([]);
		expect(openings).toEqual([]);
	});

	it('advertises a non-English edition’s chapters when it was written in that language', async () => {
		swahili.original = true;
		try {
			const { chapters, openings } = await sitemapData();
			expect(openings.map((e) => [...e.byLocale])).toEqual([[['sw', '/books/humility/1/']]]);
			expect(openings[0].lastmods?.get('sw')).toBe('2026-08-25T10:00:00Z');
			// Only that edition: the other Swahili book is an AI translation.
			expect(chapters.map((e) => [...e.byLocale])).toEqual([
				[['sw', '/books/humility/1/']],
				[['sw', '/books/humility/2/']]
			]);
		} finally {
			swahili.original = false;
		}
	});

	it('advertises where an English book’s own text starts, past its front matter', async () => {
		english.books = [
			{ slug: 'pilgrims-progress', chapter_count: 3, series: null, topics: [], source_type: 'public_domain', author: { slug: 'john-bunyan', name: 'John Bunyan' } },
			{ slug: 'humility', chapter_count: 2, series: null, topics: [], source_type: 'public_domain', author: { slug: 'andrew-murray', name: 'Andrew Murray' } }
		];
		resetSitemapData();
		try {
			const { openings } = await sitemapData();
			expect(openings.map((e) => e.byLocale.get('en'))).toEqual([
				'/books/pilgrims-progress/2/',
				'/books/humility/1/'
			]);
		} finally {
			english.books = [];
			resetSitemapData();
		}
	});

	it('lists no Modern English chapter while MODERN_EDITIONS_INDEXED is off', async () => {
		// AI-rewritten text, held to the same rule as an AI translation's chapters.
		const { modern } = await sitemapData();
		expect(modern).toEqual([]);
	});

	it('lists every chapter of a Bible book past its opening, and no other book’s', async () => {
		const bible = { slug: 'the-bible', title: 'The Bible', position: 19, total: 66 };
		english.books = [
			{ slug: 'psalms', chapter_count: 3, series: bible, updated_at: '2026-11-01T00:00:00Z', topics: [], author: { slug: 'open-word-bible', name: 'Open Word Bible' } },
			{ slug: 'humility', chapter_count: 2, series: null, topics: [], author: { slug: 'andrew-murray', name: 'Andrew Murray' } }
		];
		resetSitemapData();
		try {
			const { bible: listed, openings } = await sitemapData();
			expect(listed.map((e) => [...e.byLocale])).toEqual([
				[['en', '/books/psalms/1/']],
				[['en', '/books/psalms/2/']]
			]);
			expect(listed[0].lastmods?.get('en')).toBe('2026-11-01T00:00:00Z');
			// The opening is listed once, under chapters, not again here.
			expect(openings.map((e) => e.byLocale.get('en'))).toContain('/books/psalms/introduction/');
		} finally {
			english.books = [];
			resetSitemapData();
		}
	});

	it('lists a translated Bible’s chapters though the edition is an AI translation, but not its introduction', async () => {
		// Past the introduction a Bible chapter is the Open Word Bible's own text
		// in that language, not an AI translation, so the review gate that keeps
		// other translated chapters out doesn't apply. The AI-written introduction
		// (chapter 1) stays gated.
		const bible = { slug: 'the-bible', title: 'Biblia', position: 19, total: 66 };
		swahili.bible = [
			{ slug: 'psalms', chapter_count: 3, series: bible, source_type: 'ai_translation', updated_at: '2026-11-02T00:00:00Z', topics: [], author: { slug: 'open-word-bible', name: 'Open Word Bible' } }
		];
		resetSitemapData();
		try {
			const { bible: listed, openings } = await sitemapData();
			expect(listed.map((e) => [...e.byLocale])).toEqual([
				[['sw', '/books/psalms/1/']],
				[['sw', '/books/psalms/2/']]
			]);
			expect(listed[0].lastmods?.get('sw')).toBe('2026-11-02T00:00:00Z');
			expect(openings).toEqual([]);
		} finally {
			swahili.bible = [];
			resetSitemapData();
		}
	});

	it('leaves out a new translation held out of search, and drops it from its siblings’ alternates', async () => {
		const by = { slug: 'open-word-bible', name: 'Open Word Bible' };
		const bible = { slug: 'the-bible', title: 'Biblia', position: 19, total: 66 };
		const row = { slug: 'psalms', chapter_count: 2, series: bible, topics: [], author: by };
		english.books = [{ ...row, source_type: 'public_domain' }];
		swahili.bible = [{ ...row, source_type: 'ai_translation', search_held: true }];
		resetSitemapData();
		try {
			const { books, bible: listed } = await sitemapData();
			const psalms = books.filter((e) => [...e.byLocale.values()].includes('/books/psalms/'));
			expect(psalms.map((e) => [...e.byLocale.keys()])).toEqual([['en']]);
			expect(listed.flatMap((e) => [...e.byLocale.keys()])).not.toContain('sw');
			// An edition with no hold is listed as before.
			expect(books.some((e) => e.byLocale.get('sw') === '/books/humility/')).toBe(true);
		} finally {
			english.books = [];
			swahili.bible = [];
			resetSitemapData();
		}
	});

	it('lists each leader’s guide in the locales whose hub has it', async () => {
		// The mock throws for a hub/locale it has nothing in, so asking the
		// teens hub or Spanish would drop the row — the guide must still come
		// through from the locales that do have it.
		const { guides } = await sitemapData();
		expect(guides.map((e) => [...e.byLocale])).toEqual([
			[
				['en', '/books/pilgrims-progress-children/guide/'],
				['sw', '/books/pilgrims-progress-children/guide/']
			]
		]);
		expect([...(guides[0].lastmods ?? new Map())]).toEqual([['sw', '2026-09-20T00:00:00Z']]);
	});
});

describe('build() hub entries', () => {
	beforeEach(() => resetSitemapData());

	it('lists a hub only in the locales the API has it in, dated by its writers', async () => {
		const { pages } = await sitemapData();
		const hub = pages.find((e) => e.byLocale.get('en') === '/biographies/place/wales/');
		expect([...(hub?.byLocale.keys() ?? [])]).toEqual(['en', 'sw']);
		// Murray's newest Swahili book dates the Swahili page; English has none.
		expect(hub?.lastmods?.get('sw')).toBe('2026-09-02T10:00:00Z');
		expect(hub?.lastmods?.has('en')).toBe(false);
	});
});

describe('build() author entries', () => {
	beforeEach(() => resetSitemapData());

	const find = async (slug: string) =>
		(await sitemapData()).authors.find((e) =>
			[...e.byLocale.values()].includes(`/authors/${slug}/`)
		);

	it('advertises an author only in the locales where they have a bio or a work', async () => {
		expect([...(await find('andrew-murray'))!.byLocale.keys()]).toEqual(['en', 'sw']);
		expect([...(await find('e-m-bounds'))!.byLocale.keys()]).toEqual(['en']);
	});
});

describe('build() thin per-locale pages', () => {
	beforeEach(() => resetSitemapData());

	const page = async (path: string) =>
		(await sitemapData()).pages.find((e) => [...e.byLocale.values()].includes(path));

	it('advertises a topic only where it clears the works floor', async () => {
		expect([...(await page('/topics/prayer/'))!.byLocale.keys()]).toEqual(['sw']);
	});

	it('advertises an era only in the locales whose shelf has a writer in it', async () => {
		// Both mocked writers are undated (filed under modern) and on the
		// English shelf only — so the Spanish and Swahili era pages would be empty.
		expect([...(await page('/biographies/era/modern/'))!.byLocale.keys()]).toEqual(['en']);
		expect(await page('/biographies/era/contemporary/')).toBeUndefined();
		expect(await page('/biographies/era/puritans/')).toBeUndefined();
	});
});

describe('build() lastmod for pages without a date of their own', () => {
	// Each borrows the newest `updated_at` among the works it lists, in its own
	// locale — a lower bound, never an invented date (see `newest`).
	beforeEach(() => resetSitemapData());

	const page = async (path: string) =>
		(await sitemapData()).pages.find((e) => [...e.byLocale.values()].includes(path));
	const author = async (slug: string) =>
		(await sitemapData()).authors.find((e) =>
			[...e.byLocale.values()].includes(`/authors/${slug}/`)
		);

	it('dates a topic, a series and a plan by the works on them', async () => {
		expect((await page('/topics/prayer/'))?.lastmods?.get('sw')).toBe('2026-08-25T10:00:00Z');
		expect((await page('/series/rooted/'))?.lastmods?.get('sw')).toBe('2026-08-25T10:00:00Z');
		expect((await page('/plans/humility-in-12/'))?.lastmods?.get('sw')).toBe(
			'2026-08-25T10:00:00Z'
		);
	});

	it('dates an author and the book index by their newest work', async () => {
		expect((await author('andrew-murray'))?.lastmods?.get('sw')).toBe('2026-09-02T10:00:00Z');
		expect((await page('/books'))?.lastmods?.get('sw')).toBe('2026-09-02T10:00:00Z');
	});

	it("never dates one language's page by another language's change", async () => {
		// Every mocked work is Swahili: the English rows changed on no known date.
		expect((await page('/books'))?.lastmods?.has('en')).toBe(false);
		expect((await author('andrew-murray'))?.lastmods?.has('en')).toBe(false);
		const xml = urlXml((await page('/books'))!);
		expect(xml).toContain(`<loc>${loc('sw', '/books')}</loc>\n    <lastmod>2026-09-02</lastmod>`);
		expect(xml).not.toContain(`<loc>${loc('en', '/books')}</loc>\n    <lastmod>`);
	});

	it('leaves undated what lists no works', async () => {
		expect((await page('/about'))?.lastmods?.size).toBe(0);
		expect((await author('e-m-bounds'))?.lastmods?.size ?? 0).toBe(0);
	});

	it('never advertises /search or any other app-only path', async () => {
		expect(await page('/search')).toBeUndefined();
		expect(await page('/settings')).toBeUndefined();
	});
});

describe('build() the library A–Z', () => {
	beforeEach(() => resetSitemapData());

	it('advertises /authors/ in every advertised locale, dated by its books', async () => {
		const az = (await sitemapData()).pages.find((e) => e.byLocale.get('en') === '/authors/');
		expect([...az!.byLocale.keys()]).toEqual(['en', 'es', 'sw']);
		expect(az!.lastmods?.get('sw')).toBe('2026-09-02T10:00:00Z');
	});
});

describe('build() the young-reader hubs', () => {
	beforeEach(() => resetSitemapData());

	it('lists a hub in each advertised locale it has something in, and an empty one nowhere', async () => {
		const pages = (await sitemapData()).pages;
		const young = pages.find((e) => e.byLocale.get('en') === '/young-readers/');
		expect([...young!.byLocale.keys()]).toEqual(['en', 'sw']);
		expect(pages.some((e) => [...e.byLocale.values()].includes('/teens/'))).toBe(false);
	});
});

describe('build() translated articles', () => {
	beforeEach(() => resetSitemapData());

	const find = async (path: string) =>
		(await sitemapData()).articles.find((e) => [...e.byLocale.values()].includes(path));

	it('lists the hub only in the locales that have articles', async () => {
		const hub = await find('/articles/');
		expect([...hub!.byLocale.keys()]).toEqual(['en', 'sw']);
		expect(hub!.lastmods?.get('sw')).toBe('2026-09-15T00:00:00Z');
	});

	it('lists each article in every locale that has it, dated per edition', async () => {
		const a = await find('/articles/how-to-pray/');
		expect([...a!.byLocale.keys()]).toEqual(['en', 'sw']);
		expect(a!.lastmods?.get('en')).toBe('2026-09-01T00:00:00Z');
		expect(a!.lastmods?.get('sw')).toBe('2026-09-15T00:00:00Z');
		const xml = urlXml(a!);
		expect(xml).toContain(`<loc>${loc('sw', '/articles/how-to-pray/')}</loc>`);
		expect(xml).toContain('hreflang="sw"');
		expect(xml).not.toContain('hreflang="es"');
	});

	it('keeps topic shelves English-only', async () => {
		const shelf = await find('/articles/prayer/');
		expect([...shelf!.byLocale.keys()]).toEqual(['en']);
	});
});

describe('build() the Bible hub', () => {
	beforeEach(() => resetSitemapData());

	it('lists /bible/ only where the series has books AND the chrome links it', async () => {
		// The mock gives the series to Swahili alone. Swahili is in
		// BIBLE_LOCALES, so the hub and the pages it links are listed there;
		// Spanish is too, but has no Bible books (the page 404s), and English
		// has none in this mock either.
		const { pages } = await sitemapData();
		const at = (path: string) => pages.find((e) => [...e.byLocale.values()].includes(path));
		for (const path of ['/bible/', '/bible/story/', '/open-word-bible/'])
			expect([...at(path)!.byLocale.keys()], path).toEqual(['sw']);
	});

});

describe('build() sermons on a book of the Bible', () => {
	beforeEach(() => resetSitemapData());

	const sermon = (slug: string, order: number, updated_at: string) => ({
		slug,
		scripture_book_order: order,
		updated_at,
		topics: [],
		author: { slug: 'spurgeon', name: 'Spurgeon', photo_url: '' }
	});

	it('advertises a book’s page only where enough sermons preach from it, dated by the newest', async () => {
		englishSermons.rows = [
			sermon('a', 43, '2026-09-01T00:00:00Z'),
			sermon('b', 43, '2026-09-03T00:00:00Z'),
			sermon('c', 43, '2026-09-02T00:00:00Z'),
			sermon('d', 1, '2026-09-04T00:00:00Z'),
			sermon('e', 1, '2026-09-04T00:00:00Z')
		];
		try {
			const { sermons } = await sitemapData();
			const john = sermons.find((e) => e.byLocale.get('en') === '/sermons/on/john/');
			expect([...john!.byLocale.keys()]).toEqual(['en']);
			expect(john!.lastmods?.get('en')).toBe('2026-09-03T00:00:00Z');
			// Genesis has two: below the floor, so the route builds no page for it.
			expect(sermons.some((e) => e.byLocale.get('en') === '/sermons/on/genesis/')).toBe(false);
		} finally {
			englishSermons.rows = [];
		}
	});
});

describe('build() book hubs', () => {
	beforeEach(() => resetSitemapData());

	const book = (slug: string, author: string, birth: number) => ({
		slug,
		chapter_count: 1,
		updated_at: `2026-09-0${slug.length % 9}T00:00:00Z`,
		topics: [],
		series: null,
		author: { slug: author, name: author, photo_url: '', birth_year: birth }
	});

	it('advertises an era’s book page only where enough of its books, by two writers, are', async () => {
		english.books = [
			book('a', 'owen', 1616),
			book('bb', 'owen', 1616),
			book('ccc', 'baxter', 1615),
			book('dddd', 'baxter', 1615),
			book('e', 'murray', 1828)
		];
		try {
			const { pages } = await sitemapData();
			const find = (path: string) => pages.find((e) => [...e.byLocale.values()].includes(path));
			expect([...find('/books/era/puritans/')!.byLocale.keys()]).toEqual(['en']);
			expect(find('/books/era/puritans/')!.lastmods?.get('en')).toBe('2026-09-04T00:00:00Z');
			expect(find('/books/era/missionary/')).toBeUndefined();
		} finally {
			english.books = [];
		}
	});
});
