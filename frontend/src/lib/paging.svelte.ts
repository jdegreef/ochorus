import { tick } from 'svelte';
import type { Snapshot } from '@sveltejs/kit';

/**
 * "Show more" paging for a flat shelf: the first `first` items (default: one
 * `page`), then another `page` per tap. A separate first size lets a grid open
 * on a full row when the batch isn't a multiple of its column count. The count
 * belongs to one view — `key()` names it (the filters and sort, spelled out) —
 * so a new filter starts over at the first page. Kept as
 * (key, count) rather than reset in an effect: an $effect that writes state is
 * a $derived in disguise (frontend/CLAUDE.md). Call during component setup.
 *
 * `capture()` / `restore()` are for the route's snapshot — see `pagedSnapshot`
 * below. A restored count only applies while its view key still matches.
 */
export type PagerState = { key: string; count: number };

export function pager<T>(
	items: () => T[],
	key: () => string,
	page: number | (() => number) = 24,
	first?: number
) {
	// A getter keeps a prop-driven page size reactive (and stays a plain number
	// for every existing caller).
	const size = () => (typeof page === 'function' ? page() : page);
	const start = () => first ?? size();
	let expanded = $state({ key: '', count: start() });
	const limit = $derived(expanded.key === key() ? expanded.count : start());
	const visible = $derived(items().slice(0, limit));
	const remaining = $derived(items().length - visible.length);
	return {
		get visible() {
			return visible;
		},
		get remaining() {
			return remaining;
		},
		/** How many the next tap adds — the button's number. */
		get next() {
			return Math.min(size(), remaining);
		},
		more() {
			expanded = { key: key(), count: limit + size() };
		},
		/** Show at least through `index` (a jump to an item not painted yet). */
		reveal(index: number) {
			const n = start();
			const need = index < n ? n : n + Math.ceil((index + 1 - n) / size()) * size();
			if (need > limit) expanded = { key: key(), count: need };
		},
		capture(): PagerState {
			return { key: key(), count: limit };
		},
		restore(s: PagerState | undefined) {
			if (s) expanded = s;
		}
	};
}
export type Pager = ReturnType<typeof pager>;

/** Several pagers on one page, as the one `pagedSnapshot` takes. */
export function pagerGroup(pagers: Pick<Pager, 'capture' | 'restore'>[]) {
	return {
		capture: (): PagerState[] => pagers.map((p) => p.capture()),
		restore: (states: PagerState[] | undefined) =>
			pagers.forEach((p, i) => p.restore(states?.[i]))
	};
}

/**
 * A route's SvelteKit `snapshot` for a paged shelf, so Back from an item lands
 * where you were. Without it the shelf re-mounted at one page and the restored
 * scroll position — past that page's end — clamped to the bottom.
 *
 * It carries its own scroll position because SvelteKit restores a snapshot
 * AFTER it restores scroll (client.js: scrollTo, then restore_snapshot on
 * popstate): by then the scroll has clamped to the short page, and the browser's
 * scroll anchoring rides the footer down as the restored rows render. So:
 * restore the count, wait for the rows, then put the scroll back. A shelf
 * component exposes its pager as `export const pages`.
 */
export function pagedSnapshot<S = PagerState>(
	pages: () => { capture(): S | undefined; restore(s: S | undefined): void } | undefined
): Snapshot<{ paging: S | undefined; y: number }> {
	return {
		capture: () => ({ paging: pages()?.capture(), y: scrollY }),
		restore: async ({ paging, y }) => {
			pages()?.restore(paging);
			await tick();
			// …and one frame for layout, so the page is its full height again —
			// unless the reader has already navigated on.
			const here = location.href;
			requestAnimationFrame(() => {
				if (location.href === here) scrollTo(0, y);
			});
		}
	};
}
