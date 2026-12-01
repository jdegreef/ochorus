import { beforeEach, describe, expect, it } from 'vitest';
import {
	BIBLE_STEP,
	STEPS_KEY,
	newFaithSteps,
	readTicks,
	toggleTick,
	type StepFacts
} from './newFaithSteps';

const facts = (over: Partial<StepFacts> = {}): StepFacts => ({
	lang: 'en',
	hasPlan: true,
	planDaysDone: 0,
	firstBook: 'the-way-to-god',
	wordsKnown: 0,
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
		expect(newFaithSteps(facts({ lang: 'sw' })).map((s) => s.key)).not.toContain('word');
		const hi = newFaithSteps(facts({ lang: 'hi', hasPlan: false, firstBook: null })).map(
			(s) => s.key
		);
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

describe('ticks', () => {
	beforeEach(() => localStorage.clear());

	it('toggle and persist on this device', () => {
		expect(readTicks()).toEqual([]);
		const one = toggleTick([], 'pray');
		expect(one).toEqual(['pray']);
		expect(readTicks()).toEqual(['pray']);
		expect(toggleTick(one, 'pray')).toEqual([]);
		expect(readTicks()).toEqual([]);
	});

	it('survive a corrupt value', () => {
		localStorage.setItem(STEPS_KEY, '{"not":"a list"}');
		expect(readTicks()).toEqual([]);
		localStorage.setItem(STEPS_KEY, '["pray", 3]');
		expect(readTicks()).toEqual(['pray']);
	});
});
