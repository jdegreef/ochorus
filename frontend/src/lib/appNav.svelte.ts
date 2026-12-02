import { browser } from '$app/environment';
import { IS_APP } from '$lib/platform';

/**
 * Finding your way around the INSTALLED app — the Capacitor build, or the
 * website added to a home screen (display-mode: standalone) — where there is
 * no browser Back, Forward, Reload or address bar (app-navigation ideas,
 * 2026-11-30). The top bar's Back button, its "•••" page menu, the edge swipe
 * and the section memory read this.
 *
 * Deliberately lean: it is on every page's critical path (the root layout,
 * TabBar, Breadcrumb). The history ledger behind Back / Forward
 * ($lib/appNavHistory) loads only where `enabled` — never in a browser tab,
 * which has its own Back — and writes its answers into the fields below.
 */

export interface Crumb {
	href: string;
	name: string;
}

/** A chapter or sermon left by a link out of the text (idea #4). */
export interface ReadingDetour {
	href: string;
	title: string;
}

interface HistoryLedger {
	leaving(name: string): void;
	arrived(type: string): void;
}

class AppNav {
	/** The installed app: Back, the page menu and the edge swipe show. */
	enabled = $state(IS_APP);
	/** Filled by $lib/appNavHistory once loaded. */
	canBack = $state(false);
	canForward = $state(false);
	backLabel = $state('');
	forwardLabel = $state('');
	/** The page's parent, from its visible breadcrumb (Breadcrumb registers it). */
	parent = $state.raw<Crumb | null>(null);
	/** Shown as "Back to reading" until the reader returns or dismisses it. */
	detour = $state.raw<ReadingDetour | null>(null);
	/** The last page visited in each section, keyed by the section's nav href. */
	#sections: Record<string, string> = {};
	#ledger: HistoryLedger | null = null;

	/** Once, from the root layout. */
	init() {
		if (!browser) return;
		this.enabled =
			IS_APP ||
			window.matchMedia?.('(display-mode: standalone)').matches ||
			(navigator as Navigator & { standalone?: boolean }).standalone === true;
		if (this.enabled)
			void import('./appNavHistory').then((m) => (this.#ledger = m.startLedger(this)));
	}

	/** Before leaving a page: its name, for the Back button that returns to it. */
	leaving(name: string) {
		this.#ledger?.leaving(name);
	}

	/** After every navigation. */
	arrived(type: string) {
		this.#ledger?.arrived(type);
	}

	/** Remember `href` as the page this section was last left on. */
	rememberSection(section: string, href: string) {
		this.#sections[section] = href;
	}

	/**
	 * Sections remember the page you left them on (idea #5): the href to go to
	 * instead of a section link's own, or null to let the link do what it does
	 * — always, outside the app, inside that section (where it goes to the
	 * section's front), or with nothing remembered.
	 */
	sectionTarget(section: string, inSection: boolean): string | null {
		const remembered = this.#sections[section];
		if (!this.enabled || inSection || !remembered) return null;
		return remembered === location.pathname + location.search ? null : remembered;
	}
}

export const appNav = new AppNav();
