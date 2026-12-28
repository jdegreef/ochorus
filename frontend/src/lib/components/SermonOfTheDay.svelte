<script lang="ts">
	import { onMount } from 'svelte';
	import { getSermonOutline, listSermonPicks, type SermonPick } from '#lib/library-public.ts';
	import Portrait from '#lib/components/Portrait.svelte';
	import { getLang } from '#lib/lang.svelte.ts';
	import { readingTime } from '#lib/reading.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { portraitPosition } from '#lib/portraits.ts';
	import { pickDailySermon } from '#lib/dailySermon.ts';
	import SermonPlate from '#lib/components/SermonPlate.svelte';
	import { LISTEN_ENABLED } from '#lib/listenFlag.ts';

	const t = i18n.t;

	/**
	 * "Sermon of the day" — a daily pick from the sermon shelf, a different
	 * preacher each day (see #lib/dailySermon). Every visitor sees the same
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
	let {
		embedded = false,
		reserve = false,
		band = false,
		section = false
	}: {
		embedded?: boolean;
		reserve?: boolean;
		/**
		 * The Sermons shelf's pulpit band (sermons 30 ideas, #1): the night
		 * ground, the preacher's text above the title, and the sermon's own
		 * outline as I, II, III… from its main points, fetched for this one
		 * sermon after the pick (`?fields=outline`, never the body). A narrow
		 * box (the desktop rail, a phone) drops the outline by container width.
		 */
		band?: boolean;
		/**
		 * The band as a home section (`page-col` + top padding), for the
		 * signed-in home's quote pair: there it stands beside the quote card,
		 * the outline filling the column a short plate left empty.
		 */
		section?: boolean;
	} = $props();

	let pick = $state<SermonPick | null>(null);
	// The fetch has answered (with a pick or without): a reserve that would
	// otherwise shimmer "loading" for good after a failed or empty fetch goes.
	let settled = $state(false);
	let outline = $state<string[]>([]);
	let bandEl = $state<HTMLElement>();
	// The width below which the band's container query hides the outline
	// (the desktop rail, a phone): no fetch for points nobody would see.
	const OUTLINE_MIN_REM = 30;
	let outlineAsked = false;

	/** The band's content box is wide enough to show the outline. */
	function wide(el: HTMLElement): boolean {
		const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
		const box = getComputedStyle(el);
		const inner =
			el.clientWidth - parseFloat(box.paddingInlineStart) - parseFloat(box.paddingInlineEnd);
		return inner > OUTLINE_MIN_REM * rem;
	}

	async function loadOutline(slug: string) {
		outlineAsked = true;
		try {
			outline = (await getSermonOutline(slug, getLang())).main_points ?? [];
		} catch {
			outline = [];
		}
	}

	onMount(async () => {
		let p: SermonPick | null = null;
		try {
			p = pickDailySermon(await listSermonPicks(getLang()), new Date());
		} catch {
			p = null;
		}
		// Measured on the skeleton, which holds the outline's room: when the
		// band will show the outline, the band lands once with it.
		if (band && p && bandEl && wide(bandEl)) await loadOutline(p.slug);
		pick = p;
		settled = true;
	});

	// A band that was narrow or hidden at first (a filtered shelf hides the
	// rail; a phone turned sideways) fetches its outline once it widens.
	$effect(() => {
		const el = bandEl;
		if (!band || !pick || !el || outlineAsked) return;
		const slug = pick.slug;
		const ro = new ResizeObserver(() => {
			if (!outlineAsked && wide(el)) {
				ro.disconnect();
				loadOutline(slug);
			}
		});
		ro.observe(el);
		return () => ro.disconnect();
	});
</script>

