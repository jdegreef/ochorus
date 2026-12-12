import { building } from '$app/environment';
import { englishDownloadedOffline, readDownloaded, storeDownloaded } from './appOffline.svelte';
import { serviceKeyHeaders } from './buildApi';
import { API_BASE_URL } from './config';
import { IS_APP } from './platform';

export class ApiError extends Error {
	status: number;
	body: unknown;
	constructor(status: number, body: unknown) {
		super(`API ${status}`);
		this.status = status;
		this.body = body;
	}
}

/**
 * The message to show for a failed call: DRF's `detail` when the API sent one,
 * else a status line, else `fallback` (not an API error at all).
 */
export function apiErrorDetail(e: unknown, fallback = 'Something went wrong.'): string {
	if (e instanceof ApiError) {
		const detail = (e.body as { detail?: unknown } | undefined)?.detail;
		return typeof detail === 'string' && detail ? detail : `Request failed (${e.status}).`;
	}
	return fallback;
}

/**
 * The body of a failed response: parsed JSON when it is JSON (DRF errors are,
 * so callers can read `.detail`), otherwise the raw text.
 *
 * ONE read. This was `res.json()` with a `res.text()` fallback in its catch —
 * but a failed `res.json()` has already consumed the stream, so the fallback
 * always rejected and was swallowed into `null`. Every non-JSON error body
 * therefore arrived as `body: null`: exactly the HTML 502/503 pages Render's
 * proxy serves during an outage, which is when the body is the only clue there
 * is. The fallback the code appeared to offer was dead from the start.
 */
async function errorBody(res: Response): Promise<unknown> {
	const text = await res.text().catch(() => null);
	// An empty body stays `null` rather than becoming `''` — callers test the
	// body for truthiness, and that is what they got before this change.
	if (!text) return null;
	try {
		return JSON.parse(text);
	} catch {
		return text;
	}
}

/**
 * The `fetch` a SvelteKit load() receives. Pass it through (the optional last
 * argument of `apiFetch` and the public loaders) from every page load.
 *
 * Why: public pages are prerendered, then HYDRATE by running load() again in the
 * browser. With the global `fetch` that second run calls the API — a round-trip
 * before the page is live, egress for every visit, and a hard dependency on the
 * API answering. Googlebot's renderer is where that bit: when it could not reach
 * the API (robots.txt, 2026-09), the load threw, the page hydrated into
 * +error.svelte, and Google indexed its noindex. SvelteKit's own `fetch` instead
 * inlines each response into the prerendered HTML (`<script
 * data-sveltekit-fetched>`) and replays it on hydration, so the API is not asked
 * at all. (The chapter routes are the one exception: their response is nearly
 * all prose the page already shows, so they hydrate from a seed plus the DOM
 * instead — $lib/chapterSeed.) A request that does not match what the
 * prerender recorded (a signed-in reader's Authorization header, a different
 * language) just goes to the network as before. Build-side CORS for these
 * fetches: see `handleFetch` in hooks.server.ts.
 */
export type Fetch = typeof fetch;

/** A GET to the API origin carrying no credentials — the only requests the web
 * build may answer from anything but the API itself ($lib/buildFetch). */
export function isAnonymousApiGet(request: Request, apiOrigin: string): boolean {
	return (
		request.method === 'GET' &&
		new URL(request.url).origin === apiOrigin &&
		!request.headers.has('authorization')
	);
}

/**
 * Supplies the current Supabase access token, if any. The auth store registers
 * this (via `setAuthTokenProvider`) so we avoid an import cycle: api ↔ auth.
 */
let tokenProvider: () => string | null = () => null;

export function setAuthTokenProvider(fn: () => string | null) {
	tokenProvider = fn;
}

/**
 * During prerender, one flaky API response fails the whole deploy: the build
 * crawls every public page, a single 5xx bubbles up as a page error, and
 * SvelteKit (rightly) refuses to ship the half-broken page. The API restarting
 * mid-build has already cost a deploy this way (2026-08-13, a 500 on one
 * Spanish sermon page), so at build time idempotent requests retry transient
 * failures — network errors and 5xx — with a short backoff before giving up.
 * The last delay is long enough to ride out a Render API restart. Persistent
 * errors still fail the build: never ship a page that is genuinely broken.
 *
 * At runtime the ladder is shorter and narrower. A signed-in reader once got
 * the 500 page on a perfectly good author page because one request landed
 * while the API was restarting (2026-10-03); a client-side navigation still
 * asks the live API, so it could happen to anyone. The browser therefore
 * retries only what a restart or a proxy swap looks like (a network error, or
 * 502/503/504 from Render's proxy), never a 500 (Django answered, and that is
 * a bug to see), and never after the request was aborted: the 15s timeout and
 * a caller's own signal both mean stop. The retries share that one timeout
 * signal, so the error UI is never pushed back past it.
 */
