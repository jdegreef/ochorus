<script lang="ts">
	import type { CoverBook } from '#lib/library-public.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import BookCard from '#lib/components/BookCard.svelte';
	import SectionHeader from '#lib/components/SectionHeader.svelte';
	import BookCover from '#lib/components/BookCover.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import { contentLang } from '#lib/reading.ts';

	/**
	 * The "Discover your next book" six-book strip, shared by the logged-out home
	 * and the signed-in dashboard so the two can't drift. Hidden when empty, like
	 * the topics row: if the shelf failed to load (see the note in +page.ts) a
	 * bare heading over an empty grid reads as "Ochorus has no books", where
	 * showing nothing simply reads as a shorter page.
	 *
	 * On the signed-in dashboard it sits on the page's one night band (app.css,
	 * .night-band): six covers are the most colourful thing the page has, and
	 * they look their best on a dark ground. The band re-declares the theme
	 * tokens, so BookCard and the header draw in its night palette with no
	 * variant of their own; its heading wears the Books icon, like the
	 * dashboard's other shelves. The logged-out home asks for `band="none"`
	 * instead — one ground with sections parted by space, every heading there a
	 * plain start-aligned `<h2>` with no icon (design #17).
	 *
	 * `belowHero`: the logged-out home's hero fans out its own covers above
	 * this shelf, one of them fetched at high priority, and pushes the row well
	 * below the first screen — so here no cover is fetched high or eagerly.
	 */
	let {
		books,
		band = 'night',
		belowHero = false,
		title = '',
		href = '/books',
		linkText = '',
		lead
	}: {
		books: CoverBook[];
		band?: 'night' | 'none';
		belowHero?: boolean;
		/** Another shelf in the same shape ("For this season"): its own heading and link. */
		title?: string;
		href?: string;
		linkText?: string;
		/** The week's book (homepage beauty #18), set large with its one line
		 *  above the row on the logged-out home: six covers of one size gave
		 *  the eye nowhere to land. Its own block over the row, not the row's
		 *  first card made big — that read as a layout bug (design review #1). */
		lead?: { book: CoverBook; hook: string };
	} = $props();

	const t = i18n.t;

	// The phone rail's position, as dots under it (design review 2026-11, #15):
	// with two covers and a sliver showing, nothing said there were six. Only
	// the phone layout scrolls; from 640px the row is a grid and the dots hide.
	let rail = $state<HTMLDivElement>();
	let at = $state(0);
	// One card plus the gap, measured on the first scroll rather than on
	// every scroll event (the rail only scrolls at phone widths, where it is
	// fixed for the life of the page bar a rotation, which re-measures).
	let step = 0;
	function onRailScroll() {
		if (!rail) return;
		if (!step) {
			const first = rail.firstElementChild as HTMLElement | null;
			step = first ? first.offsetWidth + parseFloat(getComputedStyle(rail).columnGap || '0') : 1;
		}
		const x = Math.abs(rail.scrollLeft);
		const max = books.length - 1;
		// At the far end the last card can't snap to the start, so count it.
		at = x && x + rail.clientWidth >= rail.scrollWidth - 2 ? max : Math.min(max, Math.round(x / step));
	}
</script>

<svelte:window onresize={() => (step = 0)} />

