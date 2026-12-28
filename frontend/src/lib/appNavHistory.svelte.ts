import { goto } from '$app/navigation';
import { page } from '$app/state';
import {
	EMPTY_LEDGER,
	arrive,
	backLabel,
	begin,
	canBack,
	canForward,
	cleanLabel,
	forwardLabel,
	label,
	type Ledger
} from './appNavCore';
import type { appNav as AppNavStore } from './appNav.svelte';

/**
 * The installed app's history ledger (the pure arithmetic is #lib/appNavCore),
 * loaded by #lib/appNav only in the app: never part of the website's bundle
 * in a browser tab. Its answers are in `ledger`.
 */

const KEY = 'ochorus:appnav';
/** Where SvelteKit keeps its own numbering on each history entry (its HISTORY_METADATA_KEY). */
const HISTORY_METADATA = 'sveltekit:metadata';

type Nav = typeof AppNavStore;

/** What the ledger says now: the Back button, the page menu and the swipe read it. */
export const ledger = $state({
	canBack: false,
	canForward: false,
	backLabel: '',
	forwardLabel: ''
});

function historyIndex(): number {
	const entry = history.state as Record<string, { historyIndex?: unknown } | undefined> | null;
	const i = entry?.[HISTORY_METADATA]?.historyIndex;
	return typeof i === 'number' ? i : 0;
}

function readLedger(): Ledger {
	try {
		const raw = sessionStorage.getItem(KEY);
		return raw ? { ...EMPTY_LEDGER, ...JSON.parse(raw) } : EMPTY_LEDGER;
	} catch {
		return EMPTY_LEDGER;
	}
}

export function startLedger() {
	let index = historyIndex();
	// A fresh launch (one history entry) starts a new ledger even if this
	// tab's storage kept the last one.
	let l = begin(history.length > 1 ? readLedger() : EMPTY_LEDGER, index);

	function save(next: Ledger) {
		l = next;
		ledger.canBack = canBack(l, index);
		ledger.canForward = canForward(l, index);
		ledger.backLabel = backLabel(l, index);
		ledger.forwardLabel = forwardLabel(l, index);
		try {
			sessionStorage.setItem(KEY, JSON.stringify(l));
		} catch {
			// Private mode: the ledger still lives for this document.
		}
	}
	function moveTo(next: number, push: boolean) {
		const from = index;
		index = next;
		save(arrive(l, from, next, push));
	}
	save(l);

	// An in-page #anchor is a history entry SvelteKit makes without an
	// afterNavigate (a push on hashchange; a popstate between two of them).
	// After SvelteKit's own listeners, which renumber the entry first.
	const sync = (push: boolean) => {
		const next = historyIndex();
		if (next !== index) moveTo(next, push);
	};
	window.addEventListener('hashchange', () => sync(true));
	window.addEventListener('popstate', () => setTimeout(() => sync(false)));

	return {
		leaving(name: string) {
			save(label(l, index, cleanLabel(name)));
		},
		arrived(type: string) {
			const next = historyIndex();
			if (next !== index) moveTo(next, type !== 'popstate');
		}
	};
}

/**
 * Where the Back button goes: back through this visit's own history when
 * there is some; otherwise UP — to the page's parent from its breadcrumb,
 * else Home — so a page opened from a shared link or a notification still
 * has a way out, and Back never closes the app. Null on the home page with
 * no history behind it.
 */
export function backTarget(
	nav: Nav,
	home: { label: string; href: string; back: string }
): { label: string; href?: string } | null {
	if (ledger.canBack) return { label: ledger.backLabel || home.back };
	if (nav.parent) return { label: nav.parent.name, href: nav.parent.href };
	if (page.route.id === '/') return null;
	return { label: home.label, href: home.href };
}

export function goBack(target: { href?: string } | null) {
	if (!target) return;
	// Up, not back: replace this entry, so the next Back goes up again
	// instead of returning here.
	if (target.href) void goto(target.href, { replace: true });
	else history.back();
}
