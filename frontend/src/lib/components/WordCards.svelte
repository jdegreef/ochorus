<script lang="ts">
	import { onMount } from 'svelte';
	import Icon from '$lib/components/Icon.svelte';
	import { knownWords } from '$lib/newFaithWords.svelte';

	/**
	 * New to the Faith's ten words as flashcards (/new/, English, like the
	 * glossary they come from): one card at a time, the word on the front and
	 * its meaning on the back. "I know this one" is kept on this device
	 * ($lib/newFaithWords); nothing is scored or timed.
	 *
	 * English strings live here, not in $lib/newFaithCopy: the deck only
	 * appears where the glossary does, which is English.
	 */
	let {
		words,
		define,
		onaction
	}: {
		words: readonly string[];
		define: (word: string) => string;
		onaction?: (action: string) => void;
	} = $props();

	let open = $state(false);
	let at = $state(0);
	let flipped = $state(false);
	// Read after mount: the prerendered page draws every card unknown.
	let mounted = $state(false);
	onMount(() => (mounted = true));
	const known = $derived(mounted ? knownWords.list : []);

	const word = $derived(words[at] ?? '');
	const knownHere = $derived(words.filter((w) => known.includes(w)).length);

	function go(step: number) {
		at = (at + step + words.length) % words.length;
		flipped = false;
	}
	function toggleKnown() {
		onaction?.(known.includes(word) ? 'word-unknown' : 'word-known');
		knownWords.toggle(word);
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
		Practise them as flashcards
	</button>
{:else}
	<div class="deck mt-6 max-w-md" role="group" aria-label="Flashcards">
		<div class="flex items-baseline justify-between text-small text-muted">
			<span>Card {at + 1} of {words.length}</span>
			<span aria-live="polite">{knownHere} of {words.length} known</span>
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
				<span class="block text-small text-muted capitalize">{word}</span>
				<span class="mt-2 block text-body">{define(word)}</span>
			{:else}
				<span class="block font-display text-h2 font-semibold capitalize">{word}</span>
				<span class="mt-3 block text-small text-muted">Tap to see what it means</span>
			{/if}
		</button>
		<div class="mt-3 flex flex-wrap items-center gap-2">
			<button type="button" class="btn btn-sm btn-ghost" onclick={() => go(-1)}>
				<Icon name="chevron-left" size={16} /> Back
			</button>
			<button
				type="button"
				class="btn btn-sm btn-ghost"
				aria-pressed={known.includes(word)}
				onclick={toggleKnown}
			>
				<Icon name="check" size={16} />
				{known.includes(word) ? 'Known' : 'I know this one'}
			</button>
			<button type="button" class="btn btn-sm btn-ghost ms-auto" onclick={() => go(1)}>
				Next <Icon name="chevron-right" size={16} />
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
