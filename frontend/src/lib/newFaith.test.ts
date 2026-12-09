import { describe, expect, it } from 'vitest';
import type {
	ArticleSummary,
	AuthorBio,
	BookSummary,
	PlanSummary,
	SermonSummary
} from './library-public';
import {
	BASICS_WEEKS,
	BIBLE_START,
	NEW_FAITH_LOCALES,
	askingGroups,
	chapterMinutes,
	copyLocales,
	giftChoices,
	isFirstBook,
	ladder,
	loadCopy,
	newFaithData,
	pick,
	HARD_DAY_VERSES,
	hardDayGroup,
	shareMessage,
	tonightState,
	verseForDay
} from './newFaith';
import { NEW_BELIEVER_PATH } from './articleIndex';
import { TRUTHS } from './newFaithVerses';

const book = (slug: string, extra: Partial<BookSummary> = {}) =>
	({ slug, title: slug, word_count: 20000, chapter_count: 10, ...extra }) as BookSummary;
const article = (slug: string) => ({ slug, h1: slug, word_count: 1800 }) as ArticleSummary;

describe('the copy files', () => {
	it('match NEW_FAITH_LOCALES, the list the menus and sitemap read', () => {
		expect(copyLocales().sort()).toEqual([...NEW_FAITH_LOCALES].sort());
	});

	it('load for each language and are complete', async () => {
		const en = await loadCopy('en');
		expect(en).not.toBeNull();
		// `cards` and `verses` are English's alone (their content is English);
		// `signoff` quotes a verse, so only where the page can name its Bible.
		const OPTIONAL = ['cards', 'verses', 'signoff'];
		const required = (c: object) =>
			Object.keys(c)
				.filter((k) => !OPTIONAL.includes(k))
				.sort();
		const keys = required(en!);
		for (const l of NEW_FAITH_LOCALES) {
			const c = await loadCopy(l);
			expect(required(c!), l).toEqual(keys);
			expect(c!.letter.length, l).toBeGreaterThan(1);
			expect(c!.questions.length, l).toBeGreaterThanOrEqual(2);
			expect(c!.rungs, l).toHaveLength(3);
			// The counts the page fills in.
			expect(c!.planMeta, l).toContain('%n%');
			expect(c!.chapterMinutes, l).toContain('%m%');
			expect(c!.pathStep, l).toContain('%n%');
			expect(c!.tonight.minutes, l).toContain('%m%');
			expect(c!.tonight.day, l).toContain('%t%');
			for (const k of ['title', 'button', 'bar'] as const)
				expect(c!.welcomeBack[k], `${l} welcomeBack.${k}`).toContain('%n%');
			// One line per truth, in TRUTHS' order.
			expect(c!.truths.items, l).toHaveLength(TRUTHS.length);
			expect(c!.notYet.items.length, l).toBeGreaterThanOrEqual(3);
			expect(c!.steps.next && c!.steps.print, l).toBeTruthy();
			// Read-aloud is switched off ($lib/listenFlag): no copy may offer it.
			expect(JSON.stringify(c), l).not.toMatch(/listen|read aloud|audio/i);
		}
	});

	it('sign the letter with the Open Word Bible, word for word', async () => {
		const { readFileSync } = await import('node:fs');
		const { gunzipSync } = await import('node:zlib');
		const { resolve } = await import('node:path');
		for (const l of NEW_FAITH_LOCALES) {
			const sign = (await loadCopy(l))!.signoff;
			if (!sign) continue;
			expect(sign.version, l).toBe('OWB');
			const file = resolve(__dirname, `../../../backend/library/data/bible/owb-${l}-b.json.gz`);
			const owb = JSON.parse(gunzipSync(readFileSync(file)).toString('utf8')) as {
				verses: Record<string, string>;
			};
			const text = Object.values(owb.verses).join(' ').replace(/'/g, '’');
			expect(text, l).toContain(sign.text);
		}
	});

	it('has no page in a language without a file', async () => {
		expect(await loadCopy('xx')).toBeNull();
	});
});

describe('BIBLE_START', () => {
	it('is one of the Bible hub’s paths', async () => {
		const { BIBLE_PATHS } = await import('./bibleHub');
		expect(BIBLE_PATHS.map((p) => p.slug)).toContain(BIBLE_START);
	});
});

describe('pick', () => {
	it('keeps the order of the slugs, not the list', () => {
		const items = [{ slug: 'b' }, { slug: 'a' }, { slug: 'c' }];
		expect(pick(items, ['c', 'missing', 'a']).map((i) => i.slug)).toEqual(['c', 'a']);
	});
});

describe('ladder', () => {
	it('lists the books the language has, each with its simpler edition', () => {
		const rungs = ladder([
			book('all-of-grace'),
			book('the-way-to-god'),
			book('the-way-to-god-teens')
		]);
		expect(rungs.map((r) => r.book.slug)).toEqual(['the-way-to-god', 'all-of-grace']);
		expect(rungs[0].simpler?.slug).toBe('the-way-to-god-teens');
		expect(rungs[1].simpler).toBeNull();
	});
});

describe('giftChoices', () => {
	it('offers each first book, then its simpler edition', () => {
		const rungs = ladder([
			book('all-of-grace'),
			book('the-way-to-god'),
			book('the-way-to-god-teens')
		]);
		expect(giftChoices(rungs).map((c) => c.slug)).toEqual([
			'the-way-to-god',
			'the-way-to-god-teens',
			'all-of-grace'
		]);
	});

	it('knows a gift of one of them leads back to /new', () => {
		const b = (slug: string, title = slug) => ({ slug, title });
		expect(isFirstBook(b('the-way-to-god'))).toBe(true);
		expect(isFirstBook(b('the-way-to-god-teens', 'The Way to God (For Teens)'))).toBe(true);
		expect(isFirstBook(b('the-way-to-god-children', 'The Way to God (For Children)'))).toBe(true);
		expect(isFirstBook(b('some-other-book'))).toBe(false);
	});
});

describe('chapterMinutes', () => {
	it('is the average chapter, and 0 when it cannot be told', () => {
		expect(chapterMinutes(book('x'))).toBeGreaterThan(0);
		expect(chapterMinutes(book('x', { word_count: null }))).toBe(0);
		expect(chapterMinutes(book('x', { chapter_count: 0 }))).toBe(0);
	});
});

describe('askingGroups', () => {
	it('drops a group with nothing, and never repeats a path article', () => {
		const groups = askingGroups([
			article('what-is-grace'),
			article(NEW_BELIEVER_PATH[0]),
			article('can-i-be-a-christian-and-have-doubts')
		]);
		expect(groups.map((g) => g.key)).toEqual(['doubt', 'again']);
		expect(groups.flatMap((g) => g.articles.map((a) => a.slug))).not.toContain(
			NEW_BELIEVER_PATH[0]
		);
	});
});

describe('newFaithData', () => {
	it('survives every list failing', () => {
		const d = newFaithData({
			books: null,
			articles: null,
			plans: null,
			authors: null,
			sermons: null
		});
		expect(d.plan).toBeNull();
		expect(d.ladder).toEqual([]);
		expect(d.path).toEqual([]);
		expect(d.asking).toEqual([]);
	});

	it('numbers the path only when there are enough steps', () => {
		const few = newFaithData({
			books: [],
			articles: NEW_BELIEVER_PATH.slice(0, 2).map(article),
			plans: [],
			authors: [],
			sermons: []
		});
		expect(few.path).toEqual([]);
		const all = newFaithData({
			books: [],
			articles: [...NEW_BELIEVER_PATH].reverse().map(article),
			plans: [],
			authors: [],
			sermons: []
		});
		expect(all.path.map((a) => a.slug)).toEqual([...NEW_BELIEVER_PATH]);
	});

	it('finds the plan, the writers and at most six weeks of sermons', () => {
		const d = newFaithData({
			books: [],
			articles: [],
			plans: [{ slug: 'new-to-the-faith' }, { slug: 'school-of-prayer-31-days' }] as PlanSummary[],
			authors: [
				{ slug: 'charles-h-spurgeon' },
				{ slug: 'dwight-l-moody' },
				{ slug: 'someone-else' }
			] as AuthorBio[],
			sermons: [
				'are-you-born-again',
				'the-new-birth',
				'are-you-forgiven',
				'assurance-of-salvation',
				'faith-and-assurance',
				'how-to-grow-in-grace',
				'salvation-by-faith'
			].map((slug) => ({ slug }) as SermonSummary)
		});
		expect(d.plan?.slug).toBe('new-to-the-faith');
		expect(d.plans.map((p) => p.slug)).toEqual(['school-of-prayer-31-days']);
		expect(d.friends.map((a) => a.slug)).toEqual(['dwight-l-moody', 'charles-h-spurgeon']);
		expect(d.basics).toHaveLength(BASICS_WEEKS);
	});
});

describe('shareMessage', () => {
	it('ends with the address on its own line', () => {
		expect(shareMessage({ shareMessage: 'Start here:' }, 'https://x/new/')).toBe(
			'Start here:\nhttps://x/new/'
		);
	});
});

describe('tonightState', () => {
	const plan = { day_count: 3 };
	it('offers tonight until the plan has begun on this device', () => {
		expect(tonightState(null, true, [1])).toEqual({ kind: 'start' });
		expect(tonightState(plan, false, [])).toEqual({ kind: 'start' });
	});
	it('offers the first day not yet read, then the next thing', () => {
		expect(tonightState(plan, true, [])).toEqual({ kind: 'back', day: 1 });
		expect(tonightState(plan, true, [1, 3])).toEqual({ kind: 'back', day: 2 });
		expect(tonightState(plan, true, [3, 1, 2])).toEqual({ kind: 'done' });
	});
});

describe('the hard-day answers', () => {
	it('each quote one of the ten verses', async () => {
		const { HOLD_VERSES } = await import('./newFaithVerses');
		for (const ref of Object.values(HARD_DAY_VERSES))
			expect(
				HOLD_VERSES.some((v) => v.reference === ref),
				ref
			).toBe(true);
		expect(hardDayGroup('again')).toBe('again');
		expect(hardDayGroup('far')).toBe('doubt');
	});
});

describe('verseForDay', () => {
	it('takes the ten in turn', () => {
		const ten = [...'abcdefghij'];
		expect(verseForDay(ten, 1)).toBe('a');
		expect(verseForDay(ten, 10)).toBe('j');
		expect(verseForDay(ten, 11)).toBe('a');
	});
});
