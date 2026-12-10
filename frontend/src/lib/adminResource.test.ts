import { describe, it, expect, vi } from 'vitest';
import { ApiError } from './api';
import { AdminResource } from './adminResource.svelte';

/** A promise plus the handles to settle it later, so a test can interleave loads. */
function deferred<T>() {
	let resolve!: (v: T) => void;
	let reject!: (e: unknown) => void;
	const promise = new Promise<T>((res, rej) => {
		resolve = res;
		reject = rej;
	});
	// A rejection that nothing awaits until later is still an unhandled rejection
	// to Node; this keeps the test runner from failing on our own scaffolding.
	promise.catch(() => {});
	return { promise, resolve, reject };
}

const settle = () => new Promise((r) => setTimeout(r, 0));

describe('AdminResource', () => {
	it('classifies 401 and 403 as denied, not as an error', async () => {
		for (const status of [401, 403]) {
			const r = new AdminResource(() => Promise.reject(new ApiError(status, null)), 'fallback');
			await r.load();
			expect(r.denied, `${status} should read as denied`).toBe(true);
			expect(r.error).toBe(null);
			expect(r.loading).toBe(false);
		}
	});

	it('reports any other failure as an error, keeping the message', async () => {
		const r = new AdminResource(() => Promise.reject(new ApiError(500, null)), 'fallback');
		await r.load();
		expect(r.denied).toBe(false);
		expect(r.error).toBe('API 500');
	});

	it('falls back to the supplied message when the failure carries none', async () => {
		const r = new AdminResource(() => Promise.reject('a bare string'), 'Could not load users.');
		await r.load();
		expect(r.error).toBe('Could not load users.');
	});

	it('clears a previous denial when a later load succeeds', async () => {
		let ok = false;
		const r = new AdminResource(
			() => (ok ? Promise.resolve({ n: 1 }) : Promise.reject(new ApiError(401, null))),
			'fallback'
		);
		await r.load();
		expect(r.denied).toBe(true);
		ok = true;
		await r.load();
		expect(r.denied).toBe(false);
		expect(r.data).toEqual({ n: 1 });
	});

	// The bug the sequence guard exists for, in the order it actually happens:
	// the page mounts and fires an ANONYMOUS request, auth settles and fires an
	// authenticated one, and the anonymous 401 lands last. Without the guard the
	// admin is told they aren't authorised while holding a loaded payload.
	it('ignores a stale rejection that lands after a newer success', async () => {
		const stale = deferred<{ n: number }>();
		const fresh = deferred<{ n: number }>();
		const calls = [stale, fresh];
		let i = 0;
		const r = new AdminResource(() => calls[i++].promise, 'fallback');

		const first = r.load();
		const second = r.load();

		fresh.resolve({ n: 2 });
		await second;
		stale.reject(new ApiError(401, null));
		await first;
		await settle();

		expect(r.denied, 'the superseded 401 must not deny a loaded page').toBe(false);
		expect(r.error).toBe(null);
		expect(r.data).toEqual({ n: 2 });
		expect(r.loading, 'the superseded load must not clear the newest load state').toBe(false);
	});

	it('ignores a stale success that lands after a newer one', async () => {
		const stale = deferred<{ n: number }>();
		const fresh = deferred<{ n: number }>();
		const calls = [stale, fresh];
		let i = 0;
		const r = new AdminResource(() => calls[i++].promise, 'fallback');

		const first = r.load();
		const second = r.load();

		fresh.resolve({ n: 2 });
		await second;
		stale.resolve({ n: 1 });
		await first;
		await settle();

		expect(r.data, 'the newest payload wins regardless of landing order').toEqual({ n: 2 });
	});

	it('leaves loading true while a newer load is still in flight', async () => {
		const stale = deferred<{ n: number }>();
		const fresh = deferred<{ n: number }>();
		const calls = [stale, fresh];
		let i = 0;
		const r = new AdminResource(() => calls[i++].promise, 'fallback');

		const first = r.load();
		r.load();

		stale.resolve({ n: 1 });
		await first;
		await settle();

		expect(r.loading, 'the second request has not answered yet').toBe(true);
		fresh.resolve({ n: 2 });
		await settle();
		expect(r.loading).toBe(false);
	});

	// The follow-up requests a detail page chains off its payload must not fire
	// for a language the reader has already navigated away from.
	it('does not run onLoad for a superseded payload', async () => {
		const stale = deferred<{ n: number }>();
		const fresh = deferred<{ n: number }>();
		const calls = [stale, fresh];
		let i = 0;
		const onLoad = vi.fn();
		const r = new AdminResource(() => calls[i++].promise, 'fallback', onLoad);

		const first = r.load();
		const second = r.load();

		fresh.resolve({ n: 2 });
		await second;
		stale.resolve({ n: 1 });
		await first;
		await settle();

		expect(onLoad).toHaveBeenCalledTimes(1);
		expect(onLoad).toHaveBeenCalledWith({ n: 2 });
	});

	it('keeps the previous payload on screen while refreshing', async () => {
		const first = deferred<{ n: number }>();
		const second = deferred<{ n: number }>();
		const calls = [first, second];
		let i = 0;
		const r = new AdminResource(() => calls[i++].promise, 'fallback');

		first.resolve({ n: 1 });
		await r.load();
		expect(r.data).toEqual({ n: 1 });

		r.load();
		// `loading && !data` is what the gate renders "Loading…" on, so a refresh
		// over existing data must keep the table up rather than blanking it.
		expect(r.loading).toBe(true);
		expect(r.data).toEqual({ n: 1 });
		second.resolve({ n: 2 });
		await settle();
		expect(r.data).toEqual({ n: 2 });
	});
});

