/**
 * A reading plan as a folded paper booklet (`/plans/print/?plan=<slug>`): the
 * plan's days laid on real dates (planSchedule), cut into weeks, the weeks
 * poured onto half-letter pages, and the pages imposed two to a letter sheet
 * so a church can print both sides, fold once, and slip it into a Bible —
 * the shape Canvas Church Oak Bay's 2027 New Testament booklet first took.
 *
 * Pure, so the arithmetic (how many weeks fit a page, which page sits beside
 * which on a sheet) is tested apart from the page that draws it.
 */
import { localizeHref } from './href';
import { schedulePlan, type ReadingDays } from './planSchedule';
import { togetherQuery, type Together } from './planTogether';
import { localToday } from './streak';

/** The print page for a plan, on a group's dates when it has them. */
const planShell = (path: string, slug: string, together?: Together | null): string =>
	`${localizeHref(path)}${together ? `${togetherQuery(together)}&` : '?'}plan=${encodeURIComponent(slug)}`;
export const bookletHref = (slug: string, together?: Together | null): string => planShell('/plans/print/', slug, together);
/** The leader's guide (`/plans/lead/`), on the group's dates when in one. */
export const leaderHref = (slug: string, together?: Together | null): string =>
	planShell('/plans/lead/', slug, together);

export interface BookletItem {
	day: number;
	label: string;
}

export interface BookletWeek {
	/** 1-based, in the plan's order. */
	n: number;
	from: Date;
	to: Date;
	items: (BookletItem & { date: Date })[];
}

/** The Monday on or before `d` (local), as a key for grouping a week. Monday
 *  in every locale on purpose: a church's weekday plan reads Monday to Friday,
 *  so a Sunday-start week would split each one in two. */
function mondayOf(d: Date): string {
	const m = new Date(d.getFullYear(), d.getMonth(), d.getDate());
	m.setDate(m.getDate() - ((m.getDay() + 6) % 7));
	return localToday(m);
}

/** The plan's days on their dates, one entry per calendar week (Monday to
 *  Sunday) that has a reading in it. */
export function bookletWeeks(items: BookletItem[], start: Date, rule: ReadingDays): BookletWeek[] {
	const weeks: BookletWeek[] = [];
	let key = '';
	for (const { item, date } of schedulePlan(items, start, rule)) {
		const k = mondayOf(date);
		if (k !== key) {
			key = k;
			weeks.push({ n: weeks.length + 1, from: date, to: date, items: [] });
		}
		const w = weeks[weeks.length - 1];
		w.items.push({ ...item, date });
		w.to = date;
	}
	return weeks;
}

/**
 * How the pages hold weeks, in points of a 5.5 × 8.5 in page. A week is its
 * heading plus a line per reading and a gap; the inside pages take three
 * columns, the back page four above the church's details. The print page sets
 * its padding, running head and line height from these same figures
 * (`bookletCss`), so the arithmetic and the drawing cannot drift apart.
 */
const PAGE_HEIGHT = 612;
export const BOOKLET = {
	padTop: 22,
	padBottom: 26,
	padSide: 28,
	/** The running head's type and the space under it. */
	runSize: 6.2,
	runGap: 12,
	/** The back page's church details, logo included, at their tallest. */
	backDetails: 185,
	insideColumns: 3,
	backColumns: 4,
	heading: 9,
	line: 11.5,
	gap: 20
} as const;
const B = BOOKLET;
/** Height the weeks have on an inside page, and on the back page (a little
 *  slack for rounding, so the last row never clips). */
const INSIDE_HEIGHT = PAGE_HEIGHT - B.padTop - B.padBottom - B.runSize - B.runGap - 4;
const BACK_HEIGHT = INSIDE_HEIGHT - B.backDetails;

/** The same figures as CSS custom properties, for the page's style. */
export const bookletCss = [
	`--bk-pad: ${B.padTop}pt ${B.padSide}pt ${B.padBottom}pt`,
	`--bk-run: ${B.runSize}pt`,
	`--bk-run-gap: ${B.runGap}pt`,
	`--bk-line: ${B.line}pt`
].join('; ');

/** A week's height when it holds `lines` readings. */
export const weekHeight = (lines: number) => B.heading + B.line * lines + B.gap;

/** A grid of weeks: `rows` rows of `rowHeight` points, `columns` across. */
export interface WeekGrid {
	weeks: BookletWeek[];
	columns: number;
	rows: number;
	rowHeight: number;
}

export type BookletPage =
	| { kind: 'cover' }
	| ({ kind: 'weeks' } & WeekGrid)
	| { kind: 'notes' }
	| ({ kind: 'back' } & WeekGrid);

/**
 * The booklet's pages in reading order: the cover, the weeks on as many
 * inside pages as they need, and the back page (which takes the last weeks
 * above the church's details). The count is a multiple of four, one folded
 * sheet per four; the pages left over before the back are for notes.
 */
