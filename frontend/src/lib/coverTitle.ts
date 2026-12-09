/**
 * The title a cover SETS: the book's short `cover_title` when it has one, else
 * its title. One function so `BookCover` and the share-twin script
 * (`generate-cover-og.mjs`) cannot disagree.
 *
 * Its own module rather than a line in `coverCardMarkup.ts` because the twin
 * script digests that file: any edit there redraws every card in the library.
 *
 * `tests_fixture._cover_title` is its Python twin (the twin digest is
 * recomputed there): change one, change both. Neither trims — the fixture
 * gate rejects an untrimmed value instead, so the two cannot disagree on
 * what whitespace is.
 *
 * Only the drawn words. A cover's accessible name, the book page, search and
 * every other surface keep the full title.
 */
export function coverTitle(book: { title: string; cover_title?: string | null }): string {
	return book.cover_title || book.title;
}

/**
 * A young-reader edition's title split into the WORDS a cover sets large and
 * the EDITION it sets as a tracked line under them: « Absolute Surrender (For
 * Teens) » → `Absolute Surrender` + `For Teens`, es « El progreso del peregrino
 * (para jóvenes) » → … + `para jóvenes`. The designed English covers have
 * always set the edition that way ("— FOR TEENS —"); the painted and drawn
 * ones carried it as a bracket inside the display type, a whole line of it,
 * in four capitalisations across the translations (2026-11-01).
 *
 * Only a young edition (slug `<base>-teens` / `<base>-children`, the
 * sibling-editions convention) whose set title ENDS in a bracket — so *Come Ye
 * Children* keeps its words, and a title with no bracket is set as it was.
 */
export function editionOf(slug: string, title: string): { words: string; edition: string | null } {
	if (!/-(teens|children)$/.test(slug)) return { words: title, edition: null };
	const m = /^(.*\S)\s*[(（]([^()（）]+)[)）]\s*$/u.exec(title);
	return m ? { words: m[1], edition: m[2].trim() } : { words: title, edition: null };
}

/** Past this, a subtitle is a title page's whole second paragraph. */
const LONG_SUBTITLE = 90;

/**
 * The subtitle a cover SETS: the whole of it, unless it runs past
 * `LONG_SUBTITLE` and has a clause to stop at — « The Nature and Power of It;
 * the Danger of Entering into It; and the Means of Preventing That Danger » is
 * set as « The Nature and Power of It », « Fort dans la tempête: du courage
 * quand… » as « Fort dans la tempête ». A long subtitle with no such break is
 * set whole and left to the three-line clamp in `cover-type.css`, because
 * cutting a phrase mid-thought would change what it says. Only the drawn words:
 * the book page and every digest keep the full subtitle.
 */
export function coverSubtitle(subtitle: string | null | undefined): string {
	const s = (subtitle ?? '').trim();
	if (s.length <= LONG_SUBTITLE) return s;
	const m = /^(.{12,}?)\s*[:;：；]\s/u.exec(s);
	return m ? m[1] : s;
}

/** Particles and endings that close a Japanese phrase (bunsetsu): a line may
 *  break after one, never before. */
const JA_CLOSERS = new Set([
	'は',
	'が',
	'を',
	'に',
	'へ',
	'と',
	'で',
	'の',
	'も',
	'や',
	'な',
	'から',
	'まで',
	'より',
	'について',
	'として',
	'には',
	'では',
	'への',
	'との',
	'へと',
	'・',
	'、'
]);

/**
 * A Japanese cover line cut into phrases, the places a typesetter would let it
 * break: キリストに|とどまれ, not キリストにとど|まれ. Both renderers join them
 * with `<wbr>` under `word-break: keep-all`, so a line breaks between phrases
 * and nowhere else (cover ideas #1). `word-break: auto-phrase` was meant to do
 * this, but the Chromium that draws the share twins ships without the phrase
 * model and broke mid-word anyway.
 *
 * Words come from `Intl.Segmenter` (ICU's dictionary, in every browser and in
 * Node); a break is allowed after a particle or ・/、, unless the next word is
 * itself a particle. Every other language is one part.
 */
export function phrases(text: string, lang: string): string[] {
	if (lang.split('-')[0] !== 'ja' || typeof Intl.Segmenter !== 'function') return [text];
	const words = [...new Intl.Segmenter('ja', { granularity: 'word' }).segment(text)].map(
		(s) => s.segment
	);
	const parts: string[] = [];
	let current = '';
	words.forEach((word, i) => {
		if (i && current && JA_CLOSERS.has(words[i - 1]) && !JA_CLOSERS.has(word)) {
			parts.push(current);
			current = '';
		}
		current += word;
	});
	if (current) parts.push(current);
	return parts;
}
