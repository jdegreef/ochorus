<script lang="ts">
	import { bibleTextPath, bookChapterPath } from '#lib/reading-schema.ts';
	import Arrow from '#lib/components/Arrow.svelte';
	import { scriptureBookHref, type ScripturePage } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { jsonLd, breadcrumbLd, hreflangFor } from '#lib/seo.ts';
	import Seo from '#lib/components/Seo.svelte';
	import Breadcrumb from '#lib/components/Breadcrumb.svelte';
	import CitingPassages from '#lib/components/CitingPassages.svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { citedAuthors, scriptureHead } from '#lib/scriptureIndex.ts';
	import { LANDSCAPE_HEIGHT, LANDSCAPE_WIDTH } from '#lib/coverArt.ts';
	import { verseCardUrl } from '#lib/verseCard.ts';

	const t = i18n.t;

	// English-only passage DATA; the chrome around it goes through the catalogues
	// (F3), as on the chapter page beside this one.
	let { data } = $props();
	const page = $derived<ScripturePage>(data.page);
	// The verse's chapter in the library's Bible, to read it in its place.
	const textPath = $derived(bibleTextPath(page.book.order, page.chapter));

	const chapterPath = $derived(`/scripture/${page.book.slug}/${page.chapter}/`);
	const path = $derived(`${chapterPath}${page.verse}/`);
	const canonical = $derived(`${SITE_URL}${path}`);
	const hreflang = $derived(hreflangFor(path, ['en']));

	// Named for who it quotes — the words a search for "John 15 Andrew Murray"
	// matches — from the passages the page already lists.
	const head = $derived(scriptureHead(page.reference, citedAuthors(page.passages)));
	const title = $derived(head.title);
	const description = $derived(
		head.lead +
			`${page.citing_count} passage${page.citing_count === 1 ? '' : 's'} from the ` +
			`Christian classics on ${page.reference}, each quoted and linked to its source.`
	);

	// The verse itself, set large beside the classics that cite it — drawn into
	// the build for every verse page by scripts/build-verse-cards.mjs.
	const ogImage = $derived(`${SITE_URL}${verseCardUrl(page.book.slug, page.chapter, page.verse ?? 0)}`);

	const crumbs = $derived([
		{ name: t('common.home'), href: '/' },
		{ name: t('reader.scripture'), href: '/scripture' },
		{ name: page.book.title, href: scriptureBookHref(page.book.slug) },
		{ name: `${page.book.title} ${page.chapter}`, href: chapterPath },
		{ name: page.reference, href: path }
	]);
	const crumbsLd = $derived(breadcrumbLd(crumbs));
	const quotesLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'CollectionPage',
			name: `${page.reference} in the Christian classics`,
			description,
			url: canonical,
			hasPart: page.passages.slice(0, 40).map((p) => ({
				'@type': 'Quotation',
				spokenByCharacter: p.author_name,
				isPartOf: { '@type': 'Book', name: p.book_title },
				url: `${SITE_URL}${bookChapterPath(p.book_slug, p.chapter_order, false)}/`
			}))
		})
	);
</script>

<!-- noindex: a verse page is a thin page (#lib/thinPages scriptureIndexable). -->
<Seo
	{title}
	{description}
	{canonical}
	{hreflang}
	{ogImage}
	ogImageWidth={LANDSCAPE_WIDTH}
	ogImageHeight={LANDSCAPE_HEIGHT}
	ogImageAlt="{page.reference}: {page.text ?? ''}"
	structuredData={[crumbsLd, quotesLd]}
	noindex
/>

<div class="page-col px-5 py-10">
	<Breadcrumb items={crumbs} />

	<header class="mb-8">
		<h1 class="text-h1">{page.reference}</h1>
		{#if page.text}
			<blockquote class="verse">
				{page.text}
				<footer class="attrib">{page.version}</footer>
			</blockquote>
		{/if}
		<p class="mt-3 text-small text-muted">
			{t('scripture.treated').replace('%count%', String(page.citing_count))}
		</p>
		{#if textPath}
			<a href={`${textPath}/`} class="read-text mt-4">
				{t('scripture.readText').replace('%ref%', `${page.book.title} ${page.chapter}`)} <Arrow />
			</a>
		{/if}
	</header>

	<section>
		<h2 class="section-label">{t('scripture.preachedHeading')}</h2>
		<CitingPassages passages={page.passages} />
		{#if page.citing_count > page.passages_shown}
			<p class="mt-3 text-small text-muted">
				{t('scripture.showingRest')
					.replace('%shown%', String(page.passages_shown))
					.replace('%total%', String(page.citing_count))}
			</p>
		{/if}
	</section>

	<p class="mt-8 text-small">
		<a class="text-accent hover:underline" href={chapterPath}
			>{t('scripture.allOf').replace('%reference%', `${page.book.title} ${page.chapter}`)}</a
		>
	</p>
</div>

<style>
	/* The way to the passage's own text: a plain accent link under the count. */
	.read-text {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		font-weight: 600;
		color: var(--accent);
	}
	/* Logical inline-start, not a physical side, so the rule stays on the reading
	   edge if this page is ever served under an RTL locale. (Spelling the
	   physical property here would trip rtl.test.ts, which scans style blocks
	   line by line and does not strip comments — see the same note on
	   topics/[slug].) */
	.verse {
		margin: 1rem 0 0;
		padding-inline-start: 1rem;
		border-inline-start: 3px solid var(--color-accent);
		font-family: var(--font-display, Georgia, serif);
		font-size: var(--fs-body);
		line-height: 1.6;
		color: var(--color-text);
	}
	.attrib {
		margin-top: 0.4rem;
		font-family: var(--font-sans, system-ui, sans-serif);
		font-size: var(--fs-small);
		font-style: normal;
		color: var(--color-muted);
	}
</style>
