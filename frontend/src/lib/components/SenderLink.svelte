<script lang="ts">
	import Icon from '#lib/components/Icon.svelte';
	import { NAME_MAX, NOTE_MAX, senderLink } from '#lib/newFaithLife.svelte.ts';
	import type { NewFaithCopy } from '#lib/newFaith.ts';

	/**
	 * "Add your name and a note" (/new/'s share section): the page's link,
	 * carrying the sender's name and a line of their own (#lib/newFaithLife),
	 * so the friend who opens it is greeted by them at the top of the page,
	 * and can send their Day 7 card back to them. Nothing is stored anywhere:
	 * the words travel in the link itself.
	 */
	let {
		copy,
		pageUrl,
		onaction
	}: {
		copy: NewFaithCopy['sender'];
		pageUrl: string;
		onaction?: (action: string) => void;
	} = $props();

	let name = $state('');
	let note = $state('');
	let copied = $state(false);
	let field: HTMLInputElement | undefined = $state();
	const link = $derived(name.trim() ? senderLink(pageUrl, { name, note }) : pageUrl);

	async function copyLink() {
		onaction?.('sender-copy');
		try {
			await navigator.clipboard.writeText(link);
			copied = true;
		} catch {
			field?.select();
		}
	}
</script>

<div class="sender rounded-card border border-border bg-surface">
	<h3 class="font-display text-h3 font-semibold">{copy.heading}</h3>
	<p class="mt-1 text-small text-muted">{copy.body}</p>
	<div class="mt-3 grid gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
		<label class="flex flex-col gap-1 text-small text-muted">
			{copy.name}
			<input
				class="field"
				bind:value={name}
				maxlength={NAME_MAX}
				autocomplete="given-name"
				oninput={() => (copied = false)}
			/>
		</label>
		<label class="flex flex-col gap-1 text-small text-muted">
			{copy.note}
			<input
				class="field"
				bind:value={note}
				maxlength={NOTE_MAX}
				oninput={() => (copied = false)}
			/>
		</label>
	</div>
	<div class="mt-3 flex flex-wrap items-center gap-3">
		<input
			bind:this={field}
			class="field min-w-0 flex-1 text-small"
			readonly
			value={link}
			aria-label={copy.linkLabel}
			onfocus={(e) => e.currentTarget.select()}
		/>
		<button type="button" class="btn btn-sm" disabled={!name.trim()} onclick={copyLink}>
			<Icon name={copied ? 'check' : 'share'} size={15} />
			{copied ? copy.copied : copy.copy}
		</button>
	</div>
</div>

<style>
	.sender {
		padding: 1.25rem;
	}
</style>
