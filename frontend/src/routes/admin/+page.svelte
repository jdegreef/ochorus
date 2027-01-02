<script lang="ts">
	import { goto } from '$app/navigation';
	import { apiFetchRaw } from '#lib/api.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { adminResource } from '#lib/adminResource.svelte.ts';
	import AdminGate from '#lib/components/AdminGate.svelte';
	import { type SourceType } from '#lib/library-public.ts';
	import { SOURCE_LABELS } from '#lib/adminCatalog.ts';
	import {
		adminBookHref,
		getAdminStats,
		getAdminTrends,
		getAdminAttention,
		getJobsBoard,
		countJobsByLanguageType,
		type TranslationJobType
	} from '#lib/library-admin.ts';
	import { localeName } from '#lib/lang.svelte.ts';
	import AddLanguageForm from '#lib/components/AddLanguageForm.svelte';
	import { jobTiles, todoItems, type TodoItem } from '#lib/adminDashboard.ts';
	import DashboardPulse from '#lib/components/admin/DashboardPulse.svelte';
	import LevelProgress from '#lib/components/admin/LevelProgress.svelte';
	import StartHere from '#lib/components/admin/StartHere.svelte';

	let exporting = $state<'csv' | 'json' | null>(null);

	async function exportInventory(fmt: 'csv' | 'json') {
		exporting = fmt;
		try {
			const res = await apiFetchRaw(`/api/admin/export/${fmt === 'csv' ? '?fmt=csv' : ''}`);
			const blob = await res.blob();
			const url = URL.createObjectURL(blob);
			const a = document.createElement('a');
			a.href = url;
			a.download = `ochorus-inventory.${fmt}`;
			a.click();
			URL.revokeObjectURL(url);
		} catch {
			/* denied or offline — the dashboard already surfaces auth errors */
		} finally {
			exporting = null;
		}
	}

	// Internal tool: copy is English-only (not run through Paraglide).
	// `loadedAt` is when the server computed the figures (it memoises them until
	// content changes — `computed_at`), stamped by onLoad only on a
	// non-superseded payload, so the header says how fresh they are: a snapshot
	// is easy to misread as live.
	let loadedAt = $state<Date | null>(null);
	// Refresh asks the server to recompute the stats and re-read the GitHub queue
	// rather than answer from its memos; the automatic loads (sign-in settling,
	// navigation) take the memos. Set only for the synchronous span of
	// `refresh()` — each load calls its fetcher before its first await.
	let fresh = false;
	const dashboard = adminResource(
		() => getAdminStats(fresh),
		'Something went wrong loading the dashboard.',
		undefined,
		(r) => (loadedAt = r.computed_at ? new Date(r.computed_at) : new Date())
	);
	// How things are moving (pulse, level progress): its own
	// resource, so the time-based figures never wait on (or block) the stats.
	const trendsRes = adminResource(
		() => getAdminTrends(fresh),
		'Something went wrong loading the trends.'
	);

	function refresh() {
		fresh = true;
		void dashboard.load();
		void trendsRes.load();
		void attentionRes.load();
		void jobsRes.load();
		fresh = false;
	}
	const stats = $derived(dashboard.data);

	// The "needs attention" hub — its own resource so it paints as soon as it
	// loads, independent of the (heavier) stats call. The API returns raw signals;
	// the ranking, labels and links are composed here (admin is English-only).
	const attentionRes = adminResource(getAdminAttention, 'Something went wrong loading attention.');
	const att = $derived(attentionRes.data);

	// The job queue is GitHub issues, reached over a slow paginated API that can
	// be unconfigured or unreachable. Kept as its own best-effort resource so it
	// NEVER blocks the (DB-fast) By-language table: the counts paint immediately
	// and the "+N queued" overlay (countJobsByLanguageType, unit-tested) fills in
	// when jobs arrive — or stays silent if it can't.
	const jobsRes = adminResource(
		() => getJobsBoard(fresh),
		'Something went wrong loading the queue.'
	);
	const board = $derived(jobsRes.data);
	// A job already shipped (`done`, its issue left open) is not still to come.
	const queued = $derived(
		countJobsByLanguageType(
			(board?.jobs ?? [])
				.filter((j) => j.kind === 'translation' && j.status !== 'done')
				.map((j) => ({ language: j.language, type: j.type as TranslationJobType }))
		)
	);

	const dotClass: Record<TodoItem['tone'], string> = {
		critical: 'bg-danger',
		waiting: 'bg-warning',
		demand: 'bg-accent'
	};
	// Stalled jobs are a to-do, so "all clear" waits for a job list that was read.
	const jobsUnread = $derived(
		!!jobsRes.error || (!!board?.configured && board.github === 'down')
	);
	const todos = $derived(att ? todoItems(att, board) : []);
	const scopeLabel = $derived(
		att?.scope ? `In your languages: ${att.scope.map((c) => localeName(c)).join(', ') || 'none'}` : ''
	);
	// Integrity is "clean" when neither structural count is set — shown as
	// reassurance rather than an empty gap.
	const integrityClean = $derived(!!att && att.empty_chapters === 0 && att.empty_books === 0);

	// The newest books readers can open (the API leaves drafts out).
	const shipped = $derived(stats?.recent_books ?? []);

	const nf = new Intl.NumberFormat('en');
	const fmt = (n: number | null | undefined) => nf.format(n ?? 0);
	const timeFmt = (d: Date) => d.toLocaleTimeString('en', { hour: '2-digit', minute: '2-digit' });
	const dateFmt = (iso: string) =>
		new Date(iso).toLocaleDateString('en', { year: 'numeric', month: 'short', day: 'numeric' });

	// Headline numbers, in a fixed order.
	const cards = $derived(
		stats
			? [
					{ label: 'Works', value: stats.totals.works, sub: 'distinct titles' },
					{
						label: 'Books',
						value: stats.totals.books,
						sub: `${fmt(stats.totals.published_books)} published`
					},
					{ label: 'Chapters', value: stats.totals.chapters, sub: 'across all books' },
					{
						label: 'Words',
						value: stats.totals.words,
						// A raw word count is abstract; hours-to-read (~200 wpm) is relatable.
						// The words are still chapters + sermons — that stays true.
						sub: `≈ ${fmt(Math.round(stats.totals.words / 12000))} hrs of reading`
					},
					{
						label: 'Sermons',
						value: stats.totals.sermons,
						sub: `${fmt(stats.totals.published_sermons)} published`
					},
					{
						label: 'Plans',
						value: stats.totals.plans,
						sub: `${fmt(stats.totals.published_plans)} published`
					},
					{
						label: 'Authors',
						value: stats.totals.authors,
						sub: `${fmt(stats.totals.authors_with_bio)} with a bio`
					},
					{ label: 'Languages', value: stats.totals.languages, sub: 'with content' }
				]
			: []
	);
