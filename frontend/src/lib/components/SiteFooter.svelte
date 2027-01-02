<script lang="ts">
	/**
	 * The site footer, under every page but a focus-mode reader: evening hills
	 * (FooterHills) running into one night ground that holds, in order, the
	 * closing blessing, four link groups (Library · Start here · Look something
	 * up · About Ochorus), the languages, the family of sister sites
	 * (`FAMILY_SITES`) and a last line with the logo and the theme. Above the
	 * hills, only a PERSONAL next step — the sign-up invitation, or a signed-in
	 * reader's current book — and never one that points at the page the reader
	 * is on. Its own component so footer work stops colliding with the root
	 * layout's.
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
		hubDests,
		HUBS_HEADING
	} from '#lib/contentNav.ts';
	// The slash-correct builder: /originals prerenders to originals/index.html.
	import { localizeHref as pageHref } from '#lib/href.ts';
	import FooterHills from '#lib/components/FooterHills.svelte';
	import { theme, THEME_OPTIONS } from '#lib/theme.svelte.ts';
	import { radioKeys } from '#lib/radioKeys.ts';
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
	/** The English-only hubs. A language without them has no "Look something up"
	 *  group, and its A–Z joins the Library list instead. */
	const hubs = $derived(hubDests(lang.current));

	const themeKeys = radioKeys(
		THEME_OPTIONS.map((o) => o.v),
		() => theme.preference,
		(v) => theme.set(v),
		'data-theme-option'
	);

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

