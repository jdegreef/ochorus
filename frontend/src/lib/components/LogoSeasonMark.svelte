<script lang="ts">
	import { onMount } from 'svelte';
	import { watchToday } from '#lib/today.ts';
	import { logoDevice } from '#lib/seasonDevice.ts';
	import { churchCalendar } from '#lib/churchCalendar.svelte.ts';
	import SeasonGlyph from './SeasonGlyph.svelte';

	/**
	 * A small gold star over the header's logo through Christmastide, and a
	 * lily in Easter week (#lib/seasonDevice) — Pentecost's flames' quieter
	 * siblings, in the same spot. Decided on mount and re-checked as the day
	 * turns, like PentecostFlames, so a prerendered page never carries its
	 * build day's mark. Decorative (aria-hidden).
	 */
	let device = $state<'star' | 'lily' | null>(null);
	onMount(() => watchToday((now) => (device = logoDevice(now, churchCalendar.tradition))));
</script>

{#if device}
	<svg class="mark" viewBox="0 0 12 12" aria-hidden="true"><SeasonGlyph {device} /></svg>
{/if}

<style>
	/* Over the wordmark, in the clear space right of the quill — where the
	   Pentecost flames burn. The lockup is artwork and never mirrors, so
	   neither does this spot. */
	.mark {
		position: absolute;
		left: calc(2.6rem * var(--brand-k, 1)); /* rtl-ok: placed on the unmirrored logo artwork */
		top: calc(0.15rem * var(--brand-k, 1));
		width: calc(0.95rem * var(--brand-k, 1));
		height: calc(0.95rem * var(--brand-k, 1));
		pointer-events: none;
		fill: var(--gold);
		filter: drop-shadow(0 0 2px color-mix(in srgb, var(--gold) 50%, transparent));
	}
	@media (prefers-reduced-motion: no-preference) {
		.mark {
			animation: mark-in 900ms ease-out 0.4s backwards;
		}
	}
	@keyframes mark-in {
		from {
			opacity: 0;
			scale: 0.4;
		}
	}
</style>