</script>

<svelte:head><title>{auth.adminLabel} — Ochorus</title><meta name="robots" content="noindex" /></svelte:head>

<div class="mx-auto max-w-admin px-5 py-10 lg:px-8">
	<header class="mb-10 flex flex-wrap items-end justify-between gap-4">
		<div>
			<p class="eyebrow mb-2 text-accent">{auth.adminLabel}</p>
			<h1 class="text-display">Dashboard</h1>
			<p class="mt-2 text-body text-muted">Who is reading, what needs you, what is in progress and what shipped.</p>
		</div>
		{#if stats}
			<div class="flex flex-wrap items-center gap-2">
				{#if loadedAt}
					<span class="mr-1 text-small text-muted" title={loadedAt.toLocaleString('en')}
						>Updated {timeFmt(loadedAt)}</span
					>
				{/if}
				<button class="btn btn-sm btn-ghost" onclick={() => exportInventory('csv')} disabled={!!exporting} aria-busy={exporting === 'csv' ? 'true' : undefined}>
					{#if exporting === 'csv'}<span class="btn-spinner" aria-hidden="true"></span>{/if}Export CSV
				</button>
				<button class="btn btn-sm btn-ghost" onclick={() => exportInventory('json')} disabled={!!exporting} aria-busy={exporting === 'json' ? 'true' : undefined}>
					{#if exporting === 'json'}<span class="btn-spinner" aria-hidden="true"></span>{/if}Export JSON
				</button>
				<button class="btn btn-ghost" onclick={refresh} disabled={dashboard.loading} aria-busy={dashboard.loading ? 'true' : undefined}>
					{#if dashboard.loading}<span class="btn-spinner" aria-hidden="true"></span>{/if}Refresh
				</button>
			</div>
		{/if}
	</header>

	<!-- A new admin's first steps (nothing for a super admin, or once done). -->
	<StartHere />

	<!-- Who is reading. -->
	{#if trendsRes.data}
		<section class="mb-10" aria-labelledby="reading-h">
			<div class="mb-3 flex flex-wrap items-baseline justify-between gap-2">
				<h2 id="reading-h" class="text-h2">Who is reading</h2>
				<a href="/crm/engagement" class="text-small font-semibold text-accent hover:underline">Engagement →</a>
			</div>
			<DashboardPulse pulse={trendsRes.data.pulse} />
			<p class="mt-2 text-small text-muted">Readers and reading time count signed-in readers only.</p>
		</section>
	{:else if trendsRes.error}
		<p class="mb-8 text-small text-muted">Reader numbers unavailable: {trendsRes.error}</p>
	{/if}

	<!-- What needs you: each signal once (#lib/adminDashboard todoItems). Its own
	     resource, so it paints before the heavier stats call and never blocks it. -->
	{#if att}
		<section class="mb-10" aria-labelledby="needs-h">
			<div class="mb-3 flex flex-wrap items-baseline justify-between gap-2">
				<h2 id="needs-h" class="text-h2">What needs you</h2>
				{#if scopeLabel}<span class="text-small text-muted">{scopeLabel}</span>{/if}
			</div>
			<div class="overflow-hidden rounded-card border border-border bg-surface">
				{#if todos.length}
					<ul class="divide-y divide-border">
						{#each todos as t (t.key)}
							<li>
								<a
									href={t.href}
									class="flex items-center gap-3 px-4 py-3 hover:bg-surface-2 hover:no-underline sm:px-5"
								>
									<span class="h-2 w-2 shrink-0 rounded-full {dotClass[t.tone]}"></span>
									<span class="min-w-0 flex-1 sm:flex sm:items-baseline sm:gap-3">
										<span class="block font-semibold text-text">
											{#if t.count !== null}<span class="tabular-nums">{fmt(t.count)}</span>{' '}{/if}{t.label}
										</span>
										{#if t.detail}<span class="block text-small {t.late ? 'text-danger' : 'text-muted'}">{t.detail}</span>{/if}
									</span>
									<span class="shrink-0 text-small font-semibold text-accent">{t.action} →</span>
								</a>
							</li>
						{/each}
					</ul>
				{:else}
					<p class="px-5 py-4 text-body text-muted">
						{#if jobsUnread}Nothing else needs you, but the job list couldn't be read, so stalled jobs may be missing.{:else if !board}Checking the job list…{:else}Nothing needs you right now.{/if}
					</p>
				{/if}
				{#if integrityClean}
					<p class="border-t border-border px-4 py-2.5 text-small text-muted sm:px-5">
						<span class="text-accent" aria-hidden="true">✓</span> Every published book and chapter has its text.
					</p>
				{/if}
			</div>
		</section>
	{:else if attentionRes.error}
		<p class="mb-8 text-small text-muted">To-do list unavailable: {attentionRes.error}</p>
	{/if}

	<!-- What is in progress: the job queue, and each language's next level. -->
	{#if board?.configured || trendsRes.data}
		<section class="mb-10" aria-labelledby="progress-h">
			<div class="mb-3 flex flex-wrap items-baseline justify-between gap-2">
				<h2 id="progress-h" class="text-h2">What is in progress</h2>
				{#if board?.configured}
					<a href="/languages/jobs" class="text-small font-semibold text-accent hover:underline">Jobs →</a>
				{/if}
			</div>
			{#if board?.configured}
				{#if board.github === 'down'}
					<p class="mb-4 text-small text-warning">GitHub couldn't be read, so the job counts are missing.</p>
				{:else}
					<div class="mb-4 grid grid-cols-2 gap-2 sm:gap-4">
						{#each jobTiles(board) as t (t.label)}
							<div class="min-w-0 rounded-card border border-border bg-surface p-3 sm:p-5">
								<div class="stat-number-sm">{fmt(t.value)}</div>
								<div class="mt-2 text-small font-semibold text-text">{t.label}</div>
								<div class="hidden text-small text-muted sm:block">{t.sub}</div>
							</div>
						{/each}
					</div>
				{/if}
			{/if}
			{#if trendsRes.data}<LevelProgress languages={trendsRes.data.languages} />{/if}
		</section>
	{/if}

	<AdminGate resource={dashboard} errorTitle="Couldn't load the dashboard">
		{#snippet loading()}
			<!-- Mirrors the real layout (8 stat tiles) so the first
			     paint has shape instead of a bare "Loading…" on empty cream. -->
			<div class="grid grid-cols-2 gap-4 sm:grid-cols-4" aria-hidden="true">
				{#each Array(8) as _, i (i)}
					<div class="rounded-card border border-border bg-surface p-5">
						<div class="h-8 w-20 animate-pulse rounded bg-surface-2"></div>
						<div class="mt-3 h-3 w-16 animate-pulse rounded bg-surface-2"></div>
						<div class="mt-2 h-3 w-24 animate-pulse rounded bg-surface-2"></div>
					</div>
				{/each}
			</div>
			<span class="sr-only">Loading the dashboard…</span>
		{/snippet}
		{#snippet children(s)}
			<!-- What shipped: the newest books that are live. -->
			<section class="mb-10" aria-labelledby="shipped-h">
				<div class="mb-3 flex flex-wrap items-baseline justify-between gap-2">
					<h2 id="shipped-h" class="text-h2">What shipped</h2>
					<a href="/content/books?view=editions&amp;sort=newest" class="text-small font-semibold text-accent hover:underline">Newest books →</a>
				</div>
				<div class="rounded-card border border-border bg-surface p-5">
				{#if shipped.length}
					<ul class="grid gap-x-10 gap-y-3 md:grid-cols-2">
						{#each shipped as b (`${b.slug}-${b.language}`)}
							<li class="flex items-start justify-between gap-3">
								<div class="min-w-0">
									<a
										href={adminBookHref(b.slug)}
										class="block truncate font-semibold text-text hover:text-accent"
										>{b.title}</a
									>
									<div class="text-small text-muted">
										{b.author} · {b.language}
									</div>
								</div>
								<span class="shrink-0 text-small text-muted">{dateFmt(b.created_at)}</span>
							</li>
						{/each}
					</ul>
				{:else}
					<p class="text-body text-muted">No books went live lately.</p>
				{/if}
				</div>
			</section>

			<h2 class="mb-3 text-h2">The library</h2>
			<!-- Headline totals -->
			<section class="mb-10 grid grid-cols-2 gap-4 lg:grid-cols-4">
				{#each cards as c, i (c.label)}
					<div class="min-w-0 rounded-card border border-border bg-surface p-4 sm:p-5">
						<!-- The first four (Works / Books / Chapters / Words) are the library's
						     scale and carry the large figure; the rest read as secondary. -->
						<!-- A phone's half-width tile can't hold "98,237,936" at headline size. -->
						<div class={i < 4 ? 'stat-number max-sm:text-(length:--fs-h2)' : 'stat-number-sm'}>{fmt(c.value)}</div>
						<div class="mt-2 text-small font-semibold text-text">{c.label}</div>
						<div class="text-small text-muted">{c.sub}</div>
					</div>
				{/each}
			</section>

			<!-- By language -->
			<section class="mb-10">
				<div class="mb-1 flex flex-wrap items-center justify-between gap-2">
					<h3 class="text-h3">By language</h3>
					<a href="/languages/coverage" class="text-small font-semibold text-accent hover:underline">Coverage matrix →</a>
				</div>
				<p class="mb-3 text-small text-muted">
					Select a language to see what's translated and what to work on next.
					{#if board?.github === 'stale'}<span class="text-warning">GitHub isn't answering — the queued counts are from its last answer{#if board.read_at} at {timeFmt(new Date(board.read_at))}{/if}.</span>{/if}
				</p>
				<!-- The gold "+N" beside a count is items queued to translate into this
				     language but not yet live — additive, so "25 +11" is 25 live and 11
				     coming. Parentheses stay reserved for the "(N pub)" published subset.
				     Rendered from `queued`; blank (never "+0") when nothing is queued. -->
				{#snippet plus(code: string, type: TranslationJobType)}
					{@const n = queued[code]?.[type] ?? 0}
					{#if n}<span
							class="ml-1 text-small font-medium text-warning"
							title="Queued to translate">+{n}</span
						>{/if}
				{/snippet}
				<div class="relative overflow-x-auto rounded-card border border-border bg-surface">
					<table class="w-full min-w-[50rem] border-collapse text-body">
						<thead>
							<tr class="eyebrow border-b border-border text-muted">
								<th class="px-4 py-3 text-left font-semibold">Language</th>
								<th class="px-4 py-3 text-right font-semibold">Books</th>
								<th class="px-4 py-3 text-right font-semibold">Chapters</th>
								<th class="px-4 py-3 text-right font-semibold">Sermons</th>
								<th class="px-4 py-3 text-right font-semibold">Plans</th>
								<th class="px-4 py-3 text-right font-semibold">Bios</th>
								<th class="px-4 py-3 text-right font-semibold">Articles</th>
								<th class="px-4 py-3 text-right font-semibold">Words</th>
								<th class="px-4 py-3 text-left font-semibold">Source</th>
							</tr>
						</thead>
						<tbody>
							{#each s.languages as l (l.code)}
								<!-- Whole-row click is a mouse convenience; the language name is a
								     real anchor, so keyboard / AT users have the same destination
								     and clicks on the name still navigate normally. -->
								<!-- svelte-ignore a11y_click_events_have_key_events a11y_no_static_element_interactions -->
								<tr
									class="cursor-pointer border-b border-border last:border-0 hover:bg-surface-2"
									onclick={(e) => {
										if (!(e.target as HTMLElement).closest('a')) goto(`/languages/${l.code}`);
									}}
								>
									<td class="px-4 py-3">
										<a href="/languages/{l.code}" class="font-semibold text-accent hover:underline">{l.name}</a>
										<span class="text-small text-muted">· {l.code}</span>
									</td>
									<td class="px-4 py-3 text-right tabular-nums">
										{fmt(l.books)}
										{#if l.published_books !== l.books}
											<span class="text-small text-muted">({fmt(l.published_books)} pub)</span>
										{/if}{@render plus(l.code, 'book')}
									</td>
									<td class="px-4 py-3 text-right tabular-nums">{fmt(l.chapters)}</td>
									<td class="px-4 py-3 text-right tabular-nums">{fmt(l.sermons)}{@render plus(l.code, 'sermon')}</td>
									<td class="px-4 py-3 text-right tabular-nums">{fmt(l.plans)}{@render plus(l.code, 'plan')}</td>
									<td class="px-4 py-3 text-right tabular-nums">{fmt(l.bios)}{@render plus(l.code, 'bio')}</td>
									<td class="px-4 py-3 text-right tabular-nums">{fmt(l.articles)}{@render plus(l.code, 'article')}</td>
									<td class="px-4 py-3 text-right tabular-nums">{fmt(l.words)}</td>
									<td class="px-4 py-3 text-small text-muted">
										{#if l.source_types.public_domain}<span title="Public domain">PD {l.source_types.public_domain}</span>{/if}
										{#if l.source_types.ai_translation}<span class="ml-2" title="AI translation">AI {l.source_types.ai_translation}</span>{/if}
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
				<!-- Legend for the Source column badges — a persistent key beside the
				     per-cell hover titles, matching the coverage matrix. -->
				<p class="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-micro text-muted">
					<span><span class="text-text">PD</span> public domain</span>
					<span><span class="text-text">AI</span> AI translation</span>
					<span><span class="text-warning">+N</span> queued to translate</span>
				</p>
				<!-- Starting a language begins here: the row is what the translate_*
				     commands read, so it has to exist before any work can be queued.
				     It takes language_admin:act (super and content admins), so a
				     language admin never sees this form (the endpoint is gated too). -->
				{#if auth.can('language_admin', 'act')}
					<AddLanguageForm oncreated={dashboard.load} />
				{/if}
			</section>

			<div class="max-w-xl">
				<!-- Books by source type -->
				<section class="rounded-card border border-border bg-surface p-5">
					<h3 class="text-h3 mb-3">Books by source</h3>
					<ul class="space-y-2 text-body">
						{#each Object.entries(SOURCE_LABELS) as [key, label] (key)}
							<li class="flex items-center justify-between">
								<span class="text-muted">{label}</span>
								<span class="font-semibold tabular-nums text-text"
									>{fmt(s.source_types[key as SourceType])}</span
								>
							</li>
						{/each}
						<li class="flex items-center justify-between border-t border-border pt-2">
							<span class="text-muted">Author bio translations</span>
							<span class="font-semibold tabular-nums text-text">
								{fmt(s.author_translations.total)}
							</span>
						</li>
					</ul>
				</section>
			</div>
		{/snippet}
	</AdminGate>
</div>
