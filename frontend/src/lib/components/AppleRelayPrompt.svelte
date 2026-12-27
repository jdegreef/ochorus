<script lang="ts">
	import { goto } from '$app/navigation';
	import { auth } from '#lib/auth.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import ModalShell from '#lib/components/ModalShell.svelte';

	/**
	 * Asked once, right after Sign in with Apple CREATED an account behind a
	 * Hide My Email relay address (`auth.appleRelayPrompt`): Supabase links a
	 * sign-in to an existing account only by email, so a website reader who
	 * hid theirs lands in a new, empty account. "I already have an account"
	 * deletes that empty account (and revokes Apple) and returns to sign-in,
	 * where Google or their email finds their library. Rendered by the layout.
	 */
	const t = i18n.t;
	let busy = $state(false);
	let failed = $state(false);

	const keep = () => (auth.appleRelayPrompt = null);
	async function existing() {
		busy = true;
		failed = false;
		const undone = await auth.undoAppleSignup();
		busy = false;
		if (undone) goto(localizeHref('/login'));
		else failed = true;
	}
</script>

<ModalShell
	onClose={keep}
	role="alertdialog"
	ariaLabelledby="arp-title"
	ariaDescribedby="arp-body"
	width="26rem"
>
	<h2 id="arp-title" class="mb-2 text-h3">{t('appleRelay.title')}</h2>
	<p id="arp-body" class="mb-5 text-body text-muted">{t('appleRelay.body')}</p>
	<div class="flex flex-col gap-2">
		<button class="btn btn-primary" onclick={keep} disabled={busy}>{t('appleRelay.new')}</button>
		<button class="btn btn-ghost" onclick={existing} disabled={busy}>{t('appleRelay.existing')}</button>
	</div>
	{#if failed}<p role="alert" class="mt-3 mb-0 text-small text-danger">{t('authErr.generic')}</p>{/if}
</ModalShell>
