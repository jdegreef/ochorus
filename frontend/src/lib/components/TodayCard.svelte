<script lang="ts">
	import { onMount } from 'svelte';
	import { onIdle } from '#lib/lazyComponent.svelte.ts';
	import { watchToday } from '#lib/today.ts';
	import { dateKey } from '#lib/dailyDate.ts';
	import { loadTodayPicks, type TodayPicks } from '#lib/todayPicks.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { longDate } from '#lib/longDate.ts';
	import { contentLang, readingTime } from '#lib/reading.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { churchCalendar } from '#lib/churchCalendar.svelte.ts';
	import { calendarKeys, loadCalendar, type Calendar } from '#lib/seasonCalendar.ts';
	import { candleOf, lentDay as lentDayOf, wreathCandles } from '#lib/seasonMarks.ts';
	import { liturgicalSeason, SEASON_COLOUR } from '#lib/liturgical.ts';
	import SectionHeader from '#lib/components/SectionHeader.svelte';
	import SeasonMark from '#lib/components/SeasonMark.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import BookCover from '#lib/components/BookCover.svelte';
	import Portrait from '#lib/components/Portrait.svelte';
	import Icon from '#lib/components/Icon.svelte';

	const t = i18n.t;

	/**
	 * Today (design #20): the day's verse across the head of one quiet card,
	 * then the chapter, the devotional reading for this date and the sermon of
	 * the day as three tiles with their pictures (stacked on a phone), with a
	 * link to /today (homepage beauty #2).
	 *
	 * The verse and the reading come from the dated devotionals' shelf — the
	 * one /today and DailyShelf draw — so outside English the verse is in the
	 * reader's language and Bible. English Scripture is the Open Word Bible
	 * (CLAUDE.md), so in English the shelf only supplies the day's references:
	 * the first one the Scripture API knows is shown in the OWB's words, tagged
	 * OWB. The sermon is SermonOfTheDay's pick (`pickDailySermon`). The three
	 * are fetched and chosen by #lib/todayPicks, shared with every other place
	 * that shows the day in one piece, so they agree. All of it
	 * is chosen CLIENT-SIDE with the reader's local date: home is prerendered,
	 * and a build-time pick would freeze on the day of the last deploy. So the
	 * baked HTML carries the card's skeleton, holding its height, and the real
	 * card takes its place at mount. A language with no devotional or no
	 * sermon drops that column; one with neither shows no card. The link to
	 * /today (every devotional's reading) goes with the devotionals: in a
	 * language with none, that page would only say so.
	 */

	let picks = $state<TodayPicks | null>(null);
	/** The day the picks are for: the season's marks (the Advent wreath, the
	 *  Lent ring, the card's tint) follow it, so they turn over with them. */
	let day = $state<Date | null>(null);
	const tradition = $derived(churchCalendar.tradition);
	const candles = $derived(day ? wreathCandles(day, tradition) : 0);
	const candle = $derived(candleOf(candles));
	const lent = $derived(day ? lentDayOf(day, tradition) : null);
	// The card wears its season (beauty #20): a breath of violet in Advent and
	// Lent, of gold at Christmas and Easter; nothing in Ordinary Time.
	const season = $derived(day ? liturgicalSeason(day, tradition) : 'ordinary');
	const tint = $derived(
		season === 'ordinary' || season === 'pentecost' || season === 'holyWeek'
			? ''
			: SEASON_COLOUR[season] === 'white'
				? 'color-mix(in srgb, var(--season-white) var(--season-white-tint), var(--color-surface))'
				: 'color-mix(in srgb, var(--season-violet) 9%, var(--color-surface))'
	);
	/** In Advent or Lent: the season's calendar (#lib/seasonCalendar), for the
	 *  row under the columns that leads to it on /today. Loaded beside the
	 *  picks, not with them: its book fetches must not hold the card back. */
	let calendar = $state<Calendar | null>(null);
	let dateLabel = $state('');
	let pickedFor = '';
	let calendarFor = '';

	async function loadSeason(now: Date, lang: string) {
		const key = dateKey(now);
		if (key === calendarFor) return;
		calendarFor = key;
		const cal = await loadCalendar(now, lang, churchCalendar.tradition);
		if (key !== calendarFor) return;
		calendar = cal;
		// No calendar costs no fetch to ask again (out of season, or a cached
		// shelf), and a failed fetch must be asked again — so look next time.
		if (!cal) calendarFor = '';
	}

	// Re-picks only when the calendar day has moved: watchToday looks again on
	// a return to the tab and every few minutes while it is in view, so a page
	// left open over midnight turns over. Both lists are fetched fresh for the
	// new day — the sermon list too, as SermonOfTheDay does, so a failed fetch
	// is retried and the pick matches the sermons shelf's.
	async function loadToday(now: Date) {
		const lang = getLang();
		// The calendar row sits under the card and costs a book fetch per
		// season book (four in Advent, none served from cache), so it waits
		// for the page to settle instead of racing the first paint's covers,
		// fonts and the picks above it.
		cancelSeason();
		cancelSeason = onIdle(() => void loadSeason(now, lang));
		const key = dateKey(now);
		if (key === pickedFor) return;
		pickedFor = key;
		const next = await loadTodayPicks(now, lang);
		if (key !== pickedFor) return;
		dateLabel = longDate(now, lang);
		day = now;
		picks = next;
	}

	let cancelSeason = () => {};
	onMount(() => {
		const stop = watchToday((now) => void loadToday(now));
		return () => {
			cancelSeason();
			stop();
		};
	});

	// The verse leads the card, across its width (homepage beauty #2): it is
	// the day's one line to read, and in a column of its own beside two short
	// ones it left the card lopsided. Under it, a tile each for the chapter,
	// the reading and the sermon, each with its picture: the Bible, the
	// reading's cover, the preacher's face.
	// Three across only from lg: on an upright tablet each had 180px, which cut
	// the titles short. Two still fit from md.
	const columns = $derived(
		picks ? [picks.chapter, picks.reading, picks.sermon].filter(Boolean).length : 3
	);
	// Static class names, so Tailwind sees each one.
	const GRID = ['', '', 'md:grid-cols-2', 'lg:grid-cols-3'];
