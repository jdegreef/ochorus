<script lang="ts">
	import { assetUrl } from '#lib/assetUrl.ts';
	import { define } from '#lib/define.svelte.ts';
	import { mediaFlag } from '#lib/mediaFlag.svelte.ts';
	import { PHONE } from '#lib/breakpoints.ts';
	import ForPromo from '#lib/components/ForPromo.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import ProgressBar from '#lib/components/ProgressBar.svelte';
	import { readerBookmark } from '#lib/readerBookmark.svelte.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import { onMount, tick, type Component } from 'svelte';
	import { holdFlag, READING_FLAG } from '#lib/presenceFlag.ts';
	import { type Sermon, type SermonSummary, formatLifespan, isTranslated, listSermons } from '#lib/library-public.ts';
	import { MEASURE_REM, readerPrefs } from '#lib/readerPrefs.svelte.ts';
	import { readerUi } from '#lib/readerUi.svelte.ts';
	import { nextBarHidden } from '#lib/readerAutohide.ts';
	import FocusExit from '#lib/components/FocusExit.svelte';
	import LanguageFallbackNotice from '#lib/components/LanguageFallbackNotice.svelte';
	import { editionSeo, languageFallback } from '#lib/languageFallback.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import {
		contentLang,
		readingTime,
		listenTime,
		minutesLeft as minutesLeftOf,
		preachedYear,
		HEADER_OFFSET
	} from '#lib/reading.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { hasLocalizedSermonCard } from '#lib/sermonOgLocales.ts';
	import { listen } from '#lib/listen.svelte.ts';
	import { scripture } from '#lib/scripture.svelte.ts';
	import { page } from '$app/state';
	import { replaceState } from '$app/navigation';
	import { wantsListen, withoutListen } from '#lib/listenOnArrival.ts';
	import { buildOutline, type OutlineEntry } from '#lib/sermonOutline.ts';
	import { scrollSpy, jumpToSection } from '#lib/scrollSpy.svelte.ts';
	import { absUrl, jsonLd, breadcrumbLd, truncateMeta, stripHtml, faqPage, toQa, publisherLd, authorNodeId } from '#lib/seo.ts';
	import { focusTrap } from '#lib/actions/focusTrap.ts';
	import { dismissable } from '#lib/actions/dismissable.ts';
	import { hasNativeShare, nativeShare, shareLinks } from '#lib/share.ts';
	import { favorites } from '#lib/favorites.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { authorLdType, authorPath } from '#lib/originals.ts';
	import { portraitPosition } from '#lib/portraits.ts';
	import Reader from '#lib/components/Reader.svelte';
	import ReaderControls from '#lib/components/ReaderControls.svelte';
	import ReaderSiteLinks from '#lib/components/ReaderSiteLinks.svelte';
	import Seo from '#lib/components/Seo.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import CitePanel from '#lib/components/CitePanel.svelte';
	import ScriptureEpigraph from '#lib/components/ScriptureEpigraph.svelte';
	import FootFeedback from '#lib/components/FootFeedback.svelte';
	import { auth } from '#lib/auth.svelte.ts';
	import { adminWorkHref } from '#lib/adminLinks.ts';

	// A page of reading text is open (app.css CANDLELIGHT; #lib/presenceFlag).
	$effect(() => holdFlag(document.documentElement, READING_FLAG));

	let { data } = $props();
	const sermon = $derived(data.sermon as Sermon);
	const t = i18n.t;

	/**
	 * Escape leaves focus (immersive) mode. readerUi.exitFocus() existed and
	 * nothing on this page called it, so the only way out was finding the
	 * floating "Exit focus" pill. The outline drawer runs its own focus trap
	 * with an onEscape, so it keeps handling its own key.
	 */
	function onKeydown(e: KeyboardEvent) {
		if (e.key !== 'Escape' || e.metaKey || e.ctrlKey || e.altKey) return;
		// An open popover closes on its own Escape; leaving focus mode on the
		// same press lost both at once.
		if (outlineOpen || define.open || scripture.open || !readerUi.focus) return;
		e.preventDefault();
		readerUi.exitFocus();
	}

	// The reader owns the prose and everything that reads it; this page owns its
	// own chrome. `body` comes back out for the outline, `frac` for the progress
	// bar, and the instance for the Listen button.
	let reader = $state<Reader | undefined>();
	let body = $state<HTMLElement | undefined>();
	let frac = $state(0);
	const minsLeft = $derived(minutesLeftOf(sermon.word_count, frac));

	// --- Bookmarks ------------------------------------------------------------
	// The paragraph at the top of the screen — the single-document Reader's
	// bookmark, shared with the biography and article pages.
	const bookmark = readerBookmark({
		kind: 'sermon',
		slug: () => sermon.slug,
		title: () => sermon.title,
		reader: () => reader,
		body: () => body,
		frac: () => frac
	});

	// Other sermons on the same Bible book, fetched client-side (page is
	// prerendered; the list is small and cached by the browser).
	let related = $state<SermonSummary[]>([]);

	// --- Jump-to-section outline ----------------------------------------------
	// Built from the rendered body once it's in the page (headings + the classic
	// "I. / II. / III." homiletic points). Shown only when there's real structure
	// to navigate.
	let outline = $state<OutlineEntry[]>([]);
	/** The head's two folds, on a phone only (see .phone-fold). */
	let summaryOpen = $state(false);
	let pointsOpen = $state(false);
	let outlineOpen = $state(false);
	// Where the popover hangs: measured from the toggle that opened it, so it
	// drops just under that button instead of a guessed offset that sat over the
	// global nav and missed a bar that tracks --reading-measure.
	let outlinePos = $state('');

	function toggleOutline(e: MouseEvent) {
		if (outlineOpen) {
			outlineOpen = false;
			return;
		}
		const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
		const vw = document.documentElement.clientWidth;
		const rtl = getComputedStyle(document.documentElement).direction === 'rtl';
		// inset-inline-end: the gap from the viewport's end edge to the button's.
		const end = Math.max(12, rtl ? r.left : vw - r.right);
		// …and never wider than the room left before the start edge, or on a
		// phone (toggle well in from the end) it ran off the screen.
		outlinePos =
			`top: ${Math.round(r.bottom + 6)}px; inset-inline-end: ${Math.round(end)}px; ` +
			`max-width: ${Math.round(vw - end - 12)}px`;
		outlineOpen = true;
	}

	// The top bar's "⋯" group (save, share, focus — plus bookmark on phones) —
	// the chapter reader's pattern, so the two bars read the same.
	let moreOpen = $state(false);
	/** Close the "⋯" group, then run the chosen action. */
	const fromMore = (action: () => void) => () => {
		moreOpen = false;
		action();
	};
	const saved = $derived(favorites.has('sermon', sermon.slug));
	const shareLabel = $derived(`${sermon.title} — ${sermon.author_name}`);
	// Share from the "⋯" group (#lib/share, as ShareButton): the OS sheet
	// where there is one. Where there isn't — or it fails for any reason but
	// a dismissal — the row becomes Copy link and the fallback targets appear
	// under it, with the menu left open to pick from.
	let showTargets = $state(false);
	let copied = $state(false);
	let copyTimer: ReturnType<typeof setTimeout> | undefined;
	$effect(() => () => clearTimeout(copyTimer));
	async function shareFromMore() {
		if (!showTargets) {
			const r = await nativeShare(shareLabel, canonical);
			if (r !== 'unavailable') {
				moreOpen = false;
				return;
			}
			showTargets = true;
			return;
		}
		try {
			await navigator.clipboard.writeText(canonical);
			copied = true;
			clearTimeout(copyTimer);
			copyTimer = setTimeout(() => (copied = false), 1500);
		} catch {
			// Clipboard blocked: the address bar still holds the link.
		}
	}

	// Phones get the chapter reader's footer row (Listen · + · Aa) instead of
	// Listen and Aa in the top bar. Only one <ReaderControls> mounts — the
	// popover and the phone sheet share readerUi.panelOpen.
	// mediaFlag, not svelte/reactivity's MediaQuery: hydration-safe (false in
	// the prerendered markup), so both `{#if}`s below agree with it.
	const phone = mediaFlag(PHONE);
	const isPhone = $derived(phone.matches);
	/** Whether each margin beside the column — at the reader's own measure and
	 *  size, so not a fixed breakpoint — is at least `gutterRem` wide. Both
	 *  sides, as the column is centred. */
	const marginHolds = (gutterRem: number) =>
		mediaFlag(() => `(min-width: ${MEASURE_REM[readerPrefs.measure] * readerPrefs.scale + 2 * gutterRem}rem)`);
	// The minutes-left pill (its width plus its gap from the text) in the start
	// margin…
	const besideText = marginHolds(9);
	// …and the pinned outline in the end margin (design #29): its gap, its 14rem
	// and a scrollbar's worth of edge. A fixed 1280px breakpoint let a wide
	// measure run the rail over the text, and hid it with room to spare.
	const railFits = marginHolds(18);

	// The footer folds away (slides down) while reading on and returns on the
	// first scroll up, as the chapter's does (nextBarHidden). Folding changes no
	// LAYOUT: the spacer and --foot-h keep the unfolded height, or shrinking them
	// at the sermon's end would clamp scrollY upward, read as a scroll-up, and
	// unfold it again — the chapter's flicker loop (page-design skill).
	let footFolded = $state(false);
	$effect(() => {
		if (!isPhone) return;
		let last = window.scrollY;
		const onScroll = () => {
			const y = window.scrollY;
			footFolded = nextBarHidden(footFolded, y, last, window.innerHeight);
			last = y;
		};
		window.addEventListener('scroll', onScroll, { passive: true });
		return () => window.removeEventListener('scroll', onScroll);
	});
	// Never folded while something the row opened (the Aa sheet) owns the screen.
	const foldActions = $derived(footFolded && !readerUi.panelOpen);

	// The footer's unfolded height, published as --foot-h for the spacer below
	// and for fixed UI that clears it (the selection bar). Removed with the footer.
	let footEl = $state<HTMLElement>();
	$effect(() => {
		const el = footEl;
		if (!el) return;
		const root = document.documentElement;
		const ro = new ResizeObserver(() => {
			if (el.querySelector('.foot-actions.folded')) return;
			root.style.setProperty('--foot-h', `${el.offsetHeight}px`);
		});
		ro.observe(el);
		return () => {
			ro.disconnect();
			root.style.removeProperty('--foot-h');
		};
	});

	/** Listen — the top bar's button and the one by the title: start, stop, or
	 *  resume one paused from the Listen bar (stopping it there lost the place). */
	function toggleListen() {
		if (listen.status === 'idle') reader?.startListening();
		else if (listen.status === 'paused') listen.toggle();
		else listen.stop();
	}

	// Arrived from a "Listen" link (the home page's sermon rows,
	// #lib/listenOnArrival): start once the reader is ready, as its own button
	// would, then drop the request from the URL so a reload or a copied link
	// doesn't start speaking again. Keyed by slug, so a later sermon reached in
	// the same page instance gets its own start.
	let listenAskedFor = '';
	$effect(() => {
		if (!reader || listenAskedFor === sermon.slug || !wantsListen(page.url)) return;
		listenAskedFor = sermon.slug;
		if (listen.offered && listen.status === 'idle') reader.startListening();
		// Before the client router is ready (a fresh load of the link) SvelteKit
		// refuses to rewrite the URL; the request then stays in it, which only
		// means a reload asks again.
		replaceState(withoutListen(page.url), page.state).catch(() => {
			/* leave the URL as it is */
		});
	});

	$effect(() => {
		void sermon.slug; // rebuild when navigating between sermons
		outline = body ? buildOutline(body) : [];
	});
	// The outline pinned beside the text (design #29): wherever the end margin
	// holds it. Below that, the top bar's Outline button opens the same list.
	const showRail = $derived(outline.length >= 2 && railFits.matches && !readerUi.focus);
	// The rail takes over from a popover opened before the window widened (or
	// the text narrowed): one list on screen, and its toggle is about to go.
	$effect(() => {
		if (showRail) outlineOpen = false;
	});
	// Which section the reader is in — for the rail's highlight, so only while
	// it shows. The anchors are headings and "I." points, not section boxes, so
	// a reading `line` a third of the way down: the section is the last whose
	// anchor has passed it, and scrolling back up hands it back to the section
	// above. `--pinned-offset` on the article (below) keeps the jumps landing
	// below the reader bar.
	const spy = scrollSpy(() => (showRail ? outline.map((s) => s.id) : []), { line: 0.3 });

	// Jump to an outline section and close the popover. The landing offset lives
	// in CSS (`.sec-anchor` scroll-margin, below), not scrollTo math. Focus goes
	// to the section, so Tab and a screen reader carry on from there rather than
	// from the list — after the popover's trap has handed focus back to its
	// toggle on closing, hence the tick.
	async function scrollToSection(id: string) {
		spy.set(id);
		jumpToSection(id);
		outlineOpen = false;
		await tick();
		const el = document.getElementById(id);
		if (!el) return;
		if (!el.hasAttribute('tabindex')) el.tabIndex = -1;
		el.focus({ preventScroll: true });
	}

	const initials = (name: string) =>
		name
			.split(' ')
			.filter(Boolean)
			.map((w) => w[0])
			.slice(0, 2)
			.join('')
			.toUpperCase();

	// The sermon's preaching text — the verse(s) it's built on — for the head's
	// epigraph, from the load so it is in the prerendered page (getPreachingText);
	// absent = no epigraph, the reference stays in the eyebrow.
	const preachingText = $derived(data.preachingText);

	/** "1 Peter 2:7" -> "1 Peter"; "Matthew 11:28" -> "Matthew". */
	const refBook = (ref: string) => ref.match(/^(\d?\s?[A-Za-z]+)/)?.[1]?.trim() ?? '';
	const book = $derived(refBook(sermon.scripture_ref || ''));

	// onMount, not $effect: `listSermons` fetches the whole catalogue with no
	// memo, and an effect keyed on `book` would re-issue it on every
	// sermon→sermon navigation just to fill a footer list. (That also means the
	// list doesn't refresh on client-side nav — pre-existing, and a fair thing to
	// fix once `listSermons` is memoised.)
	onMount(() => {
		readerPrefs.init();
		// Related sermons, ranked by shared topic first (the topic tags give
		// relevance a scripture-only match missed), then a shared Bible book — and
		// a sermon with no passage of its own still gets neighbours. Fetched
		// client-side (the page is prerendered; the list is small and browser-cached).
		listSermons(getLang())
			.then((all) => {
				const mine = new Set((sermon.topics ?? []).map((t) => t.slug));
				const scored = all
					.filter((s) => s.slug !== sermon.slug)
					.map((s) => {
						const shared = (s.topics ?? []).filter((t) => mine.has(t.slug)).length;
						const sameBook = book && refBook(s.scripture_ref || '') === book ? 1 : 0;
						return { s, score: shared * 2 + sameBook };
					})
					.filter((x) => x.score > 0)
					.sort((a, b) => b.score - a.score);
				// Capped: an unbounded related list is what the style guide forbids
				// (a card/section must bound its members). Six is enough to browse.
				related = scored.slice(0, 6).map((x) => x.s);
			})
			.catch(() => (related = []));
	});

	// Self-referential canonical + hreflang — an English canonical here would
	// deindex the translated sermon pages. Sermons are per-language rows with no
	// English fallback, so hreflang lists only the locales this sermon exists in.
	const path = $derived(`/sermons/${sermon.slug}/`);
	// A missing edition renders the English one (see languageFallback).
	const fallback = $derived(languageFallback(getLang(), sermon.language));
	const seo = $derived(editionSeo(path, sermon.available_languages, fallback));
	const hreflang = $derived(seo.hreflang);
	const canonical = $derived(seo.canonical);

	onMount(() => (showTargets = !hasNativeShare()));
	const shareTargets = $derived(shareLinks(shareLabel, canonical, t('login.email')));

	const year = $derived(preachedYear(sermon.preached_on));
	// The preacher's years for the byline; "" when the API (or the author) has none.
	const lifespan = $derived(
		formatLifespan(sermon.author_birth_year ?? null, sermon.author_death_year ?? null, t('common.bornPrefix'))
	);

	// --- SEO -------------------------------------------------------------------
	// Description, then structured data (an Article for the sermon plus a
	// breadcrumb). Prefer the written "In brief" summary: it reads as a snippet,
	// where the opening prose of these sermons is usually the scripture epigraph
	// itself ("I am the Lord…") — a Bible quote, not a description of the sermon.
	// Fall back to the opening prose, then the generic template. truncateMeta
	// gives a clean sentence-boundary cut (mirrors the book page).
	const metaDescription = $derived(
		truncateMeta(sermon.summary) ||
			truncateMeta(stripHtml(sermon.body_html)) ||
			t('sermon.metaFallback')
				.replace('%title%', sermon.title)
				.replace('%name%', sermon.author_name)
	);
	// The sermon's own share card — its emblem, passage and title on the house
	// ground (frontend/scripts/generate-sermon-og.mjs). This used to be the
	// AUTHOR PORTRAIT, so every Spurgeon sermon forwarded into a chat as the
	// same photograph of Spurgeon, and a sermon by an author with no portrait
	// forwarded as a bare link. Locales in SERMON_OG_LOCALES draw their own card
	// (French title, French passage); every other language shares the English
	// one. A prerendered page cannot test for a file, so the card's existence is
	// guaranteed by `SermonShareCardTests` instead, per language.
	const ogPath = $derived(
		hasLocalizedSermonCard(sermon.language)
			? `/og/sermons/${sermon.language}/${sermon.slug}.png`
			: `/og/sermons/${sermon.slug}.png`
	);
	const ogImage = $derived(absUrl(ogPath));
	// Scripture reference in the <title>/og:title: a large share of sermon
	// searches are passage-driven ("sermon on Matthew 11:28"), and the reference
	// lived only in the page body — never the title tag search engines weight
	// most. The visible H1 stays the plain title (the passage sits in the
	// eyebrow right above it, and the book page's H1 is the bare title too).
	const titleParts = $derived(
		[sermon.title, sermon.scripture_ref || null, sermon.author_name].filter(Boolean)
	);
	const shareTitle = $derived(titleParts.join(' — '));
	// Every passage the sermon engages, for the JSON-LD `about` (was just the
	// single preaching text). `scripture_refs` already leads with `scripture_ref`
	// when set — same field the visible scripture index reads.
	const aboutRefs = $derived(sermon.scripture_refs ?? []);
	// Topical + scriptural keywords for the Article node.
	const keywords = $derived([
		...new Set([...(sermon.topics ?? []).map((tp) => tp.title), ...aboutRefs])
	]);
	const sermonLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'Article',
			headline: sermon.title,
			// The page's own snippet — the same text as its meta description.
			description: metaDescription,
			// The preacher as the node their author page declares: that page's
			// URL in THIS language (it was always the English one), its @id, and
			// the identifiers that say which person this is.
			author: {
				'@type': authorLdType(sermon.author_slug),
				'@id': authorNodeId(absUrl(localizeHref(authorPath(sermon.author_slug))), authorLdType(sermon.author_slug)),
				name: sermon.author_name,
				url: absUrl(localizeHref(authorPath(sermon.author_slug))),
				sameAs: sermon.author_same_as?.length ? sermon.author_same_as : undefined
			},
			inLanguage: sermon.language,
			url: canonical,
			mainEntityOfPage: { '@type': 'WebPage', '@id': canonical },
			isAccessibleForFree: true,
			datePublished: sermon.preached_on || undefined,
			dateModified: sermon.updated_at || undefined,
			wordCount: sermon.word_count || undefined,
			image: ogImage,
			about: aboutRefs.length ? aboutRefs.map((ref) => ({ '@type': 'Thing', name: ref })) : undefined,
			keywords: keywords.length ? keywords : undefined,
			publisher: publisherLd()
		})
	);
	// The trail for the BreadcrumbList JSON-LD: Home › Sermons › Title, the book
	// page's shape. Not shown — the top bar's "← Sermons" is the one way back
	// (design review #12).
	const crumbs = $derived([
		{ name: t('common.home'), href: '/' },
		{ name: t('nav.sermons'), href: '/sermons' },
		{ name: sermon.title, href: `/sermons/${sermon.slug}` }
	]);
	const crumbsLd = $derived(breadcrumbLd(crumbs));

	// Answered study questions — a "Questions for reflection" section and the
	// matching FAQPage JSON-LD, both from the one `study_questions` array so the
	// markup can never assert a question the page doesn't show. The question/answer
	// TEXT is per-sermon content (already in the sermon's language); the
	// section HEADING is catalogue copy, translated in every locale. (Google restricted FAQ
	// rich results to authoritative sites in 2023; the value here is the unique
	// content and the clean entity signal, not a SERP accordion.)
	const faqItems = $derived(toQa(sermon.study_questions));
	const faqLd = $derived(faqItems.length ? faqPage(faqItems) : '');

	// Each study question can be answered into the reader's Notebook. The box
	// loads on the client once the page is up — the questions themselves are
	// prerendered for search, and the journal store is for the reader alone.
	let ReflectBox = $state<Component<Record<string, unknown>> | null>(null);
	onMount(() => {
		if (!faqItems.length) return;
		import('#lib/components/notebook/ReflectBox.svelte').then(
			(mod) => (ReflectBox = mod.default as unknown as Component<Record<string, unknown>>)
		);
	});

	// Selecting text offers copy-quote / share (with attribution), highlight and
	// note; a single word opens the dictionary — same as the chapter reader.
	const cite = $derived({
		author: sermon.author_name,
		book: sermon.title,
		chapter: '',
		url: page.url.href
	});
