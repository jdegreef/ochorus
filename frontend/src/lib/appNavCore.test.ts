import { describe, expect, it } from 'vitest';
import {
	EMPTY_LEDGER,
	arrive,
	backLabel,
	begin,
	canBack,
	canForward,
	cleanLabel,
	forwardLabel,
	label,
	sectionTarget
} from './appNavCore';

describe('appNav ledger', () => {
	it('starts with nothing to go back or forward to', () => {
		const l = begin(EMPTY_LEDGER, 100);
		expect(canBack(l, 100)).toBe(false);
		expect(canForward(l, 100)).toBe(false);
	});

	it('names Back after the page left, and Forward after going back', () => {
		let l = begin(EMPTY_LEDGER, 100);
		l = label(l, 100, 'Book Series');
		l = arrive(l, 100, 101, true);
		expect(canBack(l, 101)).toBe(true);
		expect(backLabel(l, 101)).toBe('Book Series');
		l = label(l, 101, 'Anchored');
		// Back by popstate: the forward entry stays.
		l = arrive(l, 101, 100, false);
		expect(canForward(l, 100)).toBe(true);
		expect(forwardLabel(l, 100)).toBe('Anchored');
	});

	it('drops the forward entries a new push discards', () => {
		let l = begin(EMPTY_LEDGER, 1);
		l = label(l, 1, 'A');
		l = arrive(l, 1, 2, true);
		l = label(l, 2, 'B');
		l = arrive(l, 2, 1, false);
		l = arrive(l, 1, 2, true); // a different page at index 2
		expect(canForward(l, 2)).toBe(false);
		expect(l.labels['2']).toBeUndefined();
	});

	it('never goes back past where the visit started, even after a reload', () => {
		let l = begin(EMPTY_LEDGER, 50);
		l = arrive(l, 50, 51, true);
		l = begin(l, 51); // reload on the second page keeps the start
		expect(canBack(l, 51)).toBe(true);
		expect(begin(l, 10).start).toBe(10); // an older index is a new visit
	});

	it('carries on across a full-document hop to an unrelated index', () => {
		let l = begin(EMPTY_LEDGER, 5);
		l = label(l, 5, 'Home');
		l = begin(l, 9_000); // the new document's first entry
		expect(canBack(l, 9_000)).toBe(true);
		expect(backLabel(l, 9_000)).toBe('Home');
		l = arrive(l, 9_000, 5, false);
		expect(canForward(l, 5)).toBe(true);
	});

	it('a replaceState goto adds no entry and keeps the Back label', () => {
		let l = begin(EMPTY_LEDGER, 1);
		l = label(l, 1, 'Home');
		l = arrive(l, 1, 2, true);
		l = label(l, 2, 'Books');
		l = arrive(l, 2, 2, true); // a filter tap: same index
		expect(backLabel(l, 2)).toBe('Home');
		expect(canForward(l, 2)).toBe(false);
	});
});

describe('cleanLabel', () => {
	it('collapses space and drops the site suffix', () => {
		expect(cleanLabel('  Book\n Series — Ochorus ')).toBe('Book Series');
		expect(cleanLabel(undefined)).toBe('');
	});
});

describe('sectionTarget', () => {
	it('returns to the remembered page from another section', () => {
		expect(sectionTarget('/series/anchored', false, '/sermons')).toBe('/series/anchored');
	});
	it('lets the link go to the front from inside the section', () => {
		expect(sectionTarget('/series/anchored', true, '/series/anchored')).toBeNull();
	});
	it('does nothing with no memory', () => {
		expect(sectionTarget(undefined, false, '/sermons')).toBeNull();
	});
});
