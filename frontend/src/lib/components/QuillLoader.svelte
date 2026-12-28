<script lang="ts">
	// "Working on it", drawn as the logo: the book still and the quill lifting
	// and dipping like a pen (logo ideas #9, 2026-12-07). It stands where a
	// spinner would — beside a busy button's label, or alone while a page waits.
	// Bold cut (#lib/brand/boldCut.js), since it is always small. Decorative:
	// the busy control's aria-busy (or the page's own text) carries the state.
	// Under reduced motion the global block stills it, leaving the plain mark.
	import { BOOK_CLIP_ID, MARK_SYMBOL_ID, QUILL_CLIP_ID } from '#lib/brand/lockup.ts';
	import { boldPad, boldStroke, MARK_H, MARK_W } from '#lib/brand/boldCut.js';

	let {
		size = '1.15em',
		weightAt = 18,
		class: klass = ''
	}: {
		/** Any CSS length; em by default so it sits in a line of text. */
		size?: number | string;
		/** The px the outline is weighted for (see BrandGlyph). */
		weightAt?: number;
		class?: string;
	} = $props();

	const css = $derived(typeof size === 'number' ? `${size}px` : size);
	const stroke = $derived(boldStroke(weightAt));
	const pad = $derived(boldPad(weightAt));
</script>

<svg
	class="quill-loader {klass}"
	style:width={css}
	style:height={css}
	viewBox="{-pad} {-pad} {MARK_W + 2 * pad} {MARK_H + 2 * pad}"
	aria-hidden="true"
	focusable="false"
	fill="currentColor"
	stroke="currentColor"
	stroke-width={stroke}
	stroke-linejoin="round"
>
	<g clip-path="url(#{BOOK_CLIP_ID})">
		<use href="#{MARK_SYMBOL_ID}" width={MARK_W} height={MARK_H} />
	</g>
	<g class="quill">
		<g clip-path="url(#{QUILL_CLIP_ID})">
			<use href="#{MARK_SYMBOL_ID}" width={MARK_W} height={MARK_H} />
		</g>
	</g>
</svg>

<style>
	.quill-loader {
		display: inline-block;
		flex-shrink: 0;
		overflow: visible;
	}
	.quill {
		/* Round the nib, where the pen meets the page. */
		transform-origin: 352px 338px;
		animation: quill-dip 1.4s ease-in-out infinite;
	}
	@keyframes quill-dip {
		0%,
		100% {
			transform: rotate(0deg);
		}
		50% {
			/* tilt-ok: the quill dips like a pen; not a cover */
			transform: rotate(-9deg) translate(6px, -46px);
		}
	}
</style>
