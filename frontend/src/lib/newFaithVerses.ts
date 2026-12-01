import { bookChapterPath } from './reading-schema';
import type { ScriptureResult } from './scripture.svelte';

/**
 * New to the Faith's "Ten verses to hold on to" (/new/, English): the
 * promises a new believer most needs on a hard day: that they are forgiven,
 * kept and made new. The text is the Open Word Bible's (the API's
 * /api/library/scripture/, root CLAUDE.md), looked up while the page is
 * built, so the words are in the prerendered page.
 *
 * English only, as the glossary's ten words are: the API's verse text is
 * English, and there is no English fallback on a page in another language.
 */
export const VERSES_LANG = 'en';
export const VERSES_HEADING = 'Ten verses to hold on to';
export const VERSES_NOTE =
	'On a day you feel far from God, read these. They say what is true of you now, whatever you feel.';

export interface HoldVerse {
	ref: string;
	/** What it says to someone new, in a line. */
	why: string;
}

export const HOLD_VERSES: readonly HoldVerse[] = [
	{ ref: 'John 3:16', why: 'Why God sent Jesus: because he loves you.' },
	{ ref: 'John 1:12', why: 'You are God’s child now, not a visitor.' },
	{ ref: 'Ephesians 2:8-9', why: 'Saved as a gift, not earned.' },
	{ ref: 'Romans 5:1', why: 'You are at peace with God.' },
	{ ref: 'Romans 8:1', why: 'No condemnation, even on a bad day.' },
	{ ref: '1 John 1:9', why: 'When you sin again, come back. He forgives.' },
	{ ref: '2 Corinthians 5:17', why: 'You are a new person, not the old one tidied up.' },
	{ ref: 'John 10:28', why: 'No one can take you out of his hand.' },
	{ ref: 'Philippians 1:6', why: 'God finishes what he starts in you.' },
	{ ref: '1 John 5:13', why: 'You can know you have eternal life.' }
];

export interface HeldVerse extends HoldVerse {
	/** The verse text, verses joined; '' when the lookup found nothing. */
	text: string;
	/** Where the library's own Bible prints it, or null. */
	href: string | null;
}

/** A verse ready for the page, from its lookup (null when it failed). */
export function heldVerse(v: HoldVerse, found: ScriptureResult | null): HeldVerse {
	const text = found ? found.verses.map((x) => x.text.trim()).join(' ') : '';
	const at = found?.bible_chapter;
	const first = found?.verses[0]?.number;
	const href = at
		? `${bookChapterPath(at.slug, at.order, false)}${first && first > 1 ? `#v${first}` : ''}`
		: null;
	return { ...v, text, href };
}
