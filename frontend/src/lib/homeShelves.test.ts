import { describe, expect, it } from 'vitest';
import { deriveHomeShelves, HERO_SLUGS, hubCovers } from './homeShelves';
import { COVER_BOOK_KEYS, toCoverBook } from './library-public';
import { pickByDay } from './dailyPicks';
import type { AuthorBio, BookSummary, SermonSummary, TopicSummary } from './library-public';

const book = (slug: string, author: string, cover = `/covers/art/${slug}.jpg`) =>
	({ slug, title: slug, cover_url: cover, author: { slug: author, name: author } }) as BookSummary;
const author = (slug: string, book_count: number) =>
	({ slug, name: slug, book_count }) as AuthorBio;
const topic = (title: string, book_count: number, sermon_count = 0) =>
	({ slug: title, title, book_count, sermon_count }) as TopicSummary;

const books = Array.from({ length: 20 }, (_, i) => book(`b${i}`, `a${i % 10}`));
const lists = (over: Partial<Parameters<typeof deriveHomeShelves>[0]> = {}) => ({
	books,
	authors: Array.from({ length: 12 }, (_, i) => author(`a${i}`, i)),
	topics: Array.from({ length: 16 }, (_, i) => topic(`t${i}`, i)),
	sermons: [1, 2, 3].map((n) => ({ slug: `s${n}`, word_count: 0 }) as SermonSummary),
	...over
});

