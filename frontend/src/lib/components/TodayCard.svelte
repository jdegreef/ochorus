<script lang="ts">
	import { onMount } from 'svelte';
	import { watchToday } from '$lib/today';
	import { dateKey } from '$lib/dailyDate';
	import { loadTodayPicks, type TodayPicks } from '$lib/todayPicks';
	import { getLang } from '$lib/lang.svelte';
	import { contentLang, readingTime } from '$lib/reading';
	import { i18n } from '$lib/i18n.svelte';
	import { localizeHref } from '$lib/href';
	import { churchCalendar } from '$lib/churchCalendar.svelte';
	import { calendarKeys, loadCalendar, type Calendar } from '$lib/seasonCalendar';
	import { candleOf, lentDay as lentDayOf, wreathCandles } from '$lib/seasonMarks';
	import { liturgicalSeason, SEASON_COLOUR } from '$lib/liturgical';
	import SectionHeader from '$lib/components/SectionHeader.svelte';
	import SeasonMark from '$lib/components/SeasonMark.svelte';
	import Arrow from '$lib/components/Arrow.svelte';

	const t = i18n.t;

	/**
	 * Today (design #20): the day's verse, the devotional reading for this date
	 * and the sermon of the day, as three short columns in one quiet card
	 * (stacked on a phone), with a link to /today.
	 *
	 * The verse and the reading come from the dated devotionals' shelf — the
	 * one /today and DailyShelf draw — so outside English the verse is in the
	 * reader's language and Bible. English Scripture is the Open Word Bible
	 * (CLAUDE.md), so in English the shelf only supplies the day's references:
	 * the first one the Scripture API knows is shown in the OWB's words, tagged
	 * OWB. The sermon is SermonOfTheDay's pick (`pickDailySermon`). The three
	 * are fetched and chosen by $lib/todayPicks, shared with every other place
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
			: `color-mix(in srgb, var(--season-${SEASON_COLOUR[season] === 'white' ? 'white' : 'violet'}) ${SEASON_COLOUR[season] === 'white' ? 22 : 9}%, var(--color-surface))`
	);
	/** In Advent or Lent: the season's calendar ($lib/seasonCalendar), for the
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
		void loadSeason(now, lang);
		const key = dateKey(now);
		if (key === pickedFor) return;
		pickedFor = key;
		const next = await loadTodayPicks(now, lang);
		if (key !== pickedFor) return;
		dateLabel = now.toLocaleDateString(lang, { weekday: 'long', day: 'numeric', month: 'long' });
		day = now;
		picks = next;
	}

	onMount(() => watchToday((now) => void loadToday(now)));

	// The verse and the chapter of the day share a column: the chapter is where
	// the verse leads, so either one keeps it.
	const columns = $derived(
		picks ? [picks.verse || picks.chapter, picks.reading, picks.sermon].filter(Boolean).length : 3
	);
	// Static class names, so Tailwind sees each one.
	const GRID = ['', '', 'md:grid-cols-2', 'md:grid-cols-3'];
</script>

{#if !picks || columns}
	<section id="today" class="page-col px-5 pt-8 sm:pt-14" aria-busy={!picks} style:scroll-margin-top="var(--pinned-offset, 4rem)">
		<div class="rounded-2xl border border-border bg-surface px-5 py-6 sm:px-8 sm:py-7" style:background={tint || null}>
			{#if picks}
				<SectionHeader
					title={t('home.todayTitle')}
					subtitle={dateLabel}
					href={picks.reading ? localizeHref('/today') : ''}
					linkText={t('daily.seeAll')}
				/>
				<ul role="list" class="m-0 grid list-none p-0 {GRID[columns]}">
					{#if picks.verse || picks.chapter}
						<li class="col">
							{#if picks.verse}
								{@const v = picks.verse}
								<!-- Not a link: in English its words are the OWB's, elsewhere
								     another devotional's than the reading beside it, so no one
								     page stands for it. -->
								<span class="eyebrow block text-accent">{t('home.todayVerse')}</span>
								<!-- Whole, never clamped (design review 2026-11, #7): an ellipsis
								     through a verse cuts off its point, and once it ran
								     "…at the time Jesus…". -->
								<span class="title verse mt-2 block text-body" lang={v.lang} dir="auto">{v.text}</span>
								<span class="mt-2 block text-small text-muted" lang={v.lang} dir="auto">{v.ref}</span>
							{/if}
							{#if picks.chapter}
								{@const c = picks.chapter}
								<!-- The chapter of the day ($lib/dailyChapter): one Bible
								     chapter everyone reads today, under the verse, titled in
								     the page's language: only where the Bible is (`bibleIn`). -->
								<a class="today-link chapter" class:after-verse={picks.verse} href={localizeHref(c.href)}>
									<span class="eyebrow block text-accent">{t('home.todayChapter')}</span>
									<span class="title mt-1 block text-body font-semibold">{c.title}
										<Arrow /></span
									>
									{#if c.word_count}
										<span class="block text-small text-muted">{readingTime(c.word_count)}</span>
									{/if}
								</a>
							{/if}
						</li>
					{/if}
					{#if picks.reading}
						{@const r = picks.reading}
						<li class="col">
							<a class="today-link" href={localizeHref(`/today/${r.book.slug}/`)}>
								<span class="eyebrow block text-accent">{t('home.todayReading')}</span>
								<span class="title mt-2 line-clamp-2 text-h3" lang={contentLang(r.book.language)} dir="auto">{r.heading || r.book.title}</span>
								<span class="mt-2 line-clamp-2 text-small text-muted" lang={contentLang(r.book.language)} dir="auto"
									>{r.heading ? `${r.book.title} · ${r.book.author.name}` : r.book.author.name}</span
								>
							</a>
						</li>
					{/if}
					{#if picks.sermon}
						{@const s = picks.sermon}
						<li class="col">
							<a class="today-link" href={localizeHref(`/sermons/${s.slug}`)}>
								<span class="eyebrow block text-accent">{t('home.sermonOfDay')}</span>
								<span class="title mt-2 line-clamp-2 text-h3" dir="auto">{s.title}</span>
								<span class="mt-2 line-clamp-2 text-small text-muted"
									>{s.author.name} · {readingTime(s.word_count)}</span
								>
							</a>
						</li>
					{/if}
				</ul>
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
				     then three columns of the same height as the real ones. -->
				<div aria-hidden="true">
					<div class="mb-6">
						<div class="skeleton h-8 w-28 rounded-md"></div>
						<div class="skeleton mt-2 h-4 w-44 rounded"></div>
					</div>
					<div class="grid {GRID[3]}">
						{#each [0, 1, 2] as i (i)}
							<div class="col">
								<div class="skeleton h-3 w-24 rounded"></div>
								<div class="skeleton mt-3 h-6 w-3/4 rounded"></div>
								<div class="skeleton mt-3 h-4 w-32 rounded"></div>
							</div>
						{/each}
					</div>
				</div>
			{/if}
		</div>
	</section>
{/if}

<style>
	/* Columns parted by a hairline: above each one after the first while they
	   stack, beside it once they sit in a row. In a row the floor is a typical
	   verse column's (eyebrow, three lines of verse, the reference), so the
	   skeleton holds that box; a longer verse, shown whole, grows the card. Stacked, it
	   is a typical column's (eyebrow, a one-line title, the byline), which the
	   skeleton's bars fit inside, rather than leave a gap under every short
	   one: a two-line title on a phone still grows the card a line. */
	.col {
		min-height: 6.5rem;
	}
	.col + .col {
		margin-block-start: 1.25rem;
		padding-block-start: 1.25rem;
		border-block-start: 1px solid var(--border);
	}
	@media (min-width: 48rem) {
		.col {
			min-height: 8.5rem;
		}
		.col + .col {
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
		display: block;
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
	/* The verse is read, not scanned: body size, book weight. No italic —
	   Arabic, Amharic and Hindi have none, and a browser would slant them. */
	.verse {
		font-weight: 400;
	}
	/* The chapter of the day under the verse: a short hairline between them, so
	   it reads as the verse's next step, not a fourth column. */
	.chapter.after-verse {
		height: auto;
		margin-block-start: 1rem;
		padding-block-start: 0.85rem;
		border-block-start: 1px solid var(--border);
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
