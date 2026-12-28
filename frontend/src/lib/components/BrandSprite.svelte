<script lang="ts">
	// Defines the Ochorus wordmark and the bare mark as <symbol>s ONCE per
	// document; every BrandMark / BrandGlyph then references one with <use>.
	// Rendered once at the top of the root layout.
	// Hidden but present in the DOM so same-document <use href="#…"> resolves.
	import { onMount } from 'svelte';
	import { BOOK_CLIP_ID, LOCKUP_SYMBOL, MARK_SYMBOL_ID, QUILL_CLIP_ID } from '#lib/brand/lockup.ts';
	import { MARK_H, MARK_W } from '#lib/brand/boldCut.js';

	// The bare mark's paths arrive after mount (see #lib/brand/markSymbol). Its
	// <symbol> is always in the markup, empty until then: the prerender checks
	// every href="#id" (BrandGlyph's <use>) against the page's ids.
	let markPaths = $state('');
	onMount(() => {
		import('#lib/brand/markSymbol.ts').then((m) => (markPaths = m.MARK_PATHS));
	});
</script>

<svg class="brand-sprite" aria-hidden="true" focusable="false" width="0" height="0">
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- our own build-time asset -->
	{@html LOCKUP_SYMBOL}
	<symbol id={MARK_SYMBOL_ID} viewBox="0 0 {MARK_W} {MARK_H}" overflow="visible">
		<!-- eslint-disable-next-line svelte/no-at-html-tags -- our own build-time asset -->
		{@html markPaths}
	</symbol>
	<!-- The mark split in two for QuillLoader, in the mark's own units: the
	     quill (up-right of the nib) and the book (everything else). -->
	<defs>
		<clipPath id={QUILL_CLIP_ID} clipPathUnits="userSpaceOnUse">
			<rect x="300" y="-80" width="420" height="425" />
		</clipPath>
		<clipPath id={BOOK_CLIP_ID} clipPathUnits="userSpaceOnUse">
			<path d="M-80-80H300V345H720V720H-80Z" />
		</clipPath>
	</defs>
</svg>

<style>
	.brand-sprite {
		position: absolute;
		width: 0;
		height: 0;
		overflow: hidden;
	}
</style>
