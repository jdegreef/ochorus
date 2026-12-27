import { browser } from '$app/environment';
import { storageHealth } from './storageHealth.svelte';

/**
 * Shared page-column width for the main browse surfaces (Home, Books, Topics,
 * Plans, Sermons, Biographies, Search).
 *
 * Ported from Take Root's `contentWidth` store so the two siblings behave the
 * same way: one stored preference, stepped narrower/wider from the quick
 * settings popover, and every page follows it.
 *
 * This replaces the previous `--page-scale` approach, which multiplied each
 * page's own `max-w-*` by 0.85/1/1.18. That kept the pages at six *different*
 * base widths (Books 6xl, Topics 5xl, Biographies 4xl, Plans/Sermons 3xl…), so
 * "wide" meant something different on every page. An absolute width, shared by
 * all of them, is what makes the control feel global.
 *
 * Deliberately separate from `readerPrefs.measure`: that governs the prose
 * measure inside a chapter (a typographic concern, capped near 52rem for
 * readability), whereas this governs the page shell around it.
 */
export const WIDTH_STEPS = [48, 62, 76, 90, 104]; // rem
const DEFAULT_IDX = 2; // 76rem ≈ 1216px — close to today's Books/Topics feel
/**
 * The default on a big screen, widest first: 76rem filled under two thirds of a
 * 1920px screen and under half of a 2560px one. A reader who has chosen a width
 * keeps it. The first paint must already be right, so app.css sets the same
 * steps on `--pw` by media query (`pageWidth.svelte.test.ts` keeps the two in step);
 * these only tell the stepper where it starts from.
 */
export const WIDE_DEFAULTS = [
	{ minRem: 160, idx: 4 },
	{ minRem: 120, idx: 3 }
];
const LS_KEY = 'ochorus:page-width';

class PageWidth {
	/** The reader's own choice; null while they are on the screen's default. */
	#chosen = $state<number | null>(null);
	#auto = $state(DEFAULT_IDX);
	#watching = false;

	get idx() {
		return this.#chosen ?? this.#auto;
	}
	set idx(i: number) {
		this.#chosen = i;
	}

	/** Follow the window: it may be resized, or moved to another monitor. */
	#watchScreen() {
		if (this.#watching || !window.matchMedia) return;
		this.#watching = true;
		const steps = WIDE_DEFAULTS.map((d) => ({
			...d,
			mq: window.matchMedia(`(min-width: ${d.minRem}rem)`)
		}));
		const sync = () => (this.#auto = steps.find((s) => s.mq.matches)?.idx ?? DEFAULT_IDX);
		for (const s of steps) s.mq.addEventListener('change', sync);
		sync();
	}

	/** Adopt any stored preference. Called from the root layout on mount. */
	init() {
		if (!browser) return;
		this.#watchScreen();
		// Only adopt a *stored* value — `Number(null)` is 0, so reading the key
		// unconditionally would pin a first-time visitor to the narrowest step
		// instead of DEFAULT_IDX.
		let raw: string | null;
		try {
			raw = localStorage.getItem(LS_KEY);
		} catch {
			return; // storage blocked (or `localStorage` is null): keep the default
		}
		if (raw === null) return;
		const i = Number(raw);
		if (Number.isInteger(i) && i >= 0 && i < WIDTH_STEPS.length) this.idx = i;
	}

	/** The `--pw` declaration for an inline style: empty until the reader has
	 *  chosen a width, so app.css's default for the screen applies. */
	get css() {
		return this.#chosen === null ? '' : `--pw: ${WIDTH_STEPS[this.#chosen]}rem;`;
	}
	get atMin() {
		return this.idx === 0;
	}
	get atMax() {
		return this.idx === WIDTH_STEPS.length - 1;
	}

	/** Step the width by ±1 and persist. */
	step(delta: number) {
		this.idx = Math.min(WIDTH_STEPS.length - 1, Math.max(0, this.idx + delta));
		if (!browser) return;
		try {
			localStorage.setItem(LS_KEY, String(this.idx));
		} catch {
			storageHealth.fail();
		}
	}
}

export const pageWidth = new PageWidth();
