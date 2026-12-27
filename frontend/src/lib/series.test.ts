import { describe, expect, it } from 'vitest';
import {
	groupBySeries,
	nextInSeries,
	seriesAmong,
	seriesFromBooks,
	seriesCardProgressLabel,
	seriesProgress,
	seriesOrder,
	seriesCompanion,
	cardLanguages,
	seriesToContinue,
	splitSeriesTitle,
	type BookStage,
	seriesLabel,
	seriesPosition,
	volumeTitle,
	groupByAudience,
	seriesAges,
	volumeName,
	volumesToCome,
	volumeLabel,
	resumePoint,
	dailyProgress
} from './series';
import { tileFace, type BookSeries, type BookSummary } from './library-public';

const rooted: BookSeries = {
	slug: 'rooted',
	title: 'Rooted',
	position: 2,
	total: 6,
	previous: null,
	next: null
};

describe('volumeTitle', () => {
	it('drops the series name a title opens with', () => {
		expect(volumeTitle('Rooted – 30 Days – Book 2', 'Rooted – 30 Days')).toBe('Book 2');
		expect(volumeTitle('Anchored: Book 2', 'Anchored')).toBe('Book 2');
	});
	it('leaves a title that only begins with the same words', () => {
		const t = 'John Ploughman’s Pictures';
		expect(volumeTitle(t, 'John Ploughman')).toBe(t);
		expect(volumeTitle('Rooted', 'Rooted')).toBe('Rooted');
	});
});

describe('seriesPosition', () => {
	it('says the place without the series, or the series when there is no place', () => {
		expect(seriesPosition(rooted, 'en')).toBe('Book 2 of 6');
		expect(seriesPosition({ ...rooted, slug: 'the-bible', title: 'The Bible' }, 'en')).toBe('Part of The Bible');
	});
});

describe('seriesLabel', () => {
	it('numbers an ordered series', () => {
		expect(seriesLabel(rooted, 'en')).toBe('Book 2 of 6 in Rooted');
	});

	it('names an unnumbered series without a number (the Bible: positions are canon order)', () => {
		const bible = { ...rooted, slug: 'the-bible', title: 'The Bible', position: 1, total: 4 };
		expect(seriesLabel(bible, 'en')).toBe('Part of The Bible');
	});

	it('names a collection without a number', () => {
		const collection = { ...rooted, title: 'The Key Teachings', position: null, total: 4 };
		expect(seriesLabel(collection, 'en')).toBe('Part of The Key Teachings');
	});

	it('names the series while its earlier volumes are still unwritten', () => {
		const early = { ...rooted, title: 'A Cloud of Praying Witnesses', position: 2, total: 1 };
		expect(seriesLabel(early, 'en')).toBe('Part of A Cloud of Praying Witnesses');
	});

	it("sets the numbers in the edition's own digits, as the cover ring does", () => {
		expect(seriesLabel(rooted, 'fa')).toBe('Book ۲ of ۶ in Rooted');
	});
});

describe('nextInSeries', () => {
	const books = ['one', 'two', 'three'].map((slug) => ({ slug }) as BookSummary);
	const progress =
		(started: string[], finished: string[] = []) =>
		(slug: string) => ({ started: started.includes(slug), finished: finished.includes(slug) });

	it('starts a new reader on the first book', () => {
		expect(nextInSeries(books, progress([]))).toEqual({ book: books[0], resume: false });
	});

	it('returns a reader to the book they are partway through, even out of order', () => {
		expect(nextInSeries(books, progress(['three']))).toEqual({ book: books[2], resume: true });
	});

	it('moves on to the first unfinished book once the last one read is done', () => {
		expect(nextInSeries(books, progress(['one'], ['one']))).toEqual({
			book: books[1],
			resume: false
		});
	});

	it('has nothing left once every book is finished', () => {
		const all = books.map((b) => b.slug);
		expect(nextInSeries(books, progress(all, all))).toBeNull();
	});
});

