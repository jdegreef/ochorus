<script lang="ts">
	import type { Snippet } from 'svelte';
	import { invalidateAll } from '$app/navigation';
	import { i18n } from '$lib/i18n.svelte';
	import EmptyArt, { type EmptyArtName } from '$lib/components/EmptyArt.svelte';
	import BrandGlyph from '$lib/components/BrandGlyph.svelte';

	/**
	 * The one "nothing here" panel for a browse surface.
	 *
	 * The five browse pages each drew their own: Books a bordered card with a
	 * button, Biographies a bare centred block, Sermons and Topics and Plans a
	 * single line of muted body text with no affordance at all. The same
	 * situation therefore looked like a designed state on one page and like a
	 * rendering failure on another.
	 *
	 * `onRetry` rather than a snippet for the commonest case: four callers were
	 * about to write out the same three lines of `invalidateAll()` button, and
	 * import `invalidateAll` to do it.
	 */
	let {
		message,
		onRetry,
		action,
		art
	}: {
		/** What is (not) here, in the reader's language. */
		message: string;
		/** Show a Try again that re-runs the page's load — for a failed fetch. */
		onRetry?: boolean;
		/**
		 * Anything else: a link to the English library, a clear-filters button.
		 * Pass `undefined` rather than a snippet that renders nothing, or the
		 * panel keeps the space the action would have taken.
		 */
		action?: Snippet;
		/**
		 * The engraving above the message (EmptyArt). A failed load always draws
		 * the snuffed candle; otherwise the lamp and open book unless the caller
		 * names the moment ("search" for no matches, "language" for not yet in
		 * this language, …).
		 */
		art?: EmptyArtName;
	} = $props();

	const t = i18n.t;
</script>

<!-- The logo, very large and faint behind the message (logo ideas #11): an
     empty page reads as finished rather than broken. Decorative. -->
<div class="empty-state rounded-card border border-border bg-surface p-8 text-center">
	<BrandGlyph size={260} weightAt={64} class="watermark" />
	<EmptyArt name={onRetry ? 'failed' : (art ?? 'book')} class="mb-4" />
	<p class="text-body text-text">{message}</p>
	{#if onRetry}
		<button class="btn btn-primary mt-4" onclick={() => invalidateAll()}>{t('error.tryAgain')}</button>
	{:else if action}
		<div class="mt-4">{@render action()}</div>
	{/if}
</div>

<style>
	.empty-state {
		position: relative;
		overflow: hidden;
		isolation: isolate;
	}
	.empty-state :global(.watermark) {
		position: absolute;
		inset-inline-end: -2.5rem;
		bottom: -3.5rem;
		z-index: -1;
		color: var(--accent);
		opacity: 0.06;
		pointer-events: none;
	}
</style>
