<script lang="ts">
	import { adminResource } from '#lib/adminResource.svelte.ts';
	import AdminGate from '#lib/components/AdminGate.svelte';
	import {
		deployNow,
		getAdminStatus,
		getChores,
		getOpenPrs,
		getPendingDeploy,
		markChore,
		type Chore,
		type JobState,
		type PrCheck,
		type StatusJob
	} from '#lib/library-admin.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { relativeTime } from '#lib/relativeTime.ts';

	const res = adminResource(getAdminStatus, 'Something went wrong loading the system status.');
	// Each GitHub-backed panel loads on its own, so a slow GitHub never holds up
	// the heartbeats above it.
	const pending = adminResource(
		() => getPendingDeploy(),
		"Couldn't read what is waiting to deploy."
	);
	const prs = adminResource(() => getOpenPrs(), "Couldn't read the open pull requests.");
	const choreList = adminResource(() => getChores(), "Couldn't load the chores.");

	const pacific = new Intl.DateTimeFormat('en-US', {
		weekday: 'short',
		hour: 'numeric',
		minute: '2-digit',
		timeZone: 'America/Vancouver',
		timeZoneName: 'short'
	});
	const until = (iso: string) => {
		const mins = Math.max(0, Math.round((Date.parse(iso) - Date.now()) / 60000));
		return mins >= 60 ? `${Math.floor(mins / 60)} h ${mins % 60} min` : `${mins} min`;
	};

	let deploying = $state(false);
	let deployMsg = $state<string | null>(null);
	async function startTrain() {
		if (
			!confirm(
				'Start the deploy train now? It ships the newest commit whose checks passed, never over a running deploy.'
			)
		)
			return;
		deploying = true;
		deployMsg = null;
		try {
			deployMsg = (await deployNow()).detail;
		} catch (e) {
			deployMsg = e instanceof Error ? e.message : "Couldn't start the deploy train.";
		} finally {
			deploying = false;
		}
	}

	const CHECK: Record<Exclude<PrCheck, null>, { label: string; cls: string }> = {
		passing: { label: 'Passing', cls: 'text-accent' },
		failing: { label: 'Failing', cls: 'text-danger' },
		running: { label: 'Running', cls: 'text-muted' },
		none: { label: 'No checks yet', cls: 'text-muted' }
	};
	const needsHand = $derived((prs.data?.prs ?? []).filter((p) => p.check === 'failing').length);

	let ticking = $state<Record<string, boolean>>({});
	async function tick(c: Chore) {
		ticking[c.id] = true;
		try {
			await markChore(c.id, !c.done);
			await choreList.load();
		} finally {
			ticking[c.id] = false;
		}
	}
	const openChores = $derived((choreList.data?.chores ?? []).filter((c) => !c.done).length);

	/** A duration for the timings table: 840 ms, 1.8 s. */
	const ms = (n: number) => (n >= 1000 ? `${(n / 1000).toFixed(1)} s` : `${n} ms`);

	const ago = (iso: string | null, now: string) =>
		iso ? relativeTime(Date.parse(iso), 'en', 'just now', Date.parse(now)) : 'never';

	// One word and one tone per state. Only a failing or late job is coloured;
	// paused is expected while sending is off, so it stays quiet.
	const STATE: Record<JobState, { label: string; cls: string }> = {
		ok: { label: 'Running', cls: 'border-accent-soft-border bg-accent-soft text-accent' },
		late: { label: 'Late', cls: 'border-warning bg-warning/10 text-warning' },
		failing: { label: 'Failing', cls: 'border-danger bg-danger/10 text-danger' },
		paused: { label: 'Paused', cls: 'border-border bg-surface-2 text-muted' },
		never: { label: 'No report yet', cls: 'border-border bg-surface-2 text-muted' }
	};

	function detail(j: StatusJob, now: string): string {
		if (j.state === 'failing')
			return `Last run failed ${ago(j.last_started_at, now)}. Last good run: ${ago(j.last_ok_at, now)}.`;
		if (j.state === 'late')
			return `No good run for ${ago(j.last_ok_at, now).replace(' ago', '')}. It should run at least every ${j.late_after_minutes} minutes.`;
		if (j.state === 'paused')
			return j.last_ok_at ? `Last ran ${ago(j.last_ok_at, now)}.` : 'Has not run here yet.';
		if (j.state === 'never') return 'Has not reported since heartbeats were added.';
		return `Last ran ${ago(j.last_ok_at, now)}.`;
	}
