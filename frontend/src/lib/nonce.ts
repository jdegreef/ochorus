/**
 * A random nonce and the SHA-256 hex Google is given in its place, for a
 * Google ID-token sign-in (One Tap on the website, the native sign-in in the
 * Android app). Google signs the hash into the token; Supabase hashes the raw
 * nonce and checks the two match, so a token lifted from elsewhere can't be
 * replayed here.
 */
export async function makeNonce(): Promise<{ raw: string; hashed: string }> {
	const bytes = crypto.getRandomValues(new Uint8Array(32));
	const raw = btoa(String.fromCharCode(...bytes));
	const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(raw));
	const hashed = Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('');
	return { raw, hashed };
}
