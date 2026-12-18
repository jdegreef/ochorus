import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createHash } from 'node:crypto';

/**
 * Sign in with Apple and Google in the iPhone app (MOBILE.md, "Sign-in in the
 * app"): Apple's sheet hands back an ID token traded with Supabase like
 * Google's; Google on iOS only beside Apple (App Store guideline 4.8); a new
 * Hide My Email account is asked whether the reader already has one; and
 * deleting an Apple account confirms with Apple first so the API can revoke.
 */
const platform = vi.hoisted(() => ({
	IS_APP: true,
	APP_PLATFORM: 'ios',
	APP_ASSET_ORIGIN: 'https://ochorus.com',
	googleIdToken: vi.fn(),
	appleSignIn: vi.fn()
}));
vi.mock('./platform', () => platform);
const config = vi.hoisted(() => ({
	SITE_URL: 'https://ochorus.com',
	API_BASE_URL: '',
	GOOGLE_CLIENT_ID: 'web.apps.googleusercontent.com',
	GOOGLE_IOS_CLIENT_ID: 'ios.apps.googleusercontent.com',
	APPLE_SIGN_IN: true
}));
vi.mock('./config', () => config);
const api = vi.hoisted(() => ({ apiFetch: vi.fn(), setAuthTokenProvider: vi.fn() }));
vi.mock('./api', () => api);

const sb = vi.hoisted(() => ({ signInWithIdToken: vi.fn(), signOut: vi.fn() }));
vi.mock('./supabase', () => ({ authEnabled: true, supabase: () => Promise.resolve({ auth: sb }) }));

const sha256 = (s: string) => createHash('sha256').update(s).digest('hex');
const appleOk = {
	idToken: 'apple-id-token',
	authorizationCode: 'code-1',
	givenName: 'Grace',
	familyName: 'Hopper'
};
const signedIn = (email: string, createdAt = new Date().toISOString()) => ({
	data: { user: { email, created_at: createdAt } },
	error: null
});

async function load() {
	vi.resetModules();
	return (await import('./auth.svelte')).auth;
}

beforeEach(() => {
	config.APPLE_SIGN_IN = true;
	config.GOOGLE_IOS_CLIENT_ID = 'ios.apps.googleusercontent.com';
	sb.signInWithIdToken.mockReset().mockResolvedValue(signedIn('grace@example.org'));
	sb.signOut.mockReset().mockResolvedValue({ error: null });
	api.apiFetch.mockReset().mockResolvedValue(undefined);
	platform.appleSignIn.mockReset().mockResolvedValue(appleOk);
	platform.googleIdToken.mockReset().mockResolvedValue({ idToken: 'google-id-token' });
});

describe('which buttons the iPhone app offers', () => {
	it('offers Apple, and Google beside it', async () => {
		const auth = await load();
		expect(auth.appleEnabled).toBe(true);
		expect(auth.googleEnabled).toBe(true);
	});

	it('never offers Google without Apple (guideline 4.8)', async () => {
		config.APPLE_SIGN_IN = false;
		const auth = await load();
		expect(auth.appleEnabled).toBe(false);
		expect(auth.googleEnabled).toBe(false);
	});

	it('offers Apple alone without the iOS Google client', async () => {
		config.GOOGLE_IOS_CLIENT_ID = '';
		const auth = await load();
		expect([auth.appleEnabled, auth.googleEnabled]).toEqual([true, false]);
	});
});

