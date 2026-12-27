<script lang="ts">
	import { auth } from '#lib/auth.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import AppleButton from '#lib/components/AppleButton.svelte';
	import GoogleButton from '#lib/components/GoogleButton.svelte';

	/**
	 * The one-tap sign-in buttons, for /login and the sign-up panel: Sign in
	 * with Apple (iPhone app only, first — Apple asks that it be at least as
	 * prominent as the others) and Google, each only where `auth` turns it on.
	 * Where Apple shows, a line steers website readers to the way they signed
	 * up there: an Apple sign-in behind Hide My Email would make them a new,
	 * empty account (AppleRelayPrompt is the catch if it does). Renders
	 * nothing when neither is on, so callers gate their "or" divider on
	 * `auth.socialEnabled`.
	 */
	let {
		onsignin,
		disabled = false
	}: { onsignin: (provider: 'apple' | 'google') => void; disabled?: boolean } = $props();
	const t = i18n.t;
</script>

{#if auth.appleEnabled}
	<AppleButton onclick={() => onsignin('apple')} {disabled} />
{/if}
{#if auth.googleEnabled}
	<div class:mt-2={auth.appleEnabled}><GoogleButton onclick={() => onsignin('google')} {disabled} /></div>
{/if}
{#if auth.appleEnabled}
	<p class="mt-2 mb-0 text-center text-small text-muted">{t('login.webAccountHint')}</p>
{/if}
