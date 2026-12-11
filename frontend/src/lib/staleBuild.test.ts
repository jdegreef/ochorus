import { afterEach, describe, expect, it, vi } from 'vitest';
import { armStaleBuildCheck, isHeldForStaleCheck, type StaleBuildOptions } from './staleBuild';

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
		// `import('$lib/authorDays').catch(() => null)`: no reporter ever asks.
		const { target, report } = arm({ check: async () => false });
		const { error } = preloadError(target);
		await settle();
		expect(report).not.toHaveBeenCalled();
		expect(reporterSees(error)).toBe(true);
	});

	it('treats a failed version check as a current build', async () => {
		const { target, report } = arm({ check: () => Promise.reject(new Error('offline')) });
		const { error } = preloadError(target);
		reporterSees(error);
		await settle();
		expect(report).toHaveBeenCalledExactlyOnceWith(error);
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

	it('holds nothing it was not handed', () => {
		expect(isHeldForStaleCheck(new Error('unrelated'))).toBe(false);
		expect(isHeldForStaleCheck(null)).toBe(false);
		expect(isHeldForStaleCheck('a string')).toBe(false);
	});
});
