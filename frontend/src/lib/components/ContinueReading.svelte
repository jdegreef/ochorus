<script lang="ts" module>
	import { placeholder as cardHold } from '#lib/components/WorkCard.svelte';

	/**
	 * The strip's space, held before the app runs. This page's strip is drawn
	 * only once the app mounts — the home page is prerendered — so a returning
	 * reader's front page used to drop by a screen at hydration. The home page
	 * renders this in the baked HTML (HomeMarketing), hidden unless app.html's
	 * boot script flagged a returning reader, and shows the strip's frame at
	 * once: the section, a heading-line box and a card placeholder for each
	 * card the strip can hold (MAX_CONTINUE_COUNT), of which the boot flag's
	 * count (`data-home-cards`) are shown — the same
	 * slots the strip draws at mount, so the page around it does not move when
	 * the real strip takes its place. Drawn here, beside the strip, from its
	 * own classes, so it is the strip's size by construction.
	 */
	export { hold };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { listSermons, type CoverBook, type SermonSummary } from '#lib/library-public.ts';
	import {
		cachedResumeBooks,
		knownAbsent,
		libraryBooks,
		recordSermonList,
		unfinishedBookSlugs
	} from '#lib/resumeBooks.ts';
	import { isFinishedNow, workSlugKey } from '#lib/reading-schema.ts';
	import { resumableProgress } from '#lib/progress.ts';
	import { buildResumeItems, type ResumeItem } from '#lib/resumeItems.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import WorkCard, { placeholder } from '#lib/components/WorkCard.svelte';
	import SectionHeader from '#lib/components/SectionHeader.svelte';
	import { continueCount, MAX_CONTINUE_COUNT } from '#lib/continueCount.svelte.ts';

	/**
	 * In-progress works (books and sermons) with a resume link. Progress comes
	 * from the local cache (which the sign-in merge keeps in step with the
	 * account); books and sermons join against their lists for titles and
	 * covers, each fetched lazily — only when unfinished progress of that kind
	 * exists, so most renders cost nothing extra.
	 *
	 * This strip sits ABOVE the hero, so it must not arrive late and shove the
	 * front page down. Books draw at mount from this build's cache of the
	 * reader's in-progress books (`#lib/resumeBooks`); any in-progress work not
	 * drawable yet — a cache miss, a changed cover set, a sermon — holds its
	 * card's space AND its place with a placeholder until its list lands: the
	 * strip is drawn as slots in recency order, so a card never moves under the
	 * reader's thumb when a newer work fills in ahead of it. A book or sermon
	 * the language's last list did not have gets no slot at all. Works
	 * unknown in this language are skipped. A FINISHED work leaves this strip for
	 * the finished shelf (/reading#finished); the rest age off naturally as newer
	 * reads push them past the limit. Renders nothing when there's nothing in
	 * progress.
	 */
	let {
		limit = continueCount.n,
		exclude
	}: {
		/** How many cards at most — the reader's Settings choice by default. */
		limit?: number;
		/** A work key (`workSlugKey`) to leave out — the book the home hero
		 * already offers, so it isn't shown twice. */
		exclude?: string;
	} = $props();

	const t = i18n.t;

	// localStorage is read on mount (not during load) so a sign-in sync that
	// lands after navigation still shows up via the ochorus:sync event below.
	let ticks = $state(0);
	let bookList = $state<CoverBook[]>([]);
	let sermonList = $state<SermonSummary[] | null>(null);
	// Lists still in flight — while one is, its works get placeholders.
	let loadingBooks = $state(false);
	let loadingSermons = $state(false);
	// Works this language's last lists lacked (see `#lib/resumeBooks`). Read
	// from storage here, once per fetch and once per landed list — not inside
	// the derived below, which would re-parse it on every recompute.
	let absent = $state<Set<string>>(new Set());

	function fetchListsIfNeeded() {
		const progress = resumableProgress();
		const lang = getLang();
		absent = knownAbsent(lang);
		if (unfinishedBookSlugs(progress).length) {
			if (!bookList.length) bookList = cachedResumeBooks(lang);
			loadingBooks = true;
			libraryBooks(lang)
				.then((l) => (bookList = l))
				.catch(() => {})
				.finally(() => {
					absent = knownAbsent(lang);
					loadingBooks = false;
				});
		}
		if (sermonList === null && progress.some((p) => p.kind === 'sermon' && !isFinishedNow(p))) {
			loadingSermons = true;
			listSermons(lang)
				.then((l) => {
					sermonList = l;
					recordSermonList(lang, l);
				})
				.catch(() => {})
				.finally(() => {
					absent = knownAbsent(lang);
					loadingSermons = false;
				});
		}
	}

	onMount(() => {
		const bump = () => {
			ticks++;
			fetchListsIfNeeded();
		};
		fetchListsIfNeeded();
		window.addEventListener('ochorus:sync', bump);
		return () => window.removeEventListener('ochorus:sync', bump);
	});

	// The resume-card list is built (and its deep-links composed) in one shared
	// place so the strip and the /reading page can't drift; the strip just takes
	// its own head. A finished work has left "Continue reading" for the finished
	// shelf, so the strip drops it before taking its head.
	const drawable = $derived.by(() => {
		void ticks;
		return buildResumeItems(bookList, sermonList ?? []).filter((i) => !i.finished && i.key !== exclude);
	});

	type Slot = { key: string; item: ResumeItem } | { key: string; pending: 'book' | 'sermon' };

	// The strip's cards. Settled, they are simply the first `limit` drawable
	// works. While a list is still coming, they are the first `limit` unfinished
	// works IN RECENCY ORDER, each either drawn or held by a placeholder in its
	// own place — the strip is its final height, and its final order, from mount.
	const slots = $derived.by<Slot[]>(() => {
		void ticks;
		if (!loadingBooks && !loadingSermons) {
			return drawable.slice(0, limit).map((item) => ({ key: item.key, item }));
		}
		const byKey = new Map(drawable.map((i) => [i.key, i]));
		return resumableProgress()
			.filter((p) => !isFinishedNow(p) && (p.kind === 'book' || p.kind === 'sermon'))
			.map((p) => ({ kind: p.kind as 'book' | 'sermon', key: workSlugKey(p.kind, p.slug) }))
			.filter(({ key }) => !absent.has(key) && key !== exclude)
			.slice(0, limit)
			.map(({ kind, key }) => {
				const item = byKey.get(key);
				return item ? { key, item } : { key, pending: kind };
			});
	});
	const busy = $derived(slots.some((s) => 'pending' in s));
