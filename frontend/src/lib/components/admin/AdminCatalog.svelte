<!--
	One admin inventory list — books, sermons, authors, plans, topics, articles,
	quotes or series — over `GET /api/admin/catalog/<kind>/`. Each route under
	/content/<kind> is this component with its kind; the columns, labels and links
	are `#lib/adminCatalog`'s.

	The filters live in the URL (`?q=&language=&status=&source=&sort=&dir=&view=&page=`), so
	a filtered list is a link: bookmark it, send it, come back to it with Back.
-->
<script lang="ts">
	import { untrack } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { adminResource } from '#lib/adminResource.svelte.ts';
	import AdminGate from '#lib/components/AdminGate.svelte';
	import {
		CATALOG,
		SOURCE_LABELS,
		countLabel,
		headerSort,
		queryFromUrl,
		urlSearch,
		type CatalogKind,
		type CatalogQuery,
		type CatalogRow
	} from '#lib/adminCatalog.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { adminEditionHref, getAdminCatalog, setBulkPublished } from '#lib/library-admin.ts';
	import { hrefInLocale } from '#lib/editionHref.ts';
	import { nameOfLanguage } from '#lib/languageNames.ts';

	let { kind }: { kind: CatalogKind } = $props();

	const cfg = $derived(CATALOG[kind]);
	const query = $derived(queryFromUrl(page.url.searchParams));

	const res = adminResource(
		() => getAdminCatalog(kind, query),
		'Something went wrong loading this list.',
		() => `${kind}${page.url.search}`
	);

	// The search box is debounced into the URL, so typing doesn't fire a request
	// (or a history entry) per keystroke. It follows the URL when that changes
	// some other way (Back, a link), but not while the person is mid-typing —
	// nor when the URL only says what the box already does, trimmed: copying it
	// back would eat the space someone just typed ("grace " → "grace").
	let search = $state('');
	let typing = false;
	$effect(() => {
		const q = query.q ?? '';
		if (!typing && q !== untrack(() => search.trim())) search = q;
	});
	let timer: ReturnType<typeof setTimeout> | undefined;
	// A search still pending when the list unmounts (a row clicked, another list
	// opened) must not fire: it would navigate back to this list.
	$effect(() => () => clearTimeout(timer));
	function onSearch(v: string) {
		search = v;
		typing = true;
		clearTimeout(timer);
		timer = setTimeout(() => {
			typing = false;
			// Replace, not push: a history entry per pause in typing makes Back useless.
			setQuery({ q: v.trim() }, true);
		}, 300);
	}

	/** Change some filters; any change but paging goes back to page 1. */
	function setQuery(patch: CatalogQuery, replace = false) {
		const next = { ...query, ...patch };
		if (!('page' in patch)) next.page = 1;
		// The keyboard stays where it is; a new page of rows starts at the top.
		void goto(`${page.url.pathname}${urlSearch(next)}`, { replace, reset: false }).then(() => {
			if ('page' in patch) window.scrollTo(0, 0);
		});
	}

	const filtered = $derived(!!(query.q || query.language || query.status || query.source));

	const nf = new Intl.NumberFormat('en');
	const fmt = (n: unknown, suffix = '') =>
		typeof n === 'number' ? `${nf.format(n)}${suffix}` : '—';
	const langName = (code: string) => nameOfLanguage(code, 'en') ?? code;
	const dayFmt = (iso: string | null | undefined) =>
		iso
			? new Date(iso).toLocaleDateString('en', { year: 'numeric', month: 'short', day: 'numeric' })
			: '—';
	// A row with a language opens in that language's pages; a language-agnostic
	// kind (authors, topics, series) on the English ones.
	const siteHref = (r: CatalogRow) => hrefInLocale(cfg.siteHref(r), r.language || 'en');
	// ---- bulk publish (books and sermons) ----
	// Shown to anyone with a publish grant in some language; the server checks
	// each edition against the grant's languages and skips the rest with a reason.
	// By edition only: a work's row stands for every language it is in.
	const canBulk = $derived(!!cfg.bulkPublish && auth.can('publish', 'act'));
	const byWork = $derived(!!cfg.groups && query.view !== 'editions');
	const bulkKind = $derived(canBulk && !byWork ? cfg.bulkPublish : null);
	const rowKey = (r: CatalogRow) => `${r.slug}:${r.language ?? ''}`;
	// Tied to the URL it was made on: a new filter, sort or page is a new list,
	// so the selection simply stops applying (no effect clearing it).
	let selection = $state<{ url: string; rows: Record<string, CatalogRow> }>({ url: '', rows: {} });
	const selected = $derived(selection.url === page.url.search ? selection.rows : {});
	const selectedRows = $derived(Object.values(selected));
	function toggleRow(r: CatalogRow, on: boolean) {
		const rows = { ...selected };
		if (on) rows[rowKey(r)] = r;
		else delete rows[rowKey(r)];
		selection = { url: page.url.search, rows };
	}
	function toggleAll(rows: CatalogRow[], on: boolean) {
		selection = {
			url: page.url.search,
			rows: on ? Object.fromEntries(rows.map((r) => [rowKey(r), r])) : {}
		};
	}
	let confirming = $state<boolean | null>(null); // the `published` value awaiting confirm
	let bulkBusy = $state(false);
	let bulkMessage = $state('');
	async function runBulk(published: boolean) {
		if (!bulkKind) return;
		bulkBusy = true;
		bulkMessage = '';
		try {
			const out = await setBulkPublished(
				bulkKind,
				selectedRows.map((r) => ({ slug: r.slug, language: r.language ?? '' })),
				published
			);
			const verb = published ? 'Published' : 'Unpublished';
			const parts = [`${verb} ${out.changed.length}`];
			if (out.unchanged.length) parts.push(`${out.unchanged.length} already were`);
			if (out.skipped.length)
				parts.push(
					`${out.skipped.length} skipped — ` +
						out.skipped.map((i) => `${i.slug} (${i.language}): ${i.reason}`).join('; ')
				);
			bulkMessage = parts.join(' · ') + '.';
			selection = { url: '', rows: {} };
			void res.load();
		} catch (e) {
			bulkMessage = e instanceof Error ? e.message : 'Could not change them.';
		} finally {
			bulkBusy = false;
			confirming = null;
		}
	}

	// A work's languages: the most read few, the rest on request. Keyed by URL like
	// the selection, so a new list opens closed.
	const SHOWN_EDITIONS = 4;
	let open = $state<{ url: string; slugs: Record<string, boolean> }>({ url: '', slugs: {} });
	const isOpen = (slug: string) => open.url === page.url.search && !!open.slugs[slug];
	function toggleOpen(slug: string) {
		const slugs = open.url === page.url.search ? open.slugs : {};
		open = { url: page.url.search, slugs: { ...slugs, [slug]: !slugs[slug] } };
	}

	const pill = (on: boolean) =>
		`rounded-full px-3 py-1 text-small ${on ? 'bg-accent-soft text-text' : 'text-muted hover:text-text'}`;
