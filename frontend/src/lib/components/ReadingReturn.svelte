<script lang="ts">
	import { appNav } from '#lib/appNav.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import Icon from '#lib/components/Icon.svelte';

	/**
	 * "Back to reading · After His Heart" (app-navigation idea #4): offered on
	 * every page after a link out of a chapter or sermon — a glossary word, an
	 * author, a verse page — until the reader goes back to a reading surface or
	 * closes it. The chapter's own address is enough: the reader reopens it at
	 * the saved place. The layout decides when (appNav.detour).
	 */
	const t = i18n.t;
	const detour = $derived(appNav.detour);
</script>

{#if detour}
	<div class="reading-return">
		<a href={detour.href} class="go">
			<Icon name="chevron-left" size={16} />
			<span>{t('nav.backToReading')}</span>
			<span class="title"><bdi>{detour.title}</bdi></span>
		</a>
		<button class="close" aria-label={t('a11y.close')} onclick={() => (appNav.detour = null)}>
			<Icon name="close" size={16} />
		</button>
	</div>
{/if}

<style>
	.reading-return {
		position: fixed;
		z-index: var(--z-floating);
		inset-inline: 0;
		bottom: calc(max(var(--tabbar-h, 0px), env(safe-area-inset-bottom, 0px)) + 1rem);
		margin-inline: auto;
		width: max-content;
		max-width: calc(100vw - 2rem);
		display: flex;
		align-items: center;
		background: var(--text);
		color: var(--bg);
		border-radius: var(--radius-pill);
		box-shadow: var(--shadow-popover);
		font-size: var(--fs-small);
	}
	.go {
		display: flex;
		align-items: center;
		gap: 0.35rem;
		min-height: 2.75rem;
		padding-inline: 1rem 0.25rem;
		color: inherit;
		font-weight: 600;
		min-width: 0;
	}
	.go:hover {
		text-decoration: none;
	}
	.title {
		font-weight: 400;
		opacity: 0.8;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		min-width: 0;
	}
	.title::before {
		content: '· ';
	}
	.close {
		display: grid;
		place-items: center;
		width: 2.75rem;
		height: 2.75rem;
		flex: none;
		background: none;
		border: 0;
		color: inherit;
		opacity: 0.75;
		cursor: pointer;
	}
	@media print {
		.reading-return {
			display: none;
		}
	}
</style>
