<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import { fullLifeDiscriminates, type AuthorBio, type BookSummary } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { absUrl, jsonLd, breadcrumbLd, hreflangAll, hreflangExact, truncateMeta } from '#lib/seo.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { eraOf, eraById } from '#lib/eras.ts';
	import { bookEraPath, eraBooks, hasPage } from '#lib/bookHubs.ts';
	import AuthorBioCard from '#lib/components/AuthorBioCard.svelte';
	import Breadcrumb from '#lib/components/Breadcrumb.svelte';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import Seo from '#lib/components/Seo.svelte';

	const t = i18n.t;

	let { data } = $props();
	const era = $derived(eraById(data.eraId)!);
	const authors = $derived<AuthorBio[]>(data.authors);
	const loadError = $derived<boolean>(data.loadError);
	const books = $derived<BookSummary[]>(data.books ?? []);
	const booksPage = $derived(hasPage(eraBooks(era.id, books)) ? bookEraPath(era.id) : null);

	// Group the library's books by author slug for the per-writer cover strips.
	const booksByAuthor = $derived.by(() => {
		const m = new Map<string, BookSummary[]>();
		for (const b of books) {
			const arr = m.get(b.author.slug);
			if (arr) arr.push(b);
			else m.set(b.author.slug, [b]);
		}
		return m;
	});

	// Only show the "Full life" badge when it still discriminates — judged over the
	// whole locale roster (not this era slice), matching the biographies index.
	const showFullLife = $derived(fullLifeDiscriminates(authors));

	// Writers in this era, earliest-born first (undated sink to the end) — the
	// same order the index uses inside an era group.
	const inEra = $derived(
		authors
			.filter((a) => eraOf(a.birth_year) === era.id)
			.sort(
				(a, b) => (a.birth_year ?? 9999) - (b.birth_year ?? 9999) || a.name.localeCompare(b.name)
			)
	);

	const path = $derived(`/biographies/era/${era.id}`);
	const canonical = $derived(`${SITE_URL}${localizeHref(path)}`);
	const eraName = $derived(t(era.k));
	// Alternates only where the era has writers — the same locales the sitemap
	// lists it in; every locale only when the API couldn't say.
	const hreflang = $derived(
		data.eraLocales ? hreflangExact(path, data.eraLocales) : hreflangAll(path)
	);
	const pageTitle = $derived(`${eraName} · ${t('bios.eyebrow')} — Ochorus`);
	// Each era page names its own writers, so seven pages per locale no longer
	// share one meta description (the generic Biographies line, kept as the tail).
	const description = $derived.by(() => {
		const names = inEra.slice(0, 5).map((a) => a.name).join(', ');
		const head = `${eraName}${era.range ? ` (${era.range})` : ''}`;
		return truncateMeta(`${head}${names ? `: ${names}.` : '.'} ${t('bios.metaDescription')}`);
	});

	const crumbs = $derived([
		{ name: t('common.home'), href: '/' },
		{ name: t('bios.eyebrow'), href: '/biographies' },
		{ name: eraName, href: path }
	]);
	const crumbsLd = $derived(breadcrumbLd(crumbs));

	// CollectionPage whose mainEntity is the era's roster of Person entities —
	// the same shape as the biographies index, scoped to this era.
	const peopleLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'CollectionPage',
			name: pageTitle,
			url: absUrl(localizeHref(path)),
			description,
			mainEntity: {
				'@type': 'ItemList',
				name: eraName,
				numberOfItems: inEra.length,
				itemListElement: inEra.map((a, i) => ({
					'@type': 'ListItem',
					position: i + 1,
					item: {
						'@type': 'Person',
						name: a.name,
						url: absUrl(localizeHref(`/authors/${a.slug}`)),
						image: a.photo_url ? absUrl(a.photo_url) : undefined,
						description: a.bio || undefined,
						birthDate: a.birth_year ? String(a.birth_year) : undefined,
						deathDate: a.death_year ? String(a.death_year) : undefined
					}
				}))
			}
		})
	);
</script>

<Seo
	title={pageTitle}
	{description}
	{canonical}
	{hreflang}
	ogImage="{SITE_URL}/og/biographies.png"
	structuredData={[peopleLd, crumbsLd]}
/>

<!-- An era with no writers on this locale's shelf (or a failed load) is an empty state: served,
     never indexed, and left out of the sitemap by the same test. -->
<svelte:head>
	{#if loadError || inEra.length === 0}<meta name="robots" content="noindex" />{/if}
</svelte:head>

<div class="page-col px-5 py-10">
	<Breadcrumb items={crumbs} />
	<header class="mb-8">
		<p class="eyebrow mb-2 text-accent">{t('bios.eyebrow')}</p>
		<h1 class="text-h1 mb-2 flex flex-wrap items-baseline gap-x-3">
			{eraName}
			{#if era.range}<span class="text-h3 font-normal text-muted">{era.range}</span>{/if}
		</h1>
		<p class="max-w-2xl text-body text-muted">{t('bios.tagline')}</p>
		<!-- The era's books, on their own page once there are enough. -->
		{#if booksPage}
			<p class="mt-4">
				<a href={localizeHref(booksPage)} class="text-small font-semibold text-accent hover:underline"
					>{t('books.hubTheirBooks')} <Arrow /></a
				>
			</p>
		{/if}
	</header>

	{#if loadError}
		<EmptyState message={t('common.loadError')} onRetry />
	{:else if inEra.length === 0}
		<EmptyState art="search" message={t('bios.noResults')} />
	{:else}
		<div class="grid items-start gap-5 md:grid-cols-2">
			{#each inEra as author (author.slug)}
				<AuthorBioCard {author} {showFullLife} shelf={booksByAuthor.get(author.slug) ?? []} />
			{/each}
		</div>
	{/if}

	<div class="mt-12 border-t border-border pt-6">
		<a
			href={localizeHref('/biographies')}
			class="text-small font-semibold text-accent hover:underline"><Arrow back /> {t('bios.eyebrow')}</a
		>
	</div>
</div>