const BUILD_RETRY_DELAYS_MS = [1000, 4000, 10000];
/**
 * A failure shaped like the API RESTARTING (a network error, or 502/503/504
 * from Render's proxy) gets a longer ladder at build time: ~105s in all. The
 * 512 MB instance restarts under the crawl, and a restart outlasted the 15s
 * ladder above on every web deploy from 2026-11-16 to 11-19 (the Swahili home
 * page failed each time, while every endpoint answered fine minutes later).
 * A plain 500 keeps the short ladder: Django answered, so waiting will not
 * help, and a decorative endpoint that is down must not add minutes per page.
 */
const BUILD_RESTART_DELAYS_MS = [1000, 4000, 10000, 30000, 60000];
const RUNTIME_RETRY_DELAYS_MS = [700, 2500];
const RUNTIME_TRANSIENT = new Set([502, 503, 504]);

const isIdempotent = (init: RequestInit) =>
	!init.method || ['GET', 'HEAD'].includes(init.method.toUpperCase());

/**
 * A build-time request on the GLOBAL fetch (a route's `entries()`, the chapter
 * batcher's own calls) with the build's service key, so the API's guard
 * (backend common/api_guard.py) lets the build in. `OCHORUS_API_KEY` is read
 * from the build's environment, never bundled: `building` is false in the
 * browser, so this never runs there. A load()'s own fetch is left alone — its
 * headers are hashed into the inlined response's key, and hooks.server.ts adds
 * the key on that path after SvelteKit has recorded them.
 */
function withBuildKey(init: RequestInit): RequestInit {
	const key = serviceKeyHeaders(globalThis.process?.env ?? {});
	if (!Object.keys(key).length) return init;
	const headers = new Headers(init.headers);
	for (const [name, value] of Object.entries(key)) headers.set(name, value);
	return { ...init, headers };
}

/**
 * The error to throw for a failed request: when its signal aborted because of
 * the request timeout, the timeout's own TimeoutError. An engine whose fetch
 * rejects with a plain AbortError whatever the reason would otherwise make
 * every timeout look like a cancellation, and error monitoring drops those
 * ($lib/sentryScrub). Any other error comes back as it was.
 */
function abortedBy(err: unknown, signal: AbortSignal | null | undefined): unknown {
	const reason: unknown = signal?.aborted ? signal.reason : undefined;
	return (reason as Error | undefined)?.name === 'TimeoutError' ? reason : err;
}

async function robustFetch(url: string, init: RequestInit, f: Fetch = fetch): Promise<Response> {
	// The native app's build prerenders nothing, so nothing in it may ask the
	// API (vite.config.ts un-exports the routes' `entries`). Say so at once,
	// rather than after the retries below, if something new does.
	if (building && __APP__) {
		throw new Error(
			`The app build asked the API for ${url}. It prerenders nothing — see appSkipsEntries in vite.config.ts.`
		);
	}
	if (building && f === fetch) init = withBuildKey(init);
	if (!isIdempotent(init)) {
		return f(url, init).catch((err) => {
			throw abortedBy(err, init.signal);
		});
	}
	const transient = (status: number) => (building ? status >= 500 : RUNTIME_TRANSIENT.has(status));
	const ladder = (restartShaped: boolean) =>
		!building
			? RUNTIME_RETRY_DELAYS_MS
			: restartShaped
				? BUILD_RESTART_DELAYS_MS
				: BUILD_RETRY_DELAYS_MS;
	let delays = ladder(false);
	for (let attempt = 0; ; attempt++) {
		let failure: string;
		try {
			const res = await f(url, init);
			if (!transient(res.status)) return res;
			delays = ladder(RUNTIME_TRANSIENT.has(res.status));
			if (attempt >= delays.length) return res;
			failure = `${res.status}`;
		} catch (err) {
			delays = ladder(true);
			if (attempt >= delays.length || init.signal?.aborted) throw abortedBy(err, init.signal);
			failure = String(err);
		}
		const delay = delays[attempt];
		console.warn(
			`[api] ${failure} from ${url}${building ? ' during prerender' : ''} — retrying in ${delay}ms`
		);
		await new Promise((resolve) => setTimeout(resolve, delay));
	}
}

/**
 * A read of the public library through a load()'s own fetch — sent WITHOUT the
 * reader's token, so it can replay the response the prerender inlined.
 *
 * SvelteKit matches an inlined response on the request's headers as well as its
 * URL, so an `Authorization` header made every signed-in reader's hydration
 * miss and ask the live API instead. Any blip there (a restart, an OOM under a
 * prerender crawl) then threw the load, and a perfectly good prerendered page
 * hydrated into the 500 page (/am/authors/hudson-taylor, 2026-10-03) — for
 * signed-in readers only, which is why anonymous checks never saw it. No
 * library view reads the user — the invariant `library/http_cache.py` already
 * relies on to mark these responses `public` — so the token bought nothing.
 */
