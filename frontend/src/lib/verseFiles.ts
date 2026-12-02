/**
 * Verse files fetched VERBATIM from each locale's own Bible by
 * scripts/fetch-feast-verses.mjs (the holy-day verses, the shelf epigraphs):
 * one small JSON per locale, loaded lazily by the page that prints it. A
 * locale with no file prints no verse rather than another language's.
 */
export interface VerseText {
	/** The book as that Bible names it ("Romans", "Warumi"). */
	book: string;
	/** Chapter and verse in that Bible's numbering ("10:17"). */
	passage: string;
	text: string;
}

export type VerseFile<K extends string> = { bible: string } & Record<K, VerseText>;

/** A loader over one folder's `import.meta.glob` (each caller keeps its own
 *  glob, so each folder stays its own chunk): the verse in `lang`'s Bible,
 *  or null (no file for that locale, or a failed load). */
export const verseLoader =
	<K extends string>(files: Record<string, () => Promise<VerseFile<K>>>, dir: string) =>
	async (lang: string, key: K): Promise<VerseText | null> => {
		const load = files[`${dir}/${lang}.json`];
		if (!load) return null;
		try {
			return (await load())[key] ?? null;
		} catch {
			return null;
		}
	};
