<script lang="ts">
	import { pagedSnapshot } from '#lib/paging.svelte.ts';
	import type { BookSummary } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { itemList, hreflangAll } from '#lib/seo.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import BooksShelf from '#lib/components/BooksShelf.svelte';
	import AzIndex from '#lib/components/AzIndex.svelte';
	import Seo from '#lib/components/Seo.svelte';
	import { shelfSplit } from '#lib/bible.ts';
	import { getLang } from '#lib/lang.svelte.ts';

	const t = i18n.t;

	let { data } = $props();
	const books = $derived<BookSummary[]>(data.books ?? []);

	// schema.org ItemList of the shelf — an ordered roster of the library so a
	// crawler sees the works, not an opaque grid. Built from the full set — the
	// classics the shelf lists, so not the Bible's books, which the shelf stands
	// one pinned row for (BooksShelf; the /bible/ hub lists them).
	const listed = $derived(shelfSplit(books, getLang()).classics);
	const booksLd = $derived(
		itemList(
			t('nav.books'),
			listed.map((b) => ({ name: b.title, url: localizeHref(`/books/${b.slug}`) }))
		)
	);

	// Self-referential canonical + hreflang: each localized copy of this
	// prerendered page points at ITSELF, not the English URL (which would
	// deindex the translations). Mirrors authors/[slug].
	const canonical = `${SITE_URL}${localizeHref('/books')}`;
	// Gated on ADVERTISED_LOCALES, not Paraglide's full `locales`: a locale that
	// is wired in the UI but has an empty catalog must not be advertised to
	// crawlers (see advertised-locales.ts). This page was claiming alternates
	// for draft locales while sitemap.xml, the detail pages and the footer all
	// correctly omitted them — two contradictory claims, with the wrong one on
	// the site's most-crawled pages.
	const hreflang = hreflangAll('/books');

	// Every book as a plain link, the Bible's too, so the hub reaches the whole
	// library and not only the shelf's first page (AzIndex), and its count is
	// the page's own.
	const azItems = $derived(
		books.map((b) => ({
			href: localizeHref(`/books/${b.slug}`),
			title: b.title,
			byline: b.author.name
		}))
	);

	let shelf = $state<BooksShelf>();
	export const snapshot = pagedSnapshot(() => shelf?.pages);
</script>

<Seo
	title={`${t('books.metaTitle')} — Ochorus`}
	description={t('books.metaDescription')}
	{canonical}
	{hreflang}
	ogImage={`${SITE_URL}/og/books.png`}
	structuredData={listed.length ? [booksLd] : []}
/>

<BooksShelf bind:this={shelf} books={data.books} series={data.series} loadError={data.loadError} />

<div class="page-col px-5">
	<AzIndex items={azItems} label={t('books.azIndex')} lang={getLang()} />
</div>
