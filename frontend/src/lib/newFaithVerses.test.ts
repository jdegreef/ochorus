import { beforeEach, describe, expect, it } from 'vitest';
import { HOLD_VERSES, heldVerse } from './newFaithVerses';
import { WORDS_KEY, knownWords } from './newFaithWords.svelte';

describe('HOLD_VERSES', () => {
	it('is ten distinct verses, each with a line for someone new', () => {
		expect(HOLD_VERSES).toHaveLength(10);
		expect(new Set(HOLD_VERSES.map((v) => v.ref)).size).toBe(10);
		for (const v of HOLD_VERSES) expect(v.why.length, v.ref).toBeGreaterThan(10);
	});
});

describe('heldVerse', () => {
	const v = { ref: 'Ephesians 2:8-9', why: 'A gift.' };

	it('joins the verses and links the Bible chapter at the first verse', () => {
		const held = heldVerse(v, {
			reference: 'Ephesians 2:8-9',
			version: 'Open Word Bible',
			verses: [
				{ number: 8, text: 'For it is by grace. ' },
				{ number: 9, text: 'Not by works.' }
			],
			bible_chapter: { slug: 'ephesians', order: 3 }
		});
		expect(held.text).toBe('For it is by grace. Not by works.');
		expect(held.href).toMatch(/ephesians.*#v8$/);
	});

	it('keeps the reference alone when the lookup failed', () => {
		expect(heldVerse(v, null)).toMatchObject({ text: '', href: null, ref: v.ref });
	});
});

describe('knownWords', () => {
	beforeEach(() => localStorage.clear());

	it('toggles a word on this device', () => {
		expect(knownWords.has('adoption')).toBe(false);
		knownWords.toggle('adoption');
		expect(knownWords.list).toEqual(['adoption']);
		expect(JSON.parse(localStorage.getItem(WORDS_KEY)!)).toEqual(['adoption']);
		knownWords.toggle('adoption');
		expect(knownWords.list).toEqual([]);
	});
});
