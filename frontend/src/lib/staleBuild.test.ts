import { afterEach, describe, expect, it, vi } from 'vitest';
import {
	armStaleBuildCheck,
	failedFile,
	isHeldForStaleCheck,
	probeBuild,
	probeFile,
	type StaleBuildOptions
} from './staleBuild';

/** A failed lazy import, as Vite announces it before the import rejects. */
const preloadError = (
	target: EventTarget,
	error: unknown = new TypeError('Failed to fetch dynamically imported module')
) => {
	const event = new Event('vite:preloadError', { cancelable: true }) as Event & {
		payload?: unknown;
	};
	event.payload = error;
	target.dispatchEvent(event);
	return { event, error };
};

/** What Sentry's beforeSend and the lazy loader's listeners do with an error:
 *  send it unless the stale-build check holds it. */
const reporterSees = (error: unknown) => !isHeldForStaleCheck(error);

const settle = () => new Promise((r) => setTimeout(r, 0));

let disarm: (() => void) | undefined;
afterEach(() => disarm?.());

function arm(over: Partial<StaleBuildOptions> = {}) {
	const target = new EventTarget();
	const report = vi.fn();
	disarm = armStaleBuildCheck({
		check: async () => true,
		report,
		isOnline: () => true,
		target: target as unknown as Window,
		...over
	});
	return { target, report };
}

describe('armStaleBuildCheck', () => {
	it('keeps a stale build’s failure out of the reporters, for good', async () => {
		const { target, report } = arm();
		const { event, error } = preloadError(target);
		// Not cancelled: the import still rejects, so its caller fails plainly.
		expect(event.defaultPrevented).toBe(false);
		expect(reporterSees(error)).toBe(false);
		await settle();
		expect(reporterSees(error)).toBe(false);
		expect(report).not.toHaveBeenCalled();
	});

	it('checks once for a burst of failures', async () => {
		const check = vi.fn(async () => true);
		const { target } = arm({ check });
		preloadError(target);
		preloadError(target);
		preloadError(target);
		await settle();
		expect(check).toHaveBeenCalledOnce();
		// Once a deploy is known, later failures are held without another check.
		const { error } = preloadError(target);
		await settle();
		expect(check).toHaveBeenCalledOnce();
		expect(reporterSees(error)).toBe(false);
	});

	it('reports an unhandled failure once the build proves current', async () => {
		const { target, report } = arm({ check: async () => false });
		const { error } = preloadError(target);
		// The unhandled rejection reaches the reporters while the check runs.
		expect(reporterSees(error)).toBe(false);
		await settle();
		expect(report).toHaveBeenCalledExactlyOnceWith(error);
		// Released: what report() hands to Sentry now gets through beforeSend.
		expect(reporterSees(error)).toBe(true);
	});

	it('reports nothing for a failure the code caught on purpose', async () => {
		// `import('#lib/authorDays.ts').catch(() => null)`: no reporter ever asks.
		const { target, report } = arm({ check: async () => false });
		const { error } = preloadError(target);
		await settle();
		expect(report).not.toHaveBeenCalled();
		expect(reporterSees(error)).toBe(true);
	});

	it('keeps a failure held when the version check cannot reach the server', async () => {
		for (const check of [async () => null, () => Promise.reject(new Error('offline'))]) {
			const { target, report } = arm({ check });
			const { error } = preloadError(target);
			reporterSees(error);
			await settle();
			// A network failure, like the API's: not reported, and still held.
			expect(report).not.toHaveBeenCalled();
			expect(reporterSees(error)).toBe(false);
			disarm?.();
		}
	});

	it('asks again after a check that could not tell', async () => {
		const results = [null, true];
		const check = vi.fn(async () => results.shift() ?? false);
		const { target } = arm({ check });
		preloadError(target);
		await settle();
		const { error } = preloadError(target);
		await settle();
		expect(check).toHaveBeenCalledTimes(2);
		expect(reporterSees(error)).toBe(false);
	});

	it('leaves an offline reader alone: no check, nothing held', async () => {
		const check = vi.fn(async () => true);
		const { target, report } = arm({ check, isOnline: () => false });
		const { error } = preloadError(target);
		await settle();
		expect(check).not.toHaveBeenCalled();
		expect(report).not.toHaveBeenCalled();
		expect(reporterSees(error)).toBe(true);
	});

	it('keeps a current build’s failure held when the file loads on a second try', async () => {
		for (const there of [true, null]) {
			const refetch = vi.fn(async () => there);
			const { target, report } = arm({ check: async () => false, refetch });
			const { error } = preloadError(target);
			reporterSees(error);
			await settle();
			// The reader's connection dropped one request (or is down): not ours.
			expect(refetch).toHaveBeenCalledExactlyOnceWith(error);
			expect(report).not.toHaveBeenCalled();
			expect(reporterSees(error)).toBe(false);
			disarm?.();
		}
	});

	it('reports a file the current build really lacks', async () => {
		const { target, report } = arm({ check: async () => false, refetch: async () => false });
		const { error } = preloadError(target);
		reporterSees(error);
		await settle();
		expect(report).toHaveBeenCalledExactlyOnceWith(error);
		expect(reporterSees(error)).toBe(true);
	});

	it('never refetches for a stale build', async () => {
		const refetch = vi.fn(async () => false);
		const { target } = arm({ refetch });
		preloadError(target);
		await settle();
		expect(refetch).not.toHaveBeenCalled();
	});

	it('holds nothing it was not handed', () => {
		expect(isHeldForStaleCheck(new Error('unrelated'))).toBe(false);
		expect(isHeldForStaleCheck(null)).toBe(false);
		expect(isHeldForStaleCheck('a string')).toBe(false);
	});
});

