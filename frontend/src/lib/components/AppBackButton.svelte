<script lang="ts">
	import { appNav } from '$lib/appNav.svelte';
	import { backTarget, goBack } from '$lib/appNavHistory.svelte';
	import { i18n } from '$lib/i18n.svelte';
	import { localizeHref } from '$lib/href';
	import Icon from '$lib/components/Icon.svelte';

	/**
	 * The installed app's Back (app-navigation idea #1): there is no browser
	 * button there. Named for where it goes; where that is lives in
	 * $lib/appNavHistory. Loaded by the root layout only where appNav.enabled.
	 */
	const t = i18n.t;
	const target = $derived(
		backTarget(appNav, { label: t('nav.home'), href: localizeHref('/'), back: t('nav.back') })
	);
</script>

{#if target}
	<!-- A button: it may step back through history rather than follow a link. -->
	<button
		class="appback"
		onclick={() => goBack(target)}
		aria-label={`${t('nav.back')}: ${target.label}`}
		title={target.label}
	>
		<Icon name="chevron-left" size={22} />
		<span class="appback-label"><bdi>{target.label}</bdi></span>
	</button>
{/if}
