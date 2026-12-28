<script lang="ts">
	import type { CoverBook, TopicCount } from '#lib/library-public.ts';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { auth } from '#lib/auth.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { hasStarted, readerActivity } from '#lib/readerActivity.ts';
	import { welcome } from '#lib/welcome.svelte.ts';
	import { currentBook } from '#lib/currentBook.svelte.ts';
	import { greetingName } from '#lib/greeting.ts';
	import ContinueReading from '#lib/components/ContinueReading.svelte';
	import OnboardingCard from '#lib/components/OnboardingCard.svelte';
	import WelcomeProgress from '#lib/components/WelcomeProgress.svelte';
	import WelcomePalette from '#lib/components/WelcomePalette.svelte';
	import DashboardStats from '#lib/components/DashboardStats.svelte';
	import DashPlans from '#lib/components/DashPlans.svelte';
	import RecommendedNext from '#lib/components/RecommendedNext.svelte';
	import FavoritesShelf from '#lib/components/FavoritesShelf.svelte';
	import DailyShelf from '#lib/components/DailyShelf.svelte';
	import TonightShelf from '#lib/components/TonightShelf.svelte';
	import type { TonightItem } from '#lib/tonightShelf.ts';
	import SermonOfTheDay from '#lib/components/SermonOfTheDay.svelte';
	import HomeHighlight from '#lib/components/HomeHighlight.svelte';
	import HomeArticles from '#lib/components/HomeArticles.svelte';
	import DiscoverStrip from '#lib/components/DiscoverStrip.svelte';
	import SeasonShelf from '#lib/components/SeasonShelf.svelte';
	import type { ShelfSeason } from '#lib/seasonShelf.ts';
	import TopicChips from '#lib/components/TopicChips.svelte';
	import HomeHero from '#lib/components/HomeHero.svelte';
	import OnThisDay from '#lib/components/OnThisDay.svelte';
	import HomeQuote from '#lib/components/HomeQuote.svelte';
	import HomeYear from '#lib/components/HomeYear.svelte';

	/**
	 * The signed-in home: a reading dashboard, not an acquisition page. Rendered
	 * only client-side, only for a signed-in user (see the branch in
	 * `+page.svelte`), so it never touches the prerendered HTML the crawlers get.
	 *
	 * Personal-first order: resume where they left off, then their streak, plan,
	 * recommendations and favourites — the marketing hero, mission and author
	 * roster stay on the logged-out page. Discovery still trails the personal
	 * blocks so a reader with no history yet has somewhere to start; each block
	 * self-hides when it has nothing to show.
	 */
	// The dashboard never shows the author roster (that lives on the marketing
	// page), so it takes a narrower slice of the page data than HomeMarketing.
	interface HomeData {
		featured: CoverBook[];
		topics?: TopicCount[];
		tonight?: TonightItem[];
		seasons?: Partial<Record<ShelfSeason, CoverBook[]>>;
	}
	let { data }: { data: HomeData } = $props();

	const featured = $derived<CoverBook[]>(data.featured);
	const topics = $derived<TopicCount[]>(data.topics ?? []);

	// The reader's first name (or their email's local part — never the full
	// address); HomeHero greets it for the time of their day. The stored
	// session's until the restored one lands: the page draws before it does.
	const name = $derived(greetingName(auth.displayName, auth.expectedUser?.email));

	// Every sign-up path (password, emailed code, Google) ends on this page, so
	// this is where a brand-new account is sent on to /welcome — once, and only
	// from home: a reader who signed up over a book stays on the book until they
	// next come home. `pagePending` is set by the fresh sign-in (auth) or read
	// back from storage here. A reader who has already started reading by then
	// has found their way in, so the welcome is settled without the detour.
	onMount(() => welcome.init());

	// The book the reader is in, decided once here for the hero (its resume
	// point) and the strip (which leaves it out). Resolved at creation from the
	// cache — this component renders client-side only — so the hero's first
	// paint is already theirs.
	currentBook.refresh();
	onMount(() => currentBook.watch());
	$effect(() => {
		if (!welcome.pagePending) return;
		if (hasStarted(readerActivity(getLang()))) welcome.pageSeen();
		else goto(localizeHref('/welcome'), { replace: true });
	});
