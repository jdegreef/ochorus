<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import { toBookTile, type BookSummary } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { jsonLd, breadcrumbLd, hreflangFor, hreflangTag, absUrl, publisherLd } from '#lib/seo.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { lang, localeName } from '#lib/lang.svelte.ts';
	import { readingTime } from '#lib/reading.ts';
	import {
		ORIGINALS_PATH,
		SERIES_ROW_COVERS,
		SHELF_META,
		STARTERS,
		COMING_NEXT,
		newestOriginals,
		shelveOriginals
	} from '#lib/originals.ts';
	import { audienceName, groupByAudience } from '#lib/series.ts';
	import { scrollEdges } from '#lib/actions/scrollEdges.ts';
	import { volumeNumeral } from '#lib/coverStyles.ts';
	import Seo from '#lib/components/Seo.svelte';
	import BookCard from '#lib/components/BookCard.svelte';
	import BookCover from '#lib/components/BookCover.svelte';
	import CoverStrip from '#lib/components/CoverStrip.svelte';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import GroupHeading from '#lib/components/GroupHeading.svelte';

	// Ochorus Originals is the house imprint — a publisher's shelf, not a person,
	// so it gets this page instead of an author page (see #lib/originals).
	let { data } = $props();
	const shelf = $derived(data.shelf);
	const loadError = $derived(data.loadError);
	const t = i18n.t;

	const canonical = $derived(`${SITE_URL}${localizeHref(ORIGINALS_PATH)}`);
	// Alternates only where the imprint has books: no English fallback, so a
	// locale without any would be an empty shelf.
	// (A build that could not reach the API advertises no alternates for its
	// error panel, rather than hreflangFor's every-locale fallback.)
	const hreflang = $derived(
		shelf.languages.length
			? hreflangFor(ORIGINALS_PATH, shelf.languages.map((l) => l.code))
			: { alternates: [], xDefault: canonical }
	);

	const shelved = $derived(shelveOriginals(shelf.books, shelf.series));
	const bySlug = $derived(new Map(shelf.books.map((b) => [b.slug, b])));
	// The series by who they're for — /series' groups, so a parent reaches the
	// children's devotionals without scrolling past adult theology. An API
	// behind this build sends no audience: one ungrouped list, as before.
	const seriesGroups = $derived(groupByAudience(shelved.series));
	const grouped = $derived(seriesGroups.some((g) => g.audience));
	const groupId = (audience: string | null) => `series-${audience ?? 'more'}`;
	// A series too long for one row shows a row's worth: the first covers, then
	// a tile to the series page (which has the whole grid), so The Key Teachings'
	// thirty-odd volumes are one row like every other series.
	const visibleBooks = (books: BookSummary[]) =>
		books.length > SERIES_ROW_COVERS ? books.slice(0, SERIES_ROW_COVERS - 1) : books;
	const totalWords = $derived(shelf.books.reduce((n, b) => n + (b.word_count ?? 0), 0));
	const count = i18n.count;

	// Three covers fanned in the hero: one from each kind of Original, falling
	// back to whatever this language has.
	const fan = $derived.by(() => {
		const picks = ['brave-for-god', 'tukutendereza', 'men-of-prayer-2']
			.map((s) => bySlug.get(s))
			.filter((b): b is BookSummary => !!b);
		for (const b of shelf.books) {
			if (picks.length >= 3) break;
			if (!picks.includes(b)) picks.push(b);
		}
		return picks;
	});
	// "Just published": the newest Original large, the next three beside it.
	const newest = $derived(newestOriginals(shelf.books));
	const latest = $derived(newest[0]);
	const alsoNew = $derived(newest.slice(1));
	const comingNext = $derived(lang.current === 'en' ? COMING_NEXT : null);
	const starters = $derived(
		STARTERS.flatMap((s) => {
			const book = bySlug.get(s.slug);
			return book ? [{ ...s, book }] : [];
		})
	);
	// Other languages this shelf exists in: the page's own hreflang alternates
	// (already limited to advertised locales), minus the one being read.
	const counts = $derived(new Map(shelf.languages.map((l) => [l.code, l.count])));
	const otherLangs = $derived(hreflang.alternates.filter((a) => a.loc !== lang.current));

	const title = $derived(t('originals.metaTitle'));
	const description = $derived(t('originals.metaDescription'));
	const crumbsLd = $derived(
		breadcrumbLd([
			{ name: t('common.home'), href: localizeHref('/') },
			{ name: t('originals.eyebrow'), href: localizeHref(ORIGINALS_PATH) }
		])
	);
	const listLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'CollectionPage',
			name: t('originals.eyebrow'),
			description,
			url: canonical,
			publisher: publisherLd(),
			hasPart: shelf.books.map((b) => ({
				'@type': 'Book',
				name: b.title,
				url: absUrl(localizeHref(`/books/${b.slug}`))
			}))
		})
	);
