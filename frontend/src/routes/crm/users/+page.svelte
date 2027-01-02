<script lang="ts">
	import { apiFetchRaw } from '#lib/api.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { adminResource } from '#lib/adminResource.svelte.ts';
	import AdminGate from '#lib/components/AdminGate.svelte';
	import FunnelBars from '#lib/components/FunnelBars.svelte';
	import TrendChip from '#lib/components/TrendChip.svelte';
	import ColumnChart from '#lib/components/ColumnChart.svelte';
	import SectionBar from '#lib/components/SectionBar.svelte';
	import { relativeTime } from '#lib/relativeTime.ts';
	import {
		adminUserDirectoryCsvUrl,
		formatDuration,
		getAdminUserDirectory,
		getAdminUsers,
		maskEmail,
		periodTrend,
		type AdminUserFilters,
		type AdminUserRow,
		type AdminUsers,
		type AdminUserSort,
		type AdminUserStatus,
		type Trend
	} from '#lib/library-admin.ts';

	// The team's own accounts (super admins and grantees) are left out of every
	// count unless this is on, so test sign-ups don't read as readers. One switch
	// for the whole page: the tiles and the directory count the same set.
	let includeTeam = $state(false);
	let loadedAt = $state<number | null>(null);
	const users = adminResource(
		() => getAdminUsers({ team: includeTeam }),
		'Something went wrong loading users.',
		() => includeTeam,
		() => (loadedAt = Date.now())
	);
	const data = $derived(users.data);
	// "Updated 2 min ago" beside Refresh, kept current by a slow tick.
	let nowTick = $state(Date.now());
	$effect(() => {
		const t = setInterval(() => (nowTick = Date.now()), 30_000);
		return () => clearInterval(t);
	});
	const updated = $derived(
		loadedAt ? (nowTick - loadedAt < 60_000 ? 'just now' : relativeTime(loadedAt, 'en', 'just now')) : ''
	);

	// The searchable directory: every account, not just the recent 25. A second
	// resource with a key over (query, page, sort), so it re-fetches when any of
	// them change; the search box is debounced into `query` so it doesn't fire
	// per keystroke.
	let search = $state('');
	let query = $state('');
	let dirPage = $state(1);
	let dirSort = $state<AdminUserSort>('recent');
	// The directory's filters. A tile sets `status`; the selects set the rest.
	let filters = $state<Omit<AdminUserFilters, 'team'>>({});
	function setFilter<K extends keyof typeof filters>(k: K, v: (typeof filters)[K] | '') {
		filters = { ...filters, [k]: v || undefined };
		dirPage = 1;
	}
	const filtering = $derived(Object.values(filters).some(Boolean));
	// On a phone the five selects fold behind a "Filters" button (always shown
	// while one is set); wider screens always show them.
	let showFilters = $state(false);
	const filterCount = $derived(Object.values(filters).filter(Boolean).length);
	const clearFilters = () => {
		filters = {};
		dirPage = 1;
	};
	let dirEl = $state<HTMLElement>();
	/** A tile's tap: the directory, narrowed to the accounts the tile counted. */
	function openSegment(status: AdminUserStatus | undefined) {
		filters = { status };
		dirPage = 1;
		clearTimeout(searchTimer); // a search still in its debounce would come back
		search = query = '';
		dirEl?.scrollIntoView({ behavior: 'smooth' });
	}
	const STATUS_LABELS: Record<AdminUserStatus, string> = {
		dormant: 'Dormant',
		activated: 'Activated',
		returning: 'Came back another day',
		finished: 'Finished something',
		active_7d: 'Signed in · 7 days',
		new_7d: 'New · 7 days',
		new_30d: 'New · 30 days'
	};
	let searchTimer: ReturnType<typeof setTimeout> | undefined;
	function onSearch(v: string) {
		search = v;
		clearTimeout(searchTimer);
		searchTimer = setTimeout(() => {
			query = search.trim();
			dirPage = 1;
		}, 300);
	}
	function setSort(s: AdminUserSort) {
		dirSort = s;
		dirPage = 1;
	}
	const dirParams = $derived({ q: query, sort: dirSort, team: includeTeam, ...filters });
	const directory = adminResource(
		() => getAdminUserDirectory({ ...dirParams, page: dirPage }),
		'Something went wrong loading the directory.',
		() => JSON.stringify([dirParams, dirPage])
	);
	const dir = $derived(directory.data);

	const SORTS: { key: AdminUserSort; label: string }[] = [
		{ key: 'recent', label: 'Newest' },
		{ key: 'seen', label: 'Last seen' },
		{ key: 'active', label: 'Most active' },
		{ key: 'name', label: 'Name' }
	];

	// Download the directory (the current search + sort, all matching rows) as
	// CSV. apiFetchRaw carries the auth header a plain <a download> can't; the
	// blob→object-URL→click dance mirrors the dashboard's inventory export.
	let exporting = $state(false);
	async function exportCsv() {
		exporting = true;
		try {
			const res = await apiFetchRaw(adminUserDirectoryCsvUrl(dirParams));
			const url = URL.createObjectURL(await res.blob());
			const a = document.createElement('a');
			a.href = url;
			a.download = `ochorus-users-${new Date().toISOString().slice(0, 10)}.csv`;
			a.click();
			URL.revokeObjectURL(url);
		} catch {
			/* denied or offline — the page already surfaces auth errors */
		} finally {
			exporting = false;
		}
	}

	const nf = new Intl.NumberFormat('en');
	const fmt = (n: number | null | undefined) => nf.format(n ?? 0);
	const weekLabel = (iso: string) =>
		new Date(iso + 'T00:00:00').toLocaleDateString('en', { month: 'short', day: 'numeric' });
	const pct = (n: number, total: number) => (total ? Math.round((n / total) * 100) : 0);
	const dayFmt = (iso: string | null) =>
		iso ? new Date(iso).toLocaleDateString('en', { year: 'numeric', month: 'short', day: 'numeric' }) : '—';

	// "3 days ago" for the recent list, where recency is the point; the full date
	// stays in the title.
	const ago = (iso: string | null) => (iso ? relativeTime(Date.parse(iso), 'en', 'just now') : '—');

	// The weekly series is zero-filled back a fixed number of weeks, so before
	// the first account existed it's a run of empty bars squeezing the real ones.
	// Only when every account is inside the series are its leading zeros known to
	// be pre-launch; otherwise they're real quiet weeks and stay.
	const signupWeeks = $derived.by(() => {
		const weeks = data?.weekly_signups ?? [];
		const inSeries = weeks.reduce((n, w) => n + w.count, 0);
		const first = weeks.findIndex((w) => w.count > 0);
		return first > 0 && inSeries === data?.total ? weeks.slice(first) : weeks;
	});

	// The chart's two views: new accounts per week, or the running total at
	// each week's end (the accounts before the series, plus each week's).
	let growthView = $state<'weekly' | 'total'>('weekly');
	const growthColumns = $derived.by(() => {
		const weeks = signupWeeks;
		let running = (data?.total ?? 0) - weeks.reduce((n, w) => n + w.count, 0);
		return weeks.map((w) => {
			running += w.count;
			const value = growthView === 'weekly' ? w.count : running;
			return {
				key: w.week,
				label: weekLabel(w.week),
				value,
				title:
					growthView === 'weekly'
						? `Week of ${weekLabel(w.week)} · ${fmt(w.count)} sign-up${w.count === 1 ? '' : 's'}`
						: `End of the week of ${weekLabel(w.week)} · ${fmt(running)} accounts`
			};
		});
	});

	// Sign-up to habit; the first two steps are the Registered and Activated
	// tiles above it (the server derives both from the same counts).
	const activationLabels: Record<AdminUsers['activation'][number]['step'], string> = {
		signed_up: 'Registered',
		started: 'Activated',
		returned: 'Came back another day',
		finished: 'Finished something'
	};
	const activationSteps = $derived(
		(data?.activation ?? []).map((a) => ({ label: activationLabels[a.step] ?? a.step, count: a.count }))
	);

	// Each tile opens the directory narrowed to the accounts it counts
	// (`status`; undefined = everyone). The sub line carries the raw baseline
	// beside a trend, because "+222%" on small numbers says little alone.
	type Card = { label: string; value: number; sub: string; trend: Trend; status?: AdminUserStatus };
	const cards = $derived<Card[]>(
		data
			? [
					{ label: 'Registered', value: data.total, sub: 'all accounts', trend: null },
					{ label: 'Activated', value: data.with_activity, sub: `${pct(data.with_activity, data.total)}% have read`, trend: null, status: 'activated' },
					{ label: 'Dormant', value: data.dormant, sub: 'no reading yet', trend: null, status: 'dormant' },
					{ label: 'Signed in · 7d', value: data.active_7d ?? 0, sub: `${fmt(data.active_30d)} in 30 days`, trend: null, status: 'active_7d' },
					{ label: 'New · 7d', value: data.signups_7d, sub: `vs ${fmt(data.signups_prev_7d)} prev 7 days`, trend: periodTrend(data.signups_7d, data.signups_prev_7d), status: 'new_7d' },
					{ label: 'New · 30d', value: data.signups_30d, sub: `vs ${fmt(data.signups_prev_30d)} prev 30 days`, trend: periodTrend(data.signups_30d, data.signups_prev_30d), status: 'new_30d' }
				]
			: []
	);

	// The section bar: one link per section, in page order.
	const sections = [
		{ id: 'funnel', label: 'Sign-up to habit' },
		{ id: 'growth', label: 'Growth' },
		{ id: 'recent', label: 'Recent' },
		{ id: 'where', label: 'Language & place' },
		{ id: 'directory', label: 'All users' }
	];

	// A country code → flag emoji (two regional-indicator letters); a globe for
	// the "unknown" bucket or anything that isn't a 2-letter code.
	const flag = (code: string) =>
		/^[A-Za-z]{2}$/.test(code)
			? String.fromCodePoint(...[...code.toUpperCase()].map((c) => 0x1f1e6 + c.charCodeAt(0) - 65))
			: '🌐';
	// Drop the "Continent/" prefix for a compact label; the city carries the info.
	const tzLabel = (tz: string) => (tz === 'Other' ? tz : tz.split('/').pop()!.replace(/_/g, ' '));

	const localeMax = $derived(Math.max(1, ...(data?.by_locale.map((l) => l.count) ?? [1])));
	const methodMax = $derived(Math.max(1, ...(data?.by_method.map((m) => m.count) ?? [1])));
	const countryMax = $derived(Math.max(1, ...(data?.by_country.map((c) => c.count) ?? [1])));
	const tzMax = $derived(Math.max(1, ...(data?.by_timezone.map((t) => t.count) ?? [1])));

	// Emails are PII: masked by default, revealed on demand (per row, or all at once).
	// Reveals are cleared on every (re)load so a stale row index can't expose a
	// different account. Server-side access logging is a follow-up (needs an endpoint).
	//
	// Revealing is super-admin-only: for a language admin the backend already sends
	// every address masked (see analytics.mask_email), so there is nothing to
	// reveal — the toggle and per-row buttons are hidden and the cell is static.
	const canReveal = $derived(auth.canRevealPii);
	let showAllEmails = $state(false);
	// Keyed by the account's uid, so the recent list and the directory share
	// one reveal per reader and a reload can't move a reveal to another row.
	let revealedRows = $state<Record<string, boolean>>({});
	const emailShown = (uid: string) => canReveal && (showAllEmails || revealedRows[uid] === true);
	const toggleRow = (uid: string) => (revealedRows = { ...revealedRows, [uid]: !revealedRows[uid] });
	const toggleAllEmails = () => {
		showAllEmails = !showAllEmails;
		if (!showAllEmails) revealedRows = {};
	};
	$effect(() => {
		// Re-mask whenever either list reloads (Refresh / first load / a filter).
		void data;
		void dir;
		showAllEmails = false;
		revealedRows = {};
	});
	const STATUS_DOT: Record<NonNullable<AdminUserRow['status']>, { cls: string; label: string }> = {
		dormant: { cls: 'bg-border', label: 'Dormant: no reading yet' },
		activated: { cls: 'bg-accent-soft', label: 'Activated: has read' },
		returning: { cls: 'bg-accent', label: 'Came back: read on 2+ days' }
	};
	const canEmail = $derived(auth.can('email'));