</script>

<Seo
	title="{shareTitle} — Ochorus"
	description={metaDescription}
	{canonical}
	{hreflang}
	ogType="article"
	ogTitle={shareTitle}
	{ogImage}
	structuredData={[sermonLd, crumbsLd, faqLd].filter(Boolean)}
/>

<svelte:window onkeydown={onKeydown} />

<!-- Scroll-progress bar, pinned to the very top of the viewport. -->
<div class="read-progress" style="transform: scaleX({frac})" aria-hidden="true"></div>

<!-- Reader top bar -->
{#if !readerUi.focus}
	<div class="reader-chrome sticky top-0 z-(--z-pinned) border-b border-border bg-bg/90 backdrop-blur max-sm:bg-bg/97 max-sm:backdrop-blur-none">
		<!-- Tracks the article below it (same `--reading-measure`, same `px-5`)
		     rather than sitting at a flat 48rem, which was wider than the text at
		     small settings and far narrower at large ones. The floor keeps the
		     controls from crushing at narrow/0.8x; the min() keeps that floor
		     inside a phone. -->
		<div
			class="mx-auto flex items-center justify-between gap-0.5 px-5 py-1.5 sm:gap-3 sm:py-2.5"
			style="max-width: min(max(var(--reading-measure), 32rem), 100%)"
		>
			<!-- Phone bar: Back · which sermon · Outline · "⋯" (the shared one at
			     the end of the row) — the chapter reader's phone bar. Listen and Aa
			     live in the footer row; Bookmark, Save, Share and Focus fold into "⋯". -->
			<div class="flex min-w-0 flex-1 items-center gap-0.5 sm:hidden">
				<a
					href={localizeHref('/sermons')}
					class="btn btn-icon btn-ghost min-w-11 shrink-0"
					aria-label={t('nav.sermons')}
					title={t('nav.sermons')}><Icon name="chevron-left" size={20} /></a
				>
				<div class="min-w-0 flex-1 text-center">
					<div
						class="truncate text-small font-semibold text-text"
						dir="auto"
						lang={contentLang(sermon.language)}
					>
						{sermon.title}
					</div>
					<div class="truncate text-small text-muted"><bdi>{sermon.author_name}</bdi></div>
				</div>
				{#if outline.length >= 2}
					<button
						class="btn btn-icon btn-ghost min-w-11 shrink-0"
						class:text-accent={outlineOpen}
						onclick={toggleOutline}
						aria-label={t('sermon.outline')}
						title={t('sermon.outline')}
						aria-expanded={outlineOpen}><Icon name="list" size={20} /></button
					>
				{/if}
			</div>
			<a
				href={localizeHref('/sermons')}
				class="hidden min-w-0 truncate text-small text-muted hover:text-text sm:block"
				><Arrow back /> {t('nav.sermons')}</a
			>
			<!-- From `sm`, the chapter bar's shape: Outline (where Contents stands) ·
			     Aa · Listen · Bookmark · "⋯", icons with tooltips; Save, Share, Focus
			     and the site's destinations fold into "⋯". -->
			<div class="flex shrink-0 items-center gap-0.5">
				<div class="hidden sm:contents">
					<!-- Not while the outline is pinned beside the text. -->
					{#if outline.length >= 2 && !showRail}
						<button
							class="btn btn-icon btn-ghost"
							class:text-accent={outlineOpen}
							onclick={toggleOutline}
							aria-label={t('sermon.outline')}
							title={t('sermon.outline')}
							aria-expanded={outlineOpen}><Icon name="list" size={18} /></button
						>
					{/if}
					{#if !isPhone}
						<ReaderControls />
					{/if}
					{#if listen.offered && !isPhone}
						<button
							class="btn btn-icon btn-ghost"
							class:text-accent={listen.status !== 'idle'}
							onclick={toggleListen}
							aria-label={t('reader.listen')}
							aria-pressed={listen.status !== 'idle'}
							title={t('reader.listen')}><Icon name="headphones" size={18} /></button
						>
					{/if}
					<button
						class="btn btn-icon btn-ghost"
						class:text-accent={bookmark.current}
						onclick={bookmark.toggle}
						aria-label={t('reader.bookmark')}
						title={bookmark.current ? t('reader.removeBookmark') : t('reader.bookmark')}
						aria-pressed={bookmark.current}><Icon name="bookmark" size={18} /></button
					>
				</div>
				<!-- The one "⋯" group, both bars. Its rows depend on the bar: Bookmark
				     sits in the row from `sm`, so only the phone folds it in here. -->
				<div
					class="relative shrink-0"
					use:dismissable={{ open: moreOpen, onDismiss: () => (moreOpen = false) }}
				>
					<button
						class="btn btn-icon btn-ghost min-w-11 sm:min-w-0"
						onclick={() => (moreOpen = !moreOpen)}
						aria-expanded={moreOpen}
						aria-controls={moreOpen ? 'sermon-more' : undefined}
						aria-label={t('reader.moreTools')}
						title={t('reader.moreTools')}
						><Icon name="more" size={20} class="sm:size-[18px]" /></button
					>
					{#if moreOpen}
						<!-- A labelled group, not role="menu" (no arrow-key roving) — the
						     same treatment as AccountMenu. -->
						<div id="sermon-more" class="account-menu more-group" role="group" aria-label={t('reader.moreTools')}>
							{#if isPhone}
								<button
									class="account-item more-item"
									class:text-accent={bookmark.current}
									onclick={fromMore(bookmark.toggle)}
									aria-pressed={bookmark.current}
									><Icon name="bookmark" size={20} />{bookmark.current
										? t('reader.removeBookmark')
										: t('reader.bookmark')}</button
								>
							{/if}
							<!-- Save to "My Library": the store FavoriteButton toggles. -->
							<button
								class="account-item more-item"
								class:text-accent={saved}
								onclick={fromMore(() => favorites.toggle('sermon', sermon.slug))}
								aria-pressed={saved}
								><Icon name="favorite" size={20} filled={saved} />{saved ? t('fav.saved') : t('fav.save')}</button
							>
							<button class="account-item more-item" onclick={shareFromMore}
								><Icon name="share" size={20} strokeWidth={1.7} /><span aria-live="polite"
									>{copied
										? t('share.linkCopied')
										: showTargets
											? t('share.copyLink')
											: t('reader.share')}</span
								></button
							>
							{#if showTargets}
								{#each shareTargets as st (st.name)}
									<a
										class="account-item more-item share-target"
										href={st.href}
										target={st.newTab ? '_blank' : undefined}
										rel={st.newTab ? 'noopener noreferrer' : undefined}
										onclick={() => (moreOpen = false)}>{st.name}</a
									>
								{/each}
							{/if}
							<button class="account-item more-item" onclick={fromMore(() => readerUi.toggleFocus())}
								><Icon name="maximize" size={20} />{t('reader.focus')}</button
							>
							<!-- Admins only (reporting:view opens the page; the API gates it
							     too). English, like the admin it leads to. -->
							{#if auth.can('reporting')}
								<a
									class="account-item more-item"
									href={localizeHref(adminWorkHref('sermon', sermon.slug))}
									onclick={() => (moreOpen = false)}>Open in admin</a
								>
							{/if}
							<ReaderSiteLinks onpick={() => (moreOpen = false)} />
						</div>
					{/if}
				</div>
			</div>
		</div>
	</div>
{/if}

{#if readerUi.focus}
	<FocusExit />
{/if}

<!-- Jump-to-section outline panel (opened from the top bar). -->
{#if outlineOpen}
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
	<div class="outline-backdrop" onclick={() => (outlineOpen = false)}></div>
	<nav
		class="outline-panel"
		style={outlinePos}
		aria-label={t('sermon.outline')}
		use:focusTrap={{ onEscape: () => (outlineOpen = false) }}
	>
		<p class="outline-title eyebrow eyebrow-micro">{t('sermon.outline')}</p>
		<ul>
			{#each outline as s (s.id)}
				<li>
					<button
						class="outline-item"
						class:point={s.kind === 'point'}
						onclick={() => scrollToSection(s.id)}
					>
						{s.label}
					</button>
				</li>
			{/each}
		</ul>
	</nav>
{/if}

<!-- `--pinned-offset`: how far down the first pixel unobstructed by the sticky
     reader bar is — the bar (HEADER_OFFSET) under whatever `--appnav-h` says
     is above it (the app's status strip; 0 on the web). The outline anchors and
     the pinned rail below hang their
     `scroll-margin-top` off it, so a jump lands the section clear of the bar —
     the same contract the biographies/search pages use, replacing this page's
     old `scrollTo(top - HEADER_OFFSET - 8)` math. -->
<article
	class="relative mx-auto px-5 py-10"
	style="--pinned-offset: calc(var(--appnav-h, 0px) + {HEADER_OFFSET}px); {readerPrefs.style}; max-width: var(--reading-measure)"
>
	<!-- No visible breadcrumb: the top bar's "← Sermons" is the way back, and the
	     trail under it was the same link twice (design review #12). The
	     BreadcrumbList JSON-LD (crumbsLd) still ships. -->
	<LanguageFallbackNotice {fallback} alternates={hreflang.alternates} browsePath="/sermons" class="mb-8" />

	<!-- The head, on the page ground like a chapter's — no card, plate or panel
	     before the first word (design review #12): eyebrow (with the passage),
	     title, byline, then the standfirst and the text as an epigraph. -->
	<header class="mb-8">
		<p class="eyebrow mb-2 text-muted">
			<!-- `{' · '}`: a block trims its leading space, which glued "SERMON·". -->
			{t('search.typeSermon')}{#if sermon.scripture_ref}{' · '}<bdi>{sermon.scripture_ref}</bdi>{/if}
			· {readingTime(sermon.word_count)}{#if year}{' · '}{year}{/if}
		</p>
		<h1 class="text-h1 mb-3" dir="auto" lang={contentLang(sermon.language)}>{sermon.title}</h1>

		<div class="flex flex-wrap items-center gap-x-4 gap-y-2">
			<a
				href={localizeHref(`/authors/${sermon.author_slug}`)}
				class="group inline-flex min-w-0 items-center gap-2.5 hover:no-underline"
			>
				{#if sermon.author_photo}
					{@const src = assetUrl(sermon.author_photo)}
					<img
						{src}
						use:hydrateSrc={{ src }}
						alt="{t('a11y.portraitOf')} {sermon.author_name}"
						class="h-8 w-8 shrink-0 rounded-full border border-border object-cover"
						style="filter: grayscale(1); object-position: {portraitPosition(sermon.author_slug)}"
						loading="lazy"
					/>
				{:else}
					<span
						class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent-soft text-small font-semibold text-accent"
					>
						{initials(sermon.author_name)}
					</span>
				{/if}
				<span class="text-body font-medium text-text group-hover:text-accent"
					><bdi>{sermon.author_name}</bdi>{#if lifespan}<span class="ms-1.5 font-normal text-muted"
							>(<bdi>{lifespan}</bdi>)</span
						>{/if}</span
				>
			</a>
			<!-- Listen, by the title: these were preached aloud. The same control as
			     the top bar's and the phone footer's (the Reader's speech, `listen`
			     state) — not a second player. Not in focus mode, which is prose only. -->
			{#if listen.offered && !readerUi.focus}
				<button
					class="btn btn-primary btn-sm"
					onclick={toggleListen}
					aria-pressed={listen.status !== 'idle'}
					title="{t('reader.listen')} · {listenTime(sermon.word_count, listen.rate)}"
					><Icon name={listen.status === 'idle' ? 'play' : 'headphones'} size={16} />{t('reader.listen')}</button
				>
			{/if}
		</div>

		<!-- "In brief" as a standfirst: an invitation set under the title, not a
		     boxed disclaimer. The heading stays for screen readers. -->
		{#if sermon.summary}
			{@const long = sermon.summary.length > 160}
			<p
				id="sermon-summary"
				class="standfirst"
				class:phone-fold={long && !summaryOpen}
				dir="auto"
				lang={contentLang(sermon.language)}
			>
				<span class="sr-only">{t('sermon.inBrief')}: </span>{sermon.summary}
			</p>
			{#if long}
				<button
					class="phone-more tap text-small font-semibold text-accent"
					aria-expanded={summaryOpen}
					aria-controls="sermon-summary"
					onclick={() => (summaryOpen = !summaryOpen)}
					>{summaryOpen ? t('search.showLess') : t('search.showMore')}</button
				>
			{/if}
		{/if}

		<!-- Main points (Sermon.main_points): the sermon's argument in 3–5 lines,
		     in its own order, for the reader deciding whether to read 7,000 words. -->
		{#if (sermon.main_points?.length ?? 0) >= 3}
			<section class="main-points" aria-labelledby="main-points-heading">
				<div class="flex items-center justify-between gap-3">
					<h2 id="main-points-heading" class="eyebrow text-muted">{t('sermon.mainPoints')}</h2>
					<button
						class="phone-more tap text-small font-semibold text-accent"
						aria-expanded={pointsOpen}
						aria-controls="main-points-list"
						aria-describedby="main-points-heading"
						onclick={() => (pointsOpen = !pointsOpen)}
						>{pointsOpen ? t('search.showLess') : t('search.showMore')}</button
					>
				</div>
				<ol
					id="main-points-list"
					class:phone-hide={!pointsOpen}
					dir="auto" lang={contentLang(sermon.language)}>
					{#each sermon.main_points ?? [] as point, i (i)}
						<li>{point}</li>
					{/each}
				</ol>
			</section>
		{/if}

		<!-- The preaching text as a quiet epigraph — unless the body opens on the
		     same verse (`text_in_body`), when the preacher's own wording stands
		     alone and the reference rides in the eyebrow. -->
		{#if preachingText?.verses?.length && !sermon.text_in_body}
			<div class="mt-4">
				<ScriptureEpigraph
					text={preachingText.verses.map((v) => v.text).join(' ')}
					reference="{sermon.scripture_ref} · {preachingText.version}"
					hue="var(--ornament)"
				/>
			</div>
		{/if}
	</header>

	<!-- The text, with the outline pinned beside it (design #29). The track is
	     as tall as the body and its rail sticks within it, so the rail starts
	     level with the sermon's first line — not above the head, where it
	     floated before — and scrolls away with the last paragraph instead of
	     sitting over the questions, the sign-up band or the footer. The body's
	     top rather than the first heading: the introduction is part of the
	     sermon, and at this width the rail is the one way to the outline (the
	     top bar's button steps aside). -->
	<div class="sermon-text">
		{#if showRail}
			<div class="outline-track">
				<nav class="outline-rail" aria-label={t('sermon.outline')}>
					<p class="outline-rail-title eyebrow eyebrow-micro">{t('sermon.outline')}</p>
					<ul>
						{#each outline as s (s.id)}
							<li>
								<button
									class="outline-rail-item"
									class:point={s.kind === 'point'}
									class:active={spy.active === s.id}
									aria-current={spy.active === s.id ? 'location' : undefined}
									onclick={() => scrollToSection(s.id)}
								>
									{s.label}
								</button>
							</li>
						{/each}
					</ul>
					<!-- How far through: the figure the start-margin pill shows, which
					     steps aside while the rail is up (one figure on screen). The
					     shared meter, which tells a screen reader the same. Not while
					     listening, as the pill: the Listen bar owns progress then. -->
					{#if listen.status === 'idle'}
						<div class="rail-progress">
							<ProgressBar percent={frac * 100} label={i18n.unit('sermon.minLeft', minsLeft)} />
						</div>
						<p class="rail-left count" aria-hidden="true">{i18n.unit('sermon.minLeft', minsLeft)}</p>
					{/if}
				</nav>
			</div>
		{/if}
		<Reader
			bind:this={reader}
			kind="sermon"
			slug={sermon.slug}
			language={sermon.language}
			html={sermon.body_html}
			{cite}
			listenTitle={sermon.title}
			listenArtist={sermon.author_name}
			listenArtwork={[ogPath]}
			bind:body
			bind:frac
			finishOnEnd
		/>
	</div>

	<!-- Questions for reflection: answered study questions grounded in the sermon.
	     Renders from the same `study_questions` array as the FAQPage JSON-LD, so
	     the markup never asserts a question the reader can't see. Plain text, so
	     no {@html}. -->
	{#if faqItems.length}
		<section class="mt-12 border-t border-border pt-6" aria-labelledby="questions-heading">
			<h2 id="questions-heading" class="section-heading">{t('sermon.questionsTitle')}</h2>
			<dl class="space-y-5">
				{#each faqItems as item (item.q)}
					<div>
						<dt class="text-body font-semibold text-text">{item.q}</dt>
						<dd class="mt-1 text-body leading-relaxed text-muted">{item.a}</dd>
						{#if ReflectBox}
							<dd class="mt-2">
								<ReflectBox
									compact
									prompt={t('notebook.reflectAnswerPrompt')}
									title={item.q}
									collection={sermon.title}
									source={{
										kind: 'sermon',
										slug: sermon.slug,
										order: 1,
										p: 0,
										edition: sermon.language,
										title: sermon.title,
										quote: ''
									}}
								/>
							</dd>
						{/if}
					</div>
				{/each}
			</dl>
			<ForPromo place="sermon" class="mt-6" />
		</section>
	{/if}

	<!-- Scripture index: the passages this sermon engages, each a jump into
	     scripture search — so scripture is a navigation surface, not just text. -->
	{#if sermon.scripture_refs?.length}
		<div class="mt-10 flex flex-wrap items-center gap-2 border-t border-border pt-6">
			<span class="eyebrow text-muted">
				{t('sermon.scriptureIndex')}
			</span>
			{#each sermon.scripture_refs as ref (ref)}
				<!-- Link to the crawlable /scripture reverse-index page when this
				     passage has one (English-only pages, so not localized); else fall
				     back to a localized search. Same resolver the body links with. -->
				<a
					href={sermon.scripture_links?.[ref] ?? localizeHref(`/search?q=${encodeURIComponent(ref)}`)}
					class="tag"
				>
					{ref}
				</a>
			{/each}
		</div>
	{/if}

	<!-- Topical shelves this sermon appears on — the same membership the author
	     and topic pages surface; a reader moved by it can find kindred works. -->
	{#if sermon.topics?.length}
		<div class="mt-4 flex flex-wrap items-center gap-2">
			<span class="eyebrow text-muted">
				{t('sermon.topics')}
			</span>
			{#each sermon.topics as topic (topic.slug)}
				<a
					href={localizeHref(`/topics/${topic.slug}`)}
					class="rounded-full bg-surface-2 px-3 py-1 text-small text-text hover:text-accent hover:no-underline"
				>
					{topic.title}
				</a>
			{/each}
		</div>
	{/if}

	<!-- Sequential prev/next through this author's sermons, so a reader who
	     finishes one keeps going instead of dead-ending at the bottom. The
	     chapter reader's pair (page-design D10): Next is the primary, first and
	     full-width on a phone; from sm Previous sits at the start, Next at the
	     end. Tab order stays Next-first at every width. -->
	{#if sermon.prev || sermon.next}
		<nav
			class="end-links mt-12 flex flex-col items-stretch gap-3 border-t border-border pt-6 sm:flex-row-reverse"
			aria-label={t('sermon.sequentialNav')}
		>
			{#if sermon.next}
				<a
					href={localizeHref(`/sermons/${sermon.next.slug}`)}
					class="end-next btn btn-primary flex-1 flex-col items-start gap-0.5 text-start sm:items-end sm:text-end"
					aria-label="{t('reader.next')}: {sermon.next.title}"
				>
					<span class="eyebrow opacity-90">{t('reader.next')}</span>
					<span class="end-next-title" dir="auto">{sermon.next.title}</span>
				</a>
			{:else}
				<!-- Holds Previous to its half of the row from sm; nothing on a phone. -->
				<span class="hidden flex-1 sm:block"></span>
			{/if}
			{#if sermon.prev}
				<a
					href={localizeHref(`/sermons/${sermon.prev.slug}`)}
					class="btn btn-ghost flex-1 flex-col items-start gap-0.5 text-start"
				>
					<span class="eyebrow text-muted">{t('reader.previous')}</span>
					<span class="text-small" dir="auto">{sermon.prev.title}</span>
				</a>
			{:else}
				<span class="hidden flex-1 sm:block"></span>
			{/if}
		</nav>
	{/if}

	{#if related.length}
		<section class="mt-12 border-t border-border pt-6">
			<h2 class="section-heading">{t('book.related')}</h2>
			<ul class="space-y-2">
				{#each related as r (r.slug)}
					<li>
						<a href={localizeHref(`/sermons/${r.slug}`)} class="text-body font-medium">{r.title}</a>
						<span class="text-small text-muted"> · {r.scripture_ref} · {r.author.name}</span>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	<!-- A permission credit (`attribution`) takes precedence over the generic
	     public-domain line: these sermons are copyrighted and used by
	     permission, so the page must never label them public domain. -->
	{#if sermon.attribution}
		<p class="mt-12 border-t border-border pt-6 text-small text-muted">
			{sermon.attribution}
			{#if sermon.source_url}
				<a href={sermon.source_url} target="_blank" rel="noreferrer">SermonIndex</a>.
			{/if}
		</p>
	{:else if sermon.source_url}
		<p class="mt-12 border-t border-border pt-6 text-small text-muted">
			{t('book.publicDomain')}
			<a href={sermon.source_url} target="_blank" rel="noreferrer">{t('book.originalEdition')}</a>.
		</p>
	{/if}
	<CitePanel
		lang={sermon.language}
		work={{
			kind: 'sermon',
			author: sermon.author_name,
			title: sermon.title,
			year: isTranslated(sermon.source_type) ? null : Number(year) || null,
			url: canonical
		}}
	/>

	<nav class="mt-8 flex flex-wrap gap-3">
		<a href={localizeHref(`/authors/${sermon.author_slug}`)} class="btn btn-ghost"
			><Arrow back /> {t('sermon.moreFrom')} <bdi>{sermon.author_name}</bdi></a
		>
		<!-- The author's memorable lines: a bridge from the sermon to their quote
		     page. English only, as the quote pages are — mirrors the book detail's
		     link (feat/book-author-quotes-link), gate and all. -->
		{#if sermon.author_quote_count && getLang() === 'en'}
			<a href={`/quotes/${sermon.author_slug}/`} class="btn btn-ghost"
				>Quotes from {sermon.author_name} <Arrow /></a
			>
		{/if}
	</nav>
</article>

<!-- Time-remaining pill; hidden in focus and while listening. On phones the
     footer row carries the same line instead. It stands in the margin beside
     the text (`.min-left.beside-text`); centred at the foot of the screen it
     sat on the very line being read. Where the margin is too narrow to hold it,
     it is left out — the progress line at the top still says how far you are.
     While the outline rail is up it carries the figure, under its list, and
     the pill steps aside rather than show the same number twice (design #29). -->
{#if !isPhone && besideText.matches && !showRail && !readerUi.focus && listen.status === 'idle' && frac < 0.99}
	<div class="min-left beside-text" style={readerPrefs.style} aria-hidden="true">
		{i18n.unit('sermon.minLeft', minsLeft)}
	</div>
{/if}

<!-- Phone footer, in thumb reach — the chapter reader's one row: Previous ·
     minutes left · Listen · + · Aa · Next (Previous/Next step through this
     author's sermons, as the nav at the foot of the page does). The progress
     is the hairline under the top bar, as in the chapter (design #18); the
     slider block that sat here made the bar 123px, a fifth of a small phone
     (phone review 2026-12-18), and on touch the scroll is the seek. Hidden in
     focus and while listening, when the Listen bar owns the bottom. -->
{#if isPhone && !readerUi.focus && listen.status === 'idle'}
	<div class="sermon-foot-spacer" aria-hidden="true"></div>
	<div
		bind:this={footEl}
		class="sermon-foot"
		class:folded={foldActions}
		onfocusin={() => (footFolded = false)}
	>
		<div class="foot-fade" aria-hidden="true"></div>
		<div class="foot-actions">
			{#if sermon.prev}
				<a href={localizeHref(`/sermons/${sermon.prev.slug}`)} class="foot-btn"
					><Icon name="chevron-left" size={22} /><span>{t('reader.previous')}</span></a
				>
			{:else}
				<span class="foot-btn" aria-hidden="true"></span>
			{/if}
			<span class="foot-left">{i18n.unit('sermon.minLeft', minsLeft)}</span>
			{#if listen.offered}
				<button class="foot-btn" onclick={() => reader?.startListening()}
					><Icon name="headphones" size={22} /><span>{t('reader.listen')}</span></button
				>
			{/if}
			<FootFeedback />
			<button
				class="foot-btn"
				onclick={() => (readerUi.panelOpen = true)}
				aria-haspopup="dialog"
				aria-expanded={readerUi.panelOpen}
				aria-label={t('reader.textSettings')}
				title={t('reader.textSettings')}><span class="foot-aa" aria-hidden="true">Aa</span></button
			>
			{#if sermon.next}
				<a href={localizeHref(`/sermons/${sermon.next.slug}`)} class="foot-btn foot-next"
					><Icon name="chevron-right" size={22} /><span>{t('reader.next')}</span></a
				>
			{:else}
				<span class="foot-btn" aria-hidden="true"></span>
			{/if}
		</div>
	</div>
{/if}

<!-- The phone text-settings sheet, opened by the footer's Aa. At page root, not
     in the top bar, which unmounts in focus mode. -->
{#if isPhone}
	<ReaderControls sheet />
{/if}

<style>
	/* --- Phone footer (below `sm`) — mirrors the chapter's .progress-foot ---- */
	.sermon-foot,
	.sermon-foot-spacer {
		display: none;
	}
	@media (max-width: 639.98px) {
		.sermon-foot {
			display: block;
			position: fixed;
			inset-inline: 0;
			bottom: 0;
			z-index: var(--z-popover);
			padding: 0.25rem 1rem calc(0.4rem + env(safe-area-inset-bottom));
			text-align: center;
			font-size: var(--fs-micro);
			color: var(--muted);
			/* Near-opaque rather than blurred glass: this bar only shows on a
			   phone, where a backdrop blur repaints under it every scroll frame. */
			background: color-mix(in srgb, var(--bg) 97%, transparent);
		}
		/* In-flow clearance, so the page's last lines scroll clear of the footer.
		   The measured unfolded height; the fallback covers the first frame. */
		.sermon-foot-spacer {
			display: block;
			height: var(--foot-h, calc(3.6rem + env(safe-area-inset-bottom)));
		}
		.foot-actions {
			display: flex;
			align-items: center;
		}
		/* Folded, it slides down off the screen, as the chapter's does; the
		   fade above it goes with it. */
		.sermon-foot {
			transition: transform var(--duration-base) ease;
		}
		.sermon-foot.folded {
			transform: translateY(100%);
		}
		.sermon-foot.folded .foot-fade {
			opacity: 0;
		}
	}
	/* A short fade above the footer, so a line scrolling under it dissolves
	   instead of being sliced at the bar's top edge. */
	.foot-fade {
		position: absolute;
		inset-inline: 0;
		bottom: 100%;
		height: 2.25rem;
		background: linear-gradient(to top, var(--bg), transparent);
		pointer-events: none;
	}
	/* The minutes left, between Previous and the tools: read, not tapped. */
	.foot-left {
		flex: 1 1 0;
		font-size: var(--fs-micro);
		color: var(--muted);
		white-space: nowrap;
	}
	.foot-btn {
		flex: 1 1 0;
		min-height: 2.9rem;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 0.1rem;
		border-radius: var(--radius-sm);
		font-size: var(--fs-small);
		font-weight: 600;
		color: var(--text);
	}
	.foot-next {
		color: var(--accent);
	}
	.foot-aa {
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		line-height: 1;
	}

	/* Scroll-progress bar: a thin accent line scaled by reading fraction. */
	/* `.min-left` lives in app.css — the biography page shows the same pill, and
	   a second copy here is how the two would drift apart. */

	/* Outline jump targets (marked by buildOutline) clear the sticky reader bar
	   when jumped to. `--pinned-offset` is set on the <article> above to
	   HEADER_OFFSET; the +0.5rem is the breathing room the old jump math added as
	   `- 8`. :global because the class is added to the injected reader HTML, and
	   sermon-only because buildOutline runs nowhere else. */
	:global(.sec-anchor) {
		scroll-margin-top: calc(var(--pinned-offset, 5rem) + 0.5rem);
	}

	/* --- The head, on the page ground (design review #12) ------------------ */
	/* "In brief" as a standfirst: the summary in the display face's italic,
	   at the article standfirst's size (ArticleDetail), inviting rather than boxed. */
	.standfirst {
		margin-top: 1.25rem;
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--fs-h3);
		line-height: 1.5;
		color: var(--muted);
	}

	.main-points {
		margin-top: 1.25rem;
		padding: 0.875rem 1rem;
		border: 1px solid var(--border);
		border-radius: 0.5rem;
	}
	/* On a phone the summary keeps three lines and the points fold behind their
	   heading, so the sermon starts on the first screen or just under it. All of
	   it stays in the HTML, and without JavaScript nothing folds. */
	.phone-more {
		display: none;
	}
	@media (max-width: 639.98px) and (scripting: enabled) {
		.phone-more {
			display: inline-flex;
			align-items: center;
		}
		.standfirst.phone-fold {
			display: -webkit-box;
			-webkit-box-orient: vertical;
			-webkit-line-clamp: 3;
			line-clamp: 3;
			overflow: hidden;
		}
		.main-points .phone-hide {
			display: none;
		}
	}
	.main-points ol {
		list-style: decimal;
		padding-inline-start: 1.25rem;
		margin-top: 0.5rem;
		display: grid;
		gap: 0.375rem;
	}

	/* --- Top bar's "⋯" group (.more-group / .more-item: app.css) ------------ */
	/* The share targets carry no icon; indent them past the icon column. */
	.more-item.share-target {
		padding-inline-start: calc(0.75rem + 20px + 0.75rem);
	}

	/* Jump-to-section outline: a light popover hung under its toggle (top and
	   inset-inline-end are set inline from the button, in toggleOutline). */
	.outline-backdrop {
		position: fixed;
		inset: 0;
		z-index: var(--z-popover);
	}
	.outline-panel {
		position: fixed;
		z-index: calc(var(--z-popover) + 1);
		width: min(20rem, calc(100vw - 1.5rem));
		max-height: 70vh;
		overflow-y: auto;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
		box-shadow: var(--shadow-popover);
		padding: 0.5rem;
	}
	.outline-title {
		padding: 0.35rem 0.6rem;
		color: var(--muted);
	}
	.outline-item {
		display: block;
		width: 100%;
		text-align: start;
		padding: 0.45rem 0.6rem;
		border-radius: var(--radius-sm);
		font-size: var(--fs-small);
		color: var(--text);
		line-height: 1.35;
	}
	.outline-item:hover {
		background: var(--surface-2);
		color: var(--accent);
	}
	/* Real headings sit flush; homiletic points get a subtle indent + accent. */
	.outline-item.point {
		color: var(--muted);
	}
	.outline-item.point:hover {
		color: var(--accent);
	}

	/* --- The outline pinned beside the text (design #29) ------------------ */
	/* Mounted only where the end margin holds it (`railFits`), so no breakpoint
	   here. The track spans the body's height, 2.25rem past the column's end
	   edge (the gap the article's padding and the old rail kept), and the rail sticks
	   within it, clear of the reader bar: `--pinned-offset`, set on the article
	   from the bar and `--appnav-h` (the app's status strip). */
	.sermon-text {
		position: relative;
	}
	.outline-track {
		position: absolute;
		inset-block: 0;
		inset-inline-start: calc(100% + 2.25rem);
		width: 14rem;
	}
	.outline-rail {
		/* Level with where a jumped-to heading lands (.sec-anchor's margin). */
		--rail-top: calc(var(--pinned-offset, 4rem) + 0.5rem);
		position: sticky;
		top: var(--rail-top);
		max-height: calc(100dvh - var(--rail-top) - 1.5rem);
		overflow-y: auto;
	}
	.outline-rail-title {
		padding-block-end: 0.5rem;
		color: var(--muted);
	}
	/* One guide line down the list, the current section marked on it in the
	   accent — the article contents rail's shape (ArticleDetail .toc-side). */
	.outline-rail ul {
		border-inline-start: 2px solid var(--border);
	}
	.outline-rail-item {
		display: block;
		width: 100%;
		margin-inline-start: -2px;
		padding-block: 0.3rem;
		padding-inline: 0.8rem 0;
		border-inline-start: 2px solid transparent;
		text-align: start;
		font-size: var(--fs-small);
		line-height: 1.35;
		color: var(--muted);
		transition:
			color var(--duration-fast) ease,
			border-color var(--duration-fast) ease;
	}
	.outline-rail-item:hover {
		color: var(--accent);
	}
	/* Headings flush; a homiletic point under one sits a step in. */
	.outline-rail-item.point {
		padding-inline-start: 1.3rem;
	}
	.outline-rail-item.active {
		color: var(--accent);
		border-inline-start-color: var(--accent);
		font-weight: 600;
	}
	/* The meter and the minutes left (`.count`: tabular, muted), under the list. */
	.rail-progress {
		margin-block-start: 1rem;
	}
	.rail-left {
		margin-block-start: 0.4rem;
		font-size: var(--fs-micro);
	}
</style>
