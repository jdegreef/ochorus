<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import Icon from '#lib/components/Icon.svelte';
	import { knownWords } from '#lib/newFaithSteps.ts';
	import type { KeyWord, NewFaithCopy } from '#lib/newFaith.ts';

	/**
	 * New to the Faith's ten words as flashcards (/new/, where the words are):
	 * one card at a time, the word on the front and its meaning on the back.
	 * "I know this one" is kept on this device (`knownWords`), and marking one
	 * ticks the first-week checklist's word step; nothing is scored or timed.
	 */
	let {
		words,
		copy,
		startOpen = false,
		onaction
	}: {
		words: readonly KeyWord[];
		copy: NonNullable<NewFaithCopy['cards']>;
		/** Show the deck at once, not behind its button (/new shows the cards
		 *  first and folds the list of ten under them). */
		startOpen?: boolean;
		onaction?: (action: string) => void;
	} = $props();

	let open = $state(untrack(() => startOpen));
	let at = $state(0);
	let flipped = $state(false);

	onMount(() => knownWords.load());

	const card = $derived(words[at]);
	const isKnown = $derived(!!card && knownWords.has(card.word));
	const knownHere = $derived(words.filter((w) => knownWords.has(w.word)).length);
	const count = (s: string, n: number) =>
		s.replace('%n%', String(n)).replace('%m%', String(words.length));

	function go(step: number) {
		at = (at + step + words.length) % words.length;
		flipped = false;
	}
	function toggleKnown() {
		onaction?.(isKnown ? 'word-unknown' : 'word-known');
		knownWords.toggle(card.word);
	}
</script>

{#if !open}
	<button
		type="button"
		class="btn btn-ghost mt-4"
		onclick={() => {
			open = true;
			onaction?.('cards-open');
		}}
	>
		<Icon name="layers" size={16} />
		{copy.open}
	</button>
{:else if card}
	<div class="deck mt-6 max-w-md" role="group" aria-label={copy.label}>
		<div class="flex items-baseline justify-between text-small text-muted">
			<span>{count(copy.card, at + 1)}</span>
			<span aria-live="polite">{count(copy.known, knownHere)}</span>
		</div>
		<button
			type="button"
			class="card mt-2 rounded-card border border-border bg-surface"
			class:flipped
			aria-pressed={flipped}
			onclick={() => {
				flipped = !flipped;
				if (flipped) onaction?.('card-flip');
			}}
		>
			{#if flipped}
				<span class="block text-small text-muted capitalize">{card.word}</span>
				<span class="mt-2 block text-body">{card.definition}</span>
			{:else}
				<span class="block font-display text-h2 font-semibold capitalize">{card.word}</span>
				<span class="mt-3 block text-small text-muted">{copy.tap}</span>
			{/if}
		</button>
		<div class="mt-3 flex flex-wrap items-center gap-2">
			<button type="button" class="btn btn-sm btn-ghost" onclick={() => go(-1)}>
				<Icon name="chevron-left" size={16} />
				{copy.back}
			</button>
			<button
				type="button"
				class="btn btn-sm btn-ghost"
				aria-pressed={isKnown}
				onclick={toggleKnown}
			>
				<Icon name="check" size={16} />
				{isKnown ? copy.knew : copy.know}
			</button>
			<button type="button" class="btn btn-sm btn-ghost ms-auto" onclick={() => go(1)}>
				{copy.next}
				<Icon name="chevron-right" size={16} />
			</button>
		</div>
	</div>
{/if}

<style>
	.card {
		display: grid;
		align-content: center;
		width: 100%;
		min-height: 11rem;
		padding: 1.5rem;
		text-align: center;
		cursor: pointer;
	}
	.card.flipped {
		background: var(--surface-2);
	}
	.card:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
</style>
