<!--
	The dashboard's "how things are moving" (GET /api/admin/trends/): the reader
	pulse as four trend tiles, and each language's progress toward its Level 1
	target. Every block links to the fuller page its numbers summarise.
-->
<script lang="ts">
	import Sparkline from '#lib/components/Sparkline.svelte';
	import TrendChip from '#lib/components/TrendChip.svelte';
	import ProgressBar from '#lib/components/ProgressBar.svelte';
	import { levelProgress, pulseTiles, shortDate } from '#lib/adminDashboard.ts';
	import type { AdminTrends } from '#lib/library-admin.ts';

	let { trends }: { trends: AdminTrends } = $props();

	const tiles = $derived(pulseTiles(trends.pulse));
</script>

<!-- Pulse: the last 7 days against the 7 before, with eight weeks of line. -->
<section class="mb-8 grid grid-cols-2 gap-4 lg:grid-cols-4" aria-label="Reader pulse">
	{#each tiles as t (t.label)}
		<a
			href={t.href}
			class="block rounded-card border border-border bg-surface p-5 transition-colors hover:border-accent hover:no-underline"
		>
			<div class="flex items-start justify-between gap-2">
				<div class="stat-number-sm text-text">{t.value}</div>
				<Sparkline values={t.values} labels={t.labels} name={t.label} format={t.format} partial />
			</div>
			<div class="mt-2 flex flex-wrap items-center gap-x-2 text-small font-semibold text-text">
				{t.label}
				<TrendChip trend={t.trend} title="Change vs the 7 days before" />
			</div>
			<div class="text-small text-muted">{t.sub}</div>
		</a>
	{/each}
</section>

<div class="mb-10">
	<!-- Progress toward each language's Level 1 target -->
	<section class="rounded-card border border-border bg-surface p-5">
		<div class="mb-1 flex flex-wrap items-baseline justify-between gap-2">
			<h2 class="text-h3">Toward the next level</h2>
			<a href="/admin/language-health" class="text-small font-semibold text-accent hover:underline">
				Language health →
			</a>
		</div>
		<p class="mb-4 text-small text-muted">
			Published works per language against its current level, furthest behind first.
		</p>
		{#if trends.languages.length}
			<ul class="space-y-4">
				{#each trends.languages as l (l.code)}
					<!-- An API from before levels sends `level1` instead (a deploy window). -->
					{@const lv = l.level ?? (l.level1 ? { number: 1, name: 'Level 1', ...l.level1 } : null)}
					{@const p = lv ? levelProgress(lv) : null}
					<li>
						<div class="flex flex-wrap items-baseline justify-between gap-x-3 text-small">
							<a href="/admin/languages/{l.code}" class="font-semibold text-text hover:text-accent">
								{l.name}
								{#if !l.is_live}<span class="ms-1 text-micro font-semibold uppercase text-muted">
										not live
									</span>{/if}
							</a>
							{#if lv && p}<span class="tabular-nums text-muted">{lv.name}: {p.text} · {p.pct}%</span>{/if}
						</div>
						{#if lv && p}
							<div class="mt-1">
								<ProgressBar percent={p.pct} label="{l.name}: {lv.name} progress" />
							</div>
						{/if}
						{#if l.health.length > 1}
							<div class="mt-1 flex justify-end text-micro text-muted">
								<span class="inline-flex items-center gap-1">
									health
									<Sparkline
										values={l.health.map((h) => h.health)}
										labels={l.health.map((h) => shortDate(h.date))}
										name="{l.name} health"
										description="{l.name} health score, latest {l.health[l.health.length - 1]
											.health}"
										width={56}
										height={16}
									/>
								</span>
							</div>
						{/if}
					</li>
				{/each}
			</ul>
		{:else}
			<p class="text-body text-muted">No target languages yet.</p>
		{/if}
	</section>
</div>
