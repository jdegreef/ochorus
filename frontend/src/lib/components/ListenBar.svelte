<script lang="ts">
	import { onDestroy } from 'svelte';
	import Icon from '#lib/components/Icon.svelte';
	import { listen, RATES } from '#lib/listen.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { portal } from '#lib/actions/portal.ts';

	let barEl = $state<HTMLElement>();

	/**
	 * Publish this bar's height as --listenbar-h so fixed bottom chrome (the PWA
	 * toast stack) can clear it. Measured rather than assumed: the bar's height
	 * moves with the type scale and the touch-target minimums.
	 */
	$effect(() => {
		if (!barEl) return;
		const root = document.documentElement;
		const ro = new ResizeObserver(([entry]) => {
			root.style.setProperty('--listenbar-h', `${Math.round(entry.target.getBoundingClientRect().height)}px`);
		});
		ro.observe(barEl);
		return () => {
			ro.disconnect();
			root.style.removeProperty('--listenbar-h');
		};
	});

	onDestroy(() => {
		if (typeof document !== 'undefined') {
			document.documentElement.style.removeProperty('--listenbar-h');
		}
	});

	const t = i18n.t;

	// Cycle through the notable speeds on tap — quicker than the Settings slider
	// mid-listen. Jumps to the next preset above the current rate (which may be an
	// off-preset slider value), wrapping back to the slowest.
	function cycleRate() {
		listen.setRate(RATES.find((r) => r > listen.rate) ?? RATES[0]);
	}
</script>

{#if listen.status !== 'idle'}
	<div class="reader-dock listen-bar" role="region" aria-label={t('reader.listen')} bind:this={barEl} use:portal>
		<div class="mx-auto flex max-w-3xl items-center gap-2 px-4 py-2.5">
			<button
				class="btn btn-sm btn-primary rounded-full"
				onclick={() => listen.toggle()}
				aria-label={listen.status === 'playing' ? t('reader.pause') : t('reader.resume')}
			>
				<Icon name={listen.status === 'playing' ? 'pause' : 'play'} size={16} />
			</button>

			<button class="btn btn-icon btn-ghost" onclick={() => listen.skip(-1)} aria-label={t('reader.prevParagraph')}>
				<Icon name="skip-back" size={18} />
			</button>
			<button class="btn btn-icon btn-ghost" onclick={() => listen.skip(1)} aria-label={t('reader.nextParagraph')}>
				<Icon name="skip-forward" size={18} />
			</button>

			<span class="min-w-0 flex-1 truncate text-small text-muted">
				{listen.current + 1} / {listen.total}
			</span>

			<button
				class="btn btn-sm btn-ghost tabular-nums"
				onclick={cycleRate}
				aria-label={t('reader.speed')}
				title={t('reader.speed')}
			>
				{listen.rate}×
			</button>

			<!-- Voice is chosen in Settings → Reading → Listen. -->

			<select
				class="field tabular-nums"
				class:is-active={listen.sleepMinutes > 0}
				value={listen.sleepMinutes}
				onchange={(e) => listen.setSleep(Number(e.currentTarget.value))}
				aria-label={t('reader.sleepTimer')}
				title={t('reader.sleepTimer')}
			>
				<option value={0}>🌙</option>
				<option value={5}>5m</option>
				<option value={15}>15m</option>
				<option value={30}>30m</option>
				<option value={60}>60m</option>
			</select>

			<button class="btn btn-icon btn-ghost" onclick={() => listen.stop()} aria-label={t('reader.stopListening')}>
				<Icon name="close" size={18} />
			</button>
		</div>
	</div>
{/if}

<style>
	/* Chrome (fixed dock, glass, border) comes from `.reader-dock` in app.css;
	   only the safe-area inset is the bar's own. */
	.listen-bar {
		padding-bottom: env(safe-area-inset-bottom);
	}
</style>
