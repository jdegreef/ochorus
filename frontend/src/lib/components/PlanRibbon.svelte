<script lang="ts">
	import type { PlanGroup } from '#lib/planGroups.ts';

	/**
	 * A many-book plan drawn as one ribbon: a band per book, as wide as its
	 * days, so the plan's shape is seen before it is read. The lead books of a
	 * plan with movements (#lib/planMovements) are drawn in the plan's own hue
	 * and named beneath, with the date each begins once the reader has dates —
	 * the New Testament year shows its four Gospels as four gold threads
	 * through the letters. Each band fills as far as it is read.
	 *
	 * A picture of what the page says in words (the facts line, the sections),
	 * so it carries one label for assistive tech and its parts are hidden.
	 */
	let {
		groups,
		leads,
		names,
		readIn,
		dateOf,
		hue,
		label
	}: {
		groups: PlanGroup[];
		/** The lead runs' keys; empty for a plan with no movements. */
		leads: ReadonlySet<string>;
		/** Each run's short name, by key — shown under the lead bands. */
		names: ReadonlyMap<string, string>;
		/** How many of a run's days are read. */
		readIn: (g: PlanGroup) => number;
		/** A run's first day as a short date, or '' when the reader has none. */
		dateOf: (g: PlanGroup) => string;
		hue: string;
		label: string;
	} = $props();
</script>

<div class="ribbon" role="img" aria-label={label} style:--plan-hue={hue}>
	<div class="ribbon-bands" aria-hidden="true">
		{#each groups as g, i (g.key)}
			<span
				class="band"
				class:lead={leads.has(g.key)}
				class:alt={!leads.size && i % 2 === 1}
				style="flex-grow: {g.days.length}"
			>
				<span class="fill" style="width: {(readIn(g) / g.days.length) * 100}%"></span>
			</span>
		{/each}
	</div>
	{#if leads.size}
		<div class="ribbon-names" aria-hidden="true">
			{#each groups as g (g.key)}
				<span class="name" style="flex-grow: {g.days.length}">
					{#if leads.has(g.key)}
						<span class="name-in">
							<span class="block font-semibold text-text" dir="auto">{names.get(g.key)}</span>
							{#if dateOf(g)}<span class="block text-muted">{dateOf(g)}</span>{/if}
						</span>
					{/if}
				</span>
			{/each}
		</div>
	{/if}
</div>

<style>
	.ribbon-bands,
	.ribbon-names {
		display: flex;
		gap: 2px;
	}
	.ribbon-bands {
		height: 0.875rem;
	}
	.band,
	.name {
		flex-basis: 0;
		min-width: 0;
	}
	/* Unread, a band is a wash of its colour; the read part is the colour itself. */
	.band {
		position: relative;
		overflow: hidden;
		border-radius: 2px;
		background: color-mix(in srgb, var(--color-accent) 26%, var(--color-surface));
	}
	.band.alt {
		background: color-mix(in srgb, var(--color-accent) 14%, var(--color-surface));
	}
	.band.lead {
		background: color-mix(in srgb, var(--plan-hue) 70%, var(--color-surface));
	}
	.fill {
		position: absolute;
		inset-block: 0;
		inset-inline-start: 0;
		background: var(--color-accent);
	}
	.band.lead .fill {
		background: color-mix(in srgb, var(--plan-hue) 80%, var(--color-text));
	}
	.ribbon-names {
		margin-top: 0.375rem;
		font-size: var(--fs-micro);
		line-height: 1.3;
	}
	/* A name may run past its own band (Mark's is narrow): it overflows over
	   the letters' empty slots that follow, never onto the next lead's name. */
	.name {
		position: relative;
		min-height: 2.6em;
	}
	.name-in {
		position: absolute;
		inset-inline-start: 0;
		white-space: nowrap;
	}
</style>