const isPublicLibraryRead = (path: string, init: RequestInit) =>
	path.startsWith('/api/library/') && isIdempotent(init);

/**
 * Fetch wrapper for the Django API. The library is public (AllowAny), but when a
 * user is signed in we attach their Supabase Bearer token so authenticated
 * endpoints (e.g. /api/auth/me) work.
 */
async function requestJSON<T>(path: string, init: RequestInit, f?: Fetch): Promise<T> {
	const headers = new Headers(init.headers);
	// The app's downloaded books: a public library read of a downloaded
	// edition's book or chapter answers from the phone's copy first (refreshed
	// in the background when online) — what the service worker does for the
	// website. Never an authenticated or non-library request. `IS_APP` is a
	// build-time constant, so the website has none of this. See $lib/appOffline.
	if (IS_APP && isPublicLibraryRead(path, init) && !headers.has('Authorization')) {
		const stored = await readDownloaded(path);
		if (stored !== undefined) {
			if (navigator.onLine) void refreshDownloaded(path);
			return stored as T;
		}
		// Offline, an edition downloaded through the English fallback (no row in
		// the page's language, so the API served English and that is what was
		// stored): answer as the API would — a 404 — so `localized` /
		// `localizedWithLang` fall back to the stored English, labelled English.
		if (englishDownloadedOffline(path)) throw new ApiError(404, null);
	}
	if (init.body && !headers.has('Content-Type')) {
		headers.set('Content-Type', 'application/json');
	}
	const token = f && isPublicLibraryRead(path, init) ? null : tokenProvider();
	if (token && !headers.has('Authorization')) {
		headers.set('Authorization', `Bearer ${token}`);
	}

	const res = await robustFetch(
		`${API_BASE_URL}${path}`,
		{ ...init, headers, signal: withTimeout(init.signal) },
		f
	);
	if (!res.ok) {
		// A 5xx that outlasted the build's retries must not be READ through a
		// load's fetch: reading is what inlines a response, and an inlined 503
		// would replay on every visitor's hydration — the shelf stuck on its
		// error panel instead of recovering from the live API on first visit
		// (see loadShelf). Unread, hydration fetches it fresh. A 404 is still
		// read: it's a real answer, and localizedWithLang's fallback keys on it.
		const body = building && f && res.status >= 500 ? null : await errorBody(res);
		throw new ApiError(res.status, body);
	}
	if (res.status === 204) return null as T;
	return (await res.json()) as T;
}

/**
 * A public library read as TEXT, from the network only: never the app's
 * downloaded copy, never with the reader's token. What a download stores
 * ($lib/offlineBooks in the app) — the same retries and timeout as every other
 * read, so one hung request cannot leave a download in progress for good.
 */
export async function apiFetchText(path: string): Promise<string> {
	const res = await robustFetch(`${API_BASE_URL}${path}`, { signal: withTimeout(undefined) });
	if (!res.ok) throw new ApiError(res.status, await errorBody(res));
	return res.text();
}

/** Bring the app's stored copy of `path` up to date (the service worker's
 *  stale-while-revalidate, for the app); never fatal. */
async function refreshDownloaded(path: string): Promise<void> {
	try {
		await storeDownloaded(path, await apiFetchText(path));
	} catch {
		/* offline after all, or the API is down — keep the copy we have */
	}
}

/**
 * How long a request may hang before it is abandoned.
 *
 * There was no timeout at all, so a request that never settles — a captive
 * portal, a dyno that accepted the connection and went away — left `loading`
 * true forever on every shelf and admin page. An error the reader can retry is
 * better than a spinner that never stops.
 *
 * Not applied during the build: prerender already has its own retry ladder
 * whose last delay is sized to ride out an API restart, and a 15s ceiling would
 * cut that short.
 */
const REQUEST_TIMEOUT_MS = 15_000;

/**
 * A signal that aborts after `ms`, preferring the native `AbortSignal.timeout`
 * and falling back to a manual controller where it is missing.
 *
 * `AbortSignal.timeout` and `AbortSignal.any` (below) are recent: iOS/macOS
 * Safari only gained them in 16.4 and 17.4 respectively. `withTimeout` runs on
 * EVERY request, so without this feature-detection an older-but-current mobile
 * Safari threw a `TypeError` out of the very first `apiFetch` — the whole reader
 * (shelves, search, chapter bodies all fetch through here) dead on arrival, with
 * no error UI to explain it. `AbortController` itself is universally supported
 * (Safari 11.1+), so the fallback leans on it.
 */
