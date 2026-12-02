/**
 * Where a first-time reader should start a book: past the front matter.
 *
 * "Begin reading" opened chapter 1, and in many classics chapter 1 is a
 * preface, a dedication or an apology in verse — The Pilgrim's Progress opened
 * on ten minutes of Bunyan defending his allegory (site review, 2 Dec 2026).
 * A newcomer's first minutes decide whether they read on, so the button opens
 * the first chapter of the work itself and the front matter is offered beside
 * it.
 *
 * Deliberately narrow: English titles only (the titles this was checked
 * against), and never "Introduction", which in this library is usually the
 * author's own opening argument (127 English books start with one) rather than
 * something to step over.
 */
const FRONT_MATTER =
	/^(?:(?:the\s+)?(?:author[’']s\s+|editor[’']s\s+|translator[’']s\s+|lecturer[’']s\s+)?(?:preface|prefatory\s+note|foreword|dedication|epistle\s+dedicatory|apology(?:\s+for\s+his\s+book)?)|to\s+the\s+reader)\b/i;

export function isFrontMatter(title: string, language: string): boolean {
	return language === 'en' && FRONT_MATTER.test(title.trim());
}

/** The order to open for a first read: the first chapter after a leading run
 *  of front matter, or the first chapter when there is none (or nothing after it). */
export function storyStart(
	chapters: readonly { order: number; title: string }[],
	language: string
): number | null {
	const first = chapters[0];
	if (!first) return null;
	const story = chapters.find((c) => !isFrontMatter(c.title, language));
	return story && story.order !== first.order ? story.order : null;
}
