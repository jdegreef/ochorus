import { beforeEach, describe, expect, it } from 'vitest';
import { READING_DATA_KEYS } from './reading-schema';
import {
	BIBLE_STEP,
	STEPS_KEY,
	WORDS_KEY,
	newFaithSteps,
	stepTicks,
	type StepFacts
} from './newFaithSteps';

const facts = (over: Partial<StepFacts> = {}): StepFacts => ({
	hasPlan: true,
	hasBible: true,
	hasWords: true,
	wordsKnown: 0,
	planDaysDone: 0,
	firstBook: 'the-way-to-god',
	opened: () => false,
	ticked: [],
	...over
});

describe('newFaithSteps', () => {
	it('offers every step in English, in order', () => {
		expect(newFaithSteps(facts()).map((s) => s.key)).toEqual([
			'plan',
			'book',
			'pray',
			'bible',
			'word',
			'tell',
			'church'
		]);
	});

	it('leaves out what the language has no page for', () => {
		// Swahili has the Bible but not the glossary; Hindi has neither.
		expect(newFaithSteps(facts({ hasWords: false })).map((s) => s.key)).not.toContain('word');
		const hi = newFaithSteps(
			facts({ hasPlan: false, hasBible: false, hasWords: false, firstBook: null })
		).map((s) => s.key);
		expect(hi).toEqual(['pray', 'tell', 'church']);
	});

	it('ticks reading steps from what the reader did, and keeps them ticked', () => {
		const steps = newFaithSteps(
			facts({
				planDaysDone: 1,
				wordsKnown: 2,
				opened: (slug) => slug === BIBLE_STEP,
				ticked: ['pray']
			})
		);
		const by = Object.fromEntries(steps.map((s) => [s.key, s]));
		expect(by.plan).toMatchObject({ done: true, auto: true });
		expect(by.bible).toMatchObject({ done: true, auto: true });
		expect(by.word).toMatchObject({ done: true, auto: true });
		expect(by.book).toMatchObject({ done: false, auto: false });
		expect(by.pray).toMatchObject({ done: true, auto: false });
	});
});

describe('stepTicks', () => {
	beforeEach(() => {
		localStorage.clear();
		stepTicks.load();
	});

	it('toggle and persist on this device', () => {
		expect(stepTicks.list).toEqual([]);
		stepTicks.toggle('pray');
		expect(stepTicks.list).toEqual(['pray']);
		expect(JSON.parse(localStorage.getItem(STEPS_KEY)!)).toEqual(['pray']);
		stepTicks.toggle('pray');
		expect(stepTicks.list).toEqual([]);
	});

	it('are wiped on sign-out with the rest of the reader’s data', () => {
		expect(READING_DATA_KEYS).toContain(STEPS_KEY);
		expect(READING_DATA_KEYS).toContain(WORDS_KEY);
	});

	it('survive a corrupt value', () => {
		localStorage.setItem(STEPS_KEY, '{"not":"a list"}');
		stepTicks.load();
		expect(stepTicks.list).toEqual([]);
		localStorage.setItem(STEPS_KEY, '["pray", 3]');
		stepTicks.load();
		expect(stepTicks.list).toEqual(['pray']);
	});
});
