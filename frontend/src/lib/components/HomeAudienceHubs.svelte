<script lang="ts">
	import { toBookTile, type CoverFace, type HubAudience } from '#lib/library-public.ts';
	import CoverStrip from '#lib/components/CoverStrip.svelte';
	import { AUDIENCE_HUBS } from '#lib/audienceHub.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import HomeForGroups from '#lib/components/HomeForGroups.svelte';
	import SectionHeader from '#lib/components/SectionHeader.svelte';
	import { FOR_LINKS, forIndexPath } from '#lib/forLinks.ts';
	import { forIndexCard } from '#lib/forMeta.ts';
	import { HOME_FOR_LINE, PROMO_WORDS, promoLocale } from '#lib/forPromos.ts';
	import { lang } from '#lib/lang.svelte.ts';

	/**
	 * The home page's way in to the young-reader hubs — one row card each,
	 * shown only for the hubs this language has something in (the snapshot's
	 * `audiences`, so a locale never links to an empty hub). Renders nothing
	 * when neither has.
	 *
	 * Each door fans out three of its own covers (homepage beauty #6) on a
	 * ground of its own — warm for the young readers, cool for the teens — so
	 * a parent sees at once what a child would read. A door with no covers in
	 * the snapshot keeps its icon.
	 *
	 * Where the "Ochorus for …" pages are written (English, French) the
	 * section is "Who Ochorus is for": the doors, then every group page as a
	 * tile (HomeForGroups), and a link to the /for/ hub — the groups halfway
	 * down the page, where a band at its foot had been their only way in.
	 * Elsewhere it stays "For young readers and teens".
	 */
	let {
		audiences,
		covers = {}
	}: { audiences: HubAudience[]; covers?: Partial<Record<HubAudience, CoverFace[]>> } = $props();
	const t = i18n.t;

	const hubs = $derived(AUDIENCE_HUBS.filter((h) => audiences.includes(h.audience)));
	const forLoc = $derived(promoLocale(lang.current));
</script>

{#if hubs.length || forLoc}
	<section class="page-col px-5 pt-14">
		{#if forLoc}
			<SectionHeader
				title={forIndexCard(forLoc).title}
				subtitle={HOME_FOR_LINE[forLoc](FOR_LINKS.length)}
				href={forIndexPath(forLoc)}
				linkText={PROMO_WORDS[forLoc].all}
			/>
		{:else}
			<h2 class="text-h2 mb-6">{t('audience.homeHeading')}</h2>
		{/if}
		{#if hubs.length}<div class="grid gap-4 sm:grid-cols-2">
				{#each hubs as h (h.href)}
					{@const fan = (covers[h.audience] ?? []).map(toBookTile)}
					<a
						href={localizeHref(h.href)}
						class="door card-tint rounded-card border border-border p-5"
						data-audience={h.audience}
						class:has-fan={fan.length}
					>
						{#if !fan.length}
							<span
								class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-accent-soft text-accent"
								aria-hidden="true"
							>
								<Icon name={h.icon} size={20} />
							</span>
						{/if}
						<span class="min-w-0 self-center">
							<h3 class="text-h3 mb-1 text-text">{t(h.labelKey)}&nbsp;<Arrow /></h3>
							<span class="block text-small text-muted">{t(h.taglineKey)}</span>
						</span>
						{#if fan.length}
							<span class="door-fan"><CoverStrip covers={fan} size="fan" /></span>
						{/if}
					</a>
				{/each}
			</div>{/if}
		{#if forLoc}<HomeForGroups locale={forLoc} />{/if}
	</section>
{/if}

<style>
	/* A door: the words, then its covers fanned at the inline end. */
	.door {
		display: flex;
		gap: 1rem;
		align-items: flex-start;
	}
	.door.has-fan {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 40%);
		align-items: center;
		padding-block: 1.25rem 1rem;
	}
	/* Its own ground: a breath of the paper's warmth for the young readers,
	   of the accent's cool for the teens. Mixed into the surface, so dark
	   mode gets the same idea at night. */
	/* Each door on its audience's own soft colour (app.css --audience-*), so
	   the door, the hub it opens and the ribbons on its books agree. */
	.door[data-audience='young_readers'] {
		background: var(--audience-children-soft);
	}
	.door[data-audience='teens'] {
		background: var(--audience-teens-soft);
	}
	.door-fan {
		display: block;
		max-width: 13rem;
		margin-inline-start: auto;
		width: 100%;
	}
</style>
