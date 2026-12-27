import { browser } from '$app/environment';
import { AUTH_NOT_CONFIGURED } from './authErrors';
import { apiFetch, setAuthTokenProvider } from './api';
import { authEnabled, supabase } from './supabase';
import { APP_PLATFORM, IS_APP, appleSignIn, googleIdToken } from './platform';
import { makeNonce } from './nonce';
import { APPLE_SIGN_IN, GOOGLE_CLIENT_ID, GOOGLE_IOS_CLIENT_ID, SITE_URL } from './config';
import { readerPrefs } from './readerPrefs.svelte';
import { listen } from './listen.svelte';
import { theme, normalizePref } from './theme.svelte';
import { welcome } from './welcome.svelte';
import { palette } from './palette.svelte';
import { readingGoal } from './readingGoal.svelte';
import { normalizePalette } from './palettes';
import { lang } from './lang.svelte';
import { readingSync } from './readingSync';
import { signupSource } from './signupSource';
import { type AdminScope, type Scopes, can as canDo, hasAnyAdminAccess } from './adminAccess';
import { cutText } from './strings';

export interface Profile {
	email: string;
	display_name: string;
	locale: string;
	theme: string;
	/** The library palette; blank = never saved (see UserProfile.palette). */
	palette?: string;
	font_scale: number;
	tts_rate?: number;
	tts_voice_uri?: string;
	timezone?: string;
	/** Weekly reading goal, days a week; null = never saved (see UserProfile.weekly_goal). */
	weekly_goal?: number | null;
	is_admin?: boolean;
	is_super_admin?: boolean;
	roles?: string[];
	// A super admin gets the literal "all"; everyone else, their grant list.
	scopes?: AdminScope[] | 'all';
}

/** This browser's IANA timezone (e.g. "Europe/London"), or '' if unavailable. */
function deviceTimezone(): string {
	try {
		return Intl.DateTimeFormat().resolvedOptions().timeZone || '';
	} catch {
		return '';
	}
}

// A CODE, not a sentence: the page localizes it (see $lib/authErrors).
const NOT_CONFIGURED = AUTH_NOT_CONFIGURED;

/**
 * The web address an emailed link (or Google) brings the reader back to: this
 * page's origin on the website. In the phone app that origin is
 * `capacitor://localhost` / `https://localhost` — not a web address, and dead
 * in an email — so there it is the website (SITE_URL): a reader who taps the
 * link instead of typing the code lands on ochorus.com, not on nothing.
 */
const origin = () => (browser ? (IS_APP ? SITE_URL : window.location.origin) : undefined);

/**
 * Where a confirmation link or Google should bring the reader back to: `returnTo`
 * when it is a page on this site (the sign-up panel passes the page it sits
 * over), else the site root as before. Supabase only honours URLs on the
 * project's redirect allow-list and falls back to its Site URL otherwise, so
 * this can never send anyone off-site. In the app, the same page on the
 * website (see `origin`).
 */
function returnUrl(returnTo?: string): string | undefined {
	if (!browser || !returnTo) return origin();
	try {
		const here = window.location;
		const u = new URL(returnTo, `${here.protocol}//${here.host}/`);
		// Scheme + host, not `URL.origin`: the iOS app's `capacitor:` is not a
		// special scheme, and the URL spec gives such a URL an opaque "null" origin.
		if (u.protocol !== here.protocol || u.host !== here.host) return origin();
		return new URL(u.pathname + u.search + u.hash, origin()).href;
	} catch {
		return origin();
	}
}

/**
 * Supabase sign-up options carrying the sign-up attribution (the prompt the
 * reader followed, else the home band they saw — see `$lib/signupSource`), or
 * nothing.
 * `data` lands in the user's ``user_metadata`` (so it survives the email
 * confirmation round-trip) and Django records it create-only against the new
 * account. Only set when the reader actually saw a band — the backend also
 * validates the value, so a stale key can never corrupt the analytics.
 */
function signupMetadata(): { data?: { signup_variant: string } } {
	const source = signupSource();
	return source ? { data: { signup_variant: source } } : {};
}

/**
 * Who the supabase-js session in this browser's storage belongs to, read
 * synchronously — no client, no network — or null when there is none (or it is
 * unreadable, as supabase-js would find it). Not a signed-in user: the token in
 * it may be stale until the client has refreshed it, and the client may yet
 * find it revoked. It is what the session will most likely restore to, for a
 * page that must decide what to DRAW before `init()` has resolved (the home
 * page's dashboard), never for whether to make an authenticated request. The
 * key is supabase-js's default `sb-<project>-auth-token`, as app.html's boot
 * flag matches it. In the app the session lives in the phone's own store, and
 * localStorage holds a write-through copy for exactly this read and that flag
 * ($lib/platform/authStorage.ts).
 */
