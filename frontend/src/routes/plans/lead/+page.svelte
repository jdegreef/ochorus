<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import Arrow from '#lib/components/Arrow.svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { contentLang } from '#lib/reading.ts';
	import { localizeHref } from '#lib/href.ts';
	import { getPlan, type PlanDetail } from '#lib/library-public.ts';
	import { PLAN_QUESTIONS, QUESTION_PLANS } from '#lib/journal.ts';
	import { bookletWeeks, dayLabeller, weekLine } from '#lib/planBooklet.ts';
	import { parseIsoDay, planRule } from '#lib/planSchedule.ts';
	import { nextMonday, togetherFromQuery, type Together } from '#lib/planTogether.ts';
	import { planDayPath } from '#lib/editionHref.ts';
	import { IS_APP } from '#lib/platform/index.ts';

	/**
	 * A plan a week to a page, for whoever leads a home group through it: the
	 * week's readings with what each is about, the week's verse, and the plan's
	 * questions asked of the whole week. Opened from the plan page's "Read
	 * together"; a group link's dates come along (`?together=`), and without
	 * them the weeks are only numbered. Prints with no week cut across two sheets.
	 */
	const t = i18n.t;
	const lang = getLang();

	let plan = $state<PlanDetail | null>(null);
	let failed = $state<'missing' | 'load' | null>(null);
	let group = $state<Together | null>(null);
	const today = new Date();

	const slug = $derived(page.url.searchParams.get('plan') ?? '');

	onMount(() => {
		group = togetherFromQuery(page.url.searchParams);
		if (!slug) {
			failed = 'missing';
			return;
		}
		getPlan(slug, lang).then(
			(p) => (plan = p),
			() => (failed = 'load')
		);
	});

	const weeks = $derived.by(() => {
		if (!plan) return [];
		const byDay = new Map(plan.days.map((d) => [d.day, d]));
		const verses = plan.verses ?? [];
		const label = dayLabeller(plan.days);
		// Undated, the weeks still fall as the plan's own pace cuts them: any
		// Monday gives the same weeks.
		const start = parseIsoDay(group?.start ?? '') ?? parseIsoDay(nextMonday(today))!;
		return bookletWeeks(
			plan.days.map((d) => ({ day: d.day, label: label(d) })),
			start,
			planRule(plan.slug, null, group)
		).map((w) => {
			const first = w.items[0].day;
			const last = w.items[w.items.length - 1].day;
			return {
				...w,
				line: weekLine(w.items.map((it) => it.label)),
				days: w.items.map((it) => ({ ...it, heading: byDay.get(it.day)?.heading ?? '', href: localizeHref(planDayPath(plan!.slug, byDay.get(it.day)!)) })),
				verse: verses.find((v) => v.day >= first && v.day <= last)
			};
		});
	});
	/** The group's week today: the last one begun, until a week after the plan ends. */
	const nowWeek = $derived.by(() => {
		const end = weeks.at(-1)?.to;
		if (!group || !end || today.getTime() > end.getTime() + 7 * 864e5) return undefined;
		return weeks.findLast((w) => w.from <= today);
	});
	const questions = $derived(plan && QUESTION_PLANS.has(plan.slug) ? PLAN_QUESTIONS.map((k) => t(k)) : []);

	const dayFmt = $derived(new Intl.DateTimeFormat(lang, { month: 'short', day: 'numeric' }));
	const range = (a: Date, b: Date) => (a.getTime() === b.getTime() ? dayFmt.format(a) : dayFmt.formatRange(a, b));
	const weekName = (n: number) => t('plans.printWeek').replace('%n%', String(n));
</script>

<svelte:head>
	<title>{t('plans.leadTitle')} — Ochorus</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<div class="page-col px-5 py-10">
	<div class="lead-top">
		{#if plan}
			<a class="text-small" href={localizeHref(`/plans/${plan.slug}/`)}>
				<Arrow back />
				{plan.title}
			</a>
		{/if}
		<h1 class="text-h1 mt-2">{t('plans.leadTitle')}</h1>
		<p class="mt-1 max-w-prose text-body text-muted">{t('plans.leadIntro')}</p>
		{#if failed}
			<p class="mt-6 text-body">
				{t(failed === 'missing' ? 'plans.printNoPlan' : 'plans.printLoadFailed')}
				<a class="text-accent" href={localizeHref('/plans/')}>{t('plans.printChoose')} <Arrow /></a>
			</p>
		{:else if plan}
			<div class="mt-4 flex flex-wrap items-center gap-3">
				{#if nowWeek}
					<a class="btn btn-sm" href="#week-{nowWeek.n}">{t('plans.leadNow')} <Arrow /></a>
				{/if}
				<!-- The phone apps' web view cannot print (see PrintFlyer). -->
				{#if !IS_APP}
					<button class="btn btn-sm" onclick={() => window.print()}>{t('plans.printButton')}</button>
				{/if}
			</div>
		{/if}
	</div>

	{#if plan}
		<div class="mt-8 grid gap-4">
			{#each weeks as w (w.n)}
				<section id="week-{w.n}" class="lead-week rounded-card border border-border bg-surface p-5 scroll-mt-24" class:now={w.n === nowWeek?.n}>
					<p class="text-micro font-semibold uppercase tracking-wide text-muted">
						{weekName(w.n)}{#if group}{' · '}{range(w.from, w.to)}{/if}
						{#if w.n === nowWeek?.n}<span class="tag ms-2 normal-case">{t('plans.leadNow')}</span>{/if}
					</p>
					<h2 class="text-h3 mt-1" dir="auto">{w.line}</h2>
					{#if w.verse}
						<p class="lead-verse mt-3" lang={contentLang(plan.language)} dir="auto">
							<span class="font-display">{w.verse.text}</span>
							<span class="text-small text-muted">{w.verse.reference}</span>
						</p>
					{/if}
					<ul class="mt-3 grid gap-1 text-small">
						{#each w.days as d (d.day)}
							<li dir="auto">
								<a class="font-medium text-text hover:underline" href={d.href}>{d.label}</a>{#if d.heading}<span class="text-muted">{' · '}{d.heading}</span>{/if}
							</li>
						{/each}
					</ul>
					{#if questions.length}
						<p class="mt-4 text-small font-semibold">{t('plans.leadAcross').replace('%r%', w.line)}</p>
						<ol class="mt-1 list-decimal ps-5 text-small">
							{#each questions as q (q)}<li>{q}</li>{/each}
						</ol>
					{/if}
				</section>
			{/each}
		</div>
	{/if}
</div>

<style>
	.lead-week.now {
		border-color: var(--gold);
	}
	.lead-verse {
		padding-inline-start: 0.75rem;
		border-inline-start: 2px solid var(--gold);
		line-height: 1.5;
	}
	@media print {
		.lead-top :global(.btn) {
			display: none;
		}
		.lead-week {
			break-inside: avoid;
			border-color: #b9bdc2; /* hex-ok: a rule on paper */
		}
	}
</style>