<footer class="site-footer bg-surface-2" bind:this={footerEl}>
	{#if showInvite || resume}
		<div class="chrome-col px-5 pt-8 pb-2">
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

	<FooterHills />

	<!-- The night ground: .night-band's own tokens, so every link, edge and
	     control below draws in the night palette in all three themes. -->
	<div class="footer-ground night-band">
		<!-- The closing word, first and large (footer ideas #12): the one part of the
		     footer only Ochorus would have. Verbatim from this locale's own Bible
		     (#lib/benediction.ts; none where that Bible lacks it). lang/dir so it is
		     voiced and set in its own language; bdi keeps the verse span's own order
		     inside an RTL line. -->
		{#if blessing}
			<div class="chrome-col px-5">
				<p class="footer-blessing" lang={lang.current} dir={getTextDirection(lang.current)}>
					<span class="footer-blessing-text">{blessing.text}</span>
					<span class="footer-blessing-ref">{blessing.book} <bdi dir="ltr">{blessing.passage}</bdi></span>
				</p>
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
		<div class="footer-band chrome-col px-5 py-4 sm:py-8" bind:this={band}>
			<!-- Read: the primary journeys, in `primaryNav` order (shared with the top
			     nav and the command palette so the three can't drift — F2), the Bible
			     among them where its books have shipped. pageHref: /bible/ is slashed. -->
			{#snippet readList()}
				<ul class="footer-links">
					{#each primaryNav(lang.current) as d (d.href)}
						<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
					{/each}
					{#if !hubs.length}
						<li><a href={pageHref(AZ_INDEX_DEST.href)}>{t(AZ_INDEX_DEST.labelKey)}</a></li>
					{/if}
				</ul>
			{/snippet}
			{@render linkColumn('footer-read-heading', t('common.library'), readList)}

			<!-- Start here: ways in for a kind of reader. New to the Faith first: the
			     page a reader is most likely to be sending someone
			     (`contentNav.newFaithDests`, in the languages it is written in). The
			     audience pages are one link to their /for/ hub, which lists all of them
			     (and is what the crawl follows to each) — only for a reader of a
			     language they are written in (English, French). -->
			{#snippet startList()}
				<ul class="footer-links">
					{#each newFaithDests(lang.current) as d (d.href)}
						<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
					{/each}
					<li><a href={pageHref(SERIES_DEST.href)}>{t(SERIES_DEST.labelKey)}</a></li>
					{#each AUDIENCE_DESTS as d (d.href)}
						<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
					{/each}
					<li><a href={pageHref(ORIGINALS_DEST.href)}>{t(ORIGINALS_DEST.labelKey)}</a></li>
					{#if forLang === lang.current}
						<li><a href={forIndexPath(forLang)}>{FOR_FOOTER[forLang]}</a></li>
					{/if}
				</ul>
			{/snippet}
			{@render linkColumn('footer-start-heading', t('books.startHere'), startList)}

			<!-- Look something up: the A–Z and the English-only hubs
			     (`contentNav.hubDests`, the one gate every menu shares). Shown only to
			     English readers rather than localized: their content is lifted from the
			     English works, so there is no localized page, and a locale-prefixed link
			     would let the crawl bake one. -->
			{#if hubs.length}
				{#snippet lookList()}
					<ul class="footer-links">
						<li><a href={pageHref(AZ_INDEX_DEST.href)}>{t(AZ_INDEX_DEST.labelKey)}</a></li>
						{#each hubs as d (d.href)}
							<li><a href={pageHref(d.href)}>{t(d.labelKey)}</a></li>
						{/each}
					</ul>
				{/snippet}
				{@render linkColumn('footer-look-heading', HUBS_HEADING, lookList)}
			{/if}

			<!-- About: the utility links a reader looks for last. Feedback is a modal
			     when signed in; signed out it needs an account first, so it links to
			     /login. RSS serves every language. -->
			{#snippet aboutList()}
				<ul class="footer-links">
					<li><a href={localizeHref('/about')}>{t('nav.about')}</a></li>
					<li><a href={localizeHref('/editorial')}>{t('footer.editorial')}</a></li>
					<li><a href={localizeHref('/contact')}>{t('nav.contact')}</a></li>
					{#if auth.enabled}
						<li>
							{#if auth.user}
								<button type="button" onclick={() => (feedbackOpen = true)}>{t('feedback.send')}</button>
							{:else}
								<a href={feedbackSignedOutHref} use:seenOnView={'feedback'}>{t('feedback.send')}</a>
							{/if}
						</li>
					{/if}
					<li><a href="{localizeHref('/legal')}#privacy">{t('footer.legal')}</a></li>
					<li><a href={localizeHref('/rss/')}>RSS</a></li>
					<!-- Only once a channel exists (#lib/config.ts). -->
					{#if WHATSAPP_CHANNEL_URL}
						<li><a href={WHATSAPP_CHANNEL_URL} target="_blank" rel="noopener">WhatsApp</a></li>
					{/if}
				</ul>
			{/snippet}
			{@render linkColumn('footer-about-heading', t('about.title'), aboutList)}
		</div>

		<div class="chrome-col px-5 pb-8">
				<!-- The language switcher: real links, not a <select>. A <select> that
				     switches on `change` jumps language on the first arrow key (WCAG
				     3.2.2), does nothing before hydration, and drops the links to every
				     locale's home that each page carries. Each locale is named in its
				     OWN language (the autonym a reader scans for), lang on the name so a
				     screen reader voices it in that language, with how many books wait
				     there (baked at build, #lib/live-locales.generated.ts).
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

		<!-- The last line: the logo, who we are, the theme and ©. The theme choice is
		     the header's (QuickSettings) as well, but a phone has no header control
		     for it, and the end of a long page is where a reader looks for one. -->
		<div class="border-t border-border">
			<div class="footer-foot chrome-col px-5 py-6 text-small text-muted">
				<a class="footer-signoff" href={localizeHref('/')} aria-label={t('common.home')}>
					<BrandMark height={48} />
				</a>
				<div class="footer-brand">
					<p>{t('footer.tagline')}</p>
					<p>{t('footer.ministry')}</p>
				</div>
				<div class="seg footer-theme" role="radiogroup" aria-label={t('nav.theme')} tabindex="-1" onkeydown={themeKeys}>
					{#each THEME_OPTIONS as o (o.v)}
						<button
							type="button"
							role="radio"
							aria-checked={theme.preference === o.v}
							class:active={theme.preference === o.v}
							tabindex={theme.preference === o.v ? 0 : -1}
							data-theme-option={o.v}
							aria-label={t(o.k)}
							title={t(o.k)}
							onclick={() => theme.set(o.v)}
						>
							<Icon name={o.icon} size={17} />
						</button>
					{/each}
				</div>
				<p class="whitespace-nowrap">© {copyrightYear} Ochorus</p>
			</div>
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
		   the figures are the measured whole: ≈1300px on a phone with
		   its lists folded, ≈1360px on a tablet, ≈1220px from lg.
		   Nothing in it is sticky or overflows its box (paint containment would
		   clip it), and its IntersectionObservers (the resume card's 600px
		   prefetch, the feedback hand-off) fire as before. */
		content-visibility: auto;
		contain-intrinsic-block-size: auto 1300px;
	}
	@media (min-width: 640px) {
		.site-footer {
			contain-intrinsic-block-size: auto 1360px;
		}
	}
	@media (min-width: 1024px) {
		.site-footer {
			contain-intrinsic-block-size: auto 1220px;
		}
	}
	/* The shared night ground as the footer's floor: its page-band rhythm (and
	   its collapse when it holds no <section>) is reset here, and its grain left
	   off, so it meets the painted hill above without a seam. */
	.footer-ground.night-band {
		/* The hills' own dusk indigo, a step bluer than the page bands' night.
		   Every ink still clears 4.5:1 on it (footerChrome.test.ts).
		   hex-ok: the front hill of the painting (FooterHills), continued. */
		--bg: #1c1f4a;
		/* hex-ok: as above */
		--surface: #242858;
		/* hex-ok: as above */
		--surface-2: #2a2e61;
		/* hex-ok: as above */
		--border: #3a3f78;
		/* hex-ok: as above */
		--muted: #bcb8d6;
		display: block;
		margin: 0;
		padding: 0;
		background-image: none;
	}

	/* The band: the link groups in one row from sm, three or four of them (a
	   language without the English hubs has no "Look something up"). */
	.footer-band {
		display: grid;
		gap: 2rem;
	}
	@media (min-width: 640px) {
		.footer-band {
			grid-auto-flow: column;
			grid-auto-columns: minmax(0, 1fr);
		}
	}

	/* A phone: the link groups and the family of sites as rows that open. */
	@media (max-width: 639.98px) {
		.footer-band {
			row-gap: 0;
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

	/* The languages as a table (footer ideas #10): even cells, the name over how
	   many books wait there, two rows on a desktop. Each cell is a 44px+ target (a
	   mis-tap here switches the whole site's language). */
	.footer-lang-chips {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(5rem, 1fr));
		gap: 1px;
		padding: 1px;
		border-radius: var(--radius-card);
		overflow: hidden;
		background: var(--surface);
	}
	/* Hairlines from the cells' own edges, so a short last row ends in plain
	   ground rather than a block of rule colour. */
	.footer-lang-chips li {
		display: grid;
		box-shadow: 0 0 0 1px var(--border);
	}
	@media (min-width: 640px) {
		.footer-lang-chips {
			grid-template-columns: repeat(auto-fill, minmax(7rem, 1fr));
		}
	}
	.footer-lang-link {
		display: grid;
		align-content: center;
		justify-items: center;
		min-block-size: 3.5rem;
		padding: 0.4rem 0.25rem;
		background: var(--surface);
		color: var(--text);
		text-decoration: none;
	}
	.footer-lang-link:hover {
		background: var(--surface-2);
		text-decoration: none;
	}
	/* The reader's own language: an accent edge, never the fill alone (Q1). */
	.footer-lang-link[aria-current] {
		background: var(--accent-soft);
		box-shadow: inset 0 0 0 2px var(--accent);
	}
	.footer-lang-name {
		font-family: var(--font-display);
		font-size: var(--fs-small);
		font-weight: 600;
		white-space: nowrap;
	}
	.footer-lang-count {
		font-size: var(--fs-eyebrow);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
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

	/* The last line: one row on a desktop, stacked on a phone. */
	.footer-foot {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 1rem 1.5rem;
	}
	.footer-brand {
		flex: 1 1 18rem;
	}
	.footer-theme button {
		display: grid;
		place-items: center;
		min-inline-size: 2.75rem;
		min-block-size: 2.75rem;
	}
	.footer-blessing {
		max-inline-size: 50rem;
		margin-inline: auto;
		padding-block: 1rem 1.75rem;
		border-block-end: 1px solid var(--border);
		text-align: center;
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
		font-size: clamp(1.2rem, 2vw, 1.65rem);
		line-height: 1.45;
		text-wrap: balance;
		color: var(--text);
	}
	.footer-blessing-ref {
		display: block;
		margin-block-start: 0.75rem;
		font-size: var(--fs-small);
		color: var(--muted);
		white-space: nowrap;
	}
	/* These scripts' display faces have no italic, so the browser would fake
	   a slant. (app.css keeps Korean upright site-wide, but this scoped italic
	   outranks it, so Korean and Japanese are named here too.) */
	.footer-blessing:is(:lang(ar), :lang(fa), :lang(ur), :lang(hi), :lang(pa), :lang(am), :lang(ko), :lang(ja), :lang(zh)) .footer-blessing-text {
		font-style: normal;
	}

	.footer-resume-wrap {
		max-inline-size: 32rem;
	}
</style>
