import { flushSync, tick } from 'svelte';
import { pager } from '#lib/paging.svelte.ts';

/** The id a `#fragment` names; a malformed one ("#50%") as it stands. */
function fragmentId(hash: string): string {
	const id = hash.slice(1);
	try {
		return decodeURIComponent(id);
	} catch {
		return id;
	}
}

/**
 * "Show more" for a list that is long only on a phone: the whole list is in the
 * HTML (the crawl, a wide screen, a reader without JavaScript), and below 640px
 * the items past the limit wear `.phone-later` (app.css), which hides them until
 * `<PhoneShowMore>` asks for the next page. Call during component setup.
 *
 * `at` says which item a `#fragment` on the page starts at. A jump row's target
 * may be among the hidden items, so a tap on such a link, or arriving with the
 * fragment in the address, shows the list that far first.
 */
export function phonePager<T>(
	items: () => T[],
	key: () => string,
	options: { page?: number; first?: number; at?: (id: string) => number | undefined } = {}
) {
	const { page = 20, first, at } = options;
	const pages = pager(items, key, page, first);

	/** True when it had to show more to reach the fragment. */
	function reach(hash: string): boolean {
		const index = hash.length > 1 ? at?.(fragmentId(hash)) : undefined;
		if (index === undefined || index < pages.visible.length) return false;
		// A few past the target, so a jump never lands on a lone last item.
		pages.reveal(Math.min(index + 4, items().length - 1));
		return true;
	}

	if (at) {
		$effect(() => {
			// Before the browser (or the router) looks for the target: capture
			// phase, and flushed, so the target is laid out when it scrolls.
			const onClick = (e: MouseEvent) => {
				const link = (e.target as Element | null)?.closest?.('a[href^="#"]');
				if (link && reach(link.getAttribute('href') ?? '')) flushSync();
			};
			document.addEventListener('click', onClick, true);
			return () => document.removeEventListener('click', onClick, true);
		});
		let landed = false;
		$effect(() => {
			if (landed) return;
			landed = true;
			const { hash } = location;
			if (reach(hash))
				void tick().then(() => document.getElementById(fragmentId(hash))?.scrollIntoView());
		});
	}

	return {
		pages,
		/** Whether item `i` waits behind "Show more" on a phone. */
		later: (i: number) => i >= pages.visible.length
	};
}