</script>

<!-- The greeting over the painting of the book they're reading. -->
<HomeHero current={currentBook.item} {name} />

<!-- Everything under the hero: one rhythm and one entrance (.home-dash). -->
<div class="home-dash">

<!-- Just signed up: choose the colours of your library (once; see WelcomePalette).
     Held back while the /welcome page is still owed, so the card doesn't flash
     on the way there; it greets the reader on their next visit home instead. -->
{#if !welcome.pagePending}
	<WelcomePalette />
{/if}

<!-- Brand-new signed-in reader with nothing yet: a warm start, not empty blocks.
     Self-hides the moment there's any reading, favourite or plan. -->
<OnboardingCard />

<!-- Seen /welcome but not finished its checklist: keep the next step one tap
     away (self-hides when done, hidden, or while OnboardingCard is up). -->
<WelcomeProgress />

<!-- A writer of the library born, or gone home, on this day: a candle and a
     way to their page (self-hides on the days that are nobody's). -->
<OnThisDay />

<!-- Resume first: the one thing a returning reader most likely came back to do.
     The current book is already the hero's resume point, so the strip carries
     the rest of what's in progress (and hides when that is nothing). -->
<div class="section-band" data-section="books">
	<ContinueReading exclude={currentBook.key} />
</div>

<!-- Streak, weekly goal, reading calendar and totals — self-hides until there's
     activity to show (replaces the compact ReadingNudge on the dashboard). On a
     parchment band, which collapses with it. -->
<div class="page-band">
	<DashboardStats />
	<!-- One of the reader's own highlights, a new one each day, beside this
	     year's finished covers — on the same parchment, side by side where both
	     show (.dash-pair). -->
	<div class="dash-pair page-col px-5">
		<HomeHighlight />
		<HomeYear />
	</div>
</div>

<!-- Today's plan day as a feature card beside the reader's other plans: one
     section, one heading (DashPlans). -->
<div class="section-band" data-section="plans">
	<DashPlans />
</div>

<!-- Tonight, under 20 minutes: whole works to finish in one sitting —
     evening only, so in the day this is the devotionals' place. -->
<TonightShelf items={data.tonight ?? []} />

<!-- Today in the devotionals: each dated devotional's entry for today. -->
<DailyShelf />

<!-- Today's word: a line from the library over a painting (English only),
     beside the sermon of the day as the pulpit band (its outline fills the
     column), the two standing one height (.dash-pair.even). -->
<div class="section-band" data-section="sermons">
	<div class="dash-pair even page-col px-5">
		<HomeQuote />
		<SermonOfTheDay band reserve section />
	</div>
</div>

<!-- Personalised discovery — self-hides until there is history to score against -->
<RecommendedNext />

<!-- Saved items -->
<FavoritesShelf />

<!-- Generic discovery for a reader with little history yet (RecommendedNext
     above self-hides without one). Same six-book strip as the logged-out page. -->
<!-- For this season: the Church year's row (Advent, Christmas, Lent, Easter,
     Pentecost), none in Ordinary Time. -->
<SeasonShelf rows={data.seasons} />

<DiscoverStrip books={featured} />

<!-- Eight articles for today — turns over daily; renders nothing in a language
     with fewer than eight articles. -->
<div class="page-band">
	<HomeArticles />
</div>

<!-- Browse by topic — the last block on the dashboard; its band carries the
     trailing bottom padding. -->
<div class="section-band" data-section="topics">
	<TopicChips {topics} />
</div>
</div>

<style>
	/* The dashboard's layout rules, moved out of app.css: they only ever match
	   inside this component, so the site-wide sheet stays smaller (INP).
	   :global keeps selectors and specificity as they were (the .page-col /
	   .page-band / .section-band they refine stay in app.css). */
	:global {
		/* THE DASHBOARD'S PAIRS. Two home sections side by side where there is room
		   (two columns of at least 26rem: from about lg up), stacked below. Each
		   section keeps its own markup — a `page-col px-5` section — and the pair
		   takes its column and gutter instead, so nothing inside has to know. A
		   section that renders nothing simply leaves the other the whole width:
		   auto-fit collapses the empty track. */
		.dash-pair {
			display: grid;
			grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr));
			column-gap: 2rem;
			align-items: start;
		}
		.dash-pair > .page-col {
			width: auto;
			margin-inline-start: 0;
			padding-inline: 0;
		}
		/* A pair that stands one height: each card fills its stretched cell. */
		.dash-pair.even {
			align-items: stretch;
		}
		.dash-pair.even > .page-col > * {
			height: 100%;
		}
		.dash-pair:not(:has(> *)) {
			display: none;
		}
		/* THE DASHBOARD'S RHYTHM. Under the signed-in home's hero, every section
		   stands 2.5rem below the last rather than each component's own 3.5rem
		   (pt-14), so the page reads as one composed column, not a stack of
		   separate pages. Scoped here, not changed in the components, which also
		   serve the signed-out home and other pages at their own spacing.

		   And each section fades in as it scrolls into view — opacity only, never a
		   transform, because a transform would make the page column a containing
		   block for anything `position: fixed` inside it (see .page-col). Pure CSS
		   on a scroll timeline, so it costs nothing where unsupported (the section
		   is simply there) and is off under reduced motion. */
		.home-dash section.page-col {
			padding-top: 2.5rem;
		}
		@supports (animation-timeline: view()) {
			@media (prefers-reduced-motion: no-preference) {
				.home-dash section.page-col {
					animation: dash-arrive linear both;
					animation-timeline: view();
					animation-range: entry 0% entry 45%;
				}
			}
		}
		@keyframes dash-arrive {
			from {
				opacity: 0.4;
			}
		}
		/* The home hero's band rule above, kept under the dashboard's wrapper: the
		   first band below the hero meets it with no strip of bare page between —
		   the first child that rendered a section, since a band whose section hid
		   itself is still in the DOM (display: none). */
		.home-hero + .home-dash > :is(.page-band, .section-band):nth-child(1 of :has(section)) {
			margin-block-start: 0;
		}
		/* A PHONE'S BANDS MEET. Each band's 3.5rem foot, the next band's 3.5rem
		   head and the section's own 2.5rem top stacked to ~150px of nothing
		   between two cards (the streak card and Today's reading), with a strip
		   of bare page halfway that read as a rule — as if the page had stopped
		   loading. On a phone the bands abut, the colour change is the divide,
		   and each keeps a short foot: the gap between two cards is the foot
		   plus the section's top. A wide screen keeps the bare strip, where it
		   reads as the margin between chapters. A plain section (On this day,
		   the daily shelf) keeps that short foot itself above a band, so its
		   last card never sits on the band's coloured edge. The last band that
		   rendered (Topics; a hidden band stays in the DOM) keeps its full foot: it is the page's tail above the footer,
		   not a gap between two cards. */
		@media (max-width: 639.98px) {
			.home-dash > :is(.page-band, .section-band, .night-band) {
				margin-block-start: 0;
			}
			.home-dash > :is(.page-band, .section-band, .night-band):not(:nth-last-child(1 of :has(section))) {
				padding-block-end: 1.5rem;
			}
			.home-dash > :not(.page-band, .section-band, .night-band):has(+ :is(.page-band, .section-band, .night-band):has(section)) {
				margin-block-end: 1.5rem;
			}
		}
	}
</style>
