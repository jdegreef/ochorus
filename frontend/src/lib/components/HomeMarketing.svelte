<script lang="ts">
	import HomeQuestions from '#lib/components/HomeQuestions.svelte';
	import { authorPath } from '#lib/originals.ts';
	import type { CoverBook, CoverFace, TopicCount, HubAudience, PlanSummary } from '#lib/library-public.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import ContinueReading, { hold as continueHold } from '#lib/components/ContinueReading.svelte';
	import ReadingNudge, { hold as nudgeHold } from '#lib/components/ReadingNudge.svelte';
	import TodayCard from '#lib/components/TodayCard.svelte';
	import TonightShelf from '#lib/components/TonightShelf.svelte';
	import type { TonightItem } from '#lib/tonightShelf.ts';
	import DiscoverStrip from '#lib/components/DiscoverStrip.svelte';
	import SeasonShelf from '#lib/components/SeasonShelf.svelte';
	import type { ShelfSeason } from '#lib/seasonShelf.ts';
	import TopicChips from '#lib/components/TopicChips.svelte';
	import NeedFinder from '#lib/components/NeedFinder.svelte';
	import { shownNeeds } from '#lib/needFinder.ts';
	import HomeAudienceHubs from '#lib/components/HomeAudienceHubs.svelte';
	import Portrait from '#lib/components/Portrait.svelte';
	import Fleuron from '#lib/components/Fleuron.svelte';
	import HomePhotoBand from '#lib/components/HomePhotoBand.svelte';
	import { formatLifespan } from '#lib/library-public.ts';
	import SectionHeader from '#lib/components/SectionHeader.svelte';
	import HomePlans from '#lib/components/HomePlans.svelte';
	import HomeSermons from '#lib/components/HomeSermons.svelte';
	import SignupBand from '#lib/components/SignupBand.svelte';
	import HomeIntro from '#lib/components/HomeIntro.svelte';
	import HomeResume, { hold as resumeHold } from '#lib/components/HomeResume.svelte';
	import { currentBook } from '#lib/currentBook.svelte.ts';
	import { onMount } from 'svelte';
	import type { HomeAuthor, HomeSermons as HomeSermonsData } from '#lib/homeShelves.ts';

	/**
	 * The logged-OUT home page: what a first-time visitor and every crawler sees.
	 * It is the prerendered, indexable surface — see the note in `+page.svelte` on
	 * why the baked HTML is always this component, never the dashboard.
	 *
	 * It stays acquisition-first (hero → books → topics → authors), but keeps the
	 * slim `ContinueReading` + `ReadingNudge` resume strip so a RETURNING reader
	 * who has not signed in still lands on their book rather than a fresh pitch.
	 * Both strip blocks render nothing without local reading activity, so a true
	 * first visit is unchanged. The heavier personal blocks (today's plan,
	 * recommendations, favourites) live only on the signed-in dashboard.
	 *
	 * Design #17 ("Home in six sections"): one ground, sections parted by space
	 * alone — no tinted bands — and one heading style, a start-aligned
	 * sentence-case `<SectionHeader>` with no icon. "How Ochorus works" is gone;
	 * the library's figures and the mission paragraph live on /about.
	 */
	interface HomeData {
		hero?: CoverFace[];
		featured: CoverBook[];
		discover?: CoverBook[];
		authors: HomeAuthor[];
		topics?: TopicCount[];
		audiences?: HubAudience[];
		hubCovers?: Partial<Record<HubAudience, CoverFace[]>>;
		/** Absent from a snapshot built before the shelf existed. */
		tonight?: TonightItem[];
		needs?: string[];
		/** This language's library counts, for the hero's numbers line. */
		counts?: { books: number; sermons: number };
		plans?: { picks: PlanSummary[]; total: number };
		sermons?: HomeSermonsData;
		seasons?: Partial<Record<ShelfSeason, CoverBook[]>>;
		weekBook?: { book: CoverBook; hook: string };
	}
	let { data }: { data: HomeData } = $props();

	const featured = $derived<CoverBook[]>(data.discover ?? data.featured);
	const authors = $derived<HomeAuthor[]>(data.authors);
	const topics = $derived<TopicCount[]>(data.topics ?? []);
	// Gated as NeedFinder gates them, so one of the two always draws.
	const needs = $derived(shownNeeds(data.needs ?? []).map((n) => n.id));

	const t = i18n.t;

	// Design #10: a reader with a book open on this device gets "Continue
	// reading" in the hero's place. Decided at mount, from this device's
	// progress — the prerendered page (and hydration) is the newcomer's, and
	// app.html's boot flag hides its hero until then (see the style below).
	// `currentBook` is the store the signed-in hero uses: it knows WHICH book
	// at once and resolves the book itself from the cache or the list. A book
	// it cannot draw once the list has settled (the list failed: offline, the
	// API down) leaves the hero, not a skeleton, in place. `mounted` as well
	// as the key: the store is shared with the dashboard, so before this
	// page's refresh it may still hold another visit's book.
	let mounted = $state(false);
	onMount(() => {
		currentBook.refresh();
		mounted = true;
		return currentBook.watch();
	});
	/** HomeResume has drawn the streak beside the book. */
	let nudged = $state(false);
	const resuming = $derived(
		mounted && !!currentBook.key && (!!currentBook.item || currentBook.pending)
	);
