/**
 * How wide a title's longest unbreakable word is, in em of the display face —
 * what a hero title beside a cover has to fit on one line of a phone's narrow
 * column. The `.title-fit` rule in app.css turns it into a font size: the
 * title stays at h1 size unless that word would not fit, and only then steps
 * down (to a floor), so a long word ("Ebyalondebwa", "Lamentations") is not
 * broken mid-word while every title that already fits looks exactly as before.
 *
 * An estimate, by script, measured in the display faces each locale renders
 * (2026-12): Hangul ~0.96em a syllable, Ethiopic ~0.75em a fidel, Latin,
 * Cyrillic and the rest ≤0.65em a character (a run of "W"/"m" runs wider,
 * which the heading's own overflow-wrap still catches), Devanagari ~0.36em a
 * code point (its clusters vary too much to count whole).
 *
 * Words break at spaces and hyphens/dashes (the browser may wrap there).
 * Chinese and Japanese wrap between any two characters and have no long
 * words to fit, so they are 0, as is an empty title.
 */
const WRAPS_ANYWHERE = /[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]/;
const HANGUL = /[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]/;
const ETHIOPIC = /[\u1200-\u139f\u2d80-\u2ddf]/;
const DEVANAGARI = /[\u0900-\u097f]/;
const GURMUKHI = /[\u0a00-\u0a7f]/;

const graphemes = (word: string): string[] =>
	typeof Intl !== 'undefined' && 'Segmenter' in Intl
		? Array.from(new Intl.Segmenter().segment(word), (s) => s.segment)
		: [...word];

function wordEm(word: string): number {
	let em = 0;
	for (const g of graphemes(word)) {
		if (HANGUL.test(g)) em += 1;
		else if (ETHIOPIC.test(g)) em += 0.78;
		// A Devanagari cluster's width follows its code points (a conjunct is
		// wide, a vowel sign narrow): ~0.36em each.
		else if (DEVANAGARI.test(g)) em += 0.36 * [...g].length;
		// Gurmukhi the same way, a little wider (Tiro Gurmukhi averages 0.40em).
		else if (GURMUKHI.test(g)) em += 0.45 * [...g].length;
		else em += 0.66;
	}
	return em;
}

export function longestWordEm(title: string | null | undefined): number {
	if (!title || WRAPS_ANYWHERE.test(title)) return 0;
	let widest = 0;
	for (const word of title.split(/[\s\-\u2010-\u2015/]+/)) widest = Math.max(widest, wordEm(word));
	// One decimal, rounded up: a stable inline style, never an underestimate.
	return Math.ceil(widest * 10) / 10;
}
