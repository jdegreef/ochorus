<script lang="ts">
	import { adminResource } from '#lib/adminResource.svelte.ts';
	import AdminGate from '#lib/components/AdminGate.svelte';
	import { auth } from '#lib/auth.svelte.ts';
	import { actOnJob, adminEditionHref, getJobsBoard } from '#lib/library-admin.ts';
	import type { JobBoardRow, JobBoardStatus, JobsBoard } from '#lib/library-admin.ts';
	import { relativeTime } from '#lib/relativeTime.ts';

	// The Refresh button asks the server to skip its ~2-minute cached read once.
	let refresh = false;
	const res = adminResource<JobsBoard>(() => {
		const r = refresh;
		refresh = false;
		return getJobsBoard(r);
	}, 'Something went wrong loading the jobs.');
	const ago = (iso: string) => (iso ? relativeTime(Date.parse(iso), 'en', 'just now') : '');

	/** Each status in words, problems first. */
	const STATUS: Record<JobBoardStatus, { label: string; tone: string }> = {
		stalled: { label: 'Stalled', tone: 'text-danger' },
		in_progress: { label: 'Claimed', tone: 'text-text' },
		queued: { label: 'Queued', tone: 'text-muted' },
		done: { label: 'Shipped, issue open', tone: 'text-accent' },
		unknown: { label: 'Unknown', tone: 'text-warning' }
	};
	const ORDER: JobBoardStatus[] = ['stalled', 'in_progress', 'queued', 'done', 'unknown'];

	let status = $state<'' | JobBoardStatus | 'pr'>('');
	let language = $state('');
	let kind = $state<'' | JobBoardRow['kind']>('');

	const jobs = $derived(res.data?.jobs ?? []);
	const languages = $derived([...new Set(jobs.map((j) => j.language))].sort());
	const count = (s: JobBoardStatus) => jobs.filter((j) => j.status === s).length;
	const shown = $derived(
		jobs
			.filter((j) => !kind || j.kind === kind)
			.filter((j) => !language || j.language === language)
			.filter((j) =>
				!status
					? true
					: status === 'pr'
						? !!j.pr_url
						: j.status === status
			)
			.sort(
				(a, b) =>
					ORDER.indexOf(a.status) - ORDER.indexOf(b.status) ||
					Number(b.priority === 'urgent') - Number(a.priority === 'urgent') ||
					a.created_at.localeCompare(b.created_at)
			)
	);
	const cards = $derived([
		{
			key: 'stalled' as const,
			value: count('stalled'),
			label: 'Stalled',
			sub: `claim idle ${res.data?.stale_after_hours ?? 6}h+`,
			tone: 'text-danger'
		},
		{
			key: 'in_progress' as const,
			value: count('in_progress'),
			label: 'Claimed',
			sub: 'a worker has it',
			tone: ''
		},
		{
			key: 'queued' as const,
			value: count('queued'),
			label: 'Queued',
			sub: 'waiting for a worker',
			tone: ''
		},
		{
			key: 'pr' as const,
			value: jobs.filter((j) => j.pr_url).length,
			label: 'PR open',
			sub: 'waiting on CI or a merge',
			tone: 'text-warning'
		},
		{
			key: 'done' as const,
			value: count('done'),
			label: 'Shipped, issue open',
			sub: 'safe to close',
			tone: 'text-accent'
		}
	]);
	const workHref = (j: JobBoardRow) =>
		j.kind === 'content_edit' || j.type === 'book'
			? adminEditionHref(j.slug, j.language)
			: j.type === 'sermon'
				? `/content/sermons/${encodeURIComponent(j.slug)}`
				: null;
	// Release a stalled claim / withdraw a queued job, from this page. Both edit a
	// GitHub issue, so each asks first; the row then waits on a refresh.
	const canAct = $derived(auth.canQueueTranslations);
	let acting = $state<Record<string, boolean>>({});
	let acted = $state<Record<string, string>>({});
	async function act(j: JobBoardRow, action: 'release' | 'withdraw') {
		const n = j.number;
		if (n == null) return;
		const what =
			action === 'release'
				? `Release the worker's claim on #${j.number}? The next run may take it.`
				: `Withdraw #${j.number} (${j.title} → ${j.language})? It closes as not planned.`;
		if (!confirm(what)) return;
		acting[j.url] = true;
		try {
			await actOnJob(n, action);
			acted[j.url] = action === 'release' ? 'Released' : 'Withdrawn';
		} catch (e) {
			acted[j.url] = e instanceof Error ? e.message : 'Failed';
		} finally {
			acting[j.url] = false;
		}
	}
	const KIND_LABEL: Record<JobBoardRow['kind'], string> = {
		translation: 'Translation',
		content_edit: 'Content fix'
	};
</script>

<svelte:head>
	<title>Admin · Jobs — Ochorus</title><meta name="robots" content="noindex" />
</svelte:head>

