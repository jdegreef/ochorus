<script lang="ts">
	import type { PlatePortrait } from '$lib/portraits';
	import * as m from '$lib/paraglide/messages.js';
	import Arrow from '$lib/components/Arrow.svelte';
	import { type CoverBook } from '$lib/library-public';
	import { i18n } from '$lib/i18n.svelte';
	import { localizeHref } from '$lib/href';
	import { readingMinutes, readingTime } from '$lib/reading';
	import { splitEdition } from '$lib/edition';
	import { cardSeriesLine } from '$lib/series';
	import BookCover from './BookCover.svelte';

	let {
		book,
		showAuthor = false,
		/**
		 * Above the fold: load eagerly with an intrinsic size and high fetch
		 * priority. The LCP element on the two most-linked pages was
		 * `loading="lazy"` and started at opacity-0, which defers the preload
		 * scanner and makes some LCP implementations discount it entirely.
		 */
		priority = false,
		/** In a shelf's first row: load at once, at normal priority (BookCover). */
		eager = false,
		/**
		 * When set, this card is the first of its author's run in the by-author
		 * shelf and carries the `#author-<slug>` target the quick-nav jumps to.
		 */
		anchor,
		/**
		 * The series line ("Book 2 of 6 in Rooted"). Off where the page already
		 * says which series every card is in — the series page, a by-series group.
		 */
		showSeries = true,
		/**
		 * A line under the byline giving the time as a sitting ("~12 min a
		 * chapter", the series card's words): on the young-reader hubs, where one
		 * chapter is the real commitment and saying so is part of the pitch.
		 * Every other card carries title and author only — the chapter count
		 * and the whole book's time are on the book page, and in the list view
		 * where a shelf has one (design review #1, 2026-11).
		 */
		perChapter = false,
		/**
		 * A foot line with the whole book's reading time, "3 hr read" —
		 * on the home page's discover shelf (design review 2026-11, #14), where
		 * a first-time reader is deciding whether a classic is an evening or a
		 * month. Pinned to the card's foot (mt-auto), so it lines up across a
		 * row whatever the title and series lines above it do (#13).
		 */
		showLength = false,
		/**
		 * A line that sells the book (`BookSummary.hook`), under the byline —
		 * the teens hub's cards. The link's label names title and author only,
		 * so the hook rides along as its description.
		 */
		hook = '',
		/**
		 * A card that opens something other than the book's page — the hubs'
		 * leader's-guide cards open `/books/<slug>/guide`. `cta` is the hover
		 * verb, `label` a visible line under the title (so a touch screen, with
		 * no hover, still says where the card goes) and `ariaLabel` the link's
		 * accessible name, which must say the same.
		 */
		link,
		/**
		 * How many editions this card stands for — the full text and the
		 * young-reader editions folded into it on /books (design review #26,
		 * `collapseEditions`). Above one, the cover gets a quiet stacked edge and
		 * a small "3 editions" marker; the book page is where the reader chooses.
		 */
		editions = 1,
		/** A face for a sermon's or a writer's plate (BookCover `portrait`). */
		portrait = null
	}: {
		book: CoverBook;
		portrait?: PlatePortrait | null;
		showAuthor?: boolean;
		priority?: boolean;
		eager?: boolean;
		anchor?: string;
		showSeries?: boolean;
		perChapter?: boolean;
		showLength?: boolean;
		hook?: string;
		link?: { href: string; cta: string; label: string; ariaLabel: string };
		editions?: number;
	} = $props();
	const t = i18n.t;
	const hookId = $props.id();

	// A young-reader edition's "(For Teens)" / "(For Children)" can be clamped off
	// the title on a narrow card; pull it onto its own line so the two editions
	// don't look identical. Null for ordinary books.
	const edition = $derived(splitEdition(book.slug, book.title));
	const editionsLabel = $derived(
		editions > 1 ? t('books.editionsCount').replace('%n%', String(editions)) : ''
	);
	const seriesLine = $derived(
		showSeries ? cardSeriesLine(book) : ''
	);
	// One phrase, no separator, so a wrapped line can never lead with a "·".
	// (A one-chapter book's sitting is the whole book.)
	const sitting = $derived(
		!perChapter || !book.word_count
			? ''
			: book.chapter_count > 1
				? m.series_chapter_minutes({
						minutes: readingMinutes(book.word_count / book.chapter_count)
					})
				: readingTime(book.word_count)
	);
	// Time only: no catalogue string counts chapters in every language (the
	// gift page's "%n% chapters" is "Chapter %n%" in Swahili and Luganda).
	const length = $derived(showLength && book.word_count ? readingTime(book.word_count) : '');
</script>

