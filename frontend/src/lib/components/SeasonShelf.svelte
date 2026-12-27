<script lang="ts">
	import { onMount } from 'svelte';
	import { watchToday } from '#lib/today.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { churchCalendar } from '#lib/churchCalendar.svelte.ts';
	import { seasonShelfTitleKey, shelfSeasonOn, type ShelfSeason } from '#lib/seasonShelf.ts';
	import type { CoverBook } from '#lib/library-public.ts';
	import DiscoverStrip from '#lib/components/DiscoverStrip.svelte';

	/**
	 * "For this season" on the home page (#lib/seasonShelf): the row the home
	 * snapshot cut for today's season of the Church year, in the reader's
	 * language. Chosen on mount, on the reader's own date and calendar (the
	 * page is prerendered, and a build-day choice would freeze), so nothing is
	 * drawn until then, and nothing at all in Ordinary Time.
	 */
	let { rows }: { rows?: Partial<Record<ShelfSeason, CoverBook[]>> } = $props();
	const t = i18n.t;

	let season = $state<ShelfSeason | null>(null);
	onMount(() => watchToday((now) => (season = shelfSeasonOn(now, churchCalendar.tradition))));
	const books = $derived(season ? (rows?.[season] ?? []) : []);
</script>

{#if season && books.length}
	<DiscoverStrip
		{books}
		band="none"
		belowHero
		title={t(seasonShelfTitleKey(season, churchCalendar.tradition))}
		linkText={t('home.allBooks')}
	/>
{/if}