<div class="mx-auto max-w-admin px-5 py-10 lg:px-8">
	<a href="/admin" class="text-small text-accent hover:underline">← Back to dashboard</a>

	<AdminGate
		resource={res}
		errorTitle="Couldn't load the jobs"
		loadingText="Loading…"
		panelClass="mt-6"
	>
		{#snippet children(d)}
			<header class="mb-6 mt-3 flex flex-wrap items-end justify-between gap-3">
				<div>
					<p class="eyebrow mb-2 text-accent">Admin · Overview</p>
					<h1 class="text-display">Jobs</h1>
					<p class="mt-2 max-w-2xl text-body text-muted">
						Every open translation and content-fix job, and where it is now. A claim that has gone
						quiet for {d.stale_after_hours ?? 6} hours is stalled: the worker crashed, so the next "pq"
						run can take it again.
					</p>
				</div>
				<div class="text-end">
					<button
						class="rounded-full border border-border px-4 py-1.5 text-small font-semibold text-text hover:border-accent"
						disabled={res.loading}
						onclick={() => {
							refresh = true;
							void res.load();
						}}
					>
						{res.loading ? 'Refreshing…' : 'Refresh'}
					</button>
					{#if d.read_at}<p class="mt-1 text-small text-muted">
							Read from GitHub {ago(d.read_at)}
						</p>{/if}
				</div>
			</header>

			{#if !d.configured}
				<p class="rounded-card border border-border bg-surface p-5 text-body text-muted">
					The job queue isn't configured here: set GITHUB_TRANSLATION_TOKEN in the API environment.
				</p>
			{:else}
				{#if d.github === 'down'}
					<p class="mb-4 text-small text-warning">
						GitHub couldn't be read, so the list may be empty or short.
					</p>
				{:else if d.github === 'stale'}
					<p class="mb-4 text-small text-warning">
						GitHub isn't answering: these are its last answers and may be behind.
					</p>
				{:else if d.github === 'partial'}
					<p class="mb-4 text-small text-warning">
						The content-fix queue couldn't be read; only translation jobs are shown.
					</p>
				{/if}

				<div class="grid grid-cols-2 gap-3 sm:grid-cols-5">
					{#each cards as c (c.key)}
						<button
							class="rounded-card border bg-surface p-4 text-start transition-colors hover:border-accent-soft-border {status ===
							c.key
								? 'border-accent'
								: 'border-border'}"
							aria-pressed={status === c.key}
							onclick={() => (status = status === c.key ? '' : c.key)}
						>
							<div class="stat-number {c.value ? c.tone : ''}">{c.value}</div>
							<div class="mt-2 text-small font-semibold text-text">{c.label}</div>
							<div class="text-small text-muted">{c.sub}</div>
						</button>
					{/each}
				</div>

				<div class="mb-4 mt-4 flex flex-wrap items-center gap-3 text-small">
					<label class="flex items-center gap-2">
						<span class="font-semibold text-muted">Kind</span>
						<select class="rounded-md border border-border bg-surface px-2 py-1" bind:value={kind}>
							<option value="">Any</option>
							<option value="translation">Translation</option>
							<option value="content_edit">Content fix</option>
						</select>
					</label>
					<label class="flex items-center gap-2">
						<span class="font-semibold text-muted">Language</span>
						<select
							class="rounded-md border border-border bg-surface px-2 py-1"
							bind:value={language}
						>
							<option value="">Any</option>
							{#each languages as l (l)}<option value={l}>{l}</option>{/each}
						</select>
					</label>
					<span class="text-muted">{shown.length} of {jobs.length} open</span>
				</div>

				{#if !jobs.length}
					<p class="rounded-card border border-border bg-surface p-5 text-body text-muted">
						No open jobs. File one from the dashboard's Translate buttons or a book's Fix title.
					</p>
				{:else if !shown.length}
					<p class="rounded-card border border-border bg-surface p-5 text-body text-muted">
						No open jobs match these filters.
						<button
							type="button"
							class="text-accent hover:underline"
							onclick={() => {
								status = '';
								language = '';
								kind = '';
							}}
						>
							Clear filters
						</button>
					</p>
				{:else}
					<ul class="divide-y divide-border rounded-card border border-border bg-surface">
						{#each shown as j (j.url || `${j.kind}:${j.type}:${j.slug}:${j.language}`)}
							{@const href = workHref(j)}
							<li class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-4 py-3">
								<span class="min-w-0">
									<span class="block truncate font-semibold text-text">
										{#if href}<a {href} class="hover:underline">{j.title}</a>{:else}{j.title}{/if}
										<span class="font-normal text-muted">→ {j.language}</span>
									</span>
									<span class="text-small text-muted">
										{#if j.priority === 'urgent'}<span class="font-semibold text-danger">
												Urgent
											</span> ·
										{/if}{KIND_LABEL[j.kind]} · {j.type}{#if j.batch}
											· batch {j.batch}{/if} · filed {ago(
											j.created_at
										)}{#if j.status === 'in_progress' || j.status === 'stalled'}
											· last touched {ago(j.updated_at)}{/if}
									</span>
								</span>
								<span class="flex shrink-0 items-baseline gap-3 text-small">
									<span class="font-semibold {STATUS[j.status].tone}">
										{STATUS[j.status].label}
									</span>
									{#if acted[j.url]}
										<span class="text-muted">{acted[j.url]}</span>
									{:else if canAct && j.number && (j.status === 'stalled' || j.status === 'queued')}
										<button
											class="font-semibold text-accent hover:underline disabled:opacity-50"
											disabled={acting[j.url]}
											onclick={() => act(j, j.status === 'stalled' ? 'release' : 'withdraw')}
										>
											{j.status === 'stalled' ? 'Release claim' : 'Withdraw'}
										</button>
									{/if}
									{#if j.pr_url}<a
											href={j.pr_url}
											class="text-accent hover:underline"
											target="_blank"
											rel="noopener"
										>
											PR ↗
										</a>{/if}
									{#if j.url}<a
											href={j.url}
											class="text-accent hover:underline"
											target="_blank"
											rel="noopener"
										>
											#{j.number} ↗
										</a>{/if}
								</span>
							</li>
						{/each}
					</ul>
				{/if}
			{/if}
		{/snippet}
	</AdminGate>
</div>
