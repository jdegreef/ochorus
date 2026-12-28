<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import CoverStrip from '#lib/components/CoverStrip.svelte';
	import Emblem from '#lib/components/Emblem.svelte';
	import Seo from '#lib/components/Seo.svelte';
	import { assetSrcset, assetUrl } from '#lib/assetUrl.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { FOR_CHROME } from '#lib/forChrome.ts';
	import { FOR_BANDS } from '#lib/forIndex.ts';
	import {
		FOR_EYEBROW,
		FOR_FOOTER,
		FOR_INDEX,
		FOR_LINKS,
		FOR_LOCALES,
		forIndexPath,
		forLabel,
		forLocale,
		forPath
	} from '#lib/forLinks.ts';
	import { FOR_META, forIndexCard, forPhrase, forTagline } from '#lib/forMeta.ts';
	import { localizeHref } from '#lib/href.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { lang } from '#lib/lang.svelte.ts';
	import { toBookTile } from '#lib/library-public.ts';
	import { LIVE_LOCALES } from '#lib/live-locales.generated.ts';
	import { track } from '#lib/analytics.ts';
	import { GOAL_SECTION, PICKER_GOALS, pickerHref, type ForGoal } from '#lib/forPicker.ts';
	import { FOR_EVENT } from '#lib/forSections.ts';
	import { collectionPage, hreflangFor } from '#lib/seo.ts';
	import type { PageData } from './$types';

	/**
	 * Who Ochorus is for: one card per "Ochorus for …" page, each in its
	 * group's accent and emblem (FOR_META), sorted into three bands
	 * (#lib/forIndex.ts) so a pastor and a teacher each find their row without
	 * reading all eighteen. In English and French, like the pages it lists.
	 *
	 * The hero is a photograph of readers in Uganda (the About page's) beside
	 * the library's numbers; each card fans out the front of its group's first
	 * shelf and says what its page holds; the page closes on the printed books
	 * given away in East Africa. Above the cards, two lists do the sorting for
	 * a visitor who would rather not read at all: who they read with, then what
	 * they want to do — one link to that page's section (#lib/forPicker.ts).
	 */
	let { data }: { data: PageData } = $props();
	const t = i18n.t;
	const locale = $derived(forLocale(lang.current));
	const c = $derived(FOR_CHROME[locale]);
	const card = $derived(forIndexCard(locale));
	const canonical = $derived(`${SITE_URL}${forIndexPath(locale)}`);
	const title = $derived(card.title);
	const description = $derived(c.indexDescription(FOR_LINKS.map((l) => forPhrase(l.slug, locale))));

	const bySlug = new Map(FOR_LINKS.map((l) => [l.slug, l]));
	const bands = FOR_BANDS.map((b) => ({
		key: b.key,
		links: b.slugs.map((s) => bySlug.get(s)!).filter(Boolean)
	}));

	/** What a group's page holds: the sections the build found it will
	 *  show, in the order the picker offers them for that group (most likely
	 *  first), named as the page's own jump bar names them. Every page has
	 *  books, so "Books" says nothing here. */
	const inside = (slug: string): string[] => {
		const shown = data.index.sections[slug] ?? [];
		const lead = (PICKER_GOALS[slug]?.[locale] ?? []).map((g) => GOAL_SECTION[g]);
		return [...new Set([...lead.filter((sec) => shown.includes(sec)), ...shown])].map(
			(sec) => c.nav[sec as keyof typeof c.nav]
		);
	};

	const figures = $derived(
		[
			data.index.books
				? { value: data.index.books.toLocaleString(locale), name: c.counts.books }
				: null,
			{ value: LIVE_LOCALES.length.toLocaleString(locale), name: c.counts.languages },
			{ value: c.index.free, name: c.index.freeNote }
		].filter((f) => f !== null)
	);

	// The About page's hero: believers holding up their books at a church
	// gathering in Uganda. The page's largest paint, so it loads eagerly.
	const photo = {
		src: assetUrl('/about/hero-wide-1000.jpg'),
		srcset: assetSrcset('/about/hero-wide-1000.jpg 1000w, /about/hero-wide.jpg 1600w')
	};
	const closing = { src: assetUrl('/about/handover.jpg') };

	let role = $state('');
	let goal = $state('');
	const goals = $derived(role ? PICKER_GOALS[role][locale] : []);
	const chosen = $derived(role ? bySlug.get(role) : undefined);
	const chosenHref = $derived(
		chosen
			? goal
				? pickerHref(forPath(chosen.slug, locale), goal as ForGoal)
				: forPath(chosen.slug, locale)
			: ''
	);

	const pageLd = $derived(
		collectionPage({
			name: title,
			description,
			url: canonical,
			items: FOR_LINKS.map((l) => ({
				name: `${FOR_EYEBROW[locale]} ${forPhrase(l.slug, locale)}`,
				url: forPath(l.slug, locale)
			}))
		})
	);
</script>