{#snippet shelf()}
	<section class="page-col px-5 pt-14">
		<SectionHeader
			section={band === 'night' ? 'books' : undefined}
			title={title || t('home.discoverNext')}
			href={localizeHref(href)}
			linkText={linkText || t('home.allBooks')}
		/>
		{#if lead}
			<a class="week-lead" href={localizeHref(`/books/${lead.book.slug}`)}>
				<span class="week-cover"><BookCover book={lead.book} /></span>
				<span class="min-w-0">
					<span class="eyebrow block text-accent">{t('originals.pathWeek')}</span>
					<span class="week-title mt-1 block" lang={contentLang(lead.book.language) || undefined} dir="auto"
						>{lead.book.title}</span
					>
					<span class="block text-small text-muted">{lead.book.author.name}</span>
					<span class="week-hook mt-2 block" lang={contentLang(lead.book.language) || undefined} dir="auto"
						>{lead.hook}</span
					>
					<span class="mt-3 inline-block text-small font-semibold text-accent">{t('book.beginReading')}&nbsp;<Arrow /></span>
				</span>
			</a>
		{/if}
		<!-- Its own layout rather than .book-grid (whose open-shelf ramp passes
		     through five columns and would strand a sixth card):
		       phone  — a rail that scrolls sideways, the third cover peeking
		                at the edge so it reads as "there is more this way"
		                rather than a tall stack of six;
		       tablet — three across, two rows;
		       desktop — one even row of six. (The first book used to be set
		                large, as a magazine leads with its pick; beside five
		                small tinted cards it read as a layout bug — design
		                review #1.) -->
		<div class="discover-rail" bind:this={rail} onscroll={onRailScroll}>
			{#each books as book, i (book.slug)}
				<!-- The first row starts above the fold at every breakpoint; three
				     covers the common cases without eagerly loading a shelf
				     nobody has scrolled to. Only the first is fetched HIGH: it is
				     the likeliest LCP of an even row (none is, under the home hero:
				     `belowHero`) — on a phone the row starts
				     at the very foot of the first screen (y≈800 of 844,
				     measured), where three high fetches only raced the fonts. -->
				<BookCard {book} showAuthor showLength={band === 'none'} priority={!belowHero && i === 0} eager={!belowHero && i < 3} />
			{/each}
		</div>
		{#if books.length > 2}
			<!-- Decoration: each card is already a link the keyboard reaches. -->
			<div class="rail-dots" aria-hidden="true">
				{#each books as book, i (book.slug)}
					<span class:on={i === at}></span>
				{/each}
			</div>
		{/if}
	</section>
{/snippet}

{#if books.length}
	{#if band === 'night'}
		<div class="night-band">{@render shelf()}</div>
	{:else}
		{@render shelf()}
	{/if}
{/if}

<style>
	/* The week's book: its cover twice a card's size, the words beside it, on
	   the page's own ground, above the row it leads. */
	.week-lead {
		display: grid;
		grid-template-columns: 7rem minmax(0, 1fr);
		gap: 1.25rem;
		align-items: center;
		max-width: 44rem;
		margin-block-end: 1.75rem;
		color: var(--text);
		text-decoration: none;
	}
	@media (min-width: 40rem) {
		.week-lead {
			grid-template-columns: 9.5rem minmax(0, 1fr);
			gap: 1.75rem;
		}
	}
	.week-cover {
		display: block;
		border-radius: var(--radius-sm);
		box-shadow: var(--shadow-card);
		transition: transform var(--duration-fast);
	}
	.week-lead:hover .week-cover {
		transform: translateY(-2px);
	}
	.week-title {
		font-family: var(--font-display);
		font-size: var(--fs-h2);
		font-weight: 600;
		line-height: 1.15;
		transition: color var(--duration-fast);
	}
	.week-lead:hover .week-title,
	.week-lead:focus-visible .week-title {
		color: var(--accent);
	}
	.week-hook {
		font-family: var(--font-display);
		font-size: var(--fs-body);
		line-height: 1.5;
		max-width: 52ch;
	}
	@media (prefers-reduced-motion: reduce) {
		.week-cover,
		.week-title {
			transition: none;
		}
		.week-lead:hover .week-cover {
			transform: none;
		}
	}
	.discover-rail {
		display: grid;
		grid-auto-flow: column;
		/* Two covers and a third peeking a good way in, so the rail reads as
		   "more this way" (#15). */
		grid-auto-columns: 38%;
		gap: 1rem;
		/* Bleed to the screen edge so a card slides off it, not off the
		   column's padding; the padding brings the first card back in line. */
		margin-inline: -1.25rem;
		padding-inline: 1.25rem;
		scroll-padding-inline: 1.25rem;
		/* Room for the cards' hover lift and shadow inside the scroller. */
		padding-block: 0.25rem 0.75rem;
		overflow-x: auto;
		scroll-snap-type: x mandatory;
		scrollbar-width: none;
	}
	.discover-rail::-webkit-scrollbar {
		display: none;
	}
	.discover-rail > :global(*) {
		scroll-snap-align: start;
	}
	.rail-dots {
		display: flex;
		justify-content: center;
		gap: 0.375rem;
		margin-block-start: 0.25rem;
	}
	.rail-dots span {
		width: 0.375rem;
		height: 0.375rem;
		border-radius: var(--radius-pill);
		background: var(--border-strong);
		transition: width var(--duration-fast);
	}
	.rail-dots span.on {
		width: 1.125rem;
		background: var(--accent);
	}
	@media (min-width: 640px) {
		.rail-dots {
			display: none;
		}
		.discover-rail {
			grid-auto-flow: row;
			grid-template-columns: repeat(3, minmax(0, 1fr));
			row-gap: 1.5rem;
			margin-inline: 0;
			padding-inline: 0;
			padding-block: 0;
			overflow: visible;
		}
	}
	@media (min-width: 1024px) {
		.discover-rail {
			grid-template-columns: repeat(6, minmax(0, 1fr));
		}
	}
	/* Print lays the six out flat rather than as a clipped rail. */
	@media print {
		.rail-dots {
			display: none;
		}
		.discover-rail {
			grid-auto-flow: row;
			grid-template-columns: repeat(3, minmax(0, 1fr));
			margin-inline: 0;
			padding-inline: 0;
			overflow: visible;
		}
	}
</style>
