<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import { track } from '#lib/analytics.ts';
	import { FOR_LINKS, forIndexPath, forLabel, forPath } from '#lib/forLinks.ts';
	import { HOME_FOR_LINE, PROMO_WORDS, promoLocale } from '#lib/forPromos.ts';
	import { FOR_EVENT } from '#lib/forSections.ts';
	import { lang } from '#lib/lang.svelte.ts';
	import { assetUrl } from '#lib/assetUrl.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';

	/**
	 * The home page's closing band for churches and ministries (design #27,
	 * then review 2026-11 #25): one question, one sentence, three named group
	 * pages and one solid link to the /for/ hub — which lists
	 * every group page, so a leader still reaches theirs in a tap and the
	 * prerender crawler still finds each one (the footer links the hub too).
	 * The figure is the hub's own count. Shown where the pages are written
	 * (English, French); elsewhere nothing.
	 */
	const locale = $derived(promoLocale(lang.current));

	// Three groups named outright (design review 2026-11, #25), so a leader
	// sees their own setting before the hub: the ones the line itself names,
	// "from small groups to prison chaplaincy", and schools. Shown in the
	// hub's own order (FOR_LINKS).
	const EXAMPLES = ['small-groups', 'schools', 'prison-ministry'];
	const examples = FOR_LINKS.filter((l) => EXAMPLES.includes(l.slug));

	// A school Ochorus serves in Uganda (the About page's photo), beside the
	// words (homepage beauty #16): the band closes the page, so it wears the
	// house's paper and one picture of the people it is for, not the accent's
	// lavender that read like a notice. Decorative — the words say it.
	const school = { src: assetUrl('/about/school-720.webp') };
</script>

{#if locale}
	<section class="page-col px-5 pt-14" aria-labelledby="home-for-lead" lang={locale}>
		<div class="for-band">
			<img
				src={school.src}
				use:hydrateSrc={school}
				alt=""
				loading="lazy"
				width="720"
				height="480"
				class="for-photo"
			/>
			<div class="for-words">
			<h2 id="home-for-lead" class="text-h3">{PROMO_WORDS[locale].allLead}</h2>
			<p class="mt-1 max-w-2xl text-body text-muted">{HOME_FOR_LINE[locale](FOR_LINKS.length)}</p>
			<div class="mt-4 flex flex-wrap items-center gap-2">
				{#each examples as l (l.slug)}
					<a
						class="for-pill"
						href={forPath(l.slug, locale)}
						onclick={() => track(FOR_EVENT, { group: l.slug, action: 'promo-home' })}
						>{forLabel(l, locale)} <Arrow /></a
					>
				{/each}
				<a
					class="btn btn-primary btn-solid sm:ms-auto"
					href={forIndexPath(locale)}
					onclick={() => track(FOR_EVENT, { group: 'index', action: 'promo-home' })}
					>{PROMO_WORDS[locale].all} <Arrow /></a
				>
			</div>
			</div>
		</div>
	</section>
{/if}

<style>
	/* A band of its own on the house's second paper, under a thin rule of
	   the ornament gold, with the school's photo at the start (#16). */
	.for-band {
		display: grid;
		overflow: hidden;
		border: 1px solid var(--border);
		border-top: 2px solid color-mix(in srgb, var(--ornament) 80%, transparent);
		border-radius: var(--radius-card);
		background: var(--surface-2);
	}
	.for-photo {
		width: 100%;
		height: 10rem;
		object-fit: cover;
	}
	.for-words {
		padding: 1.25rem 1.5rem;
	}
	@media (min-width: 48rem) {
		.for-band {
			grid-template-columns: minmax(0, 15rem) minmax(0, 1fr);
		}
		.for-photo {
			height: 100%;
		}
	}
	.for-pill {
		display: inline-flex;
		align-items: center;
		gap: 0.3rem;
		min-height: 2.25rem;
		padding: 0.25rem 0.85rem;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius-pill);
		background: var(--surface);
		color: var(--text);
		font-size: var(--fs-small);
		text-decoration: none;
	}
	.for-pill:hover {
		border-color: var(--accent);
		color: var(--accent);
	}
</style>
