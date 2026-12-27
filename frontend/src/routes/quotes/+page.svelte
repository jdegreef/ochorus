<script lang="ts">
	import { assetUrl } from '#lib/assetUrl.ts';
	import Arrow from '#lib/components/Arrow.svelte';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import type { QuoteAuthorSummary, QuoteTopicSummary, SavedQuote } from '#lib/library-public.ts';
	import { quoteTopicHref } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { hueForBirthYear } from '#lib/eras.ts';
	import { initials, portraitPosition } from '#lib/portraits.ts';
	import { jsonLd, breadcrumbLd, hreflangFor, absUrl } from '#lib/seo.ts';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import Seo from '#lib/components/Seo.svelte';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import AccountCta from '#lib/components/AccountCta.svelte';
	import QuoteText from '#lib/components/QuoteText.svelte';
	import TopicPill from '#lib/components/TopicPill.svelte';
	import FeaturedQuote from '#lib/components/FeaturedQuote.svelte';
	import WhoseWords from '#lib/components/WhoseWords.svelte';
	import { chapterSuffix } from '#lib/quoteSource.ts';
	import { quoteHref } from '#lib/library-public.ts';
	import { i18n } from '#lib/i18n.svelte.ts';

	// English literals, as on the author pages and /scripture: this index is not
	// localized because what it lists is not.
	let { data } = $props();
	const authors = $derived<QuoteAuthorSummary[]>(data.authors);
	const featured = $derived<SavedQuote[]>(data.featured);
	const loadError = $derived<boolean>(data.loadError);
	// The first ten themes, in the API's curated order: all twenty stack eight
	// rows deep on a phone, pushing the writers off the first screen. The rest
	// sit one tap away behind "Browse quotes by topic".
	const TOPIC_CHIPS = 10;
	const topics = $derived<QuoteTopicSummary[]>(data.topics.slice(0, TOPIC_CHIPS));
	const t = i18n.t;

	const path = '/quotes/';
	const canonical = `${SITE_URL}${path}`;
	const hreflang = hreflangFor(path, ['en']);
	const total = $derived(authors.reduce((n, a) => n + a.count, 0));

	const title = 'Christian quotes, with their sources — Ochorus';
	const description =
		'Quotations from the classic Christian writers — Spurgeon, Andrew Murray, ' +
		'Thomas à Kempis, Augustine, John Wesley, Jonathan Edwards, E. M. Bounds — each ' +
		'one traced to the book, chapter and paragraph it comes from, and linked to the ' +
		'full text, free to read.';

	const crumbs = $derived([
		{ name: t('common.home'), href: '/' },
		{ name: t('nav.quotes'), href: path }
	]);
	const crumbsLd = $derived(breadcrumbLd(crumbs));
	// A CollectionPage listing each author page, so the set is one entity to a
	// crawler rather than four unrelated URLs.
	const listLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'CollectionPage',
			name: 'Christian quotes, with their sources',
			description,
			url: canonical,
			hasPart: authors.map((a) => ({
				'@type': 'CreativeWork',
				name: `Quotations from ${a.name}`,
				url: `${SITE_URL}/quotes/${a.slug}/`
			}))
		})
	);
</script>

<Seo
	{title}
	{description}
	{canonical}
	{hreflang}
	ogImage={absUrl('/og/quotes.png')}
	structuredData={[crumbsLd, listLd]}
/>

