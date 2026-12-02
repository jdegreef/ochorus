import { browser } from '$app/environment';
import { IS_APP } from '$lib/platform';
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

/**
 * Finding your way around the INSTALLED app — the Capacitor build, or the
 * website added to a home screen (display-mode: standalone) — where there is
 * no browser Back, Forward, Reload or address bar (app-navigation ideas,
 * 2026-11-30). The root layout feeds it every navigation; the top bar's Back
 * button, its "•••" page menu, the edge swipe and the section memory read it.
 * On the website in a browser tab `enabled` stays false and none of them
 * render: the browser already has all of this.
 *
 * Pure history arithmetic lives in $lib/appNavCore (tested there).
 */

const KEY = 'ochorus:appnav';
/** SvelteKit's own index on each history entry (its HISTORY_INDEX constant). */
const HISTORY_INDEX = 'sveltekit:history';

export interface Crumb {
	href: string;
	name: string;
}

/** A chapter or sermon left by a link out of the text (idea #4). */
export interface ReadingDetour {
	href: string;
	title: string;
}

function readLedger(): Ledger {
	try {
		const raw = sessionStorage.getItem(KEY);
		return raw ? { ...EMPTY_LEDGER, ...JSON.parse(raw) } : EMPTY_LEDGER;
	} catch {
		return EMPTY_LEDGER;
	}
}

function historyIndex(): number {
	const i = (history.state as Record<string, unknown> | null)?.[HISTORY_INDEX];
	return typeof i === 'number' ? i : 0;
}

class AppNav {
	/** The installed app: Back, the page menu and the edge swipe show. */
	enabled = $state(IS_APP);
	/** The current history entry's index. */
	index = $state(0);
	#ledger = $state.raw<Ledger>(EMPTY_LEDGER);
	/** The page's parent, from its visible breadcrumb (Breadcrumb registers it). */
	parent = $state.raw<Crumb | null>(null);
	/** The last page visited in each section, keyed by the section's nav href. */
	#sections: Record<string, string> = {};
	/** Shown as "Back to reading" until the reader returns or dismisses it. */
	detour = $state<ReadingDetour | null>(null);
	#started = false;

	/** Once, from the root layout. */
	init() {
		if (!browser) return;
		this.enabled =
			IS_APP ||
			window.matchMedia?.('(display-mode: standalone)').matches ||
			(navigator as Navigator & { standalone?: boolean }).standalone === true;
		// An in-page #anchor is a history entry SvelteKit makes without an
		// afterNavigate (a push on hashchange; a popstate between two of them),
		// so keep the index honest on those too. After SvelteKit's own
		// listeners, which renumber the entry first.
		window.addEventListener('hashchange', () => this.#sync(true));
		window.addEventListener('popstate', () => setTimeout(() => this.#sync(false)));
	}

	#sync(push: boolean) {
		if (!this.#started) return;
		const index = historyIndex();
		if (index === this.index) return;
		this.#save(arrive(this.#ledger, this.index, index, push));
		this.index = index;
	}

	get canBack() {
		return canBack(this.#ledger, this.index);
	}
	get canForward() {
		return canForward(this.#ledger, this.index);
	}
	get backLabel() {
		return backLabel(this.#ledger, this.index);
	}
	get forwardLabel() {
		return forwardLabel(this.#ledger, this.index);
	}

	/** Before leaving a page: remember its name for the Back button. */
	leaving(name: string | null | undefined) {
		if (!browser || !this.#started) return;
		this.#save(label(this.#ledger, this.index, cleanLabel(name)));
	}

	/** After every navigation, the first ('enter') included. */
	arrived(type: string) {
		if (!browser) return;
		const index = historyIndex();
		if (!this.#started) {
			this.#started = true;
			// A fresh launch (one history entry) starts a new ledger even if
			// this tab's storage kept the last one.
			this.#save(begin(history.length > 1 ? readLedger() : EMPTY_LEDGER, index));
		} else {
			this.#save(arrive(this.#ledger, this.index, index, type !== 'popstate'));
		}
		this.index = index;
	}

	/** Remember `href` as the page this section was last left on. */
	rememberSection(section: string, href: string) {
		this.#sections[section] = href;
	}
	sectionPage(section: string): string | undefined {
		return this.#sections[section];
	}

	#save(l: Ledger) {
		this.#ledger = l;
		try {
			sessionStorage.setItem(KEY, JSON.stringify(l));
		} catch {
			// Private mode: the ledger still lives for this document.
		}
	}
}

export const appNav = new AppNav();
