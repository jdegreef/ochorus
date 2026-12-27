<!--
	"Show N more" for a list that is only cut short on a phone. Every item is in
	the HTML, so the crawl, a wide screen and a reader without JavaScript get the
	whole list; the ones past the limit carry `.phone-later` (app.css), which
	hides them below 640px, and this button takes the class off.
-->
<script lang="ts">
	import type { Pager } from '$lib/paging.svelte';
	import ShowMore from '$lib/components/ShowMore.svelte';

	let { pager }: { pager: Pager } = $props();
</script>

<svelte:head>
	{#if pager.remaining > 0}
		<!-- eslint-disable-next-line svelte/no-at-html-tags -- a constant -->
		{@html '<noscript><style>.phone-later{display:revert!important}</style></noscript>'}
	{/if}
</svelte:head>

{#if pager.remaining > 0}<div class="mb-10 sm:hidden"><ShowMore {pager} /></div>{/if}