<div class="page-col px-5 py-10">
	<!-- No visible breadcrumb: a top-level hub's only trail is Home > <this>
	     — Home is already the logo, <this> restates the H1 below, so it
	     carries nothing. The BreadcrumbList JSON-LD stays in the head; the
	     page's position is true even when we don't draw it. -->
	<PageHeader
		title={t('nav.quotes')}
		tagline={t('quotes.tagline').replace('%count%', String(total))}
	/>

	<!-- One quotation first, fully cited: the thing the page promises. -->
	<FeaturedQuote pool={featured} start={data.featuredAt} />

	<!-- The other way in: by theme rather than by writer. A failed topics
	     fetch drops the chips and keeps the link. -->
	<nav class="mb-6" aria-label={t('quotes.byTopic')}>
		{#if topics.length}
			<ul class="mb-3 flex flex-wrap gap-2">
				{#each topics as tp (tp.slug)}
					<li>
						<TopicPill href={quoteTopicHref(tp.slug)} title={tp.title} count={tp.count} />
					</li>
				{/each}
			</ul>
		{/if}
		<span class="flex flex-wrap gap-x-5 gap-y-1">
			<a class="browse" href="/quotes/topics/">{t('quotes.browseByTopic')}</a>
			<!-- The daily game plays with these same quotations. -->
			<a class="browse" href="/quotes/game/">{t('game.cta')} <Arrow /></a>
		</span>
	</nav>

	<!-- The wall of lines: a few themes, each as its shortest lines, one per
	     writer — what the topic pages hold, shown rather than counted. -->
	{#if data.wall.length}
		<section class="mb-10" aria-labelledby="wall-heading">
			<h2 id="wall-heading" class="section-label">{t('quotes.byTopic')}</h2>
			<div class="wall">
				{#each data.wall as w (w.slug)}
					<div class="wall-topic">
						<h3 class="font-display text-h3 font-semibold">
							<a href={quoteTopicHref(w.slug)} class="text-text hover:text-accent">{w.title}</a>
						</h3>
						<ul class="mt-2 flex flex-col gap-3">
							{#each w.lines as l (l.quote.slug)}
								<li>
									<a href={quoteHref(l.quote)} class="wall-line">“<QuoteText text={l.quote.text} />”</a>
									<span class="block text-eyebrow text-muted">— {l.author}</span>
								</li>
							{/each}
						</ul>
					</div>
				{/each}
			</div>
		</section>
	{/if}

	<!-- Today's "Whose words?", playable here: the game was a text link under
	     the chips, and a game nobody finds is not played. It fills in after
	     mount (the reader's local day), so the prerendered page is unchanged. -->
	<section class="game mb-10" aria-labelledby="game-heading">
		<div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
			<h2 id="game-heading" class="font-display text-h2 font-semibold">{t('game.title')}</h2>
			<a class="text-small font-semibold" href="/quotes/game/">{t('game.open')} <Arrow /></a>
		</div>
		<p class="mb-4 mt-1 max-w-prose text-small text-muted">{t('game.tagline')}</p>
		<WhoseWords />
	</section>

	<!-- A card per author. The accent bar wears the author's era hue, the same
	     colour their row carries on the Biographies shelf and their quote page's
	     groups — one consistent visual key for "when". -->
	{#if loadError}
		<EmptyState message={t('common.loadError')} onRetry />
	{:else if authors.length === 0}
		<EmptyState message={t('quotes.emptyIndex')} />
	{:else}
	<ul class="grid gap-3 sm:grid-cols-2">
		{#each authors as a (a.slug)}
			<li>
				<a
					href={`/quotes/${a.slug}/`}
					class="card-tint flex h-full items-center gap-4 rounded-card border border-border bg-surface p-4"
					style={`--hue: ${hueForBirthYear(a.birth_year)}`}
				>
					<span class="era-bar" aria-hidden="true"></span>
					{#if a.photo_url}
						{@const src = assetUrl(a.photo_url)}
						<img
							{src}
							use:hydrateSrc={{ src }}
							alt=""
							loading="lazy"
							width="96"
							height="96"
							class="h-14 w-14 shrink-0 rounded-full border border-border object-cover grayscale sm:h-16 sm:w-16"
							style="object-position: {portraitPosition(a.slug)}"
						/>
					{:else}
						<span
							class="font-display text-h3 flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-accent-soft font-semibold text-accent sm:h-16 sm:w-16"
						>
							{initials(a.name)}
						</span>
					{/if}
					<span class="min-w-0 flex-1">
						<span class="block text-h3 text-text">{a.name}</span>
						<span class="text-small text-muted">
							{(i18n.tn(a.count, 'quotes.countOne', 'quotes.countMany')).replace(
								'%count%',
								String(a.count)
							)}{#if a.work_count > 0}{' · '}{(i18n.tn(a.work_count, 'quotes.worksOne', 'quotes.worksMany')).replace(
									'%count%',
									String(a.work_count)
								)}{/if}
						</span>
						{#if a.teaser}
							<!-- A representative line — the author's shortest quote — turns
							     the directory into something to browse. It is the quotation
							     text itself (English, as on the author pages), so it is
							     printed as content, not a localized string; QuoteText repairs
							     the dashes and small caps the extraction flattened. Clamped to
							     two lines; the card's h-full keeps a row's two cards level. -->
							<span class="font-display text-small mt-1.5 line-clamp-2 italic text-muted"
								>“<QuoteText text={a.teaser} />”</span
							>
							{#if a.teaser_source}
								<!-- The teaser's citation — the promise the tagline makes. -->
								<span class="mt-0.5 block text-eyebrow text-muted"
									>— <cite class="italic">{a.teaser_source.work}</cite>{chapterSuffix(
										a.teaser_source.order
									)}</span
								>
							{/if}
						{/if}
					</span>
					<span class="text-muted"><Arrow /></span>
				</a>
			</li>
		{/each}
	</ul>
	{/if}

	<AccountCta source="quote" />
</div>

<style>
	.game {
		padding: 1.25rem 1.5rem;
		border: 1px solid var(--color-border);
		border-block-start: 3px solid var(--color-gold);
		border-radius: var(--radius-card);
		background: var(--color-surface);
	}
	/* --hue is the era's hex (eras.ts); every use goes through color-mix, never
	   raw, the same rule the author quote page states. */
	.browse {
		color: var(--color-accent);
		text-decoration: none;
		font-size: var(--fs-small);
	}
	.browse:hover {
		text-decoration: underline;
	}
	.wall {
		display: grid;
		gap: 1.5rem 2rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 17rem), 1fr));
	}
	.wall-topic {
		border-block-start: 2px solid var(--color-gold);
		padding-block-start: 0.75rem;
	}
	.wall-line {
		font-family: var(--font-display);
		font-style: italic;
		line-height: 1.45;
		color: var(--color-text);
		text-decoration: none;
	}
	.wall-line:hover {
		color: var(--color-accent);
	}
	.era-bar {
		width: 0.375rem;
		align-self: stretch;
		min-height: 2.5rem;
		border-radius: var(--radius-pill);
		background: color-mix(in srgb, var(--hue) 60%, var(--color-surface));
	}
	/* Era-hue member of the row-tint recipe: the shared
	   .card-tint carries the motion; the hover border and ground are the era's
	   own hue rather than the neutral accent/surface-2. Scoped to .card-tint (not
	   a bare `a:hover`) so it can't reach the "Browse by topic" link, and so the
	   scoped rule outspecifies the global .card-tint:hover it overrides. */
	.card-tint:hover {
		border-color: color-mix(in srgb, var(--hue) 45%, var(--color-border));
		background: color-mix(in srgb, var(--hue) 4%, var(--color-surface));
	}
</style>
