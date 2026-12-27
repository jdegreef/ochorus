import { beforeEach, describe, expect, it, vi } from 'vitest';

const sb = vi.hoisted(() => ({ signOut: vi.fn() }));
const settle = vi.hoisted(() => vi.fn());

vi.mock('./supabase', async (original) => ({
	...(await original<typeof import('./supabase')>()),
	supabase: async () => ({ auth: { signOut: sb.signOut } })
}));
vi.mock('./readingSync', async (original) => {
	const mod = await original<typeof import('./readingSync')>();
	vi.spyOn(mod.readingSync, 'settle').mockImplementation(settle);
	return mod;
});

import { auth } from './auth.svelte';

const scopes = () => sb.signOut.mock.calls.map(([o]) => o.scope);

beforeEach(() => {
	sb.signOut.mockReset().mockResolvedValue({ error: null });
	settle.mockReset().mockResolvedValue(true);
	auth.signOutBlocked = false;
});

describe('signing out', () => {
	it('ends this device only', async () => {
		expect(await auth.signOut()).toBe(true);
		expect(scopes()).toEqual(['local']);
	});

	it('everywhere: the other devices first, then this one', async () => {
		expect(await auth.signOut({ everywhere: true })).toBe(true);
		expect(scopes()).toEqual(['others', 'local']);
	});

	it('everywhere, unreachable: stays signed in and says so', async () => {
		sb.signOut.mockResolvedValue({ error: new Error('offline') });
		expect(await auth.signOut({ everywhere: true })).toBe(false);
		expect(auth.signOutEverywhereFailed).toBe(true);
		expect(scopes()).toEqual(['others']);
	});

	it('the unsynced dialog finishes the sign-out it was asked about', async () => {
		settle.mockResolvedValue(false);
		expect(await auth.signOut({ everywhere: true })).toBe(false);
		await auth.signOut({ force: true });
		expect(scopes()).toEqual(['others', 'local']);
	});
});