describe('AdminResource remembers the last admin response', () => {
	it('shows the previous visit while the same request is fetched again', async () => {
		const { apiFetch } = await import('./api');
		const { forgetRemembered } = await import('./adminResource.svelte');
		forgetRemembered();
		let n = 0;
		const fetchMock = vi.fn(
			async () =>
				new Response(JSON.stringify({ n: ++n }), {
					status: 200,
					headers: { 'Content-Type': 'application/json' }
				})
		);
		vi.stubGlobal('fetch', fetchMock);
		try {
			const first = new AdminResource(
				() => apiFetch<{ n: number }>('/api/admin/remember-test/'),
				'fallback'
			);
			await first.load();
			expect(first.data).toEqual({ n: 1 });

			// A new page visit: the old payload is there before the new one lands.
			const later = deferred<Response>();
			fetchMock.mockImplementationOnce(() => later.promise);
			const second = new AdminResource(
				() => apiFetch<{ n: number }>('/api/admin/remember-test/'),
				'fallback'
			);
			const loading = second.load();
			expect(second.data).toEqual({ n: 1 });
			expect(second.loading).toBe(true);
			later.resolve(
				new Response(JSON.stringify({ n: 2 }), {
					status: 200,
					headers: { 'Content-Type': 'application/json' }
				})
			);
			await loading;
			expect(second.data).toEqual({ n: 2 });
			expect(second.loading).toBe(false);
		} finally {
			vi.unstubAllGlobals();
			forgetRemembered();
		}
	});

	it('remembers nothing outside the admin API', async () => {
		const { apiFetch } = await import('./api');
		const { forgetRemembered } = await import('./adminResource.svelte');
		forgetRemembered();
		vi.stubGlobal(
			'fetch',
			vi.fn(
				async () =>
					new Response('{"n":1}', { status: 200, headers: { 'Content-Type': 'application/json' } })
			)
		);
		try {
			await new AdminResource(() => apiFetch('/api/library/books/'), 'fallback').load();
			const pending = new Promise<never>(() => {});
			vi.stubGlobal(
				'fetch',
				vi.fn(() => pending)
			);
			const again = new AdminResource(() => apiFetch('/api/library/books/'), 'fallback');
			void again.load();
			expect(again.data).toBe(null);
		} finally {
			vi.unstubAllGlobals();
		}
	});
});

describe('prefetchAdmin', () => {
	it('warms the next visit: the page opens on the prefetched answer', async () => {
		const { apiFetch } = await import('./api');
		const { auth } = await import('./auth.svelte');
		const { forgetRemembered, prefetchAdmin } = await import('./adminResource.svelte');
		forgetRemembered();
		const signedIn = auth.user;
		auth.user = { email: 'admin@example.org' };
		vi.stubGlobal(
			'fetch',
			vi.fn(
				async () =>
					new Response('{"n":7}', { status: 200, headers: { 'Content-Type': 'application/json' } })
			)
		);
		try {
			prefetchAdmin(() => apiFetch('/api/admin/prefetch-test/'));
			await settle();
			await settle();
			vi.stubGlobal(
				'fetch',
				vi.fn(() => new Promise<never>(() => {}))
			);
			const page = new AdminResource(() => apiFetch('/api/admin/prefetch-test/'), 'fallback');
			void page.load();
			expect(page.data).toEqual({ n: 7 });
		} finally {
			vi.unstubAllGlobals();
			auth.user = signedIn;
			forgetRemembered();
		}
	});
});