describe('Sign in with Apple', () => {
	it('trades Apple’s ID token for a session, with the raw nonce Apple was given the hash of', async () => {
		const auth = await load();
		expect(await auth.signInWithApple()).toBeNull();
		const { provider, token, nonce } = sb.signInWithIdToken.mock.calls[0][0];
		expect([provider, token]).toEqual(['apple', 'apple-id-token']);
		expect(platform.appleSignIn.mock.calls[0][0]).toBe(sha256(nonce));
		expect(auth.appleRelayPrompt).toBeNull();
	});

	it('says nothing when the reader closes Apple’s sheet', async () => {
		platform.appleSignIn.mockResolvedValue('cancelled');
		const auth = await load();
		expect(await auth.signInWithApple()).toBeNull();
		expect(sb.signInWithIdToken).not.toHaveBeenCalled();
	});

	it('reports a failure on either side as an error code', async () => {
		const auth = await load();
		platform.appleSignIn.mockResolvedValue('failed');
		expect(await auth.signInWithApple()).toBe('unexpected_failure');
		platform.appleSignIn.mockResolvedValue(appleOk);
		sb.signInWithIdToken.mockResolvedValue({ data: {}, error: { code: 'bad_jwt' } });
		expect(await auth.signInWithApple()).toBe('bad_jwt');
	});

	it('asks a NEW Hide My Email account whether the reader already has one', async () => {
		sb.signInWithIdToken.mockResolvedValue(signedIn('x7k2q9@privaterelay.appleid.com'));
		const auth = await load();
		await auth.signInWithApple();
		expect(auth.appleRelayPrompt).toEqual({ authorizationCode: 'code-1' });
	});

	it('does not ask a returning Hide My Email reader', async () => {
		sb.signInWithIdToken.mockResolvedValue(
			signedIn('x7k2q9@privaterelay.appleid.com', '2026-01-01T00:00:00Z')
		);
		const auth = await load();
		await auth.signInWithApple();
		expect(auth.appleRelayPrompt).toBeNull();
	});

	it('signs in to Google with the iOS client', async () => {
		const auth = await load();
		expect(await auth.signInWithGoogle()).toBeNull();
		expect(platform.googleIdToken.mock.calls[0][2]).toBe('ios.apps.googleusercontent.com');
		expect(sb.signInWithIdToken.mock.calls[0][0].provider).toBe('google');
	});
});

describe('deleting an Apple account', () => {
	const paths = () => api.apiFetch.mock.calls.map(([path, init]) => `${init?.method ?? 'GET'} ${path}`);

	async function appleReader() {
		const auth = await load();
		auth.user = { email: 'x7k2q9@privaterelay.appleid.com' };
		auth.providers = ['apple'];
		return auth;
	}

	it('confirms with Apple, revokes with the fresh code, then deletes', async () => {
		const auth = await appleReader();
		expect(await auth.deleteAccount()).toBe(true);
		expect(paths()).toEqual(['POST /api/auth/apple/revoke/', 'DELETE /api/auth/me/']);
		expect(JSON.parse(api.apiFetch.mock.calls[0][1].body)).toEqual({ code: 'code-1' });
	});

	it('keeps the account when the reader closes Apple’s sheet', async () => {
		platform.appleSignIn.mockResolvedValue('cancelled');
		const auth = await appleReader();
		expect(await auth.deleteAccount()).toBe(false);
		expect(api.apiFetch).not.toHaveBeenCalled();
	});

	it('still deletes when the revoke fails', async () => {
		api.apiFetch.mockImplementation((path: string) =>
			path.includes('apple') ? Promise.reject(new Error('502')) : Promise.resolve(undefined)
		);
		const auth = await appleReader();
		expect(await auth.deleteAccount()).toBe(true);
		expect(paths()).toContain('DELETE /api/auth/me/');
	});

	it('“I already have an account” revokes with the sign-in’s code and deletes', async () => {
		const auth = await appleReader();
		auth.appleRelayPrompt = { authorizationCode: 'code-from-sign-in' };
		expect(await auth.undoAppleSignup()).toBe(true);
		expect(platform.appleSignIn).not.toHaveBeenCalled();
		expect(paths()).toEqual(['POST /api/auth/apple/revoke/', 'DELETE /api/auth/me/']);
		expect(auth.appleRelayPrompt).toBeNull();
	});
});
