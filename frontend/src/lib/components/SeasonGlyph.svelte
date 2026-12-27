<svelte:options namespace="svg" />

<script lang="ts">
	import { FLAME_PATH } from '#lib/flamePath.ts';
	import type { SeasonDevice } from '#lib/seasonDevice.ts';

	/**
	 * One season's device (#lib/seasonDevice), drawn on a 12-unit grid in
	 * currentColor, for a caller's <svg> to place: the star of Christmas (a
	 * fainter one with its light gathering in Advent), the cross of Lent, the
	 * Easter lily and the Pentecost flame. Every one is symmetric, so none
	 * mirrors in a right-to-left locale.
	 */
	let { device }: { device: SeasonDevice } = $props();
	const STAR = 'M6 0L7.3 4.7L12 6L7.3 7.3L6 12L4.7 7.3L0 6L4.7 4.7Z';
</script>

{#if device === 'star'}
	<path d={STAR} />
{:else if device === 'advent'}
	<path d={STAR} opacity="0.5" />
	<circle cx="6" cy="6" r="1.5" />
{:else if device === 'cross'}
	<path d="M5.2 0.5h1.6v3.4h3v1.6h-3v6h-1.6v-6h-3V3.9h3z" />
{:else if device === 'lily'}
	<!-- Three petals flaring from the stem, a lily seen side-on. -->
	<path d="M6 8C4.6 5.5 4.8 2.5 6 0.5 7.2 2.5 7.4 5.5 6 8Z" />
	<path d="M6 8C4 7 1.5 5 0.5 2.5 2.5 3.5 4.5 5 6 8ZM6 8C8 7 10.5 5 11.5 2.5 9.5 3.5 7.5 5 6 8Z" />
	<path d="M5.5 8h1v3.5h-1z" />
{:else}
	<path d={FLAME_PATH} transform="translate(-3 0) scale(0.75)" />
{/if}
