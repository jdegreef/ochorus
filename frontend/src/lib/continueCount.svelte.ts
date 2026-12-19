import { browser } from '$app/environment';
import { readJSON, writeJSON } from './persisted';

/**
 * How many works the home page's "Continue reading" strip shows — a device
 * preference, chosen in Settings → Reading. app.html's boot script reads the
 * same key before first paint, so the strip's held space matches what it will
 * draw; keep the key, the choices and the default in step with it
 * (homeBootFlag.test.ts checks).
 */
export const CONTINUE_COUNT_KEY = 'ochorus:continue-count';
export const CONTINUE_COUNTS = [4, 6, 10] as const;
export const DEFAULT_CONTINUE_COUNT = 10;
/** The most cards the strip (and its hold) can ever draw. */
export const MAX_CONTINUE_COUNT = Math.max(...CONTINUE_COUNTS);

export function normalizeContinueCount(v: unknown): number {
	return (CONTINUE_COUNTS as readonly unknown[]).includes(v)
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
}

export const continueCount = new ContinueCount();
