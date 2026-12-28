<script lang="ts">
	import { onMount } from 'svelte';
	import * as m from '#lib/paraglide/messages.js';
	import type { SeriesSummary } from '#lib/library-public.ts';
	import { bookProgressReader } from '#lib/progress.ts';
	import {
		nextInSeries,
		seriesCardProgressLabel,
		seriesProgress,
		splitSeriesTitle,
		cardLanguages,
		seriesOrder,
		numeral,
		volumeLabel
	} from '#lib/series.ts';
	import { contentLang, readingMinutes } from '#lib/reading.ts';
	import { getLang, localeName } from '#lib/lang.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { seriesMeta } from '#lib/emblemNames.ts';
	import { UNNUMBERED_SERIES } from '#lib/coverStyles.ts';
	import { seriesAges } from '#lib/series.ts';
	import SeriesSegments from './SeriesSegments.svelte';
	import ShelfCard from './ShelfCard.svelte';
	import Arrow from './Arrow.svelte';

	/**
	 * A book series as a browse card — the Topics/Plans `ShelfCard`, so the
	 * /series index reads as a sibling of those two shelves, and the Books page's
	 * Book Series rail shows the same card a reader then meets on the index.
	 * `compact` is the rail's form: a shorter description, and an <h3> title because
	 * the rail sits under its own "Book Series" <h2>; the index's cards sit
	 * directly under the page <h1>.
	 *
	 * The full card (the index) also wears the large cover fan, lists every
	 * book in the series behind a disclosure, and links a companion series —
	 * Daughters of the King ⇄ Sons of the King — when the index passes one.
	 */
	let {
		series,
		compact = false,
		companion = null,
		headingLevel = compact ? 3 : 2
	}: {
		series: SeriesSummary;
		compact?: boolean;
		/** The series written as this one's pair, when it has a page here. */
		companion?: Pick<SeriesSummary, 'slug' | 'title'> | null;
		/** Overrides the level `compact` implies — the index's full cards sit
		 *  under an audience <h2>, so they title themselves <h3>. */
		headingLevel?: 2 | 3;
	} = $props();
	const t = i18n.t;
	const meta = $derived(seriesMeta(series.slug));

	// The reader's progress through the series, read after mount: it lives in
	// localStorage, and the prerendered card must not bake one visitor's place
	// into every page. Read again on `ochorus:sync`, when an account's progress
	// lands after the page did. Drawn only once a book of the series is begun,
	// as one segment per book — an empty bar over "0 of 4 read" told a reader
	// halfway through book one that they had done nothing.
	let ticks = $state(0);
	onMount(() => {
		const bump = () => ticks++;
		bump();
		window.addEventListener('ochorus:sync', bump);
		return () => window.removeEventListener('ochorus:sync', bump);
	});
	// One parse of the progress map per read, shared by the meter and the button.
	const progressOf = $derived(ticks ? bookProgressReader() : null);
	const progress = $derived(
		progressOf && series.books ? seriesProgress(series.books, progressOf) : null
	);
	const progressLabel = $derived(
		progress ? seriesCardProgressLabel(progress.stages, contentLang(getLang())) : ''
	);
	const ages = $derived(seriesAges(series));
	// How the series reads, at a glance (the full card): in order or as a set,
	// and a typical chapter's time, at this reader's own pace once it has
	// settled (200 wpm before). Each part only when the API sends it.
	const order = $derived(compact ? null : seriesOrder(series));
	const orderLabel = $derived(
		order === 'inOrder' ? t('series.inOrder') : order === 'anyOrder' ? t('series.anyOrder') : ''
	);
	const perDay = $derived(
		!compact && series.chapter_words ? readingMinutes(series.chapter_words) : 0
	);
	// The languages the series can be read in, the reader's own first: a
	// multilingual library's best fact about a series, and already in the list
	// payload (for hreflang). Only drawn when there is more than one, and capped
	// so a ten-language series stays one line.
	const langs = $derived(cardLanguages(series.languages ?? [], getLang()));
	const langCount = $derived(compact ? 0 : langs.shown.length + langs.hidden.length);
	type Fact = { key: string; text: string; title?: string };
	const facts = $derived.by(() => {
		const out: Fact[] = [];
		if (orderLabel) out.push({ key: 'order', text: orderLabel });
		if (perDay) out.push({ key: 'time', text: m.series_chapter_minutes({ minutes: perDay }) });
		if (langCount)
			out.push({
				key: 'langs',
				text: m.series_card_languages({ count: langCount }),
				title: [...langs.shown, ...langs.hidden].map(localeName).join(', ')
			});
		return out;
	});
	// The card's own way in (the full card only; the rail stays compact): the
	// book to open next, as the series page's button picks it — the first book
	// until mount, then the book in progress or the first unfinished — or, once
	// every book is read, a line saying so (the foot stays, so the card keeps
	// one shape from prerender to mount). Its title comes from the list's
	// `titles` (the fan's tiles cover only the first four books, so an API
	// behind this build falls back to them, and past those the verb stands alone).
	const slugs = $derived(series.books ?? []);
	const hasAction = $derived(!compact && slugs.length > 0);
	const next = $derived.by(() => {
		if (!hasAction) return null;
		const books = slugs.map((slug) => ({ slug }));
		return progressOf ? nextInSeries(books, progressOf) : { book: books[0], resume: false };
	});
	// "Continue" for any book past the first: a reader sent to volume 5 is
	// carrying on with the series, not beginning it.
	const continuing = $derived(!!next && (next.resume || next.book.slug !== slugs[0]));
	const nextTitle = $derived(
		next
			? (series.titles?.[slugs.indexOf(next.book.slug)] ??
					series.covers.find((c) => c.slug === next.book.slug)?.title ??
					'')
			: ''
	);
	// The next book's number, in a series read in order. The button then says
	// "Start with Book 1" — whole on a phone, where the title was cut off after
	// repeating the series' name ("Tell Me the Story – Book 1: In the …"). Null
	// (the title is used) in a collection, and past the four books the fan carries.
	const nextNumber = $derived(
		next && series.ordered && !UNNUMBERED_SERIES.has(series.slug)
			? (series.covers.find((c) => c.slug === next.book.slug)?.series_position ?? null)
			: null
	);
	// The book list: every volume with its stage, once progress is read.
	const bookList = $derived(
		!compact && series.titles?.length === slugs.length
			? slugs.map((slug, i) => ({
					slug,
					title: series.titles![i],
					stage: progress?.stages[i] ?? 'unread'
				}))
			: []
	);
	// "Rooted – 30 Days with God for Youth" as a name over a subtitle, so the
	// title stays short enough to sit level with the count beside it.
	const heading = $derived(splitSeriesTitle(series.title));
