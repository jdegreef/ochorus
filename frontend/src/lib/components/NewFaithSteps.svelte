<script lang="ts">
	import { onMount } from 'svelte';
	import Icon from '#lib/components/Icon.svelte';
	import PrintSheet from '#lib/components/PrintSheet.svelte';
	import ProgressBar from '#lib/components/ProgressBar.svelte';
	import { planProgress } from '#lib/planProgress.svelte.ts';
	import { getProgressRecord } from '#lib/progress.ts';
	import {
		BIBLE_STEP,
		knownWords,
		newFaithSteps,
		stepTicks,
		type StepKey
	} from '#lib/newFaithSteps.ts';
	import type { NewFaithCopy } from '#lib/newFaithCopy/types.ts';

	/**
	 * New to the Faith's "Your first seven days" (#lib/newFaithSteps): what the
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
		url,
		onaction
	}: {
		words: NewFaithCopy['steps'];
		planSlug: string | null;
		firstBook: string | null;
		/** Where each step's title links, already localized; a step without
		 *  one is plain text. */
		hrefs: Partial<Record<StepKey, string>>;
		/** The page's address, printed on the bookmark. */
		url: string;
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
	/** The first step not yet done: the road's "you are here". */
	const next = $derived(steps.find((s) => !s.done)?.key ?? null);
	/** The step whose seal was just pressed, to stamp it once. */
	let stamped = $state<StepKey | null>(null);
	/** The address as it prints: no scheme, no trailing slash. */
	const shown = $derived(url.replace(/^https?:\/\//, '').replace(/\/$/, ''));

	function toggle(key: StepKey) {
		const ticking = !stepTicks.has(key);
		onaction?.(`step-${ticking ? 'tick' : 'untick'}-${key}`);
		stepTicks.toggle(key);
		stamped = ticking ? key : null;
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
	<ol class="road mt-4">
		{#each steps as step (step.key)}
			{@const [title, hint] = words.items[step.key]}
			{@const href = hrefs[step.key]}
			{@const isNext = mounted && step.key === next}
			<li class="stop" class:done={step.done} class:next={isNext}>
				<button
					type="button"
					class="tap seal"
					class:stamp={stamped === step.key && step.done}
					aria-pressed={step.done}
					aria-label="{step.done ? words.unmark : words.mark}: {title}"
					disabled={step.auto}
					onclick={() => toggle(step.key)}
				>
					{#if step.done}<Icon name="check" size={14} />{/if}
				</button>
				<span class="min-w-0 flex-1">
					{#if isNext}<span class="eyebrow block text-accent">{words.next}</span>{/if}
					{#if href && !isNext}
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
					{#if isNext && href}
						<a
							class="btn btn-primary btn-solid btn-sm mt-2 hover:no-underline"
							{href}
							onclick={() => onaction?.(`step-open-${step.key}`)}
						>
							{title}
						</a>
					{/if}
				</span>
			</li>
		{/each}
	</ol>
	{#if done === steps.length}
		<p class="mt-3 text-small text-muted">{words.allDone}</p>
	{/if}
	<div class="mt-3">
		<PrintSheet label={words.print} onprint={() => onaction?.('steps-print')}>
			{#snippet sheet()}
				<div class="bookmarks">
					{#each [0, 1, 2] as copy (copy)}
						<div class="bookmark">
							<p class="bm-title">{words.heading}</p>
							<ol class="bm-list">
								{#each steps as step (step.key)}
									<li><span class="bm-box"></span>{words.items[step.key][0]}</li>
								{/each}
							</ol>
							<p class="bm-url">{shown}</p>
						</div>
					{/each}
				</div>
			{/snippet}
		</PrintSheet>
	</div>
</section>

<style>
	.steps {
		padding: 1.25rem;
	}
	/* The road: one line down the seals' column, gold as far as the reader
	   has come, dotted beyond. */
	.road {
		list-style: none;
		padding: 0;
	}
	.stop {
		position: relative;
		display: flex;
		align-items: flex-start;
		gap: 0.85rem;
		padding: 0.55rem 0.25rem 0.55rem 0.25rem;
	}
	.stop:not(:last-child)::before {
		content: '';
		position: absolute;
		inset-inline-start: calc(0.25rem + 0.8rem - 1px);
		top: 2.2rem;
		bottom: -0.6rem;
		border-inline-start: 2px dotted var(--border-strong);
	}
	.stop.done:not(:last-child)::before {
		border-inline-start: 2px solid var(--gold);
	}
	.stop.next {
		margin-block: 0.25rem;
		border-radius: var(--radius-card);
		background: var(--accent-soft);
		box-shadow: inset 0 0 0 1px var(--accent-soft-border);
	}
	.stop a {
		color: var(--text);
	}
	.stop a:hover {
		color: var(--accent);
	}
	.stop .btn-solid,
	.stop .btn-solid:hover {
		color: var(--accent-contrast);
	}
	.stop.done a,
	.stop.done span.font-semibold {
		color: var(--muted);
	}
	.seal {
		position: relative;
		z-index: 1;
		display: inline-grid;
		flex: none;
		place-items: center;
		width: 1.6rem;
		height: 1.6rem;
		margin-top: 0.1rem;
		border-radius: 50%;
		border: 1.5px solid var(--border-strong);
		background: var(--surface);
		color: var(--accent-contrast);
		cursor: pointer;
	}
	.seal:disabled {
		cursor: default;
	}
	.stop.next .seal {
		border: 2.5px solid var(--accent);
	}
	/* A finished step's seal: gold, with a thin inner ring like a stamp. */
	.stop.done .seal {
		border-color: var(--gold);
		background: var(--gold);
		color: var(--bg);
		box-shadow:
			inset 0 0 0 2px var(--gold),
			inset 0 0 0 3px color-mix(in srgb, var(--bg) 55%, transparent);
	}
	.seal.stamp {
		animation: stamp var(--duration-slow) cubic-bezier(0.2, 1.4, 0.4, 1);
	}
	@keyframes stamp {
		from {
			/* tilt-ok: a step's seal coming down at a slant, not a book cover; it lands straight */
			transform: scale(1.5) rotate(-12deg);
			opacity: 0.4;
		}
		to {
			transform: none;
			opacity: 1;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.seal.stamp {
			animation: none;
		}
	}
	.seal:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}

	/* The printed bookmark: three to a sheet, side by side, to cut apart. */
	@media print {
		.bookmarks {
			display: grid;
			grid-template-columns: repeat(3, minmax(0, 1fr));
		}
		.bookmark {
			box-sizing: border-box;
			height: 200mm;
			padding: 10mm 7mm;
			display: flex;
			flex-direction: column;
			break-inside: avoid;
		}
		.bookmark + .bookmark {
			border-inline-start: 1px dashed #777; /* hex-ok: the cut line */
		}
		.bm-title {
			font-size: 15pt;
			font-weight: 600;
			line-height: 1.2;
		}
		.bm-list {
			margin-top: 7mm;
			padding: 0;
			list-style: none;
			display: grid;
			gap: 5mm;
			font-size: 10.5pt;
			line-height: 1.3;
		}
		.bm-list li {
			display: flex;
			gap: 3mm;
		}
		.bm-box {
			flex: none;
			width: 4mm;
			height: 4mm;
			margin-top: 0.6mm;
			border: 1px solid #000; /* hex-ok: ink */
		}
		.bm-url {
			margin-top: auto;
			font-size: 9pt;
			letter-spacing: 0.03em;
		}
	}
</style>
