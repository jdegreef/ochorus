/**
 * Move a reader onto the new build when a file from the old one has gone.
 *
 * Every deploy replaces the hashed files under /_app/immutable/. A reader whose
 * tab was opened before it still runs the old build, and the first time that
 * build lazily imports a file it hadn't needed yet (a reader tool, a chapter's
 * extras, the Sentry SDK itself), the file is not there: "Failed to fetch
 * dynamically imported module" in Chrome, "Importing a module script failed"
 * in Safari (Sentry OCHORUS-WEB-G / -K). SvelteKit already reloads for a
 * missing ROUTE file (it checks `updated` before its error page); nothing did
 * for these.
 *
 * Vite announces every failed lazy import with a `vite:preloadError` event on
 * the window, before the import rejects. On one, ask whether a new build is out
 * (`updated.check()`, which fetches /_app/version.json). If it is, load it: one
 * reload puts the reader on the build their click needed. If it isn't, the
 * failure is real (the CDN, the network) and is reported as before.
 *
 * The rejection itself is not cancelled (`preventDefault` would make the import
 * resolve to `undefined`, and its caller fail with a stranger error). It is
 * held instead: `isHeldForStaleCheck` tells the error reporters to drop it, and
 * the check reports it afterwards if the build turns out to be current.
 */

/** sessionStorage key: when this tab last reloaded for a new build. */
export const RELOADED_AT_KEY = 'ochorus:stale-build-reload';

/** At most one reload a minute. A build that is genuinely missing a file
 *  (a broken deploy, a stale CDN edge) must not reload the tab forever. */
export const RELOAD_COOLDOWN_MS = 60_000;

const held = new WeakSet<object>();

/** Whether `error` is a failed lazy import the stale-build check owns: the
 *  error reporters skip it, and the check reports it if it was real. */
export function isHeldForStaleCheck(error: unknown): boolean {
	return typeof error === 'object' && error !== null && held.has(error);
}

export interface StaleBuildOptions {
	/** Whether a newer build has been deployed (`updated.check` in the app). */
	check: () => Promise<boolean>;
	/** Load the new build. */
	reload: () => void;
	/** Report a failure that was not a stale build. */
	report: (error: unknown) => void;
	/** Where the reload is remembered; null when storage is blocked. */
	storage?: () => Pick<Storage, 'getItem' | 'setItem'> | null;
	now?: () => number;
	isOnline?: () => boolean;
	target?: Pick<Window, 'addEventListener' | 'removeEventListener'>;
}

/** Listen for failed lazy imports. Returns a function that stops listening
 *  (tests; the app never needs it). */
export function armStaleBuildReload({
	check,
	reload,
	report,
	storage = () => sessionStorage,
	now = Date.now,
	isOnline = () => navigator.onLine !== false,
	target = window
}: StaleBuildOptions): () => void {
	// One check for a burst of failures (a page often imports several files).
	let checking: Promise<boolean> | null = null;
	let reloading = false;

	/** Claim this tab's reload, unless it reloaded a moment ago or storage is
	 *  blocked (then there is no way to tell, and a loop is worse than an error). */
	const mayReload = (): boolean => {
		try {
			const store = storage();
			if (!store) return false;
			const last = Number(store.getItem(RELOADED_AT_KEY));
			if (last && now() - last < RELOAD_COOLDOWN_MS) return false;
			store.setItem(RELOADED_AT_KEY, String(now()));
			return true;
		} catch {
			return false;
		}
	};

	const onPreloadError = (event: Event) => {
		const error = (event as Event & { payload?: unknown }).payload;
		// Offline: the file may be fine. The reporters already drop an offline
		// reader's errors, and a reload would only show the browser's offline page.
		if (!isOnline()) return;
		if (typeof error === 'object' && error !== null) held.add(error);
		if (reloading) return; // the tab is leaving; nothing to report
		checking ??= check().catch(() => false);
		checking.then((stale) => {
			if (reloading) return;
			if (stale && mayReload()) {
				reloading = true;
				reload();
				return;
			}
			checking = null;
			report(error);
		});
	};

	target.addEventListener('vite:preloadError', onPreloadError);
	return () => target.removeEventListener('vite:preloadError', onPreloadError);
}