</script>

<svelte:head>
	<title>Admin · System status — Ochorus</title><meta name="robots" content="noindex" />
</svelte:head>

<div class="mx-auto max-w-4xl px-5 py-10">
	<a href="/admin" class="text-small text-accent hover:underline">← Back to dashboard</a>

	<AdminGate
		resource={res}
		errorTitle="Couldn't load the system status"
		loadingText="Loading…"
		panelClass="mt-6"
	>
		{#snippet children(d)}
			<header class="mb-6 mt-3">
				<p class="eyebrow mb-2 text-accent">Admin · Settings</p>
				<h1 class="text-display">System status</h1>
				<p class="mt-2 text-body text-muted">
					The jobs that run on their own: the email cron every 15 minutes, the nightly content audit
					and each deploy's release chain. If one stops or starts failing, it shows here before a
					reader notices.
				</p>
			</header>

			<!-- Waiting to deploy: a merge is not a release until the train runs. -->
			<section class="mb-8 rounded-card border border-border bg-surface p-5">
				<h2 class="mb-1 text-h3">Waiting to deploy</h2>
				{#if pending.data}
					{@const p = pending.data}
					<p class="text-body text-text">
						{#if p.ahead_by === null}
							{p.github === 'off'
								? "The live commit isn't known here (no RENDER_GIT_COMMIT or GitHub token)."
								: "GitHub couldn't be asked what is on main."}
						{:else if p.ahead_by === 0}
							Nothing: the live site runs main's newest commit.
						{:else}
							<b>{p.ahead_by} commit{p.ahead_by === 1 ? '' : 's'}</b> on main {p.ahead_by === 1
								? 'is'
								: 'are'} not live yet. The site runs
							<code>{p.live_commit.slice(0, 7)}</code>.
						{/if}
						The next deploy train leaves {pacific.format(new Date(p.next_train_at))} (in {until(
							p.next_train_at
						)}).
					</p>
					{#if p.can_deploy}
						<div class="mt-3 flex flex-wrap items-center gap-3">
							<button class="btn btn-sm btn-primary" disabled={deploying} onclick={startTrain}>
								{deploying ? 'Starting…' : 'Deploy now'}
							</button>
							<span class="text-small text-muted">
								Runs the train early. It ships only a commit whose checks passed.
							</span>
						</div>
					{/if}
					{#if deployMsg}<p class="mt-2 text-small text-text">{deployMsg}</p>{/if}
					{#if p.commits.length}
						<ul class="mt-4 divide-y divide-border rounded-card border border-border">
							{#each p.commits as c (c.sha)}
								<li class="flex items-baseline justify-between gap-3 px-3 py-2 text-small">
									<a
										href={c.url}
										class="min-w-0 truncate text-text hover:text-accent"
										target="_blank"
										rel="noopener"
									>
										{c.title}
									</a>
									<span class="shrink-0 text-muted">{c.at ? ago(c.at, d.now) : ''}</span>
								</li>
							{/each}
						</ul>
						{#if p.ahead_by && p.ahead_by > p.commits.length}
							<p class="mt-1 text-small text-muted">And {p.ahead_by - p.commits.length} older.</p>
						{/if}
					{/if}
				{:else if pending.error}
					<p class="text-small text-warning">{pending.error}</p>
				{:else}
					<p class="text-small text-muted">Asking GitHub…</p>
				{/if}
			</section>

			<!-- The founder's chores outside the code (library/chores.py). -->
			<section class="mb-8 rounded-card border border-border bg-surface p-5">
				<h2 class="mb-1 text-h3">
					Your chores {#if choreList.data}<span class="text-muted">({openChores} open)</span>{/if}
				</h2>
				<p class="mb-3 text-small text-muted">
					Setup steps only you can do. "Checked" ones tick themselves when the setting appears; tick
					the rest when done.
				</p>
				{#if choreList.data}
					<ul class="divide-y divide-border rounded-card border border-border">
						{#each choreList.data.chores as c (c.id)}
							<li class="flex flex-wrap items-start justify-between gap-3 px-3 py-2.5">
								<div class="min-w-0">
									<p class="font-semibold {c.done ? 'text-muted line-through' : 'text-text'}">
										{c.title}
									</p>
									<p class="text-small text-muted">
										{c.why}{#if c.where}
											· {c.where}{/if}{#if c.done && c.by}
											· ticked by {c.by}{/if}
									</p>
								</div>
								{#if c.how === 'auto'}
									<span
										class="shrink-0 text-small font-semibold {c.done
											? 'text-accent'
											: 'text-muted'}"
									>
										{c.done ? 'Done' : 'Checked by the site'}
									</span>
								{:else if auth.isAdmin}
									<label class="flex shrink-0 items-center gap-2 text-small">
										<input
											type="checkbox"
											checked={c.done}
											disabled={ticking[c.id]}
											onchange={() => tick(c)}
										/>
										Done
									</label>
								{:else}
									<span class="shrink-0 text-small text-muted">{c.done ? 'Done' : 'Open'}</span>
								{/if}
							</li>
						{/each}
					</ul>
				{:else if choreList.error}
					<p class="text-small text-warning">{choreList.error}</p>
				{:else}
					<p class="text-small text-muted">Loading…</p>
				{/if}
			</section>

			<!-- Open pull requests: read-only; merging stays on GitHub. -->
			<section class="mb-8 rounded-card border border-border bg-surface p-5">
				<h2 class="mb-1 text-h3">
					Open pull requests {#if prs.data?.configured}<span class="text-muted">
							({prs.data.prs.length}{needsHand ? `, ${needsHand} failing` : ''})
						</span>{/if}
				</h2>
				{#if prs.data && !prs.data.configured}
					<p class="text-small text-muted">
						GitHub isn't configured here (GITHUB_TRANSLATION_TOKEN).
					</p>
				{:else if prs.data}
					<p class="mb-3 text-small text-muted">
						Each one's required check ({prs.data.required_check}) and whether it merges by itself.
					</p>
					{#if prs.data.prs.length}
						<ul class="divide-y divide-border rounded-card border border-border">
							{#each prs.data.prs as pr (pr.number)}
								<li
									class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-3 py-2 text-small"
								>
									<span class="min-w-0">
										<a
											href={pr.url}
											class="font-semibold text-text hover:text-accent"
											target="_blank"
											rel="noopener"
										>
											#{pr.number}
											{pr.title}
										</a>
										<span class="block text-muted">
											{pr.author} · opened {ago(pr.created_at, d.now)}{#if pr.jobs}
												· ships {pr.jobs} job{pr.jobs === 1 ? '' : 's'}{/if}{#if pr.draft}
												· draft{/if}
										</span>
									</span>
									<span class="flex shrink-0 gap-3">
										{#if pr.check}<span class="font-semibold {CHECK[pr.check].cls}">
												{CHECK[pr.check].label}
											</span>{/if}
										<span class="text-muted">
											{pr.auto_merge ? 'Auto-merge on' : 'Manual merge'}
										</span>
									</span>
								</li>
							{/each}
						</ul>
					{:else}
						<p class="text-small text-muted">None open.</p>
					{/if}
				{:else if prs.error}
					<p class="text-small text-warning">{prs.error}</p>
				{:else}
					<p class="text-small text-muted">Asking GitHub…</p>
				{/if}
			</section>

			<section class="mb-8 rounded-card border border-border bg-surface p-5">
				<h2 class="mb-3 text-h3">Email sending</h2>
				{#if d.sending.enabled}
					<p class="text-body text-text">
						Email is <b>on</b>.{#if d.sending.allowlist_size}
							Review mode: only {d.sending.allowlist_size} allowlisted address{d.sending
								.allowlist_size === 1
								? ''
								: 'es'} receive mail.{/if}
						{#if d.sending.languages.length}
							Only readers whose email language is {d.sending.languages.join(', ')} get the automated
							emails (<code>EMAIL_LANGUAGES</code>).{:else}
							Readers in every email language get the automated emails (<code>
								EMAIL_LANGUAGES=*
							</code>).{/if}
					</p>
				{:else}
					<p class="text-body text-text">
						Email is <b>off</b>, so nothing is sent and the email cron is suspended on Render on
						purpose. Its jobs show as paused.
					</p>
					<ul class="mt-2 list-disc ps-5 text-small text-muted">
						{#if !d.sending.switch_on}<li>The <code>EMAIL_ENABLED</code> switch is off.</li>{/if}
						{#if !d.sending.provider_key_set}<li>No Resend API key is set.</li>{/if}
						{#if !d.sending.base_urls_set}<li>
								The public site and API addresses aren't set, so links would be broken.
							</li>{/if}
					</ul>
				{/if}
			</section>

			<section class="mb-8">
				<h2 class="mb-3 text-h3">Scheduled jobs</h2>
				<ul class="divide-y divide-border rounded-card border border-border bg-surface">
					{#each d.jobs as j (j.name)}
						<li class="flex flex-wrap items-start justify-between gap-3 px-4 py-3">
							<div class="min-w-0">
								<p class="font-semibold text-text">{j.label}</p>
								<p class="text-small text-muted">{detail(j, d.now)}</p>
								{#if j.last_error}
									<p class="mt-1 break-words font-mono text-micro text-danger">{j.last_error}</p>
								{/if}
							</div>
							<span
								class="shrink-0 rounded-full border px-2.5 py-0.5 text-small font-semibold {STATE[
									j.state
								].cls}"
							>
								{STATE[j.state].label}
							</span>
						</li>
					{/each}
				</ul>
			</section>

			{#if d.timings?.length}
				<!-- The slowest admin endpoints since this release went live
				     (config/timing.py): which page to speed up next. -->
				<section class="mb-8">
					<h2 class="mb-1 text-h3">Slowest admin requests</h2>
					<p class="mb-3 text-small text-muted">
						Since the last deploy, slowest first on average. A slow call takes a second or more.
					</p>
					<div class="overflow-x-auto rounded-card border border-border bg-surface">
						<table class="w-full text-small">
							<thead class="text-start text-muted">
								<tr class="border-b border-border">
									<th class="px-4 py-2 text-start font-semibold">Request</th>
									<th class="px-3 py-2 text-end font-semibold">Calls</th>
									<th class="px-3 py-2 text-end font-semibold">Average</th>
									<th class="px-3 py-2 text-end font-semibold">Worst</th>
									<th class="px-3 py-2 text-end font-semibold">Slow calls</th>
									<th class="px-4 py-2 text-end font-semibold">Queries</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-border">
								{#each d.timings as t (t.endpoint)}
									<tr>
										<td class="px-4 py-2 font-mono text-micro text-text">{t.endpoint}</td>
										<td class="px-3 py-2 text-end tabular-nums">{t.calls}</td>
										<td
											class="px-3 py-2 text-end tabular-nums {t.avg_ms >= 1000
												? 'font-semibold text-warning'
												: ''}"
										>
											{ms(t.avg_ms)}
										</td>
										<td class="px-3 py-2 text-end tabular-nums">{ms(t.max_ms)}</td>
										<td class="px-3 py-2 text-end tabular-nums">{t.slow || '–'}</td>
										<td class="px-4 py-2 text-end tabular-nums">{t.avg_queries}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</section>
			{/if}

			<section class="rounded-card border border-border bg-surface p-5">
				<h2 class="mb-3 text-h3">Content and reports</h2>
				<dl class="grid grid-cols-1 gap-x-6 gap-y-2 text-small sm:grid-cols-[auto_1fr]">
					<dt class="text-muted">Waiting for a rebuild</dt>
					<dd class="text-text">
						{d.content.unbuilt_changes
							? `${d.content.unbuilt_changes} change${d.content.unbuilt_changes === 1 ? '' : 's'} made in the admin since the last rebuild`
							: 'Nothing'}
					</dd>
					<dt class="text-muted">Last rebuild requested</dt>
					<dd class="text-text">{ago(d.content.deploy_fired_at, d.now)}</dd>
					<dt class="text-muted">Last content audit</dt>
					<dd class="text-text">{ago(d.content.last_audit_scan_at, d.now)}</dd>
					<dt class="text-muted">Last language-health snapshot</dt>
					<dd class="text-text">{d.content.last_health_snapshot ?? 'never'}</dd>
				</dl>
			</section>
		{/snippet}
	</AdminGate>
</div>