{#snippet bandCard(pick: SermonPick)}
	<a
		href={localizeHref(`/sermons/${pick.slug}`)}
		class="sotd-band night-band hover:no-underline"
		bind:this={bandEl}
	>
		<div class="sotd-text">
			<p class="eyebrow sotd-eyebrow">{t('home.sermonOfDay')}</p>
			{#if pick.scripture_ref}<p class="sotd-ref">{pick.scripture_ref}</p>{/if}
			<h2 class="sotd-title">{pick.title}</h2>
			<p class="sotd-meta">
				{pick.author.name}{' · '}<span class="whitespace-nowrap">
					{readingTime(pick.word_count)}
				</span>
			</p>
			{#if outline.length}
				<ol class="sotd-outline">
					{#each outline as point, i (i)}<li>{point}</li>{/each}
				</ol>
			{/if}
			<span class="sotd-cta">{t('sermons.readSermon')}</span>
		</div>
		<Portrait
			slug={pick.author.slug}
			name={pick.author.name}
			url={pick.author.photo_url}
			px={112}
			tone="color"
			decorative
			loading="eager"
			class="sotd-face"
			initialsClass="text-h3"
		/>
	</a>
{/snippet}

{#snippet bandSkeleton()}
	<!-- The band's shape while the pick lands: the eyebrow is the same every
	     day, so it prints at build time; title and byline are bars. -->
	<div class="sotd-band night-band" aria-hidden="true" bind:this={bandEl}>
		<div class="sotd-text">
			<p class="eyebrow sotd-eyebrow">{t('home.sermonOfDay')}</p>
			<p class="sotd-ref"><span class="skeleton inline-block w-1/4 rounded-md">&nbsp;</span></p>
			<div class="sotd-title">
				<span class="skeleton inline-block w-3/5 rounded-md">&nbsp;</span>
			</div>
			<p class="sotd-meta"><span class="skeleton inline-block w-2/5 rounded-md">&nbsp;</span></p>
			<!-- The outline's and the button's room, hidden with them when narrow. -->
			<ol class="sotd-outline">
				{#each [70, 60, 75, 55] as w, i (i)}<li>
						<span class="skeleton inline-block rounded-md" style:width="{w}%">&nbsp;</span>
					</li>{/each}
			</ol>
			<span class="sotd-cta skeleton">&nbsp;</span>
		</div>
		<span class="sotd-face skeleton rounded-full"></span>
	</div>
{/snippet}

{#if pick && band}
	{#if section}<section class="page-col px-5 pt-14">
			{@render bandCard(pick)}
		</section>{:else}{@render bandCard(pick)}{/if}
{:else if band && reserve && !settled}
	{#if section}<section class="page-col px-5 pt-14" aria-hidden="true">
			{@render bandSkeleton()}
		</section>{:else}{@render bandSkeleton()}{/if}
{:else if pick}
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
	/* The pulpit band: the shared night ground (.night-band's tokens), as a
	   card rather than a page band, so its band rhythm is reset here. A query
	   container, so the rail's narrow column can drop the outline. */
	.sotd-band.night-band {
		display: flex;
		align-items: center;
		gap: 1.25rem;
		margin: 0;
		padding: 1.4rem 1.5rem;
		border-radius: var(--radius-card);
		container-type: inline-size;
		color: var(--text);
		text-decoration: none;
	}
	.sotd-text {
		flex: 1;
		min-width: 0;
	}
	.sotd-eyebrow {
		color: var(--gold);
	}
	.sotd-ref {
		margin-block-start: 0.6rem;
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-variant-caps: all-small-caps;
		letter-spacing: 0.06em;
		line-height: 1;
		color: var(--gold);
	}
	.sotd-title {
		margin-block-start: 0.25rem;
		font-family: var(--font-display);
		font-size: var(--fs-h1);
		font-weight: 600;
		line-height: 1.1;
		text-wrap: balance;
	}
	.sotd-meta {
		margin-block-start: 0.35rem;
		font-size: var(--fs-small);
		color: var(--muted);
	}
	.sotd-outline {
		margin-block: 1rem 0;
		padding-block-start: 0.85rem;
		padding-inline-start: 2.2em;
		border-block-start: 1px solid var(--border-strong);
		list-style: upper-roman;
		font-family: var(--font-display);
		font-size: var(--fs-body);
		line-height: 1.4;
	}
	.sotd-outline li + li {
		margin-block-start: 0.4rem;
	}
	.sotd-outline li::marker {
		color: var(--gold);
		font-weight: 600;
	}
	.sotd-cta {
		display: inline-block;
		margin-block-start: 1rem;
		padding: 0.45rem 1.1rem;
		border-radius: var(--radius-pill);
		background: var(--text);
		color: var(--bg);
		font-size: var(--fs-small);
		font-weight: 600;
		transition: background var(--duration-fast);
	}
	.sotd-band:hover .sotd-cta,
	.sotd-band:focus-visible .sotd-cta {
		background: var(--accent);
	}
	.sotd-band:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
	}
	.sotd-band :global(.sotd-face) {
		flex: none;
		width: 7rem;
		height: 7rem;
		padding: 3px;
		background: var(--bg);
		border: 1.5px solid var(--gold);
		border-radius: var(--radius-pill);
	}
	/* The rail (18–20rem) and a phone: no outline or button, a smaller face.
	   (30rem is OUTLINE_MIN_REM above: below it the outline isn't fetched.) */
	@container (max-width: 30rem) {
		.sotd-outline,
		.sotd-cta {
			display: none;
		}
		.sotd-title {
			font-size: var(--fs-h2);
			/* Two lines held: a narrow box (a phone, the rail) wraps most titles
			   to two, and the placeholder's one bar left everything under the
			   band to jump ~27px down when the pick landed. */
			min-height: 2.2em;
		}
		.sotd-band :global(.sotd-face) {
			width: 4rem;
			height: 4rem;
		}
	}
	/* The rail itself (20rem less padding): a tighter card. */
	@container (max-width: 19rem) {
		.sotd-title {
			font-size: var(--fs-h3);
		}
		.sotd-band :global(.sotd-face) {
			width: 3.25rem;
			height: 3.25rem;
		}
	}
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
