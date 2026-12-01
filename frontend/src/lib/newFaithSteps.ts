import { DeviceSet } from './deviceSet.svelte';
import { NEW_FAITH_STEPS_KEY, NEW_FAITH_WORDS_KEY } from './reading-schema';

/**
 * New to the Faith's "Your first seven days" (/new/, $lib/newFaith): a short
 * list of small things for someone's first week. Kept on this device only,
 * like the reader's other stores ($lib/persisted), and gentle by design: it
 * counts what is done and never what was missed — no streak, no dates, no
 * "you're behind" (a missed day must not read as a failure to someone new).
 *
 * Steps the reader does on Ochorus tick themselves from what they have done
 * here (the plan's day 1, a chapter opened), as the /welcome checklist's do;
 * the rest (pray, tell someone, go to church) are theirs to tick, because
 * only they know.
 */

export type StepKey = 'plan' | 'book' | 'pray' | 'bible' | 'word' | 'tell' | 'church';

export interface Step {
	key: StepKey;
	done: boolean;
	/** Ticked by what the reader did on Ochorus, so not theirs to untick. */
	auto: boolean;
}

/** The reader's own ticks, by step key. */
export const STEPS_KEY = NEW_FAITH_STEPS_KEY;

/** The first Bible chapter the list sends a reader to: John 1. */
export const BIBLE_STEP = 'gospel-of-john';

export interface StepFacts {
	/** The New to the Faith plan exists in this language. */
	hasPlan: boolean;
	/** The library's Bible exists in this language (the page links John 1). */
	hasBible: boolean;
	/** The page shows the ten words (English only, like the glossary). */
	hasWords: boolean;
	/** How many of the ten words the reader has marked known (WordCards). */
	wordsKnown: number;
	/** Days of that plan the reader has marked done. */
	planDaysDone: number;
	/** The first book's slug, when the language has one. */
	firstBook: string | null;
	/** Whether the reader has opened a chapter of `slug` on this device. */
	opened: (slug: string) => boolean;
	ticked: readonly string[];
}

/** The steps this language can offer, in order, each with whether it's done. */
export function newFaithSteps(f: StepFacts): Step[] {
	const mine = new Set(f.ticked);
	const step = (key: StepKey, auto = false): Step => ({ key, auto, done: auto || mine.has(key) });
	const steps: Step[] = [];
	if (f.hasPlan) steps.push(step('plan', f.planDaysDone > 0));
	if (f.firstBook) steps.push(step('book', f.opened(f.firstBook)));
	steps.push(step('pray'));
	if (f.hasBible) steps.push(step('bible', f.opened(BIBLE_STEP)));
	if (f.hasWords) steps.push(step('word', f.wordsKnown > 0));
	steps.push(step('tell'), step('church'));
	return steps;
}

/** The reader's own ticks, on this device. */
export const stepTicks = new DeviceSet(STEPS_KEY);

/** The ten words the reader has marked "I know this one" on the flashcards
 *  (WordCards); marking one ticks the "word" step on the same page. */
export const WORDS_KEY = NEW_FAITH_WORDS_KEY;
export const knownWords = new DeviceSet(WORDS_KEY);
