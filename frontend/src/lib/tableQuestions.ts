/**
 * "A question for the table": one question per Brave for God story, for a
 * parent to ask at dinner after reading it — shown under the chapter and on
 * the Tonight's story card. One file per language under `tableQuestions/`,
 * keyed by book slug, then the question for each chapter in order (chapter 1
 * first). The stories are one chapter each, and chapter order is the same in
 * every language. A language with no file shows no question (no English
 * fallback).
 *
 * The files load on demand, one language at a time: all fourteen together are
 * ~50 KB, and only four books ever ask for them — so no other page, and no
 * other language, pays for them.
 */
export type TableQuestions = Record<string, readonly string[]>;

const FILES = import.meta.glob<TableQuestions>('./tableQuestions/*.json', { import: 'default' });

/** The books that have questions (every language file carries the same four). */
export const TABLE_QUESTION_BOOKS: ReadonlySet<string> = new Set([
	'brave-for-god',
	'brave-for-god-2',
	'brave-for-god-3',
	'brave-for-god-4'
]);

/** One language's questions, or null where that language has none. */
export async function loadTableQuestions(language: string): Promise<TableQuestions | null> {
	const load = FILES[`./tableQuestions/${language}.json`];
	return load ? load() : null;
}

/** The question for one chapter, from an already-loaded set. */
export function pickTableQuestion(
	set: TableQuestions | null,
	book: string,
	order: number
): string | null {
	return set?.[book]?.[order - 1] ?? null;
}

/** The question for one chapter in one language, or null where there is none.
 *  Loads nothing for a book outside the four. */
export async function tableQuestion(
	book: string,
	order: number,
	language: string
): Promise<string | null> {
	if (!TABLE_QUESTION_BOOKS.has(book)) return null;
	return pickTableQuestion(await loadTableQuestions(language), book, order);
}