describe('groupBySeries', () => {
	const line = (slug: string, position: number | null) => ({
		slug,
		title: slug.toUpperCase(),
		position,
		total: 3
	});
	const book = (id: string, series: ReturnType<typeof line> | null) => ({ id, series });

	it('groups in the index order, volumes in reading order, loose books last in given order', () => {
		const books = [
			book('plain-b', null),
			book('rooted-3', line('rooted', 3)),
			book('kt-nee', line('key-teachings', null)),
			book('rooted-1', line('rooted', 1)),
			book('plain-a', null),
			book('kt-baxter', line('key-teachings', null))
		];
		const { named, standalone } = groupBySeries(books, ['key-teachings', 'rooted']);
		expect(named.map((g) => [g.slug, g.title, g.books.map((b) => b.id)])).toEqual([
			// A collection keeps the order it was given.
			['key-teachings', 'KEY-TEACHINGS', ['kt-nee', 'kt-baxter']],
			['rooted', 'ROOTED', ['rooted-1', 'rooted-3']]
		]);
		expect(standalone.map((b) => b.id)).toEqual(['plain-b', 'plain-a']);
	});

	it('puts a series the index does not list after the ones it does', () => {
		const { named } = groupBySeries(
			[book('x-1', line('unlisted', 1)), book('r-1', line('rooted', 1))],
			['rooted']
		);
		expect(named.map((g) => g.slug)).toEqual(['rooted', 'unlisted']);
	});
});

describe('seriesProgress', () => {
	const state: Record<string, { started: boolean; finished: boolean }> = {
		a: { started: true, finished: true },
		b: { started: true, finished: false }
	};
	const of = (slug: string) => state[slug] ?? { started: false, finished: false };

	it('counts finished books and notices any begun one', () => {
		expect(seriesProgress(['a', 'b', 'c'], of)).toEqual({
			done: 1,
			total: 3,
			started: true,
			stages: ['done', 'reading', 'unread']
		});
	});

	it('is not started when no book is opened', () => {
		expect(seriesProgress(['c', 'd'], of)).toEqual({
			done: 0,
			total: 2,
			started: false,
			stages: ['unread', 'unread']
		});
	});
});

describe('seriesCardProgressLabel', () => {
	it('says a series is in progress before any book is finished', () => {
		expect(seriesCardProgressLabel(['reading', 'unread', 'unread', 'unread'], 'en')).toBe(
			'In progress'
		);
	});

	it('counts finished books once there are any', () => {
		const stages: BookStage[] = ['done', 'done', 'reading', 'unread'];
		expect(seriesCardProgressLabel(stages, 'en')).toBe('2 of 4 read');
	});
});

describe('seriesToContinue', () => {
	const state: Record<string, { started: boolean; finished: boolean }> = {
		'r-1': { started: true, finished: true },
		'r-2': { started: true, finished: false },
		'b-1': { started: true, finished: false },
		'd-1': { started: true, finished: true }
	};
	const of = (slug: string) => state[slug] ?? { started: false, finished: false };
	const at: Record<string, number> = { 'r-1': 1, 'r-2': 5, 'b-1': 9, 'd-1': 3 };
	const lastRead = (slug: string) => at[slug] ?? 0;
	const rooted = { slug: 'rooted', books: ['r-1', 'r-2', 'r-3'] };
	const brave = { slug: 'brave', books: ['b-1', 'b-2'] };
	const done = { slug: 'done', books: ['d-1'] };
	const fresh = { slug: 'fresh', books: ['f-1'] };

	it('lists begun, unfinished series, most recently read first', () => {
		const rows = seriesToContinue([rooted, brave, done, fresh], of, lastRead);
		expect(rows.map((r) => [r.series.slug, r.slug])).toEqual([
			['brave', 'b-1'],
			['rooted', 'r-2']
		]);
		expect(rows[1].stages).toEqual(['done', 'reading', 'unread']);
	});

	it('caps the list', () => {
		expect(seriesToContinue([rooted, brave], of, lastRead, 1)).toHaveLength(1);
	});

	it('skips a series with no book list', () => {
		const old: { slug: string; books?: string[] } = { slug: 'old' };
		expect(seriesToContinue([old], of, lastRead)).toEqual([]);
	});
});

describe('splitSeriesTitle', () => {
	it('splits at a spaced en dash', () => {
		expect(splitSeriesTitle('Daughters of the King – 30 Days with God for Girls')).toEqual({
			name: 'Daughters of the King',
			subtitle: '30 Days with God for Girls'
		});
	});

	it('splits at a spaced em dash (the Hindi titles)', () => {
		const { name } = splitSeriesTitle('जड़ें जमाए — युवाओं के लिये परमेश्वर के साथ 30 दिन');
		expect(name).toBe('जड़ें जमाए');
	});

	it('leaves a title with no spaced dash whole', () => {
		expect(splitSeriesTitle('Brave for God')).toEqual({ name: 'Brave for God', subtitle: '' });
		expect(splitSeriesTitle('Ages 9–12').subtitle).toBe('');
	});

	it('never returns an empty name or subtitle', () => {
		expect(splitSeriesTitle('Rooted – ')).toEqual({ name: 'Rooted – ', subtitle: '' });
		expect(splitSeriesTitle(' – Rooted').name).toBe(' – Rooted');
	});
});

