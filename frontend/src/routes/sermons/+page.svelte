<script lang="ts">
	import { authorPath } from '#lib/originals.ts';
	import {
		formatLifespan,
		quoteHref,
		type SavedQuote,
		type SermonSummary
	} from '#lib/library-public.ts';
	import { assetSrcset, assetUrl } from '#lib/assetUrl.ts';
	import Fleuron from '#lib/components/Fleuron.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import QuoteText from '#lib/components/QuoteText.svelte';
	import {
		centuriesSpanned,
		clockWedge,
		headFaces,
		mostPreachedBooks,
		QUOTE_AFTER_ROW
	} from '#lib/sermonShelf.ts';
	import type { ShelfVerseText } from '#lib/shelfVerse.ts';
	import { SvelteSet } from 'svelte/reactivity';
	import { SITE_URL } from '#lib/config.ts';
	import { collectionPage, breadcrumbLd, hreflangAll } from '#lib/seo.ts';
	import ForPromo from '#lib/components/ForPromo.svelte';
	import AzIndex from '#lib/components/AzIndex.svelte';
	import Seo from '#lib/components/Seo.svelte';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { pager, pagedSnapshot } from '#lib/paging.svelte.ts';
	import { featuredOrder, startWith } from '#lib/sermonPicks.ts';
	import { canonGrid } from '#lib/sermonCanon.ts';
	import { sermonsOnBooks, sermonsOnHref, sermonsOnPath } from '#lib/sermonsOn.ts';
	import { isPlainPrimaryClick } from '#lib/plainClick.ts';
	import { tick } from 'svelte';
	import { scrollEdges } from '#lib/actions/scrollEdges.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import Portrait from '#lib/components/Portrait.svelte';
	import ShowMore from '#lib/components/ShowMore.svelte';
	import SermonCard from '#lib/components/SermonCard.svelte';
	import SermonOfTheDay from '#lib/components/SermonOfTheDay.svelte';
	import PageHeader from '#lib/components/PageHeader.svelte';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import FilterSummary from '#lib/components/FilterSummary.svelte';
	import TopicFilterRow from '#lib/components/TopicFilterRow.svelte';
	import GroupHeading from '#lib/components/GroupHeading.svelte';
	import FilterSheet from '#lib/components/FilterSheet.svelte';
	import SheetChoices from '#lib/components/SheetChoices.svelte';
	import FilterBar from '#lib/components/FilterBar.svelte';
	import AuthorJumpStrip from '#lib/components/AuthorJumpStrip.svelte';
	import { queryChip, topicChip, type FilterChip } from '#lib/filterChips.ts';
	import { urlFilters } from '#lib/urlFilters.svelte.ts';
	import { writeFilters } from '#lib/urlFilters.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { page } from '$app/state';
	import { portraitPosition } from '#lib/portraits.ts';
	import { readingMinutes, readingTime } from '#lib/reading.ts';
	import { lengthBucket, LENGTH_BUCKETS } from '#lib/sermonLength.ts';
	import type { LengthBucket } from '#lib/sermonLength.ts';

	const t = i18n.t;

	let { data } = $props();
	const sermons = $derived<SermonSummary[]>(data.sermons);
	const loadError = $derived<boolean>(data.loadError);
	/** The epigraph: Romans 10:17 in the reader's own Bible, or null. */
	const verse = $derived<ShelfVerseText | null>(data.verse);
	/** Sermon quotations to hang between the rows (English only). */
	const quotes = $derived<SavedQuote[]>(data.quotes);

	// How much is on the shelf, for the header counts line — over the WHOLE shelf,
	// not the current filter (it describes the library, like the Books header).
	const preacherCount = $derived(new Set(sermons.map((s) => s.author.slug)).size);
	/** "16 centuries" — the earliest preacher's death to this year — or null. */
	const centuries = $derived(centuriesSpanned(sermons, new Date().getFullYear()));
	/** The head's fan of faces, spread across those centuries. */
	const fanFaces = $derived(headFaces(sermons));
	/** The books this shelf preaches from most, as tiles wearing their grounds. */
	const topBooks = $derived(mostPreachedBooks(sermons));
	/** A preacher's portrait by slug, for the faces beside the hung quotes. */
	const photoOf = $derived(new Map(sermons.map((s) => [s.author.slug, s.author.photo_url])));

	// Self-referential canonical: each localized copy of this prerendered page
	// points at ITSELF, not the English URL (which would deindex translations).
	const canonical = `${SITE_URL}${localizeHref('/sermons')}`;

	// The shelf as a CollectionPage carrying its own ordered ItemList — a crawler
	// sees the works (not an opaque grid), hung off the page entity rather than a
	// floating list. `url` is the canonical so the two never disagree.
	const sermonsLd = $derived(
		collectionPage({
			name: t('nav.sermons'),
			description: t('sermons.metaDescription'),
			url: canonical,
			items: sermons.map((s) => ({ name: s.title, url: localizeHref(`/sermons/${s.slug}`) }))
		})
	);
	// Home › Sermons — this shelf's place in the hierarchy, as a BreadcrumbList.
	// The same breadcrumbLd() the sermon detail pages feed their trail through.
	const crumbsLd = breadcrumbLd([
		{ name: t('common.home'), href: '/' },
		{ name: t('nav.sermons'), href: '/sermons' }
	]);

	// --- Filters ----------------------------------------------------------------
	// The shelf's filters live in the URL (shareable, reloadable, Back-able) via
	// #lib/urlFilters — the same helper Books and Biographies use. The
	// arrangement (`group`, `sort`) rides along, as Biographies' sort does, so
	// Back and a reload keep it (see Arrangement below).
	const FILTER_DEFAULTS = { q: '', book: '', len: '', topic: '', group: 'all', sort: 'shelf' };
	const filters = urlFilters({
		defaults: FILTER_DEFAULTS,
		// `len`, `group` and `sort` are enums — an off-list value in the URL falls
		// back to the default. `topic` is a free-text slug (like `book`).
		allowed: {
			len: LENGTH_BUCKETS,
			group: ['all', 'preacher'],
			sort: ['shelf', 'scripture', 'title', 'shortest']
		},
		url: () => page.url
	});

	/** The reading-time bucket a sermon falls in — at THIS reader's pace, so it
	 *  agrees with the "N min read" the row shows. */
	const lengthOf = (s: SermonSummary): LengthBucket => lengthBucket(readingMinutes(s.word_count));

	/** Length buckets present on the shelf, with counts, for the filter's options.
	 *  Reactive: the reader's pace can carry a sermon across a boundary, exactly
	 *  as it moves the printed times. */
	const lengthFacets = $derived.by(() => {
		const c: Record<LengthBucket, number> = { short: 0, mid: 0, long: 0 };
		for (const s of sermons) c[lengthOf(s)]++;
		return c;
	});

	/** Option labels per bucket — the boundaries the buckets actually use. */
	const LENGTH_LABEL: Record<LengthBucket, string> = {
		short: 'sermons.lengthShort',
		mid: 'sermons.lengthMid',
		long: 'sermons.lengthLong'
	};
	/** Each bucket as a reader thinks of it, and the minutes its clock shows. */
	const LENGTH_TILE: Record<LengthBucket, { k: string; minutes: number }> = {
		short: { k: 'sermons.timeShort', minutes: 10 },
		mid: { k: 'sermons.timeMid', minutes: 30 },
		long: { k: 'sermons.timeLong', minutes: 60 }
	};

	/** Canonical position of a sermon's book; undated books sink to the end. */
	const bookOrder = (s: SermonSummary) => s.scripture_book_order ?? 999;

	// Books of the Bible present on this shelf, in canonical order, with counts.
	const bookFacets = $derived.by(() => {
		const m = new Map<string, { name: string; order: number; count: number }>();
		for (const s of sermons) {
			if (!s.scripture_book) continue;
			const e = m.get(s.scripture_book);
			if (e) e.count++;
			else m.set(s.scripture_book, { name: s.scripture_book, order: bookOrder(s), count: 1 });
		}
		return [...m.values()].sort((a, b) => a.order - b.order);
	});

	// Distinct topics present on the shelf, alphabetical — the topic-filter chips.
	// Mirrors BooksShelf; chips come from each sermon's `topics` payload.
	const allTopics = $derived.by(() => {
		const m = new Map<string, string>();
		for (const s of sermons) for (const tc of s.topics ?? []) m.set(tc.slug, tc.title);
		return [...m]
			.map(([slug, title]) => ({ slug, title }))
			.sort((a, b) => a.title.localeCompare(b.title));
	});

	const filtered = $derived.by(() => {
		const q = filters.values.q.trim().toLowerCase();
		return sermons.filter((s) => {
			if (filters.values.book && s.scripture_book !== filters.values.book) return false;
			if (filters.values.len && lengthOf(s) !== filters.values.len) return false;
			if (filters.values.topic && !(s.topics ?? []).some((tc) => tc.slug === filters.values.topic))
				return false;
			if (!q) return true;
			return (
				s.title.toLowerCase().includes(q) ||
				s.author.name.toLowerCase().includes(q) ||
				s.scripture_ref.toLowerCase().includes(q)
			);
		});
	});

	// Narrowing, not arranging: a grouping or sort is not a filter.
	const filtering = $derived(
		!!(filters.values.q.trim() || filters.values.book || filters.values.len || filters.values.topic)
	);

	// The filters currently narrowing the shelf, each liftable on its own. The
	// query and the topic (shared with every shelf) come from filterChips; book
	// and length ride along too, so one row shows the whole state and every part
	// of it has a ×.
	const activeChips = $derived.by(() => {
		const c: FilterChip[] = [];
		const q = queryChip(filters);
		if (q) c.push(q);
		if (filters.values.book)
			c.push({
				kind: 'book',
				label: filters.values.book,
				onRemove: () => (filters.values.book = '')
			});
		if (filters.values.len) {
			const b = filters.values.len as LengthBucket;
			c.push({ kind: 'len', label: t(LENGTH_LABEL[b]), onRemove: () => (filters.values.len = '') });
		}
		const topic = topicChip(filters, allTopics);
		if (topic) c.push(topic);
		return c;
	});

	// Clears what narrows the shelf, not how it is arranged — the grouping and
	// sort survive.
	function clearFilters() {
		filters.reset({ group: filters.values.group, sort: filters.values.sort });
	}

	// --- Arrangement -----------------------------------------------------------
	// "All sermons" — one continuous list in featured order, paged — is the
	// default (design review #28): grouped under 38 preachers the page ran
	// ~23,000px and opened on A. B. Simpson for the alphabet's sake. "By
	// preacher" keeps the author sections as a choice.
	//
	// URL state, not localStorage: the page is prerendered with the default, and
	// restoring a stored grouping or sort in onMount swapped the whole list after
	// the reader could see it on EVERY load (page-design: never restore a
	// layout-changing view after first paint). In the URL it only differs from
	// the default when the reader chose it — a Back or a shared link — as on
	// Biographies.
	type Group = 'preacher' | 'all';
	type Sort = 'shelf' | 'scripture' | 'title' | 'shortest';

	const group = $derived(filters.values.group as Group);
	const sort = $derived(filters.values.sort as Sort);
	/** The arrangement the page opens on — the only one the start row shows in. */
	const defaultView = $derived(!filtering && group === 'all' && sort === 'shelf');

	/** What the phone Filters sheet is narrowing by (FilterSheet's `count`). */
	const sheetCount = $derived((filters.values.book ? 1 : 0) + (filters.values.len ? 1 : 0));
	const SORTS: { v: Sort; k: string }[] = [
		{ v: 'shelf', k: 'common.sortShelf' },
		{ v: 'scripture', k: 'sermons.sortScripture' },
		{ v: 'title', k: 'common.sortTitle' },
		{ v: 'shortest', k: 'common.sortShortest' }
	];

	// How much the pinned controls bar covers (0 where it doesn't pin). The
	// filter row wraps to a second line on narrow screens, so the offset the
	// preacher anchors clear can't be assumed — it feeds `--pinned-offset`.
	let pinnedH = $state(0);

	// "Start with these": three hand-picked sermons for a newcomer, shown only
	// in the default view — a filter, sort or grouping is the reader saying
	// what they want, and in any other order the picks would repeat right
	// under the row.
	const starters = $derived(startWith(sermons));
	const startSlugs = $derived(new Set(starters.map((s) => s.slug)));

	const sorted = $derived.by(() => {
		// "Featured": the flat list lets the preachers take turns (#lib/sermonPicks);
		// grouped, it is the API's own order (preacher A–Z, then their sequence),
		// returned as-is rather than copied only to not sort it. While the row
		// shows them, its three wait for their preacher's last turn.
		if (sort === 'shelf')
			return group === 'all'
				? featuredOrder(filtered, defaultView ? startSlugs : undefined)
				: filtered;
		const arr = [...filtered];
		switch (sort) {
			case 'scripture':
				// Canonical order, Genesis → Revelation; sermons on no stated book
				// sink to the end. Ties fall back to the title so the order is stable.
				return arr.sort((a, b) => bookOrder(a) - bookOrder(b) || a.title.localeCompare(b.title));
			case 'title':
				return arr.sort((a, b) => a.title.localeCompare(b.title));
			default:
				return arr.sort((a, b) => a.word_count - b.word_count);
		}
	});

	// Sermons by author, in the order `sorted` produced. null = one flat list.
	const groups = $derived.by(() => {
		if (group === 'all') return null;
		const map = new Map<string, { author: SermonSummary['author']; items: SermonSummary[] }>();
		for (const s of sorted) {
			const key = s.author.slug;
			if (!map.has(key)) map.set(key, { author: s.author, items: [] });
			map.get(key)!.items.push(s);
		}
		return [...map.values()];
	});

	// The flat list pages 24 at a time (page-design: a flat list over ~30 items).
	// Keyed to the filters and sort, so a new filter starts over at the first
	// page; the snapshot brings Back to where the reader was. Every sermon page
	// stays reachable for the prerender crawler without this list's full HTML:
	// each preacher's page (/authors/<slug>, from the seeded A–Z) lists all of
	// their sermons.
	const PAGE = 24;
	const pages = pager(
		() => sorted,
		() => Object.values(filters.values).join('|'),
		PAGE
	);
	export const snapshot = pagedSnapshot(() => (groups ? undefined : pages));

	// A preacher section opens on its first few sermons, so Spurgeon's eighteen
	// don't fill three screens before the next preacher. The rest stay in the
	// HTML (hidden, so every row is still a crawlable link) behind "Show N more".
	// A filter shows every match — it already narrowed the list on purpose.
	// "Show all" for one more sermon is noise, so a section only collapses when
	// it would hide at least two.
	const PREVIEW = 3;
	const expanded = new SvelteSet<string>();
	const collapsible = (n: number) => !filtering && n > PREVIEW + 1;
	function toggleSection(slug: string) {
		if (!expanded.has(slug)) {
			expanded.add(slug);
			return;
		}
		expanded.delete(slug);
		// Collapsing a long section pulls everything after it up by many screens;
		// bring its heading back into view so the reader stays where they were.
		const section = document.getElementById(`preacher-${slug}`);
		if (section && section.getBoundingClientRect().top < 0)
			section.scrollIntoView({ block: 'start' });
	}

	// --- Browse by Scripture (design review #21) ----------------------------------
	// The 66 books, each shaded by how many sermons on this shelf preach from
	// it; a cell opens the book's own page (/sermons/on/<book>/, #lib/sermonsOn)
	// when it has one, else sets the book filter. Built from `bookFacets`, so a cell's
	// count is the select's count. Null (no grid) where the shelf's references
	// don't resolve to enough books, and off the English shelf: the cells'
	// abbreviations and names are English (#lib/sermonCanon).
	const canon = $derived(getLang() === 'en' ? canonGrid(bookFacets) : null);
	/** The books with a /sermons/on/ page on this shelf, named as the facet
	 *  names them — the same floor the page and the sitemap apply. */
	const onBooks = $derived(
		sermonsOnBooks(sermons).map((position) => ({
			position,
			name: sermons.find((s) => s.scripture_book_order === position)?.scripture_book ?? ''
		}))
	);
	/** A cell's link: this view (group, sort) narrowed to the book, so a new
	 *  tab opens what a plain click shows. Built from the filter VALUES, never
	 *  the query string, which the prerender may not read. */
	function bookHref(book: string) {
		// A placeholder origin: only the path and query are kept (SITE_URL can
		// be blank in the app build).
		const base = new URL(localizeHref('/sermons'), 'https://x.invalid');
		const u = writeFilters(base, { ...filters.values, book }, FILTER_DEFAULTS);
		return u.pathname + u.search;
	}
	// The full grid opens on a tap ("All books of the Bible") at every width:
	// the most-preached tiles above it are the way in.
	let canonOpen = $state(false);
	const sermonsLabel = (n: number) => i18n.count(n, 'common.sermonOne', 'common.sermonMany');

	/** A cell is a real link (shareable, opens in a new tab); a plain click
	 *  filters in place and brings the narrowed list into view, since the grid
	 *  and the rows above it give way to it. Focus goes there too: the link
	 *  the reader pressed is gone, and focus would otherwise fall to <body>. */
	function pickBook(e: MouseEvent, name: string) {
		if (!isPlainPrimaryClick(e)) return;
		e.preventDefault();
		filters.values.book = name;
		showResults();
	}
	/** Bring the (re-arranged) list's top into view and focus, once it renders. */
	function showResults(id = 'sermon-results') {
		tick().then(() => {
			const results = document.getElementById(id);
			results?.focus({ preventScroll: true });
			results?.scrollIntoView({ block: 'start' });
		});
	}

	// --- The side rail (design: fill the empty half, from lg) -----------------
	// From lg the list's 48rem measure leaves the right of the column empty all
	// the way down, so the shelf's secondary furniture moves into a sticky rail
	// beside it: Sermon of the Day, a length shortcut and the preachers' faces.
	// Below lg the rail is just Sermon of the Day, and the length tiles and
	// the preachers' face strip sit in the column under Start-with. CSS only —
	// the prerendered HTML is one layout.

	/** "Short on time?": a one-tap length choice, the same `len` filter as the
	 *  row's select. A second tap lifts it. */
	function pickLength(b: LengthBucket) {
		filters.values.len = filters.values.len === b ? '' : b;
		showResults();
	}

	/** The preachers in what is shown, most sermons first — each face jumps to
	 *  their section of the By-preacher view, which has the same filters. */
	const RAIL_FACES = 15;
	const railPreachers = $derived.by(() => {
		const m = new Map<string, { author: SermonSummary['author']; count: number }>();
		for (const s of filtered) {
			const e = m.get(s.author.slug);
			if (e) e.count++;
			else m.set(s.author.slug, { author: s.author, count: 1 });
		}
		return [...m.values()].sort(
			(a, b) => b.count - a.count || a.author.name.localeCompare(b.author.name)
		);
	});
	/** The By-preacher view of these filters. No `#preacher-<slug>` fragment:
	 *  the prerender crawler ignores the query, so it would look for that id on
	 *  the default (ungrouped) /sermons, where no preacher section exists, and
	 *  fail the build. A plain click still lands on the section (pickPreacher). */
	function preacherHref() {
		const base = new URL(localizeHref('/sermons'), 'https://x.invalid');
		const u = writeFilters(base, { ...filters.values, group: 'preacher' }, FILTER_DEFAULTS);
		return u.pathname + u.search;
	}
	function pickPreacher(e: MouseEvent, slug?: string) {
		if (!isPlainPrimaryClick(e)) return;
		e.preventDefault();
		filters.values.group = 'preacher';
		showResults(slug ? `preacher-${slug}` : undefined);
	}

	// A row states its writer only when no heading above it does.
	const showAuthor = $derived(groups === null);

	// Gated on ADVERTISED_LOCALES, not Paraglide's full `locales`: a locale that
	// is wired in the UI but has an empty catalog must not be advertised to
	// crawlers (see advertised-locales.ts). This page was claiming alternates
	// for draft locales while sitemap.xml, the detail pages and the footer all
	// correctly omitted them — two contradictory claims, with the wrong one on
	// the site's most-crawled pages.
	const hreflang = hreflangAll('/sermons');
