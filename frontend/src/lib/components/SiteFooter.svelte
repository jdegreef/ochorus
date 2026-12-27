<script lang="ts">
	/**
	 * The site footer, under every page but a focus-mode reader. One band: the
	 * logo and a one-line mission, two short link columns (Library · More), the
	 * languages as chips with the About / Contact / Privacy links under them, and the
	 * closing blessing as a centred sign-off. Above it, only a PERSONAL next step —
	 * the sign-up invitation, or a signed-in reader's current book — and never
	 * one that points at the page the reader is on. Under the band, the family
	 * of sister sites (`FAMILY_SITES`). Its own component so footer
	 * work stops colliding with the root layout's.
	 */
	import { page } from '$app/state';
	import { untrack } from 'svelte';
	import { SvelteSet } from 'svelte/reactivity';
	import Icon from '#lib/components/Icon.svelte';
	import { lang } from '#lib/lang.svelte.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { WHATSAPP_CHANNEL_URL } from '#lib/config.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { footerLocales } from '#lib/footerLocales.ts';
	import { FOR_FOOTER, forIndexPath, forLocale } from '#lib/forLinks.ts';
	import { loginHref } from '#lib/loginHref.ts';
	import { seenOnView, withSource } from '#lib/signupSource.ts';
	import { bibleCredit, creditParts } from '#lib/bibleCredit.ts';
	import { localizeHref, deLocalizeHref, getTextDirection, locales } from '#lib/paraglide/runtime.js';
	import { isUnmodifiedPrimaryClick } from '#lib/plainClick.ts';
	import {
		primaryNav,
		SERIES_DEST,
		AUDIENCE_DESTS,
		ORIGINALS_DEST,
		newFaithDests,
		AZ_INDEX_DEST,
		hubDests
	} from '#lib/contentNav.ts';
	// The slash-correct builder: /originals prerenders to originals/index.html.
	import { localizeHref as pageHref } from '#lib/href.ts';
	import BrandMark from '#lib/components/BrandMark.svelte';
	import type { currentBook as CurrentBookStore } from '#lib/currentBook.svelte.ts';
	import { blessingFor } from '#lib/benediction.ts';
	import { churchCalendar, resolveTradition } from '#lib/churchCalendar.svelte.ts';
	import { elementVisible } from '#lib/scrollSpy.svelte.ts';
	import { pageShowsBook } from '#lib/footerResume.ts';
	import { footerFeedback } from '#lib/footerFeedback.svelte.ts';
	import { LIVE_LOCALE_BOOKS } from '#lib/live-locales.generated.ts';
	import { FAMILY_SITES } from '#lib/familySites.ts';
	import type { Snippet } from 'svelte';

	const t = i18n.t;
	const copyrightYear = new Date().getFullYear();

	// The language switcher: the ADVERTISED locales, named in their own language,
	// plus the one the reader is in (footerLocales — the same rule the sitemap
	// and hreflang use, so the site makes one claim about which languages it
	// serves; the rest stay switchable in Settings).
	const footerLangs = $derived(footerLocales(lang.available, lang.current));
	/** The /for/ hub's language — its link shows only where it is the reader's. */
	const forLang = $derived(forLocale(lang.current));

	const path = $derived(deLocalizeHref(page.url.pathname));

	// The personal next step. Signed out: the invitation (by `expectedUser`, so
	// a member's stored session keeps it off the dashboard home draws before
	// the session restores) — but not on /login, where the form IS the page.
	// Home keeps it too, beside its SignupBand: sign-ups matter most there, and
	// the footer's card is chosen for the reader (#lib/footerSignup), so it
	// isn't the band's pitch repeated (founder call, 2026-11-13, reversing
	// design review #16).
	// Never under search: a reader there hasn't found what they came for yet,
	// and the card filled the space while results were still loading (site
	// review, 2 Dec 2026) — on a site that says no account is needed.
	const showInvite = $derived(
		auth.enabled && !auth.expectedUser && !path.startsWith('/login') && !path.startsWith('/search')
	);
	// Signed in: their current book, unless this page already shows it (home's
	// hero, their lists, the book itself — pageShowsBook). Home never resolves it.
	const wantResume = $derived(!!auth.user && path !== '/');
	// The current-book store is imported only once it could be shown: it brings
	// the resume and library-list modules (and through them library-public and
	// seo), which no signed-out reader and no page view that stops short of the
	// footer needs in the JavaScript every page loads first.
	let currentBook = $state.raw<typeof CurrentBookStore | null>(null);
	const resume = $derived.by(() => {
		const item = wantResume ? (currentBook?.item ?? null) : null;
		return item && !pageShowsBook(path, item.slug) ? item : null;
	});

	// Resolved only while it could be shown AND the footer is within reach: it
	// may fetch the language's book list, and most page views never scroll here.
	let footerEl = $state<HTMLElement>();
	const footerNear = elementVisible(() => footerEl, { rootMargin: '600px 0px' });
	$effect(() => {
		if (!wantResume || !footerNear.visible || currentBook) return;
		void import('#lib/currentBook.svelte.ts').then((m) => (currentBook = m.currentBook));
	});
	$effect(() => {
		const store = currentBook;
		if (!store || !wantResume || !footerNear.visible) return;
		void lang.current;
		untrack(() => store.refresh());
		return store.watch();
	});

	const blessing = $derived(
		blessingFor(lang.current, new Date(), resolveTradition(churchCalendar.choice, lang.current))
	);

	// Tell FeedbackFab once the band — which carries "Send feedback" — has
	// scrolled into view, or past it, so the floating button steps aside
	// instead of duplicating that link over the footer (or covering the
	// language switcher above it). The band, not the link, for that reason.
	let band = $state<HTMLElement>();
	$effect(() => {
		const node = band;
		if (!auth.enabled || !node || typeof IntersectionObserver === 'undefined') return;
		const io = new IntersectionObserver(([e]) => {
			footerFeedback.reached = e.isIntersecting || e.boundingClientRect.top < 0;
		});
		io.observe(node);
		return () => {
			io.disconnect();
			footerFeedback.reached = false;
		};
	});

	// Feedback is a modal, not a page. Signed in, the footer entry opens the
	// same FeedbackDialog the account dropdown does; signed out, it needs an
	// account first, so it routes to /login with a redirect back here.
	let feedbackOpen = $state(false);
	// Phones fold the link lists into tap-to-open rows (CSS, below 640px): the
	// footer is under every page, and open it ran to two screens.
	const unfolded = new SvelteSet<string>();

	const feedbackSignedOutHref = $derived(
		withSource(localizeHref(loginHref(page.url.pathname, page.url.search)), 'feedback')
	);