describe('seriesAmong', () => {
	it('keeps the series with a book present, in the series order', () => {
		const series = [{ slug: 'kt' }, { slug: 'bfg' }, { slug: 'rooted' }];
		const books = [
			{ series: { slug: 'rooted', title: 'R', position: 1, total: 6 } },
			{ series: null },
			{ series: { slug: 'kt', title: 'K', position: null, total: 4 } }
		];
		expect(seriesAmong(series, books).map((s) => s.slug)).toEqual(['kt', 'rooted']);
	});
});

describe('seriesFromBooks', () => {
	const face = (slug: string) => ({
		slug,
		language: 'en',
		title: slug,
		subtitle: '',
		cover_title: '',
		cover_url: `/covers/${slug}.svg`,
		cover_color: '#000',
		author: { slug: 'ochorus', name: 'Ochorus', birth_year: null }
	});
	const vol = (slug: string, series: string, position: number) => ({
		...face(slug),
		series_position: position,
		series: { slug: series, title: series.toUpperCase(), position, total: 6 }
	});

	it("builds a card per series from the shelf's volumes, in reading order", () => {
		const cards = seriesFromBooks([
			vol('r-2', 'rooted', 2),
			{ ...face('plain'), series: null },
			vol('r-1', 'rooted', 1)
		]);
		expect(cards).toHaveLength(1);
		expect(cards[0]).toMatchObject({ slug: 'rooted', title: 'ROOTED', book_count: 2, books: ['r-1', 'r-2'] });
		expect(cards[0].covers.map((c) => c.slug)).toEqual(['r-1', 'r-2']);
		// Each tile carries its face, so the fan draws the title over a plate.
		const tile = cards[0].covers[0];
		expect(tile.kind === 'book' && tileFace(tile)?.author.name).toBe('Ochorus');
	});
});

describe('groupByAudience', () => {
	it('groups in reading-age order, untagged last, keeping the list order', () => {
		const list = [
			{ slug: 'kt', audience: 'adults' as const },
			{ slug: 'bfg', audience: 'young_readers' as const },
			{ slug: 'new', audience: '' as const },
			{ slug: 'rooted', audience: 'young_readers' as const },
			{ slug: 'old-api' }
		];
		expect(groupByAudience(list).map((g) => [g.audience, g.series.map((s) => s.slug)])).toEqual([
			['young_readers', ['bfg', 'rooted']],
			['adults', ['kt']],
			[null, ['new', 'old-api']]
		]);
	});
});

describe('seriesAges', () => {
	it('prints a range, an open range, or nothing', () => {
		expect(seriesAges({ min_age: 9, max_age: 12 })).toBe('Ages 9–12');
		expect(seriesAges({ min_age: 13, max_age: null })).toBe('Ages 13+');
		expect(seriesAges({ min_age: null, max_age: null })).toBe('');
		expect(seriesAges({})).toBe('');
	});
});

describe('cardLanguages', () => {
	it("puts the reader's language first and the rest in code order", () => {
		expect(cardLanguages(['fr', 'en', 'es'], 'es')).toEqual({ shown: ['es', 'en', 'fr'], hidden: [] });
	});

	it('caps the list and counts the rest', () => {
		const all = ['am', 'ar', 'en', 'es', 'fr', 'hi', 'lg', 'pt', 'sw', 'uk'];
		expect(cardLanguages(all, 'en')).toEqual({
			shown: ['en', 'am', 'ar', 'es', 'fr'],
			hidden: ['hi', 'lg', 'pt', 'sw', 'uk']
		});
	});

	it('shows nothing for a one-language series', () => {
		expect(cardLanguages(['en'], 'en')).toEqual({ shown: [], hidden: [] });
		expect(cardLanguages([], 'en')).toEqual({ shown: [], hidden: [] });
	});

	it('keeps a series not held in the reader language in code order', () => {
		expect(cardLanguages(['sw', 'en'], 'fr').shown).toEqual(['en', 'sw']);
	});
});

describe('seriesCompanion', () => {
	const list = [{ slug: 'daughters-of-the-king' }, { slug: 'sons-of-the-king' }, { slug: 'rooted' }];

	it('finds the other series of a pair, both ways', () => {
		expect(seriesCompanion('daughters-of-the-king', list)?.slug).toBe('sons-of-the-king');
		expect(seriesCompanion('sons-of-the-king', list)?.slug).toBe('daughters-of-the-king');
	});

	it('is null for a series with no pair, or whose pair has no page here', () => {
		expect(seriesCompanion('rooted', list)).toBeNull();
		expect(seriesCompanion('sons-of-the-king', [{ slug: 'sons-of-the-king' }])).toBeNull();
	});
});

