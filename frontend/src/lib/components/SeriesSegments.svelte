<script lang="ts">
	import type { BookStage } from '#lib/series.ts';

	/**
	 * A reader's place in a series as one segment per book — finished, being
	 * read, not begun — in reading order. The series card and the index's
	 * "Continue your series" rows draw it; the visible line beside it is the
	 * caller's, and `label` repeats it for assistive tech. `weights` sizes each
	 * segment by its share (a book page's chapters by length); equal without.
	 *
	 * A long series (the Bible's 66 books, a 36-part catechism) can't give each
	 * part a pill of its own on a phone: at a pill's minimum width the row ran
	 * past the card and widened the whole page. Past `DENSE` parts the pills
	 * close up into one rounded bar — hairline gaps, then none — whose parts
	 * shrink to fit, so the meter always fits its column.
	 */
	let { stages, label, weights }: { stages: BookStage[]; label: string; weights?: number[] } = $props();
	const done = $derived(stages.filter((s) => s === 'done').length);
	const DENSE = 16;
	const SOLID = 40;
	const density = $derived(
		stages.length > SOLID ? 'solid' : stages.length > DENSE ? 'dense' : undefined
	);
</script>

<div
	class="segments {density ?? ''}"
	role="progressbar"
	aria-label={label}
	aria-valuenow={done}
	aria-valuemin={0}
	aria-valuemax={stages.length}
>
	{#each stages as stage, i (i)}
		<span class="segment stage-mark {stage}" style:flex-grow={weights?.[i] || undefined}></span>
	{/each}
</div>

<style>
	.segments {
		display: flex;
		gap: 0.25rem;
	}
	.segment {
		flex: 1 1 0;
		/* Weighted, a short part (a preface) still shows. */
		min-width: 0.375rem;
		height: 0.3rem;
		border-radius: var(--radius-pill);
	}
	.segments.dense,
	.segments.solid {
		overflow: hidden;
		border-radius: var(--radius-pill);
	}
	.segments.dense {
		gap: 1px;
	}
	.segments.solid {
		gap: 0;
	}
	.dense .segment,
	.solid .segment {
		min-width: 0;
		border-radius: 0;
	}
</style>
