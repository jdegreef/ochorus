<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import { glossaryHref } from '#lib/glossary.ts';
	import { define } from '#lib/define.svelte.ts';
	import { focusTrap } from '#lib/actions/focusTrap.ts';
	import { fitPopover } from '#lib/actions/fitPopover.ts';
	import { portal } from '#lib/actions/portal.ts';
	import { i18n } from '#lib/i18n.svelte.ts';

	const t = i18n.t;
	let card = $state<HTMLDivElement>();

	function onKey(e: KeyboardEvent) {
		if (e.key === 'Escape') define.close();
	}
	function onPointerDown(e: MouseEvent) {
		if (define.open && card && !card.contains(e.target as Node)) define.close();
	}
</script>

<svelte:window onkeydown={onKey} onmousedown={onPointerDown} />

{#if define.open}
	<div
		bind:this={card}
		class="define-pop"
		use:portal
		style:left="{define.left}px"
		use:fitPopover={{ top: define.top, height: define.height }}
		role="dialog"
		aria-label="{t('reader.definition')}: {define.word}"
		use:focusTrap={{ onEscape: () => define.close() }}
	>
		<div class="flex items-baseline justify-between gap-3">
			<span class="define-word">{define.word}</span>
			{#if define.result?.phonetic}
				<span class="text-small text-muted">{define.result.phonetic}</span>
			{/if}
			<button class="define-close" onclick={() => define.close()} aria-label={t('a11y.close')}><Icon name="close" size={14} /></button>
		</div>

		{#if define.loading}
			<p class="mt-2 text-small text-muted">…</p>
		{:else if define.result && define.result.entries.length}
			{#each define.result.entries as entry, i (i)}
				<p class="mt-2 text-small leading-relaxed text-text">
					{#if entry.partOfSpeech}<em class="text-muted">{entry.partOfSpeech} · </em>{/if}
					{entry.text}
				</p>
			{/each}
			<p class="mt-2 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
				<span class="eyebrow text-muted">
					{define.result.source === 'glossary' ? t('reader.glossarySource') : t('reader.dictionarySource')}
				</span>
				{#if define.result.term}
					<!-- The word's own glossary page: its examples across the library. -->
					<a class="text-small" href={glossaryHref(define.result.term)} onclick={() => define.close()}
						>{t('glossary.more')} <Arrow /></a
					>
				{/if}
			</p>
		{:else}
			<p class="mt-2 text-small text-muted">{t('reader.noDefinition')}</p>
		{/if}
	</div>
{/if}

<style>
	.define-pop {
		position: absolute;
		z-index: var(--z-floating);
		width: min(22rem, calc(100vw - 2rem));
		transform: translateX(-50%);
		overflow-y: auto;
		overscroll-behavior: contain;
		padding: 0.9rem 1rem;
		border-radius: var(--radius-card);
		border: 1px solid var(--border);
		background: var(--surface);
		box-shadow: var(--shadow-popover);
	}
	.define-word {
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-weight: 600;
		color: var(--text);
	}
	.define-close {
		margin-inline-start: auto;
		padding: 0 0.25rem;
		color: var(--muted);
		cursor: pointer;
	}
	.define-close:hover {
		color: var(--text);
	}
</style>