describe('seriesOrder', () => {
	it('says how a series of several books reads', () => {
		expect(seriesOrder({ ordered: true, book_count: 6 })).toBe('inOrder');
		expect(seriesOrder({ ordered: false, book_count: 12 })).toBe('anyOrder');
	});

	it('says nothing for one book, or when the API sends no order', () => {
		expect(seriesOrder({ ordered: true, book_count: 1 })).toBeNull();
		expect(seriesOrder({ book_count: 6 })).toBeNull();
	});
});

describe('volumeName', () => {
	const v = (title: string, subtitle = '') => ({ title, subtitle });
	it('takes the name after a numbered title', () => {
		expect(volumeName(v('They Were Young – Book 1: Called', 'Six who met God'), 'They Were Young')).toBe('Called');
		expect(volumeName(v('이야기를 들려주세요 – 제1권: 태초에'), '이야기를 들려주세요')).toBe('태초에');
	});
	it('takes a short lead from the subtitle', () => {
		expect(
			volumeName(
				v('Daughters of the King – 30 Days with God for Girls – Book 1', 'Beloved: who you are, whose you are'),
				'Daughters of the King – 30 Days with God for Girls'
			)
		).toBe('Beloved');
	});
	it('keeps a title of its own', () => {
		expect(
			volumeName(v('The Black Stair', 'The Lamplighters of Gloamhaven, Book Two'), 'The Lamplighters of Gloamhaven')
		).toBe('The Black Stair');
	});
	it('takes the name that follows the series name', () => {
		expect(volumeName(v('Portraits of Courage – Amy Carmichael'), 'Portraits of Courage')).toBe('Amy Carmichael');
		expect(volumeName(v('The Golden Chain: Matthew'), 'The Golden Chain')).toBe('Matthew');
	});
	it('gives nothing when the title is the series and its number', () => {
		expect(volumeName(v('Brave for God: Book Two', 'Six more who followed Jesus'), 'Brave for God')).toBe('');
		expect(volumeName(v('Valientes por Dios'), 'Valientes por Dios')).toBe('');
		// A long subtitle lead is a sentence, not a name.
		expect(volumeName(v('Rooted 1', 'Where it all begins and grows: notes'), 'Rooted')).toBe('');
	});
});

describe('volumesToCome', () => {
	it('counts the planned volumes not yet published', () => {
		expect(volumesToCome(4, 6)).toBe(2);
		expect(volumesToCome(4, 4)).toBe(0);
		expect(volumesToCome(4, null)).toBe(0);
		expect(volumesToCome(5, 3)).toBe(0);
	});
});

describe('volumeLabel', () => {
	it('numbers a placed volume and says nothing for an unplaced one', () => {
		expect(volumeLabel(2, 'en')).toMatch(/2/);
		expect(volumeLabel(null, 'en')).toBe('');
		expect(volumeLabel(0, 'en')).toBe('');
	});
});

describe('resumePoint', () => {
	const book = { toc: ['One', 'Two', 'Three'], chapter_count: 3 };
	it('names the chapter and counts what is left', () => {
		expect(resumePoint(book, { order: 2 })).toEqual({ order: 2, title: 'Two', left: 1, total: 3 });
	});
	it('says nothing without a record or past the end', () => {
		expect(resumePoint(book, null)).toBeNull();
		expect(resumePoint(book, { order: 4 })).toBeNull();
	});
	it('resumes at the furthest chapter, not one peeked at past it', () => {
		expect(resumePoint(book, { order: 3, furthest: 2 })?.order).toBe(2);
	});
	it('falls back to the chapter count with no toc', () => {
		expect(resumePoint({ chapter_count: 15 }, { order: 6 })).toEqual({ order: 6, title: '', left: 9, total: 15 });
	});
});

describe('dailyProgress', () => {
	it('reads chapter n + 1 as day n, the day reached as the one to open', () => {
		expect(dailyProgress(12, 30)).toEqual({ read: 10, next: 11 });
		expect(dailyProgress(2, 30)).toEqual({ read: 0, next: 1 });
		expect(dailyProgress(1, 30)).toEqual({ read: 0, next: 1 });
		expect(dailyProgress(null, 30)).toEqual({ read: 0, next: 1 });
	});
	it('stops at the last day, and a finished volume has read them all', () => {
		expect(dailyProgress(32, 30)).toEqual({ read: 30, next: 30 });
		expect(dailyProgress(5, 30, true)).toEqual({ read: 30, next: 30 });
	});
});