describe('probeBuild', () => {
	const respond = (body: unknown, ok = true) =>
		(async () => ({ ok, json: async () => body })) as unknown as typeof fetch;

	it('tells a newer build from this one', async () => {
		expect(await probeBuild('/v', 'a', respond({ version: 'b' }))).toBe(true);
		expect(await probeBuild('/v', 'a', respond({ version: 'a' }))).toBe(false);
	});

	it('says null when it cannot tell', async () => {
		const offline = (async () => {
			throw new TypeError('Failed to fetch');
		}) as unknown as typeof fetch;
		expect(await probeBuild('/v', 'a', offline)).toBeNull();
		expect(await probeBuild('/v', 'a', respond({ version: 'b' }, false))).toBeNull();
		expect(await probeBuild('/v', 'a', respond('<html>'))).toBeNull();
	});

	it('never takes a cached answer', async () => {
		const fetcher = vi.fn(respond({ version: 'a' }));
		await probeBuild('/_app/version.json', 'a', fetcher);
		expect(fetcher).toHaveBeenCalledWith('/_app/version.json', { cache: 'no-store' });
	});
});

describe('failedFile', () => {
	const ORIGIN = 'https://ochorus.com';

	it('reads the file from Chrome’s import failure and Vite’s CSS one', () => {
		const js = `${ORIGIN}/_app/immutable/chunks/dSTyPwLr.js`;
		const css = `${ORIGIN}/_app/immutable/assets/EmptyArt.WJY3VlZi.css`;
		const imp = new TypeError(`Failed to fetch dynamically imported module: ${js}`);
		expect(failedFile(imp, ORIGIN)).toBe(js);
		expect(failedFile(new Error(`Unable to preload CSS for ${css}`), ORIGIN)).toBe(css);
	});

	it('names nothing it should not fetch', () => {
		expect(failedFile(new TypeError('Importing a module script failed.'), ORIGIN)).toBeNull();
		const elsewhere = new TypeError(
			'Failed to fetch dynamically imported module: https://x.io/_app/a.js'
		);
		expect(failedFile(elsewhere, ORIGIN)).toBeNull();
		const notBuild = new TypeError(`Failed to fetch dynamically imported module: ${ORIGIN}/api/x`);
		expect(failedFile(notBuild, ORIGIN)).toBeNull();
		expect(failedFile('a string', ORIGIN)).toBeNull();
	});
});

describe('probeFile', () => {
	const ORIGIN = 'https://ochorus.com/_app/immutable';
	/** A server holding `files` ({url: body}); anything else is a 404. */
	const serve = (files: Record<string, string>, type = 'text/javascript') =>
		vi.fn(async (url: string) =>
			url in files
				? new Response(files[url], { headers: { 'content-type': type } })
				: new Response('', { status: 404 })
		) as unknown as typeof fetch & ReturnType<typeof vi.fn>;

	it('loads the file and every file it imports, as the browser would', async () => {
		const fetcher = serve({
			[`${ORIGIN}/nodes/7.js`]: 'import{a as e}from"../chunks/A.js";import"../chunks/B.js";',
			[`${ORIGIN}/chunks/A.js`]: 'export{x}from"./B.js";const l=()=>import("./Lazy.js");',
			[`${ORIGIN}/chunks/B.js`]: 'export const b=1;'
		});
		expect(await probeFile(`${ORIGIN}/nodes/7.js`, fetcher)).toBe(true);
		// Each once, never the lazy one, with the normal cache (no init).
		expect(fetcher.mock.calls).toEqual([
			[`${ORIGIN}/nodes/7.js`],
			[`${ORIGIN}/chunks/A.js`],
			[`${ORIGIN}/chunks/B.js`]
		]);
	});

	it('finds a missing file under the one the error names', async () => {
		const fetcher = serve({ [`${ORIGIN}/nodes/7.js`]: 'import"../chunks/Gone.js";' });
		expect(await probeFile(`${ORIGIN}/nodes/7.js`, fetcher)).toBe(false);
	});

	it('calls a page in a file’s place missing', async () => {
		const fetcher = serve({ [`${ORIGIN}/a.css`]: '<html>' }, 'text/html; charset=utf-8');
		expect(await probeFile(`${ORIGIN}/a.css`, fetcher)).toBe(false);
	});

	it('says null when the server cannot be reached', async () => {
		const offline = (async () => {
			throw new TypeError('Failed to fetch');
		}) as unknown as typeof fetch;
		expect(await probeFile(`${ORIGIN}/a.js`, offline)).toBeNull();
	});
});
