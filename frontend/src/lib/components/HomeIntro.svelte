<script lang="ts">
	import { goto } from '$app/navigation';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { searchHref } from '#lib/searchState.ts';
	import { toBookTile, type CoverFace, SEARCH_MAX_CHARS } from '#lib/library-public.ts';
	import { coverVariants, isArtCover } from '#lib/coverArt.ts';
	import { isPaleGround } from '#lib/groundBars.ts';
	import { assetUrl } from '#lib/assetUrl.ts';
	import { heroTitleLines, countsLedger } from '#lib/homeHero.ts';
	import CoverStrip from '#lib/components/CoverStrip.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import HomeHeroFor from '#lib/components/HomeHeroFor.svelte';
	import { lang } from '#lib/lang.svelte.ts';
	import { footerLocales } from '#lib/footerLocales.ts';
	import { isUnmodifiedPrimaryClick } from '#lib/plainClick.ts';
	import { heroSearch } from '#lib/heroSearch.svelte.ts';
	import { localizeHref as localeHome, getTextDirection, type locales } from '#lib/paraglide/runtime.js';
	import { onMount } from 'svelte';
	import { LISTEN_ENABLED } from '#lib/listenFlag.ts';

	/**
	 * The logged-out home's hero (HomeMarketing): what the reader gets, said
	 * in one line, beside three of the library's own covers — design review
	 * #5 — whole, so each title reads, and each a link to its book. One
	 * search field, the languages under it, one solid "Browse the Library",
	 * today's reading as a text link, then the library's counts over the
	 * muted trust line (design review 2026-11, #3–#6).
	 *
	 * The covers sit at the inline end on a wide screen, over the middle
	 * cover's own painting washed into the paper (homepage beauty #1), and
	 * between the headline and the search below that — small on a phone, where
	 * the tagline steps aside to pay for them so the Today card still starts in
	 * the first screen (#3; design review 2026-11, #30 had left them out). They come from the build's home snapshot (`hero`,
	 * `#lib/homeShelves`), so the prerendered HTML and its hydration draw the
	 * same three and no extra request is made for them.
	 */
	let {
		covers,
		counts = { books: 0, sermons: 0 }
	}: { covers: CoverFace[]; counts?: { books: number; sermons: number } } = $props();
	const t = i18n.t;

	// Three make the spread; a language with fewer painted books gets the
	// deck (the snapshot holds exactly what shows).
	const tiles = $derived(covers.map(toBookTile));

	// Search → the full search page. Progressive enhancement: the form is a
	// real GET to /search (works with no JS); with JS we intercept and navigate
	// client-side so it stays in the SPA.
	let query = $state('');
	// The reader's own language and a "Languages" pill with a globe (a bare
	// "+13" didn't say languages to the visitor who needs it most — site review,
	// 2 Dec 2026); the rest open on tap. Thirteen
	// pills took four rows on a phone and pushed the library button and the
	// Today card out of the first screen; on a wide screen their three rows were
	// the heaviest thing in the hero, outweighing the search and the one button
	// (homepage beauty #4), so every width now opens on the one line.
	let allLanguages = $state(false);
	function submitSearch(e: Event) {
		e.preventDefault();
		goto(localizeHref(searchHref(query)));
	}

	const trust = [t('home.proofFree'), t('home.proofNoAds'), LISTEN_ENABLED ? t('home.proofOffline') : t('home.proofOfflineRead')];

	// "In your language", shown rather than claimed (design review 2026-11,
	// #3): the languages the footer's switcher offers — the advertised ones
	// plus the reader's own, the one rule the sitemap and hreflang use too —
	// each in its own script, right under the search. Same switch as the
	// footer: lang.choose(), so the choice outranks a synced profile locale.
	const languages = $derived(footerLocales(lang.available, lang.current));

	// The library's breadth as numbers (#6): this language's own counts from
	// the build's snapshot, in the share card's words. Hidden where the
	// snapshot came back empty (offline), rather than claiming "0 books".
	// The headline broken where its sense breaks, at the first comma (#13):
	// "Classic Christian books, / free to read in your language" rather than a
	// line that opens on "books,". One line where the title has no comma.
	const heroTitle = $derived(t('home.heroTitle'));
	const titleLines = $derived(heroTitleLines(heroTitle));
	// The space the title had at its break, kept: none after Japanese "、".
	const titleGap = $derived(heroTitle.startsWith(`${titleLines[0]} `) ? ' ' : '');

	// The painting behind the hero (#1): the middle cover's own ground, a
	// wordless painting, washed into the page's paper from the inline end. Only
	// over a painting — a plate has nothing to show at that size — and, as the
	// signed-in hero's band (HomeHero), not over a pale one: it would whiten
	// the words in front.
	const wash = $derived.by(() => {
		const url = tiles[1]?.cover_url;
		if (!isArtCover(url) || isPaleGround(url)) return '';
		const file = coverVariants(url).at(-1);
		return file ? assetUrl(file) : '';
	});

	// The counts as a small ledger (#17): each number in the display face over
	// its word. A language whose wording wraps the number in words on both
	// sides (ja "本{books}冊") keeps the one line.
	const ledger = $derived(
		counts.books
			? countsLedger(t('home.shareCounts'), {
					books: counts.books.toLocaleString(lang.current),
					sermons: counts.sermons.toLocaleString(lang.current),
					languages: languages.length.toLocaleString(lang.current)
				})
			: null
	);
	const countsLine = $derived(
		counts.books
			? t('home.shareCounts')
					.replace('{books}', counts.books.toLocaleString(lang.current))
					.replace('{sermons}', counts.sermons.toLocaleString(lang.current))
					.replace('{languages}', languages.length.toLocaleString(lang.current))
			: ''
	);

	// While this field is on screen the header's search pill hides (#5): two
	// search boxes 150px apart read as two different searches. "On screen"
	// starts below the sticky nav bar, which covers the field as it scrolls
	// away; and a hero the boot flag holds hidden (a signed-in reader's page
	// before the dashboard mounts, app.css) is not on screen at all.
	let form: HTMLFormElement;
	onMount(() => {
		const bar = document.querySelector('nav.appnav')?.getBoundingClientRect().height ?? 0;
		const io = new IntersectionObserver(
			([e]) =>
				(heroSearch.visible =
					e.isIntersecting && (form.checkVisibility?.({ visibilityProperty: true }) ?? true)),
			{ rootMargin: `-${Math.round(bar)}px 0px 0px 0px` }
		);
		io.observe(form);
		return () => {
			io.disconnect();
			heroSearch.visible = false;
		};
	});
