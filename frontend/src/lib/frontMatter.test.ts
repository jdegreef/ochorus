import { describe, expect, it } from 'vitest';
import { isFrontMatter, storyStart } from './frontMatter';

describe('isFrontMatter', () => {
	it.each([
		"The Author's Apology for His Book",
		'Preface',
		'The Lecturer’s Preface',
		'Prefatory Note',
		'To the Reader',
		'Dedication',
		'The Epistle Dedicatory',
		'Foreword',
		'Advertisement by the Reporter',
		'An Advertisement to the Reader',
		'The Epistle to the Reader',
		'Short Preface',
		'Preface to the Second Edition'
	])('steps over %s', (title) => expect(isFrontMatter(title, 'en')).toBe(true));

	it.each([
		'Introduction',
		'Introduction: Where We Are in the Story',
		'The First Stage',
		'Absolute Surrender'
	])('keeps %s', (title) => expect(isFrontMatter(title, 'en')).toBe(false));

	it('only reads English titles', () => {
		expect(isFrontMatter('Preface', 'fr')).toBe(false);
	});
});

describe('storyStart', () => {
	const ch = (order: number, title: string) => ({ order, title });

	it('skips a leading run of front matter', () => {
		expect(storyStart([ch(1, 'Dedication'), ch(2, 'Preface'), ch(3, 'Chapter One')], 'en')).toBe(3);
	});

	it('is null when the book opens on its story', () => {
		expect(storyStart([ch(1, 'Introduction'), ch(2, 'Preface')], 'en')).toBeNull();
	});

	it('is null when there is nothing after the front matter', () => {
		expect(storyStart([ch(1, 'Preface')], 'en')).toBeNull();
		expect(storyStart([], 'en')).toBeNull();
	});
});
