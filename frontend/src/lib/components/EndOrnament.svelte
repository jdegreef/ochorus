<script lang="ts">
	import { onMount } from 'svelte';
	import { watchToday } from '#lib/today.ts';
	import { chapterEndDevice, type SeasonDevice } from '#lib/seasonDevice.ts';
	import { churchCalendar } from '#lib/churchCalendar.svelte.ts';
	import SeasonGlyph from './SeasonGlyph.svelte';

	/**
	 * The gold rule that closes a chapter's text, its lozenge exchanged for the
	 * season's device through the church year (a star at Christmas, a cross in
	 * Lent, a lily at Easter, …): same size, same gold, so it stays quiet.
	 * Decided on mount, as the day turns: chapter pages are prerendered on the
	 * build's own day. The caller hides it from assistive tech.
	 */
	let device = $state<SeasonDevice | null>(null);
	onMount(() => watchToday((now) => (device = chapterEndDevice(now, churchCalendar.tradition))));
</script>

<svg viewBox="0 0 96 12" width="96" height="12">
	<path d="M0 6h38M58 6h38" stroke="currentColor" stroke-width="1" />
	{#if device}
		<g transform="translate(42 0)" fill="currentColor"><SeasonGlyph {device} /></g>
	{:else}
		<path d="M48 1l5 5-5 5-5-5z" fill="currentColor" />
	{/if}
</svg>