</script>

<!-- Continue reading + streak render ABOVE the acquisition hero: a returning
     reader came back to resume, not to be sold the site again, and leaving
     these under a full-height hero meant scrolling past a pitch they had
     already accepted. Both render nothing until there is reading activity, so
     a first-time visitor still lands on the hero and sees no change.

     Design #10: a reader with a BOOK in progress here does not get the hero
     at all — HomeResume takes its place (the book, its chapter and one
     Resume button; a started plan's day beside it), and the strip under it
     carries the rest of what is in progress, leaving that book out.

     The reordering is `order`, not DOM order, so the page's only <h1> still
     comes before every <h2> in the source — a document that opens on an <h2>
     is a worse outline for anyone navigating by heading. Client-side only
     (this page is prerendered), so the blocks appear at hydration rather than
     in the baked HTML. -->
<div class="flex flex-col">
	<!-- "Continue reading" in the hero's place, and its frame before the app
	     runs: in the baked HTML for everyone, shown only where app.html's boot
	     flag saw a book in progress (`data-home-resume`), until the block
	     fills `.resume` (sibling selector, as `.home-hold` below). Nothing but
	     the block inside `.resume`: whitespace would make it never `:empty`. -->
	<div class="resume">{#if resuming}<HomeResume bind:nudged />{/if}</div>
	<div class="resume-hold">{@render resumeHold()}</div>
	<!-- Hero: what the reader gets, beside a spread of the library's covers,
	     on the page's own ground (HomeIntro). Hidden by the boot flag before
	     mount for a reader the block replaces it for. -->
	{#if !resuming}<div class="intro order-2"><HomeIntro covers={data.hero ?? []} counts={data.counts} /></div>{/if}
	<!-- The strip's space before the app runs, for a reader app.html's boot
	     flag knows is returning: the rest of the page shows at once, below the
	     strip's frame, and the real strip takes the frame's place at mount
	     without moving it. After `.personal`, so CSS can drop the hold the
	     moment `.personal` fills (sibling selector, no :has). In the baked HTML
	     for everyone, shown to no one else (display: none). -->
	<div class="personal order-1"><ContinueReading exclude={resuming ? currentBook.key : undefined} />{#if !(resuming && nudged)}<ReadingNudge />{/if}</div>
	<div class="home-hold order-1">{@render continueHold()}<div class="hold-nudge">{@render nudgeHold()}</div></div>
</div>

<!-- Today (design #20): the day's verse, devotional reading and sermon in
     one card, between the hero and the books. It replaced the three day's
     blocks that sat below the book row (DailyShelf, SermonOfTheDay,
     HomeArticles); the signed-in dashboard keeps those. Client-side — its
     skeleton holds the card's place in the baked HTML. -->
<TodayCard />

<!-- Books -->
<DiscoverStrip books={featured} band="none" belowHero lead={data.weekBook} />

<!-- For this season: the Church year's row, chosen in the browser. -->
<SeasonShelf rows={data.seasons} />

<!-- Tonight, under 20 minutes (idea #27): whole works to finish in one
     sitting, in the evening only. It appears at mount (the clock is the
     reader's), so it sits under the book row — below the first screen on
     every width — where its arrival moves nothing the reader is looking at;
     above the row it would push the books down after first paint. -->
<TonightShelf items={data.tonight ?? []} />

<!-- Everything from here down sits below the first screen on every phone,
     so the browser skips its style and layout until the reader scrolls near
     it (`content-visibility: auto`). On a throttled phone that took the
     first layout pass from ~500 ms to ~320 ms and ~250 ms off the style
     work before first paint (2026-12-20): the long tasks a tap waits behind
     (INP). Its content stays in the DOM, so links, find-in-page, #questions
     and the FAQ JSON-LD are untouched. -->
<div class="home-lower">
<!-- The house's printer's ornament between the page's halves (homepage
     beauty #15): the books above, the ways in below. -->
<div class="home-break" aria-hidden="true"><Fleuron /></div>

<!-- Create-an-account band. Five bands run behind one component (four A/B
     arms + a progress-targeted one); it self-gates on `auth.enabled`, so it
     stays hidden where accounts don't work and never bakes into the
     prerendered HTML. See SignupBand. -->
<SignupBand books={featured} />

<!-- Topics, by situation: "What do you need today?" — chips that open three
     picks from a topic shelf, its header linking to all of them. It takes the
     topic row's slot rather than adding a section (design #17 trimmed the page
     on purpose): both are the page's one way into /topics, and a visitor from
     a search arrives with a need more often than a subject. A language whose
     shelves answer fewer than three situations keeps the eight topic names. -->
{#if needs.length}
	<NeedFinder {needs} />
{:else}
	<TopicChips {topics} quiet />
{/if}

<!-- Reading plans (design review 2026-11, #21): after the need finder, whose
     picks already offer one plan per situation — here, three to start. -->
<HomePlans plans={data.plans?.picks ?? []} total={data.plans?.total ?? 0} />

<!-- Sermons (design review 2026-11, #24): three under three tabs, each with
     Listen. Before the young readers' hubs, after the plans. -->
<HomeSermons sermons={data.sermons} />

<div class="home-break" aria-hidden="true"><Fleuron /></div>

<!-- For young readers and teens — the hubs this language has — and, where the
     "Ochorus for …" pages are written, every group page: "Who Ochorus is for". -->
<HomeAudienceHubs audiences={data.audiences ?? []} covers={data.hubCovers} />

<!-- Authors: a row of faces with the name and dates under each, on the page's
     one night band (homepage beauty #8, #10): five thousand pixels of the same
     paper had nothing to mark their middle, and black-and-white portraits look
     their best on ink. Each face in the author page's gold keyline mat
     (#10173), so photographs from four centuries read as one set. Hidden when
     the shelf is empty, same reason as the book row. -->
{#if authors.length}
	<div class="night-band">
		<section class="page-col px-5 pt-14">
			<SectionHeader
				title={t('home.authorsTitle')}
				href={localizeHref('/biographies')}
				linkText={t('home.allBiographies')}
			/>
			<ul class="grid grid-cols-4 gap-x-3 gap-y-6 lg:grid-cols-8">
				{#each authors as author (author.slug)}
					{@const years = formatLifespan(author.birth_year, author.death_year, t('common.bornPrefix'))}
					<li>
						<a
							href={localizeHref(authorPath(author.slug))}
							class="group flex flex-col items-center gap-2.5 text-center hover:no-underline"
						>
							<Portrait
								slug={author.slug}
								name={author.name}
								url={author.photo_url}
								px={96}
								tone="hover"
								decorative
								initialsClass="text-h3"
								class="night-face aspect-square h-auto w-full max-w-[4.5rem] sm:max-w-24"
							/>
							<!-- Two lines at most. A phone's column can be ~70px (360px
							     screen) and the narrowest page width leaves ~80px at eight
							     a row, so the face shrinks to its cell (`w-full`, capped)
							     and a long single name ("Wigglesworth") breaks rather than
							     running into its neighbour. -->
							<span
								class="night-name line-clamp-2 w-full break-words text-small font-medium hyphens-auto"
								>{author.name}</span
							>
							{#if years}<span class="night-years">{years}</span>{/if}
						</a>
					</li>
				{/each}
			</ul>
		</section>
	</div>
{/if}

<!-- What an answer engine is asked about the site, answered here (and as
     FAQPage JSON-LD): what Ochorus is, that it is free, which languages. -->
<HomeQuestions />

<!-- Readers holding the books (homepage beauty #7): the page's one living
     face, and the ministry behind the library. -->
<HomePhotoBand />

<!-- The leader behind the reader now has the "Who Ochorus is for" section
     (HomeAudienceHubs) and the hero's line (HomeHeroFor); the page ends on
     the photo band. -->
<div class="pb-20" aria-hidden="true"></div>
</div>

<style>
	/* See the comment on the wrapper. `auto` remembers the real height once
	   it has been laid out, so the guess only sizes the scrollbar before then. */
	.home-lower {
		content-visibility: auto;
		contain-intrinsic-size: auto 5000px;
	}

	/* A break between the page's halves: the ornament centred on its own. */
	.home-break {
		display: flex;
		justify-content: center;
		padding-block-start: 3.5rem;
	}
	/* The authors' faces on the night band: a thin mat of the band's own
	   ground edged in the ornament gold, as the author page's print is. */
	.night-band :global(.night-face) {
		padding: 3px;
		background: var(--bg);
		border: 1px solid color-mix(in srgb, var(--ornament) 70%, transparent);
	}
	.night-name {
		color: var(--text);
	}
	.night-band a:hover .night-name,
	.night-band a:focus-visible .night-name {
		color: var(--accent);
	}
	/* The writer's dates in the display face's old-style figures. */
	.night-years {
		margin-block-start: -0.35rem;
		font-family: var(--font-display);
		font-size: var(--fs-small);
		font-variant-numeric: oldstyle-nums;
		color: var(--muted);
	}
	/*
	 * The strip only exists for a returning reader: both blocks inside render
	 * nothing when there is no reading activity, leaving a wrapper whose only
	 * children are Svelte's anchor comments — which is `:empty` per the spec.
	 * So the closing rule and the space above the hero come and go with the
	 * content, and a first visit is exactly the page it was before.
	 */
	.personal:not(:empty),
	.home-hold {
		padding-bottom: 3.5rem;
		border-bottom: 1px solid var(--border);
	}
	/* The boot flag only names a returning reader when the strip will draw
	   something, so the hold is the strip's whole box, rule and all. */
	.home-hold {
		display: none;
	}
	/* Gone in the same frame the strip draws (`.personal` no longer empty),
	   not a frame later at `data-home-ready`, or that frame shows both. */
	:global(html[data-home-for='reader']:not([data-home-ready])) .personal:empty + .home-hold {
		display: block;
	}
	/* With a book open and no plan, the streak sits beside the book (HomeResume),
	   so its row is not held here, nor the strip at all when it is empty too. */
	:global(html[data-home-resume]:not([data-home-plan])) .hold-nudge,
	:global(html[data-home-resume][data-home-cards='0']:not([data-home-plan]):not([data-home-ready]))
		.personal:empty
		+ .home-hold {
		display: none;
	}
	/* Design #10's swap, before the app runs: the hero hidden and the block's
	   frame in its place, for a reader the boot flag saw a book open for. */
	.resume-hold {
		display: none;
	}
	/* If the app never says it is ready (a script error, a chunk that will
	   not load), the hero comes back after 3 s, as the member's page is
	   revealed (app.css home-reveal), instead of staying a skeleton. */
	:global(html[data-home-resume]:not([data-home-ready])) .resume:empty + .resume-hold {
		display: block;
		animation: resume-hold-end 0s 3s forwards;
	}
	/* Folded rather than display: none — an element that is display: none runs
	   no animation, so it could not come back on its own. */
	:global(html[data-home-resume]:not([data-home-ready])) .intro {
		height: 0;
		overflow: hidden;
		visibility: hidden;
		animation: resume-intro-back 0s 3s forwards;
	}
	@keyframes resume-hold-end {
		to {
			display: none;
		}
	}
	@keyframes resume-intro-back {
		to {
			height: auto;
			overflow: visible;
			visibility: visible;
		}
	}
</style>
