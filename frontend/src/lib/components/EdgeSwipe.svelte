<script lang="ts">
	import { appNav } from '#lib/appNav.svelte.ts';
	import { backTarget, goBack, ledger } from '#lib/appNavHistory.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import Icon from '#lib/components/Icon.svelte';
	import { EDGE, COMMIT, edgeSide, swipeProgress } from '#lib/edgeSwipe.ts';

	/**
	 * Swipe in from the screen's edge to go back — or, from the other edge,
	 * forward (app-navigation idea #3). Only in the home-screen web app on iOS,
	 * which gives an installed web app no back gesture at all; the native
	 * app's web view has its own (iOS) and Android its system Back. A thin
	 * strip at each edge only, so the reader's page-turn swipes and every
	 * horizontal scroller keep working; the layout switches it off on the
	 * reading surfaces altogether. In Arabic the edges swap.
	 *
	 * A round arrow follows the finger in from the edge and fills once the
	 * swipe has gone far enough to count; let go short of that and nothing
	 * happens.
	 */
	let { disabled = false }: { disabled?: boolean } = $props();
	const onback = () =>
		goBack(
			backTarget(appNav, {
				label: i18n.t('nav.home'),
				href: localizeHref('/'),
				back: i18n.t('nav.back')
			})
		);

	let side = $state<'back' | 'forward' | null>(null);
	let startX = 0;
	let startY = 0;
	let y = $state(0);
	let progress = $state(0);
	let fromLeft = $state(true);

	function start(e: TouchEvent) {
		if (disabled || e.touches.length !== 1) return;
		const t = e.touches[0];
		const rtl = document.documentElement.dir === 'rtl';
		const s = edgeSide(t.clientX, window.innerWidth, rtl);
		if (!s || (s === 'forward' && !ledger.canForward)) return;
		if (inScroller(e.target as Element | null)) return;
		side = s;
		fromLeft = t.clientX <= EDGE;
		startX = t.clientX;
		startY = t.clientY;
		y = t.clientY;
		progress = 0;
	}
	/** A touch on a shelf that scrolls sideways is that shelf's, not ours. */
	function inScroller(el: Element | null): boolean {
		for (; el && el !== document.body; el = el.parentElement) {
			if (
				el.scrollWidth > el.clientWidth + 1 &&
				/auto|scroll/.test(getComputedStyle(el).overflowX)
			) {
				return true;
			}
		}
		return false;
	}
	function move(e: TouchEvent) {
		if (!side) return;
		const t = e.touches[0];
		const dx = fromLeft ? t.clientX - startX : startX - t.clientX;
		// A mostly vertical drag is a scroll that began near the edge.
		if (Math.abs(t.clientY - startY) > Math.max(24, Math.abs(dx))) {
			side = null;
			return;
		}
		y = t.clientY;
		progress = swipeProgress(dx);
	}
	function end() {
		if (side && progress >= 1) {
			if (side === 'back') onback();
			else history.forward();
		}
		side = null;
		progress = 0;
	}
</script>

<svelte:window
	ontouchstart={start}
	ontouchmove={move}
	ontouchend={end}
	ontouchcancel={() => ((side = null), (progress = 0))}
/>

{#if side && progress > 0}
	<div
		class="edge-arrow"
		class:ready={progress >= 1}
		aria-hidden="true"
		style="top: {y}px; {fromLeft ? 'left' : 'right'}: {Math.min(progress, 1) * COMMIT * 0.6 -
			24}px; opacity: {Math.min(progress * 1.4, 1)}"
	>
		<Icon name={fromLeft ? 'chevron-left' : 'chevron-right'} size={22} mirror={false} />
	</div>
{/if}

<style>
	.edge-arrow {
		position: fixed;
		z-index: var(--z-floating);
		width: 2.75rem;
		height: 2.75rem;
		margin-top: -1.375rem;
		display: grid;
		place-items: center;
		border-radius: 50%;
		background: var(--surface);
		color: var(--accent);
		border: 1px solid var(--border);
		box-shadow: var(--shadow-popover);
		pointer-events: none;
	}
	.edge-arrow.ready {
		background: var(--accent);
		color: var(--bg);
		border-color: var(--accent);
	}
</style>
