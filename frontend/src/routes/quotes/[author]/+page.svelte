<script lang="ts">
	import { assetUrl } from '#lib/assetUrl.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import type { QuotePage } from '#lib/library-public.ts';
	import { groupQuotes, onPhrase, authorTopicHref, citeChapter, quoteCollectionLd } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { hueForBirthYear } from '#lib/eras.ts';
	import { jsonLd, breadcrumbLd, hreflangFor, absUrl } from '#lib/seo.ts';
	import { LANDSCAPE_HEIGHT, LANDSCAPE_WIDTH } from '#lib/coverArt.ts';
	import { quoteCardUrl } from '#lib/quoteShareCard.ts';
	import Seo from '#lib/components/Seo.svelte';
	import Breadcrumb from '#lib/components/Breadcrumb.svelte';
	import QuoteCard from '#lib/components/QuoteCard.svelte';
	import ShareButton from '#lib/components/ShareButton.svelte';
	import PhoneShowMore from '#lib/components/PhoneShowMore.svelte';
	import { phonePager } from '#lib/phonePager.svelte.ts';
	import { pagedSnapshot } from '#lib/paging.svelte.ts';
	import AccountCta from '#lib/components/AccountCta.svelte';
	import { initials, portraitPosition } from '#lib/portraits.ts';
	import { i18n } from '#lib/i18n.svelte.ts';

	const t = i18n.t;

	// English-only, and written in English literals for the same reason the
	// scripture pages are: these quotations are lifted from the English works and
	// every citation names an English chapter, so there is no translated version
	// to serve.
	let { data } = $props();
	const page = $derived<QuotePage>(data.page);

	// Grouped by work, which is what earns the colour: the house rule is that a
	// list's hue tracks whatever it is grouped by (STYLE_GUIDE §5), so the
	// ungrouped list this replaced had no claim to one. The API sends the
	// quotations in reading order, so grouping is a scan, not a sort.
	const eraHue = $derived(hueForBirthYear(page.author.birth_year));
	const groups = $derived(groupQuotes(page, eraHue));

	// Twenty quotations at a time on a phone (#lib/phonePager). `starts` is where
	// each work's quotations begin.
	const starts = $derived(
		groups.map((_, i) => groups.slice(0, i).reduce((n, g) => n + g.quotes.length, 0))
	);
	const phone = phonePager(
		() => page.quotes,
		() => page.author.slug,
		{ at: (id) => starts[groups.findIndex((g) => g.id === id)] }
	);
	export const snapshot = pagedSnapshot(() => phone.pages);

	const path = $derived(`/quotes/${page.author.slug}/`);
	const canonical = $derived(`${SITE_URL}${path}`);
	const hreflang = $derived(hreflangFor(path, ['en']));

	const title = $derived(`${page.author.name} — quotes, with sources — Ochorus`);
	const description = $derived(
		`${page.quotes.length} quotations from ${page.author.name}, each one traced to the ` +
			'book, chapter and paragraph it comes from — and linked to the full text, free to read.'
	);

	// Home › Quotes › Author: the page is a child of the quotes index, not of the
	// author's bio. This also gives the index an inbound link from every author
	// page, which is what makes /quotes a hub rather than a dead end.
	const crumbs = $derived([
		{ name: t('common.home'), href: '/' },
		{ name: t('nav.quotes'), href: '/quotes/' },
		{ name: page.author.name, href: path }
	]);
	const crumbsLd = $derived(breadcrumbLd(crumbs));

	// Share card: one of the author's quotes, signed and sourced, beside the
	// book it comes from — drawn into the build by scripts/build-quote-cards.mjs.
	const ogImage = $derived(absUrl(quoteCardUrl({ author: page.author.slug })));

	// A CollectionPage → ItemList of Quotations, shared with the author-theme
	// page. The `creator` @id matches the /authors Person node, fusing the quotes
	// with the life into one entity (see quoteCollectionLd).
	const quotesLd = $derived(
		jsonLd(
			quoteCollectionLd({
				name: `Quotations from ${page.author.name}`,
				description,
				url: canonical,
				authorSlug: page.author.slug,
				authorName: page.author.name,
				quotes: page.quotes
			})
		)
	);
</script>

<Seo
	{title}
	{description}
	{canonical}
	{hreflang}
	{ogImage}
	ogImageWidth={LANDSCAPE_WIDTH}
	ogImageHeight={LANDSCAPE_HEIGHT}
	ogImageAlt="Quotes from {page.author.name}"
	structuredData={[crumbsLd, quotesLd]} />

<!-- max-w-2xl is 42rem — the measure STYLE_GUIDE §2 calls normal, and the
     reason is on this page: at 48rem a quotation ran about 95 characters to
     the line, well past the 45-75 an eye tracks comfortably. Narrowing it and
     setting the quotation a step larger (below) lands at roughly 67. -->
