import { describe, expect, it } from 'vitest';
import {
	bookletPages,
	bookletWeeks,
	bookmarkWeeks,
	dayLabeller,
	weekLine,
	imposeBooklet,
	introBlocks,
	type BookletItem
} from './planBooklet';

const items = (n: number): BookletItem[] =>
	Array.from({ length: n }, (_, i) => ({ day: i + 1, label: `Day ${i + 1}` }));

describe('bookletWeeks', () => {
	it('lays 260 weekday readings from Monday 4 January 2027 on 52 weeks', () => {
		const weeks = bookletWeeks(items(260), new Date(2027, 0, 4), 'weekdays');
		expect(weeks).toHaveLength(52);
		expect(weeks.every((w) => w.items.length === 5)).toBe(true);
		expect(weeks[0].from).toEqual(new Date(2027, 0, 4));
		expect(weeks[0].to).toEqual(new Date(2027, 0, 8));
		expect(weeks[51].to).toEqual(new Date(2027, 11, 31));
	});

	it('cuts weeks on Mondays, so a plan begun midweek has a short first week', () => {
		const weeks = bookletWeeks(items(10), new Date(2027, 0, 6), 'daily'); // a Wednesday
		expect(weeks.map((w) => w.items.length)).toEqual([5, 5]);
	});
});

describe('bookletPages', () => {
	it('fits the 52-week New Testament on one folded sheet: 18, 18, then 16 on the back', () => {
		const pages = bookletPages(bookletWeeks(items(260), new Date(2027, 0, 4), 'weekdays'));
		expect(pages.map((p) => p.kind)).toEqual(['cover', 'weeks', 'weeks', 'back']);
		expect(pages.map((p) => ('weeks' in p ? p.weeks.length : 0))).toEqual([0, 18, 18, 16]);
		expect(pages[3]).toMatchObject({ columns: 4, rows: 4 });
	});

	it('leaves the pages a short plan does not need for notes', () => {
		const pages = bookletPages(bookletWeeks(items(21), new Date(2027, 0, 4), 'daily'));
		expect(pages.map((p) => p.kind)).toEqual(['cover', 'weeks', 'notes', 'back']);
		expect(pages[3]).toMatchObject({ weeks: [] });
	});

	it('takes another sheet, four pages, for a longer plan', () => {
		const pages = bookletPages(bookletWeeks(items(365), new Date(2027, 0, 1), 'daily'));
		expect(pages.length % 4).toBe(0);
		expect(pages.length).toBeGreaterThan(4);
		const placed = pages.reduce((n, p) => n + ('weeks' in p ? p.weeks.length : 0), 0);
		expect(placed).toBe(53);
	});
});

describe('imposeBooklet', () => {
	it('puts the back beside the front, then the middle spread, for one sheet', () => {
		expect(imposeBooklet(4)).toEqual([
			[4, 1],
			[2, 3]
		]);
	});
	it('nests a second sheet inside the first', () => {
		expect(imposeBooklet(8)).toEqual([
			[8, 1],
			[2, 7],
			[6, 3],
			[4, 5]
		]);
	});
});

describe('introBlocks', () => {
	it('reads paragraphs, bullets and small headings from plain text', () => {
		const text =
			'Growing in our faith.\nIt takes time.\n\n# Two approaches\nAsk:\n- Who is God?\n- Who are we?\n\n- A new list';
		expect(introBlocks(text)).toEqual([
			{ kind: 'p', text: 'Growing in our faith. It takes time.' },
			{ kind: 'h', text: 'Two approaches' },
			{ kind: 'p', text: 'Ask:' },
			{ kind: 'ul', items: ['Who is God?', 'Who are we?'] },
			{ kind: 'ul', items: ['A new list'] }
		]);
	});
});

describe('weekLine', () => {
	it('folds a run of chapters to a range and keeps a book change apart', () => {
		expect(weekLine(['Matthew 28', 'Acts 1', 'Acts 2', 'Acts 3', 'Acts 4'])).toBe('Matthew 28 · Acts 1–4');
		expect(weekLine(['Philemon', 'John 1', 'John 2'])).toBe('Philemon · John 1–2');
		expect(weekLine(['Mark 3', 'Mark 5'])).toBe('Mark 3 · Mark 5');
	});
});

describe('bookmarkWeeks', () => {
	const weeks = bookletWeeks(items(260), new Date(2027, 0, 4), 'weekdays');
	it('cuts at the four stretches when given them', () => {
		const marks = bookmarkWeeks(weeks, [1, 102, 138, 184]);
		expect(marks.map((b) => b.length)).toEqual([20, 7, 9, 16]);
		expect(marks[1][0].items.map((it) => it.day)).toContain(102);
	});
	it('deals evenly otherwise, and a short plan fills fewer', () => {
		expect(bookmarkWeeks(weeks).map((b) => b.length)).toEqual([13, 13, 13, 13]);
		expect(bookmarkWeeks(weeks.slice(0, 2)).length).toBe(2);
	});
});

describe('dayLabeller', () => {
	it('names the book beside a title several books share, and leaves a Bible chapter alone', () => {
		const days = [
			{ book_title: 'Humility', chapter_title: 'Chapter 1' },
			{ book_title: 'Abide in Christ', chapter_title: 'Chapter 1' },
			{ book_title: 'The Gospel of Matthew', chapter_title: 'Matthew 5' },
			{ book_title: 'An Article', chapter_title: '' }
		];
		expect(days.map(dayLabeller(days))).toEqual([
			'Humility · Chapter 1',
			'Abide in Christ · Chapter 1',
			'Matthew 5',
			'An Article'
		]);
	});
});
