<script lang="ts">
	import { mediaFlag } from '#lib/mediaFlag.svelte.ts';
	import { SHORT_TOUCH } from '#lib/breakpoints.ts';
	import '../app.css';
	import { onMount, untrack } from 'svelte';
	import { page } from '$app/state';
	import { afterNavigate, beforeNavigate, goto, onNavigate } from '$app/navigation';
	import { updated } from '$app/state';
	import { flyCover, noteCoverTap } from '#lib/coverFlight.ts';
	import { turnChapter } from '#lib/chapterTurn.ts';
	import { midBook } from '#lib/midBook.svelte.ts';
	import { crossesLocale } from '#lib/localeNavigation.ts';
	import { theme } from '#lib/theme.svelte.ts';
	import { readerUi } from '#lib/readerUi.svelte.ts';
	import { paletteUi } from '#lib/paletteUi.svelte.ts';
	import { readerPrefs } from '#lib/readerPrefs.svelte.ts';
	import { siteFont } from '#lib/siteFont.svelte.ts';
	import { palette } from '#lib/palette.svelte.ts';
	import { readingGoal } from '#lib/readingGoal.svelte.ts';
	import { listen } from '#lib/listen.svelte.ts';
	import { browser } from '$app/env';
	import { API_BASE_URL, SITE_URL } from '#lib/config.ts';
	import { IS_APP, startAppShell } from '#lib/platform/index.ts';
	import { lang } from '#lib/lang.svelte.ts';
	import { heroSearch } from '#lib/heroSearch.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { pwa } from '#lib/pwa.svelte.ts';
	import { initAnalytics } from '#lib/analytics.ts';
	import { reportAiReferral } from '#lib/aiReferral.ts';
	import { initWebVitals, notePageView } from '#lib/webVitals.ts';
	import { install } from '#lib/install.svelte.ts';
	import { appNav } from '#lib/appNav.svelte.ts';
	import { localizeHref, getLocale, getTextDirection } from '#lib/paraglide/runtime.js';
	import AccountMenu from '#lib/components/AccountMenu.svelte';
	import QuickSettings from '#lib/components/QuickSettings.svelte';
	import FeedbackFab from '#lib/components/FeedbackFab.svelte';
	import { MEASURE } from '#lib/readerPrefs.svelte.ts';
	import { pageWidth } from '#lib/pageWidth.svelte.ts';
	import { isReaderRoute } from '#lib/readerRoutes.ts';
	import { embedTheme, isEmbedPath, isEmbedRoute } from '#lib/embed.ts';
	import { lazyComponent, onIdle } from '#lib/lazyComponent.svelte.ts';
	import { signInSheet } from '#lib/signInSheet.svelte.ts';
	import { ONE_TAP_ENABLED } from '#lib/oneTap.ts';
	import { hasHeldPlanEmail } from '#lib/planEmailHeld.ts';
	import TabBar from '#lib/components/TabBar.svelte';
	import { isAdminRoute } from '#lib/adminRoutes.ts';
	import Icon from '#lib/components/Icon.svelte';
	import type { IconName } from '#lib/components/Icon.svelte';
	import {
		primaryNav,
		SERIES_DEST,
		ORIGINALS_DEST,
		TABLET_MORE_SECTIONS,
		hubDests
	} from '#lib/contentNav.ts';
	import { localizeHref as localizeSlashed } from '#lib/href.ts';
	import type { NavSection } from '#lib/contentNav.ts';
	import { BIBLE_PATH, isBibleBook } from '#lib/bible.ts';
	import LibrarySections from '#lib/components/LibrarySections.svelte';
	import { openSearchKeyboard } from '#lib/searchKeyboard.ts';
	import BrandMark from '#lib/components/BrandMark.svelte';
	import BrandSprite from '#lib/components/BrandSprite.svelte';
	import SiteFooter from '#lib/components/SiteFooter.svelte';
	import { dismissable } from '#lib/actions/dismissable.ts';
	// Preload the primary Latin subsets of the two brand fonts (display + body).
	// @fontsource already ships them font-display:swap; preloading fetches them on
	// the critical path so the hero/headings (Fraunces) and body copy (Hanken)
	// swap in sooner — a small LCP win. Vite resolves these to the same hashed
	// URLs the @fontsource CSS requests, so there's no duplicate download. The
	// Latin-ext / Vietnamese / Cyrillic subsets stay lazy (rare glyphs).
	import frauncesLatin from '@fontsource-variable/fraunces/files/fraunces-latin-wght-normal.woff2?url';
	import hankenLatin from '@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2?url';
	// Each non-Latin script's faces, and the reader's optional ones, as their own
	// stylesheets: @font-face rules only the pages that draw them should wait on
	// (see app.css's header and #lib/fontSheets).
	import { SCRIPT_FONTS, READER_FONTS_SHEET, READER_SHEET_FONTS, linkSheet } from '#lib/fontSheets.ts';

	let { children } = $props();
	const t = i18n.t;

	// The church-website widget (#lib/embed): a bare card inside another
	// site's iframe. No nav, footer or tab bar, and nothing that prompts —
	// no One Tap, install or update toasts, feedback button or service worker
	// — and its look is the one the host page asked for (?theme=), not the
	// reader's stored theme. No sign-in either: it shows only public picks, and
	// a reader's session has no business restoring (or syncing) inside a
	// church's page, so Supabase is never loaded there. By path as well as by
	// route: a 404 under /embed/ is a frameable document too (render.yaml), so
	// it must not grow the site's nav and sign-in inside someone else's page.
	const embedded = $derived(isEmbedRoute(page.route.id) || isEmbedPath(page.url.pathname));

	// The phone app's native shell (safe areas, outside links, Android's Back,
	// the splash) — before the first render, so <html data-app> is on when the
	// page first paints. Compiled out of the website (IS_APP is a constant).
	if (IS_APP && browser) {
		startAppShell({
			// A path with no page of ours (goto refuses it) is a plain load.
			navigate: (path) => goto(path).catch(() => location.assign(path)),
			isRoot: () => page.route.id === '/',
			siteUrl: SITE_URL
		});
	}

	// The rarely-used global overlays load on first use, not with every page
	// (#lib/lazyComponent): the triggers stay here, the code comes when one fires.
	// ⌘K palette — on the shortcut or the nav's search button (paletteUi.open).
	const commandPalette = lazyComponent(() => import('#lib/components/CommandPalette.svelte'));
	// The sign-up sheet — when a prompt opens it (signInSheet.open).
	const signInSheetUi = lazyComponent(() => import('#lib/components/SignInSheet.svelte'));
	// The toast stack (an aria-live region, so mounted before its first message)
	// and One Tap (which waits seconds before asking anyway) — on idle after load.
	const pwaToasts = lazyComponent(() => import('#lib/components/PwaToasts.svelte'));
	const oneTap = lazyComponent(() => import('#lib/components/OneTap.svelte'));
	// The logo's feast marks (Pentecost's flames, the Christmas star, the Easter
	// lily) burn a few days a year, so their code, and the church calendar's,
	// comes on idle, not with every page.
	const logoMarks = lazyComponent(() => import('#lib/components/LogoMarks.svelte'));
	// The installed app's own way around (no browser chrome there): the "•••"
	// page menu and the edge swipe — never loaded on the website in a tab.
	// The swipe is the home-screen web app's only: the native app's web view
	// does it itself (iOS's back-forward gesture, Android's system Back).
	let chrome = $state<typeof import('#lib/appChrome.ts')>();
	$effect(() => {
		if (appNav.enabled && !embedded && !chrome) void import('#lib/appChrome.ts').then((m) => (chrome = m));
	});
	// iOS only: there an installed web app has no back gesture at all; the
	// native app's web view has its own, and Android's system Back already
	// goes back (a page-level swipe beside the browser's own would step twice).
	const withSwipe = $derived(!!chrome && !IS_APP && chrome.appleTouch && !embedded);
	// "Back to reading" — on the website too: a detour out of a chapter loses
	// the place in a browser tab just as easily. What notices the detour (and
	// draws the pill) loads with the first reading surface.
	let detour = $state<typeof import('#lib/readingDetour.ts')>();
	$effect(() => {
		if (inReader && !detour) void import('#lib/readingDetour.ts').then((m) => (detour = m));
	});
	$effect(() => {
		if (paletteUi.open) commandPalette.load();
	});
	$effect(() => {
		if (auth.enabled && signInSheet.open) signInSheetUi.load();
	});
	onMount(() =>
		onIdle(() => {
			if (embedded) return;
			pwaToasts.load();
			logoMarks.load();
			if (auth.enabled && ONE_TAP_ENABLED) oneTap.load();
		})
	);

	// The phone's home-screen widgets (Today, Continue) are fed from here, once
	// the page is idle; app only — the website's bundle has none of it.
	let widgetSync: typeof import('#lib/widgetSync.ts') | undefined;
	if (IS_APP) {
		onMount(() => {
			let stop: (() => void) | undefined;
			const cancelIdle = onIdle(() => {
				void import('#lib/widgetSync.ts').then((m) => {
					widgetSync = m;
					stop = m.startWidgetSync();
				});
			});
			return () => {
				cancelIdle();
				stop?.();
			};
		});
	}

	// Chinese, Japanese and Korean fonts are not in the app's bundle: fetch the
	// packs this phone needs (#lib/cjkFonts) — the locale's, the phone's own
	// language's, every downloaded book's — at launch and as the locale changes
	// (it does nothing for a navigation that keeps the locale). App only; the
	// website links fonts-<lang>.css instead.
	if (IS_APP) {
		$effect(() => {
			const locale = getLocale();
			void page.url.pathname;
			void import('#lib/cjkFonts.ts').then((m) => m.startCjkFonts(locale));
		});
	}

	// ⌘K / Ctrl+K toggles the palette from anywhere. It lives here rather than
	// in CommandPalette so the very first press works before the palette's code
	// has loaded; flipping the flag is what loads it.
	// Not in the church widget: the palette's results navigate in place.
	function onWindowKeydown(e: KeyboardEvent) {
		if (embedded) return;
		if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
			e.preventDefault();
			paletteUi.toggle();
		}
	}

	onMount(() => {
		// The first visit's logo ink-in (app.html sets data-ink): once it has
		// played, drop the flag, or the nav re-inks every time it mounts again
		// (back from a chapter, out of focus mode).
		const de = document.documentElement;
		if (de.hasAttribute('data-ink')) {
			const inked = (e: AnimationEvent) => {
				if (e.animationName !== 'brand-ink') return;
				de.removeAttribute('data-ink');
				document.removeEventListener('animationend', inked);
			};
			document.addEventListener('animationend', inked);
		}
		theme.init(embedded ? embedTheme(page.url.searchParams.get('theme')) : undefined);
		siteFont.init();
		palette.init();
		readerPrefs.init();
		pageWidth.init();
		if (!/Mac|iPhone|iPad/.test(navigator.platform)) searchKbd = 'Ctrl K';
		if (!embedded) auth.init();
		if (!embedded) pwa.init();
		// Cookieless pageview analytics; no-ops unless PUBLIC_PLAUSIBLE_DOMAIN is
		// set. The script self-tracks SPA route changes from here on.
		initAnalytics();
		// A visit an AI assistant sent (ChatGPT, Perplexity…) is counted as its
		// own channel, once per load — #lib/aiReferral.
		if (!embedded) reportAiReferral();
		// Field INP attribution (`Slow tap` events) and, sampled, the first load's
		// LCP + TTFB (`Page load`); loads after idle, off with analytics — see #lib/webVitals.
		initWebVitals(getLocale());
		if (!embedded) install.init();
		if (!embedded) appNav.init();
	});

	// A plan's daily email asked for while signed out is turned on here, the
	// moment an account exists, however it arrived (#lib/planEmail). Loaded only
	// when a choice is held, so the plan schedules stay out of every page's bundle.
	$effect(() => {
		// untrack: applying writes the plan schedules, which this shouldn't depend on.
		if (auth.user && untrack(hasHeldPlanEmail))
			void import('#lib/planEmail.ts').then((m) => m.applyHeldPlanEmail());
	});

	// A navigation into another locale must be a full document load: the
	// locale (messages, <html lang/dir>) is fixed per document, so a client-side
	// hop between /ar/… and /… kept the old one's direction. Cancelled and
	// re-issued as a real load — a history PUSH, so a cross-locale goto loses
	// its options (none exists today; use location.replace for one).
	// Links you write by hand: also mark them data-sveltekit-reload, which
	// stops a hover preload running the target's load in the wrong locale.
	beforeNavigate(({ from, to, type, cancel }) => {
		midBook.navigated();
		// The page being left, named for the Back button that will return to it.
		appNav.leaving(
			document.querySelector('main h1')?.textContent || document.title
		);
		detour?.noteDetour(from, to, type, page.data);
		// The church widget's document may sit in any site's frame (render.yaml
		// lets only [/<lang>]/embed/* be framed). A client-side hop out of it —
		// an error page's link, say — would bring the full site, sign-in
		// included, into that frame without a new document for the browser to
		// refuse, so while framed, anything leaving /embed/ opens in a new tab.
		if (
			window.top !== window.self &&
			from &&
			isEmbedPath(from.url.pathname) &&
			to &&
			!isEmbedPath(to.url.pathname) &&
			type !== 'leave'
		) {
			cancel();
			if (type !== 'popstate') window.open(to.url.href, '_blank', 'noopener');
			return;
		}
		if (type === 'leave' || type === 'popstate' || !to) return;
		// A deploy since this tab opened (#lib/staleBuild noticed a missing file
		// and `updated.check()` confirmed it): load the new build rather than
		// ask the old one for files that are gone. Back/Forward are left to
		// SvelteKit, which reloads by itself if the route file is missing.
		if (!updated.current && !crossesLocale(from?.url, to.url)) return;
		cancel();
		location.assign(to.url.href);
	});

	// A tapped cover flies into the book page it opens (#lib/coverFlight;
	// the tap is noted by <svelte:document> below).
	onNavigate(flyCover);
	onNavigate(turnChapter);

	// Leaving a chapter is the safe moment to take a waiting app update.
	afterNavigate(({ from, to, type }) => {
		pwa.navigated();
		appNav.arrived(type);
		rememberSection(to?.url);
		if (isReaderRoute(to?.route.id ?? null)) appNav.detour = null;
		notePageView(to?.route.id);
		// Focus mode hides this layout's nav and footer, and only the reading
		// surfaces carry a way out of it (FocusExit, Escape). It was never reset,
		// so any link out of the text — breadcrumb, scripture chip, colophon, the
		// plan-day redirect — landed on a page with no nav and no exit. Keep it
		// across chapter-to-chapter turns (same route), drop it on anything else.
		if (from?.route.id !== to?.route.id) readerUi.exitFocus();
		install.touch();
		// A chapter just opened has saved the reader's place: the Continue widget.
		widgetSync?.syncWidgetsSoon();
	});

	// The reader's optional faces, once the reader has picked one:
	// --reading-font is applied after hydration too, so the sheet lands with the
	// choice.
	$effect(() => {
		if (READER_SHEET_FONTS.includes(readerPrefs.font)) linkSheet(READER_FONTS_SHEET);
	});

	// Reflect the URL locale on <html> for accessibility + correct hyphenation.
	$effect(() => {
		if (browser) {
			// Only when they differ: the prerendered <html> already carries both,
			// and writing an attribute — even to the value it has — makes Chromium
			// restyle the whole document for `:lang()` / `[dir]` rules. That was
			// ~120 ms on a throttled phone right after hydration (trace,
			// 2026-12-22), a long task a first tap waits behind (INP).
			const de = document.documentElement;
			const lang = getLocale();
			const dir = getTextDirection(lang);
			if (de.lang !== lang) de.lang = lang;
			if (de.dir !== dir) de.dir = dir;
		}
	});

	// When signed in, mirror preference changes back to the profile (debounced).
	$effect(() => {
		// touch the values so the effect tracks them
		void theme.current;
		void palette.current;
		void readingGoal.perWeek;
		void readerPrefs.own.scale;
		void listen.ownRate;
		void listen.voiceURI;
		if (auth.user) auth.pushPrefs();
	});

	// App destinations only — About Us and Contact live in the footer (matching
	// Take Root, whose app nav carries five primary destinations).
	// Home (chrome) then the content types, whose order is shared with the
	// footer and command palette via `primaryNav` so the three can't drift (F2):
	// the Bible sits between Books and Topics where its books have shipped.
	// Home is chrome, not a section, so it has no hue and keeps the accent.
	// localizeSlashed: /bible/ is a slashed page (the others are unchanged by it).
	const NAV = $derived<{ href: string; label: string; icon: IconName; section?: NavSection }[]>([
		{ href: '/', label: t('nav.home'), icon: 'grid' },
		...primaryNav(lang.current).map((d) => ({
			href: d.href,
			label: t(d.labelKey),
			icon: d.icon,
			section: d.section
		}))
	]);

	// The reroute hook strips the locale prefix before routing, so page.route.id
	// is the canonical path ("/books", "/books/[slug]") — compare against that.
	// Book Series hangs off Books (its breadcrumb and the Books page's rail) and
	// has no nav slot of its own, so its pages keep Books lit.
	// A book of the Bible's page belongs to the Bible tab, not Books: its book
	// is off the Books shelves (`splitBible`). Read off the page's own data.
	const onBibleBook = $derived(
		(page.route.id ?? '').startsWith('/books/[slug]') &&
			!!(page.data as { book?: { series?: { slug: string } | null } }).book &&
			isBibleBook((page.data as { book: { series?: { slug: string } | null } }).book)
	);
	const isActive = (href: string) => {
		const route = page.route.id ?? '';
		if (href === '/') return route === '/';
		if (onBibleBook) return href === BIBLE_PATH;
		return route.startsWith(href) || (href === '/books' && route.startsWith(SERIES_DEST.href));
	};

	/** The library section whose front page this is, if it is one: phones get
	 *  the row of sections there (LibrarySections). Not on an error. */
	const sectionFront = $derived(
		page.error ? undefined : primaryNav(lang.current).find((d) => d.href === page.route.id)?.href
	);

	// Tablet "More ▾" (768–1023px only, by app.css): the destinations the
	// one-row bar has no room for — the sections whose links are hidden there
	// (the Bible where it is in the bar, and Biographies), then Originals and
	// (in English) the hubs the footer carries.
	let navMoreOpen = $state(false);
	// English-only hubs stay unlocalized (the footer's rule), so each item
	// carries its final href; `active` is matched on the route path.
	const navMore = $derived(
		[
			...primaryNav(lang.current)
				.filter((d) => TABLET_MORE_SECTIONS.includes(d.section))
				.map((d) => ({ path: d.href, href: localizeSlashed(d.href), label: t(d.labelKey), section: d.section })),
			{ path: ORIGINALS_DEST.href, href: localizeHref(ORIGINALS_DEST.href), label: t(ORIGINALS_DEST.labelKey) },
			// The English-only hubs.
			...hubDests(lang.current).map((d) => ({
				path: d.href,
				href: localizeSlashed(d.href),
				label: t(d.labelKey)
			}))
		].map((d) => ({ section: undefined, ...d, active: isActive(d.path) }))
	);
	const navMoreActive = $derived(navMore.some((d) => d.active));

	// Sections remember the page you left them on: in the app, tapping Books
	// from Sermons returns to the book you were on; tapping Books while in
	// Books goes to its front page (the link's own href).
	function rememberSection(url: URL | undefined) {
		// Not a chapter or sermon: a section returns to a shelf page, not into
		// the text (the reader keeps its own place, and Continue offers it).
		if (!url || isReaderRoute(page.route.id)) return;
		for (const item of NAV) {
			if (item.href !== '/' && isActive(item.href)) appNav.rememberSection(item.href, url.pathname + url.search);
		}
	}
	function onSectionClick(e: MouseEvent, href: string) {
		navOpen = false;
		if (href === '/' || e.metaKey || e.ctrlKey || e.shiftKey) return;
		const target = appNav.sectionTarget(href, isActive(href));
		if (!target) return;
		e.preventDefault();
		void goto(target);
	}

	// Mobile nav drawer (collapsed behind a hamburger on small screens).
	let navOpen = $state(false);
	// The search shortcut hint (the palette answers both ⌘K and Ctrl+K):
	// prerendered as ⌘K, respelt on mount off Apple platforms; CSS hides it on
	// touch devices.
	let searchKbd = $state('⌘K');
	let navEl = $state<HTMLElement>();

	/** Reading surfaces carry their OWN slim bar instead of the site chrome. */
	const inReader = $derived(isReaderRoute(page.route.id));
	// The site nav and footer step away on the reading surfaces (design #7) and
	// in focus mode: a chapter or a sermon is read under ONE slim bar of its
	// own, whose "⋯" group carries the site's destinations (ReaderSiteLinks)
	// and whose title links back to the book. Known from the route id, so a
	// prerendered page paints without them — nothing comes or goes on hydrate.
	// An ERROR under a reader route (a 404 chapter or sermon) keeps the chrome:
	// the reader page, and its bar, never mounts there.
	const siteChrome = $derived(!embedded && !(inReader && !page.error) && !readerUi.focus);
	// The app's status-bar strip matches what sits under it (app.css,
	// `data-app-top`): the pinned nav, or the page's own ground where there is
	// no nav.
	$effect(() => {
		if (IS_APP) document.documentElement.dataset.appTop = siteChrome ? 'nav' : 'none';
	});
	// The phone tab bar (TabBar; phones only, by its CSS). Not on the reading
	// surfaces, whose own bottom bar holds that edge; not in focus mode; not
	// while the Listen bar holds it. Where it shows (TabBar publishes
	// --tabbar-h), the top bar sheds its hamburger, gear and sign-in button —
	// they live in its "More" sheet (app.css); a signed-in avatar stays.
	// Not in the admin either: it's a working console, where the bar and its
	// floating + only cover the tables (the top bar's menu comes back without it).
	const inAdmin = $derived(isAdminRoute(page.route.id ?? ''));
	// …and without the public menu and footer, which belong to the reader's site:
	// the bar keeps the logo, search, settings and account, plus "View site". A
	// page that failed to load has no admin menu, so it keeps the site's.
	const adminFrame = $derived(inAdmin && !page.error);
	const withTabBar = $derived(siteChrome && listen.status === 'idle' && !inAdmin);

	// Publish the bar's RENDERED height so the handful of pages with their own
	// sticky sub-bar (search filters, the biographies index) can sit below it
	// rather than under it. Measured rather than assumed: the bar wraps when the
	// mobile drawer opens, and its height changes with the type scale.
	//
	// This is a FACT about the nav, not a policy about who should clear it: 0
	// exactly where the nav is not rendered at all (a reading surface, focus
	// mode), the measured height everywhere it is. Not measured synchronously:
	// nothing pins to the nav in its first frame (the per-breakpoint estimate on
	// `.app-root` covers it), and a synchronous read forces a layout of the
	// half-built page inside the startup task a first tap waits behind (mobile
	// INP) — so leave it to the observer.
	let navH = $state(0);
	$effect(() => {
		if (!navEl) return;
		const ro = new ResizeObserver(([entry]) => {
			navH = Math.round(entry.target.getBoundingClientRect().height);
		});
		ro.observe(navEl);
		return () => ro.disconnect();
	});
	// Published as --appnav-h: where the nav is not rendered (reading surfaces,
	// focus mode), only the phone app's status strip sits above the page
	// (`--safe-top`; unset, so 0, on the website); the measured height once
	// there is a nav; and nothing before that, so the per-breakpoint estimate on
	// `.app-root` (app.css) holds for a prerendered browse page.
	const shortTouch = mediaFlag(SHORT_TOUCH);
	const appnavH = $derived(
		// A phone held sideways: the bar scrolls away with the page (app.css), so
		// nothing pins beneath it.
		!siteChrome || shortTouch.matches ? '--appnav-h: var(--safe-top, 0px); ' : navH ? `--appnav-h: ${navH}px; ` : ''
	);
	// …and hand it to script (readerUi.navHeight) for pages that must clear it.
	$effect(() => {
		readerUi.navHeight = shortTouch.matches ? 0 : navH;
	});

	// The API is a separate origin in production (api.ochorus.com). Prerendered
	// pages bake their content, but the personal blocks (Continue reading,
	// Today's reading) and every SPA navigation fetch from it, so warming DNS +
	// TLS up front shaves the first API round-trip. `crossorigin` because those
	// fetches are cross-origin CORS; empty API_BASE_URL means same-origin, where
	// a preconnect would be pointless.
	const apiOrigin = API_BASE_URL && /^https?:\/\//.test(API_BASE_URL)
		? new URL(API_BASE_URL).origin
		: '';
