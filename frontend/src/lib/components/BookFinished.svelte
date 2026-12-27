<script lang="ts">
	import SealsEarned from '#lib/components/SealsEarned.svelte';
	import { onMount } from 'svelte';
	import type { BookDetail, BookSummary, PlanSummary } from '#lib/library-public.ts';
	import { listPlans } from '#lib/library-public.ts';
	import { libraryBooks } from '#lib/resumeBooks.ts';
	import { allProgress, bookProgressReader, isFinished } from '#lib/progress.ts';
	import { elementVisible } from '#lib/scrollSpy.svelte.ts';
	import { yearStats } from '#lib/yearInBooks.ts';
	import { marks } from '#lib/marks.svelte.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { authorPath } from '#lib/originals.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { finishedPicks } from '#lib/bookFinished.ts';
	import Arrow from '#lib/components/Arrow.svelte';
	import BookCard from '#lib/components/BookCard.svelte';
	import CoverStrip from '#lib/components/CoverStrip.svelte';
	import ShareButton from '#lib/components/ShareButton.svelte';
	import BookDownloadMenu from '#lib/components/BookDownloadMenu.svelte';
	import BookQuiz from '#lib/components/BookQuiz.svelte';
	import BookplatePanel from '#lib/components/BookplatePanel.svelte';
	import { playableQuiz } from '#lib/bookQuiz.ts';
	import { contentLang } from '#lib/reading.ts';

	/**
	 * The end of a book, once it is finished: an arrival worth marking, and
	 * the ways onward from it — reflect, the other editions, more by the same
	 * author, a plan that reads it, something like it, a copy to keep, a friend
	 * to tell. Shown under the last chapter's ending by the chapter route.
	 *
	 * Renders only while the book is stamped finished (`offerFinish` fires as
	 * the reader reaches the end; its Undo takes this away again), so it is
	 * never a congratulation for a book still being read. Client-only: it
	 * reads progress and highlights from this device.
	 *
	 * SEVERAL ROOT BLOCKS, on purpose. The chapter's ending keeps each of its
	 * child blocks whole across page turns (`.paged .chapter-end > *`), so one
	 * tall wrapper would split anyway; separate sections each stay in one piece.
	 */
	let {
		book,
		language,
		shareUrl,
		celebrate = false
	}: {
		book: BookDetail;
		/** The chapter's content language: number formatting, the note's source. */
		language: string;
		/** The book's own page, absolute: what "tell a friend" passes on. */
		shareUrl: string;
		/** The reader finished the book just now, here (the chapter route knows:
		 *  its offerFinish took, and they allow motion) — let the leaves fall. */
		celebrate?: boolean;
	} = $props();

	const t = i18n.t;
	const year = new Date().getFullYear();
	const MAX = 4;

	let ticks = $state(0);
	let catalog = $state<BookSummary[]>([]);
	let plans = $state<PlanSummary[]>([]);

	onMount(() => {
		const bump = () => ticks++;
		window.addEventListener('ochorus:sync', bump);
		const lang = getLang();
		// Bonus blocks: a failed list leaves its section out, never the page.
		libraryBooks(lang)
			.then((list) => (catalog = list))
			.catch(() => {});
		listPlans(lang)
			.then((list) => (plans = list))
			.catch(() => {});
		return () => window.removeEventListener('ochorus:sync', bump);
	});

	const finished = $derived.by(() => {
		void ticks;
		return isFinished(book.slug);
	});
	// The moment of finishing, not the state of being finished: gold leaves fall
	// once, when the parent says this reader just finished (`celebrate`), and
	// only as the arrival comes into view — it sits below the chapter's nav, so
	// a shower started at the stamp would be over before the reader got there.
	// Removed when the last leaf has fallen.
	let hero = $state<HTMLElement>();
	const heroSeen = elementVisible(() => hero);
	let leavesFalling = $state(false);
	let fallen = false;
	$effect(() => {
		if (fallen || !celebrate || !finished || !heroSeen.visible) return;
		fallen = true;
		leavesFalling = true;
	});
	// A dozen leaves, spread across the band and staggered, from fixed numbers
	// rather than random ones so the shower is the same on every device.
	const LEAVES = Array.from({ length: 12 }, (_, i) => ({
		x: (i * 37 + 7) % 96,
		delay: ((i * 53) % 90) / 100,
		turn: ((i * 71) % 160) - 80,
		size: 12 + ((i * 29) % 9)
	}));
	// The leaf that starts last lands last: its animationend clears the shower.
	const LAST = LEAVES.reduce((last, l, i) => (l.delay > LEAVES[last].delay ? i : last), 0);

	const finishedThisYear = $derived.by(() => {
		void ticks;
		return yearStats({ progress: allProgress(), books: [], days: [], year, wpm: 0 }).finished;
	});
	const picks = $derived.by(() => {
		void ticks;
		return finishedPicks({ book, catalog, plans, progress: bookProgressReader(), max: MAX });
	});
	// Every edition's marks (the modern English ones too): the link opens all
	// of the reader's highlights, not one edition's.
	const highlightCount = $derived(
		marks
			.allByEdition(language)
			.filter((w) => w.kind === 'book' && w.slug === book.slug)
			.reduce((n, w) => n + w.marks.length, 0)
	);
	const nf = $derived(new Intl.NumberFormat(language));
	// The book's quiz (`Book.quiz`), when it has one — most do not.
	const quiz = $derived(playableQuiz(book.quiz));
