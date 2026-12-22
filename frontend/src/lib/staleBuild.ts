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

/**
 * The build file a failed lazy import or CSS preload names, or null: Chrome
 * says "Failed to fetch dynamically imported module: <url>", Vite "Unable to
 * preload CSS for <url>". Safari's "Importing a module script failed." names
 * none. Only this site's own `/_app/` files count; nothing else is fetched.
 */
export function failedFile(error: unknown, origin: string): string | null {
	const message = isObject(error) && 'message' in error ? String(error.message) : '';
	const found = /(https?:\/\/\S+)\s*$/.exec(message)?.[1];
	if (!found) return null;
	try {
		const url = new URL(found);
		return url.origin === origin && url.pathname.startsWith('/_app/') ? url.href : null;
	} catch {
		return null;
	}
}

/** A JS module's static imports (`import"./a.js"`, `from"./b.js"`), as Vite
 *  writes them; `import("./c.js")` is lazy, not part of this load. */
const STATIC_IMPORT = /\b(?:import|from)\s*["']([^"']+\.js)["']/g;

/** Files one probe may fetch: a route's graph is a few dozen at most. */
export const PROBE_LIMIT = 60;

/**
 * Load a build file again, and every file it statically imports, as the
 * browser would: a GET with the normal cache, through the service worker.
 * The import's error names only the module it started from, though the request
 * that failed may have been any file under it. `true` when they all load now
 * (the first attempt was the reader's connection failing), `false` when the
 * server says one is not there (a real gap in the live build: no route serves
 * HTML in a file's place, so a 404 or an HTML answer is a missing file), `null`
 * when the server cannot be reached or the graph is too big to walk.
 */
export async function probeFile(
	url: string,
	fetcher: typeof fetch = fetch
): Promise<boolean | null> {
	const seen = new Set<string>([url]);
	const queue = [url];
	while (queue.length) {
		const next = queue.shift()!;
		let res: Response;
		try {
			res = await fetcher(next);
		} catch {
			return null;
		}
		if (!res.ok || (res.headers.get('content-type') ?? '').includes('text/html')) return false;
		if (!next.endsWith('.js')) continue;
		let text: string;
		try {
			text = await res.text();
		} catch {
			return null;
		}
		for (const [, spec] of text.matchAll(STATIC_IMPORT)) {
			const dep = new URL(spec, next).href;
			if (seen.has(dep)) continue;
			if (seen.size >= PROBE_LIMIT) return null;
			seen.add(dep);
			queue.push(dep);
		}
	}
	return true;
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
	/** Fetch the failed file again (`probeFile`); absent, a failure on the
	 *  current build is reported without asking. */
	refetch?: (error: unknown) => Promise<boolean | null>;
	isOnline?: () => boolean;
	target?: Pick<Window, 'addEventListener' | 'removeEventListener'>;
}

/** Listen for failed lazy imports. Returns a function that stops listening
 *  (tests; the app never needs it). */
export function armStaleBuildCheck({
	check,
	report,
	refetch,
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
			// The build is current, so the file should be there. Ask once more:
			// if it loads now, the reader's connection dropped that one request
			// (most of these came from China and Singapore, OCHORUS-WEB-G), and it
			// stays held like any network failure. Only a file the live build
			// really lacks, or one no URL names, is reported.
			(refetch ? refetch(error).catch(() => null) : Promise.resolve(false)).then((there) => {
				if (there !== false) return;
				held.delete(error);
				if (wanted.has(error)) {
					wanted.delete(error);
					report(error);
				}
			});
		});
	};

	target.addEventListener('vite:preloadError', onPreloadError);
	return () => target.removeEventListener('vite:preloadError', onPreloadError);
}