</script>

<svelte:head><title>Admin · Users — Ochorus</title><meta name="robots" content="noindex" /></svelte:head>

{#snippet emailCell(email: string | null | undefined, uid: string, cls: string)}
	{#if email && canReveal}
		<button
			type="button"
			class="block max-w-full truncate text-start {cls} hover:text-text focus-visible:text-text"
			title={emailShown(uid) ? 'Hide email' : 'Reveal email'}
			aria-label={emailShown(uid) ? 'Hide email' : 'Reveal email'}
			onclick={() => toggleRow(uid)}
		>{emailShown(uid) ? email : maskEmail(email)}</button>
	{:else if email}
		<!-- Language admin: the address is already masked by the server; static. -->
		<div class="truncate {cls}">{email}</div>
	{:else}
		<div class="truncate {cls}">—</div>
	{/if}
{/snippet}

<!-- The horizontal count bar shared by every breakdown list (method, language,
     country, timezone): a track with an accent fill scaled to the list's max. -->
{#snippet bar(value: number, max: number)}
	<div class="h-3 flex-1 overflow-hidden rounded-full bg-surface-2">
		<div class="h-full rounded-full bg-accent-soft" style="width: {(value / max) * 100}%"></div>
	</div>
{/snippet}

<!-- A directory row's status: a small dot, its meaning in the title. -->
{#snippet statusDot(status: AdminUserRow['status'])}
	{#if status}
		<span
			class="inline-block size-2 shrink-0 rounded-full {STATUS_DOT[status].cls}"
			title={STATUS_DOT[status].label}
			role="img"
			aria-label={STATUS_DOT[status].label}
		></span>
	{/if}
{/snippet}

<!-- A row's quick actions: open the profile, or write to the reader there. -->
{#snippet rowActions(u: AdminUserRow)}
	<a href="/crm/users/{u.uid}" class="text-small text-accent hover:underline">View</a>
	{#if canEmail && u.email}
		<a href="/crm/users/{u.uid}#email" class="text-small text-accent hover:underline">Email</a>
	{/if}
{/snippet}

<!-- A filter select: native, so a phone gets its own picker. -->
{#snippet filterSelect(
	label: string,
	key: 'status' | 'lang' | 'method' | 'source' | 'country',
	options: { value: string; label: string }[]
)}
	<label class="flex min-w-0 flex-col gap-1 text-micro text-muted">
		{label}
		<select
			class="rounded-card border border-border bg-surface-2 px-2 py-1.5 text-small text-text"
			value={filters[key] ?? ''}
			onchange={(e) => setFilter(key, e.currentTarget.value as never)}
		>
			<option value="">All</option>
			{#each options as o (o.value)}<option value={o.value}>{o.label}</option>{/each}
		</select>
	</label>
{/snippet}

<div class="mx-auto max-w-admin px-5 py-6 sm:py-10 lg:px-8">
	<!-- One line on a phone: the admin frame above already says where we are. -->
	<header class="mb-5 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 sm:mb-6 sm:items-end">
		<div class="min-w-0">
			<h1 class="text-h1 sm:text-display">Users</h1>
			<p class="mt-2 hidden text-body text-muted sm:block">Account growth, make-up, and who's signing up. Admin-only.</p>
		</div>
		{#if data}
			<div class="flex items-center gap-2 text-micro text-muted">
				{#if updated}<span>Updated {updated}</span>{/if}
				<button
					class="btn btn-ghost px-3 py-1.5"
					onclick={users.load}
					disabled={users.loading}
					aria-busy={users.loading ? 'true' : undefined}
					aria-label="Refresh"
					title="Refresh"
					>{#if users.loading}<span class="btn-spinner" aria-hidden="true"></span>{:else}<span aria-hidden="true">↻</span>{/if}<span
						class="hidden sm:inline">Refresh</span
					></button
				>
			</div>
		{/if}
	</header>

	<AdminGate resource={users} errorTitle="Couldn't load users">
		{#snippet children(d)}
			{#if d.total === 0}
				<div class="rounded-card border border-border bg-surface p-8 text-center">
					<p class="text-h3">No accounts yet</p>
					<p class="mt-1 text-body text-muted">Sign-ups will appear here once readers create accounts.</p>
					{#if d.team_accounts}
						<label class="mt-3 inline-flex items-center gap-1.5 text-small text-muted">
							<input type="checkbox" bind:checked={includeTeam} />
							Show the team's own {fmt(d.team_accounts)} account{d.team_accounts === 1 ? '' : 's'}
						</label>
					{/if}
				</div>
			{:else}
				<!-- Overview: each tile opens the directory filtered to its accounts. -->
				<section class="mb-3 grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
					{#each cards as c (c.label)}
						<button
							type="button"
							class="rounded-card border border-border bg-surface p-4 text-start transition-colors hover:border-accent focus-visible:border-accent"
							onclick={() => openSegment(c.status)}
							title="Show these accounts in All users"
						>
							<span class="flex flex-wrap items-baseline gap-x-2">
								<span class="stat-number">{fmt(c.value)}</span>
								<TrendChip trend={c.trend} />
							</span>
							<span class="mt-2 block text-small font-semibold text-text">{c.label}</span>
							<span class="block text-small text-muted">{c.sub}</span>
						</button>
					{/each}
				</section>

				<div class="mb-6 flex flex-wrap items-center justify-between gap-x-4 gap-y-2 text-micro text-muted">
					<p>
						Tap a tile to list its accounts. Activated = has started any book, sermon or article.
						Dormant = registered but hasn't started reading.
					</p>
					<label class="flex shrink-0 items-center gap-1.5">
						<input type="checkbox" bind:checked={includeTeam} />
						{#if includeTeam}Including the team's own accounts{:else}Team accounts left out{#if d.team_accounts}&nbsp;({fmt(d.team_accounts)}){/if}{/if}
					</label>
				</div>

				<SectionBar {sections} class="mb-6" />

				<!-- Sign-up to habit -->
				{#if activationSteps[0]?.count}
					<section id="funnel" class="anchor mb-8 rounded-card border border-border bg-surface p-5">
						<div class="mb-4 flex flex-wrap items-baseline justify-between gap-2">
							<h2 class="text-h3">From sign-up to habit</h2>
							<span class="text-small text-muted">Each step counts only accounts that reached the one before. Percentages are of registered users.</span>
						</div>
						<FunnelBars steps={activationSteps} />
						<p class="mt-3 text-micro text-muted">
							A day is a calendar day in the reader's own time zone, from the reading-streak log. Because the steps nest, a
							reader who finished something in a single day stops at Activated.
						</p>
					</section>
				{/if}

				<!-- Growth: new per week, or the running total -->
				<section id="growth" class="anchor mb-8 rounded-card border border-border bg-surface p-5">
					<div class="mb-4 flex flex-wrap items-baseline justify-between gap-2">
						<h2 class="text-h3">{growthView === 'weekly' ? 'New sign-ups per week' : 'Total accounts'}</h2>
						<div class="flex gap-1 text-small" role="group" aria-label="Chart">
							{#each [['weekly', 'Per week'], ['total', 'Total']] as const as [key, label] (key)}
								<button
									type="button"
									class="rounded-full px-2.5 py-0.5 {growthView === key ? 'bg-accent-soft font-semibold text-accent' : 'text-muted'}"
									aria-pressed={growthView === key}
									onclick={() => (growthView = key)}>{label}</button
								>
							{/each}
						</div>
					</div>
					<ColumnChart columns={growthColumns} />
				</section>

				<!-- Recent sign-ups + By sign-in method -->
				<div id="recent" class="anchor mb-8 grid grid-cols-1 gap-6 lg:grid-cols-3">
					<section class="rounded-card border border-border bg-surface p-5 lg:col-span-2">
						<div class="mb-3 flex items-center justify-between gap-3">
							<h2 class="text-h3">Recent sign-ups</h2>
							{#if d.recent.length && canReveal}
								<button
									type="button"
									class="text-small text-muted underline-offset-2 hover:text-text hover:underline"
									aria-pressed={showAllEmails}
									onclick={toggleAllEmails}>{showAllEmails ? 'Hide emails' : 'Reveal emails'}</button
								>
							{/if}
						</div>
						{#if d.recent.length}
							<!-- One row per account, one link per row: the name (or "Unnamed")
							     opens the profile, the email under it is the reveal toggle. -->
							<div class="relative overflow-x-auto">
								<table class="w-full text-start text-small">
									<thead class="text-micro uppercase text-muted">
										<tr class="border-b border-border">
											<th class="py-2 text-start font-semibold">Reader</th>
											<th class="py-2 text-start font-semibold">Sign-in</th>
											<th class="hidden py-2 text-start font-semibold sm:table-cell">Lang</th>
											<th class="py-2 text-end font-semibold">Joined</th>
											<th class="hidden py-2 text-end font-semibold sm:table-cell">Seen</th>
										</tr>
									</thead>
									<tbody class="divide-y divide-border">
										{#each d.recent as u (u.uid)}
											<tr class="hover:bg-surface-2">
												<td class="w-1/2 max-w-0 py-2 pe-3">
													<a
														href="/crm/users/{u.uid}"
														aria-label="View {u.display_name || u.email || 'this reader'}'s profile"
														class="block truncate font-semibold {u.display_name ? 'text-text' : 'text-muted'} hover:text-accent hover:underline"
														>{u.display_name || 'Unnamed'}</a
													>
													{@render emailCell(u.email, u.uid, 'text-micro text-muted')}
												</td>
												<td class="py-2 pe-3 text-muted">{u.providers.map((p) => p.label).join(', ') || '—'}</td>
												<td class="hidden py-2 pe-3 text-muted sm:table-cell">{u.locale || '—'}</td>
												<td class="whitespace-nowrap py-2 ps-3 text-end tabular-nums text-muted" title={dayFmt(u.joined_at)}>{ago(u.joined_at)}</td>
												<td class="hidden whitespace-nowrap py-2 ps-3 text-end tabular-nums text-text sm:table-cell" title={dayFmt(u.last_seen_at)}>{ago(u.last_seen_at)}</td>
											</tr>
										{/each}
									</tbody>
								</table>
							</div>
						{:else}
							<p class="text-body text-muted">No sign-ups yet.</p>
						{/if}
						<p class="mt-3 text-micro text-muted">
							Which prompts brought them in is on <a href="/crm/signups" class="text-accent hover:underline">Sign-ups</a>.
						</p>
					</section>

					<section class="rounded-card border border-border bg-surface p-5">
						<h2 class="text-h3 mb-3">By sign-in method</h2>
						{#if d.by_method.length}
							<ul class="space-y-2">
								{#each d.by_method as m (m.method)}
									<li class="flex items-center gap-3">
										<span class="w-20 shrink-0 truncate text-body {m.method === 'unknown' ? 'text-muted' : 'text-text'}"
											>{m.label}</span
										>
										{@render bar(m.count, methodMax)}
										<span class="w-8 shrink-0 text-right font-semibold tabular-nums text-text">{fmt(m.count)}</span>
									</li>
								{/each}
							</ul>
							<p class="mt-3 text-micro text-muted">
								Counts overlap — an account with more than one method is in each.
							</p>
						{:else}
							<p class="text-body text-muted">No sign-in methods recorded yet.</p>
						{/if}
					</section>
				</div>

				<!-- Language and place -->
				<div id="where" class="anchor grid grid-cols-1 gap-6 md:grid-cols-2">
					<section class="rounded-card border border-border bg-surface p-5">
						<h2 class="text-h3 mb-3">Preferred language</h2>
						<ul class="space-y-2">
							{#each d.by_locale as l (l.code)}
								<li class="flex items-center gap-3">
									<span class="w-28 shrink-0 truncate text-body text-text">{l.name} <span class="text-small text-muted">{l.code}</span></span>
									{@render bar(l.count, localeMax)}
									<span class="w-10 shrink-0 text-right text-small tabular-nums text-muted">{fmt(l.count)}</span>
								</li>
							{/each}
						</ul>
					</section>

					<!-- By country (approximate: from the browser timezone), with the
					     raw timezones folded underneath. -->
					<section class="rounded-card border border-border bg-surface p-5">
						<h2 class="text-h3 mb-1">By country</h2>
						<p class="mb-3 text-micro text-muted">
							Approximate — derived from each reader's browser timezone, not their IP.
						</p>
						{#if d.by_country.length}
							<ul class="space-y-2">
								{#each d.by_country as c (c.code)}
									<li class="flex items-center gap-3">
										<span class="w-32 shrink-0 truncate text-body {c.code === 'unknown' ? 'text-muted' : 'text-text'}">
											<span aria-hidden="true">{flag(c.code)}</span> {c.name}
										</span>
										{@render bar(c.count, countryMax)}
										<span class="w-10 shrink-0 text-right text-small tabular-nums text-muted">{fmt(c.count)}</span>
									</li>
								{/each}
							</ul>
						{:else}
							<p class="text-body text-muted">No location signal yet.</p>
						{/if}
						{#if d.by_timezone.length}
							<details class="mt-4">
								<summary class="cursor-pointer text-small text-muted hover:text-text">By timezone</summary>
								<ul class="mt-3 space-y-2">
									{#each d.by_timezone as t (t.timezone)}
										<li class="flex items-center gap-3">
											<span class="w-32 shrink-0 truncate text-body text-text" title={t.timezone}>{tzLabel(t.timezone)}</span>
											{@render bar(t.count, tzMax)}
											<span class="w-10 shrink-0 text-right text-small tabular-nums text-muted">{fmt(t.count)}</span>
										</li>
									{/each}
								</ul>
							</details>
						{/if}
					</section>
				</div>

				<!-- All users: searchable, filterable directory (every account) -->
				<section id="directory" bind:this={dirEl} class="anchor mt-8 rounded-card border border-border bg-surface p-4 sm:p-5">
					<div class="mb-4 flex flex-wrap items-center justify-between gap-3">
						<h2 class="text-h3">All users{#if dir} <span class="text-muted">· {fmt(dir.total)}</span>{/if}</h2>
						<div class="flex w-full items-center gap-2 sm:w-auto">
							<input
								type="search"
								placeholder="Search name or email…"
								aria-label="Search users"
								class="min-w-0 flex-1 rounded-card border border-border bg-surface-2 px-3 py-1.5 text-body text-text sm:w-56 sm:flex-none"
								value={search}
								oninput={(e) => onSearch(e.currentTarget.value)}
							/>
							<button
								type="button"
								class="btn btn-ghost whitespace-nowrap"
								disabled={exporting || !dir?.total}
								onclick={exportCsv} aria-busy={exporting ? 'true' : undefined}>{#if exporting}<span class="btn-spinner" aria-hidden="true"></span>{/if}CSV</button
							>
						</div>
					</div>

					<!-- Filters: the same definitions as the tiles above. -->
					<button
						type="button"
						class="mb-3 text-small text-accent sm:hidden"
						aria-expanded={showFilters || filtering}
						onclick={() => (showFilters = !showFilters)}
						>Filters{#if filterCount}&nbsp;({filterCount}){/if}&nbsp;{showFilters || filtering ? '▴' : '▾'}</button
					>
					<div class="mb-3 grid-cols-2 gap-2 sm:grid sm:grid-cols-3 lg:grid-cols-5 {showFilters || filtering ? 'grid' : 'hidden'}">
						{@render filterSelect(
							'Status',
							'status',
							Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label }))
						)}
						{@render filterSelect(
							'Language',
							'lang',
							d.by_locale.map((l) => ({ value: l.code, label: `${l.name} (${fmt(l.count)})` }))
						)}
						{@render filterSelect(
							'Country',
							'country',
							d.by_country.map((c) => ({ value: c.code, label: `${c.name} (${fmt(c.count)})` }))
						)}
						{@render filterSelect(
							'Sign-in',
							'method',
							d.by_method.map((m) => ({ value: m.method, label: `${m.label} (${fmt(m.count)})` }))
						)}
						{@render filterSelect(
							'Came via',
							'source',
							d.by_signup_variant.map((v) => ({ value: v.variant, label: `${v.label} (${fmt(v.count)})` }))
						)}
					</div>

					<div class="mb-3 flex flex-wrap items-center gap-2">
						{#each SORTS as s (s.key)}
							<button
								type="button"
								class="rounded-full px-3 py-1 text-small {dirSort === s.key ? 'bg-accent-soft text-text' : 'text-muted hover:text-text'}"
								aria-pressed={dirSort === s.key}
								onclick={() => setSort(s.key)}>{s.label}</button>
						{/each}
						{#if filtering}
							<button type="button" class="ms-auto text-small text-accent hover:underline" onclick={clearFilters}
								>Clear filters</button
							>
						{/if}
					</div>

					{#if directory.loading && !dir}
						<p class="text-body text-muted">Loading…</p>
					{:else if directory.error}
						<p class="text-body text-warning">{directory.error}</p>
					{:else if dir && dir.results.length}
						<!-- Phones: one card per reader. -->
						<ul class="divide-y divide-border sm:hidden">
							{#each dir.results as u (u.uid)}
								<li class="py-3">
									<div class="flex items-center gap-2">
										{@render statusDot(u.status)}
										<a href="/crm/users/{u.uid}" class="min-w-0 flex-1 truncate font-semibold {u.display_name ? 'text-text' : 'text-muted'}"
											>{u.display_name || 'Unnamed'}</a
										>
										<span class="shrink-0 text-micro uppercase text-muted">{u.locale}</span>
									</div>
									{@render emailCell(u.email, u.uid, 'text-micro text-muted')}
									<div class="mt-1 flex flex-wrap gap-x-3 text-micro text-muted">
										{#if u.zone_city || u.country}
											<span title={u.timezone || undefined}
												><span aria-hidden="true">{flag(u.country?.code ?? '')}</span>
												{[u.zone_city, u.country?.name].filter(Boolean).join(', ')}</span
											>
										{/if}
										<span title={dayFmt(u.joined_at)}>Joined {ago(u.joined_at)}</span>
										<span title={dayFmt(u.last_seen_at)}>Seen {ago(u.last_seen_at)}</span>
										<span>{fmt(u.works)} works · {formatDuration(u.reading_seconds)}</span>
									</div>
									<div class="mt-1 flex gap-4">{@render rowActions(u)}</div>
								</li>
							{/each}
						</ul>

						<!-- Wider screens: the table. -->
						<div class="hidden relative overflow-x-auto sm:block">
							<table class="w-full text-start text-small">
								<thead class="text-micro uppercase text-muted">
									<tr class="border-b border-border">
										<!-- A width, not just a minimum: the cell below is max-w-0 so a long
										     name truncates, which alone would let the column collapse. -->
										<th class="w-1/4 min-w-[12rem] py-2 text-start font-semibold">Reader</th>
										<th class="py-2 text-start font-semibold">Sign-in</th>
										<th class="py-2 text-start font-semibold">Lang</th>
										<th class="py-2 text-start font-semibold" title="From the browser timezone: the zone's city, not the reader's town">Place</th>
										<th class="hidden py-2 text-start font-semibold lg:table-cell">Came via</th>
										<th class="py-2 text-end font-semibold">Works</th>
										<th class="py-2 text-end font-semibold">Time</th>
										<th class="py-2 text-end font-semibold">Joined</th>
										<th class="py-2 text-end font-semibold">Seen</th>
										<th class="py-2"><span class="sr-only">Actions</span></th>
									</tr>
								</thead>
								<tbody class="divide-y divide-border">
									{#each dir.results as u (u.uid)}
										<tr class="hover:bg-surface-2">
											<td class="max-w-0 py-2 pe-3">
												<div class="flex items-center gap-2">
													{@render statusDot(u.status)}
													<a href="/crm/users/{u.uid}" class="truncate font-semibold text-text hover:text-accent hover:underline">{u.display_name || 'Unnamed'}</a>
												</div>
												{@render emailCell(u.email, u.uid, 'text-micro text-muted')}
											</td>
											<td class="py-2 pe-3 text-muted">{u.providers.map((p) => p.label).join(', ') || '—'}</td>
											<td class="py-2 pe-3 text-muted">{u.locale}</td>
											<td class="py-2 pe-3 text-muted" title={u.timezone || undefined}>{[u.zone_city, u.country?.name].filter(Boolean).join(', ') || '—'}</td>
											<td class="hidden py-2 pe-3 text-muted lg:table-cell">{u.signup_source_label || '—'}</td>
											<td class="py-2 ps-3 text-end tabular-nums text-text">{fmt(u.works)}</td>
											<td class="py-2 ps-3 text-end tabular-nums text-text">{formatDuration(u.reading_seconds)}</td>
											<td class="whitespace-nowrap py-2 ps-3 text-end tabular-nums text-muted">{dayFmt(u.joined_at)}</td>
											<td class="whitespace-nowrap py-2 ps-3 text-end tabular-nums text-muted">{dayFmt(u.last_seen_at)}</td>
											<td class="whitespace-nowrap py-2 ps-3 text-end"><span class="inline-flex gap-3">{@render rowActions(u)}</span></td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
						{#if dir.pages > 1}
							<div class="mt-4 flex items-center justify-between gap-3 text-small text-muted">
								<span>Page {dir.page} of {dir.pages}</span>
								<div class="flex gap-2">
									<button type="button" class="btn btn-ghost" disabled={dir.page <= 1} onclick={() => (dirPage = dir.page - 1)}>Prev</button>
									<button type="button" class="btn btn-ghost" disabled={dir.page >= dir.pages} onclick={() => (dirPage = dir.page + 1)}>Next</button>
								</div>
							</div>
						{/if}
					{:else}
						<p class="text-body text-muted">
							{query ? `No users match “${query}”` : 'No users match these filters'}.
							{#if filtering}<button type="button" class="text-accent hover:underline" onclick={clearFilters}>Clear filters</button>{/if}
						</p>
					{/if}
				</section>
			{/if}
		{/snippet}
	</AdminGate>
</div>

<style>
	/* A section the bar links to: a jump lands clear of the site header and
	   the section bar (its measured height, published by SectionBar). */
	.anchor {
		scroll-margin-top: calc(var(--appnav-h, 0px) + var(--section-bar-h, 44px) + 0.5rem);
	}
</style>