export function storedSessionUser(): { email: string } | null {
	if (!browser) return null;
	try {
		for (let i = 0; i < localStorage.length; i++) {
			const key = localStorage.key(i) ?? '';
			if (!/^sb-.+-auth-token$/.test(key)) continue;
			const s = JSON.parse(localStorage.getItem(key) ?? 'null');
			if (s && typeof s.refresh_token === 'string' && s.user) return { email: s.user.email ?? '' };
		}
	} catch {
		/* storage blocked or corrupt: no stored session to go on */
	}
	return null;
}

/**
 * Whether the Supabase client has anything to do on this page load: a stored
 * session, a sign-in flow under way (a PKCE verifier, or the redirect back
 * from Google or an emailed link), or the phone app, whose sessions live in
 * the device store rather than localStorage.
 */
export function signInPending(): boolean {
	if (!browser) return false;
	if (IS_APP || storedSessionUser()) return true;
	try {
		for (let i = 0; i < localStorage.length; i++) {
			if ((localStorage.key(i) ?? '').startsWith('sb-')) return true;
		}
	} catch {
		return true; // can't tell: load it, as before
	}
	const { search, hash } = window.location;
	return /[?&#](code|access_token|refresh_token|error_description|token_hash)=/.test(search + hash);
}

/** Whether an account created at `createdAt` (Supabase's ISO time) is a
 *  brand-new sign-up rather than a returning login: made in the last 15 min. */
/**
 * This sign-in CREATED the account: Supabase stamps `last_sign_in_at` on every
 * sign-in, so on the first one it sits right beside `created_at`. (A time
 * window alone would also catch a second sign-in minutes later.)
 */
function isFirstSignIn(user: { created_at?: string; last_sign_in_at?: string } | null | undefined) {
	const created = Date.parse(user?.created_at ?? '');
	const last = Date.parse(user?.last_sign_in_at ?? '');
	return Number.isFinite(created) && Number.isFinite(last) && Math.abs(last - created) < 60 * 1000;
}

function isNewAccount(createdAt: string | null | undefined): boolean {
	const created = createdAt ? Date.parse(createdAt) : NaN;
	return Number.isFinite(created) && Date.now() - created <= 15 * 60 * 1000;
}

/**
 * Auth + cross-device preference sync. Supabase owns the credentials; on sign-in
 * we pull the Django-side profile (reading prefs) and apply it, and we push prefs
 * back when they change. Everything degrades gracefully when auth is unconfigured.
 */
class Auth {
	enabled = authEnabled;
	/**
	 * Sign in with Apple: in the iPhone app only, and only once this build
	 * says Supabase's Apple provider is set up (`PUBLIC_APPLE_SIGN_IN`). Not on
	 * Android or the website (founder decision 2026-12-16): there it would need
	 * Apple's web flow and a secret that expires every six months.
	 */
	appleEnabled = IS_APP && APP_PLATFORM === 'ios' && authEnabled && APPLE_SIGN_IN;
	/**
	 * Google sign-in (the button; One Tap is gated in $lib/oneTap). Google
	 * refuses OAuth in an embedded web view, so the app signs in with the
	 * phone's own Google account instead (`#signInWithAppGoogle`): on Android
	 * when this build has the Google web client ID; on iOS when it has the iOS
	 * client ID AND Sign in with Apple is on, because offering Google there
	 * obliges an equivalent login (App Store guideline 4.8) — see
	 * frontend/MOBILE.md, "Sign-in in the app".
	 */
	googleEnabled =
		!IS_APP ||
		(APP_PLATFORM === 'android' && GOOGLE_CLIENT_ID !== '') ||
		(APP_PLATFORM === 'ios' && GOOGLE_IOS_CLIENT_ID !== '' && this.appleEnabled);
	/** Any one-tap button (Apple or Google) shows: callers gate their "or" divider on it. */
	socialEnabled = this.appleEnabled || this.googleEnabled;
	/**
	 * After an Apple sign-in that just CREATED an account with a Hide My Email
	 * relay address, the reader may well have a website account under their
	 * real email that this one can't find. Non-null = ask, once
	 * (AppleRelayPrompt); it is Apple's authorization code from that
	 * sign-in, so "I already have an account" can undo it without asking
	 * Apple again.
	 */
	appleRelayPrompt = $state<string | null>(null);
	/** The sign-in methods on the account (Supabase's `app_metadata.providers`). */
	providers = $state<string[]>([]);
	/** The account signs in with Apple (deletion then also revokes Apple). */
	isAppleAccount = $derived(this.providers.includes('apple'));
	/**
	 * The app signs in by an emailed one-time CODE, typed in: a link in an
	 * email cannot come back to the app (no Universal Links yet), so the magic
	 * link and the sign-up confirmation become "enter the code we sent". The
	 * website keeps its links.
	 */
	emailCodes = IS_APP;
	user = $state<{ email: string } | null>(null);
	// The reader's chosen display name (from the profile); '' when unset — callers
	// fall back to the email. Kept separate from `user` (which mirrors the session).
	displayName = $state('');
	// Whether the signed-in user may see the /admin dashboard (from the profile).
	isAdmin = $state(false);
	// Scoped admin capabilities (from the profile): 'all' for a super admin, else
	// the user's grants. Drives the capability-aware admin nav via `can()`. This
	// is UX only — the API enforces every request regardless.
	scopes = $state<Scopes>([]);
	// Any admin access at all — a super admin OR at least one grant. Gates the
	// "Admin" entry link (a scoped grantee isn't a super admin, so `isAdmin`
	// alone would hide the whole area from them).
	hasAdminAccess = $derived(hasAnyAdminAccess(this.scopes));
	// Sign-out was asked for while changes on this device hadn't reached the
	// account (offline, a failed push). The layout shows UnsyncedSignOutDialog.
	signOutBlocked = $state(false);
	#blockedEverywhere = false;
	/** "Sign out everywhere" couldn't reach the other devices' sessions. */
	signOutEverywhereFailed = $state(false);
	// A sign-out is getting this device's changes to the account first — the
	// sign-out buttons say so instead of doing nothing for a slow request.
	signingOut = $state(false);
	// A "Content Admin": holds the content_admin role — the tier between a
	// language admin and the super admin (email, users, imports, the full manual).
	isContentAdmin = $derived(
		!this.isAdmin && this.scopes !== 'all' && this.scopes.some((s) => s.role === 'content_admin')
	);
	// A "Language Admin": has admin access but isn't a super or content admin.
	// Drives the role-specific relabelling ("Language Admin" vs "Admin"), the
	// trimmed dashboard, and the language-admin manual link. UX only — the API
	// enforces every request regardless (import / queueing / PII are gated
	// server-side).
	isLanguageAdmin = $derived(this.hasAdminAccess && !this.isAdmin && !this.isContentAdmin);
	// The reader-facing name for this user's admin access — one source of truth for
	// the account-menu link, the nav-rail header and the dashboard heading.
	adminLabel = $derived(
		this.isContentAdmin ? 'Content Admin' : this.isLanguageAdmin ? 'Language Admin' : 'Admin'
	);
	// The high-privilege levers below super admin, each mirroring its backend
	// gate (accounts.permissions). A super admin ('all') passes every one.
	/** Readers' emails in the clear (users:approve, `reveals_pii`). */
	canRevealPii = $derived(canDo(this.scopes, 'users', 'approve'));
	/** File translation work (translate:approve, `may_queue_translations`). */
	canQueueTranslations = $derived(canDo(this.scopes, 'translate', 'approve'));
	/** Document import and the full Admin Manual (publish:approve). */
	canImport = $derived(canDo(this.scopes, 'publish', 'approve'));
	// True once the initial session has been resolved (or auth is unconfigured),
	// so callers can wait before making authenticated requests rather than firing
	// a premature unauthenticated one on a fresh page load.
	initialized = $state(false);
	#stored: { email: string } | null | undefined;
	/**
	 * Who to DRAW the page for: `user` once `init()` has resolved, and until
	 * then the account this browser's stored session names (storedSessionUser,
	 * read once, on first ask) — what `user` will most likely be, without
	 * waiting on the supabase-js download and, for a token past its hour, a
	 * refresh round-trip. For drawing only: never a reason to make, or to
	 * skip, an authenticated request — that is `initialized` and `user`.
	 *
	 * The stored half is a once-per-page snapshot, deliberately not `$state`:
	 * it stands for what the boot flag saw at first paint, and is consulted
	 * only until `initialized` flips (reactive), after which `user` decides.
	 */
	get expectedUser(): { email: string } | null {
		if (this.initialized) return this.user;
		if (this.#stored === undefined) this.#stored = authEnabled ? storedSessionUser() : null;
		return this.#stored;
	}
	#token: string | null = null;
	#ready = false;
	#pushTimer: ReturnType<typeof setTimeout> | undefined;
	/** The Supabase account's ISO creation time (for the new-vs-returning check
	 *  when attributing the sign-up band); null when signed out. */
	#userCreatedAt: string | null = null;
	// The name Apple shared at sign-in, saved as the display name once the
	// profile is read, if the account has none (Apple sends it only once).
	#appleName = '';
	/**
	 * Whether the account's saved preferences have been applied locally yet.
	 *
	 * `pushPrefs` is debounced 600 ms and fires from a layout effect that tracks
	 * `auth.user`, which `#applySession` sets BEFORE `#pullProfile` runs. On a
	 * slow connection the pull can take longer than the debounce, so the PATCH
	 * landed first and overwrote the account's saved theme, font scale and TTS
	 * voice with THIS DEVICE'S defaults. The pull then returned pre-PATCH values
	 * and restored them locally, so this device looked fine — while any other
	 * device reading the profile in that window got the clobbered values.
	 */
	#profileLoaded = false;

	/** Does the signed-in user hold `capability` at `verb` (in `language`, when the
	 *  action is language-scoped)? UX only — the API authorises every request. */
	can(capability: string, verb: string = 'view', language?: string): boolean {
		return canDo(this.scopes, capability, verb, language);
	}

	async init() {
		if (!browser || this.#ready) return;
		this.#ready = true;
		setAuthTokenProvider(() => this.#token);

		if (!authEnabled) {
			this.initialized = true; // auth unconfigured — nothing to restore
			return;
		}
		// A reader with no session and no sign-in under way has nothing for the
		// client to restore, so its 56 KB (gzipped) are not loaded for them: on
		// 2026-11-30 it was the largest script every anonymous home page view
		// fetched. It loads on the first sign-in action (#client), or when
		// another tab signs in (the storage event carries the sb- key).
		if (!signInPending()) {
			this.#applySession(null);
			this.initialized = true;
			const onStorage = (e: StorageEvent) => {
				if (!e.key?.startsWith('sb-')) return;
				window.removeEventListener('storage', onStorage);
				void this.#connect();
			};
			window.addEventListener('storage', onStorage);
			return;
		}
		await this.#connect();
	}

	#connecting: Promise<void> | null = null;

	/** Load the client, restore its session and follow its changes; once. */
	#connect(): Promise<void> {
		this.#connecting ??= this.#attach();
		return this.#connecting;
	}

	/** The client for an auth action, connected first so its session change
	 *  is followed like a restored one. */
	async #client() {
		// Only once init has run (the layout's job); a failed restore must
		// never stand in the way of the action itself.
		if (this.#ready) await this.#connect().catch(() => {});
		return supabase();
	}

	async #attach() {
		const sb = await supabase();
		if (!sb) {
			this.initialized = true;
			return;
		}

		const { data } = await sb.auth.getSession();
		this.#applySession(data.session);
		this.initialized = true; // session resolved and token attached (if any)
		if (data.session) {
			await this.#pullProfile();
			readingSync.restoreStash(data.session.user.email ?? '');
			await readingSync.mergeOnSignIn();
		}

		sb.auth.onAuthStateChange((_event, session) => {
			const wasSignedIn = !!this.user;
			const endingEmail = this.user?.email ?? '';
			this.#applySession(session);
			if (session && !wasSignedIn) {
				this.#pullProfile();
				readingSync.restoreStash(session.user.email ?? '');
				readingSync.mergeOnSignIn();
			} else if (!session && wasSignedIn) {
				// The session ended for ANY reason — token expiry/revocation, a
				// sign-out in another tab, a password change — not only the explicit
				// signOut() button. Wipe this reader's data from the device so it
				// isn't merged into the next account on a shared browser. Idempotent,
				// so signOut() calling clearOnSignOut() too is harmless.
				clearTimeout(this.#pushTimer);
				// Re-gate: the next account's prefs must be read before anything
				// is pushed to it.
				this.#profileLoaded = false;
				this.displayName = '';
				this.isAdmin = false;
				this.scopes = [];
				// Not chosen by the reader (expiry, revocation, another tab): what
				// the account doesn't have yet is set aside for it, not lost. After
				// an explicit signOut() the device is already wiped, so this is a
				// plain second wipe.
				readingSync.endSession(endingEmail);
			}
		});
	}

	#applySession(
		session: {
			access_token: string;
			user: { email?: string; created_at?: string; app_metadata?: { providers?: unknown } };
		} | null
	) {
		this.#token = session?.access_token ?? null;
		this.user = session ? { email: session.user.email ?? '' } : null;
		// The Supabase account's creation time, used only to tell a brand-new
		// sign-up from a returning login when attributing the sign-up band.
		this.#userCreatedAt = session?.user.created_at ?? null;
		const providers = session?.user.app_metadata?.providers;
		this.providers = Array.isArray(providers) ? providers.map(String) : [];
		if (!session) {
			this.isAdmin = false;
			this.scopes = [];
		}
		readingSync.setSignedIn(!!session);
	}

	// Auth actions. Each returns an error CODE on failure, or null on success
	// (Google redirects away, so it never resolves to null on success).
	//
	// A code, not `error.message`: the message is Supabase's own English prose,
	// and handing it to the page put untranslated (sometimes LTR-in-RTL) text on
	// the one screen asking for a password. `authErrorKey()` turns the code into
	// a catalogue key.

	async signIn(email: string, password: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		const { error } = await sb.auth.signInWithPassword({ email, password });
		// `||`, not `??`: an AuthError with an empty-string code would otherwise
		// return '' — which every caller's `if (err)` reads as SUCCESS, silently
		// clearing the password field and showing nothing.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/** `returnTo`: the page the confirmation link brings the reader back to. */
	async signUp(email: string, password: string, returnTo?: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		const { error } = await sb.auth.signUp({
			email,
			password,
			options: { emailRedirectTo: returnUrl(returnTo), ...signupMetadata() }
		});
		// `||`, not `??`: an AuthError with an empty-string code would otherwise
		// return '' — which every caller's `if (err)` reads as SUCCESS, silently
		// clearing the password field and showing nothing.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/**
	 * Send the sign-up confirmation email again — the password path's Resend.
	 * A magic link here would sign the reader in but leave the account
	 * unconfirmed, and say "sent again" about an email they never asked for.
	 */
	async resendSignup(email: string, returnTo?: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		const { error } = await sb.auth.resend({
			type: 'signup',
			email,
			options: { emailRedirectTo: returnUrl(returnTo) }
		});
		// `||`, not `??`: see signIn.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/**
	 * Passwordless: email the user a one-time sign-in link back to `returnTo`.
	 * The same email carries a one-time code (`{{ .Token }}`), which is how the
	 * app signs in with it (`verifyEmailCode`); its link opens the website.
	 */
	async signInWithMagicLink(email: string, returnTo?: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		const { error } = await sb.auth.signInWithOtp({
			email,
			// `data` seeds user_metadata only when this link CREATES the account,
			// so it attributes a first-time sign-up and is ignored for a returning
			// reader — same create-only story as the password path.
			options: { emailRedirectTo: returnUrl(returnTo), ...signupMetadata() }
		});
		// `||`, not `??`: an AuthError with an empty-string code would otherwise
		// return '' — which every caller's `if (err)` reads as SUCCESS, silently
		// clearing the password field and showing nothing.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/**
	 * OAuth via Google. On the website the browser navigates away to Google on
	 * success; in the app it resolves once signed in (the auth listener has the
	 * session). Either way a null means nothing to report: a reader who closed
	 * the app's Google sheet gets null too, and the button back.
	 */
	async signInWithGoogle(returnTo?: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		if (IS_APP) return this.#signInWithAppGoogle();
		const { error } = await sb.auth.signInWithOAuth({
			provider: 'google',
			options: { redirectTo: returnUrl(returnTo) }
		});
		// `||`, not `??`: an AuthError with an empty-string code would otherwise
		// return '' — which every caller's `if (err)` reads as SUCCESS, silently
		// clearing the password field and showing nothing.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/**
	 * Google One Tap ($lib/oneTap): trade the ID token Google handed this page
	 * for a session. No redirect — the auth listener raises SIGNED_IN as for any
	 * sign-in, merges this device's reading, and credits a brand-new account
	 * to the prompt it came from. `nonce` is the RAW nonce; Google was given its
	 * SHA-256, and Supabase checks the two match, so a token lifted from another
	 * site can't be replayed here.
	 */
	async signInWithGoogleIdToken(token: string, nonce: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		return (await this.#tradeIdToken(sb, 'google', token, nonce)).error;
	}

	/** Trade a native sheet's ID token for a session; `error` is an auth error code. */
	async #tradeIdToken(
		sb: NonNullable<Awaited<ReturnType<typeof supabase>>>,
		provider: 'google' | 'apple',
		token: string,
		nonce: string
	) {
		const { data, error } = await sb.auth.signInWithIdToken({ provider, token, nonce });
		// `||`, not `??`: see signIn.
		return { user: data?.user, error: error ? error.code || 'unexpected_failure' : null };
	}

	/**
	 * The app's Google sign-in: the phone's Google account sheet hands back an
	 * ID token carrying the nonce's hash, traded for a session exactly as One
	 * Tap's credential is. A new account is credited to the prompt the reader
	 * followed by the auth listener, as for Google on the website.
	 */
	async #signInWithAppGoogle(): Promise<string | null> {
		if (!this.googleEnabled) return NOT_CONFIGURED;
		const nonce = await makeNonce();
		const got = await googleIdToken(
			GOOGLE_CLIENT_ID,
			nonce.hashed,
			APP_PLATFORM === 'ios' ? GOOGLE_IOS_CLIENT_ID : ''
		);
		if (got === 'cancelled') return null;
		if (got === 'failed') return 'unexpected_failure';
		return this.signInWithGoogleIdToken(got.idToken, nonce.raw);
	}

	/**
	 * Sign in with Apple (the iPhone app): Apple's sheet hands back an ID token
	 * carrying the nonce's hash, traded with Supabase as Google's is. Apple
	 * shares the reader's name on the first sign-in only, so it is kept for the
	 * profile (#pullProfile). A NEW account behind a Hide My Email address
	 * raises `appleRelayPrompt` (see there). Null = signed in, or the reader
	 * closed Apple's sheet.
	 */
	async signInWithApple(): Promise<string | null> {
		const sb = await this.#client();
		if (!sb || !this.appleEnabled) return NOT_CONFIGURED;
		const nonce = await makeNonce();
		const got = await appleSignIn(nonce.hashed);
		if (got === 'cancelled') return null;
		if (got === 'failed') return 'unexpected_failure';
		// Set before the trade: the auth listener pulls the profile as soon as
		// the session lands, possibly before the trade below resolves.
		this.#appleName = [got.givenName, got.familyName].filter(Boolean).join(' ');
		const { user, error } = await this.#tradeIdToken(sb, 'apple', got.idToken, nonce.raw);
		if (error) {
			this.#appleName = '';
			return error;
		}
		const email = user?.email ?? '';
		if (/@privaterelay\.appleid\.com$/i.test(email) && isFirstSignIn(user)) {
			this.appleRelayPrompt = got.authorizationCode;
		}
		return null;
	}

	/**
	 * Ask the API to revoke this app's Sign in with Apple access with a fresh
	 * authorization code (App Store account-deletion rules, TN3194), before the
	 * account is deleted. Best effort: when it can't be done the deletion goes
	 * ahead anyway (the reader can remove Ochorus under Apple ID → Sign in with
	 * Apple).
	 */
	async #revokeApple(authorizationCode: string): Promise<void> {
		if (!authorizationCode) return;
		await apiFetch('/api/auth/apple/revoke/', {
			method: 'POST',
			body: JSON.stringify({ code: authorizationCode })
		}).catch(() => {});
	}

	/**
	 * "I already have an account" on the Hide My Email prompt: delete the
	 * empty account the Apple sign-in just created (revoking Apple with the
	 * code from that sign-in), so the reader can sign in the way they did on
	 * the website. The sign-in merged this device's reading into the empty
	 * account; it is put back on the device after the deletion's sign-out wipe,
	 * so the next sign-in carries it to the reader's real account. Resolves
	 * false if the deletion failed (the prompt stays up to say so).
	 */
	async undoAppleSignup(): Promise<boolean> {
		await this.#revokeApple(this.appleRelayPrompt ?? '');
		const kept = readingSync.takeDeviceData();
		if (!(await this.#deleteSignedInAccount())) return false;
		readingSync.putBack(kept);
		this.appleRelayPrompt = null;
		return true;
	}

	/**
	 * Email a password-reset link that lands on /reset-password — on the
	 * website, in the app too (`origin`): the new password is chosen there and
	 * the reader comes back to the app to sign in with it.
	 */
	async sendPasswordReset(email: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		const base = origin();
		const redirectTo = base ? `${base}/reset-password` : undefined;
		const { error } = await sb.auth.resetPasswordForEmail(email, { redirectTo });
		// `||`, not `??`: an AuthError with an empty-string code would otherwise
		// return '' — which every caller's `if (err)` reads as SUCCESS, silently
		// clearing the password field and showing nothing.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/**
	 * Sign in with the one-time code from an email (`emailCodes`, the app): the
	 * magic-link email's (`email` — also what a brand-new address gets from
	 * signInWithMagicLink, Supabase's "Confirm signup" email) or the sign-up
	 * confirmation's (`signup`). Success raises SIGNED_IN through the auth
	 * listener, as any sign-in does. Both email templates must carry
	 * `{{ .Token }}` (docs/launch-checklist.md).
	 */
	async verifyEmailCode(email: string, token: string, type: 'email' | 'signup'): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		// Spaces are how a code gets pasted ("123 456"); anything else that is not
		// a 6–10 digit code is wrong without asking Supabase, whose answer to an
		// empty token (validation_failed) would read as a bad EMAIL address.
		const clean = token.replace(/\s+/g, '');
		if (!/^\d{6,10}$/.test(clean)) return 'otp_expired';
		const { error } = await sb.auth.verifyOtp({ email, token: clean, type });
		// `||`, not `??`: see signIn.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/** Set a new password during a recovery session (from the reset link). */
	async updatePassword(password: string): Promise<string | null> {
		const sb = await this.#client();
		if (!sb) return NOT_CONFIGURED;
		const { error } = await sb.auth.updateUser({ password });
		// `||`, not `??`: an AuthError with an empty-string code would otherwise
		// return '' — which every caller's `if (err)` reads as SUCCESS, silently
		// clearing the password field and showing nothing.
		return error ? error.code || 'unexpected_failure' : null;
	}

	/**
	 * Sign out — after getting this device's changes to the account. If some
	 * can't get there (offline), nothing happens yet: `signOutBlocked` asks the
	 * reader (UnsyncedSignOutDialog), who can retry or sign out with `force`,
	 * discarding them. Resolves true once signed out.
	 *
	 * This device only: signing out on a borrowed computer must not sign the
	 * reader's own phone out with it. `everywhere` ends the others first, and
	 * stops (false, `signOutEverywhereFailed`) if they can't be reached.
	 */
	async signOut({
		force = false,
		// The dialog's "try again" and "discard" finish the sign-out they were asked about.
		everywhere = this.signOutBlocked && this.#blockedEverywhere
	}: { force?: boolean; everywhere?: boolean } = {}): Promise<boolean> {
		this.signOutEverywhereFailed = false;
		if (!force) {
			this.signingOut = true;
			const settled = await readingSync.settle().finally(() => (this.signingOut = false));
			if (!settled) {
				this.#blockedEverywhere = everywhere;
				this.signOutBlocked = true;
				return false;
			}
		}
		this.signOutBlocked = false;
		if (everywhere) {
			const others = await (await this.#client())?.auth.signOut({ scope: 'others' });
			if (others?.error) {
				this.signOutEverywhereFailed = true;
				return false;
			}
		}
		// Cancel a pending prefs push — it would fire after the token is gone.
		clearTimeout(this.#pushTimer);
		// Wipe this user's reading data from the device (on a shared browser it
		// would otherwise be merged into the next account that signs in) BEFORE
		// the session ends: the auth listener that fires then finds nothing
		// unsynced, so it can't stash what the reader chose to discard.
		readingSync.clearOnSignOut();
		welcome.forgetPage();
		await (await this.#client())?.auth.signOut({ scope: 'local' });
		this.user = null;
		this.#token = null;
		this.isAdmin = false;
		this.scopes = [];
		this.displayName = '';
		return true;
	}

	/** Pull the saved profile and apply reading preferences locally. */
	async #pullProfile() {
		// Apple's name is for the account that just signed in, this pull only.
		const appleName = this.#appleName;
		this.#appleName = '';
		try {
			const p = await apiFetch<Profile>('/api/auth/me/');
			this.isAdmin = !!p.is_admin;
			this.scopes = p.scopes ?? [];
			this.displayName = p.display_name || '';
			if (appleName && !this.displayName) this.setDisplayName(appleName);
			// Blank theme = no saved prefs yet (see UserProfile.theme): the
			// account's values are model defaults, so it takes this device's.
			const fresh = !p.theme;
			// A new account's first sign-in: offer the "choose your library" welcome.
			if (fresh) welcome.offer();
			// A pref this account never saved: keep this device's, then upload it.
			let unsaved = false;
			if (!fresh) {
				theme.set(normalizePref(p.theme));
				// Blank = this account never saved a palette (it predates them):
				// keep this device's and upload it (below), as for a fresh account.
				if (p.palette) palette.set(normalizePalette(p.palette));
				else unsaved = true;
				// The weekly goal the same way: null = never saved.
				if (p.weekly_goal) readingGoal.set(p.weekly_goal);
				else unsaved = true;
				// The synced setters, not the user-intent ones: an account value is a
				// choice only when it isn't the default (see applySyncedScale), so a
				// children's edition still gets its layout and gentle speed.
				if (p.font_scale) readerPrefs.applySyncedScale(p.font_scale);
				// Listening prefs: rate always applies; a voiceURI only resolves if
				// the device actually has that voice (best-effort across devices).
				if (typeof p.tts_rate === 'number') listen.applySyncedRate(p.tts_rate);
				if (typeof p.tts_voice_uri === 'string') listen.setVoice(p.tts_voice_uri);
			}
			// The account's values are now the local values, so pushing is safe
			// again. Set BEFORE the language reconcile below, which pushes
			// deliberately. See #profileLoaded.
			this.#profileLoaded = true;
			if (unsaved) this.pushPrefs();
			// Record where this reader is signing in from (browser timezone →
			// approximate country in the admin analytics). Independent of the
			// prefs push, so it's safe regardless of #profileLoaded.
			this.#syncTimezone(p.timezone);
			this.#recordSignupSource();
			// Language: a locale the reader explicitly picked on this device wins
			// over the synced profile (otherwise the profile would bounce them back
			// out of the language they just chose). When they have such a choice,
			// reconcile the profile to it so their other devices follow. Only on a
			// device with no local choice do we adopt the saved profile locale
			// (cross-device restore) — and only if it's a language we still offer.
			// A fresh account's locale is a default too: it takes this page's.
			const chosen = lang.chosen();
			if (fresh || (chosen && p.locale !== lang.current)) {
				this.pushPrefs();
			} else if (!chosen && p.locale && lang.isAvailable(p.locale)) {
				lang.set(p.locale);
			}
		} catch {
			/* first-time profile or API down — keep local prefs */
			// Still open the gate: with no saved profile to clobber, this
			// device's prefs are the only ones there are, and a first sign-in
			// must be able to create the profile from them.
			this.#profileLoaded = true;
			// No saved value to compare against — pass undefined so a genuine
			// first sign-up still records its timezone (the PATCH creates the
			// profile). Harmless if the API is simply down (it's caught).
			this.#syncTimezone(undefined);
			this.#recordSignupSource();
		}
	}

	/**
	 * Attribute a NEW account to the sign-up prompt the reader followed, for providers
	 * that can't carry it in the JWT (OAuth). Fire-and-forget POST of the stored
	 * source, gated to a genuinely fresh account (Supabase `created_at` within the
	 * window) so a returning reader's stale stored source is never sent. The backend
	 * re-checks create-only + freshness, and email/magic-link accounts already
	 * carry their source from the JWT, so this is a no-op for them.
	 */
	#recordSignupSource() {
		if (!this.user) return;
		const variant = signupSource();
		if (!variant) return;
		if (!isNewAccount(this.#userCreatedAt)) return;
		apiFetch('/api/auth/signup-source/', {
			method: 'POST',
			body: JSON.stringify({ signup_variant: variant })
		}).catch(() => {});
	}

	/**
	 * Persist this device's timezone to the profile when it differs from what's
	 * saved (or nothing is saved yet). Fire-and-forget and cheap: a no-op PATCH
	 * whenever the value already matches, so it doesn't write on every sign-in.
	 */
	#syncTimezone(saved: string | undefined) {
		if (!this.user) return;
		const tz = deviceTimezone();
		if (!tz || tz === saved) return;
		apiFetch('/api/auth/me/', {
			method: 'PATCH',
			body: JSON.stringify({ timezone: tz })
		}).catch(() => {});
	}

	/** Debounced push of the current local prefs to the profile. */
	pushPrefs() {
		// Never push over an account whose saved prefs have not been read yet.
		if (!this.user || !this.#profileLoaded) return;
		clearTimeout(this.#pushTimer);
		this.#pushTimer = setTimeout(() => {
			apiFetch('/api/auth/me/', {
				method: 'PATCH',
				body: JSON.stringify({
					theme: theme.preference,
					palette: palette.current,
					weekly_goal: readingGoal.perWeek,
					// The reader's OWN values — never a children's edition's layout or
					// gentle speed, which are this page's, not the account's.
					font_scale: readerPrefs.own.scale,
					tts_rate: listen.ownRate,
					tts_voice_uri: listen.voiceURI,
					locale: lang.current
				})
			}).catch(() => {});
		}, 600);
	}

	/**
	 * Save the display name to the profile. Updates local state optimistically so
	 * the greeting changes immediately; a failed request leaves the server as-is
	 * (the next profile pull reconciles). `name` is trimmed; '' clears it.
	 */
	async setDisplayName(name: string) {
		if (!this.user) return;
		const trimmed = cutText(name.trim(), 120);
		this.displayName = trimmed;
		try {
			await apiFetch('/api/auth/me/', {
				method: 'PATCH',
				body: JSON.stringify({ display_name: trimmed })
			});
		} catch {
			/* offline or API down — keep the optimistic value for this session */
		}
	}

	/**
	 * Delete the account outright: the API removes the Supabase sign-in, then
	 * the profile and, via CASCADE, progress/highlights/favorites; then sign
	 * out — which also wipes the local cache. Resolves false if there's no
	 * session or the request fails (the API deletes nothing then), so the UI
	 * can keep the reader on the page.
	 */
	async deleteAccount(): Promise<boolean> {
		if (!this.user) return false;
		// An Apple account in the iPhone app: confirm with Apple once more for a
		// fresh authorization code, so the API can revoke the app's access
		// (#revokeApple). A closed sheet means the reader changed their mind;
		// any other failure, or no Apple here (the website, Android), still
		// deletes the account.
		if (this.appleEnabled && this.isAppleAccount) {
			const nonce = await makeNonce();
			const got = await appleSignIn(nonce.hashed);
			if (got === 'cancelled') return false;
			if (got !== 'failed') await this.#revokeApple(got.authorizationCode);
		}
		return this.#deleteSignedInAccount();
	}

	async #deleteSignedInAccount(): Promise<boolean> {
		if (!this.user) return false;
		try {
			await apiFetch('/api/auth/me/', { method: 'DELETE' });
		} catch {
			return false;
		}
		// The account is gone, so nothing can sync to it: don't ask.
		await this.signOut({ force: true });
		return true;
	}
}

export const auth = new Auth();
