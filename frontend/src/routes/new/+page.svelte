<script lang="ts">
	import Arrow from '$lib/components/Arrow.svelte';
	import BookCard from '$lib/components/BookCard.svelte';
	import BookCover from '$lib/components/BookCover.svelte';
	import ForInvite from '$lib/components/ForInvite.svelte';
	import GiftSheet from '$lib/components/GiftSheet.svelte';
	import Icon, { type IconName } from '$lib/components/Icon.svelte';
	import PersonCard from '$lib/components/PersonCard.svelte';
	import PlanShelfCard from '$lib/components/PlanShelfCard.svelte';
	import QandA from '$lib/components/QandA.svelte';
	import Seo from '$lib/components/Seo.svelte';
	import SermonCard from '$lib/components/SermonCard.svelte';
	import WordCards from '$lib/components/WordCards.svelte';
	import { track } from '$lib/analytics';
	import NewFaithSteps from '$lib/components/NewFaithSteps.svelte';
	import { BIBLE_STORY_PATH, bibleChapterOrder, bibleIn } from '$lib/bible';
	import { bibleStartPath } from '$lib/bibleHub';
	import { BIBLE_STEP } from '$lib/newFaithSteps';
	import { VERSES_HEADING, VERSES_NOTE } from '$lib/newFaithVerses';
	import { SITE_URL } from '$lib/config';
	import { FOR_LOCALES, forPath } from '$lib/forLinks';
	import { KEY_WORDS, definitionOf, glossaryHref } from '$lib/glossary';
	import { localizeHref } from '$lib/href';
	import { readingTime } from '$lib/reading';
	import { bookChapterPath } from '$lib/reading-schema';
	import {
		BIBLE_START,
		NEW_FAITH_EVENT,
		NEW_FAITH_LOCALES,
		NEW_FAITH_PATH,
		chapterMinutes,
		giftChoices,
		shareMessage
	} from '$lib/newFaith';
	import { hreflangExact, jsonLd, pickQa } from '$lib/seo';

	/**
	 * New to the Faith ($lib/newFaith): the page a pastor or friend sends to
	 * someone who has just come to Christ. A Utility/prose page by its anatomy
	 * (the welcome page is its model: a letter, one book to start, a first
	 * step), then the library's new-believer material in the order a beginner
	 * needs it — the numbered path, the questions they're asking, three books,
	 * the daily habits, the Bible, the church, and the people who went before.
	 *
	 * Its words are the page's own ($lib/newFaithCopy, one file per language);
	 * every section shows what this language has and is left out when it has
	 * nothing (no English fallback).
	 */
	let { data } = $props();

	const c = $derived(data.copy);
	const lang = $derived(data.lang);
	const first = $derived(data.ladder[0]?.book ?? null);
	const firstMinutes = $derived(first ? chapterMinutes(first) : 0);
	const planHref = $derived(data.plan ? localizeHref(`/plans/${data.plan.slug}`) : null);
	const path = `${NEW_FAITH_PATH}/`;
	const pageUrl = $derived(`${SITE_URL}${localizeHref(path)}`);
	const invite = $derived(shareMessage(c, pageUrl));
	const qa = $derived(pickQa(c.questions, []));
	// The glossary is English only ($lib/glossary), like its pages.
	const words = $derived(lang === 'en' ? KEY_WORDS : []);
	const leaders = $derived(
		(FOR_LOCALES as readonly string[]).includes(lang)
			? forPath('new-believers', lang as (typeof FOR_LOCALES)[number])
			: null
	);
	const report = (action: string) => track(NEW_FAITH_EVENT, { action });
	const gifts = $derived(giftChoices(data.ladder));
	let giving = $state(false);

	/** Where each first-week step leads (`NewFaithSteps`). */
	const stepHrefs = $derived({
		plan: planHref ?? undefined,
		book: first ? localizeHref(bookChapterPath(first.slug, 1, false)) : undefined,
		pray: data.pray ? localizeHref(`/articles/${data.pray.slug}/`) : undefined,
		bible: bibleIn(lang)
			? localizeHref(bookChapterPath(BIBLE_STEP, bibleChapterOrder(1), false))
			: undefined,
		word: words.length ? '#nf-words' : undefined,
		tell: data.tell ? localizeHref(`/articles/${data.tell.slug}/`) : undefined,
		church: data.church[0] ? localizeHref(`/articles/${data.church[0].slug}/`) : undefined
	});

	const DAILY: { key: 'read' | 'pray' | 'tell'; icon: IconName }[] = [
		{ key: 'read', icon: 'book' },
		{ key: 'pray', icon: 'heart' },
		{ key: 'tell', icon: 'users' }
	];
	const dailyHref = (key: 'read' | 'pray' | 'tell'): string | null => {
		if (key === 'read') return planHref;
		const a = key === 'pray' ? data.pray : data.tell;
		return a ? localizeHref(`/articles/${a.slug}/`) : null;
	};

	const pageLd = $derived(
		jsonLd({
			'@context': 'https://schema.org',
			'@type': 'WebPage',
			name: c.seoTitle,
			description: c.seoDescription,
			url: pageUrl,
			inLanguage: lang,
			isPartOf: { '@type': 'WebSite', name: 'Ochorus', url: SITE_URL },
			isAccessibleForFree: true
		})
	);
