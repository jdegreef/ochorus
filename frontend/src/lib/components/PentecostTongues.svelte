<script lang="ts">
	import { onMount } from 'svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { LOCALE_NAMES } from '#lib/lang.svelte.ts';
	import { locales, getTextDirection } from '#lib/paraglide/runtime.js';
	import { feastVerse, type FeastVerseText } from '#lib/holyDays.ts';

	/**
	 * Whit Sunday, under the home hero's greeting (seasonal idea #15): "each one
	 * heard them speaking in their own language" (Acts 2:6) in every language
	 * the library speaks, each in that language's own Bible. Loaded on the day
	 * only (fourteen small files, #lib/feast-verses).
	 */
	const t = i18n.t;
	let tongues = $state<{ lang: string; verse: FeastVerseText }[]>([]);

	onMount(() => {
		void Promise.all(
			locales.map(async (lang) => ({ lang, verse: await feastVerse(lang, 'tongues') }))
		).then(
			(all) => (tongues = all.flatMap((x) => (x.verse ? [{ lang: x.lang, verse: x.verse }] : [])))
		);
	});
</script>

{#if tongues.length}
	<div class="page-col relative px-5 pb-9">
		<p class="eyebrow heading mb-3">{t('holyDay.tongues')}</p>
		<ul role="list" class="tongues m-0 grid list-none gap-3 p-0">
			{#each tongues as { lang, verse } (lang)}
				<li class="tongue" {lang} dir={getTextDirection(lang)}>
					<span class="name text-micro">
						{LOCALE_NAMES[lang] ?? lang} · {verse.book}
						{verse.passage}
					</span>
					<span class="mt-1 block font-display text-small">{verse.text}</span>
				</li>
			{/each}
		</ul>
	</div>
{/if}

<style>
	.heading {
		color: var(--hero-ink);
	}
	.tongues {
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr));
	}
	.tongue {
		padding: 0.7rem 0.85rem;
		border-radius: var(--radius-sm);
		background: color-mix(in srgb, var(--hero-ink) 8%, transparent);
		color: var(--hero-ink);
	}
	.name {
		display: block;
		color: color-mix(in srgb, var(--hero-ink) 75%, transparent);
	}
</style>
