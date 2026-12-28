<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import {
		listAuthors,
		listBooks,
		listSermons,
		type BookSummary,
		type SermonSummary
	} from '#lib/library-public.ts';
	import { missedDetail, recoverSlug } from '#lib/slugMatch.ts';
	import { dayNumber, pickByDay } from '#lib/dailyPicks.ts';
	import BookCover from '#lib/components/BookCover.svelte';
	import SermonCard from '#lib/components/SermonCard.svelte';
	import { LISTEN_ENABLED } from '#lib/listenFlag.ts';
	import EmptyArt from '#lib/components/EmptyArt.svelte';
	import BrandGlyph from '#lib/components/BrandGlyph.svelte';

	const t = i18n.t;

	const status = $derived(page.status);
	const isNotFound = $derived(status === 404);
	const title = $derived(isNotFound ? t('error.notFoundTitle') : t('error.genericTitle'));
	const message = $derived(isNotFound ? t('error.notFoundMessage') : t('error.genericMessage'));

	// The path someone mistyped is the best guess at what they wanted, so it
	// seeds a search rather than being thrown away: "/books/the-imitaton" →
	// "the imitaton". Hyphens and slashes out, extension and locale prefix off.
	const searchSeed = $derived(
		page.url.pathname
			.replace(/^\/[a-z]{2}(-[a-z]+)?(?=\/|$)/, '')
			.replace(/\.[a-z0-9]{1,5}$/i, '')
			.split('/')
			.filter(Boolean)
			.pop()
			?.replace(/[-_]+/g, ' ')
			.trim() ?? ''
	);

	let books = $state<BookSummary[]>([]);
	let sermons = $state<SermonSummary[]>([]);

	// Daily-rotating picks: 3 books + 4 sermons, each from a different person.
	// The books' authors are excluded from the sermon pick so the two shelves
	// surface distinct voices. Client-side + local-date seeded — see dailyPicks.
	const day = dayNumber();
	const bookPicks = $derived(pickByDay(books, 3, day, (b) => b.author.slug));
	const sermonPicks = $derived(
		pickByDay(
			sermons,
			4,
			day ^ 0x9e3779b9,
			(s) => s.author.slug,
			bookPicks.map((b) => b.author.slug)
		)
	);
	const hasPicks = $derived(bookPicks.length > 0 || sermonPicks.length > 0);

	// A near-miss slug — /authors/charles-spurgeon/ for /authors/charles-h-spurgeon/
	// — is recovered from the shelf it should have named (#lib/slugMatch): a
	// unique alias forwards, anything else near is offered as "Did you mean…".
	// The book and sermon shelves are already fetched for the picks; the
	// authors list only on an author 404.
	type Guess = { slug: string; name: string; sub: string };
	const missed = $derived(isNotFound ? missedDetail(page.url.pathname) : null);
	let guesses = $state<Guess[]>([]);

	onMount(async () => {
		if (!isNotFound) return;
		const lang = getLang();
		const wantAuthors = missed?.section === 'authors';
		const [b, s, a] = await Promise.allSettled([
			listBooks(lang),
			listSermons(lang),
			wantAuthors ? listAuthors(lang) : Promise.resolve([])
		]);
		if (b.status === 'fulfilled') books = b.value;
		if (s.status === 'fulfilled') sermons = s.value;
		if (!missed) return;
		const shelf: Guess[] =
			missed.section === 'authors'
				? a.status === 'fulfilled'
					? a.value.map((x) => ({ slug: x.slug, name: x.name, sub: '' }))
					: []
				: (missed.section === 'books' ? books : sermons).map((x) => ({
						slug: x.slug,
						name: x.title,
						sub: x.author.name
					}));
		const { forward, suggestions } = recoverSlug(missed.slug, shelf);
		if (forward) {
			location.replace(missed.withSlug(forward.slug) + page.url.search + page.url.hash);
			return;
		}
		guesses = suggestions;
	});

</script>