</script>

<section class="hero relative pt-8 sm:pt-16">
	{#if wash}
		<!-- Decorative: the covers in front name the books. Shown from 768px only,
		     so a phone never fetches it. -->
		<div class="hero-wash" aria-hidden="true" style="background-image: url('{wash}')"></div>
	{/if}
	<div class="page-col relative px-5">
	<div class="intro">
		<div class="intro-head min-w-0">
			<h1 class="text-display mb-4 max-w-2xl">
				{#each titleLines as line, i (i)}{#if i}{titleGap}{/if}<span class="title-line">{line}</span>{/each}
			</h1>
			<p class="mb-6 max-w-lg text-body text-muted max-sm:hidden">{t('home.heroTagline')}</p>
		</div>
		{#if tiles.length}
			<!-- The covers are a picture of the library and a way into it: each
			     links to its own book, labelled with its title and author. -->
			<div class="intro-fan">
				<CoverStrip covers={tiles} size="spread" priority />
			</div>
		{/if}
		<div class="intro-rest min-w-0">
			<form
				bind:this={form}
				onsubmit={submitSearch}
				method="GET"
				action={localizeHref('/search')}
				role="search"
				class="mb-5 flex max-w-lg items-center rounded-full border border-border-strong bg-surface py-1 pe-1 ps-4 shadow-sm focus-within:border-accent"
			>
				<!-- The pill is the field (the input inside is bare), so it wears
				     .field's --border-strong edge like the nav search. The glass at
				     its end is the submit: one field, no second "Search" button
				     beside the one primary below. -->
				<input
					bind:value={query}
					name="q"
					type="search"
					maxlength={SEARCH_MAX_CHARS}
					enterkeyhint="search"
					placeholder={t('search.placeholder')}
					aria-label={t('nav.search')}
					class="min-w-0 flex-1 bg-transparent py-1 text-body text-text placeholder:text-muted focus-visible:-outline-offset-2 max-sm:placeholder:text-small"
				/>
				<button type="submit" class="btn btn-icon shrink-0 rounded-full text-muted hover:text-accent" aria-label={t('nav.search')}>
					<Icon name="search" size={20} />
				</button>
			</form>
			{#if languages.length > 1}
				<nav class="mb-6 flex max-w-lg flex-wrap items-center gap-2" aria-label={t('nav.language')}>
					{#each languages as l (l.code)}
						<a
							href={localeHome('/', { locale: l.code as (typeof locales)[number] })}
							class="lang-pill"
							class:lang-rest={l.code !== lang.current && !allLanguages}
							aria-current={l.code === lang.current ? 'true' : undefined}
							lang={l.code}
							dir={getTextDirection(l.code)}
							onclick={(e) => {
								if (!isUnmodifiedPrimaryClick(e)) return;
								e.preventDefault();
								lang.choose(l.code);
							}}>{l.native_name}</a
						>
					{/each}
					{#if !allLanguages}
						<button
							type="button"
							class="lang-pill lang-more"
							aria-expanded="false"
							onclick={() => (allLanguages = true)}
							><Icon name="globe" size={16} />{t('footer.languages')}</button
						>
					{/if}
				</nav>
			{/if}
			<!-- The one primary on the view, named for where it goes (#4): the
			     library. Today's reading is the second way in — the Today card
			     just below, not /today, which a language with no devotionals
			     leaves empty (TodayCard drops its own link there for the same
			     reason). About lives in the footer, out of the reading path. -->
			<div class="flex flex-wrap items-center gap-x-6 gap-y-3">
				<a href={localizeHref('/books')} class="btn btn-primary btn-solid">{t('home.browseLibrary')}</a>
				<a href="#today" class="text-body font-semibold">{t('home.todayReading')} <Arrow /></a>
			</div>
			{#if ledger}
				<ul class="ledger mt-6">
					{#each ledger as row (row.label)}
						<li><span class="ledger-n">{row.n}</span> <span class="ledger-w">{row.label}</span></li>
					{/each}
				</ul>
			{:else if countsLine}
				<p class="mt-5 text-body font-semibold text-text">{countsLine}</p>
			{/if}
			<p class="{ledger ? 'mt-3' : countsLine ? 'mt-1' : 'mt-5'} text-small text-muted">
				{#each trust as label, i (label)}{#if i}<span class="sep trust-sep" aria-hidden="true">·</span>{/if}{label}{/each}
			</p>
			<HomeHeroFor />
		</div>
	</div>
	</div>
</section>

<style>
	/* The painting behind the hero (homepage beauty #1): the middle cover's
	   wordless ground over the inline-end half, dissolving into the page's own
	   ground toward the words, so the text keeps plain paper (and its contrast)
	   and the covers stand in front of a place. Not on a phone, where the
	   covers sit under the headline and the words need the whole width. */
	.hero-wash {
		display: none;
	}
	@media (min-width: 768px) {
		.hero-wash {
			display: block;
			position: absolute;
			inset-block: 0;
			inset-inline-end: 0;
			width: 58%;
			background-size: cover;
			background-position: center 40%;
			opacity: 0.92;
			/* Faded toward the words and toward the page below, so the
			   painting has no edge but the screen's. */
			--wash-dir: to left;
			-webkit-mask-image:
				linear-gradient(var(--wash-dir), black 30%, transparent 100%),
				linear-gradient(to top, transparent, black 30%);
			mask-image:
				linear-gradient(var(--wash-dir), black 30%, transparent 100%),
				linear-gradient(to top, transparent, black 30%);
			-webkit-mask-composite: source-in;
			mask-composite: intersect;
			pointer-events: none;
		}
		:global([dir='rtl']) .hero-wash {
			--wash-dir: to right;
		}
		/* The painting runs to the hero's foot, so the hero ends on air, not on
		   the Today card's edge. */
		.hero {
			padding-bottom: 3.5rem;
		}
	}
	/* Each half of the headline holds together and wraps within itself (#13). */
	/* On a phone the column is too narrow for a half to hold on one line, so
	   the title wraps as one there. */
	@media (min-width: 640px) {
		.title-line {
			display: inline-block;
			text-wrap: balance;
		}
	}
	/* The library's counts as a small ledger (#17): the number in the display
	   face with old-style figures, its word under it. */
	.ledger {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem 1.75rem;
		padding: 0;
		list-style: none;
	}
	.ledger li {
		display: flex;
		flex-direction: column;
	}
	.ledger-n {
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-weight: 500;
		line-height: 1.1;
		color: var(--text);
		font-variant-numeric: oldstyle-nums;
	}
	.ledger-w {
		font-size: var(--fs-small);
		color: var(--muted);
	}
	/* Phone: headline, then the covers, then the search (#3) — a library shows
	   its books in the first screen. The tagline steps aside there to pay for
	   them, so the Today card still starts inside the first screen. */
	.intro {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		grid-template-areas: 'head' 'fan' 'rest';
		column-gap: 3rem;
		align-items: center;
	}
	.intro-head {
		grid-area: head;
	}
	.intro-rest {
		grid-area: rest;
	}
	.intro-fan {
		grid-area: fan;
		width: min(100%, 15rem);
		margin: 0 auto 1.5rem;
	}
	@media (min-width: 640px) {
		.intro-fan {
			width: min(100%, 24rem);
			margin-bottom: 2rem;
		}
	}
	@media (min-width: 768px) {
		.intro {
			grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
			grid-template-areas: 'head fan' 'rest fan';
			align-items: end;
		}
		.intro-rest {
			align-self: start;
		}
		.intro-fan {
			width: min(100%, 34rem);
			margin-bottom: 0;
			align-self: center;
		}
	}
	/* The hero's one loud control — solid accent, as the footer's invite is
	   (STYLE_GUIDE §5 names both exceptions): the first screen has one thing
	   to do, so it says so. Scoped, so every other .btn-primary stays soft. */
	.trust-sep {
		margin-inline: 0.5em;
	}
	/* A language, named in its own script: a pill, the current one marked in
	   accent. Tap targets reach 2rem without crowding the hero. */
	.lang-pill {
		display: inline-flex;
		align-items: center;
		min-height: 2rem;
		padding: 0.15rem 0.8rem;
		border: 1px solid var(--border-strong);
		border-radius: var(--radius-pill);
		background: var(--surface);
		color: var(--text);
		font-size: var(--fs-small);
		text-decoration: none;
		cursor: pointer;
	}
	.lang-pill:hover {
		border-color: var(--accent);
		color: var(--accent);
	}
	/* Every width (see allLanguages): the reader's language first, then "Languages";
	   the other pills wait for the tap. A 44px target on a phone, with room to
	   spare now the row is one line. */
	.lang-rest {
		display: none;
	}
	@media (max-width: 639.98px) {
		.lang-pill {
			min-height: 2.75rem;
		}
	}
	.lang-more {
		gap: 0.35rem;
	}
	.lang-pill[aria-current='true'] {
		order: -1;
		border-color: var(--accent);
		color: var(--accent);
		font-weight: 600;
		box-shadow: inset 0 0 0 1px var(--accent);
	}
</style>
