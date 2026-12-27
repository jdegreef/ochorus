<script lang="ts">
	import { tick, type Snippet } from 'svelte';
	import Icon from '#lib/components/Icon.svelte';
	import { portal } from '#lib/actions/portal.ts';
	import { IS_APP } from '#lib/platform/index.ts';

	/**
	 * A button that prints one sheet of the caller's own making: New to the
	 * Faith's seven-day bookmark and its wallet verse cards. PrintFlyer's way
	 * (its model): the sheet is drawn into the page only while printing,
	 * portalled to <body> so the print rule can hide everything else
	 * (`html.print-sheet`), and taken away after. The phone apps' WebView has
	 * no print(), so there the button isn't shown.
	 *
	 * The sheet's own layout is the caller's, in a `:global(.print-sheet …)`
	 * rule under `@media print`; on paper it is black ink on white whatever
	 * the screen theme.
	 */
	let {
		label,
		onprint,
		sheet
	}: {
		label: string;
		onprint?: () => void;
		/** What goes on the paper. */
		sheet: Snippet;
	} = $props();

	let printing = $state(false);

	async function print() {
		printing = true;
		await tick();
		const html = document.documentElement;
		html.classList.add('print-sheet');
		const done = () => {
			html.classList.remove('print-sheet');
			printing = false;
			removeEventListener('afterprint', done);
		};
		addEventListener('afterprint', done);
		onprint?.();
		window.print();
	}
</script>

{#if !IS_APP}
	<button type="button" class="btn btn-ghost btn-sm" onclick={print}>
		<Icon name="print" size={15} />
		{label}
	</button>
{/if}

{#if printing}
	<div class="print-sheet" use:portal aria-hidden="true">{@render sheet()}</div>
{/if}

<style>
	.print-sheet {
		display: none;
	}
	@media print {
		/* While a sheet prints, it is the only thing on the paper. */
		:global(html.print-sheet body > *:not(.print-sheet)) {
			display: none !important;
		}
		.print-sheet {
			display: block;
			color: #000; /* hex-ok: ink on paper, whatever the screen theme */
			background: #fff; /* hex-ok: paper */
			font-family: var(--font-display, Georgia, serif);
		}
	}
</style>
