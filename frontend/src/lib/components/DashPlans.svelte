<script lang="ts">
	import { onMount } from 'svelte';
	import { assetSrcset, assetUrl } from '#lib/assetUrl.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import { coverSrcset } from '#lib/coverArt.ts';
	import { listPlans, tileFace, type PlanSummary } from '#lib/library-public.ts';
	import { buildPlanRows, type PlanRow } from '#lib/planRows.ts';
	import { todaysPlanFrom, type PlanToday } from '#lib/todaysPlan.ts';
	import { planMeta } from '#lib/emblemNames.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import SectionHeader from '#lib/components/SectionHeader.svelte';
	import BookCover from '#lib/components/BookCover.svelte';
	import Emblem from '#lib/components/Emblem.svelte';
	import ProgressBar from '#lib/components/ProgressBar.svelte';
	import PlanCard from '#lib/components/PlanCard.svelte';

	/**
	 * The signed-in home's plans band, as ONE section (it was two side by side:
	 * a short "Today's reading" card and a "Your plans" grid, which left a
	 * tall empty hole under the card — James, 2026-12-27). One heading, one
	 * "All plans" link; today's plan day as a feature card with the plan's
	 * cover, its progress and the button, standing the full height of the
	 * reader's other plans beside it. With no other plan underway the feature
	 * card takes the row alone.
	 *
	 * Client-side only: the homepage is prerendered and this is personal.
	 * Renders nothing until loaded, and nothing at all if plans are unavailable.
	 */
	const t = i18n.t;
	const OF = t('plans.of');

	let plans = $state<PlanSummary[]>([]);
	let today = $state<PlanToday | null>(null);

	onMount(async () => {
		try {
			const lang = getLang();
			const list = await listPlans(lang);
			today = await todaysPlanFrom(list, lang);
			plans = list;
		} catch {
			/* plans are a bonus block — never break the homepage */
		}
	});

	// Live across tabs and a sign-in merge (buildPlanRows reads planProgress.ticks).
	// Today's plan is the feature card, so it isn't repeated in the list.
	const rows = $derived<PlanRow[]>(
		plans.length ? buildPlanRows(plans).filter((r) => r.slug !== today?.plan.slug) : []
	);
	const cover = $derived(today?.plan.covers[0]);
	const face = $derived(cover ? tileFace(cover) : null);
	const meta = $derived(today ? planMeta(today.plan.slug) : null);
	const pct = $derived(today ? (today.done / today.plan.day_count) * 100 : 0);
</script>

{#if today}
	<section class="page-col px-5 pt-14">
		<SectionHeader
			section="plans"
			title={today.isStarted || rows.length ? t('home.yourPlans') : t('plans.title')}
			href={localizeHref('/plans')}
			linkText={t('plans.all')}
		/>
		<div class="home-plans" class:solo={!rows.length}>
			<a href={localizeHref(today.href)} class="today group">
				<div class="today-cover" aria-hidden="true">
					{#if face}
						<BookCover book={face} rounded="" />
					{:else if cover?.cover_url}
						{@const source = {
							src: assetUrl(cover.cover_url),
							srcset: assetSrcset(coverSrcset(cover.cover_url)) || undefined
						}}
						<img src={source.src} srcset={source.srcset} use:hydrateSrc={source} alt="" />
					{:else if meta}
						<span class="emblem-chip" style="--chip-hue: {meta.accent}">
							<Emblem name={meta.emblem} />
						</span>
					{/if}
				</div>
				<div class="today-text">
					<p class="eyebrow text-accent">
						{t('plans.todaysReading')} · {t('plans.day')}
						{today.day}
						{OF}
						{today.plan.day_count}
					</p>
					<h3 class="today-title">{today.chapterTitle || today.bookTitle}</h3>
					<p class="mt-1 text-small text-muted">
						{#if today.chapterTitle && today.bookTitle !== today.chapterTitle}{today.bookTitle}{' · '}{/if}{today
							.plan.title}
					</p>
					<div class="today-foot">
						{#if today.isStarted}
							<div class="today-progress">
								<ProgressBar
									percent={pct}
									label="{today.plan.title}: {i18n.unit(
										'plans.days',
										`${today.done} ${OF} ${today.plan.day_count}`
									)}"
								/>
								<p class="mt-1.5 text-small tabular-nums text-muted">
									{i18n.unit('plans.days', `${today.done} ${OF} ${today.plan.day_count}`)}
								</p>
							</div>
						{/if}
						<span class="btn btn-primary">
							{today.isStarted ? t('plans.continue') : t('plans.start')}
						</span>
					</div>
				</div>
			</a>
			{#if rows.length}
				<ul class="plan-list">
					{#each rows as r (r.slug)}
						<li><PlanCard row={r} /></li>
					{/each}
				</ul>
			{/if}
		</div>
	</section>
{/if}

<style>
	/* Feature card beside the list from lg up; the two share one height, so
	   neither column leaves a hole under it. */
	.home-plans {
		display: grid;
		gap: 1rem;
	}
	@media (min-width: 64rem) {
		.home-plans:not(.solo) {
			grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);
			gap: 1.25rem;
		}
	}
	.today {
		display: flex;
		gap: 1.25rem;
		padding: 1.25rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
		color: inherit;
		transition:
			border-color var(--duration-fast),
			box-shadow var(--duration-fast);
	}
	.today:hover,
	.today:focus-visible {
		text-decoration: none;
		border-color: var(--accent);
		box-shadow: var(--shadow-card);
	}
	.today-cover {
		flex: none;
		/* Not stretched to the card's height: the slot keeps the cover's shape. */
		align-self: flex-start;
		width: 6.5rem;
		aspect-ratio: 3 / 4;
		border-radius: 0.3rem;
		overflow: hidden;
		box-shadow: var(--shadow-card);
	}
	.today-cover img {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}
	.today-cover:has(.emblem-chip) {
		display: grid;
		place-items: center;
		box-shadow: none;
	}
	.emblem-chip {
		--chip-size: 4rem;
		display: flex;
	}
	.today-text {
		display: flex;
		flex: 1;
		min-width: 0;
		flex-direction: column;
	}
	.today-title {
		margin-block-start: 0.4rem;
		font-family: var(--font-display);
		font-size: var(--fs-h2);
		font-weight: 600;
		line-height: 1.15;
		text-wrap: balance;
		color: var(--text);
		transition: color var(--duration-fast);
	}
	.today:hover .today-title {
		color: var(--accent);
	}
	/* Pinned to the card's foot, so when the card stands as tall as the list
	   beside it the button meets the last row rather than floating mid-card. */
	.today-foot {
		display: flex;
		flex-wrap: wrap;
		align-items: flex-end;
		gap: 1rem;
		margin-block-start: auto;
		padding-block-start: 1rem;
	}
	.today-progress {
		flex: 1 1 10rem;
		min-width: 0;
		max-width: 22rem;
	}
	.today .btn {
		margin-inline-start: auto;
	}
	/* Alone on its row, the card is a wide strip: a larger cover, the button
	   at the far end. */
	.solo .today {
		padding: 1.5rem;
	}
	.solo .today-cover {
		width: 7.5rem;
	}
	.plan-list {
		display: grid;
		gap: 0.75rem;
		align-content: start;
	}
	@media (min-width: 40rem) {
		.plan-list {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}
	@media (max-width: 30rem) {
		.today {
			padding: 1rem;
			gap: 1rem;
		}
		.today-cover {
			width: 4.5rem;
		}
		.today-title {
			font-size: var(--fs-h3);
		}
	}
</style>
