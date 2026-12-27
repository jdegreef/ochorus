<script lang="ts">
	import ModalShell from '#lib/components/ModalShell.svelte';
	import { passageHref } from '#lib/bible.ts';
	import { localizeHref } from '#lib/href.ts';
	import { HARD_DAY_VERSES, type HardDayKey, hardDayGroup } from '#lib/newFaith.ts';
	import type { AskingGroup, NewFaithCopy } from '#lib/newFaith.ts';
	import { HOLD_VERSES } from '#lib/newFaithVerses.ts';

	/**
	 * New to the Faith's "Having a hard day?" (/new/): one question, "What's
	 * going on?", and for each answer a verse from the ten to hold on to
	 * (where the page has them: English) and the articles that answer it, from
	 * the page's own "When it's hard" groups. Nothing is scored or kept. An
	 * answer the language has nothing for is not offered.
	 */
	let {
		copy,
		asking,
		withVerses,
		onClose,
		onaction
	}: {
		copy: NewFaithCopy['hardDay'];
		asking: readonly AskingGroup[];
		/** Whether to quote the ten verses (the page has them). */
		withVerses: boolean;
		onClose: () => void;
		onaction?: (action: string) => void;
	} = $props();

	const options = $derived(
		(Object.keys(copy.chips) as HardDayKey[]).filter(
			(k) => withVerses || asking.some((g) => g.key === hardDayGroup(k))
		)
	);
	let picked = $state<HardDayKey | null>(null);
	const verse = $derived(
		picked && withVerses ? HOLD_VERSES.find((v) => v.reference === HARD_DAY_VERSES[picked!]) : null
	);
	const articles = $derived(
		picked ? (asking.find((g) => g.key === hardDayGroup(picked!))?.articles ?? []) : []
	);
	const verseHref = $derived(verse ? passageHref(verse) : null);
</script>

<ModalShell {onClose} ariaLabelledby="nf-hard-h" width="30rem">
	<h2 id="nf-hard-h" class="font-display text-h3 font-semibold">{copy.heading}</h2>
	<div class="mt-3 flex flex-wrap gap-2">
		{#each options as k (k)}
			<button
				type="button"
				class="chip"
				class:active={picked === k}
				aria-pressed={picked === k}
				onclick={() => {
					picked = k;
					onaction?.(`hard-day-${k}`);
				}}
			>
				{copy.chips[k]}
			</button>
		{/each}
	</div>
	{#if picked}
		<div class="mt-4" aria-live="polite">
			{#if verse}
				<blockquote class="answer rounded-card font-display text-body">
					{verse.text}
					<span class="mt-2 block font-sans text-small font-semibold">
						{#if verseHref}<a href={localizeHref(verseHref)}>
								{verse.reference}
							</a>{:else}{verse.reference}{/if}
						<span class="font-normal text-muted">· OWB</span>
					</span>
				</blockquote>
			{/if}
			{#if articles.length}
				<p class="mt-4 text-small font-semibold text-muted">{copy.readNext}</p>
				<ul class="mt-1 flex flex-col gap-1.5">
					{#each articles as a (a.slug)}
						<li>
							<a
								href={localizeHref(`/articles/${a.slug}/`)}
								onclick={() => onaction?.('hard-day-read')}
							>
								{a.h1}
							</a>
						</li>
					{/each}
				</ul>
			{/if}
		</div>
	{/if}
	<div class="mt-5 flex justify-end">
		<button type="button" class="btn btn-ghost btn-sm" onclick={onClose}>{copy.close}</button>
	</div>
</ModalShell>

<style>
	.answer {
		padding: 0.9rem 1rem;
		background: var(--surface-2);
	}
</style>
