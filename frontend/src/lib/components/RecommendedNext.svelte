<script lang="ts">
	import { onMount } from 'svelte';
	import type { BookSummary } from '#lib/library-public.ts';
	import { libraryBooks } from '#lib/resumeBooks.ts';
	import { allProgress } from '#lib/progress.ts';
	import { favorites } from '#lib/favorites.svelte.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/paraglide/runtime.js';
	import { isImprint } from '#lib/originals.ts';
	import BookCard from './BookCard.svelte';
	import SectionHeader from '#lib/components/SectionHeader.svelte';

	/**
	 * "Recommended for you" — unread books matching the topics and authors of
	 * what the reader has actually read or favorited. A plain heuristic, no
	 * model: their history IS the signal. Client-side only (personal, and the
	 * homepage is prerendered); renders nothing for a reader with no history,
	 * whom the Discover section already serves.
	 */
	const t = i18n.t;

	// Twelve small covers (2 / 3 / 4 / 6 across all divide it) rather than four
	// large ones: a recommendation row is for scanning (James, 2026-12-27).
	const LIMIT = 12;

	// The shared request (`#lib/resumeBooks`): on the dashboard this block and
	// Continue reading mount together and want the same list.
	let catalog = $state<BookSummary[]>([]);

	onMount(async () => {
		try {
			catalog = await libraryBooks(getLang());
		} catch {
			/* recommendations are a bonus block — never break the homepage */
		}
	});

	const picks = $derived.by<BookSummary[]>(() => {
		void favorites.ticks; // re-derive when hearts change
		if (!catalog.length) return [];

		const bySlug = new Map(catalog.map((b) => [b.slug, b]));
		const readSlugs = new Set(
			allProgress()
				.filter((p) => p.kind === 'book')
				.map((p) => p.slug)
		);
		const favBooks = new Set<string>();
		const favAuthors = new Set<string>();
		for (const f of favorites.all()) {
			if (f.kind === 'book') favBooks.add(f.slug);
			if (f.kind === 'author') favAuthors.add(f.slug);
		}

		// Affinities from the reader's history: which topics and authors their
		// read + hearted books belong to.
		const topicAffinity = new Set<string>();
		const authorAffinity = new Set<string>();
		for (const slug of [...readSlugs, ...favBooks]) {
			const b = bySlug.get(slug);
			if (!b) continue;
			for (const tp of b.topics) topicAffinity.add(tp.slug);
			// A house imprint is a byline, not a writer: it spans a theology
			// book and a children's fantasy series, so reading one says nothing
			// about wanting the other.
			if (!isImprint(b.author)) authorAffinity.add(b.author.slug);
		}
		if (!topicAffinity.size && !authorAffinity.size && !favAuthors.size) return [];

		// Score every unread, unhearted book; a followed author is the strongest
		// signal, then an author they've read, then each shared topic.
		return catalog
			.filter((b) => !readSlugs.has(b.slug) && !favBooks.has(b.slug))
			.map((b) => {
				let score = 0;
				if (favAuthors.has(b.author.slug)) score += 3;
				if (authorAffinity.has(b.author.slug)) score += 2;
				for (const tp of b.topics) if (topicAffinity.has(tp.slug)) score += 1;
				return { b, score };
			})
			.filter((x) => x.score > 0)
			.sort((x, y) => y.score - x.score)
			.slice(0, LIMIT)
			.map((x) => x.b);
	});
</script>

{#if picks.length}
	<section class="page-col px-5 pt-14">
		<SectionHeader
			section="books"
			title={t('home.recommendedNext')}
			href={localizeHref('/books')}
			linkText={t('home.allBooks')}
		/>
		<!-- Its own ramp rather than .book-grid: up to twelve picks, and 2 / 4 / 6
		     across all divide twelve, so no row is left ragged. A phone shows the
		     first six (three rows), not a six-row wall. -->
		<div class="grid grid-cols-2 gap-x-4 gap-y-6 sm:grid-cols-4 lg:grid-cols-6">
			{#each picks as book, i (book.slug)}
				<div class={i >= 6 ? 'max-sm:hidden' : 'contents'}><BookCard {book} showAuthor /></div>
			{/each}
		</div>
	</section>
{/if}
