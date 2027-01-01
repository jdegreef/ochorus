<script lang="ts">
	import { scriptureLinkHref } from '#lib/scriptureLink.ts';
	import { isCrawler } from '#lib/crawler.ts';
	import EndOrnament from '#lib/components/EndOrnament.svelte';
	import BrandGlyph from '#lib/components/BrandGlyph.svelte';
	import { glossaryLinkHref, glossaryTermsIn, titleCase } from '#lib/glossary.ts';
	import { assetHtml } from '#lib/assetUrl.ts';
	import { hasVerseNumbers, inlineText, markVerse, VERSE_NUMBER } from '#lib/verse.ts';
	import { markTitleEcho } from '#lib/titleEcho.ts';
	import { anchorParagraphs, paragraphFromHash } from '#lib/paragraphAnchor.ts';
	import { alignHeadingLevels } from '#lib/headingLevels.ts';
	import { smartQuotes, smartQuotesHtml } from '#lib/smartQuotes.ts';
	import { bibleChapterMeta, bibleChapterTitle, chapterMeta, isBibleChapter } from '#lib/bookSeo.ts';
	import { OWB_SLUG } from '#lib/openWordBible.ts';
	import { partQualified } from '#lib/bookParts.ts';
	import { onPageHidden } from '#lib/pageHidden.ts';
	import { mediaFlag } from '#lib/mediaFlag.svelte.ts';
	import { PHONE, WIDE } from '#lib/breakpoints.ts';
	import { parallelActive, parallelOffered } from '#lib/parallelReading.ts';
	import { readingSync } from '#lib/readingSync.ts';
	import { childrensReading, splitEdition } from '#lib/edition.ts';
	import { onMount, onDestroy, tick, untrack } from 'svelte';
	import { holdFlag, READING_FLAG } from '#lib/presenceFlag.ts';
	import { authorLdType, authorPath } from '#lib/originals.ts';
	import { browser } from '$app/env';
	import { chapterSeedTag } from '#lib/chapterSeed.ts';
	import { page } from '$app/state';
	import { goto, refreshAll } from '$app/navigation';
	import {
		getBook,
		getPlan,
		scriptureBookHref,
		scripturePageHref,
		type BookDetail,
		type Chapter,
		type PlanDetail
	} from '#lib/library-public.ts';
	import { completePlanDay } from '#lib/planProgress.svelte.ts';
	import { planDayCovering, runStep } from '#lib/planRun.ts';
	import PlanDayDone from '#lib/components/PlanDayDone.svelte';
	import PlanDayStrip from '#lib/components/PlanDayStrip.svelte';
	import { PLAN_QUESTIONS, QUESTION_PLANS, reflectPrompt } from '#lib/journal.ts';
	import {
		saveProgress,
		getScrollAnchor,
		saveScrollAnchor,
		saveProgressPercent,
		markReached,
		getProgressRecord,
		isNewGround,
		offerFinish
	} from '#lib/progress.ts';
	import { readerPrefs, MARGIN } from '#lib/readerPrefs.svelte.ts';
	import { readerUi } from '#lib/readerUi.svelte.ts';
	import { paletteUi } from '#lib/paletteUi.svelte.ts';
	import { nextBarHidden } from '#lib/readerAutohide.ts';
	import { createWheelTurn, wheelBelongsElsewhere } from '#lib/wheelTurn.ts';
	import FocusExit from '#lib/components/FocusExit.svelte';
	import { marks } from '#lib/marks.svelte.ts';
	import Breadcrumb from '#lib/components/Breadcrumb.svelte';
	import { bookmarks } from '#lib/bookmarks.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { rememberResumeBook } from '#lib/resumeBooks.ts';
	import {
		chapterName,
		chapterNameIn,
		contentLang,
		editionLang,
		readingTime,
		readingMinutes,
		listenTime,
		bookTimeLeft,
		chapterTimeLeft,
		minutesLeft as minutesLeftOf,
		HEADER_OFFSET,
		placeAfterLayout,
		prefersReducedMotion,
		scrollBehavior
	} from '#lib/reading.ts';
	import { pageOfOffset, pagedFraction } from '#lib/pageMath.ts';
	import { EARLY_RESUME_TAG } from '#lib/earlyResume.ts';
	import { tapTurn, swipeTurn, dampDrag } from '#lib/pageGestures.ts';
	import { fetchSyncedProgress } from '#lib/progress.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { syncedAhead, type Position } from '#lib/resumeSync.ts';
	import { paceDelta, paragraphWordCounts, type PaceSample } from '#lib/pace.ts';
	import { readingPace } from '#lib/readingPace.svelte.ts';
	import { readingTimer } from '#lib/readingTime.svelte.ts';
	import { listen, GENTLE_RATE } from '#lib/listen.svelte.ts';
	import { takeBookListen } from '#lib/listenBook.ts';
	import { define } from '#lib/define.svelte.ts';
	import { scripture } from '#lib/scripture.svelte.ts';
	import { createReaderText } from '#lib/readerText.svelte.ts';
	import ReaderOverlays from '#lib/components/ReaderOverlays.svelte';
	import FootFeedback from '#lib/components/FootFeedback.svelte';
	import { API_BASE_URL, SITE_URL } from '#lib/config.ts';
	import {
		jsonLd,
		breadcrumbLd,
		truncateMeta,
		absUrl,
		publisherLd,
		PUBLIC_DOMAIN_MARK,
		CC0,
		bookId,
		authorNodeId,
		toQa,
		chapterHreflang,
		MODERN_EDITIONS_INDEXED,
		BIBLE_CHAPTERS_INDEXED
	} from '#lib/seo.ts';
	import { LANDSCAPE_HEIGHT, LANDSCAPE_WIDTH, coverVariants, isArtCover, landscapeUrl, shareImage } from '#lib/coverArt.ts';
	import { baseEdition, bookChapterPath, chapterNumber, chapterTotal, isBibleBookSlug, modernChapterPath } from '#lib/reading-schema.ts';
	import { localizeHref } from '#lib/href.ts';
	import ReaderControls from '#lib/components/ReaderControls.svelte';
	import ReaderSiteLinks from '#lib/components/ReaderSiteLinks.svelte';
	import { dismissable } from '#lib/actions/dismissable.ts';
	import Seo from '#lib/components/Seo.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import CatenaPanel from '#lib/components/CatenaPanel.svelte';
	import SermonCard from '#lib/components/SermonCard.svelte';
	import { BIBLE_SERIES } from '#lib/bible.ts';
	import ShareButton from '#lib/components/ShareButton.svelte';
	import ProgressBar from '#lib/components/ProgressBar.svelte';
	import GoalPips from '#lib/components/GoalPips.svelte';
	import { readingActivity } from '#lib/readingActivity.svelte.ts';
	import { currentStreak, localToday } from '#lib/streak.ts';
	import TocDrawer, { LONG_CHAPTER_WORDS } from '#lib/components/TocDrawer.svelte';
	import SearchDrawer from '#lib/components/SearchDrawer.svelte';
	import NotesDrawer from '#lib/components/NotesDrawer.svelte';
	import LanguageFallbackNotice from '#lib/components/LanguageFallbackNotice.svelte';
	import ChapterEndAsk from '#lib/components/ChapterEndAsk.svelte';
	import PlanDayRemind from '#lib/components/PlanDayRemind.svelte';
	import QandA from '#lib/components/QandA.svelte';
	import { midBook } from '#lib/midBook.svelte.ts';
	import { editionSeo, languageFallback } from '#lib/languageFallback.ts';

	// A page of reading text is open (app.css CANDLELIGHT; #lib/presenceFlag).
	$effect(() => holdFlag(document.documentElement, READING_FLAG));

	let { data } = $props();
	const chapter = $derived(data.chapter as Chapter);
	const slug = $derived(data.slug as string);
	// The end-of-chapter questions (`Chapter.study_questions`), in the voice of
	// the edition (`splitEdition`: the slug AND the title's "(For Children)", so
	// Watts's Divine Songs for Children is not mistaken for one). A young-reader
	// edition keeps its answers folded — the reader answers first; a children's
	// one speaks to the grown-up reading aloud. Any other book reads like the
	// sermon page: its heading, its answers open.
	const chapterQuestions = $derived(toQa(chapter.study_questions));
	// A Bible chapter is read, and searched for, on its own ("Psalm 23"): it
	// carries its own summary under the title, as the Open Word Bible's reader
	// sets it, and no "Previously:" recap of the psalm or chapter before it.
	const owb = $derived(chapter.author_slug === OWB_SLUG);
	const previously = $derived(owb ? '' : chapter.previously);
	const hasBrief = $derived(Boolean(chapter.summary || previously));
	// Which young-reader edition this is, if any — the questions' voice, and for a
	// children's edition the young-reader layout, the story styling, the large
	// Listen button and the gentle read-aloud speed (`childrensReading`: a young-
	// readers series counts too).
	const editionKind = $derived(splitEdition(slug, chapter.book_title)?.kind ?? null);
	const childrens = $derived(childrensReading(editionKind, chapter.book_audience));
	const questionsCopy = $derived.by(() => {
		if (childrens)
			return { title: t('reader.questionsYoung'), hint: t('reader.questionsHintYoung'), folded: true };
		if (editionKind === 'teens')
			return { title: t('reader.questionsTeens'), hint: t('reader.questionsHintTeens'), folded: true };
		return { title: t('sermon.questionsTitle'), hint: '', folded: false };
	});
	const language = $derived(data.language as string);
	// 'modern' when reading the Modern English edition, else null. Carried in the
	// URL and preserved across every in-reader chapter link.
	const edition = $derived((data.edition as 'modern' | null) ?? null);
	const t = i18n.t;

	// --- SEO head (this page prerenders — see +page.ts) -------------------------
	// Self-referential canonical. hreflang only among the editions offered to
	// search — English and ones written in their language (`indexed_languages`,
	// the same rule as the sitemap's `advertisesChapters`): an AI translation's
	// chapter is neither an alternate nor given any. Not on a fallback page or the
	// Modern edition, whose canonical is elsewhere.
	// A missing edition renders the English one (see languageFallback). The
	// canonical follows it always; the notice not in the Modern edition, where
	// English is what the reader asked for.
	const shownElsewhere = $derived(languageFallback(getLang(), language));
	const fallback = $derived(edition ? null : shownElsewhere);
	// The Modern English edition is canonical at its own address, in English
	// whatever the UI locale — a localized copy is the same English text.
	// `seo.hreflang` still lists the editions this chapter exists in — for the
	// fallback notice's "read it in …" links, never for the <head>.
	const seo = $derived(
		editionSeo(`${bookChapterPath(slug, chapter.order, false)}/`, chapter.available_languages, shownElsewhere)
	);
	const canonical = $derived(
		edition === 'modern' ? absUrl(modernChapterPath(slug, chapter.order)) : seo.canonical
	);
	// A Bible chapter is out of the index (and the sitemap) while #lib/seo's
	// BIBLE_CHAPTERS_INDEXED is off: noindex, and so no hreflang either.
	const bibleNoindex = $derived(edition === null && isBibleChapter(chapter) && !BIBLE_CHAPTERS_INDEXED);
	const headHreflang = $derived(
		edition || shownElsewhere || bibleNoindex || chapter.search_held
			? null
			: chapterHreflang(`${bookChapterPath(slug, chapter.order, false)}/`, chapter.indexed_languages ?? [], language)
	);

	// One trail feeds both the visible <Breadcrumb> and the JSON-LD (the reader
	// had a hand-rolled nav Books › Author › Book and no BreadcrumbList at all).
	const crumbs = $derived([
		{ name: t('common.home'), href: '/' },
		{ name: t('nav.books'), href: '/books' },
		{ name: chapter.book_title, href: `/books/${slug}` },
		{
			name: chapterName(chapter.order, chapter.title),
			href: bookChapterPath(slug, chapter.order, edition === 'modern')
		}
	]);
	const crumbsLd = $derived(breadcrumbLd(crumbs));
	// The chapter's name where it stands alone — the <title> and the meta. A
	// title another chapter shares ("The First Stage", once per part) carries
	// its part: "The First Stage (Part Two)" (`Chapter.title_repeats`).
	const standaloneName = $derived(
		partQualified(
			chapterNameIn(chapter.order, chapter.title, chapter.book_title),
			chapter.part,
			chapter.title_repeats
		)
	);
	// The written summary (`Chapter.summary`) when there is one — a sentence
	// about the chapter says more in a search result than its first words do —
	// else the opening of the text, as before.
	const metaDescription = $derived(
		chapter.summary ||
		chapter.body_html
			.replace(VERSE_NUMBER, '')
			.replace(/<[^>]+>/g, ' ')
			// Decode the entities the sanitized body uses, else they double-escape
			// into the meta text ("&quot;Then he said..." in search snippets).
			.replace(/&quot;/g, '"')
			.replace(/&#x27;|&#39;/g, "'")
			.replace(/&lt;/g, '<')
			.replace(/&gt;/g, '>')
			.replace(/&nbsp;/g, ' ')
			.replace(/&amp;/g, '&')
	);
	// Trimmed to a SERP-sized slice at a sentence/word boundary — the raw 250
	// char cut fed search snippets a mid-word truncation.
	// Book and chapter lead, so two editions that open alike stay distinct.
	// A chapter of the Bible itself ("Psalm 23", not its book's introduction):
	// named as it is searched for, by chapter and translation (`#lib/bookSeo`).
	const bibleChapter = $derived(edition === null && isBibleChapter(chapter));
	const metaText = $derived(
		truncateMeta(
			bibleChapter
				? bibleChapterMeta(standaloneName, chapter.author_name, metaDescription)
				: chapterMeta(chapter.book_title, standaloneName, metaDescription)
		)
	);
	// The <title> names the chapter, then the book AND its author — people search
	// "<author> <book> chapter 1", and the author was missing. Localized via
	// chapter_title_tag (mirrors book_title_tag), so each locale's "by" is right.
	// `chapterNameIn`: a chapter named after its book is "Chapter 1", not
	// "Absolute Surrender — Absolute Surrender by …"; and the Modern English
	// edition says so, or its tab, bookmark and result read as the original's.
	// A Bible chapter is "Psalm 23 — Open Word Bible — Ochorus" (bibleChapter).
	const titleTag = $derived(
		bibleChapter
			? bibleChapterTitle(standaloneName, chapter.author_name)
			: t('chapter.titleTag')
					.replace('%chapter%', standaloneName)
					.replace(
						'%title%',
						edition === 'modern'
							? `${chapter.book_title} (${t('reader.modernEdition')})`
							: chapter.book_title
					)
					.replace('%name%', chapter.author_name)
	);
	// The chapter shares its BOOK's card — the cover on its own landscape ground,
	// which `build-share-cards.mjs` composes for every card a prerendered page
	// names (a book with no cover gets the house card there). The chapter itself
	// is named by og:title (`titleTag`), which previews print under the image.
	// `language` is the edition actually shown, so a chapter that fell back to
	// English wears the English cover rather than a card with the wrong title.
	const ogImage = $derived(absUrl(landscapeUrl(slug, baseEdition(language))));
	const chapterLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'Chapter',
			name: chapterName(chapter.order, chapter.title),
			position: chapter.order,
			// The book by its @id — the node the book page declares — and its author
			// typed as the author is (the Originals imprint is an Organization,
			// not a Person).
			isPartOf: {
				'@type': 'Book',
				'@id': bookId(`${SITE_URL}${localizeHref(`/books/${slug}/`)}`),
				name: chapter.book_title,
				author: {
					'@type': authorLdType(chapter.author_slug),
					'@id': authorNodeId(`${SITE_URL}${localizeHref(authorPath(chapter.author_slug))}`, authorLdType(chapter.author_slug)),
					name: chapter.author_name
				},
				url: `${SITE_URL}${localizeHref(`/books/${slug}/`)}`,
				// A Bible book is a volume of the Bible — the same BookSeries node
				// the book page's own isPartOf names.
				isPartOf: owb
					? {
							'@type': 'BookSeries',
							name: t('nav.bible'),
							url: absUrl(localizeHref(`/series/${BIBLE_SERIES}/`))
						}
					: undefined
			},
			url: canonical,
			isAccessibleForFree: true,
			inLanguage: contentLang(language),
			// The chapter's own measure and its author as an entity (not just a name
			// buried in isPartOf), plus the publisher — so the chapter node stands on
			// its own in the graph rather than being an unsized fragment of the book.
			wordCount: chapter.word_count || undefined,
			author: {
				'@type': authorLdType(chapter.author_slug),
				'@id': authorNodeId(`${SITE_URL}${localizeHref(authorPath(chapter.author_slug))}`, authorLdType(chapter.author_slug)),
				name: chapter.author_name,
				url: `${SITE_URL}${localizeHref(authorPath(chapter.author_slug))}`
			},
			publisher: publisherLd(),
			// The book's card — the same picture the page hands link previews.
			image: ogImage,
			// The book's rights, as its own page states them (library/rights); a
			// chapter of the Bible is the Open Word Bible's text, dedicated CC0
			// (its book's introduction and conclusion are Ochorus's, so not those).
			license: chapter.public_domain ? PUBLIC_DOMAIN_MARK : bibleChapter ? CC0 : undefined
		})
	);

	let body: HTMLDivElement | undefined = $state();

	// A long chapter's own sections, for the contents drawer (bug #21): some
	// "chapters" are a whole treatise (Against Marcion IV is 60,000 words, 429
	// pages), and the headings inside them were the only way through, with no
	// way to reach one. Read off the rendered body, so a block's index is the
	// `?p=` a deep link already lands on. A DOM read, hence the effect.
	let sections = $state<{ title: string; p: number }[]>([]);
	$effect(() => {
		void chapter.body_html;
		const el = body;
		if (!el || (chapter.word_count ?? 0) < LONG_CHAPTER_WORDS) {
			sections = [];
			return;
		}
		const found = [...el.children].flatMap((child, p) =>
			/^H[2-4]$/.test(child.tagName) && child.textContent?.trim()
				? [{ title: child.textContent.trim().replace(/\s+/g, ' '), p }]
				: []
		);
		sections = found.length >= 3 ? found : [];
	});
	let titleEl: HTMLHeadingElement | undefined = $state();

	// The chapter order read-aloud rolled over INTO, so the per-chapter effect
	// picks playback up from its top on arrival (audiobook roll-over). Scoped to
	// the specific target order — not a bare flag — so that if the reader
	// manually navigates somewhere else mid-roll-over, the arriving chapter won't
	// match and won't surprise-play. A plain var, not $state: the page component
	// is reused across chapter navigations, so it survives the goto.
	let autoContinueOrder: number | null = null;

	// Backstop for the load's `?edition=modern` redirect (+page.ts): if hydration
	// ever reuses the prerendered standard-edition data instead of re-running the
	// load with the live URL, re-run it once so the redirect fires.
	onMount(() => {
		const wantsModern = new URLSearchParams(location.search).get('edition') === 'modern';
		if (wantsModern && edition !== 'modern') refreshAll();
		// Mounted: the article now has its real layout (page mode's spread, if
		// it is on). Release the boot flag's hold (app.html data-reader-paged,
		// app.css) a frame later, once this render is on the page.
		const id = requestAnimationFrame(() =>
			document.documentElement.setAttribute('data-reader-ready', '')
		);
		return () => cancelAnimationFrame(id);
	});

	let tocOpen = $state(false);
	let searchOpen = $state(false);
	let notesOpen = $state(false);

	// The next chapter's opening line, for the "up next" card at the chapter's
	// end. Captured from the idle prefetch below (which already fetches that
	// chapter to warm the cache), so it costs no extra request.
	let nextPreview = $state('');

	/** The first paragraph's text, cheaply: one regex over the head of the HTML,
	 *  no DOM parse of a whole chapter for a single line. Entities that the
	 *  sanitizer leaves in prose are unescaped; anything else is rare enough. */
	function openingLine(html: string): string {
		const m = /<p\b[^>]*>([\s\S]*?)<\/p>/i.exec(html.slice(0, 8000));
		return inlineText(m?.[1] ?? '').replace(/\s+/g, ' ').slice(0, 120);
	}

	// "Back to where you were": the resume point a ?p= deep-link (a bookmark,
	// search hit or note) jumped AWAY from. Captured before the jump overwrites
	// the book's resume record, offered as a pill for a short while, then let go.
	let returnTo = $state<{ order: number; p: number } | null>(null);
	let returnTimer: ReturnType<typeof setTimeout> | undefined;
	// The one arrival that must NOT offer a way back: a jump this page made
	// itself (the pill, or the synced-position offer). That arrival carries a
	// ?p= too, and would otherwise read the spot just left as "prior" and offer
	// the reverse jump — a pill that never goes away. Keyed by target rather
	// than a boolean because the chapter effect can run more than once while a
	// navigation settles; only the run that actually lands there consumes it.
	let ownJumpTarget = '';
	function jumpTo(to: { order: number; p: number }) {
		ownJumpTarget = `${to.order}:${to.p}`;
		const href = chapterHref(to.order);
		goto(`${href}${href.includes('?') ? '&' : '?'}p=${to.p}`);
	}
	function offerReturn(to: { order: number; p: number }) {
		returnTo = to;
		clearTimeout(returnTimer);
		returnTimer = setTimeout(() => (returnTo = null), 12000);
	}
	function goBackToPrior() {
		const to = returnTo;
		returnTo = null;
		if (to) jumpTo(to);
	}

	// "Back where you left off": a plain open that landed mid-chapter says so,
	// with a way to the top — a silent jump (or a text that opens partway down
	// before the scripts have run) otherwise reads as the reader being moved.
	// Mobile review #6/#10. Shorter-lived than the return pill: it is news, not
	// an offer the reader is likely to want later.
	let resumed = $state(false);
	let resumedTimer: ReturnType<typeof setTimeout> | undefined;
	function noteResumed() {
		resumed = true;
		clearTimeout(resumedTimer);
		resumedTimer = setTimeout(() => (resumed = false), 6000);
	}
	function dismissResumed() {
		resumed = false;
		clearTimeout(resumedTimer);
	}
	function startFromTop() {
		dismissResumed();
		if (paged) goToPage(0);
		else window.scrollTo(0, 0);
	}

	// "Continue where you left off on your other device": the account's synced
	// position when it is newer than, and meaningfully ahead of, where this
	// device is opening (see #lib/resumeSync). One ask per book per page-life:
	// taken, dismissed, or left alone for a while, it is not asked again — a
	// fresh pill on every chapter turn would be a nag, and once taken the
	// reader is where the other device was.
	let syncOffer = $state<Position | null>(null);
	let syncTimer: ReturnType<typeof setTimeout> | undefined;
	const syncDismissed = new Set<string>();
	// What the chapter effect asks for, answered by the effect below once the
	// session has settled: on a cold load (a deep link, the PWA icon) the
	// session resolves AFTER the first chapter opens, and an ask made before
	// that is answered "signed out". `local` is this device's record as read
	// before the open touched it.
	let syncAsk = $state<{
		slug: string;
		order: number;
		language: string;
		local: ReturnType<typeof getProgressRecord>;
	} | null>(null);
	$effect(() => {
		const ask = syncAsk;
		if (!ask || !auth.initialized) return;
		let cancelled = false;
		fetchSyncedProgress(ask.slug).then((remote) => {
			if (cancelled) return;
			const offer = syncedAhead(
				ask.local && { order: ask.local.order, p: ask.local.paragraph_index, at: ask.local.at },
				remote && { order: remote.order, p: remote.paragraph_index, at: remote.at },
				ask.order
			);
			if (!offer) return;
			// One row serves every edition and outlives a re-import: never offer a
			// chapter this book (as loaded) does not have, and trust the paragraph
			// only when it was measured in the edition being read here.
			const chapters = bookForProgress?.chapters;
			if (chapters && !chapters.some((c) => c.order === offer.order)) return;
			syncOffer = { ...offer, p: remote?.language === ask.language ? offer.p : 0 };
			// The account knows their place: that, not "start from chapter 1".
			midBook.clear();
			// It says more than the resume note; don't let that come back after it.
			dismissResumed();
			clearTimeout(syncTimer);
			syncTimer = setTimeout(dismissSyncOffer, 15000);
		});
		return () => {
			cancelled = true;
		};
	});
	function takeSyncOffer() {
		const to = syncOffer;
		dismissSyncOffer();
		if (to) jumpTo(to);
	}
	function dismissSyncOffer() {
		clearTimeout(syncTimer);
		syncOffer = null;
		syncDismissed.add(slug);
	}

	// --- Reading-progress indicators -------------------------------------------
	// Fraction of the current chapter scrolled past (0..1), updated by the same
	// throttled scroll handler that saves the position anchor. Scroll mode only:
	// `chapterFrac` (below) is what everything reads, in either layout.
	let scrollFrac = $state(0);
	let pageIndex = $state(0);
	let pageTotal = $state(1);
	let pageW = $state(0);
	// This chapter's pages have been counted. Until then pageIndex/pageTotal are
	// the last chapter's (or the initial 1), which read as "finished".
	let pagesMeasured = $state(false);
	// "Side by side" (#lib/parallelReading): the Original beside its Modern
	// English edition, paragraph by paragraph. Wide screens only, and a scroll
	// layout — it takes over from page mode while on, so the paging maths never
	// has to lay out two texts. `wide` is false in the prerendered markup, so
	// the mode comes on after hydration.
	const wide = mediaFlag(WIDE);
	const parallelGate = $derived({
		hasModern: chapter.has_modern_edition,
		language,
		wide: wide.matches
	});
	const parallelMenu = $derived(parallelOffered(parallelGate));
	const parallel = $derived(
		parallelActive({ ...parallelGate, pref: readerPrefs.parallel, edition })
	);
	const paged = $derived(readerPrefs.paged && listen.status === 'idle' && !parallel);
	// How far through the chapter the reader is (0..1) — the scrubber, hairline,
	// page number and time-left figures. Derived, so it can't go stale when the
	// page count changes without a turn (it once showed a full bar on page 1/5).
	const chapterFrac = $derived(
		paged ? (pagesMeasured ? pagedFraction(pageIndex, pageTotal) : 0) : scrollFrac
	);
	let bookForProgress = $state<BookDetail | null>(null);
	/** On the last chapter, the series' next volume in this language, if any.
	 *  Rides the book fetch above, so it appears once that lands (the button
	 *  falls back to "Back to contents" until then, and for good offline). */
	const nextInSeries = $derived(chapter.next ? null : (bookForProgress?.series?.next ?? null));
	/** On a Bible book's last chapter, the book before it in the canon: the way
	 *  back to sit beside the big button's way on, so the canon walks both ways.
	 *  A text link under the button, not a second button (design #18). */
	const previousBibleBook = $derived(
		!chapter.next && bookForProgress?.series?.slug === BIBLE_SERIES ? bookForProgress.series.previous : null
	);

	// Reset the progress when the CHAPTER changes (the effect after the block
	// below) — a fresh chapter opens at the top until the per-chapter effect
	// restores the saved position. This is deliberately separate from the book
	// fetch: the old combined effect also read `bookForProgress`, so that fetch's
	// async write re-ran the effect and snapped the fraction back to 0 *after*
	// the position had been restored, jumping the progress footer/scrubber to
	// page 1.
	// --- Finishing a chapter ---------------------------------------------------
	// Reaching the end of a chapter is a small milestone; mark it once, with a
	// brief haptic and a gentle pulse of the "Next chapter" button, so finishing
	// feels like an arrival rather than passing silently. Respects
	// prefers-reduced-motion (no motion, no buzz). Gated once per chapter, and
	// only after a settling window (below) so it fires on READING to the end, not
	// on the restore-scroll that reopening lands at the saved position.
	let chapterCelebrated = false;
	let chapterOpenedAt = 0;
	let celebrate = $state(false);
	let bookJustFinished = $state(false);
	const reduceMotion = browser ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;

	$effect(() => {
		void slug;
		void chapter.order;
		scrollFrac = 0;
		pagesMeasured = false;
		chapterCelebrated = false;
		celebrate = false;
		bookJustFinished = false;
		chapterOpenedAt = performance.now();
	});

	function markChapterComplete() {
		if (chapterCelebrated) return;
		// The restore-scroll settles to the saved position — possibly the chapter's
		// end — shortly after open, and (via scrollIntoView/scrollBy) it emits the
		// scroll events onScroll listens to. This window ignores that settle, so
		// reopening a chapter you'd read to the bottom of doesn't re-congratulate
		// you; genuine reading reaches the end well after it.
		if (performance.now() - chapterOpenedAt < 1500) return;
		chapterCelebrated = true;
		// Read to its end, the chapter counts as reached — even one the reader
		// jumped ahead to (see ProgressRecord.furthest).
		markReached(slug, chapter.order);
		// Reaching the end of the LAST chapter finishes the book — it drops out of
		// "Continue reading" and onto the finished shelf, with a quiet Undo (auto-
		// detection can misfire on a reader who skimmed to the end). `!chapter.next`
		// is the last-chapter signal used throughout this route.
		const finishedNow = !chapter.next && offerFinish(slug, 'book');
		if (reduceMotion?.matches) return;
		navigator.vibrate?.(12);
		celebrate = true;
		// The book's arrival (BookFinished) lets gold leaves fall — for this
		// reader's own finish, just now, and never for a book finished before.
		bookJustFinished = finishedNow;
	}

	// Fetch the book once per (slug, language) for the book-level progress
	// figures. It must NOT read `bookForProgress` — setting it would otherwise
	// re-trigger this effect. Only slug/language are tracked, so chapter turns
	// (same book) don't refetch and don't disturb the restored position.
	$effect(() => {
		const s2 = slug;
		const lang = getLang();
		bookForProgress = null;
		// A crawler has no progress to show (see #lib/crawler) — except on a
		// book's last chapter, where this fetch is what draws the links on to the
		// next book in the series or the canon, which a crawler should follow.
		// Untracked, so chapter turns still don't refetch.
		if (isCrawler() && untrack(() => !!chapter.next)) return;
		let cancelled = false;
		getBook(s2, lang)
			.then((b) => {
				if (cancelled) return;
				bookForProgress = b;
				// So the next visit to home can draw this book in "Continue
				// reading" at once — a reader who arrived here from search may
				// never have opened home this visit (see `#lib/resumeBooks`).
				rememberResumeBook(lang, b);
			})
			.catch(() => {});
		return () => {
			cancelled = true;
		};
	});

	// Paragraph at the top of the viewport — tracked on the throttled scroll pass
	// so the bookmark toggle can reflect whether the current spot is bookmarked.
	let topIndex = $state(0);
	const currentBookmarked = $derived(bookmarks.near(chapter.order, topIndex) !== undefined);

	function updateFraction() {
		if (!body) return;
		const rect = body.getBoundingClientRect();
		const total = rect.height;
		if (total <= 0) return;
		const seen = Math.min(Math.max(window.innerHeight - rect.top, 0), total);
		scrollFrac = Math.min(1, Math.max(0, seen / total));
		topIndex = topVisibleIndex();
	}

	/** Bookmark (or un-bookmark) the paragraph at the top of the viewport. */
	function toggleBookmark() {
		if (!body) return;
		const p = currentIndex();
		bookmarks.toggleNear(chapter.order, p, body.children[p] as HTMLElement | undefined, chapter.title);
		topIndex = p;
	}

	const minsLeft = $derived(minutesLeftOf(chapter.word_count, chapterFrac));
	// The end card's "You finished %title%", split so the chapter's name can
	// carry the content's lang, and its button's "Next: %title%".
	const [finishedBefore, finishedAfter] = $derived(t('reader.finished').split('%title%'));
	const nextNamed = $derived(
		chapter.next ? t('reader.nextNamed').replace('%title%', chapterName(chapter.next.order, chapter.next.title)) : ''
	);
	const editionLabel = $derived(
		edition === 'modern' ? t('reader.readOriginal') : t('reader.readModern')
	);
	// --- The chapter's ending: where the reader stands in the book ------------
	// One pip per chapter, filled through this one — up to END_PIPS chapters; a
	// longer book gets a plain bar (forty slivers read as texture, not count).
	// Needs the book fetch (bookForProgress), so it appears once that lands.
	const END_PIPS = 24;
	// bookWords is null exactly when the book isn't loaded; the percent is
	// bookPercent's with this chapter read to its end.
	const endProgress = $derived.by(() => {
		const w = bookWords;
		const b = bookForProgress;
		if (!w || !b) return null;
		// A Bible book counts its own chapters (Genesis 23 is "23 of 50"), not
		// the stored rows, whose Introduction and Conclusion add two.
		const bible = isBibleBookSlug(slug);
		const total = bible ? chapterTotal(slug, b.chapters.length) : b.chapters.length;
		const done = bible
			? Math.min(total, Math.max(0, chapter.order - 1))
			: b.chapters.filter((c) => c.order <= chapter.order).length;
		const percent = w.total
			? Math.min(100, Math.round(((w.before + chapter.word_count) / w.total) * 100))
			: Math.round((done / total) * 100);
		return { done, total, percent, pips: total <= END_PIPS };
	});
	// Same streak as the dashboard. Only after mount: the page is prerendered
	// without it, and reading the log during hydration would disagree with that
	// HTML for every reader who has a streak.
	let endMounted = $state(false);
	$effect(() => {
		endMounted = true;
	});
	const endStreak = $derived(endMounted ? currentStreak(readingActivity.days(), localToday()) : 0);

	// The chapter, in words that don't repeat the book title beside it — the
	// phone bar's second line and the slim bar's "Book · chapter".
	const phoneChapterLine = $derived(chapterNameIn(chapter.order, chapter.title, chapter.book_title));
	// The slim bar's "1 of 13" — from the book fetch, so it joins the bar once
	// that lands (the prerendered bar names the chapter alone). Not for a
	// one-chapter book, as the end card's progress isn't.
	// The number in "Chapter N": the Bible's own (null on its Introduction or
	// Conclusion, which say no number), else the stored order.
	const kickerNumber = $derived(chapterNumber(slug, chapter.order));
	const chapterPosition = $derived(
		endProgress && endProgress.total > 1 && kickerNumber !== null
			? t('reader.position')
					.replace('%n%', String(endProgress.done))
					.replace('%total%', String(endProgress.total))
			: ''
	);
	// The book's word counts split around the open chapter — the words before it,
	// the words after it, and the total. Computed once per (book, chapter), NOT on
	// the scroll path, then shared by both the "% through" figure and the "time
	// left in book" estimate so the two readings can never drift apart.
	const bookWords = $derived.by(() => {
		const b = bookForProgress;
		if (!b || b.slug !== slug || !b.chapters.length) return null;
		let before = 0;
		let later = 0;
		let total = 0;
		for (const c of b.chapters) {
			total += c.word_count;
			if (c.order < chapter.order) before += c.word_count;
			else if (c.order > chapter.order) later += c.word_count;
		}
		return { before, later, total };
	});
	const bookPercent = $derived.by(() => {
		const w = bookWords;
		if (!w || !w.total) return null;
		return Math.min(100, Math.round(((w.before + chapter.word_count * chapterFrac) / w.total) * 100));
	});
	// Stored on the progress record, so the home strip, /reading and the book
	// page show this same figure rather than each estimating its own.
	$effect(() => {
		if (bookPercent !== null) saveProgressPercent(slug, chapter.order, bookPercent);
	});
	// Whole minutes of reading left in the book: the tail of the open chapter plus
	// every chapter after it, at the reader's pace. Kept as an integer so the
	// localized label below reformats only when the minute count changes — not on
	// every throttled scroll tick.
	const bookMinsLeft = $derived.by(() => {
		const w = bookWords;
		if (!w) return null;
		const remainingHere = chapter.word_count * (1 - chapterFrac);
		return readingMinutes(remainingHere + w.later);
	});
	// "3 hr 12 min left in book" — the whole-book companion to the chapter's "N
	// min left" (Kindle shows both).
	const bookTimeLeftLabel = $derived(bookMinsLeft === null ? null : bookTimeLeft(bookMinsLeft));

	// --- Page-turn mode --------------------------------------------------------
	// An opt-in e-reader layout (readerPrefs.paged): the chapter body is laid out
	// in full-width CSS columns inside a fixed viewport and turned one page at a
	// time with a translateX, instead of scrolling. Only active while not
	// listening — Listen mode keeps the scrolling layout it was built against.
	let articleEl = $state<HTMLElement>();
	let pager = $state<HTMLElement>();
	let chromeEl = $state<HTMLElement>();
	let footEl = $state<HTMLElement>();
	let leadEl = $state<HTMLElement>();
	let chapterEndEl = $state<HTMLElement>();
	// The ending has a two-column spread to itself (see .end-centered).
	let endCentered = $state(false);
	// The footer's height, published as --foot-h for the article's bottom
	// clearance and the return pill (hand-kept per-breakpoint constants had
	// drifted three times). It varies with the phone action row — but NOT with
	// the bar folding, which is only a transform (design #30): folding must
	// change no layout, because shrinking the article's padding at the end of a
	// chapter clamped scrollY upward, which read as a scroll-up and unfolded it
	// again — a flicker loop. measureScrollPages reads the same number so the
	// page total doesn't shift with the fold. Removed while no footer is shown.
	let footH = 0;
	$effect(() => {
		const el = footEl;
		if (!el) return;
		const root = document.documentElement;
		const ro = new ResizeObserver(() => {
			footH = el.offsetHeight;
			root.style.setProperty('--foot-h', `${footH}px`);
		});
		ro.observe(el);
		return () => {
			ro.disconnect();
			footH = 0;
			root.style.removeProperty('--foot-h');
		};
	});

	// --- Phone chrome (below `sm`) ---------------------------------------------
	// The bar layouts switch in CSS (`sm:hidden` / `hidden sm:flex`), so the
	// prerendered page paints right. This only picks WHICH text-settings panel
	// to mount: popover and sheet share `readerUi.panelOpen`, and a hidden
	// popover's click-away handler would shut the sheet on every tap inside it.
	// mediaFlag, not svelte/reactivity's MediaQuery: hydration-safe (false in
	// the prerendered markup), so both `{#if}`s below agree with it.
	const phone = mediaFlag(PHONE);
	const isPhone = $derived(phone.matches);
	// The top bar's "⋯" group: search, notebook, edition, focus — plus bookmark
	// on phones, whose bar has no room for it.
	let moreOpen = $state(false);
	/** Close the "⋯" group, then run the chosen action. */
	const fromMore = (action: () => void) => () => {
		moreOpen = false;
		action();
	};

	// Kindle-style two-column spread: when the viewport is wide enough for two
	// comfortable columns, page mode lays the text out as an open book (two
	// columns per page) rather than one narrow centred column that wastes the
	// sides. Below the threshold it stays single-column. Tracked reactively so a
	// resize (or entering/leaving page mode) re-lays out immediately.
	const TWO_COL_MIN = 1024;
	let viewportW = $state(browser ? window.innerWidth : 0);
	const cols = $derived(paged && viewportW >= TWO_COL_MIN ? 2 : 1);
	// Single column keeps the reader's chosen measure; a two-column spread sizes
	// to two of that measure plus a centre gutter (capped to the viewport), so
	// each column stays near the comfort width the reader picked.
	const articleMax = $derived(
		cols === 2 || parallel
			? 'min(calc(2 * var(--reading-measure) + 4rem), calc(100vw - 2rem))'
			: 'var(--reading-measure)'
	);

	/**
	 * The chrome bar tracks the text it belongs to.
	 *
	 * It was a flat `max-w-3xl` (48rem) while the article ranges from 27rem to
	 * 83rem — measure (34/42/52rem) times scale (0.8–1.6) — and 88rem as a
	 * two-column spread. So the bar was up to 333px WIDER than the text at the
	 * small end and 640px NARROWER at the large end, matching it at no setting a
	 * reader can actually pick. Sharing `articleMax` puts its edges on the text's
	 * edges, and `chromeGutter` puts its padding on the text's gutter: in page
	 * mode that is the pager's own `--pgpad`, in scroll mode the reader's
	 * Margins pref (the article's `--reading-margin`) — so the controls line up
	 * with the column at every setting, not merely with the box.
	 *
	 * The floor is for the bar's sake — seven controls plus a title in 435px
	 * (narrow at 0.8x) is a crush, and unlike the prose the bar doesn't get to
	 * reflow. The min() then keeps that floor inside a phone, where 32rem is
	 * wider than the viewport.
	 */
	const chromeMax = $derived(`min(max(${articleMax}, 32rem), 100%)`);
	// The bar's side padding tracks the text's gutter (see the comment above).
	// Page mode zeroes the article padding and uses --pgpad (1.25rem); scroll
	// mode uses whatever Margins the reader chose.
	const chromeGutter = $derived(paged ? '1.25rem' : MARGIN[readerPrefs.margin]);

	// The paged viewport is fixed between the reader chrome and the progress
	// footer; measure their real heights (the chrome wraps to several rows on
	// narrow screens) so the columns never sit under either bar.
	function applyInsets() {
		if (!articleEl) return;
		const top = readerUi.focus ? 0 : (chromeEl?.offsetHeight ?? 54);
		const bot = readerUi.focus ? 0 : (footEl?.offsetHeight ?? 50);
		articleEl.style.setProperty('--pgtop', `${top}px`);
		articleEl.style.setProperty('--pgbot', `${bot}px`);
	}

	/**
	 * A Kindle-style page count. In page-turn mode it's the real column count.
	 *
	 * In scroll mode it used to be word_count / 280 — a fixed guess that ignored
	 * text size, measure and viewport, so the SAME chapter reported a different
	 * number of pages depending on the layout toggle, and "page 4 of 9" meant two
	 * unrelated things. A page is now one screenful of this chapter at the
	 * reader's current settings in either mode, which is what a paged column is
	 * too — so the figure survives the toggle and responds to the text-size and
	 * width controls the way the reader expects.
	 */
	let scrollPages = $state(1);
	const pageCount = $derived(paged ? pageTotal : scrollPages);
	const currentPage = $derived(
		paged
			? pageIndex + 1
			: Math.min(pageCount, Math.max(1, Math.round(chapterFrac * pageCount) || 1))
	);

	// --- The progress hairline (design #18) --------------------------------------
	// The slider block under the text ("Page 1 / 18 · 35 min left") became a 2px
	// line along the reader bar's bottom edge. What the block printed is the
	// line's tooltip (hover, or Tab onto it) and its accessible value.
	const progressLabel = $derived(
		[`${t('progress.page')} ${currentPage} / ${pageCount}`, chapterTimeLeft(minsLeft), bookTimeLeftLabel]
			.filter(Boolean)
			.join(' · ')
	);
	// When the hairline last seeked (see trackChrome).
	let seekedAt = 0;
	const SEEK_SETTLE_MS = 400;
	/** Seek to a fraction of the chapter: a page in page mode, a scroll otherwise. */
	function seekTo(frac: number) {
		seekedAt = performance.now();
		if (paged) {
			breakPace(); // a seek: goToPage samples, and this pair must not count
			goToPage(Math.round(frac * (pageTotal - 1)));
		} else scrubTo(frac);
	}

	/** Scroll to a fraction of the chapter — drives the draggable scrubber. */
	function scrubTo(frac: number) {
		if (!body) return;
		breakPace(); // a seek, not reading — the settle after it must not be paced
		const rect = body.getBoundingClientRect();
		const bodyTop = window.scrollY + rect.top;
		window.scrollTo({ top: Math.max(0, bodyTop - window.innerHeight + frac * rect.height) });
	}

	// Paging follows the CONTENT's direction, not the UI's: an English book pages
	// left-to-right even under an Arabic shell, and an Arabic book pages
	// right-to-left even under an English one. The browser's own bidi resolution
	// of the body's dir="auto" is the source of truth — no API field to add, and
	// it stays correct through localized()'s silent English fallback.
	let contentRtl = $state(false);
	// offsetLeft of the first element in the column flow. In LTR it is the left
	// padding; in RTL the columns overflow LEFT, so offsetLeft counts DOWN from
	// here (measured: 656 → 32 → -592 at pageW 1248). Distance from this origin is
	// direction-agnostic, and in LTR gives byte-identical results to the old
	// `offsetLeft / pageW`.
	let flowOrigin = 0;

	/** Which page a body child (paragraph) sits on — transform-independent. */
	function pageOf(el: HTMLElement): number {
		// offsetLeft is rounded to a whole px but pageW is not (see measurePages),
		// so a paragraph opening a page can read a hair short of its boundary —
		// 10.9999 pages, floored to 10. Nudge 1px further along the flow, as
		// pageOfNode does with rects.
		return pageOfOffset(el.offsetLeft + (contentRtl ? -1 : 1), flowOrigin, pageW);
	}
	/**
	 * Index of the paragraph a reader on page p is reading: the first one, in
	 * flow order, that starts on it — or, when one long paragraph fills the whole
	 * page, the one carried onto it from an earlier page (not 0, the top of the
	 * chapter). Flow order, not the smallest offsetTop: on a two-column spread
	 * the top of the right column is higher than a paragraph starting midway
	 * down the left one, but comes after it.
	 */
	function firstIndexOnPage(p: number): number {
		if (!body) return 0;
		const kids = body.children;
		let carried = 0;
		for (let i = 0; i < kids.length; i++) {
			const at = pageOf(kids[i] as HTMLElement);
			if (at === p) return i;
			if (at > p) break;
			carried = i;
		}
		return carried;
	}

	/** The paragraph the reader is on, in either layout. topVisibleIndex asks a
	 *  vertical question with no meaning in page mode, where every column shares
	 *  one top — it answered 0 on every page. */
	function currentIndex(): number {
		return paged ? firstIndexOnPage(pageIndex) : topVisibleIndex();
	}

	/**
	 * Re-measure the page width and count from the current layout, keeping the
	 * reader's place — on the paragraph they were reading, in the chapter's
	 * ending, or on the last page — rather than the same page NUMBER with other
	 * text on it after a re-flow (text settings, resize, a late font, the plan
	 * strip or reflection box arriving). `keep` is false only for the
	 * chapter-open placement, which positions the reader itself.
	 */
	function measurePages(keep = true) {
		if (!paged || !articleEl || !pager) return;
		const before = pageTotal;
		const measured = keep && !!body && (before > 1 || stickToLast);
		const wasLast = measured && (stickToLast || pageIndex >= before - 1);
		const endStart = chapterEndEl?.firstElementChild;
		const endWas = measured && endStart ? pageOfNode(endStart) : -1;
		const inEnd = endWas >= 0 && pageIndex >= endWas;
		const at = measured ? firstIndexOnPage(pageIndex) : -1;
		applyInsets();
		// The unrounded width, not clientWidth: the column flow is laid out at the
		// article's fractional width (a reading size or browser zoom gives
		// 773.75px), and an integer page width drifted from it by that fraction on
		// every page — 11 pages in, pageOfNode placed the chapter’s ending a page
		// early, so focusing a question in it turned the reader back a page.
		const w = articleEl.getBoundingClientRect().width;
		pageW = w;
		// Hand the fixed edge page-turn arrows the REAL column width, in px. They're
		// siblings of the <article>, not descendants, so they can't inherit its
		// --reading-measure to work it out themselves — and the article's own
		// max-width is a `var(--reading-measure)` expression that resolves to nothing
		// outside it. With this they park just outside the actual column instead of
		// guessing a fixed spread (which ran a wide measure's text under them).
		document.documentElement.style.setProperty('--reader-col-w', `${w}px`);
		// Apply the column width + count imperatively so the scrollWidth read below
		// reflows against them synchronously (Svelte's reactive style flush is async).
		pager.style.setProperty('--page-w', `${w}px`);
		pager.style.setProperty('--cols', `${cols}`);
		// Resolve the content direction, then drive the column flow from it. Setting
		// it on the pager (rather than letting it inherit the locale) is what makes
		// the column geometry match the text.
		contentRtl = body ? getComputedStyle(body).direction === 'rtl' : false;
		pager.style.direction = contentRtl ? 'rtl' : 'ltr';
		// Sign for the page transform: RTL pages advance to the right.
		pager.style.setProperty('--page-dir', contentRtl ? '-1' : '1');
		flowOrigin = titleEl ? titleEl.offsetLeft : 0;
		// Whole in one column (one box, not a fragment per column) and in a
		// spread's first: the facing page is blank. offsetLeft ignores the shift
		// this turns on, so measuring again gives the same answer.
		endCentered =
			cols === 2 &&
			!!chapterEndEl &&
			chapterEndEl.getClientRects().length === 1 &&
			// The column it opens, counted as pageOf counts pages.
			pageOfOffset(chapterEndEl.offsetLeft + (contentRtl ? -1 : 1), flowOrigin, w / 2) % 2 === 0;
		// Pages are `pageW`-wide windows over the column flow. ceil (with a small
		// epsilon to absorb sub-pixel over-report) counts a trailing partial page —
		// needed for a two-column spread whose last page may hold a single column.
		pageTotal = w > 0 ? Math.max(1, Math.ceil(pager.scrollWidth / w - 0.02)) : 1;
		if (pageIndex > pageTotal - 1) pageIndex = pageTotal - 1;
		if (w > 0) pagesMeasured = true;
		if (!measured) return;
		const el = body!.children[at] as HTMLElement | undefined;
		// A reader already in the ending stays where they are: a re-flow there is
		// usually their own doing (an answer opened, the composer grown), and the
		// last-page rule turned the page under the click. Only `?pg=last`, until
		// the reader acts, still pins the last page.
		const target = stickToLast
			? pageTotal - 1
			: inEnd && endStart
				? pageOfNode(endStart) + (pageIndex - endWas)
				: wasLast
					? pageTotal - 1
					: el
						? pageOf(el)
						: pageIndex;
		if (target !== pageIndex) goToPage(target, false);
	}

	/** Screenfuls of prose in scroll mode — the same unit paged mode counts. */
	function measureScrollPages() {
		if (!body) return;
		const usable = window.innerHeight - (chromeEl?.offsetHeight ?? 0) - (footH || (footEl?.offsetHeight ?? 0));
		scrollPages = usable > 0 ? Math.max(1, Math.ceil(body.scrollHeight / usable)) : 1;
	}

	// Opened with ?pg=last (a backward turn from the next chapter): stay on the
	// last page while late content grows the count, until the reader turns.
	let stickToLast = false;

	/** Turn to page p, persisting the paragraph now at the top of the page. */
	function goToPage(p: number, save = true) {
		if (save) stickToLast = false;
		pageIndex = Math.min(pageTotal - 1, Math.max(0, p));
		if (save && pageIndex > 0) midBook.clear(); // paged mode's "read on"
		if (save) {
			topIndex = firstIndexOnPage(pageIndex);
			// Not gated on listen.status like the scroll handlers: paged mode is
			// force-disabled while listening (`paged` derives on listen.status ===
			// 'idle'), so a page turn can't happen mid-listen to clobber the resume.
			saveScrollAnchor(slug, chapter.order, topIndex, 'book', getLang());
			samplePace(topIndex);
			// Paging to the last page = reached the end. `save` is false on the
			// initial restore, so opening mid-chapter at the last page doesn't fire.
			if (pageIndex >= pageTotal - 1) markChapterComplete();
		}
	}

	/** Which page any element in the pager sits on. From rects, not offsetLeft:
	 *  it can be any descendant, and it shares the pager's transform with the
	 *  title. The 1px nudge absorbs sub-pixel rects that land just short of a
	 *  page boundary. */
	function pageOfNode(el: Element): number {
		if (!titleEl) return 0;
		const r = el.getBoundingClientRect();
		const o = titleEl.getBoundingClientRect();
		return contentRtl
			? pageOfOffset(r.right - 1, o.right, pageW)
			: pageOfOffset(r.left + 1, o.left, pageW);
	}
	/** Keyboard focus landing on another page (Tab onto the plan strip, a
	 *  scripture link, the chapter's ending) turns to that page. The paged
	 *  article is `overflow: clip`, so the browser has no scroller to reveal
	 *  the element with and cannot shift the columns under the translate. */
	function onArticleFocusIn(e: FocusEvent) {
		if (!paged || !(pageW > 0)) return;
		const p = pageOfNode(e.target as Element);
		// Not saved: passing through links on the way elsewhere is not reading
		// there, and must not move the resume point or finish the chapter.
		if (p !== pageIndex) goToPage(p, false);
	}

	/** A faint fade played on each discrete page turn — the incoming page eases up
	 *  from slightly dim as it slides in, a gentler transition than the bare
	 *  translateX. Imperative (Web Animations) so it fires ONLY on a real turn, not
	 *  on every scrubber step (which calls goToPage directly), and self-restarts
	 *  cleanly turn after turn. Silent under prefers-reduced-motion. */
	function playTurnFade() {
		if (!pager || reduceMotion?.matches) return;
		pager.animate?.(
			[{ opacity: 0.6 }, { opacity: 1 }],
			{ duration: 300, easing: 'cubic-bezier(0.22, 0.61, 0.36, 1)' }
		);
	}

	/** Turn forward/back a page, rolling over to the adjacent chapter at the ends. */
	// What a turn does from here: a page, or — from the first / last page —
	// the neighbouring chapter (see turnPage), named as such for a screen reader.
	const prevTurnLabel = $derived(
		pageIndex <= 0 && chapter.prev ? t('reader.prevChapter') : t('reader.prevPage')
	);
	const nextTurnLabel = $derived(
		pageIndex >= pageTotal - 1 && chapter.next ? t('reader.nextChapter') : t('reader.nextPage')
	);

	function turnPage(dir: 1 | -1) {
		const next = pageIndex + dir;
		if (next < 0) {
			if (chapter.prev) goto(chapterHref(chapter.prev.order, 'last'));
		} else if (next > pageTotal - 1) {
			gotoChapter(chapter.next);
		} else {
			goToPage(next);
			playTurnFade();
		}
	}

	// Elements a tap or swipe must leave alone — the reader's own interactive
	// affordances. One list, shared by the touch-start guard and the click guard.
	const INTERACTIVE_NOT_MARK =
		'a, button, summary, [role="button"], input, textarea, select, .selbar, .define-pop, .scripture-pop';
	const INTERACTIVE = `${INTERACTIVE_NOT_MARK}, mark`;

	// Pointer type is stable for a session — query it once, not per click.
	const coarsePointer = browser ? window.matchMedia('(pointer: coarse)') : null;

	// --- Touch swipe-to-turn (paged mode) --------------------------------------
	// A one-finger horizontal drag follows the page with the finger and snaps on
	// release. Touch only (mouse/desktop keeps the click zones + edge arrows), and
	// only once the drag is clearly horizontal, so a vertical touch is left to do
	// nothing in this fixed, non-scrolling viewport. The live offset is a `--drag`
	// px added to the pager transform; the raw travel (not the rubber-banded one)
	// decides the turn, so a firm swipe still rolls over to the next chapter.
	let dragStartX = 0;
	let dragStartY = 0;
	let dragRawDx = 0;
	let dragRawDy = 0;
	let dragActive = false;
	let dragging = $state(false);
	// A tap that only just crossed the drag threshold can still emit a synthetic
	// click; ignore any click within this window of a swipe so the tap-turn
	// doesn't fire on top of it. A timestamp, not a latched flag — a real swipe
	// emits no click at all, and a stale flag would then eat the next honest tap.
	let lastSwipeEnd = 0;

	function onTouchStart(e: TouchEvent) {
		if (!paged || e.touches.length !== 1) return;
		const el = e.target as HTMLElement;
		if (el.closest(INTERACTIVE)) return;
		dragActive = true;
		dragging = false;
		dragStartX = e.touches[0].clientX;
		dragStartY = e.touches[0].clientY;
	}
	function onTouchMove(e: TouchEvent) {
		if (!dragActive) return;
		const dx = e.touches[0].clientX - dragStartX;
		const dy = e.touches[0].clientY - dragStartY;
		if (!dragging) {
			if (Math.abs(dx) < 12 || Math.abs(dx) <= Math.abs(dy)) return; // not yet a page drag
			dragging = true;
		}
		e.preventDefault(); // the gesture is ours now — don't also bounce the page
		dragRawDx = dx;
		dragRawDy = dy;
		const damped = dampDrag(dx, pageIndex === 0, pageIndex >= pageTotal - 1, contentRtl);
		pager?.style.setProperty('--drag', `${damped}px`);
	}
	function onTouchEnd() {
		if (!dragActive) return;
		dragActive = false;
		if (!dragging) return;
		const turn = swipeTurn(dragRawDx, dragRawDy, pageW, contentRtl);
		pager?.style.setProperty('--drag', '0px'); // settle back / animate the snap
		if (turn === 'next') turnPage(1);
		else if (turn === 'prev') turnPage(-1);
		dragging = false;
		// Only a drag short enough to still register as a tap emits a synthetic
		// click; a real (long) swipe emits none, so arming the guard for it would
		// only eat a deliberate tap that lands within the window right after.
		if (Math.abs(dragRawDx) < 24) lastSwipeEnd = performance.now();
	}
	function onTouchCancel() {
		if (!dragActive) return;
		dragActive = false;
		dragging = false;
		pager?.style.setProperty('--drag', '0px');
	}

	// touchmove has to be NON-passive so it can preventDefault — a horizontal page
	// swipe near the screen edge would otherwise trigger the browser's own
	// back/forward gesture. Svelte registers `ontouchmove={...}` as passive, so
	// bind it by hand instead.
	function swipeMove(node: HTMLElement) {
		node.addEventListener('touchmove', onTouchMove, { passive: false });
		return {
			destroy() {
				node.removeEventListener('touchmove', onTouchMove);
			}
		};
	}

	// --- Peek the chrome in focus mode -----------------------------------------
	// Focus mode hides the reader chrome; a keyboard has Esc, but a phone doesn't.
	// A swipe DOWN from the top edge briefly summons the chrome (Aa, Contents,
	// Listen, the focus toggle) so the reader can reach a control without leaving
	// immersive reading. It re-hides after a few seconds — but not while a panel
	// it opened is still up.
	let peeking = $state(false);
	let peekTimer: ReturnType<typeof setTimeout> | undefined;
	let peekTrackY = false;
	let peekStartY = 0;
	// Derive the visible peek from focus rather than resetting `peeking` in an
	// effect: leaving focus hides the chrome for free, no stale-state cleanup.
	const showPeek = $derived(readerUi.focus && peeking);
	function schedulePeekHide() {
		clearTimeout(peekTimer);
		peekTimer = setTimeout(() => {
			// Hold the chrome up while a panel it opened is still in use; otherwise
			// hide. Bounded — once focus ends or the panel closes, it stops.
			if (readerUi.focus && readerUi.panelOpen) return schedulePeekHide();
			peeking = false;
		}, 4000);
	}
	function onWinTouchStart(e: TouchEvent) {
		// Intentional pull-from-top affordance: a gesture STARTING in the top-edge
		// band and dragging down summons the chrome. The listener is passive, so it
		// never blocks a scroll — at worst a rare top-edge scroll-up also peeks.
		peekTrackY = readerUi.focus && e.touches.length === 1 && e.touches[0].clientY <= 48;
		if (peekTrackY) peekStartY = e.touches[0].clientY;
	}
	function onWinTouchMove(e: TouchEvent) {
		if (!peekTrackY) return;
		if (e.touches[0].clientY - peekStartY > 40) {
			peekTrackY = false;
			peeking = true;
			schedulePeekHide();
		}
	}
	onDestroy(() => {
		midBook.clear();
		clearTimeout(peekTimer);
		clearTimeout(returnTimer);
		clearTimeout(syncTimer);
		// Leaving the reader: drop the paged-column width so it can't skew another
		// page's :root (only this route's edge arrows read it).
		if (browser) document.documentElement.style.removeProperty('--reader-col-w');
	});

	onMount(() => {
		readerPrefs.init();
		listen.init();
	});

	/** The reader has come this far for the first time: the drop cap inks in.
	 *  Armed on arrival, spent when the ink has dried (so a later switch out of
	 *  paged mode, or into read-aloud, doesn't start it then). Only where the
	 *  ink's registered property can tween; see app.css INK-IN. */
	let inkIn = $state(false);
	const inkTweens = browser && typeof CSS !== 'undefined' && 'registerProperty' in CSS;
	const inkDried = (e: AnimationEvent) => {
		if (e.animationName === 'ink-in') inkIn = false;
	};

	// Per-chapter setup: progress, marks, restore scroll, observe title.
	$effect(() => {
		const s = slug;
		const order = chapter.order;
		const language = getLang();

		// Consume any audiobook roll-over intent up front (synchronously, so a
		// throw later in setup can't strand it): we roll into playback only if
		// THIS is the chapter read-aloud asked to continue into, not one the
		// reader picked by hand in the meantime.
		// Or the book page's "Listen to the whole book" opened this chapter to
		// start it (#lib/listenBook) — the same pick-up, from its first chapter.
		const fromBookPage = takeBookListen(s, order);
		const rollInto = autoContinueOrder === order || fromBookPage;
		autoContinueOrder = null;

		// Arriving from a bookmark / notebook deep-link (?p=N): seed the scroll
		// anchor to N *before* saveProgress reads it, so the book's resume point
		// records paragraph N. Without this, saveProgress ran with no anchor yet
		// and stored paragraph 0 — leaving the chapter before scrolling threw the
		// bookmarked spot away.
		// A `#p-N` paragraph anchor (#lib/paragraphAnchor) is the same jump.
		const hashP = paragraphFromHash(page.url.hash);
		const pParam = hashP !== null ? String(hashP) : page.url.searchParams.get('p');
		const jumpP = pParam !== null ? Number(pParam) : NaN;
		// A deep-link jump strands the reader: saveProgress below moves the book's
		// resume point to the target, so the spot they left is gone. Read it FIRST
		// and offer a way back (only when it really is somewhere else).
		clearTimeout(returnTimer);
		returnTo = null;
		clearTimeout(resumedTimer);
		resumed = false;
		// (A bare `?p=` is Number('') === 0 — finite, but not a jump.)
		const deliberateJump = Number.isFinite(jumpP) && pParam !== '';
		const ownJump = deliberateJump && ownJumpTarget === `${order}:${jumpP}`;
		// Consumed by its own arrival — or dropped by any plain navigation, so a
		// jump that never landed (cancelled, redirected) cannot linger to mute a
		// later genuine deep link to the same spot.
		if (ownJump || !deliberateJump) ownJumpTarget = '';
		if (deliberateJump && !ownJump) {
			const prior = getProgressRecord(s);
			if (prior && (prior.order !== order || prior.paragraph_index !== jumpP)) {
				offerReturn({ order: prior.order, p: prior.paragraph_index });
			}
		}
		if (Number.isFinite(jumpP) && jumpP > 0) saveScrollAnchor(s, order, jumpP, 'book', language);

		// Ask the account where it last was (answered by its own effect, once
		// the session has settled). This device's record is read HERE, before
		// saveProgress: that keeps `at` when the position is unchanged, but a
		// deep link moves it. Not after a deliberate jump (a bookmark, a search
		// hit): the reader chose that spot.
		clearTimeout(syncTimer);
		syncOffer = null;
		const localRecord = getProgressRecord(s);
		// New ground: the chapter's initial inks in (app.css, `.ink-in`). Not on
		// the page the visit entered on, whose initial a prerender has already
		// painted, nor on a return or a jump to a passage.
		inkIn = inkTweens && !untrack(() => paged) && !midBook.landing && !deliberateJump && isNewGround(localRecord, order);
		syncAsk =
			!deliberateJump && !syncDismissed.has(s)
				? { slug: s, order, language, local: localRecord }
				: null;

		// Landed mid-book from outside the site (search, a shared link) with no
		// place in this book yet: say where they are and offer the beginning
		// (#lib/midBook). Only on the page the visit entered on — a chapter
		// picked from the contents or turned to is the reader's own choice —
		// and not on chapter 1 (by number: a Bible book's is stored second,
		// after its Introduction), a plan day, or a deliberate jump. The record
		// is read BEFORE saveProgress, which is what gives them a place.
		const number = chapterNumber(s, order);
		if (
			midBook.landing &&
			localRecord == null &&
			number !== null &&
			number > 1 &&
			!deliberateJump &&
			!planSlug
		) {
			midBook.show({
				slug: s,
				bookTitle: chapter.book_title,
				author: chapter.author_name,
				order: number,
				firstHref: chapterHref(order - number + 1),
				bookHref: localizeHref(`/books/${s}`)
			});
		} else {
			midBook.clear();
		}

		saveProgress(s, order, language);
		bookmarks.load('book', s);
		// A new chapter: its paragraph lengths are counted at the first pace
		// sample (not here — see samplePace), and that sample starts a fresh
		// pair: the open itself is not reading.
		paraWords = [];
		breakPace();

		// A backward chapter turn in page mode asks to land on the last page.
		const wantLast = page.url.searchParams.get('pg') === 'last';

		(async () => {
			await tick();
			if (paged) {
				measurePages(false);
				let target = 0;
				stickToLast = wantLast;
				if (wantLast) target = pageTotal - 1;
				else if (Number.isFinite(jumpP) && body?.children[jumpP]) {
					target = pageOf(body.children[jumpP] as HTMLElement);
				} else {
					const idx = savedParagraph(s, order);
					if (idx !== null) target = pageOf(body!.children[idx] as HTMLElement);
					// Only a page past the first is news — and only then can "Start
					// from the top" not be a turn onto the LAST page (a one-page
					// chapter), which would mark the chapter read.
					if (target > 0 && !rollInto) noteResumed();
				}
				goToPage(target, false);
			} else if (Number.isFinite(jumpP) && body?.children[jumpP]) {
				placeAfterLayout(() => {
					const el = body?.children[jumpP];
					if (!el) return;
					el.scrollIntoView({ block: 'start' });
					window.scrollBy(0, -HEADER_OFFSET);
				});
			} else {
				const idx = savedParagraph(s, order);
				restoreScroll(idx);
				// Not when read-aloud rolled in: it plays from the top regardless.
				if (idx !== null && !rollInto) noteResumed();
			}
			if (!paged) updateFraction();
			// Rolled over from the previous chapter's read-aloud: pick playback up
			// at the top of this one (intent already consumed synchronously above).
			if (rollInto) reader.startListening(0);
		})();
	});

	// Re-measure the page count when the layout changes under us — text prefs,
	// freshly rendered marks — so the "Page X / Y" total and the scrubber stay
	// honest. Initial positioning is owned by the per-chapter effect above; this
	// only re-counts and clamps, so it never fights that effect.
	$effect(() => {
		if (paged) return;
		void chapter.order;
		void readerPrefs.scale;
		void readerPrefs.leading;
		void readerPrefs.measure;
		void readerPrefs.font;
		void readerUi.focus;
		untrack(() => {
			(async () => {
				await tick();
				measureScrollPages();
				// Back from page mode (Listen started, or the layout toggled): the
				// scroll fraction is from before the switch until something scrolls.
				updateFraction();
				// A newly chosen face is still downloading at this point: the
				// measure above ran on fallback metrics and triggered the fetch.
				// Count again once it lands, or the total stays stale.
				await document.fonts?.ready;
				measureScrollPages();
			})();
		});
	});

	$effect(() => {
		if (!paged) return;
		void readerPrefs.scale;
		void readerPrefs.leading;
		void readerPrefs.measure;
		void readerPrefs.font;
		void marks.list;
		void readerUi.focus;
		void cols; // one- vs two-column spread changes the page width and count
		untrack(() => {
			(async () => {
				await tick();
				measurePages();
				// Again once a newly chosen face has loaded (see the scroll effect).
				await document.fonts?.ready;
				measurePages();
			})();
		});
	});

	// One re-measure per frame, however many triggers fire in it.
	let measureQueued = false;
	function scheduleMeasure() {
		if (measureQueued) return;
		measureQueued = true;
		requestAnimationFrame(() => {
			measureQueued = false;
			untrack(() => measurePages());
		});
	}

	// The blocks above the chapter (the plan strip, fetched after the chapter
	// renders; the language notice, which can be dismissed) and the
	// chapter's ending (its reflection box is imported on demand) change size
	// after the pages were first counted — `?pg=last` then landed a page short.
	// The ending's own box is fragmented across columns and does not report its
	// contents growing, so watch its blocks (each kept whole by break-inside).
	// Only a HEIGHT change can move the page count past the other triggers; the
	// first report of each block and width-only reports are ignored.
	$effect(() => {
		if (!paged || typeof ResizeObserver === 'undefined' || !chapterEndEl) return;
		const end = chapterEndEl;
		const lead = leadEl;
		const heights = new WeakMap<Element, number>();
		const ro = new ResizeObserver((entries) => {
			let grew = false;
			for (const e of entries) {
				const h = e.contentRect.height;
				const was = heights.get(e.target);
				heights.set(e.target, h);
				if (was !== undefined && Math.abs(was - h) > 0.5) grew = true;
			}
			if (grew) scheduleMeasure();
		});
		if (lead) ro.observe(lead);
		for (const el of end.children) ro.observe(el);
		// A block appearing or leaving (the plan's reflection) re-flows too.
		const mo = new MutationObserver((records) => {
			for (const r of records) for (const n of r.addedNodes) if (n instanceof Element) ro.observe(n);
			scheduleMeasure();
		});
		mo.observe(end, { childList: true });
		return () => {
			ro.disconnect();
			mo.disconnect();
		};
	});

	// Keep the count correct — and the one/two-column choice current — across
	// viewport resizes / orientation changes.
	$effect(() => {
		if (!browser) return;
		const onResize = () => {
			viewportW = window.innerWidth;
			if (paged) scheduleMeasure();
			else untrack(measureScrollPages);
		};
		window.addEventListener('resize', onResize);
		return () => window.removeEventListener('resize', onResize);
	});

	/** The plan day covering a chapter of THIS book, when following a plan —
	 *  a day of several chapters covers each of them (`#lib/planRun`). */
	function planDayFor(order: number): number | null {
		return (plan && planDayCovering(plan.days, slug, order, planDay)?.day) || null;
	}

	/** On a chapter of a several-chapter plan day: where it stands in the day,
	 *  and the link to the day's next chapter (null on its last, which is
	 *  where the day is marked done). */
	const planRun = $derived.by(() => {
		const d = plan && planDay ? planDayCovering(plan.days, slug, chapter.order, planDay) : null;
		const step = d?.day === planDay ? runStep(d, chapter.order) : null;
		return step && { n: step.n, m: step.m, nextHref: step.next ? chapterHref(step.next) : null };
	});

	/**
	 * A chapter link that carries the reader's plan context (?plan=&day=) when the
	 * target chapter is itself a day of the plan they're following — recomputing
	 * the day rather than passing the old one through. Plain link otherwise, since
	 * a chapter outside the plan means they've stepped off its path.
	 */
	function chapterHref(order: number, pg?: 'last', modern = edition === 'modern'): string {
		const qs = new URLSearchParams();
		if (pg) qs.set('pg', pg); // land on the last page when paging backwards
		const day = planDayFor(order);
		if (plan && day) {
			qs.set('plan', plan.slug);
			qs.set('day', String(day));
		}
		const q = qs.toString();
		return localizeHref(`${bookChapterPath(slug, order, modern)}${q ? `?${q}` : ''}`);
	}

	/** Side by side on or off, keeping the reader on the paragraph they were
	 *  reading. On a wide screen the switch is also a page ⇄ scroll switch (page
	 *  mode is the wide default, and the mode takes over from it), and neither
	 *  layout's own restore runs on it — without this, turning it on from page 7
	 *  landed at the top of the chapter, and turning it off on page 1. */
	async function toggleParallel() {
		// In the chapter's ending every block is above the bar, which
		// topVisibleIndex reads as the top: keep such a reader at the last block.
		const last = body ? body.children.length - 1 : 0;
		const pastText = !paged && !!body?.lastElementChild && body.lastElementChild.getBoundingClientRect().bottom <= HEADER_OFFSET;
		const at = pastText ? last : currentIndex();
		readerPrefs.setParallel(!readerPrefs.parallel);
		await tick();
		const el = body?.children[at] as HTMLElement | undefined;
		if (paged) {
			measurePages(false);
			goToPage(el ? pageOf(el) : 0, false);
		} else restoreScroll(at > 0 && el ? at : null);
	}

	/** The current chapter in the opposite edition — drives the Modern ⇄ Original
	 *  toggle. Keeps the reader's plan context on the same chapter. */
	const editionToggleHref = () => chapterHref(chapter.order, undefined, edition !== 'modern');

	function gotoChapter(target: { order: number } | null) {
		if (target) goto(chapterHref(target.order));
	}

	/** Scroll a screenful (0.85 of the viewport) — shared by the space key and the
	 *  opt-in tap-to-page-down, so "a page" is one number in one place. */
	function pageScroll(dir: 1 | -1) {
		window.scrollBy({ top: dir * window.innerHeight * 0.85, behavior: scrollBehavior() });
	}

	/** Something is open over the page: keys and wheel are its, not a page turn. */
	const panelOpen = () =>
		paletteUi.open ||
		moreOpen ||
		reader.open ||
		define.open ||
		scripture.open ||
		readerUi.panelOpen ||
		tocOpen ||
		searchOpen ||
		notesOpen;

	/** Keyboard: ←/→ chapters (or paragraph skip while listening), space pages. */
	function onKeydown(e: KeyboardEvent) {
		if (e.metaKey || e.ctrlKey || e.altKey) return;
		const el = e.target as HTMLElement;
		if (el?.closest?.('input, textarea, select, [contenteditable="true"]') || panelOpen()) {
			// Escape here belongs to the panel, which closes itself; leaving focus
			// mode on the same key press lost both at once. The next Escape, with
			// the panel gone, exits focus mode below.
			return;
		}
		// A focused control keeps its own keys. Reached by KEYBOARD, any control:
		// Space presses it, and the arrows don't swap the chapter out from under
		// it. A control IN THE TEXT keeps Space even after a mouse click ("Mark
		// day done", Next chapter, the reflection's Save live inside the pages);
		// a toolbar button clicked with the mouse keeps focus too, but there
		// Space still pages, as readers expect.
		const control = el?.closest?.(INTERACTIVE);
		const byKeyboard = control && focusVisible(el);
		if (byKeyboard && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) return;
		if (e.key === ' ' && control && (byKeyboard || el.closest('.pager'))) return;
		// Focus mode had no keyboard exit at all: exitFocus() existed and nothing
		// called it, so the only way out was finding the floating pill.
		if (e.key === 'Escape' && readerUi.focus) {
			e.preventDefault();
			readerUi.exitFocus();
			return;
		}
		if (e.key === 'ArrowRight') {
			e.preventDefault();
			// Physical key → logical direction: in RTL, right is BACKWARDS.
			if (listen.status !== 'idle') listen.skip(1);
			else if (paged) turnPage(contentRtl ? -1 : 1);
			else gotoChapter(chapter.next);
		} else if (e.key === 'ArrowLeft') {
			e.preventDefault();
			if (listen.status !== 'idle') listen.skip(-1);
			else if (paged) turnPage(contentRtl ? 1 : -1);
			else gotoChapter(chapter.prev);
		} else if (e.key === ' ') {
			e.preventDefault();
			if (paged) turnPage(e.shiftKey ? -1 : 1);
			else pageScroll(e.shiftKey ? -1 : 1);
		}
	}

	/** The wheel turns pages in paged mode, where there is nothing to scroll
	 *  (#lib/wheelTurn). Sideways travel is the browser's own back gesture, and
	 *  with Ctrl it zooms: both are left alone, as is anything open on top. */
	const wheelTurn = createWheelTurn();
	function onWheel(e: WheelEvent) {
		if (!paged || e.ctrlKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
		if (panelOpen() || wheelBelongsElsewhere(e.target as Element)) return;
		const dir = wheelTurn(e.deltaY, e.deltaMode, e.timeStamp);
		if (dir) turnPage(dir);
	}

	/** Which zone a tap lands in (see below). Touch: thirds (deadZone 0.34).
	 *  Fine pointer: the outer 15% (0.7). Page mode turns on it; scroll mode
	 *  on a phone shows the bars from its middle (design #30). */
	function tapZone(e: MouseEvent) {
		const coarse = coarsePointer?.matches ?? false;
		return tapTurn(e.clientX, window.innerWidth, contentRtl, coarse ? 0.34 : 0.7);
	}
	/** Which page a tap in PAGED mode turns, from where it lands. */
	const pagedTurn = (e: MouseEvent) => (paged ? tapZone(e) : 'none');

	/**
	 * Tapping the page. In PAGED mode this is how you turn: on TOUCH the screen is
	 * split into thirds (Kindle's model) — the right third goes forward, the left
	 * third back, and the centre third toggles the chrome (immersive focus mode).
	 * The split is physical; RTL content flips which side is "next" (handled in
	 * tapTurn). On a fine pointer only the outer 15% stays live (deadZone 0.7):
	 * there a click in the body is for selecting, and the edge arrows are the
	 * affordance, so a half-screen click zone would fight normal clicking — and
	 * the centre does nothing rather than stealing a text-selection click.
	 *
	 * In SCROLL mode a tap turns nothing unless the reader opted into
	 * `tapToScroll`, and then only in the lower part of the screen, on touch —
	 * scrolls down a screenful. This is deliberately NOT the old removed
	 * behaviour, where an implicit edge tap in scroll mode threw a phone reader
	 * into the previous/next CHAPTER off ~34px of live body text, unmarked and
	 * hard to undo. Changing which page you're on is fine and reversible;
	 * changing which chapter you're in off a stray tap is not.
	 */
	function onArticleClick(e: MouseEvent) {
		// The reader is acting on the page in front of them: it is no longer
		// "the last page, wherever that lands" (see measurePages).
		stickToLast = false;
		// A click right on the heels of a swipe is that swipe's synthetic tap.
		if (performance.now() - lastSwipeEnd < 400) return;
		if (reader.onScriptureClick(e)) return;
		const el = e.target as HTMLElement;
		if (el.closest(INTERACTIVE_NOT_MARK)) return;
		// A highlight is text like any other to a page turn: tapped in a turn
		// zone it turns the page (the note opens from the centre, or the notes
		// drawer).
		if (el.closest('mark') && pagedTurn(e) === 'none') return;
		if (window.getSelection()?.toString()) return;
		const coarse = coarsePointer?.matches ?? false;
		if (paged) {
			const turn = pagedTurn(e);
			if (turn === 'next') turnPage(1);
			else if (turn === 'prev') turnPage(-1);
			else if (coarse) readerUi.toggleFocus();
			return;
		}
		if (readerPrefs.tapToScroll && coarse && e.clientY / window.innerHeight > 0.66) {
			pageScroll(1);
			return;
		}
		// Phone, scroll mode (design #30): the bars fold away as the reader
		// reads on, and a tap in the middle third — the same zone that shows the
		// controls in page mode — brings them back (or folds them again). The
		// outer thirds stay inert here: no chapter turns off a stray edge tap.
		// A tap that closes an open menu or popover only closes it.
		const overlayOpen = panelOpen();
		if (coarse && isPhone && !overlayOpen && tapZone(e) === 'none') {
			barHidden = !hideChrome;
		}
	}

	// Prefetch the next chapter when the browser is idle: the plain GET flows
	// through the service worker's stale-while-revalidate cache, so the next
	// tap is instant and the chapter becomes readable offline too.
	$effect(() => {
		const next = chapter.next;
		const s = slug;
		const language = editionLang(edition);
		// A crawler never taps Next: don't spend an API read on it (#lib/crawler).
		if (!next || isCrawler()) return;
		const url = `${API_BASE_URL}/api/library/books/${s}/chapters/${next.order}/?language=${language}`;
		// timeout guarantees the prefetch even when idle never comes (busy or
		// backgrounded tab); setTimeout covers browsers without rIC (Safari).
		const idle =
			'requestIdleCallback' in window
				? (fn: () => void) =>
						(window as Window & {
							requestIdleCallback: (cb: () => void, opts?: { timeout: number }) => number;
						}).requestIdleCallback(fn, { timeout: 3000 })
				: (fn: () => void) => setTimeout(fn, 1500);
		nextPreview = '';
		// A slow fetch for THIS chapter's successor must not land after the reader
		// has turned the page — it would put the chapter they are now reading under
		// "Next". Same cancel-flag shape as the book fetch above.
		let cancelled = false;
		idle(() => {
			if (cancelled) return;
			// The response used to be thrown away; now its opening line feeds the
			// "up next" card, so this is a read as well as a cache warm. It stays a
			// raw fetch of the same URL on purpose — that is what makes the service
			// worker's cache entry the one the navigation will hit; routing it
			// through apiFetch would change the key and warm nothing.
			fetch(url)
				.then((r) => (r.ok ? r.json() : null))
				.then((ch: { body_html?: string } | null) => {
					if (!cancelled) nextPreview = openingLine(ch?.body_html ?? '');
				})
				.catch(() => {});
		});
		return () => {
			cancelled = true;
		};
	});

	// Reading-plan context (?plan=<slug>&day=<n>): show the Day N of M strip and
	// a mark-done action. The plan is fetched lazily — only when the params are
	// present — and cached across day navigations within the same plan.
	const planSlug = $derived(page.url.searchParams.get('plan'));
	const planDay = $derived(Number(page.url.searchParams.get('day')) || 0);
	let plan = $state<PlanDetail | null>(null);
	$effect(() => {
		const s = planSlug;
		if (!s) {
			plan = null;
			return;
		}
		if (plan?.slug === s) return;
		getPlan(s, getLang())
			.then((p) => (plan = p))
			.catch(() => (plan = null));
	});

	/** Mark today done, then continue: next day's chapter, or back to the plan. */
	function completeDay() {
		if (!plan || !planDay) return;
		// A plan reads its chapters out of order, so opening a day's chapter is a
		// jump ahead; finishing the day is what says the chapter was read.
		markReached(slug, chapter.order);
		// A plan followed in Modern English carries on in it.
		goto(localizeHref(completePlanDay(plan, planDay, edition === 'modern')));
	}

	function topVisibleIndex(): number {
		if (!body) return 0;
		const kids = body.children;
		for (let i = 0; i < kids.length; i++) {
			if (kids[i].getBoundingClientRect().bottom > HEADER_OFFSET) return i;
		}
		return 0;
	}

	/**
	 * The paragraph this chapter reopens at, or null for the top: this device's
	 * anchor, else the synced resume point when it names this chapter (so
	 * "continue reading" lands right on a fresh device too). Only a paragraph
	 * past the first that exists — the same rule `#lib/earlyResume` applies
	 * before paint, so the two always agree on what counts as a resume.
	 */
	function savedParagraph(s: string, order: number): number | null {
		const rec = getProgressRecord(s);
		const idx =
			getScrollAnchor(s, order, 'book', getLang()) ??
			(rec && rec.order === order && rec.language === getLang() ? rec.paragraph_index : null);
		return idx && idx > 0 && body?.children[idx] ? idx : null;
	}

	/** Scroll to paragraph `idx`, or the top for null. */
	function restoreScroll(idx: number | null) {
		if (idx === null) {
			window.scrollTo(0, 0);
			return;
		}
		placeAfterLayout(() => {
			const el = body?.children[idx];
			if (!el) return;
			el.scrollIntoView({ block: 'start' });
			window.scrollBy(0, -HEADER_OFFSET);
		});
	}

	// The reader's pace, fed from the same samples the resume point already
	// produces — "the top paragraph moved from 4 to 7 in 51 s" (see #lib/pace).
	// A pair must be two rest points in one stretch of READING, so it is broken
	// (`lastSample = null`) by anything else that moves the top: a chapter
	// open, a scrub, read-aloud's playback, the tab going away — a backgrounded
	// tab's clock keeps running but nobody is reading.
	let paraWords: number[] = [];
	let lastSample: PaceSample | null = null;
	const breakPace = () => {
		lastSample = null;
	};
	function samplePace(p: number) {
		if (document.visibilityState !== 'visible') {
			breakPace();
			return;
		}
		// Counted lazily, at the first sample of a chapter: this runs from event
		// handlers, where reading `body` tracks nothing. In the chapter effect it
		// made the whole setup re-run on mount, once `bind:this` landed — which
		// re-read this device's record AFTER the open had touched it and killed
		// the cross-device offer on exactly the cold load it exists for.
		if (!paraWords.length && body) paraWords = paragraphWordCounts(body.children);
		const now = Date.now();
		if (lastSample) {
			const d = paceDelta(lastSample, { p, at: now }, paraWords);
			if (d) {
				readingPace.record(d.words, d.ms);
				// Same validated active-reading time feeds "time on site".
				readingTimer.record(d.ms, { kind: 'book', slug, language });
			}
		}
		lastSample = { p, at: now };
	}
	$effect(() => {
		document.addEventListener('visibilitychange', breakPace);
		return () => document.removeEventListener('visibilitychange', breakPace);
	});
	$effect(() => {
		// Read-aloud moves the top at the voice's pace, not the reader's: a pair
		// straddling a listen would write the TTS speed into the reading pace.
		void listen.status;
		breakPace();
	});

	// Throttled save of the topmost visible paragraph as the scroll anchor.
	//
	// Through `topVisibleIndex()` — the same question the restore's contract is
	// written against. This used to ask its own: the first paragraph whose TOP
	// had passed the header line, minus one. Restore parks paragraph N just
	// below that line, and that rule answers N-1 for the same screen, so a
	// chapter reopened where it was left recorded one paragraph earlier each
	// time. Two rules for one contract is precisely the drift the shared
	// HEADER_OFFSET was introduced to end.
	let saveTimer: ReturnType<typeof setTimeout> | undefined;
	function onScroll() {
		trackChrome();
		// The mid-book welcome steps aside once the reader has read on a
		// screen's worth: it was a door, not a bar.
		if (midBook.current && window.scrollY > window.innerHeight) midBook.clear();
		clearTimeout(saveTimer);
		saveTimer = setTimeout(saveScrollNow, 250);
	}
	// Hidden before the settle delay ran (the phone locked mid-scroll): save the
	// place now and send it, so another device resumes where the reader got to.
	$effect(() =>
		onPageHidden(() => {
			if (saveTimer !== undefined) saveScrollNow();
			readingSync.flushQueued();
		})
	);
	function saveScrollNow() {
		clearTimeout(saveTimer);
		saveTimer = undefined;
		// Page mode saves on each turn (goToPage); a stray window scroll there
		// would store topVisibleIndex(), which is 0 on every page.
		if (!body || paged) return;
		updateFraction();
		// While actively playing, listen.start's onAdvance owns the resume point
		// (the spoken paragraph); don't overwrite it with the viewport-top one.
		// While PAUSED we do save — the reader may be scrolling ahead to read.
		if (listen.status !== 'playing') {
			const top = topVisibleIndex();
			saveScrollAnchor(slug, chapter.order, top, 'book', getLang());
			samplePace(top);
		}
		// Scrolled to the bottom of the chapter. markChapterComplete ignores the
		// post-open settle window, so the restore-scroll landing at a saved
		// end-of-chapter position doesn't count as finishing.
		if (scrollFrac >= 0.999) markChapterComplete();
	}

	const cite = $derived({
		author: chapter.author_name,
		book: chapter.book_title,
		chapter: chapterName(chapter.order, chapter.title),
		url: page.url.href,
		// The postcard's stamp colour and postmark year, once the book has loaded.
		color: bookForProgress?.cover_color,
		year: bookForProgress?.publication_year,
		// The quote card's mount: the cover's painting, only when it is a
		// wordless one (a designed cover carries its English title).
		ground: isArtCover(bookForProgress?.cover_url) ? bookForProgress?.cover_url : undefined
	});

	// Everything attached to the TEXT — highlights, notes, the selection bar,
	// listen follow-along, search hits — is shared with the sermon and biography
	// readers. Position is not: page-turn mode has no scroll offset, so the
	// paging code above stays here and hands the machinery its own answer for
	// "which paragraph am I on".
	const reader = createReaderText({
		kind: () => 'book',
		slug: () => slug,
		order: () => chapter.order,
		// The RESOLVED edition (`data.language`), not the requested one. Marks
		// index the characters of the text actually on the page, and +page.ts
		// falls back to English on a 404 — so a book with no Arabic copy read
		// under /ar shows English prose, and tagging those marks `ar` would
		// mispaint them the day an Arabic translation ships. Same for
		// ?edition=modern on a book that has no modern edition.
		language: () => language,
		placeLanguage: getLang,
		markTapTurnsPage: (ev) => pagedTurn(ev) !== 'none',
		body: () => body,
		topIndex: currentIndex,
		reveal: (el) => (paged ? goToPage(pageOfNode(el), false) : el.scrollIntoView({ block: 'center', behavior: scrollBehavior() })),
		listenTitle: () => chapterName(chapter.order, chapter.title),
		listenArtist: () => chapter.author_name,
		listenAlbum: () => chapter.book_title,
		// The book's cover for the lock screen — its shareable raster, then the
		// webp variants — once the book fetch above has landed; the house icon
		// stands in before that (listenMedia appends it).
		listenArtwork: () =>
			bookForProgress
				? [shareImage(bookForProgress)?.url, ...coverVariants(bookForProgress.cover_url).reverse()]
				: [],
		cite: () => cite,
		searchQuery: () => page.url.searchParams.get('q') ?? '',
		// Audiobook roll-over: when a chapter finishes reading itself, continue
		// into the next one. Only when there is a next chapter — the last chapter
		// simply stops. gotoChapter navigates; the per-chapter effect resumes.
		// A children's chapter's questions, spoken after it (listenEpilogue), are
		// where a family talks, not a bridge to the next chapter: there the
		// reading stops. Everything else rolls on like an audiobook.
		onListenFinish: () => {
			if (chapter.next && !spokenQuestions.length) {
				autoContinueOrder = chapter.next.order;
				gotoChapter(chapter.next);
			}
		},
		listenEpilogue: () => spokenQuestions,
		listenDefaultRate: () => (childrens ? GENTLE_RATE : undefined)
	});

	// The young-reader layout follows the open edition, and goes when the reader
	// leaves it (readerPrefs never stores it — see YOUNG_LAYOUT).
	// What read-aloud says after a children's chapter: the heading, then each
	// question — never the answers, which are for the grown-up to read when they
	// want to. The heading is interface copy, so it is spoken only when the
	// interface speaks the book's language (the voice is the book's).
	const spokenQuestions = $derived(
		childrens && chapterQuestions.length
			? [
					...(getLang() === contentLang(language) ? [questionsCopy.title] : []),
					...chapterQuestions.map((qa) => qa.q)
				]
			: []
	);
	// While those are spoken there is no paragraph to highlight: bring the
	// questions themselves into view instead, once, as the first one begins.
	$effect(() => {
		const bodyCount = body?.children.length ?? 0;
		if (listen.status === 'idle' || !spokenQuestions.length || listen.current !== bodyCount) return;
		document.getElementById('questions')?.scrollIntoView({
			block: 'start',
			behavior: prefersReducedMotion() ? 'auto' : 'smooth'
		});
	});

	// Before the DOM updates, so a children's chapter lays out once, in its own
	// layout, rather than flashing the reader's and re-measuring. Set at init
	// too: an effect never runs in the prerender, and the hydrating render must
	// draw what the prerender drew — so both bake the young layout into the
	// article's style, and the page paints in it. Put back when the page goes —
	// on the server too, where `readerPrefs` is one object for every page.
	readerPrefs.youngEdition = untrack(() => childrens);
	onDestroy(() => (readerPrefs.youngEdition = false));
	$effect.pre(() => {
		readerPrefs.youngEdition = childrens;
	});

	// A chapter of the Bible carries verse numbers (build_owb_book); only then does
	// the Aa panel offer to hide them. Read off the body itself, so it is right
	// before the book fetch lands — and on the introduction, which has none.
	const verseNumbered = $derived(hasVerseNumbers(chapter.body_html));
	// "Words in this chapter" (see the chip row under the text): the glossary is
	// English, so only an English text gets the row.
	const glossaryWords = $derived(
		language === 'en' || edition === 'modern' ? glossaryTermsIn(chapter.body_html ?? '') : []
	);
	// "A question for the table" (Brave for God): one for a parent to ask at
	// dinner after the story. Only the original text (a modern edition is
	// another wording of it, and its load sends none) and only where this
	// language has one (#lib/tableQuestions, read in +page.ts).
	const tableQ = $derived(edition === 'modern' ? null : data.tableQ);
	$effect.pre(() => {
		readerPrefs.scripture = verseNumbered;
	});
	onDestroy(() => (readerPrefs.scripture = false));

	// Shared by both <ReaderControls> mounts (popover, phone sheet). `layout`
	// and `margins` stay literal on each tag — readerSurfaces.test.ts reads them.
	const rcProps = $derived({
		align: readerPrefs.effectiveAlign(paged),
		sample: metaDescription.slice(0, 90)
	});

	// --- Auto-hide the top bar on scroll-down (scroll mode) --------------------
	// More reading area without a mode to discover: the top bar slides away as you
	// read on and returns the moment you scroll back up (or reach the top). The
	// bottom progress bar and the 2px progress hairline stay. `barHidden` is the
	// raw scroll-direction intent; `hideChrome` gates it so the bar is only ever
	// hidden in plain scroll reading — never in page-turn or focus mode, and never
	// while a drawer, the text-settings panel, or a focus-peek owns the screen.
	let barHidden = $state(false);
	let lastScrollY = 0;
	function trackChrome() {
		const y = window.scrollY;
		// A seek on the hairline scrolls too, but it is not reading on: folding
		// the bar there would pull the line out from under the pointer.
		// Nor while the keyboard is on one of the bars' controls: the two bars
		// stay together, and focus is never on a control the reader can't see.
		if (performance.now() - seekedAt > SEEK_SETTLE_MS && !keyboardInBars())
			barHidden = nextBarHidden(barHidden, y, lastScrollY, window.innerHeight);
		lastScrollY = y;
	}
	/** Whether `el` has keyboard focus. `:focus-visible` is a SyntaxError in
	 *  `matches()` before Safari 15.4 (the app targets iOS 15.0), and this runs
	 *  in the scroll handler: a throw there would stop the bars folding at all. */
	function focusVisible(el: Element | null | undefined) {
		try {
			return !!el?.matches?.(':focus-visible');
		} catch {
			return false;
		}
	}
	/** Keyboard focus (`:focus-visible`) inside the top bar or the phone row. */
	function keyboardInBars() {
		const el = document.activeElement;
		return focusVisible(el) && !!(chromeEl?.contains(el) || footEl?.contains(el));
	}
	/** Tab landing in a folded bar brings both bars back. A pointer focus — a
	 *  press on the hairline to seek, a drawer handing focus back — does not:
	 *  `:focus-visible` only, the rule the top bar's CSS has kept since #7. */
	function unfold(e: FocusEvent) {
		if (focusVisible(e.target as Element)) barHidden = false;
	}
	const hideChrome = $derived(
		barHidden &&
			!paged &&
			!readerUi.focus &&
			!readerUi.panelOpen &&
			!moreOpen &&
			!reader.open &&
			!showPeek
	);
	// A fresh chapter — or leaving focus mode — opens with the bar visible; the
	// reader's own scrolling re-hides it.
	$effect(() => {
		void chapter.order;
		void readerUi.focus;
		barHidden = false;
	});
</script>

<!-- A Modern English edition is AI-rewritten text: kept out of the index as well
     as the sitemap while #lib/sitemap's MODERN_EDITIONS_INDEXED is off. A
     translation held out of search says noindex itself, in <Seo>. -->
<svelte:head>
	{#if (edition === 'modern' && !MODERN_EDITIONS_INDEXED) || (bibleNoindex && !chapter.search_held)}
		<meta name="robots" content="noindex" />
	{/if}
	<!-- The payload minus its body, for the hydration load: the body is read back
	     from the prose below instead of shipping twice (#lib/chapterSeed). A data
	     block, not markup: JSON, `<`-escaped, as #lib/seo's jsonLd() is. -->
	<!-- eslint-disable-next-line svelte/no-at-html-tags -->
	{@html chapterSeedTag(chapter, language, page.url.pathname)}
</svelte:head>
<Seo
	title={titleTag}
	description={metaText}
	{canonical}
	hreflang={headHreflang}
	searchHeld={chapter.search_held}
	ogType="article"
	{ogImage}
	ogImageWidth={LANDSCAPE_WIDTH}
	ogImageHeight={LANDSCAPE_HEIGHT}
	ogImageAlt="{t('a11y.coverOf')} {chapter.book_title}"
	structuredData={[chapterLd, crumbsLd]}
/>
<svelte:window
	onscroll={onScroll}
	onkeydown={onKeydown}
	onwheel={onWheel}
	ontouchstart={onWinTouchStart}
	ontouchmove={onWinTouchMove}
/>

<!-- Reader top bar: breadcrumb / context + controls. Hidden in focus mode,
     except a transient peek summoned by a swipe-down from the top (see above). -->
{#if !readerUi.focus || showPeek}
	<!-- Pinned to the top. In scroll mode it's `sticky` (rides the scroll, then
	     sticks); in page mode nothing scrolls, so it's `fixed` — and crucially a
	     `sticky` sibling makes Chromium drop the top line of the reader's later
	     paged columns (a paint bug), which `fixed` avoids.

	     `fixed` measures from the VIEWPORT, though, so `.reader-chrome.fixed`
	     below starts it at var(--appnav-h): whatever sits above the page. Since
	     design #7 the reader draws no site nav, so that is 0 on the website and
	     the status strip in the phone app — when the nav was still drawn here,
	     a `top-0` bar sat underneath it, every control invisible and
	     unclickable. -->
	<!-- This is the reader's ONE bar: no site nav above it, no footer below the
	     text (the root layout's `siteChrome`). The site's destinations live at
	     the end of its "⋯" group (ReaderSiteLinks). -->
	<div
		bind:this={chromeEl}
		class="reader-chrome top-0 inset-x-0 z-(--z-pinned) border-b border-border bg-bg/90 backdrop-blur max-sm:bg-bg max-sm:backdrop-blur-none"
		class:fixed={paged || showPeek}
		class:sticky={!paged && !showPeek}
		class:peeking={showPeek}
		class:autohidden={hideChrome}
		onfocusin={unfold}
	>
		{@render hairline(false)}
		<div
			class="mx-auto flex items-center justify-between gap-0.5 py-1.5 sm:gap-3 sm:py-2.5"
			style="max-width: {chromeMax}; padding-inline: {chromeGutter}"
		>
			<!-- Phone bar: Back · where you are · Contents · "⋯" (the "⋯" is the
			     shared one at the end of the row). Chapter turning, Listen and Text
			     settings move to the bottom bar, in thumb reach; the rest folds into
			     "⋯". Eight icons in one row overflowed a 320px phone and left no
			     room to say where you are. -->
			<div class="flex min-w-0 flex-1 items-center gap-0.5 sm:hidden">
				<a
					href={localizeHref(`/books/${slug}`)}
					class="btn btn-icon btn-ghost min-w-11 shrink-0"
					aria-label={t('reader.backToContents')}
					title={t('reader.backToContents')}
					><Icon name="chevron-left" size={20} /></a
				>
				<!-- Where you are, and a tap on it opens the contents (phone review
				     2026-12-18: it was plain text, so the bar's widest target did
				     nothing). Spans, as a button holds phrasing content only. -->
				<button
					type="button"
					class="min-h-11 min-w-0 flex-1 text-center"
					onclick={() => (tocOpen = true)}
					aria-haspopup="dialog"
					title={t('reader.contents')}
				>
					<span class="block truncate text-small font-semibold text-text">{chapter.book_title}</span>
					<!-- The chapter's place in the book ("1 of 13") as on the wider bar;
					     the chapter's name gives way first. -->
					<span class="flex min-w-0 justify-center gap-1 text-small text-muted">
						<bdi class="truncate">{phoneChapterLine}</bdi>
						{#if chapterPosition}
							<span class="sep" aria-hidden="true">·</span><span class="shrink-0 whitespace-nowrap">{chapterPosition}</span>
						{/if}
					</span>
				</button>
				<button
					class="btn btn-icon btn-ghost min-w-11 shrink-0"
					onclick={() => (tocOpen = true)}
					aria-label={t('reader.contents')}
					title={t('reader.contents')}><Icon name="list" size={20} /></button
				>
			</div>
			<!--
				Hidden below `sm`. The controls alone need ~303px of a 360px phone, so
				with this block in the row the bar wrapped to THREE rows — 141px of an
				780px viewport — and squeezed this text to five pixels wide, which is
				not a label, just a thing pushing everything else out of line. The
				phone bar's own title block (above) says the same, so nothing is lost
				by standing this down where there is no room for it.
			-->
			<!-- From `sm`: ‹ Book title (the way back — a link to the book page) ·
			     where you are · "1 of 13" once the book's contents have loaded. -->
			<div class="hidden min-w-0 flex-1 items-center gap-1 sm:flex">
				<a
					href={localizeHref(`/books/${slug}`)}
					class="flex min-w-0 shrink items-center gap-1 text-small font-semibold text-text hover:text-accent"
					title={t('reader.backToContents')}
					><Icon name="chevron-left" size={18} class="shrink-0" /><bdi class="truncate">{chapter.book_title}</bdi></a
				>
				<span class="flex min-w-0 shrink-[2] items-center gap-1 text-small text-muted">
					<span class="sep" aria-hidden="true">·</span><bdi class="truncate">{phoneChapterLine}</bdi>
					{#if chapterPosition}
						<span class="sep" aria-hidden="true">·</span><span class="shrink-0 whitespace-nowrap">{chapterPosition}</span>
					{/if}
				</span>
			</div>
			<!-- From `sm`: Contents · Aa · Listen · Bookmark · "⋯" — icons with
			     tooltips (`title`) and accessible names. Previous/Next chapter,
			     Search, Notebook, Edition, Focus and the site's destinations fold
			     into "⋯" (the sermon bar's shape). -->
			<div class="flex shrink-0 items-center gap-0.5">
				<div class="hidden sm:contents">
					<button
						class="btn btn-icon btn-ghost"
						onclick={() => (tocOpen = true)}
						aria-label={t('reader.contents')}
						title={t('reader.contents')}><Icon name="list" size={18} /></button
					>
					<!-- `layout`: the chapter reader is the one surface that implements
					     paged mode, so it is the one that offers the switch. -->
					<!-- `sample`: the chapter's opening line, so the panel's live preview
					     restyles the reader's own prose. metaDescription is already the
					     body's plain text. -->
					<!-- Not mounted on phones, where the bottom sheet takes over. -->
					{#if !isPhone}
						<ReaderControls layout={!parallel} margins {...rcProps} />
					{/if}
					{#if listen.offered}
						<button
							class="btn btn-icon btn-ghost"
							class:text-accent={listen.status !== 'idle'}
							onclick={() => (listen.status === 'idle' ? reader.startListening() : listen.stop())}
							aria-label={t('reader.listen')}
							aria-pressed={listen.status !== 'idle'}
							title="{t('reader.listen')} · {listenTime(chapter.word_count, listen.rate)}"
							><Icon name="headphones" size={18} /></button
						>
					{/if}
					<button
						class="btn btn-icon btn-ghost"
						class:text-accent={currentBookmarked}
						onclick={toggleBookmark}
						aria-label={t('reader.bookmark')}
						title={currentBookmarked ? t('reader.removeBookmark') : t('reader.bookmark')}
						aria-pressed={currentBookmarked}><Icon name="bookmark" size={18} /></button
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
						aria-controls={moreOpen ? 'reader-more' : undefined}
						aria-label={t('reader.moreTools')}
						title={t('reader.moreTools')}
						><Icon name="more" size={20} class="sm:size-[18px]" /></button
					>
					{#if moreOpen}
						<!-- A labelled group, not role="menu" (no arrow-key roving) — the
						     same treatment as AccountMenu. -->
						<div id="reader-more" class="account-menu more-group" role="group" aria-label={t('reader.moreTools')}>
							{#if isPhone}
								<button
									class="account-item more-item"
									class:text-accent={currentBookmarked}
									onclick={fromMore(toggleBookmark)}
									aria-pressed={currentBookmarked}
									><Icon name="bookmark" size={20} />{currentBookmarked
										? t('reader.removeBookmark')
										: t('reader.bookmark')}</button
								>
							{:else}
								<!-- The phone's footer row carries Previous/Next; from `sm` they
								     live here, off the slim bar (← → turn chapters too). -->
								{#if chapter.prev}
									<a
										class="account-item more-item"
										href={chapterHref(chapter.prev.order)}
										onclick={() => (moreOpen = false)}
										><Icon name="chevron-left" size={20} />{t('reader.prevChapter')}</a
									>
								{/if}
								{#if chapter.next}
									<a
										class="account-item more-item"
										href={chapterHref(chapter.next.order)}
										onclick={() => (moreOpen = false)}
										><Icon name="chevron-right" size={20} />{t('reader.nextChapter')}</a
									>
								{/if}
							{/if}
							<button class="account-item more-item" onclick={fromMore(() => (searchOpen = true))}
								><Icon name="search" size={20} />{t('reader.search')}</button
							>
							<button class="account-item more-item" onclick={fromMore(() => (notesOpen = true))}
								><Icon name="book" size={20} />{t('notebook.title')}</button
							>
							{#if chapter.has_modern_edition}
								<a
									class="account-item more-item"
									href={editionToggleHref()}
									data-sveltekit-reset="false"
									onclick={() => (moreOpen = false)}
									><Icon name="layers" size={20} />{editionLabel}</a
								>
							{/if}
							<!-- Side by side: a toggle on the Original; from the Modern edition
							     it leads to the Original with the mode on (the Original's body is
							     the left column, where marks live). -->
							{#if parallelMenu}
								{#if edition === 'modern'}
									<a
										class="account-item more-item"
										href={editionToggleHref()}
										data-sveltekit-reset="false"
										title={t('reader.sideBySideHint')}
										onclick={() => {
											moreOpen = false;
											readerPrefs.setParallel(true);
										}}><Icon name="columns" size={20} />{t('reader.sideBySide')}</a
									>
								{:else}
									<button
										class="account-item more-item"
										class:text-accent={parallel}
										aria-pressed={parallel}
										title={t('reader.sideBySideHint')}
										onclick={fromMore(toggleParallel)}
										><Icon name="columns" size={20} />{t('reader.sideBySide')}</button
									>
								{/if}
							{/if}
							<button class="account-item more-item" onclick={fromMore(() => readerUi.toggleFocus())}
								><Icon name="maximize" size={20} />{readerUi.focus
									? t('reader.exitFocus')
									: t('reader.focus')}</button
							>
							<ReaderSiteLinks onpick={() => (moreOpen = false)} />
						</div>
					{/if}
				</div>
			</div>
		</div>
	</div>
{/if}

<!-- Hidden during a peek: the peeked chrome carries its own focus toggle, and
     the full-width bar would otherwise sit on top of this pill. -->
{#if readerUi.focus && !showPeek}
	<FocusExit />
{/if}

<!-- A full-viewport wash behind the paged columns, so the margins beside the
     measure-capped spread are the same shade as the page — no lighter corners. -->
{#if paged}
	<div class="paged-backdrop" aria-hidden="true"></div>
{/if}

<!-- The chapter's progress: a 2px line along the reader bar's bottom edge
     (design #18 — it replaced the slider block under the text). Rendered
     inside the bar at `top: 100%`, so it rides the bar's own transform: at
     the bar's edge while it shows, at the top of the viewport while it is
     folded away. In focus mode (no bar) it is fixed at the top instead.

     It is still the scrubber: page mode has no scrollbar, so without it page
     12 of 18 is eleven turns away. A transparent range input lies over the
     line, so dragging or clicking seeks and Tab lands on it (arrow keys step
     a page at a time in page mode). On touch it is on in page mode only — in
     scroll mode the strip would sit over the text, and the scroll is the
     seek. Hover, focus or a drag shows the time left; aria-valuetext says the
     same to a screen reader. Not in Listen mode, which moves through the
     chapter itself. -->
{#snippet hairline(top: boolean)}
	<div class="hairline" class:top class:paged>
		<div class="read-progress" style="transform: scaleX({chapterFrac})" aria-hidden="true"></div>
		{#if listen.status === 'idle'}
			<input
				class="hairline-seek"
				type="range"
				min="0"
				max="1"
				step={paged && pageTotal > 1 ? 1 / (pageTotal - 1) : 0.005}
				value={paged && pageTotal > 1 ? pageIndex / (pageTotal - 1) : chapterFrac}
				oninput={(e) => seekTo(Number(e.currentTarget.value))}
				aria-label={t('progress.scrub')}
				aria-valuetext={progressLabel}
			/>
			<span class="hairline-tip" style="--f: {chapterFrac}" aria-hidden="true">{progressLabel}</span>
		{/if}
	</div>
{/snippet}

<!-- On the plan strip at the top and under the reflection at the end: in page
     mode those are pages apart, and the end is where a day is finished. -->
{#snippet markDayDone(planSlug: string, day: number)}
	<PlanDayDone slug={planSlug} {day} oncomplete={completeDay} />
{/snippet}

<!-- svelte-ignore a11y_no_noninteractive_element_interactions, a11y_click_events_have_key_events -->
<article
	bind:this={articleEl}
	class="mx-auto reading-article pt-12 pb-10"
	class:paged
	class:focus={readerUi.focus}
	class:twocol={cols === 2}
	class:young-edition={childrens}
	style="{readerPrefs.styleFor(paged)}; --article-max: {articleMax}"
	onclick={onArticleClick}
	onfocusin={onArticleFocusIn}
	ontouchstart={onTouchStart}
	ontouchend={onTouchEnd}
	ontouchcancel={onTouchCancel}
	use:swipeMove
>
	<!-- Not on phones: there the top bar's title block already names the book
	     and chapter, and the trail wrapped to two lines repeating it. Only the
	     visible trail — the BreadcrumbList JSON-LD (crumbsLd) still ships. -->
	<div class="max-sm:hidden"><Breadcrumb items={crumbs} /></div>

	<!-- The pager wraps everything the reader acts on: the plan strip, the
	     chapter, and its ending. In scroll mode it is display:contents (no
	     effect); in page mode it becomes the translated CSS-column content and
	     anything outside it — only the breadcrumb — is hidden. Keep it that way:
	     readerPagedEnding.test.ts. -->
	<div class="pager" class:dragging bind:this={pager} style="--page-w:{pageW}px; --page-idx:{pageIndex}; --cols:{cols};">
		<div bind:this={leadEl}>
			<LanguageFallbackNotice {fallback} alternates={seo.hreflang.alternates} browsePath="/books" class="mb-6" />
			{#if plan && planDay}
				<PlanDayStrip {plan} day={planDay} oncomplete={completeDay} run={planRun} class="mb-6" />
			{/if}
		</div>

		<!-- A title page before the first chapter (beauty review #57): the
		     book's name, its author and the publisher's mark under a printer's
		     rule, as a printed book opens. Not on a children's story (it opens
		     on its verse card) or a book of the Bible. Decorative: the H1 below
		     is still the page's heading, and the breadcrumb names the book. -->
		{#if chapter.order === 1 && !childrens && !owb}
			<div class="title-page" aria-hidden="true">
				<p class="title-page-title" dir="auto" lang={contentLang(language)}>{smartQuotes(chapter.book_title, language)}</p>
				<p class="title-page-author" dir="auto" lang={contentLang(language)}>{chapter.author_name}</p>
				<svg viewBox="0 0 96 12" width="72" height="9"><path d="M0 6h38M58 6h38" stroke="currentColor" stroke-width="1" /><path d="M48 1l5 5-5 5-5-5z" fill="currentColor" /></svg>
				<p class="title-page-imprint">Ochorus</p>
			</div>
		{/if}

		<p class="eyebrow chapter-kicker mb-1 text-muted">
			{#if chapter.part}<span lang={contentLang(language)}>{chapter.part.title}</span>{' · '}{/if}{#if kickerNumber !== null}{t('continue.chapter')} {kickerNumber}{' · '}{/if}{readingTime(chapter.word_count)}
			{#if listen.offered}
				· {listenTime(chapter.word_count, listen.rate)}
			{/if}
			{#if chapter.is_modern_edition}
				<span class="ms-1 text-accent">· {t('reader.modernEdition')}</span>
			{/if}
		</p>
		<h1 bind:this={titleEl} class="text-h1" class:mb-8={!hasBrief} class:mb-4={hasBrief} dir="auto" lang={contentLang(language)}>{smartQuotes(chapterName(chapter.order, chapter.title), language)}</h1>

		<!-- "Previously:" and "In this chapter" (`Chapter.previously`/`summary`):
		     a sentence or two each, set quietly under the title — muted, a start
		     rule, no box (nothing boxed before the first word). Plain text from
		     the fixture, so no {@html}. Absent for most books. -->
		{#if hasBrief}
			<div class="chapter-brief mb-8" dir="auto" lang={contentLang(language)}>
				{#if previously}
					<p class="brief-previously"><span class="brief-label">{t('reader.previously')}</span> {previously}</p>
				{/if}
				{#if chapter.summary}
					<p class="brief-label">{t('reader.inThisChapter')}</p>
					<p class="brief-summary">{chapter.summary}</p>
				{/if}
			</div>
		{/if}

		<!-- A printer's rule-and-lozenge between the chapter's head and its first word, so
		     the opening reads as a page of a book. Not on a children's story,
		     which opens on its verse card. -->
		{#if !childrens}
			<div class="chapter-ornament" aria-hidden="true">
				<svg viewBox="0 0 96 12" width="96" height="12"><path d="M0 6h38M58 6h38" stroke="currentColor" stroke-width="1" /><path d="M48 1l5 5-5 5-5-5z" fill="currentColor" /></svg>
			</div>
		{/if}

		<!-- A children's chapter offers the read-aloud up front, where a parent
		     looks first — on a phone the footer's Listen is easy to miss. -->
		{#if childrens && listen.offered && listen.status === 'idle'}
			<button class="btn btn-primary listen-story mb-8" onclick={() => reader.startListening(0)}>
				<Icon name="headphones" size={20} />
				<span>{t('reader.listenStory')}</span>
			</button>
		{/if}

		<!-- Side by side: a two-column grid — the labels, then this body (the
		     Original, left) and the Modern English column (right). Otherwise
		     display:contents, i.e. no box at all. -->
		<div class="par-wrap" class:par-grid={parallel}>
			{#if parallel}
				<p class="eyebrow par-label text-muted">{t('reader.original')}</p>
				<p class="eyebrow par-label text-muted">
					{t('reader.modernEdition')}<span class="par-hint">{t('reader.sideBySideMarks')}</span>
				</p>
			{/if}
			<!-- Body HTML is cleaned server-side to a safe tag subset on ingest. Quotes
			     are curled at render time, length-preserving (#lib/smartQuotes). -->
			<!-- eslint-disable-next-line svelte/no-at-html-tags -->
			<div class="reading" class:story={childrens} class:no-verse-numbers={!readerPrefs.verseNumbers} class:ink-in={inkIn} onanimationend={inkDried} bind:this={body} dir="auto" lang={contentLang(language)} data-order={chapter.order} data-chapter-body>{@html alignHeadingLevels(anchorParagraphs(assetHtml(markTitleEcho(markVerse(smartQuotesHtml(chapter.body_html, language)), chapter.title))))}</div>
			<!-- Parsed straight after the body — its previousElementSibling, so it
			     stays INSIDE .par-wrap, next to the body — so it can put a returning
			     reader at their paragraph before first paint (see #lib/earlyResume).
			     A script has no box, so it takes no cell of the side-by-side grid.
			     Runs from the prerendered HTML only: on hydration and client
			     navigation an @html script does not execute, and the effect's
			     restore takes over. -->
			<!-- eslint-disable-next-line svelte/no-at-html-tags -->
			{@html EARLY_RESUME_TAG}
			{#if parallel}
				<!-- Loaded on demand: only wide-screen readers who turn it on need it. -->
				{#await import('#lib/components/ParallelModern.svelte') then { default: ParallelModern }}
					<ParallelModern {slug} order={chapter.order} originalHtml={chapter.body_html} original={body} />
				{/await}
			{/if}
		</div>

		<!-- The chapter's ending. In page mode it starts on a fresh column, so the
		     last page of every chapter is where to go next (see .chapter-end). -->
		<div class="chapter-end" class:end-centered={endCentered} bind:this={chapterEndEl}>
			<!-- The text is over: the same gold rule-and-lozenge that opened it, its
			     lozenge the season's device through the church year. -->
			<div class="end-ornament" aria-hidden="true">
				<!-- The book's last chapter closes on the house mark instead, a
				     colophon (logo ideas #12): the book and quill, in the same gold. -->
				{#if chapter.next}<EndOrnament />{:else}<BrandGlyph size={44} />{/if}
			</div>
			<!-- The chapter's questions, first in the ending so a family reading
			     aloud meets them before anything else (questionsCopy picks the voice
			     and whether answers start folded). Plain text, so no {@html}. -->
			{#if chapterQuestions.length}
				<QandA
					items={chapterQuestions}
					title={questionsCopy.title}
					hint={questionsCopy.hint}
					headingClass="section-heading"
					openFirst={!questionsCopy.folded}
				/>
			{/if}
			<!-- A plan day's reflection: what the reader takes from today's reading,
			     written straight into their Notebook — filed in a collection named for
			     the plan, so a whole plan's reflections gather in one place. Loaded on
			     demand: it brings the journal store, which a plain chapter never needs. -->
			{#if plan && planDay && planRun?.nextHref}
				<!-- Not the day's last chapter: it goes on to the next, and the
				     reflection and "Mark day done" wait at the end of the run. -->
				<div class="plan-reflect mt-12 border-t border-border pt-6">
					<p class="text-small text-muted">
						{t('plans.chapterOfDay').replace('%n%', String(planRun.n)).replace('%m%', String(planRun.m))}
					</p>
					<a class="btn btn-primary mt-3" href={planRun.nextHref}>{t('reader.nextChapter')}</a>
				</div>
			{:else if plan && planDay}
				<section class="plan-reflect mt-12 border-t border-border pt-6" aria-labelledby="reflect-heading">
					<h2 id="reflect-heading" class="section-heading">{t('notebook.reflectHeading')}</h2>
					{#if QUESTION_PLANS.has(plan.slug)}
						<!-- The plan's own questions (journal.QUESTION_PLANS), asked every day. -->
						<ul class="plan-asks mb-4 text-body">
							{#each PLAN_QUESTIONS as q (q)}<li>{t(q)}</li>{/each}
						</ul>
					{/if}
					{#await import('#lib/components/notebook/ReflectBox.svelte') then { default: ReflectBox }}
						<ReflectBox
							prompt={QUESTION_PLANS.has(plan.slug) ? t('notebook.reflectAttention') : t(`notebook.reflectPrompt${reflectPrompt(planDay)}`)}
							title={`${t('plans.day')} ${planDay}: ${chapterName(chapter.order, chapter.title)}`}
							collection={plan.title}
							source={{
								kind: 'book',
								slug,
								order: chapter.order,
								p: 0,
								edition: language,
								title: `${chapter.book_title} · ${chapterName(chapter.order, chapter.title)}`,
								quote: ''
							}}
						/>
					{/await}
					<div class="mt-4">{@render markDayDone(plan.slug, planDay)}</div>
				</section>
			{/if}

			<!-- A chapter of the Bible itself: where the library's classics and
			     sermons quote it — the /scripture/ page of this very chapter, or the
			     book's overview where the chapter has none (and from the introduction
			     and conclusion). Where the chip row below sits, and as quiet: one line
			     under the text that a reader in flow scrolls past, heading the chip
			     row when there is one. Only when the server says the page was built;
			     the overview's message carries its own arrow; the chapter link's is an
			     <Arrow /> (arrows.test). -->
			{#if chapter.classics_page}
				{@const cp = chapter.classics_page}
				<div class="mt-10 flex flex-col items-start border-t border-border pt-4">
					<a
						href={cp.chapter ? scripturePageHref(cp.book, cp.chapter, null) : scriptureBookHref(cp.book)}
						class="classics-link-title"
					>
						{#if cp.chapter}
							{t('reader.scripturePage')} <Arrow />
						{:else}
							{t('scripture.bookOverview').replace('%book%', () => cp.book_title)}
						{/if}
					</a>
					{#if cp.citing_count}
						<p class="text-small text-muted">
							{t('scripture.treated').replace('%count%', String(cp.citing_count))}
						</p>
					{/if}
				</div>
			{/if}

			<!-- Scripture index: the passages this chapter treats. Placed here — after
			     the text, before the next-chapter nav — to match the sermon page, which
			     has carried the same row since citations were indexed. The reading comes
			     first and the apparatus sits under it, so a reader in flow scrolls past
			     it to the next chapter and never has to read around it.

			     This is also what makes the scripture graph reciprocal: those pages are
			     linked from /scripture and the sitemap, and now from the 904 English
			     chapters that actually cite something.

			     A chip links to its scripture page when one exists, and to a search for
			     the reference when the citation floor withheld one — never to a page
			     that was not built. English chapters only; `scripture_refs` is empty
			     elsewhere, because the citations behind it are English. -->
			{#if chapter.scripture_refs?.length}
				<!-- Under the classics line, one block with it: one rule, not two. -->
				<div
					class="flex flex-wrap items-center gap-2 {chapter.classics_page
						? 'mt-4'
						: 'mt-10 border-t border-border pt-6'}"
				>
					<span class="eyebrow text-muted">{t('reader.scripture')}</span>
					{#each chapter.scripture_refs as entry (entry.ref)}
						<a
							href={entry.page
								? scriptureLinkHref(entry.page)
								: localizeHref(`/search?q=${encodeURIComponent(entry.ref)}`)}
							class="tag"
						>
							{entry.ref}
						</a>
					{/each}
				</div>
			{/if}

			<!-- A chapter of the Bible itself: its verses the library's classics
			     quote most (scripture_graph.quoted_verses), each opening its verse
			     page, where the quoting passages are listed. The count is the one
			     that page publishes. Only verses whose page was built, so never a
			     404; unlocalized hrefs, as the classics line above — the scripture
			     pages are English. The Read-alongside rows' quiet list. -->
			{#if chapter.quoted_verses?.length}
				{@const countTpl = t('scripture.passagesCount')}
				<section class="mt-10 border-t border-border pt-6" aria-labelledby="quoted-verses-heading">
					<h2 id="quoted-verses-heading" class="eyebrow text-muted">{t('bible.mostQuoted')}</h2>
					<ul class="alongside mt-3" role="list">
						{#each chapter.quoted_verses as q (q.verse)}
							<li>
								<a
									class="alongside-link"
									href={scripturePageHref(q.page.book, q.page.chapter, q.page.verse)}
								>
									<span class="alongside-title">{q.reference}</span>
									<span class="text-small text-muted"
										>{countTpl.replace('%count%', String(q.count))}</span
									>
								</a>
							</li>
						{/each}
					</ul>
				</section>
			{/if}

			<!-- A chapter of a Bible book with a catena: what the Church has said
			     on its verses, a span at a time — the catena's own choice of two or
			     three commentators, and a way into the catena at that block. Keyed,
			     so the next chapter (the same page component) starts closed and
			     fetches its own excerpts. -->
			{#if chapter.catena}
				{#key `${slug}/${chapter.order}`}
					<CatenaPanel book={slug} order={chapter.order} catena={chapter.catena} />
				{/key}
			{/if}

			<!-- A chapter of the Bible itself: the classics written on it that treat
			     THIS chapter (library/bible_companions) — Calvin's "Romans 8",
			     Chrysostom's homily on it — each opening that chapter of the
			     classic; a book on this one passage opens at its start. Quiet rows
			     under the text, like the chips around them. -->
			{#if chapter.read_alongside?.length}
				<section class="mt-10 border-t border-border pt-6" aria-labelledby="read-alongside-heading">
					<h2 id="read-alongside-heading" class="eyebrow text-muted">{t('bible.readAlongside')}</h2>
					<ul class="alongside mt-3" role="list">
						{#each chapter.read_alongside as c (`${c.book}/${c.order}`)}
							<li>
								<a
									class="alongside-link"
									href={localizeHref(c.order ? bookChapterPath(c.book, c.order, false) : `/books/${c.book}`)}
								>
									<span class="alongside-title" dir="auto">{c.title || c.book_title}</span>
									<span class="text-small text-muted" dir="auto"
										>{c.title ? `${c.book_title} · ${c.author_name}` : c.author_name}</span
									>
								</a>
							</li>
						{/each}
					</ul>
				</section>
			{/if}

			<!-- A chapter of the Bible itself: the sermons preached on it, the
			     first few in verse order, and the rest of the book's on the
			     sermons shelf (its book facet). -->
			{#if chapter.chapter_sermons?.sermons.length}
				{@const shelf = chapter.chapter_sermons}
				<section class="mt-10 border-t border-border pt-6" aria-labelledby="chapter-sermons-heading">
					<h2 id="chapter-sermons-heading" class="eyebrow text-muted">{t('bible.sermonsOnChapter')}</h2>
					<div class="sermon-list mt-3">
						{#each shelf.sermons as sermon (sermon.slug)}
							<SermonCard {sermon} showAuthor />
						{/each}
					</div>
					<p class="mt-3">
						<a
							href={localizeHref(`/sermons?book=${encodeURIComponent(shelf.book)}`)}
							class="text-small font-semibold text-accent hover:underline"
							>{t('bible.sermonsBookLink').replace('%book%', () => shelf.book)} <Arrow /></a
						>
					</p>
				</section>
			{/if}

			<!-- A chapter of the Bible itself: other passages to read beside it,
			     from OpenBible.info's crowd-voted cross-references. After the
			     scripture row and as quiet — the same chips, an aid to study a reader
			     in flow scrolls straight past. Each opens that chapter of the
			     library's own Bible. CC BY: the credit sits with the list, always.
			     In every language with the Bible, labelled in that edition's own book
			     names (library/bible_crossrefs). -->
			{#if chapter.related_passages?.length}
				{@const [creditBefore, creditAfter] = t('reader.crossrefsCredit').split('%source%')}
				<section class="mt-10 border-t border-border pt-6" aria-label={t('reader.relatedPassages')}>
					<div class="flex flex-wrap items-center gap-2">
						<span class="eyebrow text-muted" aria-hidden="true">{t('reader.relatedPassages')}</span>
						{#each chapter.related_passages as passage (`${passage.book}/${passage.order}`)}
							<a href={localizeHref(bookChapterPath(passage.book, passage.order, false))} class="tag"
								>{passage.reference}</a
							>
						{/each}
					</div>
					<p class="mt-3 text-small text-muted">
						{creditBefore}<a
							href="https://www.openbible.info/labs/cross-references/"
							class="underline"
							rel="noopener"
							target="_blank">OpenBible.info</a
						>{creditAfter ?? ''}
					</p>
				</section>
			{/if}

			{#if tableQ}
				<aside class="table-q mt-10" aria-labelledby="table-q-label" data-nosnippet>
					<p id="table-q-label" class="eyebrow table-q-label">{t('reader.tableQuestion')}</p>
					<p class="table-q-text font-display mt-1.5" dir="auto">{tableQ}</p>
					<p class="mt-1.5 text-small text-muted">{t('reader.tableNote')}</p>
				</aside>
			{/if}

			<!-- The glossary words this chapter uses, as plain links to their pages.
			     The tap-to-define popover reaches the same pages, but only after a
			     tap, which a crawler never makes; this is the term pages' path in
			     from the text. English only, like the glossary. Same quiet chip row
			     as the passages above. -->
			{#if glossaryWords.length}
				<section class="mt-10 border-t border-border pt-6" aria-label={t('reader.glossaryWords')}>
					<div class="flex flex-wrap items-center gap-2">
						<span class="eyebrow text-muted" aria-hidden="true">{t('reader.glossaryWords')}</span>
						{#each glossaryWords as term (term)}
							<a href={glossaryLinkHref(term)} class="tag" lang="en">{titleCase(term)}</a>
						{/each}
					</div>
				</section>
			{/if}

			<!-- The end card (design #18): what was finished and where it leaves
			     the reader in the book (this section), then ONE way on (.end-nav
			     below). Two blocks, not one, only so page mode can keep each whole. -->
			<!-- data-nosnippet: every chapter's HTML carries this, and it is not what
			     a search result should quote. -->
			<section
				class="end-done mt-14 border-t border-border pt-8"
				aria-labelledby="end-done-heading"
				data-nosnippet
			>
				<span class="end-check" class:check-pop={celebrate} aria-hidden="true"
					><Icon name="check" size={26} /></span
				>
				<!-- "You finished Book I": the chapter's name inside the sentence, so
				     the heading says what happened, not the h1 again. -->
				<h2 id="end-done-heading" class="font-display mt-3 text-h2 text-balance" dir="auto">
					{finishedBefore}<span lang={contentLang(language)}>{chapterName(chapter.order, chapter.title)}</span
					>{finishedAfter}
				</h2>
				<!-- Nothing to count in a one-chapter work ("1 of 1 chapters"). -->
				{#if endProgress && endProgress.total > 1}
					{#if endProgress.pips}
						<div class="mt-4" aria-hidden="true">
							<GoalPips goal={endProgress.total} weekCount={endProgress.done} stretch tone="accent" />
						</div>
					{:else}
						<div class="mt-4"><ProgressBar percent={endProgress.percent} label={chapter.book_title} /></div>
					{/if}
					<p class="mt-2 text-small text-balance text-muted">
						{t('reader.endProgress')
							.replace('%done%', String(endProgress.done))
							.replace('%total%', String(endProgress.total))
							.replace('%p%', String(endProgress.percent))}
					</p>
				{/if}
				{#if endStreak > 0}
					<p class="mt-3 inline-flex items-center gap-1.5 text-small">
						<Icon name="flame" size={18} class="text-gold-ink" /><span
							><span class="font-semibold">{endStreak}</span> {t('settings.streakLabel')}</span
						>
					</p>
				{/if}
			</section>

			<!-- One block, so in page mode the way on never splits from its links.
			     ONE large button (design #18): the next chapter with its length, or
			     at a book's end the series' next volume — both solid, the read verb
			     (.btn-solid) — or, soft, the book's page. The previous chapter is
			     in "⋯" and the phone's bottom row, not here. -->
			<div class="end-nav">
				<nav class="end-links mx-auto mt-8 flex max-w-md flex-col items-stretch" aria-label={t('reader.chapterNav')}>
					{#if chapter.next}
						{@const nextWords = bookForProgress?.chapters.find((c) => c.order === chapter.next?.order)?.word_count}
						<a
							href={chapterHref(chapter.next.order)}
							class="end-next btn btn-primary btn-solid flex-col gap-0.5 text-center"
							class:celebrate
							aria-label={nextNamed}
						>
							<span class="end-next-title" dir="auto">{nextNamed}</span>
							<!-- The moment of highest intent: say how long it is, and let its
							     opening line do the inviting. Both are optional — the time needs
							     the book fetched, the line needs the prefetch to have landed — so
							     the line's height is reserved: the button must not grow under a
							     thumb that is already aiming at it. -->
							<span class="up-next-meta btn-sub block max-w-full truncate" dir="auto">
								{#if nextWords}{readingTime(nextWords)}{/if}{#if nextWords && nextPreview}{' · '}{/if}{#if nextPreview}<span class="italic">{nextPreview}…</span>{/if}
							</span>
						</a>
					{:else if nextInSeries}
						<!-- The end of a volume is where a series loses its reader: point at the
						     next one (in this language — the API skips a volume not translated
						     yet) instead of back at the contents of a book just finished. To its
						     page, not its first chapter: a devotional opens with an introduction
						     and a reader deciding to go on wants to see what they are starting. -->
						<a
							href={localizeHref(`/books/${nextInSeries.slug}`)}
							class="end-next btn btn-primary btn-solid flex-col gap-0.5 text-center"
							class:celebrate
							aria-label="{t('book.seriesNext')}: {nextInSeries.title}"
						>
							<span class="btn-sub">{t('book.seriesNext')}</span>
							<span class="end-next-title" dir="auto">{nextInSeries.title}</span>
						</a>
					{:else}
						<!-- The book's last chapter: back to its page (the finish below
						     offers the ways onward once the book is loaded). -->
						<a
							href={localizeHref(`/books/${slug}`)}
							class="end-next btn btn-primary flex-col gap-0.5 text-center"
							class:celebrate
						>
							<span class="end-next-title">{t('reader.backToContents')}</span>
							<span class="btn-sub block max-w-full truncate" dir="auto">{chapter.book_title}</span>
						</a>
					{/if}
				</nav>
				<!-- Under the button, as text: Contents whenever the button points
				     somewhere else (mid-book, and at the end of a volume that has a
				     next one), and Share always — the end of a chapter is when a
				     reader passes one on. -->
				<div class="end-aside mt-2 flex items-center justify-center gap-1">
					{#if previousBibleBook}
						<a
							href={localizeHref(`/books/${previousBibleBook.slug}`)}
							class="end-link"
							aria-label="{t('bible.previousBook')}: {previousBibleBook.title}"
							><Arrow back /><span dir="auto">{previousBibleBook.title}</span></a
						>
					{/if}
					{#if chapter.next || nextInSeries}
						<a href={localizeHref(`/books/${slug}`)} class="end-link"
							><Icon name="list" size={16} />{t('reader.contents')}</a
						>
					{/if}
					<ShareButton
						url={canonical}
						title="{chapterName(chapter.order, chapter.title)} — {chapter.book_title}"
						showLabel
					/>
				</div>
				{#snippet endAsk()}
					<ChapterEndAsk
						title={plan && planDay ? plan.title : chapter.book_title}
						chapterKey="book:{slug}:{chapter.order}"
						planSlug={plan && planDay && planDay < plan.day_count ? plan.slug : undefined}
					/>
				{/snippet}
				<!-- A plan day offers the plan's daily email: signed in, its switch
				     (PlanDayRemind); signed out, the usual card makes the offer. -->
				{#if plan && planDay}
					{#key `${plan.slug}:${planDay}`}
						<PlanDayRemind slug={plan.slug} day={planDay} dayCount={plan.day_count} otherwise={endAsk} />
					{/key}
				{:else}
					{@render endAsk()}
				{/if}
				<!-- Colophon: a crawlable link out to the book and its author from every
				     chapter — the site's largest page type, which otherwise linked only to
				     its own contents and the next chapter (a dead end for the author graph).
				     A middot, not a localized "by", so no message-catalogue key is needed. -->
				<p class="mt-8 text-center text-small text-muted">
					<a href={localizeHref(`/books/${slug}`)} class="hover:text-text">{chapter.book_title}</a>
					<span class="sep" aria-hidden="true"> · </span>
					<a href={localizeHref(authorPath(chapter.author_slug))} class="hover:text-text"
						>{chapter.author_name}</a
					>
				</p>
				<!-- The last chapter goes on to the author's other books: before this
				     it led only back to its own contents (BookFinished, the full end of
				     the book, renders client-side, after the reader reaches it). -->
				{#if !chapter.next && chapter.more_by_author?.length}
					<p class="mt-2 text-center text-small text-muted">
						{t('book.moreBy').replace('%name%', chapter.author_name)}:
						{#each chapter.more_by_author as other, i (other.slug)}{#if i}<span
									class="sep"
									aria-hidden="true"> · </span
								>{/if}<a
								href={localizeHref(`/books/${other.slug}`)}
								class="hover:text-text"
								lang={contentLang(language)}>{other.title}</a
							>{/each}
					</p>
				{/if}
			</div>

			<!-- The end of the book, once it is finished: the arrival, and the ways
			     onward (reflect, editions, the author, a plan, something like it).
			     After the nav, not before it, so appearing as the finish lands never
			     moves a button under the reader's thumb. Its sections are direct
			     children of .chapter-end, so page mode keeps each one whole. Loaded
			     on demand: most chapters are not a book's last. -->
			{#if !chapter.next && endMounted && bookForProgress}
				{#await import('#lib/components/BookFinished.svelte') then { default: BookFinished }}
					<BookFinished
						celebrate={bookJustFinished}
						book={bookForProgress}
						{language}
						shareUrl={absUrl(localizeHref(`/books/${slug}`))}
					/>
				{/await}
			{/if}
		</div>
	</div>
</article>

<!-- Kindle-style edge page-turn arrows (page mode only). The outer screen edge
     is already an invisible tap zone; these are the visible affordance for
     pointer users, and roll over to the adjacent chapter at a chapter's ends. -->
{#if paged}
	<button
		class="pageturn left"
		onclick={() => turnPage(contentRtl ? 1 : -1)}
		aria-label={contentRtl ? nextTurnLabel : prevTurnLabel}
		title={contentRtl ? nextTurnLabel : prevTurnLabel}
	>
		<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6" /></svg>
	</button>
	<button
		class="pageturn right"
		onclick={() => turnPage(contentRtl ? -1 : 1)}
		aria-label={contentRtl ? prevTurnLabel : nextTurnLabel}
		title={contentRtl ? prevTurnLabel : nextTurnLabel}
	>
		<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6" /></svg>
	</button>
{/if}

<!-- Focus mode has no bar: the line sits at the top of the viewport. -->
{#if readerUi.focus && !showPeek}
	{@render hairline(true)}
{/if}

<!-- Focus mode: announce the page as it turns (only there, where the reader
     has no bar to look at). The text re-renders only when currentPage does,
     so a screen reader hears "Page 4 / 9", not every pixel. -->
{#if readerUi.focus}
	<div class="sr-only" role="status" aria-live="polite">
		{t('progress.page')} {currentPage} / {pageCount}
	</div>
{/if}

<!-- Offered after a deep-link jump (bookmark, search hit, note): the spot the
     reader left, which the jump would otherwise have thrown away. -->
{#if returnTo}
	<button class="return-pill" onclick={goBackToPrior}>
		<Icon name="chevron-left" size={14} />
		{t('reader.returnPrior')}
	</button>
{:else if syncOffer}
	<!-- The account is further along than this device (another device read on).
	     Same slot as the return pill; the two never coincide — a deliberate jump
	     skips the sync ask — but the pill wins if they somehow did. -->
	{@render offerPill(
		t('reader.syncedAhead'),
		syncOffer.order !== chapter.order
			? `${t('book.continueCh')} ${syncOffer.order}`
			: t('reader.continueThere'),
		takeSyncOffer,
		dismissSyncOffer
	)}
{:else if resumed}
	<!-- A plain open that landed mid-chapter. The same slot, lowest priority:
	     a jump's way back or another device's position says more. -->
	{@render offerPill(t('reader.resumedHere'), t('reader.startFromTop'), startFromTop, dismissResumed)}
{/if}

<!-- A status line with one action and a dismiss — the sync offer and the
     resume note share it. -->
{#snippet offerPill(message: string, cta: string, onCta: () => void, onDismiss: () => void)}
	<div class="return-pill sync-pill" role="status">
		<span>{message}</span>
		<button class="sync-cta" onclick={onCta}>{cta}</button>
		<button class="sync-dismiss" onclick={onDismiss} aria-label={t('pwa.dismiss')}>
			<Icon name="close" size={14} />
		</button>
	</div>
{/snippet}

<!-- The phone's bottom bar: the Previous · Listen · + · Aa · Next row, fixed,
     hidden in focus/Listen modes. Phones only since design #18 moved the
     chapter's progress to the hairline at the top. It slides away with the
     top bar (hideChrome) so it never sits over the text being read (design
     #30) — a transform only: it stays in the accessibility tree, and a focus
     landing in it (Tab, a screen reader) brings both bars back. -->
{#if !readerUi.focus && listen.status === 'idle'}
	<div bind:this={footEl} class="progress-foot" class:folded={hideChrome} onfocusin={unfold}>
		<!-- Scroll mode: the footer is a translucent bar the text scrolls under, so
		     a line landing at its hard top edge is sliced into unreadable letter-tops.
		     This scrim fades the last line into the bar instead of chopping it. Page
		     mode clips at the column edge by design, so it is excluded. -->
		{#if !paged}
			<div class="foot-fade" aria-hidden="true"></div>
		{/if}
		<!-- Phone action row, in thumb reach. -->
		<div class="foot-actions">
			{#if chapter.prev}
				<a
					href={chapterHref(chapter.prev.order)}
					class="foot-btn"
					aria-label={t('reader.prevChapter')}
					><Icon name="chevron-left" size={22} /><span>{t('reader.previous')}</span></a
				>
			{:else}
				<span class="foot-btn" aria-hidden="true"></span>
			{/if}
			{#if listen.offered}
				<button
					class="foot-btn"
					onclick={() => reader.startListening()}
					title="{t('reader.listen')} · {listenTime(chapter.word_count, listen.rate)}"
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
			{#if chapter.next}
				<a
					href={chapterHref(chapter.next.order)}
					class="foot-btn foot-next"
					aria-label={t('reader.nextChapter')}
					><Icon name="chevron-right" size={22} /><span>{t('reader.next')}</span></a
				>
			{:else}
				<span class="foot-btn" aria-hidden="true"></span>
			{/if}
		</div>
	</div>
{/if}

<!-- The phone text-settings sheet. Out here, not in the top bar: its opener is
     the footer's Aa, and the top bar unmounts in focus mode. -->
{#if isPhone}
	<ReaderControls sheet layout margins {...rcProps} />
{/if}

<ReaderOverlays {reader} container={body} {language} />

<TocDrawer {slug} currentOrder={chapter.order} {edition} {sections} bind:open={tocOpen} />

<SearchDrawer {slug} bind:open={searchOpen} />

<NotesDrawer {slug} {edition} bind:open={notesOpen} />

<style>
	/* "A question for the table": a quiet card in the series' gold, under the
	   story and above the chapter's end. */
	.table-q {
		padding: 1rem 1.25rem;
		border-inline-start: 3px solid var(--color-gold);
		border-radius: var(--radius-sm);
		background: var(--color-surface);
	}
	.table-q-label {
		color: var(--color-gold);
	}
	.table-q-text {
		font-size: var(--fs-h3);
		line-height: 1.4;
	}
	/* "Previously:" / "In this chapter" under the title: the reader's own size
	   (so Aa scales it with the text), a step down from it, muted, behind a
	   hairline start rule. */
	.chapter-brief {
		padding-inline-start: 0.9rem;
		border-inline-start: 2px solid var(--border-strong);
		font-size: calc(0.95rem * var(--reading-scale, 1));
		line-height: 1.55;
		color: var(--muted);
	}
	.brief-label {
		font-size: var(--fs-eyebrow);
		font-weight: 600;
		letter-spacing: 0.06em;
		text-transform: uppercase;
	}
	.brief-previously + .brief-label {
		margin-top: 0.6rem;
	}
	.brief-summary {
		margin-top: 0.15rem;
		font-family: var(--font-display);
		font-style: italic;
	}
	/* The ornament under the chapter's head (above). Gold, the ornament colour
	   the drop cap's gilt uses, centred on the measure. */
	/* The title page: centred, the book's name in the display face a step
	   above the chapter title, the author in small caps, the ornament metal,
	   and the imprint tracked small, with a hairline beneath to close it. */
	.title-page {
		margin-block: 0.5rem 3rem;
		padding-block-end: 2.5rem;
		border-block-end: 1px solid var(--border);
		text-align: center;
		color: var(--ornament);
	}
	.title-page svg {
		margin: 1.25rem auto;
	}
	.title-page-title {
		font-family: var(--font-display);
		font-size: var(--fs-display);
		font-weight: 500;
		line-height: 1.15;
		text-wrap: balance;
		color: var(--text);
	}
	.title-page-author {
		margin-top: 0.75rem;
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-variant-caps: small-caps;
		letter-spacing: 0.04em;
		color: var(--muted);
	}
	.title-page-imprint {
		font-size: var(--fs-eyebrow);
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.2em;
		color: var(--muted);
	}
	.chapter-ornament {
		margin: -1rem 0 1.5rem;
		text-align: center;
		color: var(--ornament);
		line-height: 0;
	}
	.chapter-ornament svg {
		margin-inline: auto;
	}

	/* ── A children's edition: the story look ─────────────────────────────────
	   Its chapters share one shape (the fixtures' young-reader editions): an
	   opening verse in a <blockquote>, the story, and a closing prayer as the
	   last paragraph, all in italics. So the verse stands as a card at the top,
	   and the prayer as a soft card at the end — "now we pray" — while the
	   house drop cap opens the story itself. Server HTML, hence :global. */
	.reading.story > :global(blockquote:first-child) {
		margin: 0 0 1.6em;
		padding: 0.9em 1.1em;
		border-inline-start: 4px solid var(--accent);
		border-radius: var(--radius-card);
		background: var(--surface-2);
		color: var(--text);
		font-style: normal;
		font-size: 1.05em;
	}
	.reading.story > :global(p:last-child:has(> em:only-child)) {
		margin-top: 1.6em;
		padding: 0.9em 1.1em;
		border: 1px solid var(--accent-soft-border);
		border-radius: var(--radius-card);
		background: var(--accent-soft);
	}
	/* The large "Listen to this story" button under the title. */
	.listen-story {
		min-height: 3rem;
	}
	/* Bigger next / previous for small hands at the end of a chapter. */
	.young-edition :global(.end-links .btn) {
		min-height: 3.5rem;
	}
	/* --- Page-turn mode --------------------------------------------------------
	   The pager is transparent (display:contents) in scroll mode; in page mode
	   the <article> becomes a fixed, measure-capped viewport and the pager its
	   CSS-column content, turned a page at a time via translateX. Each page is
	   one full-width column; the gap between columns is twice the side gutter so
	   the next column parks fully off-screen (no sliver in the gutter). */
	.pager {
		display: contents;
	}
	article.paged {
		position: fixed;
		/* --pgtop is the chrome's measured height; the nav sits above that again
		   (see the bar's comment). Both are viewport-relative because this is
		   `fixed`, so they add. */
		top: calc(var(--appnav-h, 0px) + var(--pgtop, 3.4rem));
		bottom: var(--pgbot, 3.1rem);
		inset-inline: 0;
		z-index: 5;
		margin-inline: auto;
		padding: 0 !important;
		/* clip, not hidden: a hidden box is still a scroll container, and the
		   browser scrolled it to reveal a focused link on another page — shifting
		   the columns under the translate. */
		overflow: hidden;
		overflow: clip;
		background: var(--bg);
	}
	article.paged.focus {
		top: 0;
		bottom: 0;
	}
	/* Sits below the columns (z 5) and the edge arrows (z 6), above the page, so
	   the whole reading surface is one uniform shade. */
	/* Page mode only: `sticky` already sits at the top of the flow. */
	.reader-chrome.fixed {
		top: var(--appnav-h, 0px);
	}
	/* A peek in focus mode floats at the very top over the reading surface,
	   regardless of where the (possibly hidden) global nav sits, and slides in. */
	.reader-chrome.peeking {
		top: 0;
		z-index: var(--z-chrome);
		animation: chrome-peek var(--duration-base) ease;
	}
	@keyframes chrome-peek {
		from {
			transform: translateY(-100%);
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.reader-chrome.peeking {
			animation: none;
		}
	}
	/* Auto-hide on scroll-down (scroll mode). The sticky bar slides up off-screen
	   and back; only a transform, so nothing reflows and the prose stays put. The
	   bottom progress bar and the top hairline are left pinned. (The global
	   reduced-motion block near the top of app.css snaps the transition.) */
	.reader-chrome {
		transition: transform var(--duration-base) ease;
	}
	.reader-chrome.autohidden {
		transform: translateY(-100%);
	}
	/* Tabbing into the hidden bar brings it back: its buttons stay reachable
	   from the keyboard, and focus is never on a control the reader can't see.
	   :focus-visible, not :focus-within — a button clicked with the mouse keeps
	   focus, and the bar must still fold away as the reader scrolls on. */
	.reader-chrome.autohidden:has(:focus-visible) {
		transform: none;
	}
	/* The line hangs from the bar's padding edge, so folded away it sat half
	   above the viewport (the bar's 1px border is below it): on a phone, where
	   it is the only chrome left while reading (design #30), drop it by that
	   border so the whole 2px shows at the top of the screen. */
	@media (max-width: 639.98px) {
		.reader-chrome .hairline {
			transition: top var(--duration-base) ease;
		}
		.reader-chrome.autohidden:not(:has(:focus-visible)) .hairline {
			top: calc(100% + 1px);
		}
	}
	/* Touch: give the chrome's icon buttons a full-height tap target (≥44px on
	   the axis that fits — nine controls can't also be 44px WIDE on a 360px
	   phone without moving some off the bar, a larger redesign left for later). */
	@media (pointer: coarse) {
		.reader-chrome :global(.btn-icon) {
			min-height: 44px;
		}
	}
	.paged-backdrop {
		position: fixed;
		inset: 0;
		z-index: 4;
		background: var(--bg);
	}
	/* Hide what sits outside the pager — today only the breadcrumb — in page
	   mode: only the pager's content is paginated. Screen only: on paper the
	   title and breadcrumb are the first thing you want, not the first thing to
	   blank.

	   :global because the breadcrumb is a child component, and a scoped
	   `:not(.pager)` only matches elements carrying THIS component's class. It
	   never hid the breadcrumb, which then pushed the full-height pager down by
	   its own height and ate the line of slack reserved at the foot of every
	   page (see the padding note below). */
	@media screen {
		article.paged > :global(:not(.pager)) {
			display: none;
		}
	}
	/* The chapter's ending opens a fresh column, so in a single-column layout
	   it is a page of its own and in a two-column spread it takes the facing
	   column when there is one. Each block keeps whole: a Next-chapter button
	   split across a page turn is two half-buttons. */
	.paged .chapter-end {
		break-before: column;
	}
	/* An ending that opens a spread of its own would sit on the first page with
	   the facing one blank: half a column along, it is centred across both. A
	   transform, so nothing re-flows and the page count stands. Screen only:
	   paper has no spread to centre on. */
	@media screen {
		.paged .chapter-end.end-centered {
			transform: translateX(calc(var(--page-dir, 1) * var(--page-w) / 4));
		}
	}
	.paged .chapter-end > :global(*) {
		break-inside: avoid;
	}
	/* Scroll mode spaces these blocks to set the ending apart from the prose
	   above it; a page of its own needs no such gap, and at that spacing the
	   last two lines (contents link, colophon) spilled onto a page of their
	   own. The first block needs no rule either — it opens the page. */
	.paged .chapter-end > :global(* + *) {
		margin-top: 1.5rem;
	}
	.paged .end-nav > :first-child {
		margin-top: 0;
	}
	.paged .chapter-end > :global(:first-child) {
		margin-top: 0;
		border-top: 0;
		padding-top: 0;
	}
	.paged .pager {
		--pgpad: 1.25rem;
		--cols: 1;
		display: block;
		height: 100%;
		max-width: none;
		box-sizing: border-box;
		/* The bottom padding is a full line of slack, not a cosmetic gap. With
		   `column-fill: auto` the browser starts the last line of a column if its
		   TOP fits, then lets its bottom spill past the content box — and
		   `article.paged`'s `overflow: hidden` sliced that spill into unreadable
		   letter-tops at the foot of every page. Reserving one prose line-height
		   below the fill area keeps that spilled line whole (it lands in the padding,
		   which the clip does not reach) or reflows it to the next page. The value is
		   the reading line-height itself — `1.18rem` base size (see app.css `.reading`)
		   × the reader's Size (`--reading-scale`) × Spacing (`--reading-leading`) —
		   so the slack tracks the text at every setting, plus a small margin. */
		padding: 0.85rem var(--pgpad)
			calc(1.18rem * var(--reading-scale, 1) * var(--reading-leading, 1.85) + 0.4rem);
		/* Each page window (width --page-w) holds --cols columns. With the gap set
		   to twice the side padding, the columns land flush inside the page and the
		   inter-page gutter parks the next column fully off-screen (no sliver). This
		   one formula yields a single column when --cols is 1 and a Kindle-style
		   two-column spread when it's 2. */
		column-width: calc(var(--page-w) / var(--cols) - 2 * var(--pgpad));
		column-gap: calc(2 * var(--pgpad));
		/* The spread's spine: a faint hairline down the middle of a two-column
		   page, as between the leaves of an open book. With one column the rule
		   falls in the gutter between page windows, which is never on screen. */
		column-rule: 1px solid color-mix(in srgb, var(--border) 70%, transparent);
		column-fill: auto;
		/* --page-dir is 1 (LTR) or -1 (RTL): RTL pages advance rightwards. --drag is
		   the live touch offset (physical px, added straight so it follows the
		   finger in either direction); it's 0 except mid-swipe. */
		transform: translateX(
			calc(var(--page-dir, 1) * -1 * var(--page-idx) * var(--page-w) + var(--drag, 0px))
		);
		/* A softer glide than a flat `ease`: a longer ease-out curve so the page
		   arrives gently instead of snapping, closer to an e-reader's turn. The
		   faint opacity fade on each turn is played imperatively (see playTurnFade)
		   so it fires only on a discrete turn, never while scrubbing. */
		transition: transform 300ms cubic-bezier(0.22, 0.61, 0.36, 1);
	}
	/* While the finger is down the page tracks it 1:1 — no easing to lag behind. */
	.paged .pager.dragging {
		transition: none;
	}
	/* A touch more breathing room around a two-column spread. */
	.paged.twocol .pager {
		--pgpad: 2rem;
	}
	@media (prefers-reduced-motion: reduce) {
		.paged .pager {
			transition: none;
		}
	}

	/* Paged mode is a fixed, column-swept viewport with the page offset applied
	   as a translate on .pager — so printing it produced whichever single
	   screenful was showing, shifted off the sheet by however many pages the
	   reader had turned. Unwind the whole mechanism back to normal flow. */
	@media print {
		article.paged {
			position: static !important;
			inset: auto !important;
			overflow: visible !important;
			background: none !important;
			z-index: auto !important;
		}
		.paged .pager {
			display: block !important;
			height: auto !important;
			padding: 0 !important;
			column-width: auto !important;
			column-gap: normal !important;
			columns: auto !important;
			transform: none !important;
			transition: none !important;
		}
	}

	/* Large, unobtrusive edge page-turn buttons — the visible twin of the outer
	   tap zones, vertically centred like a Kindle spread. */
	.pageturn {
		position: fixed;
		top: 50%;
		transform: translateY(-50%);
		z-index: 6;
		display: grid;
		place-items: center;
		width: 3rem;
		height: 3rem;
		border-radius: var(--radius-pill);
		border: 1px solid var(--border);
		color: var(--muted);
		background: color-mix(in srgb, var(--bg) 70%, transparent);
		backdrop-filter: blur(4px);
		opacity: 0.55;
		transition:
			opacity 0.15s ease,
			color 0.15s ease,
			border-color 0.15s ease;
	}
	.pageturn:hover {
		opacity: 1;
		color: var(--text);
		border-color: var(--accent);
	}
	/* Park each arrow just outside the (centred) reading column. The offset keys
	   off the REAL column width (--reader-col-w, measured and published from the
	   reader's chosen measure) rather than a fixed guess, so a wide measure no
	   longer runs the text under the arrow; max() keeps it on-screen, and the cap
	   below reserves the lane it sits in. Touch screens hide the arrows (below). */
	/* Physical on purpose: these two are a mirrored PAIR of screen-edge arrows,
	   and which one means "next" already flips on `contentRtl` in the markup.
	   Making the positions logical would move both to the same edge. */
	.pageturn.left {
		left: max(0.5rem, calc((100vw - var(--reader-col-w, 88rem)) / 2 - 3.5rem)); /* rtl-ok: mirrored pair, direction handled in markup */
	}
	.pageturn.right {
		right: max(0.5rem, calc((100vw - var(--reader-col-w, 88rem)) / 2 - 3.5rem)); /* rtl-ok: mirrored pair, direction handled in markup */
	}
	/* On pointer devices (where the arrows show) hold a margin lane open on each
	   side, so however wide the reader's measure, the column stops short of the
	   arrows — the Kindle look, with clear margins and the arrows off the text.
	   --article-max lives on the <article>, where its `var(--reading-measure)`
	   resolves; the cap only ever narrows it, never widens a measure the reader
	   picked. `article.paged` outweighs the base `.reading-article` max-width by
	   specificity, so no !important is needed. */
	@media (not (pointer: coarse)) {
		article.paged {
			max-width: min(var(--article-max), calc(100vw - 9rem));
		}
	}
	/* On touch screens the tap zones suffice; keep the edges clean. */
	@media (pointer: coarse) {
		.pageturn {
			display: none;
		}
	}

	/* The chapter's ending (see .end-nav). */
	.end-done {
		text-align: center;
	}
	.end-check {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 3.25rem;
		height: 3.25rem;
		border: 2px solid var(--gold);
		border-radius: 50%;
		color: var(--gold);
	}
	/* The check's own pop when the chapter is finished (the Next button has its
	   .celebrate pulse). Only set outside prefers-reduced-motion. */
	.check-pop {
		animation: check-pop 0.6s ease;
	}
	@keyframes check-pop {
		40% {
			transform: scale(1.15);
		}
	}
	/* The Next button (.end-next / .end-next-title) lives in app.css: the
	   sermon page's pair wears it too (page-design D10). Here it is the end
	   card's one large button, so it gets a little more height. */
	.end-links .end-next {
		min-height: 4.5rem;
		align-items: center;
	}
	/* Under it, Contents and Share as text links: the button is the one action. */
	.end-link,
	.end-aside :global(.share-wrap > .btn) {
		display: inline-flex;
		align-items: center;
		gap: 0.375rem;
		min-height: 2.75rem;
		padding-inline: 0.5rem;
		border-color: transparent;
		background: transparent;
		color: var(--accent);
		font-size: var(--fs-small);
		font-weight: 600;
	}
	.end-link:hover,
	.end-aside :global(.share-wrap > .btn:hover) {
		text-decoration: underline;
	}
	/* A Bible chapter's "what the classics say" line: one
	   quiet link, the chip row's weight — apparatus, not a call to action. */
	.classics-link-title {
		display: inline-flex;
		align-items: center;
		gap: 0.25rem;
		min-height: 2.75rem;
		font-family: var(--font-display);
		font-weight: 600;
		color: var(--accent);
	}
	.classics-link-title:hover {
		text-decoration: underline;
	}

	/* Finishing a chapter: one gentle pulse of the onward button so the arrival
	   registers. Set only when the chapter is completed (and never under
	   prefers-reduced-motion — the flag isn't set there). */
	.celebrate {
		animation: chapter-done 1.1s ease;
	}
	@keyframes chapter-done {
		30% {
			transform: scale(1.035);
			border-color: var(--accent);
		}
	}

	/* Room for the fixed progress bar (and the home-indicator strip beneath it),
	   so the chapter's last line and its "Next chapter" CTA are not underneath
	   the scrubber. */
	.reading-article {
		/* The article's width comes from --article-max (set inline: the reader's
		   measure, or the two-column spread). Owning it in CSS rather than an inline
		   max-width lets the pointer-device cap below win by specificity — no
		   !important. In scroll mode --article-max resolves to the plain measure.
		   The fallback keeps the column bounded if --article-max is ever absent
		   rather than letting it render full-bleed. */
		max-width: var(--article-max, var(--reading-measure));
		/* Side gutters come from the reader's Margins pref (readerPrefs emits
		   --reading-margin on this element); page mode zeroes padding and keeps
		   its own --pgpad, so this is scroll mode only. */
		padding-inline: var(--reading-margin, 1.25rem);
		/* Clear the fixed progress footer by its measured height (--foot-h, set
		   from a ResizeObserver) — it changes with the touch scrubber, the phone
		   action row. In Listen mode there is no footer, so clear the ListenBar
		   (--listenbar-h); the last fallback is the desktop footer before the
		   first measurement. */
		padding-bottom: calc(
			var(--foot-h, var(--listenbar-h, calc(3.1rem + env(safe-area-inset-bottom)))) + 1.4rem
		);
	}
	/* Side by side (#lib/parallelReading): the labels on row 1, the Original
	   (this page's body) and the Modern English column on row 2. Without the
	   mode the wrapper has no box, so the body sits where it always did. */
	.par-wrap {
		display: contents;
	}
	.par-wrap.par-grid {
		display: grid;
		/* ParallelModern holds the reader's place by hand when it levels rows. */
		overflow-anchor: none;
		grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
		column-gap: 1.5rem;
	}
	.par-label {
		margin-bottom: 1.25rem;
	}
	/* The Modern label sits over its column's text, past the column rule. */
	.par-label + .par-label {
		padding-inline-start: 1.5rem;
	}
	.par-hint {
		display: block;
		margin-top: 0.2rem;
		font-size: var(--fs-micro);
		font-weight: 400;
		letter-spacing: normal;
		text-transform: none;
	}
	/* Scroll mode only: give the chapter title cluster room to breathe under the
	   breadcrumb, so it reads as the start of the chapter rather than a fourth
	   header line. Page mode zeroes the article padding and paginates from the
	   top, so the kicker stays flush there. */
	article:not(.paged) .chapter-kicker {
		margin-top: 2.5rem;
	}
	/* Phones hide the breadcrumb (the top bar's title block names the book and
	   chapter), so there is nothing above the kicker to clear. */
	@media (max-width: 639.98px) {
		article:not(.paged) .chapter-kicker {
			margin-top: 0;
		}
	}
	.progress-foot {
		position: fixed;
		inset-inline: 0;
		bottom: 0;
		z-index: var(--z-popover);
		/* The extra bottom padding clears the iPhone home-indicator strip, which
		   this bar sat inside. env() is 0 everywhere it doesn't apply. */
		padding: 0.25rem 1rem calc(0.4rem + env(safe-area-inset-bottom));
		text-align: center;
		font-size: var(--fs-micro);
		color: var(--muted);
		background: color-mix(in srgb, var(--bg) 82%, transparent);
		backdrop-filter: blur(6px);
	}
	/* Phones: opaque instead of blurred — a backdrop blur repaints under a fixed
	   bar on every scroll frame, the costliest paint while reading — and without
	   the blur even 3% see-through left the lines behind the buttons as ghosts. */
	@media (max-width: 639.98px) {
		.progress-foot {
			background: var(--bg);
			backdrop-filter: none;
		}
	}
	/* A short fade above the bar so a line of body text scrolling under it
	   dissolves into the page instead of being sliced at the bar's hard top edge.
	   Anchored to the footer's top (bottom: 100%), so it tracks the bar's measured
	   height. Scroll mode only (rendered under {#if !paged}). */
	.foot-fade {
		position: absolute;
		inset-inline: 0;
		bottom: 100%;
		height: 2.25rem;
		background: linear-gradient(to top, var(--bg), transparent);
		pointer-events: none;
	}
	/* Phones only: from `sm` the bar held nothing but the progress, which is
	   the hairline now. */
	@media (min-width: 640px) {
		.progress-foot {
			display: none;
		}
	}
	/* Folded, it slides down off the screen — the counterpart of the top bar's
	   translateY(-100%), on the same transition (snapped by app.css's
	   reduced-motion block). The fade above it would otherwise be left lying
	   over the last lines, so it goes with it. Tabbing in brings it back
	   (`unfold`). */
	@media (max-width: 639.98px) {
		.progress-foot {
			transition: transform var(--duration-base) ease;
		}
		.progress-foot.folded {
			transform: translateY(100%);
		}
		.progress-foot.folded .foot-fade {
			opacity: 0;
		}
	}

	/* --- The progress hairline (see the markup) -------------------------------
	   Inside the bar it hangs from the bar's bottom edge; in focus mode
	   (.top) it is pinned to the viewport. The 2px fill is the shared
	   .read-progress, held inside the strip instead of pinned on its own. */
	.hairline {
		position: absolute;
		top: 100%;
		inset-inline: 0;
		height: 2px;
	}
	.hairline.top {
		position: fixed;
		top: var(--appnav-h, 0px);
		z-index: var(--z-chrome);
	}
	.hairline .read-progress {
		position: absolute;
		top: 0;
		transition:
			transform var(--duration-fast) linear,
			height var(--duration-fast) ease;
	}
	/* The seek strip: transparent, a little taller than the line so a mouse can
	   find it — reaching only 6px below it, so the text keeps its clicks. On
	   touch it is on in page mode only, a little taller, over the pager's top
	   padding (see the markup). Its own focus ring would be a box round the
	   whole width; the line thickens and the tip shows instead. */
	.hairline-seek {
		position: absolute;
		inset-inline: 0;
		top: -4px;
		width: 100%;
		height: 10px;
		margin: 0;
		opacity: 0;
		cursor: pointer;
	}
	@media (pointer: coarse) {
		.hairline-seek {
			pointer-events: none;
		}
		.hairline.paged .hairline-seek {
			height: 16px;
			pointer-events: auto;
		}
	}
	/* Hovered, focused or dragged, the line shows its whole length (a faint track) and
	   thickens, and the time left appears beneath it. */
	.hairline:has(.hairline-seek:hover, .hairline-seek:focus-visible, .hairline-seek:active) {
		background: var(--border-strong);
	}
	.hairline:has(.hairline-seek:hover, .hairline-seek:focus-visible, .hairline-seek:active) .read-progress {
		height: 4px;
	}
	/* Under the fill's end, kept on screen: at 0 its start sits at the line's
	   start, at 1 its end at the line's end. --tip-dir flips the shift in RTL,
	   where inset-inline-start measures from the right. */
	.hairline-tip {
		--tip-dir: -1;
		position: absolute;
		top: 0.6rem;
		inset-inline-start: calc(var(--f, 0) * 100%);
		transform: translateX(calc(var(--tip-dir) * var(--f, 0) * 100%));
		padding: 0.2rem 0.55rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-pill);
		background: var(--surface);
		color: var(--muted);
		font-size: var(--fs-micro);
		white-space: nowrap;
		/* Never wider than the screen: even invisible (opacity 0), a nowrap tip
		   wider than a phone ("Página 1 / 17 · 8 min restantes en el capítulo ·
		   2 h 52 min…") widened the page and the reader scrolled sideways. */
		max-width: calc(100vw - 1rem);
		overflow: hidden;
		text-overflow: ellipsis;
		box-shadow: var(--shadow-popover);
		pointer-events: none;
		opacity: 0;
		transition: opacity var(--duration-fast) ease;
	}
	:global([dir='rtl']) .hairline-tip {
		--tip-dir: 1;
	}
	.hairline:has(.hairline-seek:hover, .hairline-seek:focus-visible, .hairline-seek:active) .hairline-tip {
		opacity: 1;
	}
	@media print {
		.hairline {
			display: none;
		}
	}

	/* --- Top-bar chrome -------------------------------------------------------- */
	/* The "⋯" group's .more-group / .more-item live in app.css, shared with the
	   sermon reader. */
	/* Previous · Listen · Aa · Next. Phones only — via the media query, not a
	   `sm:hidden` utility, which a scoped `display` here would out-rank. */
	.foot-actions {
		display: none;
		margin-top: 0.15rem;
	}
	@media (max-width: 639.98px) {
		.foot-actions {
			display: flex;
		}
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
	/* The ornament that closes the text (top of .chapter-end): gold, centred. */
	.end-ornament {
		margin: 2.5rem 0 0.5rem;
		color: var(--ornament);
		line-height: 0;
	}
	.end-ornament :global(svg) {
		margin-inline: auto;
	}
	.foot-aa {
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		line-height: 1;
	}
	/* Reserve the "Next" card's meta line before its content arrives. */
	.up-next-meta {
		min-height: 1.4em;
	}

	/* "Back to where you were" — a small pill parked above the progress footer,
	   centred, that a deep-link jump leaves behind for a few seconds. */
	.return-pill {
		position: fixed;
		inset-inline: 0;
		bottom: calc(var(--foot-h, calc(3.1rem + env(safe-area-inset-bottom))) + 0.5rem);
		z-index: calc(var(--z-popover) + 1);
		margin-inline: auto;
		width: max-content;
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		padding-block: 0.45rem;
		padding-inline: 0.7rem 0.9rem; /* tighter on the icon side, whichever side that is */
		border-radius: var(--radius-pill);
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--surface) 92%, transparent);
		color: var(--text);
		font-size: var(--fs-small);
		box-shadow: var(--shadow-popover);
		backdrop-filter: blur(6px);
		animation: return-in var(--duration-base) ease;
	}
	.return-pill:not(.sync-pill):hover {
		border-color: var(--accent);
	}
	/* The synced-position offer wears the pill's chrome with two actions inside. */
	.sync-pill {
		gap: 0.6rem;
		padding-inline: 0.9rem 0.4rem;
		max-width: calc(100vw - 2rem);
	}
	.sync-cta {
		white-space: nowrap;
		border-radius: var(--radius-pill);
		background: var(--accent);
		color: var(--accent-contrast);
		padding: 0.25rem 0.75rem;
		font-weight: 600;
		font-size: var(--fs-small);
	}
	.sync-cta:hover {
		filter: brightness(1.05);
	}
	.sync-dismiss {
		display: inline-flex;
		padding: 0.55rem; /* ~32px beside the CTA: a thumb target, not a mouse one */
		border-radius: var(--radius-pill);
		color: var(--muted);
	}
	.sync-dismiss:hover {
		color: var(--text);
		background: var(--surface-2);
	}
	/* "Back" points the other way in Arabic. */
	:global([dir='rtl']) .return-pill :global(svg) {
		transform: scaleX(-1);
	}
	@keyframes return-in {
		from {
			opacity: 0;
			transform: translateY(6px);
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.return-pill {
			animation: none;
		}
	}

	/* Text-range marks (<mark> spans) are styled globally in app.css. */
	/* Paragraph currently being read aloud in Listen mode. */
	:global(.reading > .tts-current) {
		background: color-mix(in srgb, var(--accent) 10%, transparent);
		border-radius: 4px;
		box-shadow: 0 0 0 6px color-mix(in srgb, var(--accent) 10%, transparent);
		transition: background var(--duration-base) ease;
	}
	/* Read alongside (a Bible chapter): one line a companion chapter, its
	   title then whose it is, hairlines between — a list to scan, not cards. */
	.alongside {
		margin: 0;
		padding: 0;
		list-style: none;
	}
	.alongside li + li {
		border-top: 1px solid var(--border);
	}
	.alongside-link {
		display: flex;
		flex-wrap: wrap;
		align-items: baseline;
		gap: 0.15rem 0.6rem;
		padding-block: 0.6rem;
		color: var(--text);
		text-decoration: none;
	}
	.alongside-title {
		font-family: var(--font-display);
		font-weight: 600;
		transition: color var(--duration-fast);
	}
	.alongside-link:hover .alongside-title,
	.alongside-link:focus-visible .alongside-title {
		color: var(--accent);
	}
	/* A plan's three questions: a plain list, the reading's own measure. */
	.plan-asks {
		list-style: disc;
		padding-inline-start: 1.25rem;
	}
	.plan-asks li + li {
		margin-top: 0.25rem;
	}
</style>
