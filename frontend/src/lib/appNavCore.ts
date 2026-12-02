/**
 * The pure half of $lib/appNav: the in-app history ledger the installed app's
 * Back / Forward controls read, kept free of the DOM and of Svelte so it is
 * unit-tested directly (appNavCore.test.ts).
 *
 * SvelteKit numbers every history entry it makes (`history.state['sveltekit:history']`):
 * a push is the previous index + 1, a popstate restores the entry's own
 * index. The ledger notes the index the visit STARTED on — anything below it
 * belongs to whatever was open before the app (or nothing, in a home-screen
 * app), so Back must not go there — the furthest index a push reached (what
 * Forward can return to), each entry's page name, and which entry led to
 * which (a full-document load between locales starts a fresh, unrelated
 * index, so "index − 1" is only the fallback).
 */

export interface Ledger {
	/** The index the visit started on: Back never goes below it. */
	start: number;
	/** The furthest index a push reached; popstate never moves it. */
	max: number;
	/** The page name shown at each index, for "‹ Book Series". */
	labels: Record<string, string>;
	/** The index each pushed entry was reached from. */
	prev: Record<string, number>;
	/** The index the visit was last on (a full-document load continues from it). */
	last?: number;
}

export const EMPTY_LEDGER: Ledger = { start: 0, max: 0, labels: {}, prev: {} };

/** Labels kept: enough for a long session, small enough for sessionStorage. */
const KEEP = 60;

/** A page name fit for a button: whitespace collapsed, a site suffix dropped. */
export function cleanLabel(text: string | null | undefined): string {
	const s = (text ?? '').replace(/\s+/g, ' ').trim();
	// <title> fallbacks end " — Ochorus" / " | Ochorus".
	return s.replace(/\s+[—|–-]\s+Ochorus$/u, '').trim();
}

/**
 * A document's first entry. Inside a visit already under way (a reload, or a
 * full-document hop between locales) the ledger carries on — the hop as a
 * push from the entry it left; otherwise the ledger starts here.
 */
export function begin(l: Ledger, index: number): Ledger {
	if (!l.start || index < l.start)
		return { start: index, max: index, labels: {}, prev: {}, last: index };
	if (l.last !== undefined && index > l.last && !(index in l.prev))
		return arrive(l, l.last, index, true);
	return { ...l, last: index };
}

/** A navigation landed on `index`, from `from` (a push) or by popstate. */
export function arrive(l: Ledger, from: number, index: number, push: boolean): Ledger {
	// A popstate, or a replaceState goto (same index): no new entry.
	if (!push || index === from) return { ...l, last: index };
	// A push drops every forward entry the browser just dropped.
	const kept = ([k]: [string, unknown]) => Number(k) <= from;
	const labels = Object.fromEntries(Object.entries(l.labels).filter(kept));
	const prev = { ...Object.fromEntries(Object.entries(l.prev).filter(kept)), [index]: from };
	return trim({ ...l, max: index, prev, labels, last: index });
}

/** Name the entry being left. */
export function label(l: Ledger, index: number, name: string): Ledger {
	if (!name) return l;
	return trim({ ...l, labels: { ...l.labels, [index]: name } });
}

export function canBack(l: Ledger, index: number): boolean {
	return index > l.start;
}

export function canForward(l: Ledger, index: number): boolean {
	return index < l.max;
}

/** The name of the entry Back returns to ('' when unknown). */
export function backLabel(l: Ledger, index: number): string {
	return l.labels[l.prev[index] ?? index - 1] ?? '';
}

/** The name of the entry Forward returns to ('' when unknown). */
export function forwardLabel(l: Ledger, index: number): string {
	const next = Object.entries(l.prev).find(([, from]) => from === index)?.[0];
	return l.labels[next ?? index + 1] ?? '';
}

function trim(l: Ledger): Ledger {
	const keys = Object.keys(l.labels)
		.map(Number)
		.sort((a, b) => a - b);
	if (keys.length <= KEEP) return l;
	const drop = new Set(keys.slice(0, keys.length - KEEP).map(String));
	return {
		...l,
		labels: Object.fromEntries(Object.entries(l.labels).filter(([k]) => !drop.has(k))),
		prev: Object.fromEntries(Object.entries(l.prev).filter(([k]) => !drop.has(k)))
	};
}

/**
 * Sections remember the page you left them on (idea #5): tapping a section
 * you are NOT in returns to that page; tapping the one you ARE in goes to its
 * front. Returns the href to go to instead of the link's own, or null to let
 * the link do what it does.
 */
export function sectionTarget(
	remembered: string | undefined,
	inSection: boolean,
	current: string
): string | null {
	if (inSection || !remembered || remembered === current) return null;
	return remembered;
}
