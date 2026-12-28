<script lang="ts">
	import { i18n } from '#lib/i18n.svelte.ts';
	import { getEmailPreferences, saveEmailPreferences } from '#lib/library-public.ts';
	import EmailPreferencesPanel from '#lib/components/EmailPreferencesPanel.svelte';

	const t = i18n.t;

	let { data }: { data: { token: string } } = $props();
</script>

<svelte:head>
	<title>{t('email_prefs.title')} — Ochorus</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<div class="mx-auto max-w-[34rem] px-5 py-12">
	<h1 class="text-h1 mb-1">{t('email_prefs.title')}</h1>
	<EmailPreferencesPanel
		load={() => getEmailPreferences(data.token)}
		save={(update) => saveEmailPreferences(data.token, update)}
	/>
</div>
