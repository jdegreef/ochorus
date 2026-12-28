<script lang="ts">
	import { onMount } from 'svelte';
	import Icon from '#lib/components/Icon.svelte';
	import {
		MILESTONES,
		dayOfLife,
		dueMilestone,
		isoDay,
		newLife,
		type Milestone
	} from '#lib/newFaithLife.svelte.ts';
	import type { NewFaithCopy } from '#lib/newFaith.ts';

	/**
	 * New to the Faith's "Day 12 of your new life" (#lib/newFaithLife): ask,
	 * once and gently, the day they believed; then count it, mark the
	 * milestones on a short track, and at Day 7, 30, 100 and a year offer a
	 * keepsake card to save, or to send back to the friend who sent the page.
	 * All on this device. The prerendered page shows the question; the
	 * reader's own day arrives on mount.
	 */
	let {
		copy,
		lang,
		verse,
		onaction
	}: {
		copy: NewFaithCopy['newLife'];
		lang: string;
		/** The verse a milestone card closes on, where the page quotes one. */
		verse?: { text: string; ref: string };
		onaction?: (action: string) => void;
	} = $props();

	let mounted = $state(false);
	let editing = $state(false);
	let draft = $state('');
	let busy = $state(false);
	onMount(() => {
		newLife.load();
		mounted = true;
	});

	const today = isoDay(new Date());
	const born = $derived(mounted ? newLife.state.born : undefined);
	const day = $derived(born ? dayOfLife(born, new Date()) : 0);
	const due = $derived(day ? dueMilestone(day, newLife.state.seen ?? []) : null);
	const sender = $derived(newLife.state.sender);
	const KEYS = { 7: 'week', 30: 'month', 100: 'hundred', 365: 'year' } as const;
	const titleOf = (m: Milestone) => copy.milestones[KEYS[m]];
	const fill = (s: string, n: number) =>
		s.replace('%n%', String(n)).replace('%name%', sender?.name ?? '');
	const since = $derived.by(() => {
		if (!born) return '';
		const [y, m, d] = born.split('-').map(Number);
		const date = new Intl.DateTimeFormat(lang, { day: 'numeric', month: 'long', year: 'numeric' });
		return copy.since.replace('%d%', date.format(new Date(y, m - 1, d)));
	});

	function save() {
		if (!draft || draft > today) return;
		newLife.setBorn(draft);
		editing = false;
		onaction?.('life-set');
	}

	async function keep(m: Milestone) {
		busy = true;
		onaction?.(`milestone-${m}-${sender ? 'send' : 'save'}`);
		try {
			const { shareMilestone } = await import('#lib/newFaithKeepsakes.ts');
			const result = await shareMilestone(
				{
					eyebrow: fill(copy.dayShort, m),
					title: titleOf(m),
					body: copy.milestoneBody,
					verse,
					language: lang
				},
				fill(copy.sendMessage, m)
			);
			if (result !== 'unavailable') newLife.markSeen(m);
		} finally {
			busy = false;
		}
	}
</script>

<section class="life rounded-card border border-border bg-surface" aria-labelledby="nf-life">
	{#if born && day && !editing}
		<h2 id="nf-life" class="font-display text-h3 font-semibold">{fill(copy.day, day)}</h2>
		<p class="mt-1 text-small text-muted">{since}</p>
		<ol class="track mt-4" aria-label={copy.trackLabel}>
			{#each MILESTONES as m (m)}
				<li class:reached={day >= m}>{fill(copy.dayShort, m)}</li>
			{/each}
		</ol>
		{#if due}
			<div class="milestone mt-5" role="status">
				<p class="eyebrow text-gold-ink">{fill(copy.dayShort, due)}</p>
				<p class="mt-1 font-display text-h2 font-semibold">{titleOf(due)}</p>
				<p class="mt-2 text-body text-muted">{copy.milestoneBody}</p>
				<div class="mt-4 flex flex-wrap gap-2">
					<button
						type="button"
						class="btn btn-primary btn-sm"
						disabled={busy}
						onclick={() => keep(due)}
					>
						<Icon name={sender ? 'share' : 'download'} size={15} />
						{sender ? fill(copy.send, due) : copy.save}
					</button>
					<button
						type="button"
						class="btn btn-ghost btn-sm"
						onclick={() => {
							newLife.markSeen(due);
							onaction?.(`milestone-${due}-later`);
						}}
					>
						{copy.later}
					</button>
				</div>
			</div>
		{/if}
		<p class="mt-4 text-small">
			<button
				type="button"
				class="link"
				onclick={() => {
					draft = born ?? '';
					editing = true;
				}}
			>
				{copy.change}
			</button>
		</p>
	{:else}
		<h2 id="nf-life" class="font-display text-h3 font-semibold">{copy.ask}</h2>
		<p class="mt-1 text-small text-muted">{copy.askNote}</p>
		<form
			class="mt-3 flex flex-wrap items-end gap-2"
			onsubmit={(e) => {
				e.preventDefault();
				save();
			}}
		>
			<label class="flex flex-col gap-1 text-small text-muted">
				{copy.dateLabel}
				<input class="field" type="date" max={today} bind:value={draft} required />
			</label>
			<button type="submit" class="btn btn-sm" disabled={!draft}>{copy.set}</button>
			{#if born}
				<button
					type="button"
					class="btn btn-ghost btn-sm"
					onclick={() => {
						newLife.setBorn(null);
						editing = false;
					}}
				>
					{copy.clear}
				</button>
			{/if}
		</form>
	{/if}
</section>

<style>
	.life {
		padding: 1.25rem;
	}
	.track {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: 0.35rem;
		list-style: none;
		padding: 0;
		font-size: var(--fs-small);
		color: var(--muted);
	}
	.track li {
		padding-top: 0.45rem;
		border-top: 3px solid var(--border);
	}
	.track li.reached {
		border-top-color: var(--gold);
		color: var(--text);
		font-weight: 600;
	}
	.milestone {
		padding: 1.25rem;
		border: 1px solid var(--gold);
		border-radius: var(--radius-card);
		outline: 3px double var(--gold);
		outline-offset: -7px;
		text-align: center;
	}
	.milestone .flex {
		justify-content: center;
	}
	.link {
		padding: 0;
		border: 0;
		background: none;
		color: var(--accent);
		cursor: pointer;
	}
	.link:hover {
		text-decoration: underline;
	}
</style>