</script>

<footer class="site-footer border-t border-border bg-surface-2" bind:this={footerEl}>
	<!-- The footer sits under every page, so it orients rather than decorates:
	     one band of what readers use, and an indigo-to-gold hairline along the
	     top edge as its one colourful gesture. -->

	{#if showInvite || resume}
		<div class="chrome-col px-5 pt-8">
			{#if showInvite}
				<!-- The sign-up card: a message chosen for this reader and this page
				     (#lib/footerSignup), loaded only for a signed-out reader. -->
				{#await import('#lib/components/FooterSignup.svelte') then { default: FooterSignup }}
					<FooterSignup />
				{:catch}
					<!-- The chunk didn't load (offline, or a deploy since this tab
					     opened): no card, rather than an unhandled rejection. -->
				{/await}
			{:else if resume}
				<!-- Lazy: WorkCard brings the cover stack (#lib/components/FooterResume). -->
				{#await import('#lib/components/FooterResume.svelte') then { default: FooterResume }}
					<div class="footer-resume-wrap"><FooterResume item={resume} /></div>
				{/await}
			{/if}
		</div>
	{/if}

	<!-- One link column, labelled by its own visible heading (the heading IS
	     the landmark's accessible name, so the two can't drift apart in
	     translation). Every link is in the prerendered HTML: the footer is on
	     every page, so it is how the crawl reaches each locale's Series,
	     young-reader hubs, Originals, A–Z and the /for/ hub. -->
	{#snippet linkColumn(id: string, heading: string, list: Snippet)}
		<nav aria-labelledby={id} class="footer-col footer-fold" class:is-open={unfolded.has(id)}>
			{@render foldHeading(id, heading)}
			<div id="{id}-list" class="footer-fold-body">{@render list()}</div>
		</nav>
	{/snippet}
	<!-- A heading that is a button on a phone, opening the list under it, and
	     plain text from sm, where the list is always open. CSS shows one of the
	     two, so the other is out of the accessibility tree as well. -->
	{#snippet foldHeading(id: string, heading: string)}
		<h2 {id} class="footer-heading">
			<span class="max-sm:hidden">{heading}</span>
			<button
				type="button"
				class="footer-fold-btn sm:hidden"
				aria-expanded={unfolded.has(id)}
				aria-controls="{id}-list"
				onclick={() => (unfolded.has(id) ? unfolded.delete(id) : unfolded.add(id))}
				>{heading}<Icon name="chevron-right" size={16} mirror={false} class="footer-fold-chev" /></button
			>
		</h2>
	{/snippet}
	<!-- Without JavaScript nothing can open a row, so they all are. -->
	<noscript
		><style>
			.site-footer .footer-fold-body {
				display: block !important;
			}
		</style></noscript
	>
	<div class="footer-band chrome-col px-5 py-8 sm:py-10" bind:this={band}>
		<!-- The logo itself signs off at the very bottom (.footer-signoff), not
		     here: one logo per footer, at a size its name can be read. -->
		<div class="footer-brand">
			<p class="text-small text-muted">{t('footer.tagline')}</p>
			<p class="mt-1 text-small text-muted">{t('footer.ministry')}</p>
		</div>

		<!-- Read: the primary journeys, in `primaryNav` order (shared with the top
		     nav and the command palette so the three can't drift — F2), the Bible
		     among them where its books have shipped. pageHref: /bible/ is slashed. -->
		{#snippet readList()}
			<ul class="footer-links">
				{#each primaryNav(lang.current) as d (d.href)}
					<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
				{/each}
			</ul>
		{/snippet}
		{@render linkColumn('footer-read-heading', t('common.library'), readList)}

		<!-- More: what hangs off the library. Articles · Scripture · Quotes are
		     English-only hubs, shown only to English readers rather than
		     localized (their content is lifted from the English works, so there
		     is no localized page; a locale-prefixed link would let the crawl
		     bake one). The trailing slash matches those pages' canonical URLs.
		     The audience pages are one link to their /for/ hub, which lists all
		     of them (and is what the crawl follows to each) — only for a reader
		     of a language they are written in (English, French). -->
		{#snippet moreList()}
			<ul class="footer-links">
				<!-- New to the Faith, first: the page a reader is most likely to be
				     sending someone (`contentNav.newFaithDests`, in the languages it
				     is written in). -->
				{#each newFaithDests(lang.current) as d (d.href)}
					<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
				{/each}
				<li><a href={pageHref(SERIES_DEST.href)}>{t(SERIES_DEST.labelKey)}</a></li>
				{#each AUDIENCE_DESTS as d (d.href)}
					<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
				{/each}
				<li><a href={pageHref(AZ_INDEX_DEST.href)}>{t(AZ_INDEX_DEST.labelKey)}</a></li>
				<!-- The English-only hubs (`contentNav.hubDests`, the one gate every
				     menu shares). -->
				{#each hubDests(lang.current) as d (d.href)}
					<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
				{/each}
				<li><a href={pageHref(ORIGINALS_DEST.href)}>{t(ORIGINALS_DEST.labelKey)}</a></li>
				{#if forLang === lang.current}
					<li><a href={forIndexPath(forLang)}>{FOR_FOOTER[forLang]}</a></li>
				{/if}
			</ul>
		{/snippet}
		{@render linkColumn('footer-more-heading', t('nav.more'), moreList)}

		<div class="footer-meta">
			<!-- The language switcher: real links, not a <select>. A <select> that
			     switches on `change` jumps language on the first arrow key (WCAG
			     3.2.2), does nothing before hydration, and drops the links to every
			     locale's home that each page carries. Each locale is named in its
			     OWN language (the autonym a reader scans for), lang on the name so a
			     screen reader voices it in that language, with how many books wait
			     there (baked at build, #lib/live-locales.generated).
			     The click goes through lang.choose(), not set(): a reader-initiated
			     switch MUST record the choice, or the next profile pull adopts the
			     account's saved locale and bounces them back to English
			     (langChoice.test.ts). Modified clicks go to the browser: the href
			     is already that locale's home, so a new tab opens it right. -->
			<h2 class="footer-heading" id="footer-lang-heading">{t('nav.language')}</h2>
			<!-- Shown, not folded away (nav/footer review #7): the footer's
			     strongest promise is "available in your language", and behind a
			     closed row a visitor had to open it to find theirs. -->
			<ul class="footer-lang-chips" aria-labelledby="footer-lang-heading">
				{#each footerLangs as l (l.code)}
					<li>
						<a
							href={localizeHref('/', { locale: l.code as (typeof locales)[number] })}
							class="footer-lang-link"
							aria-current={l.code === lang.current ? 'true' : undefined}
							onclick={(e) => {
								if (!isUnmodifiedPrimaryClick(e)) return;
								e.preventDefault();
								lang.choose(l.code);
							}}
						>
							<span class="footer-lang-name" lang={l.code} dir={getTextDirection(l.code)}
								>{l.native_name}</span
							>
							{#if LIVE_LOCALE_BOOKS[l.code]}
								<span class="footer-lang-count">
									<span aria-hidden="true">{LIVE_LOCALE_BOOKS[l.code].toLocaleString(lang.current)}</span>
									<span class="sr-only">
										{i18n.count(LIVE_LOCALE_BOOKS[l.code], 'common.bookOne', 'common.bookMany')}
									</span>
								</span>
							{/if}
						</a>
					</li>
				{/each}
			</ul>
			<!-- The utility links a reader looks for last. Feedback is a modal when
			     signed in; signed out it needs an account first, so it links to
			     /login. RSS serves every language. -->
			<nav class="footer-legal footer-links" aria-label={t('footer.aboutHeading')}>
				<a href={localizeHref('/about')}>{t('nav.about')}</a>
				<a href={localizeHref('/contact')}>{t('nav.contact')}</a>
				<a href={localizeHref('/editorial')}>{t('footer.editorial')}</a>
				<a href="{localizeHref('/legal')}#privacy">{t('footer.legal')}</a>
				{#if auth.enabled}
					{#if auth.user}
						<button type="button" onclick={() => (feedbackOpen = true)}>{t('feedback.send')}</button>
					{:else}
						<a href={feedbackSignedOutHref} use:seenOnView={'feedback'}>{t('feedback.send')}</a>
					{/if}
				{/if}
				<a class="tap" href={localizeHref('/rss/')}>RSS</a>
				<!-- Only once a channel exists (#lib/config). -->
				{#if WHATSAPP_CHANNEL_URL}
					<a href={WHATSAPP_CHANNEL_URL} target="_blank" rel="noopener">WhatsApp</a>
				{/if}
			</nav>
		</div>
	</div>

	<!-- The family of sites: Ochorus's sister projects from the same studio,
	     each named (a brand, so never translated) with one line on what it is
	     for. The Open Word Bible first: it is the Bible Ochorus quotes. -->
	<nav
		class="footer-fold border-t border-border"
		class:is-open={unfolded.has('footer-family-heading')}
		aria-labelledby="footer-family-heading"
	>
		<div class="chrome-col px-5 py-1 sm:py-6">
			{@render foldHeading('footer-family-heading', t('footer.familyHeading'))}
			<ul class="footer-family footer-fold-body" id="footer-family-heading-list">
				{#each FAMILY_SITES as site (site.href)}
					<li>
						<a class="footer-family-name" href={site.href} rel="external noopener">{site.name}</a>
						<p class="footer-family-about">{t(site.aboutKey)}</p>
					</li>
				{/each}
			</ul>
		</div>
	</nav>

	<!-- Bible credit. Renders only for a locale whose Bible is licensed rather
	     than public domain — today that is Hindi alone (IRV, CC BY-SA 4.0). It
	     sits in the footer because the verses it credits are quoted inside
	     ordinary sermon and biography prose, so there is no one page to put it
	     on; the footer is on all of them. lang="en" because the notice is
	     carried in the publisher's own wording. See bibleCredit.ts, and
	     library/language_seed.py which owns the same string. -->
	{#if bibleCredit(lang.current)}
		<p class="chrome-col px-5 pb-4 text-small text-muted" lang="en">
			{#each creditParts(bibleCredit(lang.current)) as part, i (i)}{#if part.href}<a
						class="underline"
						href={part.href}
						rel="license noreferrer">{part.text}</a
					>{:else}{part.text}{/if}{/each}
		</p>
	{/if}

	<!-- The closing word, set as a sign-off under the logo (nav/footer
	     review #8) rather than fine print beside the copyright: it is the one
	     part of the footer only Ochorus would have. Verbatim from this
	     locale's own Bible (#lib/benediction; none where that Bible lacks it).
	     lang/dir so it is voiced and set in its own language; bdi keeps the
	     verse span's own order inside an RTL line. © sits under it, quiet. -->
	<div class="border-t border-border">
		<div class="footer-foot chrome-col px-5 py-6 text-small text-muted">
			<!-- The logo as the sign-off (logo ideas #10, 2026-12-07): centred and
			     large enough to read its name, like the last page of a printed book,
			     with the blessing beneath it. It took the fleuron's place. -->
			<a class="footer-signoff" href={localizeHref('/')} aria-label={t('common.home')}>
				<BrandMark height={60} />
			</a>
			{#if blessing}
				<p class="footer-blessing" lang={lang.current} dir={getTextDirection(lang.current)}>
					<span class="footer-blessing-text">{blessing.text}</span>
					<span class="footer-blessing-ref">{blessing.book} <bdi dir="ltr">{blessing.passage}</bdi></span>
				</p>
			{/if}
			<p class="whitespace-nowrap">© {copyrightYear} Ochorus</p>
		</div>
	</div>
</footer>

<!-- Feedback modal, opened from the footer's "Send feedback" (the account
     dropdown mounts its own). FeedbackDialog is signed-in only, and
     feedbackOpen is only ever set from the signed-in branch above. -->
{#if feedbackOpen}
	<!-- Loaded on first open: most visits never send feedback. -->
	{#await import('#lib/components/FeedbackDialog.svelte') then { default: FeedbackDialog }}
		<FeedbackDialog onClose={() => (feedbackOpen = false)} />
	{/await}
{/if}

<style>
	.site-footer {
		position: relative;
		/* Under every page and almost always below the fold: skip its style,
		   layout and paint until it nears the viewport, so a long page's
		   recalcs (every tap that changes state) don't pay for a footer nobody
		   is looking at (INP). `auto` remembers the real height once rendered;
		   the figure is the measured whole: ≈850px on a phone with its lists
		   folded, ≈870px stacked from sm, ≈600px in its one row from lg.
		   Nothing in it is sticky or overflows its box (paint containment would
		   clip it), and its IntersectionObservers (the resume card's 600px
		   prefetch, the feedback hand-off) fire as before. */
		content-visibility: auto;
		contain-intrinsic-block-size: auto 850px;
	}
	@media (min-width: 640px) {
		.site-footer {
			contain-intrinsic-block-size: auto 870px;
		}
	}
	@media (min-width: 1024px) {
		.site-footer {
			contain-intrinsic-block-size: auto 600px;
		}
	}
	/* The footer's one colourful gesture: an indigo-to-gold hairline along the
	   top edge. Purely decorative, so it stays a 2px rule. */
	.site-footer::before {
		content: '';
		position: absolute;
		inset-block-start: 0;
		inset-inline: 0;
		block-size: 2px;
		background: linear-gradient(90deg, var(--accent) 0%, var(--accent) 55%, var(--gold) 100%);
	}

	/* The band: brand over the two link columns and the language/legal block on
	   a phone; one row of four from lg. */
	.footer-band {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 2rem;
	}
	.footer-brand,
	.footer-meta {
		grid-column: 1 / -1;
	}
	.footer-brand {
		max-inline-size: 24rem;
	}
	@media (min-width: 1024px) {
		.footer-band {
			grid-template-columns: minmax(0, 1.4fr) minmax(0, 0.8fr) minmax(0, 0.8fr) minmax(0, 1.1fr);
			gap: 2.5rem;
		}
		.footer-brand,
		.footer-meta {
			grid-column: auto;
		}
	}

	/* A phone: Library, More and the family of sites as rows that open. */
	@media (max-width: 639.98px) {
		.footer-band {
			row-gap: 0;
		}
		.footer-brand {
			margin-block-end: 1rem;
		}
		.footer-meta {
			margin-block-start: 1.5rem;
		}
		.footer-col {
			grid-column: 1 / -1;
			border-block-end: 1px solid var(--border);
		}
		.footer-fold .footer-heading {
			margin: 0;
		}
		.footer-fold-btn {
			display: flex;
			align-items: center;
			justify-content: space-between;
			inline-size: 100%;
			min-block-size: 3rem;
			font: inherit;
			letter-spacing: inherit;
			text-transform: inherit;
			text-align: start;
			color: inherit;
			cursor: pointer;
		}
		.footer-fold-btn :global(.footer-fold-chev) {
			transform: rotate(90deg);
			color: var(--muted);
			transition: transform var(--duration-base) ease;
		}
		.footer-fold.is-open .footer-fold-btn :global(.footer-fold-chev) {
			transform: rotate(-90deg);
		}
		.footer-fold-body {
			padding-block-end: 1rem;
		}
		/* Two across: a finger-sized row each made one column of them a screen. */
		.footer-col :global(.footer-links) {
			display: grid;
			grid-template-columns: repeat(2, minmax(0, 1fr));
			column-gap: 1rem;
		}
		.footer-fold:not(.is-open) .footer-fold-body {
			display: none;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.footer-fold-btn :global(.footer-fold-chev) {
			transition: none;
		}
	}

	/* The languages as a wrap of chips: compact (twelve and growing), but each
	   still a 36px target, past WCAG 2.2's 24px (a mis-tap here switches the
	   whole site's language). */
	.footer-lang-chips {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4rem;
	}
	.footer-lang-link {
		display: inline-flex;
		align-items: baseline;
		gap: 0.35rem;
		min-block-size: 2.25rem;
		align-content: center;
		flex-wrap: wrap;
		padding: 0.3rem 0.75rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-pill);
		background: var(--surface);
		color: var(--text);
		text-decoration: none;
	}
	.footer-lang-link:hover {
		border-color: var(--accent);
		text-decoration: none;
	}
	/* The reader's own language: an accent edge, never the fill alone (Q1). */
	.footer-lang-link[aria-current] {
		border-color: var(--accent);
		box-shadow: inset 0 0 0 1px var(--accent);
	}
	.footer-lang-name {
		font-family: var(--font-display);
		font-size: var(--fs-small);
		font-weight: 600;
		white-space: nowrap;
	}
	.footer-lang-count {
		font-size: var(--fs-micro);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}
	/* About · Contact · Privacy · Feedback · RSS, wrapping under the select. */
	/* The links wear app.css's .footer-links recipe (muted, tap padding, the
	   feedback <button> stripped to read as a link); only the row is laid out
	   here. */
	.footer-legal {
		display: flex;
		flex-wrap: wrap;
		gap: 0 1.1rem;
		margin-block-start: 1rem;
	}

	/* The family of sites: one per row on a phone, two from sm, four from lg. */
	.footer-family {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: 1rem 2rem;
	}
	@media (min-width: 640px) {
		.footer-family {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}
	@media (min-width: 1024px) {
		.footer-family {
			grid-template-columns: repeat(4, minmax(0, 1fr));
		}
	}
	.footer-family-name {
		/* Padding grows the tap target without moving the text (as .footer-links). */
		display: inline-block;
		padding-block: 0.2rem;
		font-family: var(--font-display);
		font-weight: 600;
		color: var(--text);
	}
	.footer-family-about {
		margin-block-start: 0.15rem;
		font-size: var(--fs-small);
		color: var(--muted);
	}

	/* The sign-off: the logo centred, the blessing under it, © beneath. */
	.footer-foot {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.75rem;
		text-align: center;
	}
	.footer-blessing {
		max-inline-size: 40rem;
	}
	.footer-signoff {
		color: var(--text);
	}
	.footer-signoff:hover {
		color: var(--accent);
	}
	.footer-blessing-text {
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--fs-body);
		color: var(--text);
	}
	.footer-blessing-ref {
		display: block;
		margin-block-start: 0.3rem;
		font-size: var(--fs-small);
		white-space: nowrap;
	}
	/* These scripts' display faces have no italic, so the browser would fake
	   a slant. (app.css keeps Korean upright site-wide, but this scoped italic
	   outranks it, so Korean and Japanese are named here too.) */
	.footer-blessing:is(:lang(ar), :lang(fa), :lang(hi), :lang(am), :lang(ko), :lang(ja), :lang(zh)) .footer-blessing-text {
		font-style: normal;
	}

	.footer-resume-wrap {
		max-inline-size: 32rem;
	}
</style>
