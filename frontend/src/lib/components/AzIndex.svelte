<script lang="ts">
	/**
	 * A plain, folded A–Z list of every item on a hub — one ordinary link per
	 * book or sermon, title then byline.
	 *
	 * Why it exists: the shelves above it page their cards (/books/ shows 56,
	 * /sermons/ ~28), so before this the hub page linked to only a slice of the
	 * library and every other work was reachable only through an author, topic or
	 * series page — deep, in Google's eyes, and so judged unimportant. Links in a
	 * closed <details> are in the HTML and crawled like any other; readers see one
	 * quiet line until they open it.
	 *
	 * Sorted with the page language's collation, so "Á" files with "A" and a
	 * leading "The" is NOT skipped (the title a reader sees is the one listed).
	 */
	export interface AzItem {
		href: string;
		title: string;
		/** The author or preacher, shown after the title; "" for none. */
		byline: string;
	}

	let {
		items,
		label,
		lang
	}: {
		items: AzItem[];
		/** The fold's line, e.g. "All books, A to Z". */
		label: string;
		/** The page's language, for sorting. */
		lang: string;
	} = $props();

	const sorted = $derived.by(() => {
		const collator = new Intl.Collator(lang, { sensitivity: 'base', numeric: true });
		return [...items].sort((a, b) => collator.compare(a.title, b.title));
	});
</script>

{#if sorted.length}
	<details class="az-index">
		<summary class="text-small font-medium text-accent">
			{label}<span class="count">{sorted.length}</span>
		</summary>
		<ul class="mt-3 text-small">
			{#each sorted as item (item.href)}
				<li>
					<a href={item.href} dir="auto">{item.title}</a>
					{#if item.byline}<span class="text-muted" dir="auto">· {item.byline}</span>{/if}
				</li>
			{/each}
		</ul>
	</details>
{/if}

<style>
	.az-index {
		margin-block: 2.5rem 1rem;
		border-top: 1px solid var(--border);
		padding-top: 1rem;
	}
	.az-index summary {
		cursor: pointer;
		width: fit-content;
		padding-block: calc((2.75rem - 1lh) / 2);
	}
	.az-index .count {
		margin-inline-start: 0.35rem;
		color: var(--text-muted);
	}
	.az-index ul {
		columns: 18rem auto;
		column-gap: 2rem;
	}
	.az-index li {
		break-inside: avoid;
		padding-block: 0.2rem;
	}
	.az-index a {
		color: var(--text);
		text-decoration: none;
	}
	/* 28px rows are too close for a finger: 44px each on touch, the link
	   itself carrying the height so the whole row's height is tappable. */
	@media (pointer: coarse) {
		.az-index li {
			padding-block: 0;
		}
		.az-index a {
			display: inline-block;
			padding-block: calc((2.75rem - 1lh) / 2);
		}
	}
	.az-index a:hover {
		color: var(--accent);
		text-decoration: underline;
	}
</style>