describe('deriveHomeShelves', () => {
	it('is a pure function of the lists and the day', () => {
		// The property the snapshot exists for: the same inputs give the same
		// six, so the prerendered HTML and its replay can never disagree.
		expect(deriveHomeShelves(lists(), 20000)).toEqual(deriveHomeShelves(lists(), 20000));
	});

	it('features six books by six different authors, never a plate cover', () => {
		// Authors a0–a2 wear only plate covers; seven authors remain to pick from.
		const plates = books.map((b, i) => (i % 10 < 3 ? { ...b, cover_url: `/covers/${b.slug}.svg` } : b));
		const { featured } = deriveHomeShelves(lists({ books: plates }), 20000);
		expect(featured).toHaveLength(6);
		expect(featured.every((b) => !b.cover_url.endsWith('.svg'))).toBe(true);
		expect(new Set(featured.map((b) => b.author.slug)).size).toBe(featured.length);
	});

	it('shows the eight most-published authors with a book, and the thirteen richest topics', () => {
		const { authors, topics } = deriveHomeShelves(lists(), 20000);
		expect(authors.map((a) => a.slug)).toEqual(['a11', 'a10', 'a9', 'a8', 'a7', 'a6', 'a5', 'a4']);
		// Thirteen: two full chip lines at the default page width (7 + 6).
		expect(topics.map((t) => t.title)).toEqual(Array.from({ length: 13 }, (_, i) => `t${15 - i}`));
	});

	it('carries only the fields the home page draws', () => {
		// The snapshot is inlined into every locale's front page, so a bio or a
		// topic's cover list riding along is weight on the critical path.
		const withExtras = lists({
			books: books.map((b) => ({ ...b, topics: [], created_at: 'x', author: { ...b.author, bio: 'long' } })),
			authors: lists().authors.map((a) => ({ ...a, bio: 'long', has_long_bio: true })),
			topics: lists().topics.map((t) => ({ ...t, description: 'long', covers: [] }))
		});
		const { featured, authors, topics } = deriveHomeShelves(withExtras, 20000);
		expect(Object.keys(featured[0])).not.toContain('topics');
		expect(Object.keys(featured[0])).not.toContain('created_at');
		expect(Object.keys(featured[0].author)).not.toContain('bio');
		expect(Object.keys(authors[0]).sort()).toEqual(['birth_year', 'book_count', 'death_year', 'name', 'photo_url', 'slug']);
		expect(Object.keys(topics[0]).sort()).toEqual(['book_count', 'sermon_count', 'slug', 'title']);
	});

	it('carries exactly the classified book fields — nothing unlisted rides along', () => {
		// Which fields ride is a compile-time choice (`EveryBookFieldClassified`
		// in library-public); at runtime, an unlisted extra is never inlined.
		const withExtra = lists({ books: books.map((b) => ({ ...b, blurb: 'a long blurb' })) });
		const [first] = deriveHomeShelves(withExtra, 20000).featured;
		expect(Object.keys(first).sort()).toEqual([...COVER_BOOK_KEYS, 'author'].sort());
	});

	it('fans the curated classics in their places, filling a missing one, and keeps them off the shelf below', () => {
		// The language has the first two of the three curated books, and the
		// third only as a plate.
		const curated = HERO_SLUGS.map((slug, i) =>
			book(slug, `c${i}`, i === 2 ? `/covers/${slug}.svg` : `/covers/art/${slug}.jpg`)
		);
		const { hero, discover } = deriveHomeShelves(lists({ books: [...books, ...curated] }), 20000);
		expect(hero).toHaveLength(3);
		expect(hero.slice(0, 2).map((b) => b.slug)).toEqual(HERO_SLUGS.slice(0, 2));
		// The plate's place is filled by a painted book, by an author the fan
		// does not have yet.
		const fill = hero.slice(2);
		expect(fill.every((b) => !b.cover_url.endsWith('.svg') && !HERO_SLUGS.includes(b.slug as never))).toBe(true);
		expect(new Set(hero.map((b) => b.author.slug)).size).toBe(3);
		// A cover only, and none of them — nor, while others remain, their
		// authors — again in the logged-out Discover right under it.
		expect(Object.keys(hero[0])).not.toContain('chapter_count');
		const inHero = new Set(hero.map((b) => b.slug));
		expect(discover).toHaveLength(6);
		expect(discover.some((b) => inHero.has(b.slug))).toBe(false);
		const heroAuthors = new Set(hero.map((b) => b.author.slug));
		expect(discover.some((b) => heroAuthors.has(b.author.slug))).toBe(false);
	});

	it('fills the logged-out Discover with classics: no Bible book, young-reader edition or house companion', () => {
		const odd = [
			book('2-peter', 'open-word-bible'),
			book('x-teens', 'q2'),
			{ ...book('companion', 'q3'), author: { ...book('companion', 'q3').author, is_imprint: true } }
		];
		const { discover } = deriveHomeShelves(lists({ books: [...books, ...odd] }), 20000);
		expect(discover).toHaveLength(6);
		expect(discover.some((b) => ['2-peter', 'x-teens', 'companion'].includes(b.slug))).toBe(false);
	});

	it('falls back to the whole painted shelf when a language has fewer than six classics', () => {
		// Two full texts (the hero takes both) and ten young-reader editions.
		const teens = Array.from({ length: 10 }, (_, i) => book(`y${i}-teens`, `t${i}`));
		const { discover } = deriveHomeShelves(lists({ books: [book('c', 'c1'), book('d', 'd1'), ...teens] }), 20000);
		expect(discover).toHaveLength(6);
	});

	it('offers three plans, preferring ones a newcomer can finish in a month', () => {
		const plan = (slug: string, day_count: number) => ({ slug, day_count }) as never;
		const plans = [plan('long', 128), plan('a', 7), plan('b', 12), plan('c', 30), plan('huge', 365)];
		const { plans: home } = deriveHomeShelves({ ...lists(), plans }, 20000);
		expect(home?.total).toBe(5);
		expect(home?.picks.map((p) => p.slug).sort()).toEqual(['a', 'b', 'c']);
		// Fewer than three short ones: every plan is in the pool, so the row fills.
		const few = deriveHomeShelves({ ...lists(), plans: [plan('a', 7), plan('long', 128), plan('huge', 365)] }, 20000);
		expect(few.plans?.picks).toHaveLength(3);
	});

	it('fills three sermon tabs without repeats: the sermons page picks, short ones, then the newest', () => {
		const sermon = (slug: string, preacher: string, word_count: number, created_at: string) =>
			({
				slug,
				title: slug,
				word_count,
				created_at,
				summary: '',
				scripture_ref: '',
				language: 'en',
				topics: [],
				author: { slug: preacher, name: preacher, photo_url: '' }
			}) as unknown as SermonSummary;
		const shelf = [
			...Array.from({ length: 6 }, (_, i) => sermon(`short${i}`, `p${i}`, 1000, '2026-01-01')),
			...Array.from({ length: 6 }, (_, i) => sermon(`long${i}`, `q${i}`, 9000, `2026-10-0${i + 1}`))
		];
		const home = deriveHomeShelves(lists({ sermons: shelf }), 20000).sermons;
		expect(home?.total).toBe(12);
		const all = [...(home?.start ?? []), ...(home?.short ?? []), ...(home?.recent ?? [])].map((s) => s.slug);
		expect(new Set(all).size).toBe(all.length);
		// Under 10 minutes at the default pace: only the 1,000-word sermons.
		expect(home?.short.length).toBeGreaterThan(0);
		expect(home?.short.every((s) => s.word_count === 1000)).toBe(true);
		// The newest first, by date added, of what the other tabs left.
		const added = new Map(shelf.map((s) => [s.slug, s.created_at]));
		const recent = home?.recent.map((s) => added.get(s.slug) ?? '') ?? [];
		expect(recent.length).toBeGreaterThan(0);
		expect(recent).toEqual([...recent].sort().reverse());
		// A row carries only what it draws.
		expect(Object.keys(home!.start[0]).sort()).toEqual([
			'author',
			'language',
			'scripture_ref',
			'slug',
			'summary',
			'title',
			'word_count'
		]);
	});

	it('leaves the sermon shelf out where a language has too few sermons', () => {
		expect(deriveHomeShelves(lists(), 20000).sermons).toBeUndefined();
	});

	it('never fills the hero with a young-reader edition, and holds only what there is', () => {
		const young = [book('x-children', 'y1'), book('x-teens', 'y2')];
		// One curated book, two young-reader editions and one other full text:
		// the hero takes the two full texts (CoverStrip draws them as the deck).
		const one = [book(HERO_SLUGS[0], 'c0')];
		const { hero } = deriveHomeShelves(lists({ books: [...one, ...young, book('z', 'z')] }), 20000);
		expect(hero.map((b) => b.slug)).toEqual([HERO_SLUGS[0], 'z']);
	});

	it("keeps the dashboard's Discover a pick of the whole painted library", () => {
		// The signed-in dashboard has no hero, so its shelf leaves nothing out.
		const curated = HERO_SLUGS.map((slug, i) => book(slug, `c${i}`));
		const all = [...books, ...curated];
		const { featured } = deriveHomeShelves(lists({ books: all }), 20000);
		const unfiltered = pickByDay(all, 6, 20000, (b) => b.author.slug).map(toCoverBook);
		expect(featured).toEqual(unfiltered);
	});

	it("counts the language's whole library, not the capped shelves", () => {
		expect(deriveHomeShelves(lists(), 20000).counts).toEqual({ books: 20, sermons: 3 });
	});
});

describe('hubCovers', () => {
	it('puts the curated covers first, fills from the audience, and skips a hub with one', () => {
		const books = [
			book('rooted-1', 'ochorus'),
			book('pilgrims-progress-teens', 'john-bunyan'),
			book('confessions-teens', 'augustine'),
			book('the-way-to-god-teens', 'moody'),
			book('pilgrims-progress-children', 'john-bunyan')
		];
		const out = hubCovers(books, ['young_readers', 'teens']);
		expect(out.teens?.map((c) => c.slug)).toEqual(['rooted-1', 'pilgrims-progress-teens', 'confessions-teens']);
		expect(out.young_readers).toBeUndefined();
	});
});
