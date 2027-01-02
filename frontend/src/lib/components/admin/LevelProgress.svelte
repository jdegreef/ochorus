<!--
	Each language's progress toward its current level (GET /api/admin/trends/),
	furthest behind first: the first few, the rest on request.
-->
<script lang="ts">
	import Sparkline from '#lib/components/Sparkline.svelte';
	import ProgressBar from '#lib/components/ProgressBar.svelte';
	import { levelProgress, shortDate } from '#lib/adminDashboard.ts';
	import type { AdminTrendLanguage } from '#lib/library-admin.ts';

	let { languages }: { languages: AdminTrendLanguage[] } = $props();

	const FIRST = 5;
	let all = $state(false);
	const shown = $derived(all ? languages : languages.slice(0, FIRST));
</script>

<!-- Progress toward each language's Level 1 target -->
<section class="rounded-card border border-border bg-surface p-5">
	<div class="mb-1 flex flex-wrap items-baseline justify-between gap-2">
		<h3 class="text-h3">Toward the next level</h3>
		<a href="/languages/health" class="text-small font-semibold text-accent hover:underline">
			Language health →
		</a>
	</div>
	<p class="mb-4 text-small text-muted">
		Published works per language against its current level, furthest behind first.
	</p>
	{#if languages.length}
		<ul class="space-y-4">
			{#each shown as l (l.code)}
				<!-- An API from before levels sends `level1` instead (a deploy window). -->
				{@const lv = l.level ?? (l.level1 ? { number: 1, name: 'Level 1', ...l.level1 } : null)}
				{@const p = lv ? levelProgress(lv) : null}
				<li>
					<div class="flex flex-wrap items-baseline justify-between gap-x-3 text-small">
						<a href="/languages/{l.code}" class="font-semibold text-text hover:text-accent">
							{l.name}
							{#if !l.is_live}<span class="ms-1 text-micro font-semibold uppercase text-muted">
									not live
								</span>{/if}
						</a>
						{#if lv && p}<span class="tabular-nums text-muted">
								{lv.name}: {p.text} · {p.pct}%
							</span>{/if}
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
									description="{l.name} health score, latest {l.health[l.health.length - 1].health}"
									width={56}
									height={16}
								/>
							</span>
						</div>
					{/if}
				</li>
			{/each}
		</ul>
		{#if languages.length > FIRST}
			<button
				type="button"
				class="mt-4 text-small font-semibold text-accent hover:underline"
				aria-expanded={all}
				onclick={() => (all = !all)}
			>
				{all ? 'Show fewer' : `Show all ${languages.length} languages`}
			</button>
		{/if}
	{:else}
		<p class="text-body text-muted">No target languages yet.</p>
	{/if}
</section>