export function bookletPages(weeks: BookletWeek[]): BookletPage[] {
	const lines = Math.max(1, ...weeks.map((w) => w.items.length));
	const rowHeight = weekHeight(lines);
	const insideRows = Math.max(1, Math.floor(INSIDE_HEIGHT / rowHeight));
	const backRows = Math.max(0, Math.floor(BACK_HEIGHT / rowHeight));
	const perInside = insideRows * B.insideColumns;
	const perBack = backRows * B.backColumns;

	// The fewest sheets whose inside pages and back page hold every week.
	let pages = 4;
	while ((pages - 2) * perInside + perBack < weeks.length) pages += 4;

	const out: BookletPage[] = [{ kind: 'cover' }];
	const backTake = Math.min(perBack, Math.max(0, weeks.length - (pages - 2) * perInside));
	const inside = weeks.slice(0, weeks.length - backTake);
	for (let i = 0; i < pages - 2; i++) {
		const chunk = inside.slice(i * perInside, (i + 1) * perInside);
		out.push(
			chunk.length
				? { kind: 'weeks', weeks: chunk, columns: B.insideColumns, rows: insideRows, rowHeight }
				: { kind: 'notes' }
		);
	}
	out.push({
		kind: 'back',
		weeks: weeks.slice(weeks.length - backTake),
		columns: B.backColumns,
		rows: backRows,
		rowHeight
	});
	return out;
}

/**
 * Which pages print side by side on each side of each letter sheet, for a
 * booklet of `pages` (a multiple of four) folded and nested: sheet 1's front
 * carries the last page beside the first, its back the second beside the
 * second-to-last, and so inward. Page numbers are 1-based.
 */
export function imposeBooklet(pages: number): [number, number][] {
	const sides: [number, number][] = [];
	for (let i = 0; i < pages / 2; i += 2) {
		sides.push([pages - i, i + 1]);
		sides.push([i + 2, pages - i - 1]);
	}
	return sides;
}

/**
 * The words a church writes for the front page, as blocks to draw: a blank
 * line between paragraphs, "- " or "* " at the start of a line for a bullet,
 * "# " for a small heading. Plain text in and out — the page escapes it.
 */
export type IntroBlock = { kind: 'p' | 'h'; text: string } | { kind: 'ul'; items: string[] };

export function introBlocks(text: string): IntroBlock[] {
	const out: IntroBlock[] = [];
	for (const para of text.replace(/\r\n?/g, '\n').split(/\n\s*\n/)) {
		const lines = para
			.split('\n')
			.map((l) => l.trim())
			.filter(Boolean);
		let prose: string[] = [];
		let list: string[] | null = null;
		const flush = () => {
			if (prose.length) out.push({ kind: 'p', text: prose.join(' ') });
			prose = [];
		};
		for (const line of lines) {
			const bullet = /^[-*•]\s+(.*)$/.exec(line);
			const heading = /^#+\s+(.*)$/.exec(line);
			if (bullet) {
				flush();
				if (list) list.push(bullet[1]);
				else out.push({ kind: 'ul', items: (list = [bullet[1]]) });
			} else if (heading) {
				flush();
				list = null;
				out.push({ kind: 'h', text: heading[1] });
			} else {
				list = null;
				prose.push(line);
			}
		}
		flush();
	}
	return out;
}

/**
 * A week's readings on one line, for the bookmarks: "Matthew 28 · Acts 1–4".
 * Runs of one book's numbered chapters fold to a range; anything else is
 * listed as it is.
 */
export function weekLine(labels: string[]): string {
	const runs: { stem: string | null; from: string; to: string }[] = [];
	for (const label of labels) {
		const m = /^(.*\S)\s+(\d+)$/.exec(label);
		const last = runs[runs.length - 1];
		if (m && last?.stem === m[1] && Number(m[2]) === Number(last.to) + 1) last.to = m[2];
		else runs.push(m ? { stem: m[1], from: m[2], to: m[2] } : { stem: null, from: label, to: label });
	}
	return runs
		.map((r) => (r.stem === null ? r.from : r.from === r.to ? `${r.stem} ${r.from}` : `${r.stem} ${r.from}–${r.to}`))
		.join(' · ');
}

/**
 * The weeks dealt onto four bookmarks. `cuts` are the day numbers that open a
 * bookmark (a plan's movements): a week goes with the stretch its last
 * reading falls in, so a Gospel's opening chapters head its own bookmark. Without four cuts the weeks are dealt evenly, and a plan
 * of fewer than four weeks fills fewer bookmarks.
 */
export function bookmarkWeeks(weeks: BookletWeek[], cuts: number[] = []): BookletWeek[][] {
	if (cuts.length === 4) {
		const out: BookletWeek[][] = [[], [], [], []];
		for (const w of weeks) {
			const day = w.items[w.items.length - 1]?.day ?? 0;
			out[Math.max(0, cuts.findLastIndex((c) => c <= day))].push(w);
		}
		if (out.every((b) => b.length)) return out;
	}
	const per = Math.ceil(weeks.length / 4);
	return [0, 1, 2, 3].map((i) => weeks.slice(i * per, (i + 1) * per)).filter((b) => b.length);
}

/** A chapter title without its number: "Matthew" of "Matthew 5". */
export const titleStem = (title: string): string | null => /^(.*\S)\s+\d+$/.exec(title)?.[1] ?? null;

/**
 * How each day of a plan is named on paper: its chapter title, with its book
 * beside it when the title names none. A stem more than one book shares
 * ("Chapter" of "Chapter 5") names no book; a Bible chapter's stem is its own
 * book's ("1 Corinthians"), so it stands alone.
 */
export function dayLabeller<D extends { book_title: string; chapter_title: string }>(days: D[]): (d: D) => string {
	const books = new Map<string, Set<string>>();
	for (const d of days) {
		const s = titleStem(d.chapter_title);
		if (s) books.set(s, (books.get(s) ?? new Set()).add(d.book_title));
	}
	return (d) => {
		if (!d.chapter_title) return d.book_title;
		const s = titleStem(d.chapter_title);
		return s && (books.get(s)?.size ?? 0) > 1 ? `${d.book_title} · ${d.chapter_title}` : d.chapter_title;
	};
}
