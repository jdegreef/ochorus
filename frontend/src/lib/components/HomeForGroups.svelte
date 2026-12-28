<script lang="ts">
	import Emblem from '#lib/components/Emblem.svelte';
	import { track } from '#lib/analytics.ts';
	import { FOR_LINKS, forLabel, forPath, type ForLocale } from '#lib/forLinks.ts';
	import { FOR_META } from '#lib/forMeta.ts';
	import { FOR_EVENT } from '#lib/forSections.ts';

	/**
	 * Every "Ochorus for …" page as a small tile — its emblem in its accent and
	 * its name — under the young-reader doors in the home page's "Who Ochorus
	 * is for" section (HomeAudienceHubs). The /for/ index's cards in miniature,
	 * in the hub's own order, so a leader finds their own setting halfway down
	 * the home page rather than in a band at its foot. Every tile is in the
	 * prerendered HTML (the crawler still reaches each group page from home);
	 * a phone shows the first eight, and the section's "See who Ochorus is
	 * for" link carries the rest.
	 */
	let { locale }: { locale: ForLocale } = $props();
</script>

<ul class="tiles mt-4">
	{#each FOR_LINKS as l (l.slug)}
		{@const meta = FOR_META[l.slug]}
		<li>
			<a
				class="tile group-wash"
				href={forPath(l.slug, locale)}
				style="--group: {meta.accent}"
				onclick={() => track(FOR_EVENT, { group: l.slug, action: 'home-tile' })}
			>
				<span class="badge emblem-chip group-chip"><Emblem name={meta.emblem} /></span>
				<span class="min-w-0 text-small font-semibold text-text">{forLabel(l, locale)}</span>
			</a>
		</li>
	{/each}
</ul>

<style>
	.tiles {
		display: grid;
		grid-template-columns: repeat(6, minmax(0, 1fr));
		gap: 0.625rem;
	}
	.tile {
		display: flex;
		align-items: center;
		gap: 0.625rem;
		height: 100%;
		min-height: 3.5rem;
		padding: 0.5rem 0.75rem;
		border-radius: var(--radius-card);
		line-height: 1.25;
	}
	.tile:hover {
		text-decoration: none;
		border-color: color-mix(in srgb, var(--group) 50%, var(--color-border));
	}
	.badge {
		--chip-size: 2.25rem;
	}
	@media (max-width: 1023.98px) {
		.tiles {
			grid-template-columns: repeat(3, minmax(0, 1fr));
		}
	}
	@media (max-width: 639.98px) {
		.tiles {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
		.tiles > li:nth-child(n + 9) {
			display: none;
		}
	}
</style>
