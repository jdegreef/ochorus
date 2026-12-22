import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createHash } from 'node:crypto';

/**
 * Google sign-in in the Android app: the phone's own Google account sheet
 * ($lib/platform's googleIdToken) hands back an ID token, traded with Supabase
 * exactly as One Tap's credential is. authApp.app.test.ts covers iOS, where
 * Google stays off.
 */
const platform = vi.hoisted(() => ({
	IS_APP: true,
	APP_PLATFORM: 'android',
	APP_ASSET_ORIGIN: 'https://ochorus.com',
	googleIdToken: vi.fn()
}));
vi.mock('./platform', () => platform);
vi.mock('./config', () => ({
	SITE_URL: 'https://ochorus.com',
	API_BASE_URL: '',
	GOOGLE_CLIENT_ID: 'web.apps.googleusercontent.com',
	GOOGLE_IOS_CLIENT_ID: '',
	APPLE_SIGN_IN: true
}));

const sb = vi.hoisted(() => ({ signInWithIdToken: vi.fn(), signInWithOAuth: vi.fn() }));
vi.mock('./supabase', () => ({ authEnabled: true, supabase: () => Promise.resolve({ auth: sb }) }));

const { auth } = await import('./auth.svelte');

const sha256 = (s: string) => createHash('sha256').update(s).digest('hex');

beforeEach(() => {
	sb.signInWithIdToken.mockReset().mockResolvedValue({ error: null });
	sb.signInWithOAuth.mockReset();
	platform.googleIdToken.mockReset().mockResolvedValue({ idToken: 'id-token' });
});

describe('Google sign-in in the Android app', () => {
	it('is offered on Android when the build has the web client ID, and Apple never is', () => {
		expect(auth.googleEnabled).toBe(true);
		expect(auth.appleEnabled).toBe(false);
	});

	it('trades the phone’s ID token for a session, with the raw nonce Google was given the hash of', async () => {
		expect(await auth.signInWithGoogle('/books/humility/')).toBeNull();
		expect(sb.signInWithOAuth).not.toHaveBeenCalled();
		const [clientId, hashed, iOSClientId] = platform.googleIdToken.mock.calls[0];
		expect([clientId, iOSClientId]).toEqual(['web.apps.googleusercontent.com', '']);
		const { provider, token, nonce } = sb.signInWithIdToken.mock.calls[0][0];
		expect([provider, token]).toEqual(['google', 'id-token']);
		expect(hashed).toBe(sha256(nonce));
	});

	it('says nothing when the reader closes Google’s sheet', async () => {
		platform.googleIdToken.mockResolvedValue('cancelled');
		expect(await auth.signInWithGoogle()).toBeNull();
		expect(sb.signInWithIdToken).not.toHaveBeenCalled();
	});

	it('reports a failure on either side as an error code', async () => {
		platform.googleIdToken.mockResolvedValue('failed');
		expect(await auth.signInWithGoogle()).toBe('unexpected_failure');
		platform.googleIdToken.mockResolvedValue({ idToken: 'id-token' });
		sb.signInWithIdToken.mockResolvedValue({ error: { code: 'bad_jwt' } });
		expect(await auth.signInWithGoogle()).toBe('bad_jwt');
	});
});
