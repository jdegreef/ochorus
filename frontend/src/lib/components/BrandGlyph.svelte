<script lang="ts">
	// The book-and-quill WITHOUT the name, in its bold cut (#lib/brand/boldCut.js):
	// the same traced drawing with an outline in its own colour, so the hairlines
	// hold up small. For the places the mark is 64px or less — the loader, the
	// end-of-book colophon, the quiet-page watermark. The header and footer keep
	// the full lockup (BrandMark) and its original hairline.
	//
	// Paints in currentColor, like BrandMark, and <use>s the symbol BrandSprite
	// defines once per document. Decorative unless given a `label`.
	import { MARK_SYMBOL_ID } from '#lib/brand/lockup.ts';
	import { boldPad, boldStroke, MARK_H, MARK_W } from '#lib/brand/boldCut.js';

	let {
		size = 32,
		weightAt,
		label,
		class: klass = ''
	}: {
		/** CSS px across. */
		size?: number;
		/** The px the outline is weighted for, when it differs from `size` (a
		 *  watermark drawn huge but meant to read like the small mark). */
		weightAt?: number;
		label?: string;
		class?: string;
	} = $props();

	const stroke = $derived(boldStroke(weightAt ?? size));
	const pad = $derived(boldPad(weightAt ?? size));
</script>

<svg
	class="brandglyph {klass}"
	width={size}
	height={size}
	viewBox="{-pad} {-pad} {MARK_W + 2 * pad} {MARK_H + 2 * pad}"
	role={label ? 'img' : undefined}
	aria-label={label}
	aria-hidden={label ? undefined : 'true'}
	focusable="false"
>
	<use
		href="#{MARK_SYMBOL_ID}"
		width={MARK_W}
		height={MARK_H}
		fill="currentColor"
		stroke="currentColor"
		stroke-width={stroke}
		stroke-linejoin="round"
	/>
</svg>

<style>
	.brandglyph {
		display: block;
		flex: none;
	}
</style>
