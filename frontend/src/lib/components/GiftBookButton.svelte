<script lang="ts">
	import Icon from '#lib/components/Icon.svelte';
	import GiftSheet from '#lib/components/GiftSheet.svelte';
	import { i18n } from '#lib/i18n.svelte.ts';

	/**
	 * The book page's "Give this book": opens the gift sheet (GiftSheet,
	 * #lib/gift) for this one book.
	 * Sits in the `.action-strip` like Share: icon-only in the wide row, an
	 * icon over a short label ("Give") in the narrow strip.
	 */
	interface Props {
		slug: string;
		language: string;
		title: string;
	}
	let { slug, language, title }: Props = $props();
	const t = i18n.t;

	let open = $state(false);
</script>

<button
	type="button"
	class="btn btn-sm btn-ghost"
	onclick={() => (open = true)}
	aria-haspopup="dialog"
	aria-label={t('gift.give')}
	title={t('gift.give')}
>
	<Icon name="gift" size={18} strokeWidth={1.7} />
	<span class="btn-label">{t('gift.giveShort')}</span>
</button>

{#if open}
	<GiftSheet choices={[{ slug, title }]} {language} onClose={() => (open = false)} />
{/if}
