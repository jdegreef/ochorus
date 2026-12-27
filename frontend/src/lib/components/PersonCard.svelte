<script lang="ts">
	import { formatLifespan } from '#lib/library-public.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { authorPath } from '#lib/originals.ts';
	import Portrait from '#lib/components/Portrait.svelte';

	// A compact person card: portrait (or initials), name and lifespan, linking
	// to the author page. Shared by the book page's "People in this book" strip
	// and the author page's "More lives" contemporaries — one shape, so the two
	// can't drift (they were a hand-rolled copy each before this).
	const t = i18n.t;

	let {
		person
	}: {
		person: {
			slug: string;
			name: string;
			photo_url: string;
			birth_year: number | null;
			death_year: number | null;
		};
	} = $props();
</script>

<a
	href={localizeHref(authorPath(person.slug))}
	data-sveltekit-preload-data="hover"
	class="card-tint flex flex-wrap items-center gap-3 rounded-card border border-border p-3"
>
	<Portrait
		slug={person.slug}
		name={person.name}
		url={person.photo_url}
		px={44}
		class="h-11 w-11"
	/>
	<!-- Beside the portrait while there is room for the dates; in a narrow
	     card (two to a row on a 320px phone) the words drop under it, so a
	     name is not cut to "Sime…" and the dates stay inside the card. -->
	<span class="min-w-0 flex-[1_1_5rem]">
		<span class="block text-body font-medium text-text">{person.name}</span>
		{#if person.birth_year}
			<span class="block whitespace-nowrap text-small text-muted"
				>{formatLifespan(person.birth_year, person.death_year, t('common.bornPrefix'))}</span
			>
		{/if}
	</span>
</a>
