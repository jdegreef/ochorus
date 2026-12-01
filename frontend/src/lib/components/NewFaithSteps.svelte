<script lang="ts">
	import { onMount } from 'svelte';
	import Icon from '$lib/components/Icon.svelte';
	import ProgressBar from '$lib/components/ProgressBar.svelte';
	import { planProgress } from '$lib/planProgress.svelte';
	import { getProgressRecord } from '$lib/progress';
	import {
		BIBLE_STEP,
		knownWords,
		newFaithSteps,
		stepTicks,
		type StepKey
	} from '$lib/newFaithSteps';
	import type { NewFaithCopy } from '$lib/newFaithCopy/types';

	/**
	 * New to the Faith's "Your first seven days" ($lib/newFaithSteps): what the
	 * reader has done this first week, on this device. Steps done on Ochorus
	 * tick themselves; the others are a tap. Progress is a count and a quiet
	 * bar, never a streak or a date.
	 *
	 * The prerendered page draws every step unticked; the reader's own state
	 * arrives on mount (and on `ochorus:sync`, another tab or a sign-in merge),
	 * as /welcome's checklist does. A step shows only where the page has
	 * somewhere for it to lead (`hrefs`), save the three that need no page.
	 */
	let {
		words,
		planSlug,
		firstBook,
		hrefs,
		onaction
	}: {
		words: NewFaithCopy['steps'];
		planSlug: string | null;
		firstBook: string | null;
		/** Where each step's title links, already localized; a step without
		 *  one is plain text. */
		hrefs: Partial<Record<StepKey, string>>;
		onaction?: (action: string) => void;
	} = $props();

	/** The chapters this device has opened, read once on mount and on sync. */
	let opened = $state<ReadonlySet<string>>(new Set());
	let mounted = $state(false);

	onMount(() => {
		mounted = true;
		stepTicks.load();
		knownWords.load();
		const refresh = () =>
			(opened = new Set(
				[firstBook, BIBLE_STEP].filter((s): s is string => !!s && !!getProgressRecord(s))
			));
		refresh();
		window.addEventListener('ochorus:sync', refresh);
		return () => window.removeEventListener('ochorus:sync', refresh);
	});

	const steps = $derived(
		newFaithSteps({
			hasPlan: !!planSlug,
			hasBible: !!hrefs.bible,
			hasWords: !!hrefs.word,
			wordsKnown: knownWords.list.length,
			planDaysDone: mounted && planSlug ? planProgress.doneDays(planSlug).length : 0,
			firstBook,
			opened: (slug) => opened.has(slug),
			ticked: stepTicks.list
		})
	);
	const done = $derived(steps.filter((s) => s.done).length);

	function toggle(key: StepKey) {
		onaction?.(`step-${stepTicks.has(key) ? 'untick' : 'tick'}-${key}`);
		stepTicks.toggle(key);
	}
</script>

<section class="steps rounded-card border border-border bg-surface" aria-labelledby="nf-steps">
	<div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
		<h2 id="nf-steps" class="font-display text-h3 font-semibold">{words.heading}</h2>
		<span class="text-small text-muted" aria-live="polite">
			{words.count.replace('%n%', String(done)).replace('%m%', String(steps.length))}
		</span>
	</div>
	<p class="mt-1 text-small text-muted">{words.note}</p>
	<div class="mt-3">
		<ProgressBar percent={(done / steps.length) * 100} label={words.heading} />
	</div>
	<ul class="mt-3 grid gap-1">
		{#each steps as step (step.key)}
			{@const [title, hint] = words.items[step.key]}
			{@const href = hrefs[step.key]}
			<li class="step" class:done={step.done}>
				<button
					type="button"
					class="tick"
					aria-pressed={step.done}
					aria-label="{step.done ? words.unmark : words.mark}: {title}"
					disabled={step.auto}
					onclick={() => toggle(step.key)}
				>
					{#if step.done}<Icon name="check" size={14} />{/if}
				</button>
				<span class="min-w-0">
					{#if href}
						<a
							class="block text-body font-semibold"
							{href}
							onclick={() => onaction?.(`step-open-${step.key}`)}
						>
							{title}
						</a>
					{:else}
						<span class="block text-body font-semibold">{title}</span>
					{/if}
					<span class="block text-small text-muted">{hint}</span>
				</span>
			</li>
		{/each}
	</ul>
	{#if done === steps.length}
		<p class="mt-3 text-small text-muted">{words.allDone}</p>
	{/if}
</section>

<style>
	.steps {
		padding: 1.25rem;
	}
	.step {
		display: flex;
		align-items: flex-start;
		gap: 0.75rem;
		padding: 0.55rem 0.25rem;
	}
	.step a {
		color: var(--text);
	}
	.step a:hover {
		color: var(--accent);
	}
	.step.done a,
	.step.done span.font-semibold {
		color: var(--muted);
	}
	.tick {
		display: inline-grid;
		flex: none;
		place-items: center;
		width: 1.5rem;
		height: 1.5rem;
		margin-top: 0.1rem;
		border-radius: 50%;
		border: 1.5px solid var(--border-strong);
		background: transparent;
		color: var(--accent-contrast);
		cursor: pointer;
	}
	.tick:disabled {
		cursor: default;
	}
	.step.done .tick {
		border-color: var(--accent);
		background: var(--accent);
	}
	.tick:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
</style>