</script>

<svelte:head>
	{#if apiOrigin}
		<link rel="preconnect" href={apiOrigin} crossorigin="anonymous" />
	{/if}
	<link rel="preload" href={frauncesLatin} as="font" type="font/woff2" crossorigin="anonymous" />
	<link rel="preload" href={hankenLatin} as="font" type="font/woff2" crossorigin="anonymous" />
	<!-- This document's script faces, before first paint (none for Latin). -->
	{#if SCRIPT_FONTS[getLocale()]}
		<link rel="stylesheet" href={SCRIPT_FONTS[getLocale()]} />
	{/if}
	<!-- Feed autodiscovery: browsers and readers surface the "new works" Atom feed. -->
	<link rel="alternate" type="application/atom+xml" title="Ochorus — New in the Library" href="/feed.xml" />
</svelte:head>

<svelte:window onkeydown={onWindowKeydown} />
<svelte:document onclickcapture={noteCoverTap} />

<div
	class="app-root flex min-h-screen flex-col"
	style="--reading-scale: {readerPrefs.own.scale}; --reading-measure: {MEASURE[
		readerPrefs.own.measure
	]}; {pageWidth.css} {appnavH}padding-bottom: var(--tabbar-h, 0px)"
>
	<a href="#main" class="skip-link">{t('a11y.skipToContent')}</a>
	<!-- Defines the logo <symbol>s once; every BrandMark / BrandGlyph <use>s one. -->
	<BrandSprite />
	{#if siteChrome}
		<nav
			class="appnav"
			aria-label={t('a11y.mainNav')}
			bind:this={navEl}
			use:dismissable={{ open: navOpen, onDismiss: () => (navOpen = false) }}
		>
			<div class="appnav-inner chrome-col">
			<div class="navstart">
			<!-- The installed app's Back (AppBackButton; none in a browser tab). -->
			{#if chrome}<chrome.BackButton />{/if}
			<!-- No separate wordmark: the logo carries "Ochorus" in the artwork. -->
			<a class="brand" href={localizeHref('/')}><BrandMark height="calc(42px * var(--brand-k, 1))" />{#if logoMarks.component}<logoMarks.component />{/if}</a>
			</div>
			{#if !adminFrame}
			<button
				class="navtoggle"
				aria-label={t('a11y.menu')}
				aria-expanded={navOpen}
				onclick={() => (navOpen = !navOpen)}
			>
				{#if navOpen}
					<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" /></svg>
				{:else}
					<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
				{/if}
			</button>
			<!-- No focus trap: this is a disclosure, not a modal. It pushes the page
			     down rather than covering it, Escape and an outside click both close
			     it, and focusTrap is built for overlays that MOUNT on open — applied
			     to an always-rendered element it would seize focus on page load. -->
			<div class="navmenu" class:open={navOpen}>
				<div class="navlinks">
					{#each NAV as item (item.href)}
						<a
							href={localizeSlashed(item.href)}
							class:active={isActive(item.href)}
							aria-current={isActive(item.href) ? 'page' : undefined}
							data-section={item.section}
							data-home={item.href === '/' ? '' : undefined}
							onclick={(e) => onSectionClick(e, item.href)}><Icon name={item.icon} />{item.label}</a
						>
					{/each}
				</div>
				<div class="navmore" use:dismissable={{ open: navMoreOpen, onDismiss: () => (navMoreOpen = false) }}>
					<button
						class="navmore-btn"
						class:active={navMoreActive}
						data-here={navMore.find((d) => d.active)?.section}
						aria-expanded={navMoreOpen}
						aria-controls={navMoreOpen ? 'nav-more' : undefined}
						onclick={() => (navMoreOpen = !navMoreOpen)}
						>{t('nav.more')}<Icon name="chevron-right" size={16} mirror={false} class="rotate-90" /></button
					>
					{#if navMoreOpen}
						<div id="nav-more" class="account-menu navmore-menu" role="group" aria-label={t('nav.more')}>
							{#each navMore as d (d.path)}
								<a
									href={d.href}
									class="account-item"
									data-section={d.section}
									aria-current={d.active ? 'page' : undefined}
									onclick={() => (navMoreOpen = false)}>{d.label}</a
								>
							{/each}
						</div>
					{/if}
				</div>
			</div>
			{:else}
			<!-- The menu's (empty) middle track, so the controls stay at the end. -->
			<span class="hidden md:block"></span>
			{/if}
			<div class="navctl">
					<!-- English like the rest of the admin. -->
					{#if adminFrame}<a href="/" class="whitespace-nowrap text-small font-semibold text-accent">View site</a>{/if}
					<!-- Stands aside while the home hero's own search field is on
					     screen (heroSearch): one search box at a time. -->
					<button
						class="navsearch"
						class:navsearch-away={heroSearch.visible}
						onclick={() => {
							// On a phone the search page is the search screen: full height,
							// recent searches and suggestions, no keyboard-hint row. The
							// palette (a desktop pop-over, still ⌘K) hid its results under
							// the keyboard there (phone review 2026-12-18).
							if (window.matchMedia('(max-width: 639.98px)').matches) {
								// The keyboard opens with the tap (#lib/searchKeyboard);
								// no focus reset, or arriving would close it again. That
								// option also keeps the scroll position, so go to the top.
								if ((page.route.id ?? '') !== '/search') openSearchKeyboard(t('nav.search'));
								goto(localizeSlashed('/search'), { reset: false }).then(() => window.scrollTo(0, 0));
							} else paletteUi.openPalette();
						}}
						onpointerenter={() => commandPalette.load()}
						onfocus={() => commandPalette.load()}
						aria-label={t('nav.search')}
						title={t('nav.search')}
					>
						<Icon name="search" size={18} />
						<span class="navsearch-label" aria-hidden="true">{t('nav.search')}</span>
						<kbd class="navsearch-kbd" aria-hidden="true">{searchKbd}</kbd>
					</button>
					<!-- No language control here, deliberately. Switching locale lives in
					     two places instead: the footer strip below, and Settings.

					     A header dropdown had to list EVERY UI locale to be worth its
					     slot, and that made the chrome contradict itself — hi appeared in
					     the header while the footer strip, the sitemap and hreflang all
					     omit it, because hi has nothing to read yet. Two controls a
					     screen apart offering different language lists reads as a bug
					     whichever one you notice first. The footer strip is the promise
					     ("Ochorus is available in your language") and Settings is the
					     escape hatch that still carries the full `lang.available` list,
					     so a reader who wants a wired-but-empty locale can have it
					     without us advertising it. -->
					<!-- Quick settings: gear opens a theme + reading-width popover (the
					     full Settings page is still linked from the account menu). -->
					<QuickSettings />
					{#if chrome}<chrome.PageMenu />{/if}
					<AccountMenu />
			</div>
			</div>
		</nav>
	{/if}

	{#if siteChrome && sectionFront}<LibrarySections current={sectionFront} />{/if}
	<main id="main" class="flex-1" class:fold-main={siteChrome}>
		{@render children()}
	</main>

	{#if siteChrome && !adminFrame}
		<SiteFooter />
	{/if}
</div>

{#if withTabBar}
	<TabBar />
{/if}
{#if siteChrome && appNav.detour && detour}<detour.ReadingReturn />{/if}
{#if chrome && withSwipe}<chrome.EdgeSwipe disabled={inReader} />{/if}
{#if commandPalette.component}<commandPalette.component />{/if}
{#if pwaToasts.component}<pwaToasts.component />{/if}
{#if auth.enabled && signInSheetUi.component}<signInSheetUi.component />{/if}
{#if auth.enabled && ONE_TAP_ENABLED && oneTap.component}<oneTap.component />{/if}

<!-- The floating feedback button — signed-in only, hidden in focus mode and over
     the admin console (it self-gates). Opens its own FeedbackDialog. -->
{#if !embedded}<FeedbackFab />{/if}

<!-- Sign-out asked for with changes still on this device only (both the
     account dropdown and settings route through auth.signOut). -->
{#if auth.signOutBlocked}
	{#await import('#lib/components/UnsyncedSignOutDialog.svelte') then { default: UnsyncedSignOutDialog }}
		<UnsyncedSignOutDialog />
	{/await}
{/if}

<!-- Sign in with Apple just made a new account behind Hide My Email: ask once
     whether the reader already has one (iPhone app only; see auth.appleRelayPrompt). -->
{#if auth.appleRelayPrompt}
	{#await import('#lib/components/AppleRelayPrompt.svelte') then { default: AppleRelayPrompt }}
		<AppleRelayPrompt />
	{/await}
{/if}