</script>

{#snippet hold()}
	<section class="cr-hold page-col px-5 pt-14" aria-hidden="true">
		<!-- SectionHeader's row: one text-h2 line, mb-6. -->
		<div class="mb-6 text-h2"><span class="inline-block w-56 max-w-full skeleton rounded-md">&nbsp;</span></div>
		<div class="cr-hold-cards grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
			{#each { length: MAX_CONTINUE_COUNT } as _, k (k)}
				{@render cardHold('book')}
			{/each}
		</div>
	</section>
{/snippet}

{#if slots.length}
	<!-- `aria-busy` while any card is still a placeholder: the heading is real,
	     the cards under it are coming, and a screen reader should say so rather
	     than announce a heading with nothing beneath it. -->
	<section class="page-col px-5 pt-14" aria-busy={busy}>
		<SectionHeader section="books" title={t('continue.title')} />
		<!-- Four across only from xl: below it a quarter of the page leaves the
		     title about 100px beside the 80px cover (WorkCard). -->
		<div class="grid grid-cols-1 gap-4 sm:grid-cols-2" class:xl:grid-cols-4={limit >= 4}>
			{#each slots as slot (slot.key)}
				{#if 'item' in slot}
					<WorkCard item={slot.item} />
				{:else}
					{@render placeholder(slot.pending)}
				{/if}
			{/each}
		</div>
	</section>
{/if}

<style>
	/* The hold shows the boot flag's count of cards (see `hold` above); the
	   flag is at most MAX_CONTINUE_COUNT, so twelve placeholders cover it. */
	:global(html[data-home-cards='0']) .cr-hold,
	:global(html[data-home-cards='1']) .cr-hold-cards > :global(:nth-child(n + 2)),
	:global(html[data-home-cards='2']) .cr-hold-cards > :global(:nth-child(n + 3)),
	:global(html[data-home-cards='3']) .cr-hold-cards > :global(:nth-child(n + 4)),
	:global(html[data-home-cards='4']) .cr-hold-cards > :global(:nth-child(n + 5)),
	:global(html[data-home-cards='5']) .cr-hold-cards > :global(:nth-child(n + 6)),
	:global(html[data-home-cards='6']) .cr-hold-cards > :global(:nth-child(n + 7)),
	:global(html[data-home-cards='7']) .cr-hold-cards > :global(:nth-child(n + 8)),
	:global(html[data-home-cards='8']) .cr-hold-cards > :global(:nth-child(n + 9)),
	:global(html[data-home-cards='9']) .cr-hold-cards > :global(:nth-child(n + 10)),
	:global(html[data-home-cards='10']) .cr-hold-cards > :global(:nth-child(n + 11)),
	:global(html[data-home-cards='11']) .cr-hold-cards > :global(:nth-child(n + 12)) {
		display: none;
	}
</style>
