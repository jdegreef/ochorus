<script lang="ts">
	import { getLang } from '#lib/lang.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { contentLang, readingTime } from '#lib/reading.ts';
	import { NEEDS, shownNeeds, needLabelKey, loadNeedPicks, type NeedPick, type NeedPicks } from '#lib/needFinder.ts';
	import SectionHeader from '#lib/components/SectionHeader.svelte';
	import BookCover from '#lib/components/BookCover.svelte';
	import Portrait from '#lib/components/Portrait.svelte';
	import Arrow from '#lib/components/Arrow.svelte';
	import { TOPIC_META } from '#lib/emblemNames.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';

	/**
	 * "What do you need today?" — a row of situations ("I'm anxious", "Prayer
	 * feels dry"), each one press away from three picks out of its topic shelf:
	 * a short read, a book, and a plan, article or life — then "More on <topic>".
	 * The curation is `#lib/needFinder`; this only draws it.
	 *
	 * `needs` is the ids this language can answer (`availableNeeds`); fewer than
	 * three and it renders nothing. No chip is chosen in the baked HTML, so the
	 * prerendered page carries only the chips and hydration fetches nothing: the
	 * picks load on the first press (one topic, plus the plan list once).
	 *
	 * `place`: on the home page it is a section with a "All topics →" header; at
	 * the top of /topics it sits under the page header as a secondary section
	 * (`h2.section-label`, page-design), with no link to the page it is on.
	 */
	let { needs, place = 'home' }: { needs: readonly string[]; place?: 'home' | 'topics' } = $props();

	const t = i18n.t;
	const shown = $derived(shownNeeds(needs));

	let selected = $state<string | null>(null);
	let result = $state<NeedPicks | null>(null);
	let failed = $state(false);

	async function choose(id: string) {
		if (selected === id) {
			// Pressing the chosen chip again closes the picks.
			selected = null;
			return;
		}
		const need = NEEDS.find((n) => n.id === id);
		if (!need) return;
		selected = id;
		result = null;
		failed = false;
		try {
			const picks = await loadNeedPicks(need, getLang());
			if (selected === id) result = picks;
		} catch {
			if (selected === id) failed = true;
		}
	}

	function retry() {
		const id = selected;
		selected = null;
		if (id) void choose(id);
	}

	const EYEBROW: Record<NeedPick['kind'], string> = {
		shortRead: 'home.need.shortRead',
		book: 'home.need.book',
		plan: 'home.need.plan',
		article: 'home.need.article',
		life: 'home.need.life'
	};

	function byline(p: NeedPick): string {
		const parts = [p.byline];
		if (p.chapter) parts.push(`${t('continue.chapter')} ${p.chapter}`);
		else if (p.words) parts.push(readingTime(p.words));
		return parts.filter(Boolean).join(' · ');
	}
</script>