</script>

{#if finished}
	<!-- 1. The arrival. -->
	<section
		bind:this={hero}
		class="finished-hero mt-14 rounded-card border border-border bg-surface p-6 text-center sm:p-8"
		aria-labelledby="finished-heading"
	>
		{#if leavesFalling}
			<!-- Gold leaves falling once through the band: the arrival marked.
			     Decoration only; still under prefers-reduced-motion. -->
			<div class="leaf-shower" aria-hidden="true">
				{#each LEAVES as leaf, i (i)}
					<i
						onanimationend={i === LAST ? () => (leavesFalling = false) : undefined}
						style:--x="{leaf.x}%"
						style:--delay="{leaf.delay}s"
						style:--turn="{leaf.turn}deg"
						style:--size="{leaf.size}px"
					></i>
				{/each}
			</div>
		{/if}
		<p class="eyebrow text-gold-ink">{t('finished.eyebrow')}</p>
		<h2 id="finished-heading" class="font-display mt-2 text-h2 text-balance" dir="auto">{book.title}</h2>
		<p class="mt-1 text-small text-muted">
			{book.author.name}
			{#if book.word_count}<span class="sep" aria-hidden="true"> · </span>{/if}
			{#if book.word_count}
				{t('finished.stats')
					.replace('%c%', nf.format(book.chapter_count))
					.replace('%w%', nf.format(book.word_count))}
			{/if}
		</p>
		{#if finishedThisYear}
			<a href="{localizeHref('/favorites')}#year" class="year-tile mt-6 inline-flex items-center gap-3 rounded-card px-5 py-3">
				<span class="font-display text-h2 leading-none">{nf.format(finishedThisYear)}</span>
				<span class="text-start text-small leading-snug">
					<span class="block font-semibold">{t('year.statFinished')}</span>
					<span class="block text-muted">{t('year.title')} · {year} <Arrow /></span>
				</span>
			</a>
		{/if}
		<!-- The seals this finish pressed (a first finish, a writer's third…),
		     stamped down while the leaves fall: the arrival, and only then. -->
		<SealsEarned slug={book.slug} stamp={leavesFalling} />
		<div class="mt-6 flex flex-wrap justify-center gap-2">
			<ShareButton url={shareUrl} title={book.title} showLabel />
			<BookDownloadMenu {book} />
		</div>
		<!-- The reader's ex libris for this book: kept on the Bookshelf. -->
		<BookplatePanel {book} {ticks} />
	</section>

	<!-- 1b. A short quiz on the book just read, when it has one: a bit of fun
	     with a score to pass on, straight after the arrival. -->
	{#if quiz.length}
		<BookQuiz questions={quiz} bookTitle={book.title} slug={book.slug} {shareUrl} lang={contentLang(language)} />
	{/if}

	<!-- 2. Reflect: what the reader carries away, written into their Notebook,
	     and the way back to what they marked on the way through. -->
	<section class="mt-10" aria-labelledby="finished-reflect-heading">
		<h2 id="finished-reflect-heading" class="section-heading">{t('finished.reflectHeading')}</h2>
		{#await import('#lib/components/notebook/ReflectBox.svelte') then { default: ReflectBox }}
			<ReflectBox
				prompt={t('finished.reflectPrompt')}
				title={book.title}
				collection={book.title}
				source={{ kind: 'book', slug: book.slug, order: 0, p: 0, edition: language, title: book.title, quote: '' }}
			/>
		{/await}
		{#if highlightCount}
			<a href={localizeHref('/notebook?view=highlights')} class="mt-3 inline-block text-small font-semibold text-accent hover:underline"
				>{t('finished.highlights').replace('%n%', nf.format(highlightCount))} <Arrow /></a
			>
		{/if}
	</section>

	<!-- 3. Onward, several ways: the same work for another reader, the same
	     author, a plan, and something like it. Each section only when it has
	     something to offer. -->
	{#if book.editions?.length}
		<section class="mt-10" aria-labelledby="finished-editions-heading">
			<h2 id="finished-editions-heading" class="section-heading">{t('book.otherEditions')}</h2>
			<div class="book-grid">
				{#each book.editions.slice(0, MAX) as ed (ed.slug)}
					<BookCard book={ed} />
				{/each}
			</div>
		</section>
	{/if}

	{#if picks.moreByAuthor.length}
		<section class="mt-10" aria-labelledby="finished-author-heading">
			<h2 id="finished-author-heading" class="section-heading" dir="auto">
				{t('finished.moreBy').replace('%name%', book.author.name)}
			</h2>
			<div class="book-grid">
				{#each picks.moreByAuthor as b (b.slug)}
					<BookCard book={b} />
				{/each}
			</div>
			<a href={localizeHref(authorPath(book.author.slug))} class="mt-3 inline-block text-small font-semibold text-accent hover:underline"
				>{t('finished.aboutAuthor')} <Arrow /></a
			>
		</section>
	{/if}

	{#if picks.plans.length}
		<section class="mt-10" aria-labelledby="finished-plans-heading">
			<h2 id="finished-plans-heading" class="section-heading">{t('finished.plans')}</h2>
			<ul class="flex flex-col gap-3">
				{#each picks.plans as plan (plan.slug)}
					<li>
						<a href={localizeHref(`/plans/${plan.slug}`)} class="plan-row card-lift flex items-center gap-4 rounded-card border border-border bg-surface p-4">
							<CoverStrip covers={plan.covers} max={3} />
							<span class="min-w-0">
								<span class="block font-semibold" dir="auto">{plan.title}</span>
								<span class="block text-small text-muted">{i18n.unit('plans.days', plan.day_count)}</span>
							</span>
						</a>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if picks.related.length}
		<section class="mt-10" aria-labelledby="finished-related-heading">
			<h2 id="finished-related-heading" class="section-heading">{t('book.related')}</h2>
			<div class="book-grid">
				{#each picks.related as b (b.slug)}
					<BookCard book={b} showAuthor />
				{/each}
			</div>
		</section>
	{/if}
{/if}

<style>
	/* Positioned for the shower; NOT clipped — the Download and Share menus
	   open below the buttons and would be cut off. The shower clips itself. */
	.finished-hero {
		position: relative;
		background-image: radial-gradient(
			ellipse at top,
			color-mix(in srgb, var(--gold) 12%, transparent),
			transparent 70%
		);
	}
	.leaf-shower {
		position: absolute;
		inset: 0;
		overflow: hidden;
		pointer-events: none;
	}
	.leaf-shower i {
		position: absolute;
		top: -2rem;
		inset-inline-start: var(--x);
		width: var(--size);
		height: var(--size);
		background: var(--gold);
		-webkit-mask: url('/marks/leaf.svg') center / contain no-repeat;
		mask: url('/marks/leaf.svg') center / contain no-repeat;
		opacity: 0;
		animation: leaf-fall 2.8s ease-in var(--delay) forwards;
	}
	@keyframes leaf-fall {
		0% {
			opacity: 0;
			transform: translateY(0) rotate(0deg);
		}
		15% {
			opacity: 0.9;
		}
		100% {
			opacity: 0;
			transform: translateY(16rem) rotate(var(--turn));
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.leaf-shower {
			display: none;
		}
	}
	.year-tile {
		border: 1px solid color-mix(in srgb, var(--gold) 40%, var(--border));
		background: color-mix(in srgb, var(--gold) 6%, var(--surface));
		color: var(--text);
		text-decoration: none;
	}
	.year-tile:hover {
		border-color: var(--gold);
	}
	.plan-row {
		color: var(--text);
		text-decoration: none;
	}
</style>
