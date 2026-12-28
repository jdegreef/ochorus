<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import Emblem from '#lib/components/Emblem.svelte';
	import { track } from '#lib/analytics.ts';
	import { FOR_LINKS, forIndexPath, forLabel, forPath } from '#lib/forLinks.ts';
	import { FOR_META } from '#lib/forMeta.ts';
	import { HOME_HERO_FOR, HOME_HERO_GROUPS, PROMO_WORDS, promoLocale } from '#lib/forPromos.ts';
	import { FOR_EVENT } from '#lib/forSections.ts';
	import { lang } from '#lib/lang.svelte.ts';

	/**
	 * The hero's way in to the group pages (HomeIntro): "Reading with others?",
	 * four groups as emblem pills and a link to all of them — on the first
	 * screen, where the "Who Ochorus is for" section (HomeAudienceHubs) is
	 * halfway down. A phone keeps the one line and its link and drops the
	 * pills, so the Today card still starts in the first screen. Shown where
	 * the pages are written (English, French); elsewhere nothing.
	 */
	const locale = $derived(promoLocale(lang.current));
	const groups = FOR_LINKS.filter((l) => HOME_HERO_GROUPS.includes(l.slug));
</script>

{#if locale}
	{@const w = HOME_HERO_FOR[locale]}
	<div class="hero-for mt-5 max-w-xl">
		<p class="text-small">
			<strong class="font-semibold text-text">{w.lead}</strong>
			<span class="text-muted max-sm:hidden">{w.line}</span>
			<a
				class="font-semibold sm:hidden"
				href={forIndexPath(locale)}
				onclick={() => track(FOR_EVENT, { group: 'index', action: 'home-hero' })}
			>
				{PROMO_WORDS[locale].all}
				<Arrow />
			</a>
		</p>
		<div class="mt-3 flex flex-wrap items-center gap-2 max-sm:hidden">
			{#each groups as l (l.slug)}
				{@const meta = FOR_META[l.slug]}
				<a
					class="for-pill"
					href={forPath(l.slug, locale)}
					style="--group: {meta.accent}"
					onclick={() => track(FOR_EVENT, { group: l.slug, action: 'home-hero' })}
				>
					<span class="emblem-chip group-chip"><Emblem name={meta.emblem} /></span>{forLabel(
						l,
						locale
					)}
				</a>
			{/each}
			<a
				class="tap ms-1 text-small font-semibold"
				href={forIndexPath(locale)}
				onclick={() => track(FOR_EVENT, { group: 'index', action: 'home-hero' })}
			>
				{w.all(FOR_LINKS.length)}
				<Arrow />
			</a>
		</div>
	</div>
{/if}

<style>
	/* Under a hairline, so it reads as a second, quieter way in after the
	   library's own button and counts. */
	.hero-for {
		border-top: 1px solid var(--border);
		padding-top: 1rem;
	}
	.for-pill {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		min-height: 2.25rem;
		padding: 0.2rem 0.8rem 0.2rem 0.25rem;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius-pill);
		background: var(--surface);
		color: var(--text);
		font-size: var(--fs-small);
		text-decoration: none;
	}
	.for-pill:hover {
		border-color: color-mix(in srgb, var(--group) 55%, var(--border-strong));
	}
	.for-pill .emblem-chip {
		--chip-size: 1.75rem;
	}
</style>