<div class="page-col px-5 py-10">
	<Breadcrumb items={crumbs} />

	<header class="mb-6">
		<div class="mb-1 flex items-center gap-4">
			{#if page.author.photo_url}
				{@const src = assetUrl(page.author.photo_url)}
				<img
					{src}
					use:hydrateSrc={{ src }}
					alt="Portrait of {page.author.name}"
					loading="lazy"
					width="112"
					height="112"
					class="h-20 w-20 shrink-0 rounded-full border border-border object-cover grayscale sm:h-24 sm:w-24"
					style="object-position: {portraitPosition(page.author.slug)}"
				/>
			{:else}
				<span
					class="font-display text-h2 flex h-20 w-20 shrink-0 items-center justify-center rounded-full bg-accent-soft font-semibold text-accent sm:h-24 sm:w-24"
				>
					{initials(page.author.name)}
				</span>
			{/if}
			<h1 class="text-h1">{t('quotes.authorH1').replace('%name%', page.author.name)}</h1>
		</div>
		<p class="mt-2 max-w-2xl text-small text-muted">
			{(i18n.tn(page.quotes.length, 'quotes.authorIntroOne', 'quotes.authorIntroMany')).replace(
				'%count%',
				String(page.quotes.length)
			)}
		</p>
		<!-- The page is titled after a person but, until now, never linked to them:
		     the byline sends a reader from the quotations to the life, books and
		     sermons behind them. Every quote author is sourced from a book or sermon,
		     so an /authors page always exists to receive it. -->
		<div class="mt-3 flex flex-wrap items-center gap-3 text-small">
			<a class="byline" href={`/authors/${page.author.slug}/`}
				>{t('quotes.readBio').replace('%name%', page.author.name)}</a
			>
			<!-- Share this collection — the same control the other leaf pages carry,
			     so a reader can forward a writer's quotations the way they share a
			     book or a sermon. -->
			<ShareButton url={canonical} title="{page.author.name} — quotes" showLabel />
		</div>
	</header>

	<!-- By theme: the author's deepest subjects, each its own page ("… on
	     Prayer"). Only themes with enough of their quotations to stand on their
	     own appear, so a chip never leads to a thin page. -->
	{#if page.topics.length > 0}
		<nav class="chips" aria-label={t('quotes.byTopic')}>
			{#each page.topics as topic (topic.slug)}
				<a href={authorTopicHref(page.author.slug, topic.slug)}>
					{t('quotes.onPhrase').replace('%phrase%', onPhrase(topic.title))}
					<span class="n">{topic.count}</span>
				</a>
			{/each}
		</nav>
	{/if}

	<!-- Jump row: sixty cards is a long scroll, and the works are the one
	     structure a reader can predict. Same pattern as /scripture. -->
	{#if groups.length > 1}
		<nav class="jump" aria-label={t('quotes.jumpToWork')}>
			{#each groups as g (g.id)}
				<a href={`#${g.id}`} style={`--hue: ${g.hue}`}>{g.work}</a>
			{/each}
		</nav>
	{/if}

	{#each groups as g, gi (g.id)}
		<section class="group" class:phone-later={phone.later(starts[gi])} id={g.id} style={`--hue: ${g.hue}`}>
			<h2 class="work">
				{#if g.slug}
					<a href={`/books/${g.slug}/`}>{g.work}</a>
				{:else}
					{g.work}
				{/if}
				<span class="count text-small font-normal">{g.quotes.length}</span>
			</h2>

			<ol class="quotes">
				{#each g.quotes as q, i (q.slug)}
					<QuoteCard quote={q} authorName={page.author.name} cite={citeChapter(q)} later={phone.later(starts[gi] + i)} />
				{/each}
			</ol>
		</section>
	{/each}

	<PhoneShowMore pager={phone.pages} />

	<AccountCta source="quote" />
</div>

<style>
	/* Every use of --hue goes through color-mix(), never as body text, so
	   contrast holds in both themes (STYLE_GUIDE §5). */
	.jump {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem;
		margin-bottom: 2rem;
	}
	.jump a {
		padding: 0.25rem 0.7rem;
		border-radius: var(--radius-pill);
		border: 1px solid color-mix(in srgb, var(--hue) 30%, var(--color-border));
		background: color-mix(in srgb, var(--hue) 8%, var(--color-surface));
		font-size: var(--fs-small);
		color: var(--color-text);
		text-decoration: none;
	}
	.jump a:hover {
		background: color-mix(in srgb, var(--hue) 16%, var(--color-surface));
	}

	.group {
		margin-bottom: 2.5rem;
		scroll-margin-top: 5rem;
	}
	.work {
		display: flex;
		align-items: baseline;
		gap: 0.6rem;
		margin: 0 0 0.9rem;
		padding-inline-start: 0.7rem;
		border-inline-start: 3px solid color-mix(in srgb, var(--hue) 55%, var(--color-border));
		font-size: var(--fs-h3);
		font-weight: 600;
	}
	.work a {
		color: inherit;
		text-decoration: none;
	}
	.work a:hover {
		text-decoration: underline;
	}


	.quotes {
		list-style: none;
		margin: 0;
		padding: 0;
		display: grid;
		gap: 0.75rem;
	}

	/* Byline link to the author's page. Accent colour; underline on hover is
	   inherited from the global `a` rule (app.css §links). */
	.byline {
		color: var(--color-accent);
		font-weight: 500;
	}

	/* Theme chips: the author's deepest subjects, sitting under the intro. Quiet
	   pills in the accent, not the era hue — they are navigation, not a group. */
	.chips {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem;
		margin-bottom: 2rem;
	}
	.chips a {
		display: inline-flex;
		align-items: baseline;
		gap: 0.4rem;
		padding: 0.25rem 0.7rem;
		border-radius: var(--radius-pill);
		border: 1px solid color-mix(in srgb, var(--color-accent) 25%, var(--color-border));
		background: color-mix(in srgb, var(--color-accent) 6%, var(--color-surface));
		font-size: var(--fs-small);
		color: var(--color-text);
		text-decoration: none;
	}
	.chips a:hover {
		background: color-mix(in srgb, var(--color-accent) 14%, var(--color-surface));
	}
	.chips .n {
		font-size: var(--fs-small);
		color: var(--color-muted);
	}
</style>
