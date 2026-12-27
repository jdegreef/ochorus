<script lang="ts">
	import Icon from '#lib/components/Icon.svelte';
	import PrintSheet from '#lib/components/PrintSheet.svelte';
	import { passageHref } from '#lib/bible.ts';
	import { localizeHref } from '#lib/href.ts';
	import { GROUNDS, GROUND_NAMES, type Ground } from '#lib/newFaithKeepsakes.ts';
	import { HOLD_VERSES } from '#lib/newFaithVerses.ts';
	import type { NewFaithCopy } from '#lib/newFaithCopy/types.ts';

	/**
	 * New to the Faith's "Ten verses to hold on to" (#lib/newFaithVerses),
	 * and the ways to keep them: each as a phone lock screen, drawn on the
	 * reader's device on one of four calm grounds (#lib/newFaithKeepsakes),
	 * and all ten as wallet cards printed on one sheet, to cut out and carry.
	 * Only where the page has the ten, which is English (their text is the
	 * OWB's).
	 */
	let {
		copy,
		lang,
		onaction
	}: {
		copy: NonNullable<NewFaithCopy['verses']>;
		lang: string;
		onaction?: (action: string) => void;
	} = $props();

	let ground = $state<Ground>('indigo');
	/** The verse being drawn, and the last one handed over. */
	let busy = $state<string | null>(null);
	let saved = $state<string | null>(null);

	async function save(reference: string, text: string) {
		busy = reference;
		saved = null;
		onaction?.(`wallpaper-${ground}`);
		try {
			const { shareWallpaper } = await import('#lib/newFaithKeepsakes.ts');
			const result = await shareWallpaper({
				text,
				reference,
				version: copy.version,
				ground,
				language: lang
			});
			if (result === 'shared' || result === 'downloaded') saved = reference;
		} finally {
			busy = null;
		}
	}
</script>

<section class="mt-14" aria-labelledby="nf-verses">
	<h2 id="nf-verses" class="text-h2">{copy.heading}</h2>
	<p class="mt-2 max-w-prose text-body text-muted">{copy.note}</p>

	{#if copy.keep}
		{@const k = copy.keep}
		<div class="keep mt-5 rounded-card border border-border bg-surface p-4">
			<p class="font-semibold">{k.heading}</p>
			<p class="mt-1 text-small text-muted">{k.note}</p>
			<div class="mt-3 flex flex-wrap items-center gap-3">
				<div class="flex gap-2" role="radiogroup" aria-label={k.ground}>
					{#each GROUND_NAMES as g (g)}
						<button
							type="button"
							role="radio"
							class="swatch"
							aria-checked={ground === g}
							aria-label={k.grounds[g]}
							title={k.grounds[g]}
							style="--top: {GROUNDS[g][0]}; --bottom: {GROUNDS[g][1]}"
							onclick={() => (ground = g)}
						></button>
					{/each}
				</div>
				<PrintSheet label={k.print} onprint={() => onaction?.('verses-print')}>
					{#snippet sheet()}
						<div class="wallet">
							{#each HOLD_VERSES as v (v.reference)}
								<div class="wcard">
									<p class="wtext">{v.text}</p>
									<p class="wref">{v.reference} · {copy.version}</p>
								</div>
							{/each}
						</div>
					{/snippet}
				</PrintSheet>
			</div>
		</div>
	{/if}

	<ol class="verses mt-6">
		{#each HOLD_VERSES as v (v.reference)}
			{@const href = passageHref(v)}
			<li class="rounded-card border border-border bg-surface p-4">
				<blockquote class="font-display text-body">{v.text}</blockquote>
				<p class="mt-2 text-small font-semibold">
					{#if href}
						<a href={localizeHref(href)} onclick={() => onaction?.('verse-open')}>{v.reference}</a>
					{:else}
						{v.reference}
					{/if}
					<span class="font-normal text-muted">· {copy.version}</span>
				</p>
				<p class="mt-1 text-small text-muted">{v.why}</p>
				{#if copy.keep}
					<button
						type="button"
						class="save mt-2 text-small"
						disabled={busy !== null}
						aria-busy={busy === v.reference}
						onclick={() => save(v.reference, v.text)}
					>
						<Icon name={saved === v.reference ? 'check' : 'download'} size={14} />
						{busy === v.reference
							? copy.keep.saving
							: saved === v.reference
								? copy.keep.saved
								: copy.keep.save}
					</button>
				{/if}
			</li>
		{/each}
	</ol>
</section>

<style>
	.verses {
		display: grid;
		gap: 1rem;
		list-style: none;
		padding: 0;
	}
	@media (min-width: 768px) {
		.verses {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}
	.swatch {
		width: 2rem;
		height: 2rem;
		border-radius: 50%;
		border: 2px solid var(--border);
		background: linear-gradient(160deg, var(--top), var(--bottom));
		cursor: pointer;
	}
	.swatch[aria-checked='true'] {
		border-color: var(--accent);
		box-shadow: 0 0 0 2px var(--accent-soft);
	}
	.swatch:focus-visible,
	.save:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
	.save {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		padding: 0;
		border: 0;
		background: none;
		color: var(--accent);
		font-weight: 600;
		cursor: pointer;
	}
	.save:disabled {
		opacity: 0.5;
		cursor: default;
	}

	/* The printed wallet cards: ten to a sheet, two across, each the size of
	   a card in a wallet (80 × 50 mm), with cut lines. */
	@media print {
		.wallet {
			display: grid;
			grid-template-columns: repeat(2, 80mm);
			grid-auto-rows: 50mm;
			justify-content: center;
		}
		.wcard {
			box-sizing: border-box;
			display: flex;
			flex-direction: column;
			justify-content: space-between;
			padding: 5mm 6mm;
			border: 1px dashed #777; /* hex-ok: the cut line */
			break-inside: avoid;
		}
		.wtext {
			font-size: 9pt;
			line-height: 1.35;
		}
		.wref {
			font-size: 8pt;
			font-weight: 600;
		}
	}
</style>