{#if shown.length}
	<section class={place === 'home' ? 'page-col px-5 pt-14' : 'mb-12'}>
		{#if place === 'home'}
			<SectionHeader
				title={t('home.need.title')}
				href={localizeHref('/topics')}
				linkText={t('home.allTopics')}
			/>
		{:else}
			<h2 class="section-label">{t('home.need.title')}</h2>
		{/if}
		<!-- On home, tiles rather than filter chips (design review 2026-11, #19):
		     the most personal way into the library, at a size a thumb finds
		     (44px and up). /topics keeps the chips under its own header. -->
		<div
			class={place === 'home' ? 'need-tiles' : 'flex flex-wrap gap-2'}
			role="group"
			aria-label={t('home.need.title')}
		>
			{#each shown as need (need.id)}
				<!-- A home tile wears its topic's emblem and a wash of its accent
				     (beauty review #39), as TopicPill does: the static file, not
				     <Emblem>, so the home does not pull every drawing. -->
				{@const meta = place === 'home' ? TOPIC_META[need.topic] : undefined}
				<button
					type="button"
					class={place === 'home' ? 'need-tile' : 'chip'}
					class:has-emblem={!!meta}
					class:active={selected === need.id}
					style:--topic-accent={meta?.accent}
					aria-pressed={selected === need.id}
					aria-controls="need-finder-picks"
					onclick={() => choose(need.id)}
					>{#if meta}<img
							src="/emblems/{meta.emblem}.svg"
							alt=""
							width="40"
							height="40"
							loading="lazy"
							use:hydrateSrc={{ src: `/emblems/${meta.emblem}.svg` }}
						/>{/if}{t(needLabelKey(need.id))}</button
				>
			{/each}
		</div>

		<div id="need-finder-picks" aria-live="polite" aria-busy={!!selected && !result && !failed}>
			{#if selected && result && result.picks.length}
				<ul role="list" class="picks m-0 mt-6 grid list-none gap-3 p-0 md:grid-cols-3">
					{#each result.picks as pick (pick.kind)}
						<li>
							<a class="pick group" href={localizeHref(pick.href)}>
								{#if pick.portrait || pick.cover}<span class="pick-art" aria-hidden="true">
									{#if pick.portrait}
										<Portrait
											slug={pick.portrait.slug}
											name={pick.portrait.name}
											url={pick.portrait.photo_url}
											px={56}
											tone="hover"
											decorative
											class="aspect-square h-auto w-full rounded-full"
										/>
									{:else if pick.cover}
										<BookCover book={pick.cover} rounded="rounded-sm" />
									{/if}
								</span>{/if}
								<span class="min-w-0">
									<span class="eyebrow block text-accent">{t(EYEBROW[pick.kind])}</span>
									<span class="pick-title mt-1 line-clamp-2" lang={contentLang(pick.language) || undefined} dir="auto"
										>{pick.title}</span
									>
									{#if byline(pick)}
										<span class="mt-1 block truncate text-small text-muted">{byline(pick)}</span>
									{/if}
								</span>
							</a>
						</li>
					{/each}
				</ul>
				<a
					class="mt-4 inline-block text-small font-semibold text-accent"
					href={localizeHref(`/topics/${result.topic.slug}`)}
					>{t('home.need.more').replace('%topic%', result.topic.title)}&nbsp;<Arrow /></a
				>
			{:else if selected && failed}
				<p class="mt-6 text-small text-muted">
					{t('common.loadError')}
					<button type="button" class="font-semibold text-accent" onclick={retry}>{t('error.tryAgain')}</button>
				</p>
			{:else if selected && !result}
				<!-- The picks' shape while their shelf loads. -->
				<div class="mt-6 grid gap-3 md:grid-cols-3" aria-hidden="true">
					{#each [0, 1, 2] as i (i)}
						<div class="pick">
							<span class="pick-art skeleton aspect-[3/4] rounded-sm"></span>
							<span class="flex-1">
								<span class="skeleton block h-3 w-20 rounded"></span>
								<span class="skeleton mt-2 block h-5 w-3/4 rounded"></span>
								<span class="skeleton mt-2 block h-4 w-1/2 rounded"></span>
							</span>
						</div>
					{/each}
				</div>
			{/if}
		</div>
	</section>
{/if}

<style>
	.need-tiles {
		display: grid;
		/* Seven fit one row at the page's width (no tile left alone on a second). */
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 9rem), 1fr));
		gap: 0.625rem;
	}
	/* A phone fits two a row: an odd last tile takes the whole row rather
	   than sitting alone beside a gap. */
	@media (max-width: 39.99rem) {
		.need-tiles {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
		.need-tile:last-child:nth-child(odd) {
			grid-column: 1 / -1;
		}
	}
	.need-tile {
		display: flex;
		align-items: center;
		min-height: 3.25rem;
		padding: 0.625rem 1rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
		color: var(--text);
		font-family: var(--font-display);
		font-size: var(--fs-body);
		font-weight: 500;
		line-height: 1.25;
		text-align: start;
		cursor: pointer;
		transition:
			border-color var(--duration-fast),
			background-color var(--duration-fast);
	}
	/* The emblem shown at a size its drawing reads at (homepage beauty #11),
	   over its label, centred, on a stronger wash of its topic's accent: at
	   24px beside the words it read as an icon, and two-line labels left the
	   row ragged. */
	.need-tile.has-emblem {
		flex-direction: column;
		justify-content: center;
		gap: 0.5rem;
		padding: 0.875rem 0.625rem 0.75rem;
		text-align: center;
		text-wrap: balance;
		background: color-mix(in srgb, var(--topic-accent) 11%, var(--surface));
		border-color: color-mix(in srgb, var(--topic-accent) 26%, var(--border));
	}
	.need-tile img {
		flex: none;
		width: 2.5rem;
		height: 2.5rem;
	}
	.need-tile:hover {
		border-color: var(--accent);
	}
	.need-tile.active {
		border-color: var(--accent);
		background: var(--accent-soft);
		color: var(--accent);
		box-shadow: inset 0 0 0 1px var(--accent);
	}
	@media (forced-colors: active) {
		.need-tile.active {
			outline: 2px solid Highlight;
			outline-offset: -2px;
		}
	}
	/* One row per pick: a small cover (or face) at the start, the words beside
	   it — the resume card's recipe at a smaller cover, so three fit a row. */
	.pick {
		display: flex;
		align-items: center;
		gap: 0.875rem;
		height: 100%;
		padding: 0.75rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
		color: var(--text);
		text-decoration: none;
		transition: background-color var(--duration-fast);
	}
	a.pick:hover {
		background: var(--surface-2);
	}
	.pick-art {
		flex: none;
		width: 3.5rem;
	}
	.pick-title {
		font-family: var(--font-display);
		font-size: var(--fs-body);
		font-weight: 600;
		line-height: 1.25;
		transition: color var(--duration-fast);
	}
	a.pick:hover .pick-title,
	a.pick:focus-visible .pick-title {
		color: var(--accent);
	}
	@media (prefers-reduced-motion: reduce) {
		.need-tile,
		.pick,
		.pick-title {
			transition: none;
		}
	}
</style>
