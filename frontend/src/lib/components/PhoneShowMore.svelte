<!--
	"Show N more" for a list that is only cut short on a phone. Every item is in
	the HTML, so the crawl, a wide screen and a reader without JavaScript get the
	whole list; the ones past the limit carry `.phone-later` (app.css), which
	hides them below 640px, and this button takes the class off.
-->
<script lang="ts">
	import type { Pager } from '#lib/paging.svelte.ts';
	import ShowMore from '#lib/components/ShowMore.svelte';

	let { pager }: { pager: Pager } = $props();
</script>

{#if pager.remaining > 0}<div class="mb-10 phone-show-more">
		<ShowMore {pager} />
	</div>{/if}

<style>
	/* Shown exactly where app.css hides `.phone-later`: elsewhere (a wide
	   screen, no JavaScript, a browser too old for `scripting`) the list is
	   already whole. */
	.phone-show-more {
		display: none;
	}
	@media (max-width: 639.98px) and (scripting: enabled) {
		.phone-show-more {
			display: block;
		}
	}
</style>