<Seo
	title="{title} — Ochorus"
	{description}
	{canonical}
	hreflang={hreflangFor(FOR_INDEX, [...FOR_LOCALES])}
	ogImage="{SITE_URL}/og/for/{locale === 'en' ? '' : `${locale}/`}index.png"
	ogImageAlt={title}
	ogImageWidth={1200}
	ogImageHeight={630}
	structuredData={[pageLd]}
/>

<div class="page-col px-5 py-10" lang={locale}>
	<section class="hero">
		<div class="hero-words">
			<p class="eyebrow text-gold-ink">{FOR_FOOTER[locale]}</p>
			<h1 class="mt-2 text-balance font-display text-h1 font-semibold leading-tight">{title}</h1>
			<p class="lede mt-4 text-muted">{c.indexLead}</p>
			<dl class="figures">
				{#each figures as f (f.name)}
					<div>
						<dt class="text-small text-muted">{f.name}</dt>
						<dd class="font-display text-h2 font-semibold text-text">{f.value}</dd>
					</div>
				{/each}
			</dl>
		</div>
		<img
			class="hero-photo"
			src={photo.src}
			srcset={photo.srcset}
			use:hydrateSrc={photo}
			sizes="(min-width: 1024px) 34rem, 100vw"
			alt={t('about.heroAlt')}
			width="1000"
			height="444"
			fetchpriority="high"
		/>
	</section>

	<!-- Two lists instead of eighteen cards: who, then what — one link to the
	     right section of the right page. -->
	<section
		class="picker mt-8 rounded-card border border-border bg-surface p-5 sm:p-6"
		aria-labelledby="picker-heading"
	>
		<h2 id="picker-heading" class="text-h3">{c.picker.heading}</h2>
		<div class="pick-row mt-4">
			<label class="pick">
				<span class="text-small text-muted">{c.picker.who}</span>
				<select class="filter-field" bind:value={role} onchange={() => (goal = '')}>
					<option value="" disabled>{c.picker.choose}</option>
					{#each FOR_LINKS as l (l.slug)}
						<option value={l.slug}>{c.picker.roles[l.slug]}</option>
					{/each}
				</select>
			</label>
			<label class="pick">
				<span class="text-small text-muted">{c.picker.what}</span>
				<select class="filter-field" bind:value={goal} disabled={!role}>
					<option value="">{role ? c.picker.anyGoal : c.picker.choose}</option>
					{#each goals as g (g)}
						<option value={g}>{c.picker.goals[g]}</option>
					{/each}
				</select>
			</label>
			{#if chosen}
				<a
					class="btn btn-primary pick-go"
					href={chosenHref}
					onclick={() =>
						track(FOR_EVENT, { group: chosen.slug, action: `picker-${goal || 'page'}` })}
				>
					{c.picker.go(forPhrase(chosen.slug, locale))}
					<Arrow />
				</a>
			{/if}
		</div>
	</section>

	{#each bands as band (band.key)}
		{@const words = c.index.bands[band.key]}
		<section class="band" aria-labelledby="band-{band.key}">
			<div class="band-head">
				<h2 id="band-{band.key}" class="text-h2">{words.heading}</h2>
				<p class="text-small text-muted">{words.line}</p>
			</div>
			<ul class="groups">
				{#each band.links as l (l.slug)}
					{@const meta = FOR_META[l.slug]}
					{@const covers = data.index.covers[l.slug] ?? []}
					{@const has = inside(l.slug)}
					<li>
						<a
							class="group group-wash card-lift"
							href={forPath(l.slug, locale)}
							style="--group: {meta.accent}"
							onclick={() => track(FOR_EVENT, { group: l.slug, action: 'index-card' })}
						>
							{#if covers.length}
								<!-- The front of the group's first shelf: what its page holds. -->
								<span class="card-shelf">
									<CoverStrip covers={covers.map(toBookTile)} size="lg" max={3} />
								</span>
							{/if}
							<span class="card-body">
								<span class="badge emblem-chip group-chip"><Emblem name={meta.emblem} /></span>
								<span class="min-w-0">
									<span class="block text-h3 font-semibold text-text">{forLabel(l, locale)}</span>
									<span class="tagline mt-1 block text-small text-muted">
										{forTagline(l.slug, locale)}
									</span>
									{#if has.length}
										<span class="inside group-ink mt-3 text-small font-semibold">
											{#each has as h, i (h)}{#if i}<span class="sep" aria-hidden="true">
														·
													</span>{/if}<span>{h}</span>{/each}
										</span>
									{/if}
								</span>
								<span class="chev" aria-hidden="true"><Arrow /></span>
							</span>
						</a>
					</li>
				{/each}
			</ul>
		</section>
	{/each}

	<!-- The close: the ministry behind the library, for the leader deciding
	     whether to use it — the printed books given away in East Africa. -->
	<section
		class="closing mt-14 rounded-card border border-border bg-surface"
		aria-labelledby="closing-heading"
	>
		<img
			class="closing-photo"
			src={closing.src}
			use:hydrateSrc={closing}
			alt=""
			loading="lazy"
			width="695"
			height="1000"
		/>
		<div class="closing-words">
			<p class="eyebrow text-gold-ink">{c.index.closeEyebrow}</p>
			<h2 id="closing-heading" class="mt-2 max-w-[22ch] text-h2">{c.index.closeHeading}</h2>
			<p class="mt-3 max-w-xl text-body text-muted">{c.index.closeBody}</p>
			<div class="mt-6 flex flex-wrap gap-3">
				<a
					class="btn btn-primary"
					href={localizeHref('/contact')}
					onclick={() => track(FOR_EVENT, { group: 'index', action: 'contact' })}
				>
					{c.contact}
				</a>
				<a class="btn btn-ghost" href={localizeHref('/about')}>{c.index.about}</a>
			</div>
		</div>
	</section>
</div>

<style>
	/* The hero: the words, and beside them one photograph of the people the
	   library reaches. On a phone the photo leads as a short band. */
	.hero {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr);
		gap: 2.5rem;
		align-items: center;
	}
	.lede {
		font-size: var(--fs-body);
		max-width: 40ch;
	}
	.hero-photo {
		width: 100%;
		aspect-ratio: 3 / 2;
		object-fit: cover;
		object-position: 50% 30%;
		border-radius: var(--radius-card);
		box-shadow: var(--shadow-card);
	}
	.figures {
		display: flex;
		flex-wrap: wrap;
		gap: 0.75rem 2.25rem;
		margin: 1.75rem 0 0;
	}
	.figures div {
		display: flex;
		flex-direction: column-reverse;
	}
	.figures dd {
		margin: 0;
		line-height: 1;
	}

	.pick-row {
		display: flex;
		flex-wrap: wrap;
		align-items: flex-end;
		gap: 1rem;
	}
	.pick {
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
		flex: 1 1 14rem;
		min-width: 0;
	}
	.pick select {
		width: 100%;
		min-height: 2.75rem;
	}
	.pick-go {
		flex: 0 1 auto;
	}

	.band {
		margin-top: 3rem;
	}
	.band-head {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		justify-content: space-between;
		gap: 0.25rem 1rem;
		padding-bottom: 0.75rem;
		margin-bottom: 1.25rem;
		border-bottom: 1px solid var(--color-border);
	}
	.groups {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 1rem;
	}
	.group {
		display: flex;
		flex-direction: column;
		height: 100%;
		border-radius: var(--radius-card);
		overflow: hidden;
	}
	.group:hover {
		text-decoration: none;
		border-color: color-mix(in srgb, var(--group) 50%, var(--color-border));
	}
	/* A shelf across the card's head: the covers standing in a row on the
	   group's tint, a line of its accent beneath them like the shelf's edge. */
	.card-shelf {
		display: flex;
		justify-content: center;
		padding: 1.1rem 1.25rem 0.9rem;
		background: color-mix(in srgb, var(--group) 10%, transparent);
		border-bottom: 1px solid color-mix(in srgb, var(--group) 22%, var(--color-border));
	}
	.card-body {
		display: flex;
		gap: 1rem;
		align-items: flex-start;
		padding: 1.25rem;
	}
	.badge {
		--chip-size: 3.5rem;
	}
	.inside {
		display: flex;
		flex-wrap: wrap;
		gap: 0 0.5rem;
	}
	.chev {
		display: none;
	}

	.closing {
		display: grid;
		grid-template-columns: minmax(0, 0.8fr) minmax(0, 1.2fr);
		overflow: hidden;
	}
	.closing-photo {
		width: 100%;
		height: 100%;
		max-height: 26rem;
		object-fit: cover;
		object-position: 50% 35%;
	}
	.closing-words {
		align-self: center;
		padding: 2rem;
	}

	@media (max-width: 1023.98px) {
		.groups {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
		.hero {
			grid-template-columns: minmax(0, 1fr);
			gap: 1.5rem;
		}
		.hero-photo {
			order: -1;
			aspect-ratio: 16 / 7;
		}
	}
	/* A phone: each group a row — emblem, name, one line — so the eighteen
	   fit in about two screens instead of six. */
	@media (max-width: 639.98px) {
		.groups {
			grid-template-columns: minmax(0, 1fr);
			gap: 0;
		}
		.group {
			border: 0;
			border-bottom: 1px solid var(--color-border);
			border-radius: 0;
			background: none;
		}
		.card-body {
			align-items: center;
			gap: 0.85rem;
			padding: 0.75rem 0.25rem;
		}
		.badge {
			--chip-size: 2.75rem;
		}
		.group .text-h3 {
			font-size: var(--fs-body);
		}
		.tagline {
			overflow: hidden;
			white-space: nowrap;
			text-overflow: ellipsis;
		}
		.inside,
		.card-shelf {
			display: none;
		}
		.chev {
			display: block;
			margin-inline-start: auto;
			color: var(--color-muted);
		}
		.band {
			margin-top: 2rem;
		}
		.band-head {
			margin-bottom: 0.25rem;
		}
		.closing {
			grid-template-columns: minmax(0, 1fr);
		}
		.closing-photo {
			max-height: 14rem;
		}
		.closing-words {
			padding: 1.5rem;
		}
	}
</style>
