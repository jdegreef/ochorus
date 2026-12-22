import { browser } from '$app/environment';
import { readJSON, writeJSON } from './persisted';

/**
 * How many works the home page's "Continue reading" strip shows — a device
 * preference, chosen in Settings → Reading. app.html's boot script reads the
 * same key before first paint, so the strip's held space matches what it will
 * draw; keep the key, the range (4 to 10) and the default in step with it
 * (homeBootFlag.test.ts checks).
 */
export const CONTINUE_COUNT_KEY = 'ochorus:continue-count';
export const MIN_CONTINUE_COUNT = 4;
/** The most cards the strip (and its hold) can ever draw. */
export const MAX_CONTINUE_COUNT = 10;
export const DEFAULT_CONTINUE_COUNT = 10;

export function normalizeContinueCount(v: unknown): number {
	return Number.isInteger(v) &&
		(v as number) >= MIN_CONTINUE_COUNT &&
		(v as number) <= MAX_CONTINUE_COUNT
		? (v as number)
		: DEFAULT_CONTINUE_COUNT;
}

class ContinueCount {
	n = $state(
		browser
			? normalizeContinueCount(readJSON<unknown>(CONTINUE_COUNT_KEY, DEFAULT_CONTINUE_COUNT))
			: DEFAULT_CONTINUE_COUNT
	);

	set(n: number) {
		this.n = normalizeContinueCount(n);
		writeJSON(CONTINUE_COUNT_KEY, this.n);
	}

	/** One more or fewer, held to MIN..MAX — the Settings stepper. */
	bump(d: number) {
		this.set(Math.min(MAX_CONTINUE_COUNT, Math.max(MIN_CONTINUE_COUNT, this.n + d)));
	}
}

export const continueCount = new ContinueCount();
