<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import BookCard from '#lib/components/BookCard.svelte';
	import BookCover from '#lib/components/BookCover.svelte';
	import ForInvite from '#lib/components/ForInvite.svelte';
	import GiftSheet from '#lib/components/GiftSheet.svelte';
	import HardDay from '#lib/components/HardDay.svelte';
	import HoldVerses from '#lib/components/HoldVerses.svelte';
	import NewLifeCounter from '#lib/components/NewLifeCounter.svelte';
	import SenderLink from '#lib/components/SenderLink.svelte';
	import { newLife, senderFrom } from '#lib/newFaithLife.svelte.ts';
	import Icon, { type IconName } from '#lib/components/Icon.svelte';
	import PersonCard from '#lib/components/PersonCard.svelte';
	import PlanShelfCard from '#lib/components/PlanShelfCard.svelte';
	import QandA from '#lib/components/QandA.svelte';
	import Seo from '#lib/components/Seo.svelte';
	import SermonCard from '#lib/components/SermonCard.svelte';
	import WordCards from '#lib/components/WordCards.svelte';
	import SectionBar from '#lib/components/SectionBar.svelte';
	import { scrollEdges } from '#lib/actions/scrollEdges.ts';
	import { onMount } from 'svelte';
	import { track } from '#lib/analytics.ts';
	import { planProgress } from '#lib/planProgress.svelte.ts';
	import NewFaithSteps from '#lib/components/NewFaithSteps.svelte';
	import { BIBLE_STORY_PATH, bibleChapterOrder, bibleIn, passageHref } from '#lib/bible.ts';
	import { bibleStartPath } from '#lib/bibleStart.ts';
	import { BIBLE_STEP } from '#lib/newFaithSteps.ts';
	import { HOLD_VERSES, truthVerses } from '#lib/newFaithVerses.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { FOR_LOCALES, forPath } from '#lib/forLinks.ts';
	import { localizeHref } from '#lib/href.ts';
	import { planMinutesPerDay, readingTime } from '#lib/reading.ts';
	import { bookChapterPath } from '#lib/reading-schema.ts';
	import {
		BIBLE_START,
		NEW_FAITH_EVENT,
		NEW_FAITH_LOCALES,
		NEW_FAITH_PATH,
		chapterMinutes,
		giftChoices,
		shareMessage,
		tonightState,
		verseForDay
	} from '#lib/newFaith.ts';
	import { hreflangExact, jsonLd, pickQa } from '#lib/seo.ts';

	/**
	 * New to the Faith (#lib/newFaith): the page a pastor or friend sends to
	 * someone who has just come to Christ. A Utility/prose page by its anatomy
	 * (the welcome page is its model: a letter, one book to start, a first
	 * step), then the library's new-believer material in the order a beginner
	 * needs it, in four chapters a sticky bar jumps between: Tonight (the
	 * welcome, one thing to do, what is true of them now), This week (the
	 * first seven days, their questions, church, the daily habits), This month
	 * (the Bible, the words, the verses, three books) and For life (sermons,
	 * lives, friends, more plans, and passing the page on).
	 *
	 * Its words are the page's own (#lib/newFaithCopy, one file per language);
	 * every section shows what this language has and is left out when it has
	 * nothing (no English fallback).
	 */
	let { data } = $props();

	const c = $derived(data.copy);
	const lang = $derived(data.lang);
	const first = $derived(data.ladder[0]?.book ?? null);
	const firstMinutes = $derived(first ? chapterMinutes(first) : 0);
	const planHref = $derived(data.plan ? localizeHref(`/plans/${data.plan.slug}`) : null);
	const path = `${NEW_FAITH_PATH}/`;
	const pageUrl = $derived(`${SITE_URL}${localizeHref(path)}`);
	const invite = $derived(shareMessage(c, pageUrl));
	const qa = $derived(pickQa(c.questions, []));
	const words = $derived(data.words);
	const leaders = $derived(
		(FOR_LOCALES as readonly string[]).includes(lang)
			? forPath('new-believers', lang as (typeof FOR_LOCALES)[number])
			: null
	);
	const report = (action: string) => track(NEW_FAITH_EVENT, { action });
	const gifts = $derived(giftChoices(data.ladder));
	let giving = $state(false);
	const articleHref = (a: { slug: string }) => localizeHref(`/articles/${a.slug}/`);
	const firstHref = $derived(first ? localizeHref(bookChapterPath(first.slug, 1, false)) : null);

	/** Where each first-week step leads (`NewFaithSteps`). */
	const stepHrefs = $derived({
		plan: planHref ?? undefined,
		book: firstHref ?? undefined,
		pray: data.pray ? articleHref(data.pray) : undefined,
		bible: bibleIn(lang)
			? localizeHref(bookChapterPath(BIBLE_STEP, bibleChapterOrder(1), false))
			: undefined,
		word: words.length ? '#nf-words' : undefined,
		tell: data.tell ? articleHref(data.tell) : undefined,
		church: data.church[0] ? articleHref(data.church[0]) : undefined
	});

	/** The daily habits, each with the page it leads to where the language has one. */
	type Habit = {
		key: 'read' | 'pray' | 'tell';
		icon: IconName;
		href: string | null;
		label?: string;
	};
	const daily: Habit[] = $derived([
		{ key: 'read', icon: 'book', href: planHref, label: data.plan?.title },
		{ key: 'pray', icon: 'heart', href: data.pray && articleHref(data.pray), label: data.pray?.h1 },
		{ key: 'tell', icon: 'users', href: data.tell && articleHref(data.tell), label: data.tell?.h1 }
	]);

	const pageLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'WebPage',
			name: c.seoTitle,
			description: c.seoDescription,
			url: pageUrl,
			inLanguage: lang,
			isPartOf: { '@type': 'WebSite', name: 'Ochorus', url: SITE_URL },
			isAccessibleForFree: true
		})
	);

	/** The plan's progress on this device, read once mounted (the
	 *  prerendered page is everyone's first evening) and on every change. */
	let mounted = $state(false);
	onMount(() => {
		newLife.load();
		// A friend's link (`?from=Sarah&note=…`): keep who sent it, so the page
		// greets them now and on every return, and a milestone card can go
		// back to them.
		const from = senderFrom(location.search);
		if (from) newLife.setSender(from);
		mounted = true;
	});
	const sender = $derived(mounted ? (newLife.state.sender ?? null) : null);
	let hardOpen = $state(false);
	const openHard = (from: string) => {
		hardOpen = true;
		report(`hard-day-open-${from}`);
	};
	const tonight = $derived(
		mounted && data.plan
			? tonightState(
					data.plan,
					planProgress.isStarted(data.plan.slug),
					planProgress.doneDays(data.plan.slug)
				)
			: ({ kind: 'start' } as const)
	);
	const tonightMinutes = $derived(data.plan ? planMinutesPerDay(data.plan) : 0);
	const dayOne = $derived(data.plan?.day_one?.chapter_title ?? '');
	/** The day's verse once the plan has begun (where the page has the ten). */
	const todayVerse = $derived(
		tonight.kind === 'back' && c.verses ? verseForDay(HOLD_VERSES, tonight.day) : null
	);
	const nth = (s: string, n: number) => s.replaceAll('%n%', String(n));

	/** "Three things that are true of you now": the language's own words,
	 *  with the verse itself where the page has the ten (English). */
	const truths = $derived(
		c.truths.items.map(([line, ref], i) => {
			const v = c.verses ? truthVerses()[i] : null;
			const href = v && passageHref(v);
			return { line, ref, text: v?.text ?? null, href: href ? localizeHref(href) : null };
		})
	);

	/** The four chapters, and the sticky bar over them. */
	const chapters = $derived([
		{ id: 'tonight', label: c.chapters.tonight },
		{ id: 'this-week', label: c.chapters.week },
		{ id: 'this-month', label: c.chapters.month },
		{ id: 'for-life', label: c.chapters.life }
	]);

	/** The questions area's tabs: each shows where the language has it. */
	type QTab = 'order' | 'struggling' | 'quick';
	const qTabs = $derived(
		(
			[
				['order', data.path.length > 0],
				['struggling', data.asking.length > 0],
				['quick', qa.items.length > 0]
			] as const
		)
			.filter(([, has]) => has)
			.map(([k]) => k as QTab)
	);
	let qTab = $state<QTab | null>(null);
	const qShown = $derived(qTab && qTabs.includes(qTab) ? qTab : (qTabs[0] ?? null));
	// A link to one of the answers (#questions, #q-3) opens their tab.
	onMount(() => {
		const open = () => {
			if (/^#(questions|q-\d+)$/.test(location.hash)) qTab = 'quick';
		};
		open();
		window.addEventListener('hashchange', open);
		return () => window.removeEventListener('hashchange', open);
	});
	function qKey(e: KeyboardEvent, at: number) {
		const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
		if (!step) return;
		e.preventDefault();
		// Arabic is right to left: the arrow that points onward moves onward.
		const dir = getComputedStyle(e.currentTarget as Element).direction === 'rtl' ? -step : step;
		const next = qTabs[(at + dir + qTabs.length) % qTabs.length];
		qTab = next;
		document.getElementById(`nf-tab-${next}`)?.focus();
	}
</script>

<Seo
	title="{c.seoTitle} — Ochorus"
	description={c.seoDescription}
	canonical={pageUrl}
	hreflang={hreflangExact(path, [...NEW_FAITH_LOCALES])}
	structuredData={[pageLd, ...(qa.ld ? [qa.ld] : [])]}
	ogImage={`${SITE_URL}/og/new.png`}
	ogImageAlt={c.title}
	ogImageWidth={1200}
	ogImageHeight={630}
/>

<div
	class="page-col px-5 py-10"
	{lang}
	style="--pinned-offset: calc(var(--appnav-h, 4rem) + var(--section-bar-h, 0px))"
>
	<!-- ── Tonight ─────────────────────────────────────────────────────────
	     The welcome on a morning ground, then the one thing to do tonight
	     beside what is already true of them, then the two worries a first
	     evening has: "do I feel right?" and "what must I know?". -->
	<section id="tonight" class="jump-anchor" aria-labelledby="nf-title">
		{#if sender}
			<!-- Their friend's words, as text: the link carries them (newFaithLife). -->
			<div class="sentby mb-4 rounded-card" role="note">
				<span class="avatar" aria-hidden="true">{[...sender.name][0]?.toUpperCase()}</span>
				<span class="min-w-0">
					<span class="block font-semibold">{c.sender.banner.replace('%name%', sender.name)}</span>
					{#if sender.note}<span class="block font-display italic">“{sender.note}”</span>{/if}
				</span>
			</div>
		{/if}
		<div class="dawn rounded-card">
			<svg class="sun" viewBox="0 0 320 320" aria-hidden="true" focusable="false">
				<circle cx="160" cy="190" r="74" class="sun-disc" />
				<circle cx="160" cy="190" r="112" class="sun-ring" />
				<circle cx="160" cy="190" r="150" class="sun-ring faint" />
				<g class="sun-rays">
					<line x1="160" y1="20" x2="160" y2="56" />
					<line x1="40" y1="74" x2="66" y2="100" />
					<line x1="280" y1="74" x2="254" y2="100" />
				</g>
				<path d="M0 240 Q80 214 160 232 T320 226 V320 H0Z" class="sun-hill" />
			</svg>
			<div class="dawn-text">
				<p class="eyebrow text-gold-ink">{c.eyebrow}</p>
				<h1
					id="nf-title"
					class="mt-2 text-balance font-display text-h1 font-semibold leading-tight"
				>
					{c.title}
				</h1>
				<div class="letter font-display text-body">
					{#each c.letter as p (p)}<p>{p}</p>{/each}
				</div>
				{#if c.signoff}
					<p class="signoff font-display">
						“{c.signoff.text}”
						<span class="whitespace-nowrap not-italic text-small text-muted">
							{c.signoff.ref} · {c.signoff.version}
						</span>
					</p>
				{/if}
				<div class="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2">
					<p class="flex items-center gap-2 text-small text-muted">
						<Icon name="check" size={16} class="shrink-0 text-accent" />{c.free}
					</p>
					<a class="text-small" href="#share" onclick={() => report('share-jump')}>
						<Icon name="share" size={14} class="inline align-[-2px]" />
						{c.share}
					</a>
				</div>
			</div>
		</div>

		<div class="tonight-row mt-6">
			<div class="grid min-w-0 gap-5">
				<div class="tonight rounded-card border border-border bg-surface">
					{#if tonight.kind === 'back'}
						<p class="eyebrow text-accent">{c.chapters.tonight}</p>
						<h2 class="mt-1 font-display text-h3 font-semibold">
							{nth(c.welcomeBack.title, tonight.day)}
						</h2>
						<p class="mt-2 text-body text-muted">{c.welcomeBack.body}</p>
						{#if todayVerse && c.verses}
							<figure class="today mt-4">
								<figcaption class="eyebrow text-gold-ink">{c.verses.today}</figcaption>
								<blockquote class="mt-1 font-display text-body">{todayVerse.text}</blockquote>
								<p class="mt-1 text-small text-muted">
									{todayVerse.reference} · {c.verses.version}
								</p>
							</figure>
						{/if}
						{#if planHref}
							<a
								class="btn btn-primary mt-4 hover:no-underline"
								href={planHref}
								onclick={() => report('continue-plan')}
							>
								{nth(c.welcomeBack.button, tonight.day)}
							</a>
						{/if}
					{:else if tonight.kind === 'done'}
						<h2 class="font-display text-h3 font-semibold">{c.welcomeBack.doneTitle}</h2>
						<a
							class="btn btn-primary mt-4 hover:no-underline"
							href="#for-life"
							onclick={() => report('plan-done-next')}
						>
							{c.welcomeBack.doneButton}
						</a>
					{:else}
						<p class="eyebrow text-gold-ink">
							{c.tonight.eyebrow}{#if tonightMinutes}<span class="sep" aria-hidden="true">
									{' · '}
								</span>{c.tonight.minutes.replace('%m%', String(tonightMinutes))}{/if}
						</p>
						{#if dayOne}
							<h2 class="mt-1 font-display text-h3 font-semibold">
								{c.tonight.day.replace('%t%', dayOne)}
							</h2>
						{/if}
						<ol class="tonight-steps mt-3">
							{#each c.tonight.items as item, i (item)}
								<li><span class="n" aria-hidden="true">{i + 1}</span>{item}</li>
							{/each}
						</ol>
						{#if planHref}
							<a
								class="btn btn-primary mt-5 hover:no-underline"
								href={planHref}
								onclick={() => report('start-plan')}
							>
								{c.startPlan}
							</a>
						{/if}
						{#if data.plan}
							<p class="mt-3 text-small text-muted">
								{c.planMeta.replace('%n%', String(data.plan.day_count))}
							</p>
						{/if}
					{/if}
				</div>
				<NewLifeCounter
					copy={c.newLife}
					{lang}
					verse={c.signoff ? { text: c.signoff.text, ref: c.signoff.ref } : undefined}
					onaction={report}
				/>
			</div>

			<section class="truths" aria-labelledby="nf-truths">
				<h2 id="nf-truths" class="font-display text-h3 font-semibold">{c.truths.heading}</h2>
				<p class="mt-1 text-small text-muted">{c.truths.note}</p>
				<ul class="mt-4 grid gap-3">
					{#each truths as t (t.ref)}
						<li class="truth">
							<Icon name="check" size={18} class="mt-1 shrink-0 text-gold-ink" />
							<span class="min-w-0">
								<span class="block text-body font-semibold">{t.line}</span>
								{#if t.text}<span class="block font-display text-small text-muted">
										{t.text}
									</span>{/if}
								{#if t.href}
									<a class="text-small" href={t.href} onclick={() => report('truth-open')}>
										{t.ref}
									</a>
								{:else}
									<span class="text-small text-muted">{t.ref}</span>
								{/if}
							</span>
						</li>
					{/each}
				</ul>
				<button type="button" class="btn btn-ghost btn-sm mt-5" onclick={() => openHard('truths')}>
					<Icon name="heart" size={15} />
					{c.hardDay.button}
				</button>
			</section>
		</div>

		<div class="calm mt-10">
			<section aria-labelledby="nf-feel">
				<h2 id="nf-feel" class="font-display text-h3 font-semibold">{c.feelings.heading}</h2>
				<p class="mt-2 text-body text-muted">{c.feelings.body}</p>
			</section>
			<section aria-labelledby="nf-notyet">
				<h2 id="nf-notyet" class="font-display text-h3 font-semibold">{c.notYet.heading}</h2>
				<ul class="notyet mt-2">
					{#each c.notYet.items as item (item)}<li>{item}</li>{/each}
				</ul>
			</section>
		</div>
	</section>

	<SectionBar
		class="mt-12"
		sections={chapters}
		label={c.chapters.label}
		onjump={(id) => report(`jump-${id}`)}
	>
		{#snippet end()}
			<button
				type="button"
				class="hard-pill me-2"
				aria-label={c.hardDay.button}
				title={c.hardDay.button}
				onclick={() => openHard('bar')}
			>
				<Icon name="heart" size={16} />
			</button>
			{#if tonight.kind === 'back' && planHref}
				<a
					class="continue whitespace-nowrap text-small font-semibold hover:no-underline"
					href={planHref}
					onclick={() => report('continue-bar')}
				>
					{nth(c.welcomeBack.bar, tonight.day)}
				</a>
			{/if}
		{/snippet}
	</SectionBar>

	<!-- ── This week ─────────────────────────────────────────────────────── -->
	<section id="this-week" class="chapter jump-anchor" aria-labelledby="nf-ch-week">
		<p id="nf-ch-week" class="chapter-mark">
			<span class="chapter-n" aria-hidden="true">2</span>{c.chapters.week}
		</p>

		<div class="week-start">
			<NewFaithSteps
				words={c.steps}
				planSlug={data.plan?.slug ?? null}
				firstBook={first?.slug ?? null}
				hrefs={stepHrefs}
				url={pageUrl}
				onaction={report}
			/>
			{#if first}
				<div class="first rounded-card border border-border bg-surface">
					<a
						class="first-cover"
						href={firstHref}
						tabindex="-1"
						aria-hidden="true"
						onclick={() => report('first-book')}
					>
						<BookCover book={first} />
					</a>
					<div class="min-w-0">
						<p class="eyebrow text-gold-ink">{c.firstBookEyebrow}</p>
						<h2 class="mt-1 font-display text-h3 font-semibold" lang={first.language}>
							{first.title}
						</h2>
						<p class="text-small text-muted">{first.author.name}</p>
						<p class="mt-2 text-small">{c.firstBookWhy}</p>
						<a
							class="btn btn-sm mt-3 hover:no-underline"
							href={firstHref}
							onclick={() => report('first-book')}
						>
							{c.readChapterOne}
						</a>
						{#if firstMinutes}
							<p class="mt-2 text-small text-muted">
								{c.chapterMinutes.replace('%m%', String(firstMinutes))}
							</p>
						{/if}
					</div>
				</div>
			{/if}
		</div>

		{#if data.teens}
			<p class="mt-5 text-small">
				{c.teens}
				<a href={localizeHref(`/plans/${data.teens.slug}`)} onclick={() => report('teens-plan')}>
					{data.teens.title}
					<Arrow />
				</a>
			</p>
		{/if}

		{#if qTabs.length}
			<!-- One questions area, three ways in: in order, by how it feels,
			     and the quick answers (the FAQPage's, which stay in the HTML). -->
			<section class="mt-14" aria-labelledby="nf-path">
				<h2 id="nf-path" class="text-h2">{c.pathHeading}</h2>
				<p class="mt-2 max-w-prose text-body text-muted">{c.pathNote}</p>
				{#if qTabs.length > 1}
					<div
						class="qtabs tab-strip mt-5 flex border-b border-border"
						role="tablist"
						aria-label={c.questionTabs.label}
					>
						{#each qTabs as k, i (k)}
							<button
								type="button"
								role="tab"
								id="nf-tab-{k}"
								class="subnav-link"
								class:is-active={qShown === k}
								aria-selected={qShown === k}
								aria-controls="nf-panel-{k}"
								tabindex={qShown === k ? 0 : -1}
								onclick={() => {
									qTab = k;
									report(`questions-${k}`);
								}}
								onkeydown={(e) => qKey(e, i)}
							>
								{c.questionTabs[k]}
							</button>
						{/each}
					</div>
				{/if}

				{#if data.path.length}
					<div
						id="nf-panel-order"
						role={qTabs.length > 1 ? 'tabpanel' : undefined}
						aria-labelledby={qTabs.length > 1 ? 'nf-tab-order' : undefined}
						hidden={qShown !== 'order'}
					>
						<ol class="path mt-6">
							{#each data.path as a, i (a.slug)}
								<li>
									<a
										href={articleHref(a)}
										class="step rounded-card border border-border bg-surface text-inherit hover:no-underline"
										onclick={() => report(`path-${i + 1}`)}
									>
										<span class="num" aria-hidden="true">{i + 1}</span>
										<span class="flex min-w-0 flex-col">
											<span class="eyebrow text-accent">
												{c.pathStep.replace('%n%', String(i + 1))}<span class="sep">
													{' · '}
												</span>{readingTime(a.word_count)}
											</span>
											<span class="text-body font-semibold text-text">{a.h1}</span>
										</span>
									</a>
								</li>
							{/each}
						</ol>
					</div>
				{/if}

				{#if data.asking.length}
					<div
						id="nf-panel-struggling"
						role={qTabs.length > 1 ? 'tabpanel' : undefined}
						aria-labelledby={qTabs.length > 1 ? 'nf-tab-struggling' : undefined}
						hidden={qShown !== 'struggling'}
					>
						<p class="mt-6 max-w-prose text-body text-muted">{c.askingNote}</p>
						<div class="asking mt-4">
							{#each data.asking as g (g.key)}
								<div class="min-w-0">
									<h3 class="font-display text-h3 font-semibold">{c.asking[g.key]}</h3>
									<ul class="mt-2 flex flex-col gap-1.5">
										{#each g.articles as a (a.slug)}
											<li><a href={articleHref(a)} class="text-body">{a.h1}</a></li>
										{/each}
									</ul>
								</div>
							{/each}
						</div>
					</div>
				{/if}

				{#if qa.items.length}
					<div
						id="nf-panel-quick"
						role={qTabs.length > 1 ? 'tabpanel' : undefined}
						aria-labelledby={qTabs.length > 1 ? 'nf-tab-quick' : undefined}
						hidden={qShown !== 'quick'}
					>
						<QandA
							title={c.questionsHeading}
							items={qa.items}
							headingClass="sr-only"
							class="mt-6"
						/>
					</div>
				{/if}
			</section>
		{/if}

		<section class="church mt-14 rounded-card px-6 py-8" aria-labelledby="nf-church">
			<h2 id="nf-church" class="text-h2">{c.churchHeading}</h2>
			<p class="mt-2 max-w-prose text-body">{c.churchBody}</p>
			{#if data.baptism}
				<p class="mt-3 max-w-prose text-body">
					{c.baptism}
					<a class="underline" href={articleHref(data.baptism)} onclick={() => report('baptism')}>
						{data.baptism.h1}
						<Arrow />
					</a>
				</p>
			{/if}
			{#if data.church.length}
				<ul class="mt-4 flex flex-wrap gap-x-6 gap-y-2">
					{#each data.church as a (a.slug)}
						<li>
							<a href={articleHref(a)} class="text-body">{a.h1} <Arrow /></a>
						</li>
					{/each}
				</ul>
			{/if}
		</section>

		<section class="mt-14" aria-labelledby="nf-daily">
			<h2 id="nf-daily" class="text-h2">{c.dailyHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.dailyNote}</p>
			<ul class="daily mt-6">
				{#each daily as d (d.key)}
					<li class="rounded-card border border-border bg-surface p-5">
						<span class="inline-flex items-center gap-2 font-display text-h3 font-semibold">
							<span class="inline-flex text-gold-ink"><Icon name={d.icon} size={22} /></span>{c
								.daily[d.key][0]}
						</span>
						<p class="mt-2 text-body text-muted">{c.daily[d.key][1]}</p>
						{#if d.href}
							<p class="mt-3 text-small">
								<a href={d.href} onclick={() => report(`daily-${d.key}`)}>
									{d.label}
									<Arrow />
								</a>
							</p>
						{/if}
					</li>
				{/each}
			</ul>
		</section>
	</section>

	<!-- ── This month ────────────────────────────────────────────────────── -->
	<section id="this-month" class="chapter jump-anchor" aria-labelledby="nf-ch-month">
		<p id="nf-ch-month" class="chapter-mark">
			<span class="chapter-n" aria-hidden="true">3</span>{c.chapters.month}
		</p>

		<section aria-labelledby="nf-bible">
			<h2 id="nf-bible" class="text-h2">{c.bibleHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.bibleBody}</p>
			<p class="mt-2 max-w-prose text-body text-muted">{c.noBible}</p>
			{#if bibleIn(lang)}
				<div class="mt-4 flex flex-wrap gap-3">
					<a
						class="btn btn-ghost hover:no-underline"
						href={localizeHref(bibleStartPath(BIBLE_START))}
						onclick={() => report('bible-start')}
					>
						<Icon name="scroll" size={16} />
						{c.bibleStart}
					</a>
					<a
						class="btn btn-ghost hover:no-underline"
						href={localizeHref(`${BIBLE_STORY_PATH}/`)}
						onclick={() => report('bible-story')}
					>
						{c.bibleStory}
					</a>
				</div>
			{/if}
		</section>

		{#if words.length}
			<section id="nf-words" class="jump-anchor mt-14" aria-labelledby="nf-words-h">
				<h2 id="nf-words-h" class="text-h2">{c.wordsHeading}</h2>
				<p class="mt-2 max-w-prose text-body text-muted">{c.wordsNote}</p>
				{#if c.cards}
					<WordCards {words} copy={c.cards} startOpen onaction={report} />
					<details class="words-all mt-6">
						<summary class="cursor-pointer text-small font-semibold text-accent">
							{c.wordsAll}
						</summary>
						{@render wordList()}
					</details>
				{:else}
					{@render wordList()}
				{/if}
				<p class="mt-4 text-small">
					<a href={localizeHref('/glossary/')}>{c.wordsMore} <Arrow /></a>
				</p>
			</section>
		{/if}

		{#if c.verses}
			<HoldVerses copy={c.verses} {lang} onaction={report} />
		{/if}

		{#if data.ladder.length > 1}
			<section class="mt-14" aria-labelledby="nf-ladder">
				<h2 id="nf-ladder" class="text-h2">{c.ladderHeading}</h2>
				<p class="mt-2 max-w-prose text-body text-muted">{c.ladderNote}</p>
				<ol class="ladder mt-6">
					{#each data.ladder as rung, i (rung.book.slug)}
						<li class="min-w-0">
							<p class="mb-2 text-eyebrow text-gold-ink">{c.rungs[i]}</p>
							<BookCard book={rung.book} showAuthor showSeries={false} />
							{#if rung.simpler}
								<p class="mt-2 text-small">
									<a href={localizeHref(`/books/${rung.simpler.slug}`)}>{c.simpler} <Arrow /></a>
								</p>
							{/if}
						</li>
					{/each}
				</ol>
			</section>
		{/if}
	</section>

	<!-- ── For life ──────────────────────────────────────────────────────────
	     What comes after the first weeks, as shelves that scroll sideways,
	     then passing the page on and the close. -->
	<section id="for-life" class="chapter jump-anchor" aria-labelledby="nf-ch-life">
		<p id="nf-ch-life" class="chapter-mark">
			<span class="chapter-n" aria-hidden="true">4</span>{c.chapters.life}
		</p>

		{#if data.basics.length}
			<section aria-labelledby="nf-basics">
				<h2 id="nf-basics" class="text-h2">{c.sermonsHeading}</h2>
				<p class="mt-2 max-w-prose text-body text-muted">{c.sermonsNote}</p>
				<div class="sermon-list mt-6">
					{#each data.basics as sermon (sermon.slug)}
						<SermonCard {sermon} showAuthor />
					{/each}
				</div>
			</section>
		{/if}

		{#if data.lives.length}
			<section class="mt-14" aria-labelledby="nf-lives">
				<h2 id="nf-lives" class="text-h2">{c.livesHeading}</h2>
				<p class="mt-2 max-w-prose text-body text-muted">{c.livesNote}</p>
				<div class="shelf cover-rail mt-6 flex gap-5 pb-2" use:scrollEdges>
					{#each data.lives as book (book.slug)}
						<div class="shelf-book"><BookCard {book} showAuthor /></div>
					{/each}
				</div>
			</section>
		{/if}

		{#if data.friends.length}
			<section class="mt-14" aria-labelledby="nf-friends">
				<h2 id="nf-friends" class="text-h2">{c.friendsHeading}</h2>
				<p class="mt-2 max-w-prose text-body text-muted">{c.friendsNote}</p>
				<ul class="shelf cover-rail mt-6 flex gap-3 pb-2" use:scrollEdges>
					{#each data.friends as person (person.slug)}
						<li class="shelf-person"><PersonCard {person} /></li>
					{/each}
				</ul>
			</section>
		{/if}

		{#if data.plans.length}
			<section class="mt-14" aria-labelledby="nf-plans">
				<h2 id="nf-plans" class="text-h2">{c.plansHeading}</h2>
				<p class="mt-2 max-w-prose text-body text-muted">{c.plansNote}</p>
				<div class="shelf cover-rail mt-6 flex items-stretch gap-5 pb-2" use:scrollEdges>
					{#each data.plans as plan (plan.slug)}
						<div class="shelf-plan"><PlanShelfCard {plan} headingLevel={3} /></div>
					{/each}
				</div>
			</section>
		{/if}

		<section id="share" class="jump-anchor mt-14" aria-labelledby="nf-share">
			<h2 id="nf-share" class="text-h2">{c.shareHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.shareBody}</p>
			<div class="mt-6 max-w-2xl">
				<ForInvite
					message={invite}
					subject={c.shareSubject}
					words={c.invite}
					link={pageUrl}
					chrome={c}
					onaction={(a) => report(a.replace('invite-', 'share-'))}
					flyer={{
						eyebrow: c.flyer.eyebrow,
						title: c.flyer.title,
						line: c.flyer.line,
						url: pageUrl,
						scan: c.flyer.scan,
						free: c.flyer.free,
						qrLabel: c.flyer.title
					}}
				/>
			</div>
			<div class="mt-6 max-w-2xl">
				<SenderLink copy={c.sender} {pageUrl} onaction={report} />
			</div>
			{#if gifts.length}
				<div class="give mt-6 max-w-2xl rounded-card border border-border bg-surface">
					<div class="min-w-0">
						<h3 class="font-display text-h3 font-semibold">{c.gift.heading}</h3>
						<p class="mt-1 text-small text-muted">{c.gift.body}</p>
					</div>
					<button
						type="button"
						class="btn btn-ghost"
						aria-haspopup="dialog"
						onclick={() => {
							giving = true;
							report('gift-open');
						}}
					>
						<Icon name="gift" size={16} />
						{c.gift.button}
					</button>
				</div>
				{#if giving}
					<GiftSheet
						choices={gifts}
						language={lang}
						heading={c.gift.heading}
						intro={c.gift.body}
						chooseLabel={c.gift.choose}
						source="new"
						onClose={() => (giving = false)}
					/>
				{/if}
			{/if}
		</section>

		<section class="close mt-14 border-t border-border pt-8" aria-labelledby="nf-close">
			<h2 id="nf-close" class="text-h2">{c.closeHeading}</h2>
			<p class="mt-2 text-body text-muted">{c.closeBody}</p>
			<ol class="close-steps mt-6">
				{#each [c.closeSteps.tonight, c.closeSteps.tomorrow, c.closeSteps.sunday] as [when, what] (when)}
					<li>
						<span class="block font-display text-h3 font-semibold">{when}</span>
						<span class="mt-1 block text-body text-muted">{what}</span>
					</li>
				{/each}
			</ol>
			{#if planHref}
				<a
					class="btn btn-primary mt-6 hover:no-underline"
					href={planHref}
					onclick={() => report('start-plan-close')}
				>
					{tonight.kind === 'back' ? nth(c.welcomeBack.button, tonight.day) : c.startPlan}
				</a>
			{/if}
			{#if leaders}
				<p class="mt-8 text-small"><a href={leaders}>{c.leaders} <Arrow /></a></p>
			{/if}
		</section>
	</section>
</div>

{#if hardOpen}
	<HardDay
		copy={c.hardDay}
		asking={data.asking}
		withVerses={!!c.verses}
		onClose={() => (hardOpen = false)}
		onaction={report}
	/>
{/if}

{#snippet wordList()}
	<dl class="words mt-4">
		{#each words as w (w.word)}
			<div class="rounded-card border border-border bg-surface p-4">
				<dt class="font-display text-h3 font-semibold capitalize">
					<a class="text-accent" href={localizeHref(w.href)}>{w.word}</a>
				</dt>
				<dd class="mt-1 text-small text-muted">{w.definition}</dd>
			</div>
		{/each}
	</dl>
{/snippet}

<style>
	/* Every chapter and jump target lands below the nav and the chapter bar. */
	.jump-anchor {
		scroll-margin-top: calc(var(--pinned-offset) + 0.5rem);
	}

	/* The welcome on a morning ground: indigo's soft wash rising into gold,
	   a drawn sun low at the far side. Tokens only, so lamplight has its
	   own dawn. */
	.dawn {
		position: relative;
		overflow: hidden;
		padding: 2.25rem 1.5rem 2rem;
		background: linear-gradient(
			172deg,
			var(--accent-soft) 0%,
			color-mix(in srgb, var(--gold) 16%, var(--bg)) 100%
		);
	}
	@media (min-width: 768px) {
		.dawn {
			padding: 3rem 3rem 2.5rem;
		}
	}
	.dawn-text {
		position: relative;
		max-width: 40rem;
	}
	.sun {
		position: absolute;
		inset-inline-end: -4rem;
		bottom: -5rem;
		width: min(22rem, 70%);
		opacity: 0.55;
		pointer-events: none;
	}
	@media (min-width: 1024px) {
		.sun {
			inset-inline-end: 1rem;
			bottom: -6rem;
			opacity: 0.85;
		}
	}
	.sun-disc {
		fill: color-mix(in srgb, var(--gold) 55%, transparent);
	}
	.sun-ring {
		fill: none;
		stroke: var(--gold);
		stroke-width: 1.5;
		opacity: 0.45;
	}
	.sun-ring.faint {
		opacity: 0.25;
	}
	.sun-rays line {
		stroke: var(--gold);
		stroke-width: 2.5;
		stroke-linecap: round;
		opacity: 0.55;
	}
	.sun-hill {
		fill: color-mix(in srgb, var(--accent) 16%, transparent);
	}
	.signoff {
		margin-top: 1.25rem;
		max-width: 36rem;
		font-style: italic;
		line-height: 1.6;
	}

	.tonight-row {
		display: grid;
		gap: 1.5rem;
		align-items: start;
	}
	@media (min-width: 900px) {
		.tonight-row {
			grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
			gap: 2.5rem;
		}
	}
	.tonight {
		padding: 1.5rem;
		box-shadow: var(--shadow-card);
	}
	.tonight-steps {
		display: grid;
		gap: 0.5rem;
		list-style: none;
		padding: 0;
	}
	.tonight-steps li {
		display: flex;
		align-items: baseline;
		gap: 0.7rem;
	}
	.tonight-steps .n {
		display: inline-grid;
		flex: none;
		place-items: center;
		width: 1.6rem;
		height: 1.6rem;
		border-radius: 50%;
		background: var(--accent-soft);
		color: var(--accent);
		font-size: var(--fs-small);
		font-weight: 700;
	}
	.truths {
		padding-block: 0.5rem;
	}
	.truth {
		display: flex;
		align-items: flex-start;
		gap: 0.7rem;
	}

	.calm {
		display: grid;
		gap: 2rem;
	}
	@media (min-width: 768px) {
		.calm {
			grid-template-columns: repeat(2, minmax(0, 1fr));
			gap: 3rem;
		}
	}
	.notyet {
		display: grid;
		gap: 0.35rem;
		padding-inline-start: 1.2rem;
		color: var(--muted);
		list-style: disc;
	}

	/* A chapter opens on its number and name, with room above: the page's
	   four parts read as parts. */
	.chapter {
		margin-top: 4.5rem;
	}
	.chapter-mark {
		display: flex;
		align-items: baseline;
		gap: 0.75rem;
		margin-bottom: 1.75rem;
		padding-bottom: 0.75rem;
		border-bottom: 1px solid var(--border);
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-weight: 600;
		color: var(--muted);
	}
	.chapter-n {
		font-size: var(--fs-display);
		line-height: 1;
		color: var(--gold-ink);
	}
	.continue {
		padding: 0.3rem 0.8rem;
		border-radius: var(--radius-pill);
		background: color-mix(in srgb, var(--gold) 18%, var(--bg));
		color: var(--gold-ink);
	}

	.week-start {
		display: grid;
		gap: 1.25rem;
		align-items: start;
	}
	@media (min-width: 900px) {
		.week-start {
			grid-template-columns: minmax(0, 1fr) minmax(0, 24rem);
			gap: 2rem;
		}
	}
	.qtabs button {
		background: none;
		border-inline: 0;
		border-top: 0;
		cursor: pointer;
	}
	.sentby {
		display: flex;
		align-items: flex-start;
		gap: 0.85rem;
		padding: 1rem 1.25rem;
		border: 1px solid var(--border);
		background: color-mix(in srgb, var(--gold) 14%, var(--surface));
	}
	.avatar {
		display: inline-grid;
		flex: none;
		place-items: center;
		width: 2.5rem;
		height: 2.5rem;
		border-radius: 50%;
		background: var(--accent);
		color: var(--accent-contrast);
		font-weight: 700;
	}
	.today blockquote {
		margin: 0;
	}
	.hard-pill {
		display: inline-grid;
		place-items: center;
		width: 2rem;
		height: 2rem;
		border-radius: 50%;
		border: 1px solid var(--border-strong);
		background: var(--surface);
		color: var(--gold-ink);
		cursor: pointer;
	}
	.hard-pill:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
	.church {
		background: var(--accent-soft);
		border: 1px solid var(--accent-soft-border);
	}

	.shelf {
		list-style: none;
		padding-inline: 0;
	}
	.shelf-book {
		width: 9.5rem;
		flex: none;
	}
	.shelf-person {
		width: min(17rem, 80vw);
		flex: none;
	}
	.shelf-plan {
		display: flex;
		width: min(19rem, 82vw);
		flex: none;
	}
	.shelf-plan > :global(*) {
		flex: 1;
	}
	.close-steps {
		display: grid;
		gap: 1.25rem;
		list-style: none;
		padding: 0;
	}
	@media (min-width: 640px) {
		.close-steps {
			grid-template-columns: repeat(3, minmax(0, 1fr));
		}
	}
	.close-steps li {
		padding-top: 0.75rem;
		border-top: 2px solid var(--gold);
	}

	.give {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 1.25rem;
	}
	.letter {
		display: grid;
		gap: 0.9rem;
		margin-top: 1.25rem;
		max-width: 40rem;
		line-height: 1.7;
	}
	.first {
		display: grid;
		grid-template-columns: 5.5rem minmax(0, 1fr);
		gap: 1.25rem;
		align-items: start;
		padding: 1.25rem;
	}
	@media (min-width: 640px) {
		.first {
			grid-template-columns: 8rem minmax(0, 1fr);
		}
	}

	.path {
		display: grid;
		gap: 0.75rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr));
	}
	.step {
		display: flex;
		align-items: flex-start;
		gap: 0.85rem;
		height: 100%;
		padding: 1rem;
	}
	.step:hover {
		border-color: var(--border-strong);
	}
	.num {
		display: inline-grid;
		flex: none;
		place-items: center;
		width: 2rem;
		height: 2rem;
		border-radius: 50%;
		background: var(--accent-soft);
		color: var(--accent);
		font-weight: 700;
	}

	.asking {
		display: grid;
		gap: 1.5rem 2rem;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr));
	}

	.ladder {
		display: grid;
		gap: 1.5rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 11rem), 1fr));
		max-width: 44rem;
	}

	.daily {
		display: grid;
		gap: 1rem;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
	}

	.words {
		display: grid;
		gap: 0.75rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr));
	}
	.words dd {
		margin: 0;
	}
</style>
