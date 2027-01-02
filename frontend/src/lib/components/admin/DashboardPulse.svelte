<!--
	The dashboard's "Who is reading" (GET /api/admin/trends/): the reader pulse as
	four trend tiles. Each links to the fuller page its number summarises.
-->
<script lang="ts">
	import Sparkline from '#lib/components/Sparkline.svelte';
	import TrendChip from '#lib/components/TrendChip.svelte';
	import { pulseTiles } from '#lib/adminDashboard.ts';
	import type { AdminTrends } from '#lib/library-admin.ts';

	let { pulse }: { pulse: AdminTrends['pulse'] } = $props();

	const tiles = $derived(pulseTiles(pulse));
</script>

<!-- Pulse: the last 7 days against the 7 before, with eight weeks of line. -->
<div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
	{#each tiles as t (t.label)}
		<a
			href={t.href}
			class="block rounded-card border border-border bg-surface p-5 transition-colors hover:border-accent hover:no-underline"
		>
			<div class="flex flex-wrap items-start justify-between gap-x-2">
				<div class="stat-number-sm whitespace-nowrap text-text">{t.value}</div>
				<Sparkline values={t.values} labels={t.labels} name={t.label} format={t.format} partial />
			</div>
			<div class="mt-2 flex flex-wrap items-center gap-x-2 text-small font-semibold text-text">
				{t.label}
				<TrendChip trend={t.trend} title="Change vs the 7 days before" />
			</div>
			<div class="text-small text-muted">{t.sub}</div>
		</a>
	{/each}
</div>