</script>

<Seo
	title="{c.seoTitle} — Ochorus"
	description={c.seoDescription}
	canonical={pageUrl}
	hreflang={hreflangExact(path, [...NEW_FAITH_LOCALES])}
	structuredData={[pageLd, ...(qa.ld ? [qa.ld] : [])]}
/>

<div class="page-col px-5 py-10" {lang}>
	<!-- The hero: the letter and the one thing to do tonight, beside the book
	     to begin with. On a phone the book card follows the buttons. -->
	<section class="hero" aria-labelledby="nf-title">
		<div class="min-w-0">
			<p class="eyebrow text-gold-ink">{c.eyebrow}</p>
			<h1 id="nf-title" class="mt-2 text-balance font-display text-h1 font-semibold leading-tight">
				{c.title}
			</h1>
			<div class="letter font-display text-body">
				{#each c.letter as p (p)}<p>{p}</p>{/each}
			</div>
			<p class="mt-4 flex items-center gap-2 text-small text-muted">
				<Icon name="check" size={16} class="shrink-0 text-accent" />{c.free}
			</p>
			<div class="mt-6 flex flex-wrap gap-3">
				{#if planHref}
					<a
						class="btn btn-primary hover:no-underline"
						href={planHref}
						onclick={() => report('start-plan')}
					>
						{c.startPlan}
					</a>
				{/if}
				<a
					class="btn btn-ghost hover:no-underline"
					href="#share"
					onclick={() => report('share-jump')}
				>
					<Icon name="share" size={16} />
					{c.share}
				</a>
			</div>
			{#if data.plan}
				<p class="mt-3 text-small text-muted">
					{c.planMeta.replace('%n%', String(data.plan.day_count))}
				</p>
			{/if}
		</div>

		<div class="aside">
			{#if first}
				{@const href = localizeHref(bookChapterPath(first.slug, 1, false))}
				<div class="first rounded-card border border-border bg-surface">
					<a
						class="first-cover"
						{href}
						tabindex="-1"
						aria-hidden="true"
						onclick={() => report('first-book')}
					>
						<BookCover book={first} />
					</a>
					<div class="min-w-0">
						<p class="eyebrow text-gold-ink">{c.firstBookEyebrow}</p>
						<h2 class="mt-1 font-display text-h3 font-semibold" lang={first.language}>
							{first.title}
						</h2>
						<p class="text-small text-muted">{first.author.name}</p>
						<p class="mt-2 text-small">{c.firstBookWhy}</p>
						<a
							class="btn btn-sm mt-3 hover:no-underline"
							{href}
							onclick={() => report('first-book')}
						>
							{c.readChapterOne}
						</a>
						{#if firstMinutes}
							<p class="mt-2 text-small text-muted">
								{c.chapterMinutes.replace('%m%', String(firstMinutes))}
							</p>
						{/if}
					</div>
				</div>
			{/if}
			<NewFaithSteps
				words={c.steps}
				{lang}
				planSlug={data.plan?.slug ?? null}
				firstBook={first?.slug ?? null}
				hrefs={stepHrefs}
				onaction={report}
			/>
		</div>
	</section>

	{#if data.path.length}
		<!-- One numbered path: the order is the point (the Articles hub's recipe). -->
		<section class="mt-14" aria-labelledby="nf-path">
			<h2 id="nf-path" class="text-h2">{c.pathHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.pathNote}</p>
			<ol class="path mt-6">
				{#each data.path as a, i (a.slug)}
					<li>
						<a
							href={localizeHref(`/articles/${a.slug}/`)}
							class="step rounded-card border border-border bg-surface text-inherit hover:no-underline"
							onclick={() => report(`path-${i + 1}`)}
						>
							<span class="num" aria-hidden="true">{i + 1}</span>
							<span class="flex min-w-0 flex-col">
								<span class="eyebrow text-accent">
									{c.pathStep.replace('%n%', String(i + 1))}<span class="sep">
										{' · '}
									</span>{readingTime(a.word_count)}
								</span>
								<span class="text-body font-semibold text-text">{a.h1}</span>
							</span>
						</a>
					</li>
				{/each}
			</ol>
		</section>
	{/if}

	{#if data.asking.length}
		<section class="mt-14" aria-labelledby="nf-asking">
			<h2 id="nf-asking" class="text-h2">{c.askingHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.askingNote}</p>
			<div class="asking mt-6">
				{#each data.asking as g (g.key)}
					<div class="min-w-0">
						<h3 class="font-display text-h3 font-semibold">{c.asking[g.key]}</h3>
						<ul class="mt-2 flex flex-col gap-1.5">
							{#each g.articles as a (a.slug)}
								<li><a href={localizeHref(`/articles/${a.slug}/`)} class="text-body">{a.h1}</a></li>
							{/each}
						</ul>
					</div>
				{/each}
			</div>
		</section>
	{/if}

	{#if data.ladder.length > 1}
		<section class="mt-14" aria-labelledby="nf-ladder">
			<h2 id="nf-ladder" class="text-h2">{c.ladderHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.ladderNote}</p>
			<ol class="ladder mt-6">
				{#each data.ladder as rung, i (rung.book.slug)}
					<li class="min-w-0">
						<p class="mb-2 text-eyebrow text-gold-ink">{c.rungs[i]}</p>
						<BookCard book={rung.book} showAuthor showSeries={false} />
						{#if rung.simpler}
							<p class="mt-2 text-small">
								<a href={localizeHref(`/books/${rung.simpler.slug}`)}>{c.simpler} <Arrow /></a>
							</p>
						{/if}
					</li>
				{/each}
			</ol>
		</section>
	{/if}

	<section class="mt-14" aria-labelledby="nf-daily">
		<h2 id="nf-daily" class="text-h2">{c.dailyHeading}</h2>
		<p class="mt-2 max-w-prose text-body text-muted">{c.dailyNote}</p>
		<ul class="daily mt-6">
			{#each DAILY as d (d.key)}
				{@const href = dailyHref(d.key)}
				<li class="rounded-card border border-border bg-surface p-5">
					<span class="inline-flex items-center gap-2 text-h3 font-display font-semibold">
						<span class="inline-flex text-gold-ink"><Icon name={d.icon} size={22} /></span>{c.daily[
							d.key
						][0]}
					</span>
					<p class="mt-2 text-body text-muted">{c.daily[d.key][1]}</p>
					{#if href}
						<p class="mt-3 text-small">
							<a {href} onclick={() => report(`daily-${d.key}`)}>
								{d.key === 'read'
									? data.plan?.title
									: d.key === 'pray'
										? data.pray?.h1
										: data.tell?.h1}
								<Arrow />
							</a>
						</p>
					{/if}
				</li>
			{/each}
		</ul>
	</section>

	<section class="mt-14" aria-labelledby="nf-bible">
		<h2 id="nf-bible" class="text-h2">{c.bibleHeading}</h2>
		<p class="mt-2 max-w-prose text-body text-muted">{c.bibleBody}</p>
		<p class="mt-2 max-w-prose text-body text-muted">{c.noBible}</p>
		{#if bibleIn(lang)}
			<div class="mt-4 flex flex-wrap gap-3">
				<a
					class="btn btn-ghost hover:no-underline"
					href={localizeHref(bibleStartPath(BIBLE_START))}
					onclick={() => report('bible-start')}
				>
					<Icon name="scroll" size={16} />
					{c.bibleStart}
				</a>
				<a
					class="btn btn-ghost hover:no-underline"
					href={localizeHref(`${BIBLE_STORY_PATH}/`)}
					onclick={() => report('bible-story')}
				>
					{c.bibleStory}
				</a>
			</div>
		{/if}
	</section>

	{#if words.length}
		<section class="mt-14" aria-labelledby="nf-words">
			<h2 id="nf-words" class="text-h2">{c.wordsHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.wordsNote}</p>
			<dl class="words mt-6">
				{#each words as w (w)}
					<div class="rounded-card border border-border bg-surface p-4">
						<dt class="font-display text-h3 font-semibold capitalize">
							<a class="text-accent" href={localizeHref(glossaryHref(w))}>{w}</a>
						</dt>
						<dd class="mt-1 text-small text-muted">{definitionOf(w)}</dd>
					</div>
				{/each}
			</dl>
			<WordCards {words} define={definitionOf} onaction={report} />
			<p class="mt-4 text-small">
				<a href={localizeHref('/glossary/')}>{c.wordsMore} <Arrow /></a>
			</p>
		</section>
	{/if}

	{#if data.verses.length}
		<section class="mt-14" aria-labelledby="nf-verses">
			<h2 id="nf-verses" class="text-h2">{VERSES_HEADING}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{VERSES_NOTE}</p>
			<ol class="verses mt-6">
				{#each data.verses as v (v.ref)}
					<li class="rounded-card border border-border bg-surface p-4">
						{#if v.text}
							<blockquote class="font-display text-body">{v.text}</blockquote>
						{/if}
						<p class="mt-2 text-small font-semibold">
							{#if v.href}
								<a href={localizeHref(v.href)} onclick={() => report('verse-open')}>{v.ref}</a>
							{:else}
								{v.ref}
							{/if}
							<span class="font-normal text-muted">· OWB</span>
						</p>
						<p class="mt-1 text-small text-muted">{v.why}</p>
					</li>
				{/each}
			</ol>
		</section>
	{/if}

	<section class="church mt-14 rounded-card bg-surface-2 px-6 py-8" aria-labelledby="nf-church">
		<h2 id="nf-church" class="text-h2">{c.churchHeading}</h2>
		<p class="mt-2 max-w-prose text-body">{c.churchBody}</p>
		{#if data.church.length}
			<ul class="mt-4 flex flex-wrap gap-x-6 gap-y-2">
				{#each data.church as a (a.slug)}
					<li>
						<a href={localizeHref(`/articles/${a.slug}/`)} class="text-body">{a.h1} <Arrow /></a>
					</li>
				{/each}
			</ul>
		{/if}
	</section>

	{#if data.basics.length}
		<section class="mt-14" aria-labelledby="nf-basics">
			<h2 id="nf-basics" class="text-h2">{c.sermonsHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.sermonsNote}</p>
			<div class="sermon-list mt-6">
				{#each data.basics as sermon (sermon.slug)}
					<SermonCard {sermon} showAuthor />
				{/each}
			</div>
		</section>
	{/if}

	{#if data.lives.length}
		<section class="mt-14" aria-labelledby="nf-lives">
			<h2 id="nf-lives" class="text-h2">{c.livesHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.livesNote}</p>
			<div class="book-grid mt-6">
				{#each data.lives as book (book.slug)}
					<BookCard {book} showAuthor />
				{/each}
			</div>
		</section>
	{/if}

	{#if data.friends.length}
		<section class="mt-14" aria-labelledby="nf-friends">
			<h2 id="nf-friends" class="text-h2">{c.friendsHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.friendsNote}</p>
			<ul class="friends mt-6">
				{#each data.friends as person (person.slug)}
					<li><PersonCard {person} /></li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if data.plans.length}
		<section class="mt-14" aria-labelledby="nf-plans">
			<h2 id="nf-plans" class="text-h2">{c.plansHeading}</h2>
			<p class="mt-2 max-w-prose text-body text-muted">{c.plansNote}</p>
			<div class="mt-6 grid items-stretch gap-5 sm:grid-cols-2 lg:grid-cols-3">
				{#each data.plans as plan (plan.slug)}
					<PlanShelfCard {plan} headingLevel={3} />
				{/each}
			</div>
		</section>
	{/if}

	<section id="share" class="jump-anchor mt-14" aria-labelledby="nf-share">
		<h2 id="nf-share" class="text-h2">{c.shareHeading}</h2>
		<p class="mt-2 max-w-prose text-body text-muted">{c.shareBody}</p>
		<div class="mt-6 max-w-2xl">
			<ForInvite
				message={invite}
				subject={c.shareSubject}
				words={c.invite}
				link={pageUrl}
				chrome={c}
				onaction={(a) => report(a.replace('invite-', 'share-'))}
				flyer={{
					eyebrow: c.flyer.eyebrow,
					title: c.flyer.title,
					line: c.flyer.line,
					url: pageUrl,
					scan: c.flyer.scan,
					free: c.flyer.free,
					qrLabel: c.flyer.title
				}}
			/>
		</div>
		{#if gifts.length}
			<div class="give mt-6 max-w-2xl rounded-card border border-border bg-surface">
				<div class="min-w-0">
					<h3 class="font-display text-h3 font-semibold">{c.gift.heading}</h3>
					<p class="mt-1 text-small text-muted">{c.gift.body}</p>
				</div>
				<button
					type="button"
					class="btn btn-ghost"
					aria-haspopup="dialog"
					onclick={() => {
						giving = true;
						report('gift-open');
					}}
				>
					<Icon name="gift" size={16} />
					{c.gift.button}
				</button>
			</div>
			{#if giving}
				<GiftSheet
					choices={gifts}
					language={lang}
					heading={c.gift.heading}
					intro={c.gift.body}
					chooseLabel={c.gift.choose}
					source="new"
					onClose={() => (giving = false)}
				/>
			{/if}
		{/if}
	</section>

	<QandA title={c.questionsHeading} items={qa.items} headingClass="text-h2" />

	<section class="close mt-14 border-t border-border pt-8" aria-labelledby="nf-close">
		<h2 id="nf-close" class="text-h2">{c.closeHeading}</h2>
		<p class="mt-2 text-body text-muted">{c.closeBody}</p>
		{#if planHref}
			<a
				class="btn btn-primary mt-4 hover:no-underline"
				href={planHref}
				onclick={() => report('start-plan-close')}
			>
				{c.startPlan}
			</a>
		{/if}
		{#if leaders}
			<p class="mt-8 text-small"><a href={leaders}>{c.leaders} <Arrow /></a></p>
		{/if}
	</section>
</div>

<style>
	.hero {
		display: grid;
		gap: 2rem;
		align-items: start;
	}
	@media (min-width: 1024px) {
		.hero {
			grid-template-columns: minmax(0, 1fr) minmax(0, 24rem);
			gap: 3rem;
		}
	}
	.verses {
		display: grid;
		gap: 1rem;
		list-style: none;
		padding: 0;
	}
	@media (min-width: 768px) {
		.verses {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}
	.give {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 1.25rem;
	}
	.aside {
		display: grid;
		gap: 1.25rem;
		min-width: 0;
	}
	.letter {
		display: grid;
		gap: 0.9rem;
		margin-top: 1.25rem;
		max-width: 40rem;
		line-height: 1.7;
	}
	.first {
		display: grid;
		grid-template-columns: 5.5rem minmax(0, 1fr);
		gap: 1.25rem;
		align-items: start;
		padding: 1.25rem;
	}
	@media (min-width: 640px) {
		.first {
			grid-template-columns: 8rem minmax(0, 1fr);
		}
	}

	.path {
		display: grid;
		gap: 0.75rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 16rem), 1fr));
	}
	.step {
		display: flex;
		align-items: flex-start;
		gap: 0.85rem;
		height: 100%;
		padding: 1rem;
	}
	.step:hover {
		border-color: var(--border-strong);
	}
	.num {
		display: inline-grid;
		flex: none;
		place-items: center;
		width: 2rem;
		height: 2rem;
		border-radius: 50%;
		background: var(--accent-soft);
		color: var(--accent);
		font-weight: 700;
	}

	.asking {
		display: grid;
		gap: 1.5rem 2rem;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr));
	}

	.ladder {
		display: grid;
		gap: 1.5rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 11rem), 1fr));
		max-width: 44rem;
	}

	.daily {
		display: grid;
		gap: 1rem;
		grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
	}

	.words {
		display: grid;
		gap: 0.75rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr));
	}
	.words dd {
		margin: 0;
	}

	.friends {
		display: grid;
		gap: 0.75rem;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 15rem), 1fr));
	}
</style>
