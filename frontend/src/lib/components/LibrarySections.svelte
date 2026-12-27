<!--
	The library's sections in one row under the header, on a phone: Books, the
	Bible, Topics, Plans, Sermons, Biographies. The top nav's links are folded
	away at that width and the tab bar's Library tab opens Books alone, so
	without this row every other section was two taps off, through More. Shown on
	the sections' own front pages (the layout decides); a book or a plan has its
	breadcrumb. The list is `primaryNav`, as on every other menu.
-->
<script lang="ts">
	import Icon from '#lib/components/Icon.svelte';
	import { tabStrip } from '#lib/actions/tabStrip.ts';
	import { primaryNav } from '#lib/contentNav.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { lang } from '#lib/lang.svelte.ts';

	/** The section being shown: its canonical path ("/sermons"). */
	let { current }: { current: string } = $props();
	const t = i18n.t;
</script>

<nav class="sections chip-scroller" aria-label={t('common.library')} use:tabStrip={current}>
	{#each primaryNav(lang.current) as d (d.href)}
		{@const on = d.href === current}
		<a
			class="chip section-chip"
			class:active={on}
			aria-current={on ? 'page' : undefined}
			href={localizeHref(d.href)}
			data-section={d.section}
		>
			<Icon name={d.icon} size={16} />{t(d.labelKey)}
		</a>
	{/each}
</nav>

<style>
	.sections {
		display: none;
	}
	@media (max-width: 639.98px) {
		.sections {
			display: flex;
			padding: 0.75rem 1.25rem 0;
			/* The page column opens with 2.5rem of air for a page with nothing
			   above it; under this row that much reads as a gap. */
			margin-block-end: -1rem;
			/* Above <main>, which the margin pulls over the chips' lower edge and
			   would take their taps. */
			position: relative;
			z-index: 1;
		}
	}
	.section-chip {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
	}
	.section-chip :global(svg) {
		flex-shrink: 0;
		color: var(--section-hue, var(--accent));
	}
</style>
