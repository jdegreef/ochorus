import { beforeEach, describe, expect, it, vi } from 'vitest';

// An anonymous reader with nothing to restore never downloads the Supabase
// client; a stored session, a sign-in under way, another tab signing in or the
// reader's own sign-in action loads it.
const loads = vi.hoisted(() => ({ n: 0 }));
const signInWithPassword = vi.fn().mockResolvedValue({ data: {}, error: null });
vi.mock('./supabase', () => ({
	authEnabled: true,
	supabase: () => {
		loads.n++;
		return Promise.resolve({
			auth: {
				getSession: async () => ({ data: { session: null } }),
				onAuthStateChange: () => ({ data: { subscription: { unsubscribe() {} } } }),
				signInWithPassword
			}
		});
	}
}));
vi.mock('./readingSync', () => ({
	readingSync: { setSignedIn() {}, mergeOnSignIn: async () => {}, endSession() {}, restoreStash() {} }
}));

async function freshAuth() {
	vi.resetModules();
	const { auth, signInPending } = await import('./auth.svelte');
	return { auth, signInPending };
}

beforeEach(() => {
	localStorage.clear();
	loads.n = 0;
	window.history.replaceState(null, '', '/');
});

describe('the Supabase client loads only when there is a session to serve', () => {
	it('stays unloaded for an anonymous reader, who is still initialized', async () => {
		const { auth } = await freshAuth();
		await auth.init();
		expect(loads.n).toBe(0);
		expect(auth.initialized).toBe(true);
		expect(auth.user).toBeNull();
	});

	it('loads for a stored session, a PKCE verifier or a sign-in redirect', async () => {
		const { signInPending } = await freshAuth();
		expect(signInPending()).toBe(false);
		localStorage.setItem('sb-x-auth-token', JSON.stringify({ refresh_token: 'r', user: { email: 'a@b.c' } }));
		expect(signInPending()).toBe(true);
		localStorage.clear();
		localStorage.setItem('sb-x-auth-token-code-verifier', '"v"');
		expect(signInPending()).toBe(true);
		localStorage.clear();
		window.history.replaceState(null, '', '/?code=abc');
		expect(signInPending()).toBe(true);
	});

	it('loads when another tab signs in', async () => {
		const { auth } = await freshAuth();
		await auth.init();
		window.dispatchEvent(new StorageEvent('storage', { key: 'sb-x-auth-token' }));
		await vi.waitFor(() => expect(loads.n).toBeGreaterThan(0));
	});

	it("connects before the reader's own sign-in, so its session is followed", async () => {
		const { auth } = await freshAuth();
		await auth.init();
		await auth.signIn('a@b.c', 'pw');
		expect(signInWithPassword).toHaveBeenCalled();
		expect(loads.n).toBeGreaterThan(0);
	});
});
