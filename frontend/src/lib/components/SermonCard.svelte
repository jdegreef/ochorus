<script lang="ts">
	import type { SermonSummary } from '#lib/library-public.ts';
	import { localizeHref } from '#lib/href.ts';
	import { readingTime } from '#lib/reading.ts';
	import Portrait from '#lib/components/Portrait.svelte';

	/**
	 * A sermon on a SHELF — the one row for "here is a sermon, go read it".
	 *
	 * Not every mention of a sermon: the resume tile in Continue reading is a
	 * progress row, Sermon of the day is a feature panel, and prev/next on a
	 * sermon page is navigation. Those are different jobs. This is the one that
	 * lists sermons to choose between — on the sermons index, a topic, an
	 * author's page, favourites and the 404 picks alike, so a sermon looks the
	 * same wherever it is listed (one reading-time figure: the shared
	 * `readingTime()`, never a page's own `word_count / 200`).
	 *
	 * A plain list row (design review #8): the passage as a small-caps kicker
	 * (sermons 30 ideas #6), the title in the serif, ONE muted meta line —
	 * preacher · length — and the "In brief" clamped to a line (two from sm). Hairlines between rows come from the list wrapper
	 * (`.sermon-list`, below). The whole row is the link; there is nothing else
	 * to click. It replaced a bordered card with an era rail, a passage
	 * monogram, the passage again in capitals, a dotted leader and a chevron
	 * that expanded the brief in place — the full brief now lives only on the
	 * sermon's own page ("In brief"), one tap away, which is where a reader who
	 * wants more than a line is going anyway.
	 *
	 * Put rows inside an element with class `sermon-list` (app.css: the measure
	 * and the first row's missing hairline).
	 *
	 * Where the row names its preacher it also shows their face — a small round
	 * portrait (the shared `<Portrait>`: webp srcset, per-writer crop, initials
	 * when there is no free image) at the row's start, so a long list scans by
	 * face as well as by name. Decorative: the name is in the meta line.
	 */
	let {
		sermon,
		showAuthor = false
	}: {
		sermon: SermonSummary;
		/** Name the preacher, and show their portrait. Off where a heading already
		 *  does (an author page, the index grouped by preacher). */
		showAuthor?: boolean;
	} = $props();
	// The link is named by its title and described by the meta line only; the
	// brief stays out of both, so a links list or rotor reads the title, not a
	// 400-character paragraph (the clamp only hides it visually).
	const uid = $props.id();
	// The kicker (design: sermons 30 ideas, #6 and #14): the text a sermon was
	// preached on rides above its title, as an old sermon volume heads each
	// discourse. A sermon with no stated text takes its first topic instead, in
	// italic, so its row keeps the list's rhythm.
	const kickerTopic = $derived(sermon.scripture_ref ? '' : (sermon.topics?.[0]?.title ?? ''));
</script>

<a
	class="sermon-row"
	class:with-face={showAuthor}
	href={localizeHref(`/sermons/${sermon.slug}`)}
	aria-labelledby="{uid}-t"
	aria-describedby={sermon.scripture_ref ? `${uid}-k ${uid}-m` : `${uid}-m`}
>
	{#if showAuthor}
		<Portrait
			slug={sermon.author.slug}
			name={sermon.author.name}
			url={sermon.author.photo_url}
			px={40}
			tone="color"
			decorative
			class="sermon-row-face"
		/>
	{/if}
	<div class="sermon-row-text">
		{#if sermon.scripture_ref}
			<span id="{uid}-k" class="sermon-row-ref">{sermon.scripture_ref}</span>
		{:else if kickerTopic}
			<span class="sermon-row-ref topic" aria-hidden="true">{kickerTopic}</span>
		{/if}
		<!-- The <h3> keeps the title's heading semantics under the page's h2s. -->
		<h3 id="{uid}-t" class="sermon-row-title">{sermon.title}</h3>
		<!-- Spaces are explicit ({' '}) around each dot, so the gap is even and a
		     screen reader's description still separates the segments. -->
		<span id="{uid}-m" class="sermon-row-meta">
			{#if showAuthor}<span>{sermon.author.name}</span>{' '}<span class="sep" aria-hidden="true">
					·
				</span>{' '}{/if}<span class="whitespace-nowrap">{readingTime(sermon.word_count)}</span>
		</span>
		{#if sermon.summary}
			<span class="sermon-row-brief line-clamp-1 sm:line-clamp-2">{sermon.summary}</span>
		{/if}
	</div>
</a>

<style>
	.sermon-row {
		display: block;
		padding-block: 0.75rem;
		border-block-start: 1px solid var(--border);
		color: var(--text);
		text-decoration: none;
	}
	/* With a face: the portrait at the row's start, level with the title. */
	.sermon-row.with-face {
		display: flex;
		align-items: flex-start;
		gap: 0.85rem;
	}
	.sermon-row :global(.sermon-row-face) {
		width: 2.5rem;
		height: 2.5rem;
		margin-block-start: 0.1rem;
	}
	.sermon-row-text {
		display: block;
		min-width: 0;
		flex: 1;
	}
	.sermon-row-title {
		margin: 0;
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-weight: 600;
		line-height: 1.3;
		color: var(--text);
		text-wrap: balance;
		transition: color var(--duration-fast);
	}
	.sermon-row:hover .sermon-row-title {
		color: var(--accent);
		text-decoration: underline;
		text-underline-offset: 0.15em;
		text-decoration-thickness: 1px;
	}
	.sermon-row:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 2px;
		border-radius: var(--radius-sm);
	}
	.sermon-row-meta {
		display: block;
		margin-block-start: 0.15rem;
		font-size: var(--fs-small);
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}
	/* The text, in small capitals where the script has them (a no-op in the
	   scripts that don't), muted, so the serif title still leads the row. */
	.sermon-row-ref {
		display: block;
		margin-block-end: 0.1rem;
		font-size: var(--fs-small);
		font-weight: 600;
		font-variant-caps: all-small-caps;
		letter-spacing: 0.05em;
		line-height: 1.2;
		color: var(--muted);
		font-variant-numeric: tabular-nums;
	}
	.sermon-row-ref.topic {
		font-family: var(--font-display);
		font-style: italic;
		font-weight: 500;
		font-variant-caps: normal;
		letter-spacing: 0;
	}
	/* One line of the "In brief" on a phone, two from sm, where a single line
	   stopped at ~60 characters with half the row empty. */
	.sermon-row-brief {
		margin-block-start: 0.2rem;
		max-width: 72ch;
		font-size: var(--fs-small);
		color: var(--muted);
	}
</style>
