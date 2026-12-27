<script lang="ts">
	import { revealInStrip, scrollEdges } from '#lib/actions/scrollEdges.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { TOPIC_META } from '#lib/emblemNames.ts';

	/**
	 * The in-place topic filter for a shelf: an "All topics" chip plus one toggle
	 * chip per topic present, bound to the shelf's `topic` URL filter. Extracted
	 * from BooksShelf and the Sermons shelf, which rendered it byte-for-byte the
	 * same — a shelf filter, distinct from TopicChips (the "Browse by topic"
	 * anchor-link section that navigates to /topics/<slug>). Books has since
	 * moved its topics into its Filters panel (design review #15); Sermons
	 * still uses this row.
	 *
	 * Shown only when the shelf spans more than one topic — a single-topic shelf
	 * has nothing to filter, so the guard lives here rather than at each call site.
	 *
	 * One line at every width, scrolling sideways with a faded edge (sermons
	 * 30 ideas, #9): it used to wrap from sm and hide extras behind a dashed
	 * "Show N more" chip, two rows between the toolbar and the list. On a desktop,
	 * where a mouse has to work a scrollbar to see the rest, a "Show all" button
	 * beside the row wraps it open on request. A topic
	 * with curated art (TOPIC_META) wears its emblem and a wash of its accent,
	 * as TopicPill does on the home page — the static file, not <Emblem>,
	 * which would pull all of EMBLEM_ART into the page for 20px marks.
	 */
	let {
		topics,
		selected,
		onSelect
	}: {
		topics: { slug: string; title: string }[];
		/** The currently-selected topic slug; `''` means "All topics". */
		selected: string;
		/** Called with the new selection — `''` to clear, or a topic slug. */
		onSelect: (topic: string) => void;
	} = $props();

	const t = i18n.t;

	// The pressed chip may sit past the edge (a shared link, Back): bring it
	// into view whenever the selection changes.
	let row = $state<HTMLElement>();
	let open = $state(false);
	let overflows = $state(false);
	// Opened, the row wraps and never overflows: keep what the line said.
	const onoverflow = (now: boolean) => {
		if (!open) overflows = now;
	};
	$effect(() => {
		if (row && selected && !open)
			revealInStrip(row, row.querySelector<HTMLElement>('[aria-pressed="true"]'));
	});
</script>

{#if topics.length > 1}
	<div class="filter mb-6">
		<div
			class="cover-rail one-line"
			class:open
			id="topic-filter"
			bind:this={row}
			use:scrollEdges={onoverflow}
			aria-label={t('books.filterTopic')}
			role="group"
		>
			<span class="eyebrow text-muted me-1">{t('common.topics')}</span>
			<button
				class="chip"
				class:active={selected === ''}
				onclick={() => onSelect('')}
				aria-pressed={selected === ''}
			>
				{t('books.topicAll')}
			</button>
			{#each topics as tc (tc.slug)}
				{@const meta = TOPIC_META[tc.slug]}
				<button
					class="chip"
					class:has-emblem={meta}
					class:active={selected === tc.slug}
					style:--topic-accent={meta?.accent}
					onclick={() => onSelect(selected === tc.slug ? '' : tc.slug)}
					aria-pressed={selected === tc.slug}
				>
					{#if meta}
						<img
							src="/emblems/{meta.emblem}.svg"
							alt=""
							width="20"
							height="20"
							loading="lazy"
							use:hydrateSrc={{ src: `/emblems/${meta.emblem}.svg` }}
						/>
					{/if}
					{tc.title}
				</button>
			{/each}
		</div>
		{#if overflows}
			<button
				type="button"
				class="btn btn-ghost btn-sm show-all"
				aria-expanded={open}
				aria-controls="topic-filter"
				aria-label={`${t(open ? 'search.showLess' : 'search.showAll')} · ${t('common.topics')}`}
				onclick={() => (open = !open)}
			>
				{t(open ? 'search.showLess' : 'search.showAll')}
			</button>
		{/if}
	</div>
{/if}

<style>
	/* One scrolling line at every width: a .cover-rail (faded edge and no
	   scrollbar on a phone; a desktop keeps its native scrollbar, so a mouse
	   can reach the far chips), laid out as the chip row. */
	.one-line {
		display: flex;
		align-items: center;
		gap: 0.375rem;
		flex: 1;
		min-width: 0;
	}
	.one-line > * {
		flex-shrink: 0;
	}
	.filter {
		display: flex;
		align-items: flex-start;
		gap: 0.75rem;
	}
	/* A phone swipes the row; the button would take a third of it. The wrap goes
	   with the button, so a narrowed window can't leave the row stuck open. */
	.show-all {
		display: none;
		flex: none;
	}
	@media (min-width: 64rem) {
		.one-line.open {
			flex-wrap: wrap;
		}
		.show-all {
			display: inline-flex;
		}
	}
	/* The wash tints the ground and edge only, never the text (TopicPill). */
	.has-emblem:not(.active) {
		background: color-mix(in srgb, var(--topic-accent) 9%, var(--surface));
		border-color: color-mix(in srgb, var(--topic-accent) 28%, var(--border));
	}
	.has-emblem {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		padding-block: 0.2rem;
		padding-inline-start: 0.45rem;
	}
	img {
		flex: none;
	}
</style>