</script>

<Seo
	{title}
	{description}
	{canonical}
	{hreflang}
	ogImage={`${SITE_URL}/og/books.png`}
	structuredData={[crumbsLd, listLd]}
/>

<div class="page-col px-5 py-10">
	{#if loadError}
		<EmptyState message={t('common.loadError')} onRetry />
	{:else if shelf.books.length === 0}
		<EmptyState art="language" message={t('originals.empty')} />
	{:else}
		<!-- No visible breadcrumb: a top-level page's trail is Home > this, which
		     the logo and the H1 already say. The BreadcrumbList stays in the head. -->
		<section class="hero">
			<div>
				<p class="eyebrow text-gold-ink">{t('originals.eyebrow')}</p>
				<h1 class="mt-2 text-balance font-display text-h1 font-semibold leading-tight">{t('originals.title')}</h1>
				<p class="lede mt-4 text-muted">{t('originals.lede')}</p>
				<p class="facts mt-5 text-small text-muted">
					<span>{count(shelf.books.length, 'common.bookOne', 'common.bookMany')}</span>
					{#if shelved.series.length}
						<span class="sep" aria-hidden="true">·</span>
						<span>
							{count(shelved.series.length, 'originals.seriesOne', 'originals.seriesMany')}
						</span>
					{/if}
					{#if totalWords}
						<span class="sep" aria-hidden="true">·</span>
						<span>{readingTime(totalWords)}</span>
					{/if}
				</p>
				<a class="btn btn-primary mt-6" href="#shelves">{t('originals.browse')}</a>
			</div>
			<div class="fan">
				<CoverStrip covers={fan.map(toBookTile)} size="fan" priority />
			</div>
		</section>

		{#if latest && shelf.books.length > 4}
			<section class="mt-4" aria-labelledby="new-heading">
				<div class="news">
					<a class="latest card-lift" href={localizeHref(`/books/${latest.slug}`)}>
						<span class="latest-cover"><BookCover book={latest} /></span>
						<span class="min-w-0">
							<span id="new-heading" class="eyebrow block text-gold-ink">{t('originals.justPublished')}</span>
							<span class="mt-1 block font-display text-h2 font-semibold text-balance text-text" dir="auto">
								{latest.title}
							</span>
							{#if latest.subtitle}
								<span class="mt-1 block text-body text-muted" dir="auto">{latest.subtitle}</span>
							{/if}
							{#if latest.series}
								<span class="mt-2 block text-small text-muted" dir="auto">
									{latest.series.title}{#if latest.series.position}{` · ${t('originals.volume').replace('%n%', volumeNumeral(latest.series.position, lang.current) ?? '')}`}{/if}
								</span>
							{/if}
							<span class="mt-3 inline-block text-small font-semibold text-accent">
								{t('book.beginReading')}&nbsp;<Arrow />
							</span>
						</span>
					</a>
					{#if alsoNew.length}
						<div class="also">
							<p class="eyebrow text-muted">{t('originals.alsoNew')}</p>
							<ul class="mt-3 flex flex-col gap-3">
								{#each alsoNew as b (b.slug)}
									<li>
										<a class="also-row" href={localizeHref(`/books/${b.slug}`)}>
											<span class="also-cover"><BookCover book={b} /></span>
											<span class="min-w-0">
												<span class="block font-display text-body font-semibold text-text" dir="auto">{b.title}</span>
												{#if b.series}
													<span class="block truncate text-small text-muted" dir="auto">{b.series.title}</span>
												{:else if b.subtitle}
													<span class="block truncate text-small text-muted" dir="auto">{b.subtitle}</span>
												{/if}
											</span>
										</a>
									</li>
								{/each}
							</ul>
							{#if comingNext}
								<p class="soon mt-4 text-small text-muted">
									{t('originals.comingNext').replace('%title%', comingNext.title)}
									{#if comingNext.note}<span class="block">{comingNext.note}</span>{/if}
								</p>
							{/if}
						</div>
					{/if}
				</div>
			</section>
		{/if}

		{#if starters.length >= 2}
			<section class="mt-10" aria-labelledby="begin-heading">
				<h2 id="begin-heading" class="text-h3 font-display font-semibold">{t('originals.begin')}</h2>
				<ul class="starters mt-3">
					{#each starters as s (s.slug)}
						<li>
							<a class="starter card-lift" href={localizeHref(`/books/${s.book.slug}`)}>
								<span class="starter-cover"><BookCover book={s.book} /></span>
								<span class="min-w-0">
									<span class="eyebrow block text-muted">
										{t(s.labelKey)}
									</span>
									<span class="mt-0.5 block font-display text-body font-semibold text-text">
										{s.book.title}
									</span>
									{#if s.book.word_count}
										<span class="block text-small text-accent">
											{readingTime(s.book.word_count)}&nbsp;<Arrow />
										</span>
									{/if}
								</span>
							</a>
						</li>
					{/each}
				</ul>
			</section>
		{/if}

		<!-- Why we write: the imprint is a ministry, and says so in its own voice
		     before the shelves. -->
		<section class="why mt-14" aria-labelledby="why-heading">
			<p class="eyebrow text-gold-ink">{t('originals.whyEyebrow')}</p>
			<h2 id="why-heading" class="mt-1 text-h2 font-display font-semibold">{t('originals.whyTitle')}</h2>
			<p class="why-note mt-3">{t('originals.whyNote')}</p>
			<p class="mt-3 text-small text-muted">{t('originals.whySign')}</p>
		</section>

		<div id="shelves" class="jump-anchor">
			{#if shelved.series.length}
				<section class="mt-14" aria-labelledby="series-heading">
					<h2 id="series-heading" class="section-heading">
						{t('originals.seriesHeading')}
						<span class="meta">· {shelved.series.length}</span>
					</h2>
					{#if grouped && seriesGroups.length > 1}
						<!-- Anchors, not a filter, as on /series: every row stays in the
						     prerendered page. -->
						<nav
							class="chip-scroller mb-2 flex gap-2"
							use:scrollEdges
							aria-label={t('originals.seriesHeading')}
						>
							{#each seriesGroups as g (g.audience ?? 'more')}
								<a class="tag" href="#{groupId(g.audience)}"
									>{audienceName(g.audience)}<span class="count">{g.series.length}</span></a
								>
							{/each}
						</nav>
					{/if}
					{#each seriesGroups as g (g.audience ?? 'more')}
						<div id={groupId(g.audience)} class="jump-anchor" class:mt-8={grouped}>
							{#if grouped}
								<GroupHeading name={audienceName(g.audience)} count={g.series.length} as="h3" />
							{/if}
							{#each g.series as s (s.slug)}
								{@const shown = visibleBooks(s.books)}
								{@const seriesHref = localizeHref(`/series/${s.slug}`)}
								<div class="series-row">
									<div>
										<svelte:element
											this={grouped ? 'h4' : 'h3'}
											class="text-h3 font-display font-semibold text-balance"
										>
											<a class="hover:text-accent" href={seriesHref}>{s.title}</a>
										</svelte:element>
										{#if s.description}
											<p class="mt-1 text-small text-muted">{s.description}</p>
										{/if}
										<p class="mt-2 text-eyebrow text-muted">
											<!-- Separator as an expression: a literal space at an {#if}
											     boundary is compiler-trimmed ("2 books· 2 hr"). -->
											{count(s.books.length, 'common.bookOne', 'common.bookMany')}{#if s.words}{` · ${readingTime(s.words)}`}{/if}
										</p>
										<a class="tap mt-2 inline-block text-small font-semibold text-accent" href={localizeHref(`/books/${s.books[0].slug}`)}>
											{t('originals.startSeries').replace(
												'%n%',
												volumeNumeral(s.books[0].series_position, lang.current) ?? '1'
											)}&nbsp;<Arrow />
										</a>
									</div>
									<ol class="series-covers">
										{#each shown as book (book.slug)}
											<li>
												<a href={localizeHref(`/books/${book.slug}`)} class="card-lift block" aria-label={book.title}>
													<BookCover {book} />
												</a>
												{#if book.series_position}
													<p class="mt-1.5 text-center text-eyebrow text-muted">
														{t('originals.volume').replace('%n%', volumeNumeral(book.series_position, lang.current) ?? '')}
													</p>
												{/if}
											</li>
										{/each}
										{#if shown.length < s.books.length}
											<li>
												<!-- "See all N" is the Articles shelf's string: already in
												     every catalogue, and generic over what it counts. -->
												<a class="more-tile card-lift" href={seriesHref}>
													<span class="font-display text-h3 font-semibold text-text">
														+{s.books.length - shown.length}
													</span>
													<span class="text-small font-semibold text-accent">
														{t('articles.seeAll').replace('%n%', String(s.books.length))}&nbsp;<Arrow />
													</span>
												</a>
											</li>
										{/if}
									</ol>
								</div>
							{/each}
						</div>
					{/each}
				</section>
			{/if}

			{#each shelved.shelves as group (group.key)}
				<section class="mt-14" aria-labelledby="shelf-{group.key}">
					<h2 id="shelf-{group.key}" class="section-heading">
						{t(SHELF_META[group.key].label)}
						<span class="meta">· {group.books.length}</span>
					</h2>
					{#if SHELF_META[group.key].note}
						<p class="-mt-2 mb-5 text-small text-muted">{t(SHELF_META[group.key].note ?? '')}</p>
					{/if}
					<div class="grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-5">
						{#each group.books as book (book.slug)}
							<BookCard {book} />
						{/each}
					</div>
				</section>
			{/each}
		</div>

		{#if otherLangs.length}
			<section class="colophon mt-16">
				<div>
					<p class="eyebrow text-gold-ink">{t('originals.langsEyebrow')}</p>
					<p class="mt-2 text-small text-muted">{t('originals.langsBody')}</p>
					<ul class="mt-3 flex flex-wrap gap-2">
						{#each otherLangs as l (l.loc)}
							<li>
								<a
									class="tag"
									href={l.href}
									hreflang={hreflangTag(l.loc)}
									lang={l.loc}
									data-sveltekit-reload
								>
									{localeName(l.loc)} <span class="count">{counts.get(l.loc)}</span>
								</a>
							</li>
						{/each}
					</ul>
				</div>
			</section>
		{/if}
	{/if}
</div>

<style>
	.hero {
		display: grid;
		grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
		gap: 2.5rem;
		align-items: center;
		padding-block: 1rem 2.5rem;
	}
	.lede {
		max-width: 52ch;
		font-size: var(--fs-body);
		line-height: 1.65;
	}
	.facts {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem 0.6rem;
		font-variant-numeric: tabular-nums;
	}
	.news {
		display: grid;
		grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr);
		gap: 1.5rem;
		padding: 1.25rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
	}
	.latest {
		display: grid;
		grid-template-columns: 9rem minmax(0, 1fr);
		gap: 1.25rem;
		align-items: center;
		color: inherit;
		text-decoration: none;
	}
	.also {
		padding-inline-start: 1.5rem;
		border-inline-start: 1px solid var(--border);
	}
	.also-row {
		display: grid;
		grid-template-columns: 2.75rem minmax(0, 1fr);
		gap: 0.75rem;
		align-items: center;
		color: inherit;
		text-decoration: none;
	}
	.also-row:hover .font-display {
		color: var(--accent);
	}
	.soon {
		font-style: italic;
	}
	/* The founder's note: a band, not a footnote, set in the reading face. */
	.why {
		padding: 1.75rem;
		border-inline-start: 3px solid var(--gold);
		border-radius: var(--radius-card);
		background: var(--surface);
	}
	.why-note {
		max-width: 60ch;
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		line-height: 1.55;
	}
	.starters {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 0.875rem;
	}
	.starter {
		display: grid;
		grid-template-columns: 4rem minmax(0, 1fr);
		gap: 0.875rem;
		align-items: center;
		height: 100%;
		padding: 0.875rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
	}
	.series-row {
		display: grid;
		grid-template-columns: 14rem minmax(0, 1fr);
		gap: 1.5rem;
		padding-block: 1.25rem;
		border-bottom: 1px solid var(--border);
	}
	.series-row:last-child {
		border-bottom: 0;
	}
	/* Jump targets clear the pinned app nav (the /series recipe). */
	.jump-anchor {
		scroll-margin-top: calc(var(--appnav-h, 4rem) + 0.5rem);
	}
	/* The last cell of a capped row: a cover-sized door to the whole series. */
	.more-tile {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 0.25rem;
		aspect-ratio: 3 / 4;
		padding: 0.5rem;
		text-align: center;
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		background: var(--surface);
	}
	.series-covers {
		display: grid;
		grid-template-columns: repeat(6, minmax(0, 1fr));
		gap: 0.875rem;
		align-content: start;
	}
	.colophon {
		display: grid;
		gap: 2rem;
		padding: 1.75rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
	}
	.colophon p {
		max-width: 56ch;
	}
	@media (max-width: 900px) {
		.starters {
			grid-template-columns: minmax(0, 1fr);
		}
		.series-row {
			grid-template-columns: minmax(0, 1fr);
			gap: 0.75rem;
		}
		.news {
			grid-template-columns: minmax(0, 1fr);
		}
		.also {
			padding-inline-start: 0;
			padding-block-start: 1.25rem;
			border-inline-start: 0;
			border-block-start: 1px solid var(--border);
		}
	}
	@media (max-width: 639.98px) {
		.hero {
			grid-template-columns: minmax(0, 1fr);
			gap: 0.5rem;
			padding-block: 0 1.5rem;
		}
		/* The fan (CoverStrip's) sizes off its own width; on a phone it leads. */
		.fan {
			order: -1;
			margin-bottom: 0.75rem;
		}
		/* A six-volume series scrolls sideways rather than shrinking to stamps. */
		.series-covers {
			grid-template-columns: none;
			grid-auto-flow: column;
			grid-auto-columns: 38%;
			overflow-x: auto;
			padding-bottom: 0.5rem;
			scroll-snap-type: x mandatory;
		}
		.series-covers > li {
			scroll-snap-align: start;
		}
		.colophon {
			grid-template-columns: minmax(0, 1fr);
			padding: 1.25rem;
		}
		.latest {
			grid-template-columns: 6rem minmax(0, 1fr);
		}
		.why {
			padding: 1.25rem;
		}
	}
</style>
