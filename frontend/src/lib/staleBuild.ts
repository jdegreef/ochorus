/**
 * Notice when a tab is running a build a deploy has replaced, and keep its
 * missing-file errors out of Sentry.
 *
 * Every deploy replaces the hashed files under /_app/immutable/. A reader whose
 * tab was opened before it still runs the old build, and the first time that
 * build lazily imports a file it hadn't needed yet (a route on hover or click,
 * a reader tool, a homepage shelf's table), the file is not there: "Failed to
 * fetch dynamically imported module" in Chrome, "Importing a module script
 * failed" in Safari (Sentry OCHORUS-WEB-G / -K).
 *
 * Vite announces every failed lazy import with a `vite:preloadError` event on
 * the window, before the import rejects. On one, ask whether a new build is out
 * (`updated.check()`, which fetches /_app/version.json and, when it is, sets
 * `updated.current`). Nothing reloads here: a hover preload fails the same way,
 * and reloading the page a reader is in the middle of, on a mouse movement, is
 * worse than the error. Instead the root layout's `beforeNavigate` turns the
 * reader's NEXT navigation into a full page load while `updated.current` is
 * set, so it lands on the new build (SvelteKit's documented pattern). A click
 * whose own route file is gone SvelteKit already recovers from the same way.
 *
 * The error is HELD while the check runs: the reporters ask
 * `isHeldForStaleCheck` and skip it, and the asking is remembered. If the build
 * turns out to be current, the failure is real (the CDN, the network) and is
 * released, and reported then if a reporter had wanted it. One the code caught
 * on purpose (`import(…).catch(() => null)`) never reaches a reporter, so it
 * stays unreported, as before. If the build is stale, the error is the old
 * tab's and stays held.
 *
 * A check that cannot reach the server says nothing either way: the reader's
 * connection failed, the lazy import most likely with it. That error stays
 * held too, like the API's own network failures, which Sentry never sees. It
 * once counted as a current build, so every flaky connection was reported as a
 * failed import (OCHORUS-WEB-G from a tab sixteen deploys old, in Shanghai).
 */

/** What a version check found: a newer build (`true`), this one (`false`), or
 *  nothing, because the server could not be reached (`null`). */
export type BuildCheck = boolean | null;

/**
 * Ask the server which build is live. SvelteKit's own `updated.check()` cannot
 * be used for the answer: it returns `false` when the fetch fails, which reads
 * as "current". `no-store` because a cached copy is the one answer this must
 * never give.
 */
export async function probeBuild(
	url: string,
	running: string,
	fetcher: typeof fetch = fetch
): Promise<BuildCheck> {
	try {
		const res = await fetcher(url, { cache: 'no-store' });
		if (!res.ok) return null;
		const { version } = (await res.json()) as { version?: unknown };
		return typeof version === 'string' ? version !== running : null;
	} catch {
		return null;
	}
}

const held = new WeakSet<object>();
/** Held errors a reporter tried to send: the ones nobody else handled. */
const wanted = new WeakSet<object>();

const isObject = (e: unknown): e is object => typeof e === 'object' && e !== null;

/** Whether `error` is a failed lazy import under the stale-build check. The
 *  error reporters call this and skip the error when it says true; the check
 *  reports it later if the build was current. */
export function isHeldForStaleCheck(error: unknown): boolean {
	if (!isObject(error) || !held.has(error)) return false;
	wanted.add(error);
	return true;
}

export interface StaleBuildOptions {
	/** Whether a newer build has been deployed; `null` when it can't tell. */
	check: () => Promise<BuildCheck>;
	/** Report a failure that was not a stale build. */
	report: (error: unknown) => void;
	isOnline?: () => boolean;
	target?: Pick<Window, 'addEventListener' | 'removeEventListener'>;
}

/** Listen for failed lazy imports. Returns a function that stops listening
 *  (tests; the app never needs it). */
export function armStaleBuildCheck({
	check,
	report,
	isOnline = () => navigator.onLine !== false,
	target = window
}: StaleBuildOptions): () => void {
	// One check for a burst of failures (a page often imports several files).
	let checking: Promise<BuildCheck> | null = null;
	let stale = false;

	const onPreloadError = (event: Event) => {
		const error = (event as Event & { payload?: unknown }).payload;
		// Offline: the file may be fine. The reporters already drop an offline
		// reader's errors, so there is nothing to hold.
		if (!isOnline() || !isObject(error)) return;
		held.add(error);
		if (stale) return; // the old build's noise: keep it out of Sentry
		checking ??= check().catch(() => null);
		checking.then((result) => {
			if (result === true) {
				stale = true;
				return;
			}
			checking = null;
			// Unreachable: a network failure, so it stays held and unreported.
			// The next failure asks again.
			if (result === null) return;
			held.delete(error);
			if (wanted.has(error)) {
				wanted.delete(error);
				report(error);
			}
		});
	};

	target.addEventListener('vite:preloadError', onPreloadError);
	return () => target.removeEventListener('vite:preloadError', onPreloadError);
}
