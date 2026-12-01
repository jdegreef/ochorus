import { browser } from '$app/environment';
import { readJSON, writeJSON } from './persisted';

/**
 * The ten words a reader has marked "I know this one" on New to the Faith's
 * flashcards (WordCards), on this device. Shared state, so the first-week
 * checklist's "Learn one of the ten words" (NewFaithSteps) ticks itself the
 * moment a card is marked, on the same page.
 */
export const WORDS_KEY = 'ochorus:new-faith-words';

const read = (): string[] => {
	const v = readJSON<unknown>(WORDS_KEY, []);
	return Array.isArray(v) ? v.filter((w): w is string => typeof w === 'string') : [];
};

class KnownWords {
	/** Bumped on every change so `$derived` consumers refresh. */
	ticks = $state(0);

	constructor() {
		// Another tab, a sign-in merge, or the sign-out wipe.
		if (browser) window.addEventListener('ochorus:sync', () => this.ticks++);
	}

	get list(): string[] {
		void this.ticks;
		return browser ? read() : [];
	}

	has(word: string): boolean {
		return this.list.includes(word);
	}

	toggle(word: string) {
		const now = read();
		writeJSON(WORDS_KEY, now.includes(word) ? now.filter((w) => w !== word) : [...now, word]);
		this.ticks++;
	}
}

export const knownWords = new KnownWords();
