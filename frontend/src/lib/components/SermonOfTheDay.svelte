<script lang="ts">
	import { onMount } from 'svelte';
	import { listSermonPicks, type SermonPick } from '$lib/library-public';
	import { getLang } from '$lib/lang.svelte';
	import { readingTime } from '$lib/reading';
	import { i18n } from '$lib/i18n.svelte';
	import { localizeHref } from '$lib/href';
	import { portraitPosition } from '$lib/portraits';
	import { pickDailySermon } from '$lib/dailySermon';
	import SermonPlate from '$lib/components/SermonPlate.svelte';
	import { LISTEN_ENABLED } from '$lib/listenFlag';

	const t = i18n.t;

	/**
	 * "Sermon of the day" — a daily pick from the sermon shelf, a different
	 * preacher each day (see $lib/dailySermon). Every visitor sees the same
	 * sermon all day and it advances at midnight with no manual step. Fetched
	 * CLIENT-SIDE: the homepage is prerendered, and baking the pick at build
	 * time would freeze it on whatever day the site last deployed.
	 */
	// `embedded` drops the home-page section chrome (own max-width + top
	// padding) so the card can sit inside another page's column (e.g. the
	// sermons shelf) without fighting its container. `reserve` holds the
	// panel's height until the pick lands, for a caller that heads its page
	// with it (the sermons shelf), so the content below doesn't jump. The list
	// is always fetched fresh, even there: the shelf's own copy is the
	// prerendered snapshot, and picking from a list of a different length
	// than the home page's would show two different sermons of the day.
	let { embedded = false, reserve = false }: { embedded?: boolean; reserve?: boolean } = $props();

	let pick = $state<SermonPick | null>(null);
	// The fetch has answered (with a pick or without): a reserve that would
	// otherwise shimmer "loading" for good after a failed or empty fetch goes.
	let settled = $state(false);

	onMount(async () => {
		try {
			pick = pickDailySermon(await listSermonPicks(getLang()), new Date());
		} catch {
			pick = null;
		}
		settled = true;
	});
</script>

{#if pick}
	<section class={embedded ? '' : 'page-col px-5 pt-14'}>
		<!-- The plate IS this panel's card, so the hover affordance the old
		     bordered box had has to live here — the plate itself heads a page
		     more often than it is a link, and shouldn't assume it is one. Same
		     moves as .shelf-card:hover, mixed off the plate's own hue. -->
		<a href={localizeHref(`/sermons/${pick.slug}`)} class="plate-link block hover:no-underline">
			<SermonPlate
				slug={pick.slug}
				scriptureRef={pick.scripture_ref}
				title={pick.title}
				compact
				portrait={pick.author.photo_url
					? { src: pick.author.photo_url, pos: portraitPosition(pick.author.slug) }
					: null}
			>
				<p class="eyebrow mb-2 text-accent">
					{t('home.sermonOfDay')}
				</p>
				<h2 class="text-h2 mb-1">{pick.title}</h2>
				<p class="text-small text-muted">
					<!-- The separators are expressions: text at an {#if} block boundary gets
					     its leading whitespace trimmed by the compiler, which rendered
					     "A. B. Simpson· 1 Kings" with the space missing. -->
					{pick.author.name}{#if pick.scripture_ref}{` · ${pick.scripture_ref}`}{/if}
					· {readingTime(
						pick.word_count
					)}{#if LISTEN_ENABLED}{` — ${t('home.sermonReadOrListen')} ▶`}{/if}
				</p>
			</SermonPlate>
		</a>
	</section>
{:else if reserve && !settled}
	<!-- Holding the panel's place until the pick lands (it is chosen on mount,
	     above), so the caller's list doesn't jump down a moment after load. -->
	<!-- A skeleton of the card, not an empty panel: the eyebrow is real (it
	     is the same every day, so it prints at build time), the title and
	     byline are parchment bars, and the chip waits at the far end — so the
	     box reads as "loading" and holds the card's own shape. -->
	<div class="sotw-placeholder rounded-card border border-border" aria-hidden="true">
		<div class="min-w-0 flex-1">
			<p class="eyebrow mb-2 text-accent">{t('home.sermonOfDay')}</p>
			<div class="text-h2 mb-1">
				<span class="skeleton inline-block w-3/5 rounded-md">&nbsp;</span>
			</div>
			<div class="text-small">
				<span class="skeleton inline-block w-2/5 rounded-md">&nbsp;</span>
			</div>
		</div>
		<span class="sotw-chip skeleton rounded-full"></span>
	</div>
{/if}

<style>
	/* The compact plate's resting height, measured: eyebrow, a one-line h2 and
	   the byline on desktop (114px); at phone width (SermonPlate's 30rem
	   breakpoint) the title wraps to two lines (166px). A very long title on a
	   narrow phone can wrap to three, so a small shift is still possible there. */
	.sotw-placeholder {
		display: flex;
		align-items: center;
		gap: 1rem;
		padding: 1rem 1.15rem;
		min-height: 7.125rem;
	}
	/* The compact plate's chip (SermonPlate: 3.5rem, 3rem on a phone). */
	.sotw-chip {
		flex: none;
		width: 3.5rem;
		height: 3.5rem;
	}
	@media (max-width: 30rem) {
		.sotw-placeholder {
			gap: 0.9rem;
			padding: 1rem 1.05rem;
			min-height: 10.375rem;
		}
		.sotw-chip {
			width: 3rem;
			height: 3rem;
		}
	}
	/* The lift language (STYLE_GUIDE §5 → "Card hover"), hue-mixed like
	   .shelf-card — but it cannot wear the shared .card-lift:hover, because the
	   thing that lifts (the nested .sermon-plate) is not the thing that takes the
	   interaction: the <a> is, and it must lift the plate on BOTH pointer hover
	   and keyboard :focus-visible (the plate is not focusable). So the recipe is
	   restated here against the parent trigger; the values match .shelf-card's
	   hue lift on purpose. */
	.plate-link > :global(.sermon-plate) {
		transition:
			border-color var(--duration-fast),
			box-shadow var(--duration-fast),
			transform var(--duration-fast);
	}
	.plate-link:hover > :global(.sermon-plate),
	.plate-link:focus-visible > :global(.sermon-plate) {
		border-color: color-mix(in srgb, var(--band-hue) 55%, var(--border));
		box-shadow: 0 6px 20px -12px color-mix(in srgb, var(--band-hue) 70%, transparent);
		transform: translateY(-2px);
	}
	@media (prefers-reduced-motion: reduce) {
		.plate-link:hover > :global(.sermon-plate),
		.plate-link:focus-visible > :global(.sermon-plate) {
			transform: none;
		}
	}
</style>