</script>

{#if !picks || columns || picks.verse}
	<section id="today" class="page-col px-5 pt-8 sm:pt-14" aria-busy={!picks} style:scroll-margin-top="var(--pinned-offset, 4rem)">
		<div class="rounded-2xl border border-border bg-surface px-5 py-6 sm:px-8 sm:py-7" style:background={tint || null}>
			{#if picks}
				<SectionHeader
					title={t('home.todayTitle')}
					subtitle={dateLabel}
					href={picks.reading ? localizeHref('/today') : ''}
					linkText={t('daily.seeAll')}
				/>
				{#if picks.verse}
					{@const v = picks.verse}
					<!-- Not a link: in English its words are the OWB's, elsewhere
					     another devotional's than the reading beside it, so no one
					     page stands for it. Whole, never clamped (design review
					     2026-11, #7): an ellipsis through a verse cuts off its point. -->
					<figure class="verse-lead" class:alone={!columns}>
						<span class="eyebrow block text-accent">{t('home.todayVerse')}</span>
						<!-- Drawn, not a ◆ glyph: a glyph takes each script's fallback font. -->
						<svg class="ornament" viewBox="0 0 8 8" width="8" height="8" aria-hidden="true"><path d="M4 0 8 4 4 8 0 4z" fill="currentColor" /></svg>
						<blockquote class="verse m-0" lang={v.lang} dir="auto">{v.text}</blockquote>
						<figcaption class="mt-2 text-small text-muted" lang={v.lang} dir="auto">{v.ref}</figcaption>
					</figure>
				{/if}
				{#if columns}
					<ul role="list" class="tiles m-0 grid list-none p-0 {GRID[columns]}">
						{#if picks.chapter}
							{@const c = picks.chapter}
							<!-- The chapter of the day (#lib/dailyChapter): one Bible
							     chapter everyone reads today, titled in the page's
							     language: only where the Bible is (`bibleIn`). -->
							<li class="col">
								<a class="today-link tile" href={localizeHref(c.href)}>
									<span class="pic bible" aria-hidden="true"><Icon name="book" size={22} /></span>
									<span class="min-w-0">
										<span class="eyebrow block text-accent">{t('home.todayChapter')}</span>
										<span class="title mt-1 block text-h3">{c.title}</span>
										{#if c.word_count}
											<span class="block text-small text-muted">{readingTime(c.word_count)}</span>
										{/if}
									</span>
								</a>
							</li>
						{/if}
						{#if picks.reading}
							{@const r = picks.reading}
							<li class="col">
								<a class="today-link tile" href={localizeHref(`/today/${r.book.slug}/`)}>
									<span class="pic cover" aria-hidden="true"><BookCover book={r.book} thumb rounded="rounded-sm" /></span>
									<span class="min-w-0">
										<span class="eyebrow block text-accent">{t('home.todayReading')}</span>
										<span class="title mt-1 line-clamp-2 text-h3" lang={contentLang(r.book.language)} dir="auto">{r.heading || r.book.title}</span>
										<span class="line-clamp-2 text-small text-muted" lang={contentLang(r.book.language)} dir="auto"
											>{r.heading ? `${r.book.title} · ${r.book.author.name}` : r.book.author.name}</span
										>
									</span>
								</a>
							</li>
						{/if}
						{#if picks.sermon}
							{@const s = picks.sermon}
							<li class="col">
								<a class="today-link tile" href={localizeHref(`/sermons/${s.slug}`)}>
									<Portrait
										slug={s.author.slug}
										name={s.author.name}
										url={s.author.photo_url}
										px={56}
										decorative
										class="pic face"
									/>
									<span class="min-w-0">
										<span class="eyebrow block text-accent">{t('home.sermonOfDay')}</span>
										<span class="title mt-1 line-clamp-2 text-h3" dir="auto">{s.title}</span>
										<span class="line-clamp-2 text-small text-muted"
											>{s.author.name} · {readingTime(s.word_count)}</span
										>
									</span>
								</a>
							</li>
						{/if}
					</ul>
				{/if}
				{#if calendar || candle || lent}
					<!-- The season's row: the wreath (one more candle each Sunday of
					     Advent) or the forty-day ring of Lent, its line, and the
					     season's door calendar where the language has one. -->
					<div class="calendar-row mt-6 flex flex-wrap items-center gap-x-4 gap-y-2">
						{#if candle || lent}
							<span class="flex items-center gap-3">
								<SeasonMark lit={candles} lentDay={lent} />
								<span class="season-line text-small"
									>{candle ? t(`wreath.${candle}`) : t('lentRing.day').replace('%n%', String(lent))}</span
								>
							</span>
						{/if}
						{#if calendar}
							<a class="calendar-link text-small font-semibold text-accent" href="{localizeHref('/today')}#calendar"
								>{t(calendarKeys(calendar.window.season, tradition).title)} · {t(
									calendar.today ? 'calendar.openToday' : 'calendar.seeDoors'
								)} <Arrow /></a
							>
						{/if}
					</div>
				{/if}
			{:else}
				<!-- The card's shape while the day is picked: the header's two lines,
				     the verse's lines, then three tiles of the same height as the
				     real ones. -->
				<div aria-hidden="true">
					<div class="mb-6">
						<div class="skeleton h-8 w-28 rounded-md"></div>
						<div class="skeleton mt-2 h-4 w-44 rounded"></div>
					</div>
					<div class="verse-lead">
						<div class="skeleton mx-auto h-3 w-24 rounded"></div>
						<div class="skeleton mx-auto mt-4 h-6 w-4/5 max-w-xl rounded"></div>
						<div class="skeleton mx-auto mt-2 h-6 w-3/5 max-w-md rounded"></div>
						<div class="skeleton mx-auto mt-3 h-4 w-28 rounded"></div>
					</div>
					<div class="tiles grid {GRID[3]}">
						{#each [0, 1, 2] as i (i)}
							<div class="col tile">
								<div class="skeleton pic shrink-0 rounded-md"></div>
								<div class="min-w-0 flex-1">
									<div class="skeleton h-3 w-24 rounded"></div>
									<div class="skeleton mt-3 h-6 w-3/4 rounded"></div>
									<div class="skeleton mt-2 h-4 w-32 rounded"></div>
								</div>
							</div>
						{/each}
					</div>
				</div>
			{/if}
		</div>
	</section>
{/if}

<style>
	/* The verse across the card's head, centred under a small lozenge in the
	   ornament gold, the tiles under a hairline (homepage beauty #2). Its floor
	   is two lines of verse and the reference, which the skeleton holds; a
	   longer verse, shown whole, grows the card. */
	.verse-lead {
		margin: 0.25rem 0 0;
		padding-block-end: 1.5rem;
		border-block-end: 1px solid var(--border);
		text-align: center;
		min-height: 9.5rem;
	}
	.verse-lead.alone {
		border-block-end: 0;
		padding-block-end: 0;
	}
	.ornament {
		display: block;
		margin: 0.6rem auto 0.5rem;
		color: var(--ornament);
	}
	/* The verse is read, not scanned: the display face, book weight, a size
	   up from body. No italic — Arabic, Amharic and Hindi have none, and a
	   browser would slant them. */
	.verse {
		max-width: 36ch;
		margin-inline: auto;
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-weight: 400;
		line-height: 1.4;
		text-wrap: balance;
	}
	/* The tiles: a picture at the start, the words beside it. Parted by a
	   hairline above each one after the first while they stack, beside it once
	   they sit in a row. */
	.tiles {
		padding-block-start: 1.25rem;
	}
	.tile {
		display: flex;
		align-items: center;
		gap: 0.875rem;
	}
	/* No display here: a flex item is a block already, and Portrait's initials
	   fallback keeps its own flex centring. */
	.tile :global(.pic) {
		flex: none;
		width: 3.25rem;
		height: 3.25rem;
	}
	.tile .pic.cover {
		width: 2.75rem;
		height: auto;
	}
	.tile :global(.pic.face) {
		border-radius: var(--radius-pill);
		object-fit: cover;
	}
	.pic.bible {
		display: grid;
		place-items: center;
		border-radius: var(--radius-pill);
		background: var(--color-accent-soft);
		color: var(--color-accent);
	}
	.tiles > .col + .col {
		margin-block-start: 1rem;
		padding-block-start: 1rem;
		border-block-start: 1px solid var(--border);
	}
	@media (min-width: 64rem) {
		.tiles > .col + .col {
			margin-block-start: 0;
			padding-block-start: 0;
			border-block-start: 0;
			margin-inline-start: 1.5rem;
			padding-inline-start: 1.5rem;
			border-inline-start: 1px solid var(--border);
		}
	}
	/* Two tiles sit side by side from md, three from lg (GRID). */
	@media (min-width: 48rem) {
		.tiles > .col:first-child:nth-last-child(2) + .col {
			margin-block-start: 0;
			padding-block-start: 0;
			border-block-start: 0;
			margin-inline-start: 1.5rem;
			padding-inline-start: 1.5rem;
			border-inline-start: 1px solid var(--border);
		}
	}
	/* A column is a link with no ground of its own, so it hovers the way the
	   Eight-for-today rows do: the title turns to accent, on hover and keyboard
	   focus alike. */
	.today-link {
		height: 100%;
		color: var(--color-text);
		text-decoration: none;
	}
	.title {
		font-family: var(--font-display);
		font-weight: 500;
		text-wrap: balance;
		transition: color var(--duration-fast);
	}
	/* The season's calendar, under the columns: a hairline, then the link. */
	.calendar-row {
		padding-block-start: 1rem;
		border-block-start: 1px solid var(--border);
	}
	.calendar-link {
		text-decoration: none;
	}
	/* After the mark: the candle's name, in the display face. */
	.season-line {
		font-family: var(--font-display);
		color: var(--color-text);
	}
	/* With the wreath beside it, the calendar's link takes the row's end. */
	.calendar-row > .calendar-link:not(:first-child) {
		margin-inline-start: auto;
	}
	.today-link:hover .title,
	.today-link:focus-visible .title {
		color: var(--color-accent);
	}
</style>
