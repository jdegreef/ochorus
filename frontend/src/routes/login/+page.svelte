<script lang="ts">
	import QuillLoader from '#lib/components/QuillLoader.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { auth } from '#lib/auth.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref, deLocalizeHref } from '#lib/paraglide/runtime.js';
	import { authErrorKey } from '#lib/authErrors.ts';
	import { safeRedirect } from '#lib/safeRedirect.ts';
	import BrandMark from '#lib/components/BrandMark.svelte';
	import SocialButtons from '#lib/components/SocialButtons.svelte';
	import EmailCodeForm from '#lib/components/EmailCodeForm.svelte';
	import LoginPitch, { type PitchKind } from '#lib/components/LoginPitch.svelte';
	import { isSignupSource, noteSignupSource, promptSeen, signupStarted } from '#lib/signupSource.ts';
	import { readSavedSummary, type SavedSummary } from '#lib/savedSummary.ts';
	import { getLang } from '#lib/lang.svelte.ts';

	const t = i18n.t;

	type Mode = 'signin' | 'signup' | 'reset';

	// Mode lives in the URL (?mode=signup / reset), so each form is a real place:
	// linkable, bookmarkable, and Back steps between them instead of leaving the
	// page entirely. It was component state, which also meant the tab title said
	// "Sign in" over a "Create your account" heading.
	//
	// Read in an $effect, NOT a $derived: this page is prerendered, and SvelteKit
	// throws on `url.searchParams` during prerender. Effects don't run then, so
	// the baked HTML is the bare /login (mode 'signin') and the query string is
	// applied on the client. Same rule the Books and Biographies shelves follow —
	// and the prerendered HTML must not depend on a query string anyway, since
	// it is what gets served for every ?mode=.
	const MODES: Mode[] = ['signin', 'signup', 'reset'];
	let mode = $state<Mode>('signin');
	let email = $state('');
	let password = $state('');
	let error = $state<string | null>(null);
	let busy = $state(false);
	// Which confirmation card to show after an email is dispatched.
	let sent = $state<null | 'magic' | 'signup' | 'reset'>(null);
	let resentMsg = $state<string | null>(null);
	let resentErr = $state<string | null>(null);
	/** Seconds until Resend is allowed again — the button had no throttle at all. */
	let resendIn = $state(0);
	let showPassword = $state(false);
	/** Measured, because the label is translated — "Показати" is twice "Show". */
	let revealW = $state(0);
	let routed = false;

	// The redirect param is captured from the (already locale-prefixed) URL, so
	// it needs no re-localizing; only the fallback home does.
	//
	// Only a same-origin PATH is honoured. `goto` happens to reject cross-origin
	// URLs today, so an off-site value throws instead of navigating — which makes
	// `?redirect=https://evil.test` a broken sign-in rather than an open redirect,
	// and leaves this one `goto` change away from being a real one on the page
	// where a phishing landing is worth the most. Rejected here instead: a
	// protocol-relative `//evil.test` and a backslash `/\evil.test` both parse as
	// off-site in some URL implementations, so both are excluded explicitly.
	const redirectTarget = $derived(
		safeRedirect(page.url.searchParams.get('redirect')) ?? localizeHref('/')
	);

	// Once a session exists (password sign-in, or returning from a magic/OAuth
	// redirect), leave the login page for wherever the user was headed.
	$effect(() => {
		if (auth.user && !routed) {
			routed = true;
			// goto refuses a path that is no page of ours (a feed, a typo): load it plainly.
			const target = redirectTarget;
			goto(target).catch(() => location.assign(target));
		}
	});

	const titles = $derived<Record<Mode, string>>({
		signin: t('login.welcomeBack'),
		signup: t('login.signupTitle'),
		reset: t('login.resetTitle')
	});

	// URL → mode, and clear a stale error when it changes. Clearing here rather
	// than in the click handler because Back and Forward change the form without
	// any handler running: a "that email and password don't match" from the
	// sign-in form would otherwise sit (with aria-invalid) over the reset form.
	let lastMode: Mode | null = null;
	let pitch = $state<PitchKind | null>(null);
	$effect(() => {
		const raw = page.url.searchParams.get('mode') ?? '';
		const next = (MODES as string[]).includes(raw) ? (raw as Mode) : 'signin';
		if (lastMode !== null && next !== lastMode) error = null;
		lastMode = next;
		mode = next;

		// Headed for My Bookshelf or My Notebook? Then the page sells that
		// destination beside the form (LoginPitch) instead of a bare "Welcome
		// back". Read here for the same prerender reason as `mode`, so the baked
		// HTML is the plain form. The redirect carries its locale prefix, hence
		// the de-localize before matching.
		const dest = safeRedirect(page.url.searchParams.get('redirect'));
		const path = dest ? deLocalizeHref(dest).split(/[?#]/)[0] : '';
		// Any notebook page (Today, print) pitches the notebook.
		const notebook = path === '/notebook' || path.startsWith('/notebook/');
		pitch = path === '/favorites' ? 'shelf' : notebook ? 'notebook' : null;
	});

	// What this reader already saved on this device, for the pitch: "Your
	// bookshelf is waiting". `pitch` is only set in the browser (see above), so
	// this reads the browser-only stores in the same pass that first draws the
	// pitch — no second layout change — and a reader with nothing saved keeps
	// the generic one.
	const saved = $derived<SavedSummary | null>(pitch ? readSavedSummary(pitch) : null);
	const savedTotal = $derived(saved?.total ?? 0);
	// Credit for a sign-up made from here: the prompt that linked here
	// (`?src=`), else the Bookshelf / Notebook page the reader was headed for.
	// The pitch page is itself the prompt for those two, so arriving on its
	// create-account form counts as seeing it (not the sign-in form a returning
	// reader switches to).
	$effect(() => {
		const src = page.url.searchParams.get('src');
		if (isSignupSource(src)) {
			noteSignupSource(src);
		} else if (pitch) {
			const source = pitch === 'shelf' ? 'bookshelf' : 'notebook';
			noteSignupSource(source);
			if (mode === 'signup') promptSeen(source);
		}
	});
	const pitchKey = $derived(pitch === 'shelf' ? 'login.pitchShelf' : 'login.pitchNotebook');
	/** The form's own heading: the destination's on sign-up, the usual otherwise. */
	const formTitle = $derived(
		pitch && mode === 'signup'
			? savedTotal === 1
				? t('login.keepSavedOne')
				: savedTotal > 1
					? t('login.keepSaved').replace('%n%', new Intl.NumberFormat(getLang()).format(savedTotal))
					: t(`${pitchKey}FormTitle`)
			: titles[mode]
	);

	function switchMode(m: Mode) {
		const url = new URL(page.url.href);
		if (m === 'signin') url.searchParams.delete('mode');
		else url.searchParams.set('mode', m);
		// A new entry, not replace: switching form IS a navigation the reader can undo.
		goto(url, { reset: false });
	}

	async function submit(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		error = null;
		let err: string | null;
		if (mode === 'reset') {
			err = await auth.sendPasswordReset(email);
			if (!err) sent = 'reset';
		} else if (mode === 'signup') {
			signupStarted();
			err = await auth.signUp(email, password, redirectTarget);
			// Signed in already (the project doesn't ask for email confirmation):
			// no link was sent, so no "check your email" card — the $effect above
			// routes on. Supabase runs the auth listener before signUp resolves,
			// so `auth.user` is set by now when a session came back.
			if (!err && !auth.user) sent = 'signup';
		} else {
			err = await auth.signIn(email, password);
			// success routes via the $effect above
		}
		busy = false;
		if (err) error = t(authErrorKey(err));
		else password = '';
	}

	async function magicLink() {
		if (!email) {
			error = t('login.enterEmailFirst');
			return;
		}
		busy = true;
		error = null;
		if (mode === 'signup') signupStarted();
		const err = await auth.signInWithMagicLink(email, redirectTarget);
		busy = false;
		if (err) error = t(authErrorKey(err));
		else sent = 'magic';
	}

	async function social(provider: 'apple' | 'google') {
		busy = true;
		error = null;
		if (mode === 'signup') signupStarted();
		const err = provider === 'apple' ? await auth.signInWithApple() : await auth.signInWithGoogle();
		// On the website success navigates to Google; in the app the session
		// arrives and the page moves on (null too for a closed Apple/Google sheet).
		busy = false;
		if (err) error = t(authErrorKey(err));
	}

	// 30s between sends. Without this the button was tappable as fast as a finger
	// moves, and the only thing stopping a reader from hammering their own inbox
	// (and tripping Supabase's rate limit, which then blocks the send that would
	// have worked) was politeness.
	const RESEND_WAIT = 30;

	async function resend() {
		if (resendIn > 0) return;
		resentMsg = null;
		resentErr = null;
		resendIn = RESEND_WAIT;
		const tick = setInterval(() => {
			resendIn -= 1;
			if (resendIn <= 0) clearInterval(tick);
		}, 1000);
		const err =
			sent === 'reset'
				? await auth.sendPasswordReset(email)
				: sent === 'signup'
					? await auth.resendSignup(email, redirectTarget)
					: await auth.signInWithMagicLink(email, redirectTarget);
		if (err) resentErr = t(authErrorKey(err));
		else resentMsg = t('login.sentAgain');
	}

	// The app's emails are answered with a code typed in here (EmailCodeForm),
	// and its reset link finishes on the website — so it says so instead.
	const sentBody = $derived(
		(sent === 'signup'
			? t(auth.emailCodes ? 'login.sentSignupCode' : 'login.sentSignup')
			: sent === 'reset'
				? t(auth.emailCodes ? 'login.sentResetApp' : 'login.sentReset')
				: t(auth.emailCodes ? 'login.sentCode' : 'login.sentMagic')
		).replace('%email%', email)
	);
</script>

<svelte:head>
	<title>{titles[mode]} — Ochorus</title>
	<!-- Belt and braces. robots.txt already Disallows /login, which is what
	     actually keeps crawlers off it — and note the two do not compose: a
	     disallowed page is never fetched, so this tag is never READ. It is here
	     for the case where the Disallow is relaxed (to spend crawl budget
	     elsewhere) and for crawlers that ignore robots.txt entirely. -->
	<meta name="robots" content="noindex" />
</svelte:head>

{#snippet socialButtons()}
	<SocialButtons
		onsignin={social}
		disabled={busy || !auth.enabled}
	/>
{/snippet}

<div class="px-5 py-12 {pitch && !sent ? 'pitch-layout mx-auto max-w-5xl' : 'page-col page-col--narrow'}">
	{#if sent}
		<!-- Email dispatched: confirmation card -->
		<div class="rounded-card border border-border bg-surface p-6 text-center">
			<div class="mail-badge mx-auto mb-3">✉</div>
			<h1 class="text-h2 mb-2">{t('login.checkEmail')}</h1>
			<p class="mb-4 text-body text-muted">{sentBody}</p>
			{#if auth.emailCodes && sent !== 'reset'}
				<div class="mb-4"><EmailCodeForm {email} type={sent === 'signup' ? 'signup' : 'email'} /></div>
			{/if}
			<div class="border-t border-border pt-4">
				<p class="mb-2 text-small text-muted">{t('login.didntGet')}</p>
				<button class="btn btn-ghost" onclick={resend} disabled={resendIn > 0}>
					{resendIn > 0 ? t('login.resendIn').replace('%n%', String(resendIn)) : t('login.resend')}
				</button>
				{#if resentMsg}<p role="status" class="mt-2 text-small text-muted">{resentMsg}</p>{/if}
				{#if resentErr}<p role="alert" class="mt-2 text-small text-danger">{resentErr}</p>{/if}
			</div>
		</div>
		<p class="mt-4 text-center text-small">
			<a href={localizeHref('/login')} onclick={() => (sent = null)} class="text-accent"><Arrow back /> {t('login.backToSignIn')}</a>
		</p>
	{:else}
		{#if pitch}<div class="pitch-intro"><LoginPitch kind={pitch} part="intro" {saved} /></div>{/if}
		<div class="pitch-form min-w-0">
			{#if !pitch}
				<div class="mb-6 text-center">
					<!-- The lockup every other surface uses. A ❦ here made the one screen
					     asking for a password the one screen not wearing the brand. -->
					<div class="mx-auto mb-3 flex justify-center text-accent"><BrandMark height={40} /></div>
					<h1 class="text-h1">{titles[mode]}</h1>
					<p class="mt-1 text-small text-muted">
						{t('login.syncNote')}
					</p>
				</div>
			{/if}

			<form class="rounded-card border border-border bg-surface p-6" onsubmit={submit}>
				{#if pitch}
					<h2 class="text-h2">{formTitle}</h2>
					<p class="mt-1 mb-4 text-small text-muted">
						{mode === 'signup' ? t('login.pitchFree') : t('login.syncNote')}
					</p>
					{#if mode !== 'reset' && auth.socialEnabled}
						<!-- Apple / Google first here: one tap is the shortest way from "that
						     sounds good" to an account, which is this layout's whole job. -->
						{@render socialButtons()}
						<div class="or-divider text-small text-muted" aria-hidden="true">{t('login.or')}</div>
					{/if}
				{/if}
				<label class="mb-1 block text-small font-medium text-muted" for="email">{t('login.email')}</label>
				<input
					id="email"
					type="email"
					bind:value={email}
					autocomplete="email"
					required
					placeholder="you@example.com"
					aria-invalid={error ? 'true' : undefined}
					aria-describedby={error ? 'auth-error' : undefined}
					class="field mb-3 w-full"
				/>

				{#if mode !== 'reset'}
					<label class="mb-1 block text-small font-medium text-muted" for="password">{t('login.password')}</label>
					<div class="pw-wrap mb-1" style="--reveal-w: {revealW}px">
						<input
							id="password"
							type={showPassword ? 'text' : 'password'}
							bind:value={password}
							autocomplete={mode === 'signin' ? 'current-password' : 'new-password'}
							required
							minlength="6"
							placeholder="••••••••"
							aria-invalid={error ? 'true' : undefined}
							aria-describedby="{error ? 'auth-error ' : ''}password-rule"
							class="field w-full"
						/>
						<!-- A reveal, because the alternative on a phone keyboard is typing a
						     password you cannot see and finding out only after it fails. -->
						<button
							bind:clientWidth={revealW}
							type="button"
							class="pw-toggle"
							onclick={() => (showPassword = !showPassword)}
							aria-pressed={showPassword}
						>
							{showPassword ? t('login.hidePassword') : t('login.showPassword')}
						</button>
					</div>
					<!-- Stated up front, not discovered when the browser rejects the form. -->
					<p id="password-rule" class="mb-3 text-micro text-muted">{t('login.passwordRule')}</p>
				{/if}

				<!-- Rendered unconditionally, empty and zero-height when there is nothing
				     to say: a live region is only announced if it was already in the DOM
				     when its text arrived, so inserting the <p> together with the message
				     is the classic way to ship an error no screen reader ever reads out. -->
				<p id="auth-error" role="alert" class="text-small text-danger {error ? 'mb-3' : ''}">
					{error ?? ''}
				</p>

				<button
					class="btn btn-primary w-full"
					class:pitch-cta={pitch && mode === 'signup'}
					type="submit"
					disabled={busy || !auth.enabled}
					aria-busy={busy ? 'true' : undefined}
				>
					{#if busy}<QuillLoader />{/if}
					{mode === 'signin'
						? t('account.signIn')
						: mode === 'signup'
							? pitch
								? t(`${pitchKey}Cta`)
								: t('login.createAccountBtn')
							: t('login.sendReset')}
				</button>

				{#if mode !== 'reset'}
					<button
						class="btn btn-ghost mt-2 w-full"
						type="button"
						onclick={magicLink}
						disabled={busy || !auth.enabled}
					>
						{auth.emailCodes ? t('login.emailMeCode') : t('login.magicLink')}
					</button>

					{#if !pitch && auth.socialEnabled}
						<div class="or-divider text-small text-muted" aria-hidden="true">{t('login.or')}</div>
						{@render socialButtons()}
					{/if}
				{/if}

				{#if mode === 'signin'}
					<p class="mt-4 mb-0 text-center text-small">
						<button type="button" class="tap text-accent" onclick={() => switchMode('reset')}>
							{t('login.forgot')}
						</button>
					</p>
				{/if}
			</form>

			<p class="mt-4 text-center text-small text-muted">
				{#if mode === 'signin'}
					{t('login.newTo')}
					<button type="button" class="tap text-accent" onclick={() => switchMode('signup')}>{t('login.createAccountLink')}</button>
				{:else if mode === 'signup'}
					{t('login.haveAccount')}
					<button type="button" class="tap text-accent" onclick={() => switchMode('signin')}>{t('account.signIn')}</button>
				{:else}
					<button type="button" class="text-accent" onclick={() => switchMode('signin')}><Arrow back /> {t('login.backToSignIn')}</button>
				{/if}
			</p>

			{#if !auth.enabled}
				<p class="mt-4 text-center text-small text-muted">
					{t('login.accountsDisabled')}
				</p>
			{/if}
		</div>
		{#if pitch}<div class="pitch-feats"><LoginPitch kind={pitch} part="features" /></div>{/if}
	{/if}
</div>

<style>
	/* Pitch beside the form on wide screens, above it on narrow ones. */
	.pitch-layout {
		display: grid;
		gap: 2rem;
		align-items: start;
		grid-template-areas: 'intro' 'form' 'feats';
	}
	.pitch-intro {
		grid-area: intro;
		min-width: 0;
	}
	.pitch-form {
		grid-area: form;
	}
	.pitch-feats {
		grid-area: feats;
		min-width: 0;
	}
	@media (min-width: 60rem) {
		.pitch-layout {
			grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
			grid-template-areas: 'intro form' 'feats form';
			column-gap: 3.5rem;
			row-gap: 1.5rem;
			padding-top: 3.5rem;
		}
	}
	/* The one solid primary on this page, only where it creates the account the
	   pitch just sold — the same exception the footer invite makes (STYLE_GUIDE §5). */
	.pitch-cta {
		background: var(--accent);
		border-color: var(--accent);
		color: var(--accent-contrast);
	}
	.pitch-cta:hover:not(:disabled) {
		background: color-mix(in srgb, var(--accent) 88%, var(--text));
	}
	.mail-badge {
		display: flex;
		height: 3.25rem;
		width: 3.25rem;
		align-items: center;
		justify-content: center;
		border-radius: var(--radius-pill);
		font-family: var(--font-display);
		font-size: var(--fs-h2);
		color: var(--accent);
		background: color-mix(in srgb, var(--accent) 14%, transparent);
	}
	.mail-badge {
		color: var(--gold);
		background: color-mix(in srgb, var(--gold) 16%, transparent);
	}
	.or-divider {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		margin: 1rem 0;
	}
	.or-divider::before,
	.or-divider::after {
		content: '';
		flex: 1;
		height: 1px;
		background: var(--border);
	}
	/* The reveal sits inside the field's box rather than beside it, so the input
	   keeps the full row width the other fields have. */
	.pw-wrap {
		position: relative;
	}
	.pw-wrap .field {
		/* Measured rather than a fixed 4.5rem: the label is translated, and the
		   Ukrainian and Swahili words are wide enough to sit on top of the dots. */
		padding-inline-end: calc(var(--reveal-w, 3rem) + 1.1rem);
	}
	/* Padded to a thumb-sized target (it sits inside the field, so the
	   padding costs no layout). */
	.pw-toggle {
		position: absolute;
		inset-inline-end: 0.2rem;
		padding: 0.5rem 0.4rem;
		top: 50%;
		transform: translateY(-50%);
		font-size: var(--fs-small);
		font-weight: 600;
		color: var(--accent);
		background: none;
		border: 0;
		cursor: pointer;
	}
</style>
