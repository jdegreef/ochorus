<script lang="ts">
	import type { QuoteTopicPage } from '#lib/library-public.ts';
	import { onPhrase, citeLine, authorTopicHref } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { hueForBirthYear } from '#lib/eras.ts';
	import { jsonLd, breadcrumbLd, hreflangFor, absUrl } from '#lib/seo.ts';
	import { LANDSCAPE_HEIGHT, LANDSCAPE_WIDTH } from '#lib/coverArt.ts';
	import { quoteCardUrl } from '#lib/quoteShareCard.ts';
	import Seo from '#lib/components/Seo.svelte';
	import Breadcrumb from '#lib/components/Breadcrumb.svelte';
	import QuoteCard from '#lib/components/QuoteCard.svelte';
	import ScriptureEpigraph from '#lib/components/ScriptureEpigraph.svelte';
	import PhoneShowMore from '#lib/components/PhoneShowMore.svelte';
	import { phonePager } from '#lib/phonePager.svelte.ts';
	import { pagedSnapshot } from '#lib/paging.svelte.ts';
	import AccountCta from '#lib/components/AccountCta.svelte';
	import { i18n } from '#lib/i18n.svelte.ts';

	const t = i18n.t;

	// English-only, like the author quote pages: the quotations are lifted from
	// the English works and every citation names an English chapter.
	let { data } = $props();
	const page = $derived<QuoteTopicPage>(data.page);
	const topic = $derived(page.topic);
	const phrase = $derived(onPhrase(topic.title));
	const total = $derived(page.authors.reduce((n, g) => n + g.count, 0));

	// Twenty quotations at a time on a phone, where the longest themes ran to
	// thirty screens. `starts` is where each writer's quotations begin.
	const flat = $derived(page.authors.flatMap((g) => g.quotes));
	const starts = $derived(
		page.authors.map((_, i) => page.authors.slice(0, i).reduce((n, g) => n + g.quotes.length, 0))
	);
	const phone = phonePager(
		() => flat,
		() => topic.slug,
		{ at: (id) => starts[page.authors.findIndex((g) => `a-${g.author.slug}` === id)] }
	);
	export const snapshot = pagedSnapshot(() => phone.pages);

	const path = $derived(`/quotes/topics/${topic.slug}/`);
	const canonical = $derived(`${SITE_URL}${path}`);
	const hreflang = $derived(hreflangFor(path, ['en']));

	const title = $derived(`Quotes on ${phrase} — Ochorus`);
	const description = $derived(
		topic.blurb ||
			`${total} quotations on ${phrase} from the classic Christian writers, each traced to its source.`
	);

	const crumbs = $derived([
		{ name: t('common.home'), href: '/' },
		{ name: t('nav.quotes'), href: '/quotes/' },
		{ name: t('quotes.byTopicCrumb'), href: '/quotes/topics/' },
		{ name: topic.title, href: path }
	]);
	const crumbsLd = $derived(breadcrumbLd(crumbs));

	// An ItemList of Quotations across every author, in the order the page shows
	// them. `about` names the theme; each quote keeps its own author as creator.
	const listLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'CollectionPage',
			name: `Quotes on ${phrase}`,
			description,
			url: canonical,
			mainEntity: {
				'@type': 'ItemList',
				numberOfItems: total,
				itemListElement: page.authors
					.flatMap((g) =>
						g.quotes.map((q) => ({
							text: q.text,
							author: g.author.name,
							authorSlug: g.author.slug
						}))
					)
					.map((q, i) => ({
						'@type': 'ListItem',
						position: i + 1,
						item: {
							'@type': 'Quotation',
							text: q.text,
							creator: {
								'@type': 'Person',
								name: q.author,
								'@id': `${SITE_URL}/authors/${q.authorSlug}/`
							}
						}
					}))
			}
		})
	);
</script>

<!-- The topic's own card — its verse, its writers, one featured quote — drawn
     into the build by scripts/build-quote-cards.mjs. -->