</script>

<svelte:head>
	<title>Admin · {cfg.label} — Ochorus</title><meta name="robots" content="noindex" />
</svelte:head>

<div class="mx-auto max-w-admin px-5 py-10 lg:px-8">
	<header class="mb-6">
		<p class="eyebrow mb-2 text-accent">Admin · Library</p>
		<h1 class="text-display">{cfg.label}</h1>
		<p class="mt-2 text-body text-muted">{cfg.blurb}</p>
	</header>

	<AdminGate resource={res} errorTitle="Couldn't load {kind}" keepDataOnError>
		{#snippet children(d)}
			<section class="rounded-card border border-border bg-surface p-5">
				<div class="mb-4 flex flex-wrap items-center justify-between gap-3">
					<h2 class="text-h3" aria-live="polite">
						{countLabel(d.total, cfg.noun)}{#if d.editions}{' '}<span class="text-muted">
								· {countLabel(d.editions, 'edition')}
							</span>{/if}{#if filtered}{' '}<span class="text-muted"> match </span>{/if}
						{#if res.loading}<span class="btn-spinner ms-2 align-middle" aria-label="Updating"
							></span>{/if}
					</h2>
					<div class="flex flex-wrap items-center gap-2">
						<input
							type="search"
							placeholder="Search {cfg.label.toLowerCase()}…"
							aria-label="Search {cfg.label.toLowerCase()}"
							class="w-64 rounded-card border border-border bg-surface-2 px-3 py-1.5 text-body text-text"
							value={search}
							oninput={(e) => onSearch(e.currentTarget.value)}
						/>
						{#if d.facets.languages.length > 1}
							<select
								aria-label="Language"
								class="rounded-card border border-border bg-surface-2 px-3 py-1.5 text-body text-text"
								value={query.language ?? ''}
								onchange={(e) => setQuery({ language: e.currentTarget.value })}
							>
								<option value="">All languages</option>
								{#each d.facets.languages as l (l.code)}
									<option value={l.code}>{langName(l.code)} ({fmt(l.count)})</option>
								{/each}
								{#if query.language && !d.facets.languages.some((l) => l.code === query.language)}
									<option value={query.language}>{langName(query.language)} (0)</option>
								{/if}
							</select>
						{/if}
						{#if d.facets.sources.length}
							<select
								aria-label="Source"
								class="rounded-card border border-border bg-surface-2 px-3 py-1.5 text-body text-text"
								value={query.source ?? ''}
								onchange={(e) => setQuery({ source: e.currentTarget.value })}
							>
								<option value="">Any source</option>
								{#each d.facets.sources as s (s)}
									<option value={s}>{SOURCE_LABELS[s] ?? s}</option>
								{/each}
							</select>
						{/if}
					</div>
				</div>

				<div class="mb-3 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
					{#if Object.keys(cfg.statusLabels).length}
						<div class="flex flex-wrap gap-1" role="group" aria-label="Status">
							<button
								type="button"
								class={pill(!query.status)}
								aria-pressed={!query.status}
								onclick={() => setQuery({ status: '' })}
							>
								All
							</button>
							{#each Object.entries(cfg.statusLabels) as [key, label] (key)}
								<button
									type="button"
									class={pill(query.status === key)}
									aria-pressed={query.status === key}
									onclick={() => setQuery({ status: key })}
								>
									{label}
									<span class="tabular-nums text-muted">{fmt(d.facets.statuses[key] ?? 0)}</span>
								</button>
							{/each}
						</div>
					{:else}
						<span></span>
					{/if}
					<div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-small">
						{#if cfg.groups}
							<div class="flex gap-1" role="group" aria-label="Rows">
								<button
									type="button"
									class={pill(byWork)}
									aria-pressed={byWork}
									onclick={() => setQuery({ view: '', sort: '', dir: '' })}
								>
									One row per {cfg.noun}
								</button>
								<button
									type="button"
									class={pill(!byWork)}
									aria-pressed={!byWork}
									onclick={() => setQuery({ view: 'editions', sort: '', dir: '' })}
								>
									Every edition
								</button>
							</div>
						{/if}
						<!-- Every sort, including those no column heading runs. -->
						<label class="flex items-center gap-2 text-muted">
							Sort
							<select
								class="rounded-card border border-border bg-surface-2 px-2 py-1 text-text"
								value={d.sort}
								onchange={(e) => setQuery({ sort: e.currentTarget.value, dir: '' })}
							>
								{#each d.sorts as key (key)}
									<option value={key}>{cfg.sortLabels[key] ?? key}</option>
								{/each}
							</select>
						</label>
					</div>
				</div>
				{#if canBulk && byWork}
					<p class="mb-3 text-small text-muted">
						To publish or unpublish several at once, switch to Every edition.
					</p>
				{/if}

				{#if res.error}<p class="mb-3 text-body text-warning">{res.error}</p>{/if}

				{#if bulkKind && (selectedRows.length || bulkMessage)}
					<div
						class="mb-3 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-sm bg-surface-2 px-3 py-2 text-small"
						aria-live="polite"
					>
						{#if selectedRows.length}
							<span class="font-semibold text-text">
								{countLabel(selectedRows.length, cfg.noun)} selected
							</span>
							{#if confirming === null}
								<button
									type="button"
									class="btn btn-sm btn-ghost"
									onclick={() => (confirming = true)}
								>
									Publish
								</button>
								<button
									type="button"
									class="btn btn-sm btn-ghost"
									onclick={() => (confirming = false)}
								>
									Unpublish
								</button>
								<button
									type="button"
									class="text-muted hover:text-text"
									onclick={() => toggleAll([], false)}
								>
									Clear
								</button>
							{:else}
								<span class="text-text">
									{confirming ? 'Publish' : 'Unpublish'}
									{countLabel(selectedRows.length, cfg.noun)}?
									{#if !confirming}They disappear from the site at once.{/if}
								</span>
								<button
									type="button"
									class="btn btn-sm btn-primary"
									disabled={bulkBusy}
									aria-busy={bulkBusy ? 'true' : undefined}
									onclick={() => runBulk(confirming!)}
								>
									{#if bulkBusy}<span class="btn-spinner" aria-hidden="true"></span>{/if}Confirm
								</button>
								<button
									type="button"
									class="text-muted hover:text-text"
									onclick={() => (confirming = null)}
								>
									Cancel
								</button>
							{/if}
						{/if}
						{#if bulkMessage}<span class="text-muted">{bulkMessage}</span>{/if}
					</div>
				{/if}

				{#snippet th(label: string, sort: string | undefined, cls: string, title?: string)}
					{@const on = !!sort && d.sort === sort}
					<th
						class="py-2 font-semibold {cls}"
						{title}
						aria-sort={on ? (d.dir === 'asc' ? 'ascending' : 'descending') : undefined}
					>
						{#if sort && d.sorts.includes(sort)}
							<button
								type="button"
								class="whitespace-nowrap font-semibold uppercase hover:text-text {on
									? 'text-text'
									: ''}"
								onclick={() => setQuery(headerSort(sort, d))}
							>
								{label}<span aria-hidden="true" class="ms-1 {on ? '' : 'opacity-40'}">
									{on ? (d.dir === 'asc' ? '↑' : '↓') : '↕'}
								</span>
							</button>
						{:else}{label}{/if}
					</th>
				{/snippet}

				{#if d.results.length}
					<!-- relative: an sr-only label is positioned, and would otherwise escape
					     this box and let the whole page scroll sideways on a phone. -->
					<div class="relative overflow-x-auto">
						<table class="w-full text-start text-small">
							<thead class="text-micro uppercase text-muted">
								<tr class="border-b border-border">
									{#if bulkKind}
										<th class="w-8 py-2">
											<input
												type="checkbox"
												aria-label="Select every {cfg.noun} on this page"
												checked={selectedRows.length > 0 &&
													selectedRows.length === d.results.length}
												onchange={(e) => toggleAll(d.results, e.currentTarget.checked)}
											/>
										</th>
									{/if}
									<!-- min-w: on a phone the table scrolls in its box rather than
									     squeezing titles to a word a line. -->
									{@render th(cfg.titleLabel, 'title', 'min-w-[11rem] pe-3 text-start')}
									{#if d.facets.languages.length}
										{@render th(
											byWork ? 'Languages' : 'Lang',
											byWork ? 'editions' : undefined,
											`pe-3 text-start ${byWork ? 'hidden sm:table-cell' : ''}`
										)}
									{/if}
									{#if d.facets.sources.length && !byWork}
										{@render th('Source', undefined, 'hidden pe-3 text-start md:table-cell')}
									{/if}
									{#each cfg.columns as c (c.field)}
										{@render th(c.label, c.sort, 'whitespace-nowrap ps-3 text-end', c.title)}
									{/each}
									{@render th(
										d.sort === 'updated' ? 'Changed' : 'Added',
										d.sort === 'updated' ? 'updated' : 'newest',
										'hidden whitespace-nowrap ps-3 text-end sm:table-cell'
									)}
									<th class="py-2"><span class="sr-only">Links</span></th>
								</tr>
							</thead>
							<tbody class="divide-y divide-border">
								{#each d.results as r (`${r.slug}:${r.language ?? ''}`)}
									{@const hidden = r.editions?.filter((e) => !e.is_published).length ?? 0}
									<tr class="align-top hover:bg-surface-2">
										{#if bulkKind}
											<td class="py-2">
												<input
													type="checkbox"
													aria-label="Select {r.title} ({r.language})"
													checked={rowKey(r) in selected}
													onchange={(e) => toggleRow(r, e.currentTarget.checked)}
												/>
											</td>
										{/if}
										<td class="py-2 pe-3">
											{#if cfg.adminHref}
												<a
													href={cfg.adminHref(r)}
													class="font-semibold text-text hover:text-accent hover:underline"
												>
													{r.title}
												</a>
											{:else}
												<span class="font-semibold text-text">{r.title}</span>
											{/if}
											{#if r.is_published === false && !byWork}<span
													class="ms-1 text-micro font-semibold uppercase text-warning"
												>
													unpublished
												</span>{/if}
											{#if hidden}<span
													class="ms-1 text-micro font-semibold uppercase text-warning"
												>
													{hidden === r.editions?.length ? '' : `${fmt(hidden)} `}unpublished
												</span>{/if}
											{#if r.reviewed === false}<span
													class="ms-1 text-micro font-semibold uppercase text-warning"
												>
													not reviewed
												</span>{/if}
											{#if cfg.meta(r)}<div class="text-micro text-muted">{cfg.meta(r)}</div>{/if}
											<!-- A phone gives the room to the numbers: the count stands in
											     for the Languages column. -->
											{#if r.editions}<div class="text-micro text-muted sm:hidden">
													{countLabel(r.editions.length, 'language')}
												</div>{/if}
										</td>
										{#if byWork && r.editions}
											{@const all = isOpen(r.slug)}
											{@const shown = all ? r.editions : r.editions.slice(0, SHOWN_EDITIONS)}
											<td class="hidden min-w-[9rem] max-w-[24rem] py-2 pe-3 sm:table-cell">
												<div class="flex flex-wrap items-center gap-1">
													{#each shown as e (e.language)}
														<a
															href={adminEditionHref(r.slug, e.language)}
															class="rounded-sm border px-1.5 py-0.5 text-micro hover:border-accent hover:no-underline {e.is_published
																? 'border-border text-text'
																: 'border-dashed border-warning text-warning'}"
															title="{langName(e.language)}: {countLabel(
																e.readers,
																'reader'
															)}{e.is_published ? '' : ', not published'}"
														>
															{e.language}{#if all}<span class="ms-1 tabular-nums text-muted">
																	{fmt(e.readers)}
																</span>{/if}
														</a>
													{/each}
													{#if r.editions.length > SHOWN_EDITIONS}
														<button
															type="button"
															class="px-1 text-micro font-semibold text-accent hover:underline"
															aria-expanded={all}
															aria-label="{all ? 'Fewer' : 'All'} languages of {r.title}"
															onclick={() => toggleOpen(r.slug)}
														>
															{all ? 'less' : `+${r.editions.length - SHOWN_EDITIONS}`}
														</button>
													{/if}
												</div>
											</td>
										{:else if d.facets.languages.length}<td
												class="py-2 pe-3 text-muted"
												title={r.language ? langName(r.language) : ''}
											>
												{r.language || '—'}
											</td>{/if}
										{#if d.facets.sources.length && !byWork}<td
												class="hidden py-2 pe-3 text-muted md:table-cell"
											>
												{r.source_type ? SOURCE_LABELS[r.source_type] : '—'}
											</td>{/if}
										{#each cfg.columns as c (c.field)}<td
												class="py-2 ps-3 text-end tabular-nums text-text"
											>
												{fmt(r[c.field], c.suffix)}
											</td>{/each}
										<td
											class="whitespace-nowrap hidden py-2 ps-3 text-end tabular-nums text-muted sm:table-cell"
										>
											{dayFmt(d.sort === 'updated' ? r.updated_at : r.created_at)}
										</td>
										<td class="whitespace-nowrap py-2 ps-3 text-end">
											<a
												href={siteHref(r)}
												class="text-muted hover:text-accent"
												target="_blank"
												rel="noopener"
												aria-label="View {r.title} on the site"
											>
												site ↗
											</a>
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
					{#if d.pages > 1}
						<div class="mt-4 flex items-center justify-between gap-3 text-small text-muted">
							<span>Page {fmt(d.page)} of {fmt(d.pages)}</span>
							<div class="flex gap-2">
								<button
									type="button"
									class="btn btn-ghost"
									disabled={d.page <= 1 || res.loading}
									onclick={() => setQuery({ page: d.page - 1 })}
								>
									Prev
								</button>
								<button
									type="button"
									class="btn btn-ghost"
									disabled={d.page >= d.pages || res.loading}
									onclick={() => setQuery({ page: d.page + 1 })}
								>
									Next
								</button>
							</div>
						</div>
					{/if}
				{:else}
					<p class="text-body text-muted">
						No {cfg.label.toLowerCase()} match{#if query.q}
							“{query.q}”{/if}.
						{#if filtered}<button
								type="button"
								class="text-accent hover:underline"
								onclick={() => setQuery({ q: '', language: '', status: '', source: '' })}
							>
								Clear filters
							</button>{/if}
					</p>
				{/if}
			</section>
		{/snippet}
	</AdminGate>
</div>
