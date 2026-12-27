<script lang="ts">
	import { onMount } from 'svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { getPlanRemindersBlocked, saveMyEmailPreferences } from '#lib/library-public.ts';

	/**
	 * Says so when a plan's "Email me" switch is on but the reader's email
	 * settings will stop the reminder arriving. Mount it only for a signed-in
	 * reader whose plan email is on: it asks the API on mount. Silent while
	 * loading and if the settings can't be read, so a network blip never
	 * shows a false warning. Nothing here changes a setting by itself; only
	 * the "Turn them on" button does, because the reader turned them off on
	 * purpose.
	 */
	const t = i18n.t;

	// The server names the reason, from the same checks its sender makes.
	let blocked = $state<'suppressed' | 'all' | 'language' | 'stream' | null>(null);
	let busy = $state(false);

	onMount(async () => {
		try {
			blocked = (await getPlanRemindersBlocked()).plan_reminders_blocked ?? null;
		} catch {
			/* can't tell — say nothing */
		}
	});

	async function turnOn() {
		if (busy) return;
		busy = true;
		try {
			const saved = await saveMyEmailPreferences({ streams: { plan_reminders: true } });
			blocked = saved.plan_reminders_blocked ?? null;
		} catch {
			/* leave the note up; the reader can try again */
		} finally {
			busy = false;
		}
	}
</script>

{#if blocked}
	<p class="basis-full text-small text-warning" role="status" data-testid="plan-email-blocked">
		{#if blocked === 'suppressed'}
			{t('plans.emailBlockedSuppressed')}
		{:else if blocked === 'language'}
			{t('plans.emailBlockedLanguage')}
		{:else if blocked === 'all'}
			{t('plans.emailBlockedAll')}
			<a
				class="font-medium text-accent hover:underline"
				href="{localizeHref('/settings')}?section=email"
			>
				{t('plans.emailBlockedSettings')}
			</a>
		{:else}
			{t('plans.emailBlockedStream')}
			<button
				type="button"
				class="font-medium text-accent hover:underline"
				disabled={busy}
				onclick={turnOn}
			>
				{t('plans.emailBlockedTurnOn')}
			</button>
		{/if}
	</p>
{/if}
