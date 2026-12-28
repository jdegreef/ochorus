<script lang="ts">
	import type { HomeSermons, SermonTile } from '#lib/homeShelves.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { lang } from '#lib/lang.svelte.ts';
	import { listen } from '#lib/listen.svelte.ts';
	import { contentLang, readingTime } from '#lib/reading.ts';
	import { LISTEN_PARAM } from '#lib/listenOnArrival.ts';
	import Icon from '#lib/components/Icon.svelte';
	import Portrait from '#lib/components/Portrait.svelte';
	import QuoteText from '#lib/components/QuoteText.svelte';
	import SectionHeader from '#lib/components/SectionHeader.svelte';

	/**
	 * Sermons on the logged-out home (design review 2026-11, #24): the library's
	 * second-largest shelf had one line on the page (Sermon of the day). Three
	 * rows under three tabs — the sermons page's "Start with these", "Under 10
	 * min" and "Recent" — each with the preacher, the passage, the length, one
	 * line of the "In brief", and Listen, which opens the sermon reading aloud
	 * in the device's own voice (`?listen`, #lib/listenOnArrival).
	 *
	 * Every label is the sermons page's own, already in every catalogue. The
	 * picks come from the build's snapshot (#lib/homeShelves); none, and the
	 * section is not drawn.
	 */
	let { sermons }: { sermons: HomeSermons | undefined } = $props();
	const t = i18n.t;

	type Tab = 'start' | 'short' | 'recent';
	const TABS: { id: Tab; label: string }[] = [
		{ id: 'start', label: 'sermons.startWith' },
		{ id: 'short', label: 'sermons.lengthShort' },
		{ id: 'recent', label: 'sort.recent' }
	];
	const tabs = $derived(sermons ? TABS.filter((tab) => sermons[tab.id].length) : []);
	let chosen = $state<Tab>('start');
	const rows = $derived<SermonTile[]>(sermons?.[chosen] ?? []);
	// Under "Start with these", a sermon with a line of its own leads as a
	// card (homepage beauty #9): the preacher's face larger, one sentence in
	// the preacher's own words, the passage and the length; the others stay
	// rows beside it.
	// The lead comes from the quotations, so it may not be one of the three;
	// it then takes the third row's place, and the section still shows three.
	const quote = $derived(chosen === 'start' ? sermons?.quote : undefined);
	const lead = $derived(quote?.sermon);
	const rest = $derived(
		lead ? rows.filter((s) => s.slug !== lead.slug).slice(0, rows.length - 1) : rows
	);
	const panelId = $props.id();
</script>