<a
	href={localizeHref(link?.href ?? `/books/${book.slug}`)}
	id={anchor ? `author-${anchor}` : undefined}
	class="book-card group"
	style:scroll-margin-top={anchor ? 'calc(var(--pinned-offset, 5rem) + 0.5rem)' : undefined}
	data-testid="book-card"
	aria-label={(link?.ariaLabel ??
		(showAuthor ? `${book.title} — ${book.author.name}` : book.title)) +
		(editionsLabel ? ` · ${editionsLabel}` : '')}
	aria-describedby={hook ? hookId : undefined}
>
	<!-- The whole cover block (the cover, its hover overlay and the ribbon)
	     tips together on hover, so the overlay stays on the cover. -->
	<div class="book-card-cover relative">
		{#if editionsLabel}
			<!-- Its other editions, as sheets stacked behind the cover. -->
			<span class="edition-stack" aria-hidden="true"></span>
		{/if}
		<BookCover {book} {priority} {eager} {portrait} />
		{#if editionsLabel}
			<!-- In the link's label too, which overrides this text. -->
			<span class="edition-count" aria-hidden="true">{editionsLabel}</span>
		{/if}
		{#if edition}
			<!-- The audience as a ribbon on the cover, so a teens or children's
			     edition is told apart at a glance across a shelf. Its words are the
			     book's own translated title suffix (edition.ts): no new strings.
			     Hidden from assistive tech: the card's label is the full title,
			     "(For Teens)" and all. -->
			<span class="edition-ribbon" data-kind={edition.kind} aria-hidden="true">{edition.audience}</span>
		{/if}
		<span
			class="pointer-events-none absolute inset-x-0 bottom-0 flex items-center justify-end gap-1 rounded-b-card bg-gradient-to-t from-black/60 to-transparent px-3 pb-2 pt-6 text-small font-semibold text-white opacity-0 transition-opacity group-hover:opacity-100"
		>
			{link?.cta ?? t('book.beginReading')} <Arrow />
		</span>
	</div>

	<div class="mt-2 flex flex-1 flex-col px-0.5">
		<!-- min-h-[2lh]: the title always takes its two lines, so the author
		     and series lines start level across a grid row whether the title
		     wraps or not (QA, 2026-10: rows were hard to scan). -->
		<div class="line-clamp-2 min-h-[2lh] font-display text-small font-medium leading-snug text-text" title={book.title}>
			{edition ? edition.base : book.title}
		</div>
		{#if link}
			<div class="truncate text-eyebrow font-medium text-accent" aria-hidden="true">{link.label}</div>
		{/if}
		{#if showAuthor}
			<div class="truncate text-small text-muted" title={book.author.name}>{book.author.name}</div>
		{/if}
		{#if seriesLine}
			<!-- Text, not a link: the whole card is already one. The series page is
			     a tap away on the book page's own series line. -->
			<div class="truncate text-eyebrow font-medium text-accent" title={seriesLine}>{seriesLine}</div>
		{/if}
		{#if hook}
			<p id={hookId} class="mt-1 line-clamp-4 pb-1 text-small leading-snug text-text" title={hook}>
				{hook}
			</p>
		{/if}
		{#if sitting}
			<div class="mt-auto pt-0.5 text-eyebrow text-muted">{sitting}</div>
		{:else if length}
			<div class="mt-auto pt-1 text-eyebrow text-muted">{length}</div>
		{/if}
	</div>
</a>

<style>
	/* A young-reader edition's ribbon across the cover's lower corner: the top
	   carries the author's name on the designed covers, the foot only a small
	   centred mark. Teens in cypress, children in ochre; ink in the surface colour (each hue clears 4.5:1 against
	   --surface in every theme). A long
	   translated audience truncates rather than wrapping over the cover, and
	   the ribbon steps aside on hover for the "Begin reading" label. */
	.edition-ribbon {
		position: absolute;
		bottom: 1.6rem;
		/* Inside the cover's edge, not hanging off it (design review 2026-11,
		   #13): the overhang read as a misplaced sticker on an even shelf. */
		inset-inline-end: 0.4rem;
		max-width: calc(100% - 0.8rem);
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
		padding: 0.15rem 0.5rem;
		border-radius: 3px;
		font-size: var(--fs-micro);
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--surface);
		background: var(--audience-teens);
		box-shadow: 0 3px 6px -3px rgb(0 0 0 / 0.45);
		pointer-events: none;
		transition: opacity var(--duration-fast);
	}
	.edition-ribbon[data-kind='children'] {
		background: var(--audience-children);
	}
	.book-card:hover .edition-ribbon {
		opacity: 0;
	}
	@media print {
		.edition-ribbon {
			color: var(--text);
			background: none;
			border: 1px solid currentColor;
			box-shadow: none;
		}
	}

	/* A work with several editions on the shelf (design review #26): two
	   sheets peek out past the cover's outer and lower edges, the paper of the
	   page behind it with a hairline each, so the stack reads in every theme.
	   Below the hover fore-edge (::before, -1), which still shows over it; 7px
	   at most, inside a Browse rail's block padding. Mirrored right-to-left
	   (the shadows' offsets are physical). */
	.edition-stack {
		position: absolute;
		z-index: -2;
		inset: 0;
		border-radius: var(--radius-card);
		box-shadow:
			3px 3px 0 -1px var(--surface-2),
			4px 4px 0 -1px var(--border-strong),
			6px 6px 0 -2px var(--surface-2),
			7px 7px 0 -2px var(--border-strong);
		pointer-events: none;
	}
	:global([dir='rtl']) .edition-stack {
		transform: scaleX(-1);
	}
	/* "3 editions", small, on the cover's lower start corner — away from the
	   audience/imprint ribbon at the end — and out of the way on hover, like
	   the ribbon, for the "Begin reading" label. */
	.edition-count {
		position: absolute;
		bottom: 0.4rem;
		inset-inline-start: 0.4rem;
		max-width: calc(100% - 0.8rem);
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
		padding: 0.1rem 0.45rem;
		border-radius: 4px;
		font-size: var(--fs-micro);
		font-weight: 600;
		color: var(--surface);
		background: var(--text);
		pointer-events: none;
		transition: opacity var(--duration-fast);
	}
	.book-card:hover .edition-count {
		opacity: 0;
	}
	@media print {
		.edition-stack {
			display: none;
		}
		.edition-count {
			color: var(--text);
			background: none;
			border: 1px solid currentColor;
		}
	}

	/* Taken off the shelf, a book shows its page block: on hover a gilt fore-
	   edge (the ornament metal — silver in the cool palettes) peeks out past
	   the cover's outer edge, behind it. It is wider than it shows so it fills
	   the cover's rounded corners, and it sits on the inline end, so it moves
	   to the left of the cover in a right-to-left locale. Decoration only. */
	.book-card-cover {
		isolation: isolate;
	}
	.book-card-cover::before {
		content: '';
		position: absolute;
		z-index: -1;
		top: 5px;
		bottom: 5px;
		inset-inline-end: -4px;
		width: 1.25rem;
		border-start-end-radius: 6px;
		border-end-end-radius: 6px;
		background: linear-gradient(
			to bottom,
			color-mix(in srgb, var(--ornament) 70%, white),
			var(--ornament) 30%,
			color-mix(in srgb, var(--ornament) 72%, black)
		);
		opacity: 0;
		pointer-events: none;
	}
	.book-card:hover .book-card-cover::before {
		opacity: 1;
	}
	/* And a sweep of light crosses the cover once, like a lamp catching a
	   glossy jacket as it turns (only with motion allowed — see below). */
	.book-card-cover::after {
		content: '';
		position: absolute;
		inset: 0;
		border-radius: var(--radius-card);
		background: linear-gradient(105deg, transparent 38%, rgb(255 255 255 / 0.22) 50%, transparent 62%) no-repeat;
		background-size: 250% 100%;
		background-position: 150% 0;
		opacity: 0;
		pointer-events: none;
	}
	@media print {
		.book-card-cover::before,
		.book-card-cover::after {
			display: none;
		}
	}

	/* Hovering tips the cover a little toward the reader, as if being taken off
	   the shelf — on the card's own rise beat (.book-card), only where there is
	   a real hover (a tap would leave it stuck), mirrored right-to-left, and
	   not at all under reduced motion. */
	@media (hover: hover) and (prefers-reduced-motion: no-preference) {
		.book-card-cover {
			transition: transform var(--duration-fast) ease;
			transform-origin: center bottom;
		}
		.book-card:hover .book-card-cover {
			transform: perspective(700px) rotateY(-9deg);
		}
		:global([dir='rtl']) .book-card:hover .book-card-cover {
			transform: perspective(700px) rotateY(9deg);
		}
		.book-card-cover::before {
			transition: opacity var(--duration-fast);
		}
		.book-card:hover .book-card-cover::after {
			animation: cover-sheen 800ms ease-out;
		}
		:global([dir='rtl']) .book-card:hover .book-card-cover::after {
			animation-direction: reverse;
		}
	}
	@keyframes cover-sheen {
		from {
			opacity: 1;
			background-position: 150% 0;
		}
		to {
			opacity: 1;
			background-position: -50% 0;
		}
	}
</style>