function timeoutSignal(ms: number): AbortSignal {
	if (typeof AbortSignal.timeout === 'function') return AbortSignal.timeout(ms);
	const controller = new AbortController();
	// A browser timer; aborting an already-settled fetch is a no-op, so the worst
	// case is one harmless fire `ms` after a request that finished sooner. The
	// reason is what the native timeout gives, so a timeout reads as one: a bare
	// abort() would surface as an AbortError, which reads as a cancellation and
	// is dropped from error monitoring ($lib/sentryScrub).
	setTimeout(() => controller.abort(new DOMException('signal timed out', 'TimeoutError')), ms);
	return controller.signal;
}

/**
 * The union of several abort signals — aborts as soon as any of them does.
 * Prefers native `AbortSignal.any`, falling back to manual linking. See
 * {@link timeoutSignal} for why the fallback has to exist.
 */
function anySignal(signals: AbortSignal[]): AbortSignal {
	if (typeof AbortSignal.any === 'function') return AbortSignal.any(signals);
	const controller = new AbortController();
	for (const signal of signals) {
		if (signal.aborted) {
			controller.abort(signal.reason);
			break;
		}
		signal.addEventListener('abort', () => controller.abort(signal.reason), { once: true });
	}
	return controller.signal;
}

function withTimeout(caller: AbortSignal | null | undefined): AbortSignal | undefined {
	if (building) return caller ?? undefined;
	const timeout = timeoutSignal(REQUEST_TIMEOUT_MS);
	// Preserve a caller's own signal (the define popover aborts on new input).
	return caller ? anySignal([caller, timeout]) : timeout;
}

/**
 * In-flight GET requests, so concurrent callers asking for the same thing make
 * one request. Keyed by path AND token: two readers never share a response, and
 * a signed-in request never resolves from an anonymous one.
 *
 * The home page alone fired `listPlans` three times, `listBooks` twice and
 * `listSermons` twice on hydration — five components asking independently, all
 * at once, so neither the HTTP cache nor the service worker could dedupe them
 * (every lookup misses before the first response lands).
 *
 * NOTE: callers share ONE response object. That matches how this codebase
 * already treats API results — every sort copies first (`[...books].sort(...)`)
 * — and a caller that mutates a response in place would now leak that into
 * every other holder. Copy before mutating.
 */
const inFlight = new Map<string, Promise<unknown>>();

/**
 * The path of the most recent plain GET `apiFetch` was asked for, set
 * synchronously as the call starts. `AdminResource` reads it straight after
 * calling its fetcher (before any `await`), which is how an admin page's last
 * response can be shown again on the next visit without every one of the ~40
 * call sites naming a cache key ($lib/adminResource.svelte).
 */
let lastGetPath: string | null = null;

/** Read and clear {@link lastGetPath}: the GET the fetcher just started, or null
 *  when it started none synchronously (or started a POST). */
export function takeLastGetPath(): string | null {
	const p = lastGetPath;
	lastGetPath = null;
	return p;
}

export function apiFetch<T = unknown>(path: string, init: RequestInit = {}, f?: Fetch): Promise<T> {
	lastGetPath = null;
	// A load()'s own `fetch` bypasses the in-flight map: each page's fetch has to
	// SEE its own request to inline the response (see {@link Fetch}), and a
	// promise borrowed from another page's load — concurrent prerendering shares
	// this module — would leave this page hydrating from the network again.
	if (f) return requestJSON<T>(path, init, f);
	const method = (init.method ?? 'GET').toUpperCase();
	// Only GETs. A POST is an action, not a question — two of them are two
	// intentions, and collapsing them would drop one.
	if (method !== 'GET' || init.body || init.signal) {
		return requestJSON<T>(path, init);
	}
	lastGetPath = path;
	const key = `${path}\u0000${tokenProvider() ?? ''}`;
	const existing = inFlight.get(key) as Promise<T> | undefined;
	if (existing) return existing;
	const request = requestJSON<T>(path, init).finally(() => inFlight.delete(key));
	inFlight.set(key, request);
	return request;
}

/**
 * Like {@link apiFetch} but returns the raw Response (with the Bearer token
 * attached) instead of parsing JSON — for downloads (CSV/blob) where a plain
 * `<a href>` can't carry the auth header.
 */
export async function apiFetchRaw(path: string, init: RequestInit = {}): Promise<Response> {
	const headers = new Headers(init.headers);
	const token = tokenProvider();
	if (token && !headers.has('Authorization')) {
		headers.set('Authorization', `Bearer ${token}`);
	}
	const res = await robustFetch(`${API_BASE_URL}${path}`, { ...init, headers });
	if (!res.ok) {
		throw new ApiError(res.status, await errorBody(res));
	}
	return res;
}
