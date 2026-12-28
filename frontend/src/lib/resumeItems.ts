import { allProgress, resumableProgress } from './progress';
import { chapterPath } from './editionHref';
import { isFinishedNow, resumeOrderOf, workSlugKey } from './reading-schema';
import { workPercent } from './reading';
import type { CoverBook, SermonSummary } from './library-public';

/**
 * One in-progress (or just-finished) work, resolved against the public catalogs
 * for its title, cover and progress — the shape both the home "Continue reading"
 * strip and the /reading page render through `WorkCard`, so the two can't drift
 * in what a resume card looks like or how its deep-link is built.
 *
 * These are structured fields, not a formatted line: `WorkCard` composes the
 * caption (a chapter meter, a finished tally, or a sermon's reference) at the
 * single render site, so the wording lives in one place rather than being baked
 * here and overridden by a caller. Progress is device-local (`allProgress()`);
 * a work with no row in the current language is dropped rather than shown as a
 * bare slug. Only books and sermons are carried, matching the strip — a
 * biography's reading position, rare and chapter-less, has no resume card here.
 */
export type ResumeItem = ResumeBook | ResumeSermon;

type ResumeBase = {
	/** The work's own slug — for the finish / un-finish actions on the card. */
	slug: string;
	/** Stable list key (`slug` for books, `sermon:slug` for sermons). */
	key: string;
	/** Deep-link back to the exact resume point, before localisation. */
	href: string;
	title: string;
	author: string;
	/**
	 * Whether the work is finished NOW (`isFinishedNow`: the end reached or an
	 * explicit mark, and not started again since). Works for sermons too, not
	 * just books. The strip drops finished works; /reading splits on this — so
	 * a book being reread is back on the reading list, though the "Finished"
	 * total (history) still counts it.
	 */
	finished: boolean;
};

/** Each kind carries its whole work, so a card always has a cover to draw. */
export type ResumeBook = ResumeBase & {
	kind: 'book';
	/** The full book, for `<BookCover>` to draw its title. */
	book: CoverBook;
	/** Chapter meter 0–100. */
	pct: number;
	/** Last-opened chapter and total — the caption's numbers. */
	order: number;
	chapterCount: number;
};

export type ResumeSermon = ResumeBase & {
	kind: 'sermon';
	/** The full sermon, for its cover and its reference line. */
	sermon: SermonSummary;
	/** A sermon is one document: no meter. */
	pct: null;
};

/**
 * The one book `slug` from `books` as its resume card; null when they lack it.
 * The book the home hero resumes ($lib/currentBook) and the Continue widget
 * ($lib/widgetSync) both resolve it this way.
 */
export function resumeBookOf(
	books: CoverBook[],
	slug: string,
	progress: ReturnType<typeof allProgress> = resumableProgress()
): ResumeBook | null {
	const book = books.find((b) => b.slug === slug);
	if (!book) return null;
	const [item] = buildResumeItems(
		[book],
		[],
		progress.filter((p) => p.kind === 'book' && p.slug === slug)
	);
	return item?.kind === 'book' ? item : null;
}

/**
 * Resolve device-local reading progress into resume cards, newest first.
 * `books`/`sermons` are the current-language catalogs the caller already has.
 * No slicing — the strip takes its own head; /reading shows them all.
 *
 * `progress` defaults to `resumableProgress()` (less what the reader took out of Continue reading); a caller that already read it (to
 * decide something else on the same tick) passes it in to avoid a second
 * localStorage read + parse + sort.
 */
export function buildResumeItems(
	books: CoverBook[],
	sermons: SermonSummary[],
	progress: ReturnType<typeof allProgress> = resumableProgress()
): ResumeItem[] {
	const bookBySlug = new Map(books.map((b) => [b.slug, b]));
	const sermonBySlug = new Map(sermons.map((s) => [s.slug, s]));
	return progress
		.map((p): ResumeItem | null => {
			if (p.kind === 'sermon') {
				const sermon = sermonBySlug.get(p.slug);
				if (!sermon) return null;
				const resume = p.paragraph_index > 0 ? `?p=${p.paragraph_index}` : '';
				return {
					kind: 'sermon',
					slug: p.slug,
					key: workSlugKey(p.kind, p.slug),
					href: `/sermons/${p.slug}${resume}`,
					title: sermon.title,
					author: sermon.author.name,
					sermon,
					pct: null,
					finished: isFinishedNow(p)
				};
			}
			// Only books past this point — a biography's position has no resume card.
			if (p.kind !== 'book') return null;
			const book = bookBySlug.get(p.slug);
			if (!book) return null;
			return {
				kind: 'book',
				slug: p.slug,
				key: workSlugKey(p.kind, p.slug),
				href: chapterPath(book.slug, resumeOrderOf(p), book.has_modern_edition),
				title: book.title,
				author: book.author.name,
				book,
				pct: workPercent(p, book.chapter_count),
				order: resumeOrderOf(p),
				chapterCount: book.chapter_count,
				finished: isFinishedNow(p)
			};
		})
		.filter((x): x is ResumeItem => x !== null);
}