<!-- The preacher, passage and length under a sermon's title: a row's and the
     lead card's. One line on purpose: whitespace between the tags would print. -->
{#snippet byline(s: SermonTile)}
	<span class="block text-small text-muted"
		>{s.author.name}{#if s.scripture_ref}<span class="sep meta-sep" aria-hidden="true">·</span><span class="passage"
				>{s.scripture_ref}</span
			>{/if}<span class="sep meta-sep" aria-hidden="true">·</span>{readingTime(s.word_count)}</span
	>
{/snippet}

{#if sermons && tabs.length}
	<section class="page-col px-5 pt-14">
		<SectionHeader
			title={t('sermons.title')}
			subtitle={t('sermons.tagline')}
			href={localizeHref('/sermons')}
			linkText={t('books.seeAll').replace('%n%', sermons.total.toLocaleString(lang.current))}
		/>
		{#if tabs.length > 1}
			<div class="mb-2 flex flex-wrap gap-2" role="group" aria-label={t('sermons.title')}>
				{#each tabs as tab (tab.id)}
					<button
						type="button"
						class="chip"
						class:active={chosen === tab.id}
						aria-pressed={chosen === tab.id}
						aria-controls={panelId}
						onclick={() => (chosen = tab.id)}>{t(tab.label)}</button
					>
				{/each}
			</div>
		{/if}
		<div id={panelId} class:with-lead={lead}>
		{#if lead && quote}
			<!-- To the line itself, as a quote card links (`quoteHref`). -->
			{@const href = localizeHref(`/sermons/${lead.slug}/?p=${quote.paragraph}`)}
			<a class="lead" {href}>
				<Portrait
					slug={lead.author.slug}
					name={lead.author.name}
					url={lead.author.photo_url}
					px={80}
					decorative
					class="lead-face h-16 w-16 rounded-full object-cover sm:h-20 sm:w-20"
				/>
				<span class="min-w-0">
					<blockquote class="lead-quote m-0" lang={contentLang(lead.language) || undefined}>
						<q><QuoteText text={quote.text} /></q>
					</blockquote>
					<span class="row-title mt-3 block" lang={contentLang(lead.language) || undefined} dir="auto">{lead.title}</span>
					{@render byline(lead)}
				</span>
			</a>
		{/if}
		<ul role="list" class="m-0 list-none p-0">
			{#each rest as s (s.slug)}
				{@const href = localizeHref(`/sermons/${s.slug}`)}
				<li class="row">
					<Portrait
						slug={s.author.slug}
						name={s.author.name}
						url={s.author.photo_url}
						px={48}
						decorative
						class="h-12 w-12 rounded-full object-cover"
					/>
					<a class="row-link min-w-0" {href}>
						<span class="row-title block" lang={contentLang(s.language) || undefined} dir="auto">{s.title}</span>
						{@render byline(s)}
						{#if s.summary}
							<span class="mt-0.5 line-clamp-1 text-small text-text" lang={contentLang(s.language) || undefined}
								>{s.summary}</span
							>
						{/if}
					</a>
					{#if listen.offered}
						<a class="listen-btn" href="{href}?{LISTEN_PARAM}" aria-label="{t('reader.listen')}: {s.title}"
							><Icon name="play" size={14} />{t('reader.listen')}</a
						>
					{/if}
				</li>
			{/each}
		</ul>
		</div>
	</section>
{/if}

<style>
	/* The house sermon row's anatomy (SermonCard): the serif title, one muted
	   meta line, one clamped line of the brief, hairlines between rows — with
	   the preacher's face at the start and Listen at the end. */
	.row {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr) auto;
		gap: 0.5rem 1rem;
		align-items: center;
		padding-block: 0.875rem;
		border-block-end: 1px solid var(--border);
	}
	.row:last-child {
		border-block-end: 0;
	}
	@media (max-width: 39.99rem) {
		.row {
			grid-template-columns: auto minmax(0, 1fr);
		}
		.listen-btn {
			grid-column: 2;
			justify-self: start;
		}
	}
	.row-link {
		color: var(--text);
		text-decoration: none;
	}
	.row-title {
		font-family: var(--font-display);
		font-size: var(--fs-body);
		font-weight: 600;
		line-height: 1.25;
		transition: color var(--duration-fast);
	}
	.row-link:hover .row-title,
	.row-link:focus-visible .row-title {
		color: var(--accent);
	}
	/* The house separator (app.css .sep) with room either side. */
	.meta-sep {
		margin-inline: 0.35em;
	}
	/* The passage in the accent, as a link's colour is: the section's red was
	   the only red on the page and pulled the eye off the titles (#9). */
	.passage {
		color: var(--accent);
		font-weight: 600;
	}
	/* The leading sermon beside the other rows on a wide screen; above them
	   on a phone. */
	.with-lead {
		display: grid;
		gap: 0.75rem 2rem;
		margin-block-start: 0.75rem;
	}
	@media (min-width: 48rem) {
		.with-lead {
			grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
			align-items: center;
		}
	}
	.lead {
		display: grid;
		grid-template-columns: auto minmax(0, 1fr);
		gap: 1.25rem;
		align-items: start;
		padding: 1.25rem 1.5rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface);
		color: var(--text);
		text-decoration: none;
	}
	.lead:hover .row-title,
	.lead:focus-visible .row-title {
		color: var(--accent);
	}
	.lead-quote {
		font-family: var(--font-display);
		font-size: var(--fs-h3);
		font-weight: 400;
		line-height: 1.4;
		text-wrap: pretty;
	}
	/* The opening mark hung in the ornament gold: the line's one ornament. */
	.lead-quote q::before {
		color: var(--ornament);
	}
	.listen-btn {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		min-height: 2.25rem;
		padding: 0.3rem 0.9rem;
		border: 1px solid var(--accent-soft-border);
		border-radius: var(--radius-pill);
		background: var(--accent-soft);
		color: var(--accent);
		font-size: var(--fs-small);
		font-weight: 600;
		white-space: nowrap;
		text-decoration: none;
	}
	.listen-btn:hover {
		border-color: var(--accent);
	}
	@media (prefers-reduced-motion: reduce) {
		.row-title {
			transition: none;
		}
	}
</style>