<svelte:head>
	<title>{title} — Ochorus</title>
	<!-- Never index not-found pages. The static adapter serves 200.html for
	     unknown paths, so without this a mistyped or stale URL could be indexed as
	     a soft-404 duplicate of the app shell.
	     ONLY a 404, though. A prerendered page re-runs load() on hydration, so an
	     API hiccup (a cold dyno, a deploy, a blocked fetch under Googlebot's
	     renderer) swaps a real page for this one — and noindex there tells Google
	     to DROP the page, a slow recovery. Without it, a transient failure is at
	     worst a soft 404 that Google retries. -->
	{#if isNotFound}<meta name="robots" content="noindex" />{/if}
</svelte:head>

<div class="page-col px-5 pb-24">
	<!-- Hero -->
	<section class="error-hero mx-auto flex max-w-xl flex-col items-center pt-20 pb-4 text-center">
		<!-- The logo, huge and faint behind the message (logo ideas #11). -->
		<BrandGlyph size={420} weightAt={64} class="watermark" />
		<!-- A spot drawing, as every empty state wears (beauty review #93): a
		     dotted way to a signpost for a lost address, a snuffed candle for a
		     failure. -->
		<EmptyArt name={isNotFound ? 'path' : 'failed'} class="mb-4" />
		<p class="mb-2 font-display text-display leading-none text-muted/60">{status || 500}</p>
		<h1 class="text-h1 mb-3">{title}</h1>
		<p class="mb-6 text-body text-muted">{message}</p>
		{#if isNotFound}
			<!-- A search box, not just a way home: the page already knows what was
			     asked for, and the library it would be searched in is already
			     loaded below. -->
			<form
				method="GET"
				action={localizeHref('/search')}
				role="search"
				class="mb-4 flex w-full max-w-sm items-center gap-2"
			>
				<input
					name="q"
					type="search"
					value={searchSeed}
					enterkeyhint="search"
					placeholder={t('search.placeholder')}
					aria-label={t('nav.search')}
					class="field grow"
				/>
				<button type="submit" class="btn btn-primary shrink-0">{t('nav.search')}</button>
			</form>
		{/if}
		{#if missed && guesses.length}
			<!-- Near misses of the slug asked for (see onMount); the alias case
			     forwarded instead. A row card, the shape of DailyShelf's. -->
			<section class="mb-6 w-full max-w-sm text-start" data-testid="notfound-guesses">
				<h2 class="section-label">{t('error.didYouMean')}</h2>
				<ul role="list" class="m-0 grid list-none gap-2 p-0">
					{#each guesses as g (g.slug)}
						<li>
							<a
								class="guess card-tint rounded-card border border-border bg-surface"
								href={missed.withSlug(g.slug)}
							>
								<span class="block font-medium text-text" dir="auto">{g.name}</span>
								{#if g.sub}<span class="block text-small text-muted" dir="auto">{g.sub}</span>{/if}
							</a>
						</li>
					{/each}
				</ul>
			</section>
		{/if}
		<!-- One primary per view (STYLE_GUIDE §5). The generic state offered two
		     solid buttons side by side, so neither read as the thing to do. -->
		<div class="flex flex-wrap items-center justify-center gap-3">
			{#if !isNotFound}
				<button class="btn btn-primary" onclick={() => location.reload()}>{t('error.tryAgain')}</button>
			{/if}
			<a class="btn btn-ghost" href={localizeHref('/')}>{t('error.goToLibrary')}</a>
		</div>
	</section>

	{#if isNotFound && hasPicks}
		<!-- "Fresh picks daily" divider -->
		<div class="mx-auto my-12 flex max-w-md items-center gap-4 text-muted">
			<span class="h-px flex-1 bg-gold/30"></span>
			<span class="eyebrow min-w-0 text-center">
				{t('error.picksLabel')}
			</span>
			<span class="h-px flex-1 bg-gold/30"></span>
		</div>

		{#if bookPicks.length}
			<section class="mb-14">
				<h2 class="text-h2 mb-1">{t('error.picksBooksHeading')}</h2>
				<p class="mb-6 text-small text-muted">{t('error.picksBooksSub')}</p>
				<div class="grid grid-cols-3 gap-4 sm:gap-6">
					{#each bookPicks as book (book.slug)}
						<a
							href={localizeHref(`/books/${book.slug}`)}
							class="group block hover:no-underline"
							data-testid="notfound-book"
						>
	<!-- The shared cover: real artwork when there is any, the house
							     plate otherwise. This page used to draw its own gradient
							     fallback, so a cover-less book looked different here than
							     everywhere else. -->
							<div class="transition-transform group-hover:-translate-y-1">
								<BookCover {book} />
							</div>
							<div class="mt-2">
								<div class="text-small font-medium text-text">{book.title}</div>
								<div class="text-small text-muted">{book.author.name}</div>
							</div>
						</a>
					{/each}
				</div>
			</section>
		{/if}

		{#if sermonPicks.length}
			<section>
				<h2 class="text-h2 mb-1">{t('error.picksSermonsHeading')}</h2>
				{#if LISTEN_ENABLED}<p class="mb-6 text-small text-muted">{t('error.picksSermonsSub')}</p>{/if}
				<div class="sermon-list">
					{#each sermonPicks as sermon (sermon.slug)}
						<div data-testid="notfound-sermon"><SermonCard {sermon} showAuthor /></div>
					{/each}
				</div>
			</section>
		{/if}
	{/if}
</div>

<style>
	.error-hero {
		position: relative;
		isolation: isolate;
	}
	.error-hero :global(.watermark) {
		position: absolute;
		top: 2rem;
		left: 50%; /* rtl-ok: centred */
		translate: -50% 0;
		width: min(26rem, 88vw);
		height: auto;
		z-index: -1;
		color: var(--accent);
		opacity: 0.05;
		pointer-events: none;
	}
	.guess {
		display: block;
		padding: 0.75rem 1rem;
		text-decoration: none;
	}
</style>