</script>

<ShelfCard
	href={localizeHref(`/series/${series.slug}/`)}
	hue={meta.accent}
	emblem={meta.emblem}
	covers={series.covers}
	fan={compact ? 'row' : 'lg'}
	art={series.hero?.image}
	title={heading.name}
	subtitle={heading.subtitle}
	{headingLevel}
	action={hasAction || (!compact && companion) ? footer : undefined}
>
	{#snippet aside()}
		{i18n.count(series.book_count, 'common.bookOne', 'common.bookMany')}
	{/snippet}
	{#if series.tagline}
		<!-- The series' promise, as its page leads with it. -->
		<p class="series-tagline mt-0.5" dir="auto">{series.tagline}</p>
	{/if}
	{#if ages}
		<!-- Ink, not accent: the whole card is one link, and an indigo line
		     inside it read as a second one that went nowhere. -->
		<p class="mt-0.5 text-small font-medium text-text">{ages}</p>
	{/if}
	{#if orderLabel || perDay || langCount}
		<!-- One quiet line of facts. The languages are a count, named in its
		     tooltip — a row of five code tags under every card was the loudest
		     thing on the shelf (page-design "quieter cards"). -->
		<p class="series-facts mt-1 text-small text-muted">
			{#each facts as f, i (f.key)}{#if i}{' '}<span class="sep">·</span>{' '}{/if}<span
					class="whitespace-nowrap"
					title={f.title}>{f.text}</span
				>{/each}
		</p>
	{/if}
	{#if series.description}
		<!-- The rail's card keeps the opening of the blurb too (three lines, not
		     five): with only a name and a promise line, a series with no
		     subtitle or age range sat as a tall blank card beside its
		     neighbours. -->
		<p
			class="shelf-card-desc series-desc mt-1.5 text-small text-muted"
			class:compact
			dir="auto"
		>
			{series.description}
		</p>
	{/if}
	{#if progress?.started}
		<!-- mt-auto: with the body's flex:1 this sits on the card's floor, so a
		     row of cards keeps its meters level. -->
		<div class="mt-auto flex flex-col gap-1.5 pt-3">
			<SeriesSegments stages={progress.stages} label={progressLabel} />
			<span class="text-small text-muted">{progressLabel}</span>
		</div>
	{/if}
</ShelfCard>

{#snippet footer()}
	{#if bookList.length}
		<details class="book-list">
			<summary class="text-small font-medium text-accent">
				{t('series.booksList')}<span class="count">{bookList.length}</span>
			</summary>
			<ul class="mt-2 flex flex-col gap-1">
				{#each bookList as book (book.slug)}
					<li class="flex items-baseline gap-2 text-small">
						<span class="stage stage-mark {book.stage}" aria-hidden="true"></span>
						<a href={localizeHref(`/books/${book.slug}`)} dir="auto">{book.title}</a>
						{#if book.stage !== 'unread'}
							<span class="sr-only"
								>({book.stage === 'done'
									? t('settings.statFinished')
									: t('settings.statInProgress')})</span
							>
						{/if}
					</li>
				{/each}
			</ul>
		</details>
	{/if}
	{#if companion}
		<a class="companion text-small text-muted" href={localizeHref(`/series/${companion.slug}/`)}>
			{m.series_companion({ title: splitSeriesTitle(companion.title).name })}
			<Arrow />
		</a>
	{/if}
	{#if next}
		<a class="btn btn-sm btn-ghost max-w-full" href={localizeHref(`/books/${next.book.slug}`)}>
			<!-- The verb holds its line; the title gives way (truncates) on a phone. -->
			<span class="shrink-0 whitespace-nowrap">
				{#if nextNumber && continuing}
					{`${t('plans.continue')} · ${volumeLabel(nextNumber, getLang())}`}
				{:else if nextNumber}
					{t('originals.startSeries').replace('%n%', numeral(nextNumber, getLang()))}
				{:else if continuing}
					{t('plans.continue')}
				{:else if nextTitle}
					{t('author.startWith')}
				{:else}
					{t('book.beginReading')}
				{/if}
			</span>
			{#if nextTitle && !nextNumber}<span class="truncate" dir="auto">{nextTitle}</span>{/if}
		</a>
	{:else if hasAction}
		<p class="text-small text-muted">{t('series.allRead')}</p>
	{/if}
{/snippet}


<style>
	.series-tagline {
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--fs-small);
		line-height: 1.4;
		color: color-mix(in srgb, var(--shelf-hue) 60%, var(--text));
	}
	/* Five lines, not the shelf's three: series blurbs run to ~210 characters
	   in English (longer in translation), and at three a three-up grid cut
	   Sons of the King off mid-word. Still a clamp, so no blurb sets a row. */
	.series-desc {
		-webkit-line-clamp: 5;
		line-clamp: 5;
	}
	.series-desc.compact {
		-webkit-line-clamp: 3;
		line-clamp: 3;
	}
	/* The book list: a disclosure in the card's foot (outside the card's own
	   link), each title its own link, with a dot for where the reader is. */
	/* Capped, so opening a thirty-book list doesn't stretch its whole grid
	   row (the row's cards share a height) by a screen. */
	.book-list ul {
		max-height: 13rem;
		overflow-y: auto;
	}
	.book-list summary {
		cursor: pointer;
		width: fit-content;
		padding-block: 0.125rem;
	}
	.book-list summary .count {
		margin-inline-start: 0.35rem;
	}
	.book-list a {
		color: var(--text);
		text-decoration: none;
	}
	.book-list a:hover {
		color: var(--accent);
	}
	.stage {
		flex: none;
		width: 0.45rem;
		height: 0.45rem;
		border-radius: var(--radius-pill);
	}
	.companion {
		width: fit-content;
		text-decoration: none;
	}
	.companion:hover {
		color: var(--accent);
	}
	/* On touch these were 21px rows 4px apart — a finger hit the neighbour.
	   The disclosure gets the 44px of every other control (padded, not flexed,
	   so its marker stays); the bare title links get the 32px of the Scripture
	   index's verse links. */
	@media (pointer: coarse) {
		.book-list summary {
			padding-block: calc((2.75rem - 1lh) / 2);
		}
		.book-list a,
		.companion {
			display: inline-flex;
			align-items: center;
			/* Flex drops the space before the companion's arrow. */
			gap: 0.3em;
			min-height: 2rem;
		}
		.book-list li {
			align-items: center;
		}
	}
</style>