<Seo
	{title}
	{description}
	{canonical}
	{hreflang}
	ogImage={absUrl(quoteCardUrl({ topic: page.topic.slug }))}
	ogImageWidth={LANDSCAPE_WIDTH}
	ogImageHeight={LANDSCAPE_HEIGHT}
	ogImageAlt="Quotes on {page.topic.title}"
	structuredData={[crumbsLd, listLd]}
/>

<div class="page-col px-5 py-10">
	<Breadcrumb items={crumbs} />

	<header class="mb-6">
		<h1 class="text-h1">{t('quotes.topicH1').replace('%phrase%', phrase)}</h1>
		{#if topic.blurb}
			<p class="mt-2 max-w-2xl text-body text-muted">{topic.blurb}</p>
		{/if}
		<ScriptureEpigraph text={topic.scripture_text} reference={topic.scripture_ref} />
		<p class="mt-3 text-small text-muted">
			{(i18n.tn(total, 'quotes.topicCountOne', 'quotes.topicCountMany'))
				.replace('%count%', String(total))
				.replace('%writers%', String(page.authors.length))}
		</p>
	</header>

	<!-- Jump row when there are several writers — the one structure a reader can
	     predict, the same pattern as the author page. -->
	{#if page.authors.length > 1}
		<nav class="jump" aria-label={t('quotes.jumpToWriter')}>
			{#each page.authors as g (g.author.slug)}
				<a href={`#a-${g.author.slug}`} style={`--hue: ${hueForBirthYear(g.author.birth_year)}`}
					>{g.author.name}</a
				>
			{/each}
		</nav>
	{/if}

	{#each page.authors as g, gi (g.author.slug)}
		<section class="group" class:phone-later={phone.later(starts[gi])} id={`a-${g.author.slug}`} style={`--hue: ${hueForBirthYear(g.author.birth_year)}`}>
			<h2 class="who">
				<!-- Link to the author's own theme page only when it was built (see
				     has_page); otherwise the name is plain, and their quotes still
				     sit right here. -->
				{#if g.has_page}
					<a href={authorTopicHref(g.author.slug, topic.slug)}>{g.author.name}</a>
				{:else}
					{g.author.name}
				{/if}
				<span class="count text-small font-normal">{g.count}</span>
			</h2>
			<ol class="quotes">
				{#each g.quotes as q, i (q.slug)}
					<QuoteCard quote={q} authorName={g.author.name} cite={citeLine(q)} later={phone.later(starts[gi] + i)} />
				{/each}
			</ol>
		</section>
	{/each}

	<PhoneShowMore pager={phone.pages} />

	<!-- The book-and-sermon shelves on the same theme (#lib/topicQuotes): from
	     the lines back to the works they come from. -->
	{#if data.shelves?.length}
		<section class="mb-10" aria-labelledby="quote-shelves">
			<h2 id="quote-shelves" class="section-heading">{t('quotes.topicShelves')}</h2>
			<ul class="flex flex-wrap gap-2">
				{#each data.shelves as tp (tp.slug)}
					<li><a class="tag" href={`/topics/${tp.slug}/`}>{tp.title}</a></li>
				{/each}
			</ul>
		</section>
	{/if}

	<AccountCta source="quote" />
</div>

<style>
	/* Every use of --hue goes through color-mix(), never as body text, so
	   contrast holds in both themes (STYLE_GUIDE §5). Mirrors the author page. */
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
	.who {
		display: flex;
		align-items: baseline;
		gap: 0.6rem;
		margin: 0 0 0.9rem;
		padding-inline-start: 0.7rem;
		border-inline-start: 3px solid color-mix(in srgb, var(--hue) 55%, var(--color-border));
		font-size: var(--fs-h3);
		font-weight: 600;
	}
	.who a {
		color: inherit;
		text-decoration: none;
	}
	.who a:hover {
		text-decoration: underline;
	}

	.quotes {
		list-style: none;
		margin: 0;
		padding: 0;
		display: grid;
		gap: 0.75rem;
	}
</style>
