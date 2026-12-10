import { afterEach, describe, expect, it, vi } from 'vitest';
import {
	armStaleBuildReload,
	isHeldForStaleCheck,
	RELOAD_COOLDOWN_MS,
	RELOADED_AT_KEY,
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

const memoryStorage = () => {
	const map = new Map<string, string>();
	return {
		getItem: (k: string) => map.get(k) ?? null,
		setItem: (k: string, v: string) => void map.set(k, v)
	};
};

const settle = () => new Promise((r) => setTimeout(r, 0));

let disarm: (() => void) | undefined;
afterEach(() => disarm?.());

function arm(over: Partial<StaleBuildOptions> = {}) {
	const target = new EventTarget();
	const reload = vi.fn();
	const report = vi.fn();
	const store = memoryStorage();
	const opts: StaleBuildOptions = {
		check: async () => true,
		reload,
		report,
		storage: () => store,
		now: () => 1_000_000,
		isOnline: () => true,
		target: target as unknown as Window,
		...over
	};
	disarm = armStaleBuildReload(opts);
	return { target, reload, report, store };
}

describe('armStaleBuildReload', () => {
	it('reloads onto a new build, once, and reports nothing', async () => {
		const { target, reload, report } = arm();
		const { event, error } = preloadError(target);
		// Not cancelled: the import still rejects, so its caller fails plainly.
		expect(event.defaultPrevented).toBe(false);
		// Held from the reporters while the check runs.
		expect(isHeldForStaleCheck(error)).toBe(true);
		await settle();
		expect(reload).toHaveBeenCalledOnce();
		expect(report).not.toHaveBeenCalled();
	});

	it('checks once and reloads once for a burst of failures', async () => {
		const check = vi.fn(async () => true);
		const { target, reload, report } = arm({ check });
		preloadError(target);
		preloadError(target);
		preloadError(target);
		await settle();
		expect(check).toHaveBeenCalledOnce();
		expect(reload).toHaveBeenCalledOnce();
		expect(report).not.toHaveBeenCalled();
	});

	it('reports the failure when the build is current', async () => {
		const { target, reload, report } = arm({ check: async () => false });
		const { error } = preloadError(target);
		await settle();
		expect(reload).not.toHaveBeenCalled();
		expect(report).toHaveBeenCalledWith(error);
	});

	it('reports the failure when the version check itself fails', async () => {
		const { target, reload, report } = arm({
			check: async () => Promise.reject(new Error('offline'))
		});
		const { error } = preloadError(target);
		await settle();
		expect(reload).not.toHaveBeenCalled();
		expect(report).toHaveBeenCalledWith(error);
	});

	it('does not reload again within the cooldown, so a broken deploy cannot loop', async () => {
		const store = memoryStorage();
		store.setItem(RELOADED_AT_KEY, String(1_000_000 - RELOAD_COOLDOWN_MS / 2));
		const { target, reload, report } = arm({ storage: () => store });
		const { error } = preloadError(target);
		await settle();
		expect(reload).not.toHaveBeenCalled();
		expect(report).toHaveBeenCalledWith(error);
	});

	it('reloads again once the cooldown has passed', async () => {
		const store = memoryStorage();
		store.setItem(RELOADED_AT_KEY, String(1_000_000 - RELOAD_COOLDOWN_MS - 1));
		const { target, reload } = arm({ storage: () => store });
		preloadError(target);
		await settle();
		expect(reload).toHaveBeenCalledOnce();
		expect(store.getItem(RELOADED_AT_KEY)).toBe('1000000');
	});

	it('never reloads where storage is blocked: it could not tell a loop', async () => {
		const blocked = () => {
			throw new DOMException('blocked', 'SecurityError');
		};
		for (const storage of [() => null, blocked]) {
			const { target, reload, report } = arm({ storage });
			preloadError(target);
			await settle();
			expect(reload).not.toHaveBeenCalled();
			expect(report).toHaveBeenCalledOnce();
			disarm?.();
		}
	});

	it('leaves an offline reader alone: no check, no reload, nothing held', async () => {
		const check = vi.fn(async () => true);
		const { target, reload, report } = arm({ check, isOnline: () => false });
		const { error } = preloadError(target);
		await settle();
		expect(check).not.toHaveBeenCalled();
		expect(reload).not.toHaveBeenCalled();
		expect(report).not.toHaveBeenCalled();
		expect(isHeldForStaleCheck(error)).toBe(false);
	});

	it('holds nothing it was not handed', () => {
		expect(isHeldForStaleCheck(new Error('unrelated'))).toBe(false);
		expect(isHeldForStaleCheck(null)).toBe(false);
		expect(isHeldForStaleCheck('a string')).toBe(false);
	});
});