</script>

<Seo
	title={`${t('sermons.metaTitle')} — Ochorus`}
	description={t('sermons.metaDescription')}
	{canonical}
	{hreflang}
	ogImage={`${SITE_URL}/og/sermons.png`}
	ogImageWidth={1200}
	ogImageHeight={630}
	structuredData={sermons.length ? [sermonsLd, crumbsLd] : [crumbsLd]}
/>

<!-- Shared by the inline row (sm up) and the phone sheet, so a control is
     defined once. -->
{#snippet bookSelect(cls: string)}
	<select
		bind:value={filters.values.book}
		aria-label={t('sermons.allBooks')}
		class="filter-field {cls}"
	>
		<option value="">{t('sermons.allBooks')}</option>
		{#each bookFacets as b (b.name)}
			<option value={b.name}>{b.name} ({b.count})</option>
		{/each}
	</select>
{/snippet}
<!-- `icons`: the inline row's form — two glyphs (a sermon, a preacher) named by
     aria-label and title, so the row fits one line on an iPad (820px) and the
     bar that pins is one control tall, not two. The phone sheet keeps words. -->
{#snippet groupSeg(cls: string, btnCls: string, icons = false)}
	<div class="seg {cls}">
		<button
			class={btnCls}
			class:seg-icon={icons}
			class:active={group === 'all'}
			onclick={() => (filters.values.group = 'all')}
			aria-pressed={group === 'all'}
			aria-label={icons ? t('sermons.groupAll') : undefined}
			title={icons ? t('sermons.groupAll') : undefined}
		>
			{#if icons}<Icon name="mic" size={16} />{:else}{t('sermons.groupAll')}{/if}
		</button>
		<button
			class={btnCls}
			class:seg-icon={icons}
			class:active={group === 'preacher'}
			onclick={() => (filters.values.group = 'preacher')}
			aria-pressed={group === 'preacher'}
			aria-label={icons ? t('sermons.groupPreacher') : undefined}
			title={icons ? t('sermons.groupPreacher') : undefined}
		>
			{#if icons}<Icon name="users" size={16} />{:else}{t('sermons.groupPreacher')}{/if}
		</button>
	</div>
{/snippet}

<!-- "Short on time?" as three tiles, each a clock face filled to its length
     (design: sermons 30 ideas, #10). The same `len` filter as the row's
     select; a second tap lifts it. In the rail from lg, and in the column
     below it, where the rail's furniture used to be desktop-only. -->
{#snippet lengthTiles(cls: string, id: string)}
	<section class="length-tiles {cls}" aria-labelledby={id}>
		<h2 {id} class="section-label mb-3">{t('sermons.shortOnTime')}</h2>
		<div class="length-grid">
			{#each LENGTH_BUCKETS as b (b)}
				{#if lengthFacets[b]}
					<button
						type="button"
						class="length-tile"
						class:active={filters.values.len === b}
						aria-pressed={filters.values.len === b}
						onclick={() => pickLength(b)}
					>
						<svg class="clock" viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">
							<circle
								cx="20"
								cy="20"
								r="17.5"
								fill="none"
								stroke="currentColor"
								stroke-width="1.2"
							/>
							<path d={clockWedge(LENGTH_TILE[b].minutes)} fill="currentColor" />
						</svg>
						<span class="min-w-0">
							<span class="length-name">{t(LENGTH_TILE[b].k)}</span>
							<span class="length-sub">{t(LENGTH_LABEL[b])} · {lengthFacets[b]}</span>
						</span>
					</button>
				{/if}
			{/each}
		</div>
	</section>
{/snippet}

{#snippet clearFiltersAction()}
	<button class="btn btn-ghost" onclick={clearFilters}>{t('common.clearFilters')}</button>
{/snippet}

<div class="page-col px-5 py-10" style="--pinned-offset: calc(var(--appnav-h, 0px) + {pinnedH}px)">
	<!-- The head (design: sermons 30 ideas, #3): the title, Romans 10:17 from
	     the reader's own Bible as its epigraph (in place of the tagline; a
	     locale with no verse keeps the tagline), the counts, and from sm a fan
	     of preachers spread across the centuries. -->
	<div class="shelf-head">
		<PageHeader
			title={t('nav.sermons')}
			tagline={verse ? '' : t('sermons.tagline')}
			meta={sermons.length ? sermonCounts : undefined}
		>
			{#if verse}
				<blockquote class="epigraph">
					<p><q>{verse.text}</q></p>
					<footer>{verse.book} {verse.passage}</footer>
				</blockquote>
			{/if}
		</PageHeader>
		{#if fanFaces.length >= 4}
			<ul class="head-fan" aria-hidden="true">
				{#each fanFaces as a (a.slug)}
					<li>
						<Portrait
							slug={a.slug}
							name={a.name}
							url={a.photo_url}
							px={56}
							tone="color"
							decorative
							class="head-face"
						/>
					</li>
				{/each}
			</ul>
		{/if}
	</div>
	<!-- "N sermons · M preachers" — mirrors the Books shelf's count line, but names
	     the writers behind the sermons as PREACHERS, not "authors": it's the
	     accurate word (and the one this page's "By preacher" grouping already
	     uses), and it stops the sermon count from clashing with the distinct
	     "authors" figures on the home and Books pages. -->
	{#snippet sermonCounts()}
		{sermonsLabel(sermons.length)}
		<span class="sep">·</span>
		{i18n.count(preacherCount, 'common.preacherOne', 'common.preacherMany')}
		{#if centuries}
			<span class="sep">·</span>
			{i18n.count(centuries, 'common.centuryOne', 'common.centuryMany')}
		{/if}
	{/snippet}

	<!-- Filter bar, pinned under the app nav so the filters come WITH you — 24
	     preacher sections run many screens. Below sm it is one line — search +
	     a Filters button whose sheet holds the rest (four stacked controls were
	     ~300px before the first sermon). `compact`: between sm and md the inline
	     row wraps too tall to pin, so there it scrolls away (FilterBar). -->
	<FilterBar bind:pinned={pinnedH} class="mb-8">
		<div class="filter-row">
			<input
				bind:value={filters.values.q}
				type="search"
				autocomplete="off"
				placeholder={t('sermons.filterPlaceholder')}
				aria-label={t('sermons.filterPlaceholder')}
				class="filter-field grow search-field"
			/>
			<!-- Below lg: the same controls, as one-tap choices in a sheet. -->
			<FilterSheet
				until="lg"
				count={sheetCount}
				shown={filtered.length}
				showLabel={t('sermons.showResults')}
				filtered={filtering}
				onClear={clearFilters}
			>
				{@render bookSelect('w-full')}

				<SheetChoices
					label={t('sermons.allLengths')}
					showLabel={false}
					options={[
						{ v: '', label: t('sermons.allLengths') },
						...LENGTH_BUCKETS.filter((b) => lengthFacets[b]).map((b) => ({
							v: b,
							label: t(LENGTH_LABEL[b]),
							count: lengthFacets[b]
						}))
					]}
					value={filters.values.len}
					onselect={(v) => (filters.values.len = v)}
				/>
				<!-- Phone only: from sm the bar has room for these two. -->
				<div class="contents sm:hidden">
					<SheetChoices
						label={t('common.sort')}
						options={SORTS.map((o) => ({ v: o.v, label: t(o.k) }))}
						value={sort}
						onselect={(v) => (filters.values.sort = v)}
					/>
					{@render groupSeg('w-full', 'flex-1')}
				</div>
			</FilterSheet>
			<div class="hidden lg:contents">
				{@render bookSelect('')}

				<!-- How long it runs, in reading-time buckets (<10 / 10–30 / 30+ min) —
				     a length you can shop for, not just sort by. An empty bucket is
				     dropped, like the book scope above. -->
				<select
					bind:value={filters.values.len}
					aria-label={t('sermons.allLengths')}
					class="filter-field"
				>
					<option value="">{t('sermons.allLengths')}</option>
					{#each LENGTH_BUCKETS as b (b)}
						{#if lengthFacets[b]}
							<option value={b}>{t(LENGTH_LABEL[b])} ({lengthFacets[b]})</option>
						{/if}
					{/each}
				</select>
			</div>
			<div class="hidden sm:contents">
				<select bind:value={filters.values.sort} class="filter-field" aria-label={t('common.sort')}>
					{#each SORTS as o (o.v)}
						<option value={o.v}>{t(o.k)}</option>
					{/each}
				</select>

				{@render groupSeg('', '', true)}
			</div>
		</div>
	</FilterBar>

	<!-- Sermon of the Day: one sermon to start with, for a reader who doesn't
	     yet know whom to read — the same daily pick as the home page. BELOW the
	     filter bar, not above it as the anatomy's order has it: hiding it on the
	     first keystroke would otherwise yank the search box out from under the
	     reader's typing. `reserve` holds its height until the pick lands.
	     It heads the rail (see the script's "side rail"), first in source order,
	     so a phone shows it above the list as it always has, hidden while the
	     reader filters (a shelf's secondary section). From lg the grid puts the
	     rail in its own sticky column beside the list, where it stays while the
	     reader filters: it moves nothing there, and its length chips ARE a
	     filter. -->
	<div class="shelf-split">
		{#if !loadError && sermons.length}
			<aside class="shelf-rail">
				<div class={filtering ? 'hidden lg:block' : 'mb-8 lg:mb-0'}>
					<SermonOfTheDay reserve band />
				</div>
				{@render lengthTiles('rail-block hidden lg:block', 'rail-length')}
				{#if railPreachers.length > 1}
					<section class="rail-block hidden lg:block" aria-labelledby="rail-preachers">
						<h2 id="rail-preachers" class="section-label">{t('sermons.railPreachers')}</h2>
						<ul class="rail-faces">
							{#each railPreachers.slice(0, RAIL_FACES) as p (p.author.slug)}
								<li>
									<a
										href={preacherHref()}
										class="rail-face group"
										title={p.author.name}
										onclick={(e) => pickPreacher(e, p.author.slug)}
									>
										<Portrait
											slug={p.author.slug}
											name={p.author.name}
											url={p.author.photo_url}
											px={44}
											tone="hover"
											decorative
											class="rail-face-img"
										/>
										<span class="sr-only">{p.author.name}, {sermonsLabel(p.count)}</span>
									</a>
								</li>
							{/each}
						</ul>
						{#if group !== 'preacher'}
							<a
								href={preacherHref()}
								class="mt-3 inline-block text-small"
								onclick={(e) => pickPreacher(e)}
							>
								{t('sermons.railAllPreachers').replace('%n%', String(railPreachers.length))}
							</a>
						{/if}
					</section>
				{/if}
			</aside>
		{/if}

		<div class="shelf-main">
			<!-- Topic filter — a chip row for taxonomy, under the controls. Mirrors the
			     Books shelf; the shared component reuses the Books labels (the same "All
			     topics" / "Filter by topic") and shows only when the shelf spans >1 topic. -->
			<TopicFilterRow
				topics={allTopics}
				selected={filters.values.topic}
				onSelect={(topic) => (filters.values.topic = topic)}
			/>

			<!-- Where a Browse by Scripture pick lands the reader: the top of the results. -->
			<div
				id="sermon-results"
				tabindex="-1"
				class="outline-none"
				style="scroll-margin-top: calc(var(--pinned-offset, 5rem) + 0.5rem)"
			></div>

			<!-- One clear affordance, on the FilterSummary — same as Books and
			     Biographies. (The bespoke in-row "Clear" and sermons.clear are retired.) -->
			{#if filtering}
				<FilterSummary
					shown={filtered.length}
					total={sermons.length}
					template={t('sermons.showing')}
					onClear={clearFilters}
					chips={activeChips}
					class="mb-6"
				/>
			{/if}

			<!-- Three to start with (design #28): large faces, the title, preacher ·
			     minutes — a way in for a reader who doesn't yet know whom to read. -->
			{#if defaultView && !loadError && starters.length}
				<section class="mb-10" aria-labelledby="start-with">
					<h2 id="start-with" class="section-label mb-4">{t('sermons.startWith')}</h2>
					<ul class="start-with">
						{#each starters as s (s.slug)}
							<li>
								<a href={localizeHref(`/sermons/${s.slug}`)} class="start-card">
									<Portrait
										slug={s.author.slug}
										name={s.author.name}
										url={s.author.photo_url}
										px={88}
										tone="color"
										decorative
										class="start-face"
									/>
									<span class="min-w-0">
										{#if s.scripture_ref}<span class="start-ref">{s.scripture_ref}</span>{/if}
										<span class="start-title">{s.title}</span>
										{#if s.summary}<span class="start-brief line-clamp-2">{s.summary}</span>{/if}
										<span class="block text-small text-muted">
											{s.author.name}{' '}<span class="sep" aria-hidden="true">·</span>{' '}<span
												class="whitespace-nowrap"
											>
												{readingTime(s.word_count)}
											</span>
										</span>
									</span>
								</a>
							</li>
						{/each}
					</ul>
				</section>

				<!-- Below lg the rail is only Sermon of the day, so the preachers'
				     faces and the length tiles live here instead (design: sermons 30
				     ideas, #8 and #10) — an iPad held upright never saw either. -->
				{#if railPreachers.length > 1}
					<section class="mb-10 lg:hidden" aria-labelledby="strip-preachers">
						<div class="mb-3 flex items-baseline justify-between gap-4">
							<h2 id="strip-preachers" class="section-label">{t('sermons.railPreachers')}</h2>
							<a href={preacherHref()} class="text-small" onclick={(e) => pickPreacher(e)}>
								{t('sermons.railAllPreachers').replace('%n%', String(railPreachers.length))}
							</a>
						</div>
						<ul class="preacher-strip cover-rail" use:scrollEdges>
							{#each railPreachers as p (p.author.slug)}
								<li>
									<a
										href={preacherHref()}
										class="strip-face group"
										onclick={(e) => pickPreacher(e, p.author.slug)}
									>
										<Portrait
											slug={p.author.slug}
											name={p.author.name}
											url={p.author.photo_url}
											px={56}
											tone="color"
											decorative
											class="strip-img"
										/>
										<span class="strip-name line-clamp-2">{p.author.name}</span>
										<span class="strip-count">{p.count}</span>
									</a>
								</li>
							{/each}
						</ul>
					</section>
				{/if}
			{/if}
			<!-- Outside Start-with, so a tapped tile stays put (pressed, and a
			     second tap lifts it) once the shelf is filtering by length. -->
			{#if !loadError && group === 'all' && (defaultView || filters.values.len)}
				{@render lengthTiles('mb-10 lg:hidden', 'main-length')}
			{/if}

			<!-- Browse by Scripture (design #21; sermons 30 ideas #2): the books this
			     shelf preaches from most, as tiles wearing their Bible edition's
			     ground (its Hebrew or Greek name, so the same tile serves every
			     language), each opening its /sermons/on/<book>/ page. Behind "All
			     books of the Bible": every book, shaded by how many sermons preach
			     from it (the shared .heat-N wash, the count printed in the cell and
			     in its name, so the shade is never the only signal) — or, off the
			     English shelf, the books with a page as plain links, the only way a
			     crawler reaches a localized /sermons/on/<book>/ (the sitemap lists
			     it; a closed panel is display:none, still in the HTML). A shelf too
			     young for tiles shows the full list open, as before. A secondary
			     section: hidden while filtering — the chosen book shows as a chip. -->
			{#if !filtering && !loadError && (topBooks.length || canon || onBooks.length)}
				{@const collapsible = topBooks.length > 0}
				<section
					class="mb-10"
					class:canon-open={canonOpen || !collapsible}
					aria-labelledby="by-scripture"
				>
					<div class="mb-4 flex items-baseline justify-between gap-4">
						<h2 id="by-scripture" class="section-label">
							{collapsible ? t('sermons.mostPreached') : t('sermons.byScripture')}
						</h2>
						{#if collapsible}
							<button
								type="button"
								class="canon-toggle text-small"
								aria-expanded={canonOpen}
								aria-controls="canon-body"
								onclick={() => (canonOpen = !canonOpen)}
							>
								{t('sermons.allBooks')}
								<svg class="chev" viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
									<path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.75" />
								</svg>
							</button>
						{/if}
					</div>
					{#if collapsible}
						<ul class="top-books">
							{#each topBooks as b (b.position)}
								{@const source = {
									src: assetUrl(`/covers/art/${b.art}-320.webp`),
									srcset: assetSrcset(
										`/covers/art/${b.art}-160.webp 160w, /covers/art/${b.art}-320.webp 320w`
									)
								}}
								<li>
									<a href={localizeHref(sermonsOnPath(b.position)!)} class="top-book">
										<img
											src={source.src}
											srcset={source.srcset}
											use:hydrateSrc={source}
											sizes="(min-width: 64rem) 9rem, (min-width: 40rem) 15vw, 30vw"
											alt=""
											width="320"
											height="320"
											loading="lazy"
										/>
										<span class="top-book-name">{b.name}</span>
										<span class="top-book-count">{sermonsLabel(b.count)}</span>
									</a>
								</li>
							{/each}
						</ul>
					{/if}
					<div id="canon-body" class="canon-body" class:mt-6={collapsible}>
						{#if canon}
							{#each [canon.old, canon.new] as cells, i (i)}
								<h3 class="eyebrow text-muted mb-2" class:mt-4={i > 0}>
									{t(i ? 'scripture.newTestament' : 'scripture.oldTestament')}
								</h3>
								<ul class="canon">
									{#each cells as c (c.name)}
										{@const onPage = sermonsOnHref(c.position, c.count)}
										<!-- The visible label is the abbreviation (and count); the
										     accessible name is the full book and "N sermons". -->
										{#snippet label()}<span aria-hidden="true" class="canon-abbr">
												{c.abbr}
											</span>{#if c.count}<span aria-hidden="true" class="canon-count">
													{c.count}
												</span>{/if}<span class="sr-only">
												{c.name}, {sermonsLabel(c.count)}
											</span>{/snippet}
										<li>
											{#if onPage}
												<!-- A book with its own page (/sermons/on/<book>/) opens it:
												     the crawlable view, grouped by chapter. -->
												<a href={localizeHref(onPage)} class="canon-cell heat-{c.heat}">
													{@render label()}
												</a>
											{:else if c.count}
												<a
													href={bookHref(c.name)}
													rel="nofollow"
													class="canon-cell heat-{c.heat}"
													onclick={(e) => pickBook(e, c.name)}
												>
													{@render label()}
												</a>
											{:else}
												<span class="canon-cell canon-empty">{@render label()}</span>
											{/if}
										</li>
									{/each}
								</ul>
							{/each}
						{:else}
							<ul class="flex flex-wrap gap-2">
								{#each onBooks as b (b.position)}
									<li>
										<a class="tag" href={localizeHref(sermonsOnPath(b.position)!)}>{b.name}</a>
									</li>
								{/each}
							</ul>
						{/if}
					</div>
				</section>
			{/if}

			<!-- One sermon per line, a plain list (design #8): the passage as a
			     kicker, the title, one meta line (preacher · length) and the "In brief",
			     hairlines between. The whole row opens the sermon. -->
			<!-- `withQuotes` (the unfiltered flat list, sermons 30 ideas #7): after the
			     eighth row of every page of 24, one real line from a sermon on the
			     shelf, its preacher and its sermon — so a page reads as a page, not
			     a table. The quote links to its paragraph; the next page hangs the
			     next quote. -->
			{#snippet sermonList(
				items: SermonSummary[],
				limit = Infinity,
				id?: string,
				withQuotes = false
			)}
				<div {id} class="sermon-list">
					{#each items as sermon, i (sermon.slug)}
						<div class="contents" hidden={i >= limit}>
							<SermonCard {sermon} {showAuthor} />
						</div>
						{#if withQuotes && quotes.length && i % PAGE === QUOTE_AFTER_ROW - 1 && i + 1 < items.length}
							{@const q = quotes[Math.floor(i / PAGE) % quotes.length]}
							<figure class="row-quote">
								<Fleuron />
								<blockquote><p><q><QuoteText text={q.text} /></q></p></blockquote>
								<figcaption>
									<Portrait
										slug={q.author.slug}
										name={q.author.name}
										url={photoOf.get(q.author.slug)}
										px={28}
										tone="color"
										decorative
										class="row-quote-face"
									/>
									<span>
										{q.author.name}, <a href={localizeHref(quoteHref(q))}>{q.source.title}</a>
									</span>
								</figcaption>
							</figure>
						{/if}
					{/each}
				</div>
			{/snippet}

			{#if loadError}
				<EmptyState message={t('common.loadError')} onRetry />
			{:else if sorted.length === 0}
				<EmptyState
					art={filtering ? 'search' : 'book'}
					message={filtering ? t('sermons.noMatches') : t('sermons.empty')}
					action={filtering ? clearFiltersAction : undefined}
				/>
			{:else if groups}
				<!-- Jump to a preacher — the sections are long, so they need a way in
				     that isn't scrolling: the shared faces strip (Books uses it too). -->
				{#if groups.length > 1}
					<AuthorJumpStrip
						class="mb-8"
						label={t('sermons.jumpPreacher')}
						href={(slug) => `#preacher-${slug}`}
						writers={groups.map((g) => ({ ...g.author, count: g.items.length }))}
					/>
				{/if}
				{#each groups as g (g.author.slug)}
					{@const a = g.author}
					{@const lifespan = formatLifespan(a.birth_year, a.death_year, t('common.bornPrefix'))}
					{@const canCollapse = collapsible(g.items.length)}
					{@const collapsed = canCollapse && !expanded.has(a.slug)}
					<section
						id="preacher-{a.slug}"
						class="mb-10"
						style="scroll-margin-top: calc(var(--pinned-offset, 5rem) + 0.5rem)"
					>
						<!-- Who the preacher was, before what they preached: their years and
						     one line on who they were, so a newcomer can tell Chrysostom's
						     Antioch from Tozer's Chicago. The line is the tagline, written for
						     this spot (a bio often opens "Name (1897–1963) was…", repeating
						     the heading); a language without one falls back to the bio's
						     opening. The name links to the full life. -->
						<GroupHeading
							name={a.name}
							href={localizeHref(authorPath(a.slug))}
							portraitUrl={a.photo_url}
							portraitPosition={portraitPosition(a.slug)}
							blurb={a.tagline || a.bio}
						>
							<!-- Years, then the count as words: a bare count after a
							     lifespan read as one figure ("1843–1919 15"). -->
							{#snippet detail()}
								<span class="text-small font-normal count">
									{#if lifespan}{lifespan}<span class="sep">{' · '}</span>{/if}{sermonsLabel(
										g.items.length
									)}
								</span>
							{/snippet}
						</GroupHeading>
						{@render sermonList(g.items, collapsed ? PREVIEW : Infinity, `preacher-list-${a.slug}`)}
						{#if canCollapse}
							<button
								type="button"
								class="btn btn-ghost btn-sm mt-3"
								aria-expanded={!collapsed}
								aria-controls="preacher-list-{a.slug}"
								onclick={() => toggleSection(a.slug)}
							>
								{collapsed
									? t('bios.showMore').replace('%n%', String(g.items.length - PREVIEW))
									: t('search.showLess')}
							</button>
						{/if}
					</section>
				{/each}
			{:else}
				{@render sermonList(pages.visible, Infinity, undefined, !filtering)}
				<ShowMore pager={pages} />
			{/if}
			<!-- The leader's way on, at the end of the shelf rather than in its head
			     (design review #4): a reader came for the sermons first. Only under
			     real results — never as the answer to an empty filter. -->
			{#if !loadError && sorted.length}
				<ForPromo place="sermons-shelf" class="mt-8" />
			{/if}
			<!-- Every sermon as a plain link: the shelf pages its cards, so without
			     this the hub reached only its first page (AzIndex). -->
			<AzIndex
				items={sermons.map((s) => ({
					href: localizeHref(`/sermons/${s.slug}`),
					title: s.title,
					byline: s.author.name
				}))}
				label={t('sermons.azIndex')}
				lang={getLang()}
			/>
		</div>
	</div>
</div>

<style>
	/* Three across from sm up, a face over its title; a phone stacks them as
	   rows, the face beside the words, so three fit one screen. */
	.start-with {
		display: grid;
		gap: 1.25rem;
		margin: 0;
		padding: 0;
		list-style: none;
	}
	.start-card {
		display: flex;
		align-items: center;
		gap: 1rem;
		color: var(--text);
		text-decoration: none;
	}
	/* Each face in the authors page's gold keyline mat: a thin margin of the
	   page's own paper, edged in the ornament metal. */
	.start-card :global(.start-face) {
		flex: none;
		width: 4rem;
		height: 4rem;
		padding: 3px;
		background: var(--bg);
		border: 1px solid color-mix(in srgb, var(--ornament) 70%, transparent);
	}
	.start-ref {
		display: block;
		font-size: var(--fs-small);
		font-weight: 600;
		font-variant-caps: all-small-caps;
		letter-spacing: 0.05em;
		line-height: 1.2;
		color: var(--muted);
	}
	.start-brief {
		margin-block-end: 0.3rem;
		font-size: var(--fs-small);
		color: var(--muted);
	}
	.start-title {
		display: block;
		margin-block-end: 0.15rem;
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-weight: 600;
		line-height: 1.3;
	}
	.start-card:hover .start-title,
	.start-card:focus-visible .start-title {
		color: var(--accent);
		text-decoration: underline;
		text-underline-offset: 0.2em;
	}

	/* The canon grid: as many ~3.5rem cells across as fit, each a 44px target. */
	.canon {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(3.5rem, 1fr));
		gap: 0.3rem;
		margin: 0;
		padding: 0;
		list-style: none;
	}
	.canon-cell {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		min-height: 2.75rem;
		padding: 0.2rem 0.25rem;
		border-radius: var(--radius-sm);
		color: var(--text);
		font-size: var(--fs-small);
		line-height: 1.15;
		text-align: center;
		text-decoration: none;
		white-space: nowrap;
	}
	.canon-abbr {
		font-weight: 600;
	}
	.canon-count {
		font-size: var(--fs-micro);
		font-variant-numeric: tabular-nums;
	}
	/* The top shade is the solid accent: its ink needs this specificity to beat
	   the body colour above (as ScriptureChapterChips does). */
	.canon-cell.heat-4 {
		color: var(--accent-contrast);
	}
	a.canon-cell:hover,
	a.canon-cell:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 1px;
	}
	/* No sermons: the name in muted ink on a hairline, nothing to tap. */
	.canon-empty {
		color: var(--muted);
		box-shadow: inset 0 0 0 1px var(--border);
	}
	/* "All books of the Bible": opens the full list under the tiles. */
	.canon-toggle {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		color: var(--accent);
		font-weight: 600;
	}
	.canon-toggle .chev {
		transition: transform 0.15s ease;
	}
	.canon-open .canon-toggle .chev {
		transform: rotate(180deg);
	}
	/* Closed until the toggle opens it (or always open, on a shelf with no
	   tiles — the section's canon-open class). */
	.canon-body {
		display: none;
	}
	.canon-open .canon-body {
		display: block;
	}
	/* The side rail beside the list, from lg (see the script). Logical grid
	   columns, so Arabic mirrors it. The rail sticks under the pinned filter
	   bar; it is short enough to fit a laptop screen whole. */
	@media (min-width: 64rem) {
		.shelf-split {
			display: grid;
			grid-template-columns: minmax(0, 1fr) 20rem;
			column-gap: 3rem;
			align-items: start;
		}
		.shelf-main {
			grid-column: 1;
			grid-row: 1;
		}
		.shelf-rail {
			grid-column: 2;
			grid-row: 1;
			position: sticky;
			top: calc(var(--pinned-offset, 5rem) + 1rem);
		}
	}
	.rail-block {
		margin-block-start: 2rem;
	}
	.rail-faces {
		display: grid;
		grid-template-columns: repeat(5, 2.75rem);
		gap: 0.6rem;
		margin: 0;
		padding: 0;
		list-style: none;
	}
	.rail-face {
		display: block;
		border-radius: var(--radius-pill);
	}
	.rail-face :global(.rail-face-img) {
		width: 2.75rem;
		height: 2.75rem;
	}
	.rail-face:hover :global(.rail-face-img),
	.rail-face:focus-visible :global(.rail-face-img) {
		border-color: var(--accent);
	}
	@media (min-width: 40rem) {
		.start-with {
			grid-template-columns: repeat(3, minmax(0, 1fr));
			gap: 1.5rem;
		}
		.start-card {
			flex-direction: column;
			align-items: flex-start;
			gap: 0.75rem;
		}
		.start-card :global(.start-face) {
			width: 5.5rem;
			height: 5.5rem;
		}
		/* Three cards, one baseline: every title holds two lines' room. */
		.start-title {
			min-height: 2.6em;
		}
	}

	/* The head: the header and its epigraph, and from sm a fan of faces. */
	@media (min-width: 40rem) {
		.shelf-head {
			display: grid;
			grid-template-columns: minmax(0, 1fr) auto;
			column-gap: 2rem;
			align-items: end;
		}
		.shelf-head :global(header) {
			grid-column: 1;
		}
	}
	.epigraph {
		max-width: 34rem;
		margin: 0.25rem 0 0.75rem;
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--fs-body);
		line-height: 1.4;
		color: var(--text);
		text-wrap: pretty;
	}
	.epigraph footer {
		margin-block-start: 0.25rem;
		font-family: var(--font-sans);
		font-style: normal;
		font-size: var(--fs-small);
		color: var(--muted);
	}
	.head-fan {
		display: none;
	}
	@media (min-width: 40rem) {
		.epigraph {
			font-size: var(--fs-h3);
		}
		.head-fan {
			display: flex;
			margin: 0 0 2.25rem;
			padding: 0;
			padding-inline-start: 0.9rem;
			list-style: none;
		}
		.head-fan li {
			margin-inline-start: -0.9rem;
		}
		.head-fan :global(.head-face) {
			width: 3.5rem;
			height: 3.5rem;
			border: 3px solid var(--bg);
			box-shadow: 0 0 0 1px color-mix(in srgb, var(--ornament) 60%, transparent);
		}
	}
	/* The search starts narrow and grows into what the row leaves, so the
	   whole row fits one line from md (an iPad's 820px) and the pinned bar is
	   one control tall. */
	.search-field {
		flex: 1 1 9rem;
	}
	/* The inline row's glyph buttons (groupSeg `icons`): square, 44px tall. */
	:global(.seg) > .seg-icon {
		display: inline-grid;
		place-items: center;
		min-width: 2.75rem;
		padding-inline: 0.6rem;
	}

	/* "Short on time?" tiles. */
	.length-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
		gap: 0.6rem;
	}
	.shelf-rail .length-grid {
		grid-template-columns: minmax(0, 1fr);
	}
	.length-tile {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.65rem 0.85rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
		color: var(--accent);
		text-align: start;
		transition: border-color var(--duration-fast);
	}
	.length-tile:hover,
	.length-tile:focus-visible {
		border-color: var(--accent);
	}
	.length-tile.active {
		border-color: var(--accent);
		background: var(--accent-soft);
	}
	.length-tile .clock {
		flex: none;
	}
	.length-name {
		display: block;
		font-family: var(--font-display);
		font-weight: 600;
		color: var(--text);
		line-height: 1.25;
	}
	.length-sub {
		display: block;
		font-size: var(--fs-small);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}

	/* The preachers below lg: one scrolling row of faces and names. */
	.preacher-strip {
		display: flex;
		gap: 0.9rem;
		margin: 0;
		padding: 0 0 0.25rem;
		list-style: none;
	}
	.preacher-strip li {
		flex: none;
		width: 4.75rem;
	}
	.strip-face {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.2rem;
		color: var(--text);
		text-align: center;
		text-decoration: none;
	}
	.strip-face :global(.strip-img) {
		width: 3.5rem;
		height: 3.5rem;
		box-shadow: 0 0 0 1px var(--border);
	}
	.strip-name {
		font-size: var(--fs-small);
		line-height: 1.25;
	}
	.strip-face:hover .strip-name,
	.strip-face:focus-visible .strip-name {
		color: var(--accent);
	}
	.strip-count {
		font-size: var(--fs-micro);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}

	/* The most-preached books: three across on a phone, six from sm. */
	.top-books {
		display: grid;
		grid-template-columns: repeat(3, minmax(0, 1fr));
		gap: 1rem 0.75rem;
		margin: 0;
		padding: 0;
		list-style: none;
	}
	@media (min-width: 40rem) {
		.top-books {
			grid-template-columns: repeat(6, minmax(0, 1fr));
		}
	}
	.top-book {
		display: block;
		color: var(--text);
		text-decoration: none;
	}
	/* The ground's lettering sits low on the 3:4 painting: a square crop
	   centred there keeps the name and loses only blank paper. */
	.top-book img {
		display: block;
		width: 100%;
		height: auto;
		aspect-ratio: 1;
		object-fit: cover;
		object-position: 50% 78%;
		border-radius: var(--radius-sm);
		box-shadow: var(--shadow-card);
		transition: transform var(--duration-fast);
	}
	.top-book:hover img,
	.top-book:focus-visible img {
		transform: translateY(-2px);
	}
	@media (prefers-reduced-motion: reduce) {
		.top-book:hover img,
		.top-book:focus-visible img {
			transform: none;
		}
	}
	.top-book-name {
		display: block;
		margin-block-start: 0.5rem;
		font-family: var(--font-display);
		font-weight: 600;
		line-height: 1.2;
	}
	.top-book:hover .top-book-name,
	.top-book:focus-visible .top-book-name {
		color: var(--accent);
	}
	.top-book-count {
		display: block;
		font-size: var(--fs-small);
		color: var(--muted);
	}

	/* A preacher's own line, hung between the rows. */
	.row-quote {
		margin: 0;
		padding: 1.25rem 0 1.5rem;
		text-align: center;
	}
	.row-quote :global(.fleuron) {
		margin-inline: auto;
	}
	.row-quote blockquote {
		max-width: 32ch;
		margin: 0.9rem auto 0.75rem;
		font-family: var(--font-display);
		font-style: italic;
		font-size: var(--fs-h2);
		line-height: 1.35;
		text-wrap: balance;
	}
	.row-quote figcaption {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		font-size: var(--fs-small);
		color: var(--muted);
	}
	.row-quote :global(.row-quote-face) {
		width: 1.75rem;
		height: 1.75rem;
	}
</style>
