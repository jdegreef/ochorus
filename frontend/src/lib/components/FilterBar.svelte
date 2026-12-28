<script lang="ts">
	import type { Snippet } from 'svelte';
	import { mediaFlag } from '#lib/mediaFlag.svelte.ts';
	import { SHORT_TOUCH } from '#lib/breakpoints.ts';

	/**
	 * A shelf's controls, pinned under the app nav so they come WITH you down a
	 * long list — Books, Sermons, Biographies and the A–Z. One copy of the sticky
	 * offset, the bottom rule and the height measurement each of them used to
	 * hand-roll.
	 *
	 * `pinned` is the height jump targets have to clear: the measured bar while
	 * it pins, 0 while it doesn't. The page adds it to the nav for its
	 * `--pinned-offset` (`calc(var(--appnav-h, 0px) + {pinned}px)`), which group
	 * headings, sticky era headings and every `scroll-margin-top` read.
	 *
	 * On a SHORT touch screen (under 500px tall — a phone held sideways; the
	 * same test as the tab bar's) no bar pins:
	 * with the nav above it, a ~90px bar left a 390px-tall
	 * landscape phone about half its height to read in.
	 */
	let {
		// Write-only: the parent reads it through bind:pinned.
		pinned = $bindable(0),
		el = $bindable(),
		class: cls = '',
		children
	}: {
		pinned?: number;
		el?: HTMLElement;
		class?: string;
		children: Snippet;
	} = $props();

	let height = $state(0);
	// Read after hydration: the page is prerendered, so the static HTML
	// assumes the bar pins (the common case at both ends of the range). The
	// queries match the stylesheet's below.
	const unpinQ = mediaFlag(SHORT_TOUCH);
	$effect(() => {
		pinned = unpinQ.matches ? 0 : height;
	});
</script>

<div
	bind:this={el}
	bind:clientHeight={height}
	class="filter-bar z-(--z-pinned) -mx-5 border-b border-border bg-bg px-5 pb-2.5 pt-3 {cls}"
>
	{@render children()}
</div>

<style>
	.filter-bar {
		position: sticky;
		top: var(--appnav-h, 0px);
	}
	@media (max-height: 499.98px) and (pointer: coarse) {
		.filter-bar {
			position: static;
		}
	}
</style>
