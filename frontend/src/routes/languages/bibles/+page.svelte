<script lang="ts">
	import { adminResource } from '#lib/adminResource.svelte.ts';
	import AdminGate from '#lib/components/AdminGate.svelte';
	import { adminEditionHref, getBibles, queueRequote, type RequoteItem } from '#lib/library-admin.ts';

	// The language whose backlog is open; its rows come back in full.
	let open = $state('');
	const res = adminResource(
		() => getBibles(open),
		'Something went wrong loading the Bible versions.',
		() => open
	);

	let filed = $state<Record<string, string>>({});
	let busy = $state('');
	let error = $state<string | null>(null);

	const owbLanguages = $derived((res.data?.languages ?? []).filter((l) => l.owb));
	const otherLanguages = $derived((res.data?.languages ?? []).filter((l) => !l.owb));
	const openItems = $derived(res.data?.languages.find((l) => l.code === open)?.items ?? []);

	const key = (i: RequoteItem) => `${i.type}:${i.slug}`;
	const TYPE_LABEL: Record<RequoteItem['type'], string> = {
		book: 'Book',
		sermon: 'Sermon',
		bio: 'Biography'
	};
	const href = (i: RequoteItem, lang: string) =>
		i.type === 'book'
			? adminEditionHref(i.slug, lang)
			: i.type === 'sermon'
				? `/content/sermons/${encodeURIComponent(i.slug)}`
				: `/${lang}/authors/${encodeURIComponent(i.slug)}/`;

	async function requote(i: RequoteItem) {
		busy = key(i);
		error = null;
		try {
			const r = await queueRequote(i.type, i.slug, open);
			filed = { ...filed, [key(i)]: r.url };
		} catch (e) {
			error = e instanceof Error ? e.message : 'Could not file the job.';
		} finally {
			busy = '';
		}
	}

	async function requoteTop(n: number) {
		for (const i of openItems.filter((x) => !x.job_url && !filed[key(x)]).slice(0, n)) {
			await requote(i);
			if (error) break;
		}
	}
</script>

<svelte:head>
	<title>Admin · Bible versions — Ochorus</title><meta name="robots" content="noindex" />
</svelte:head>

<div class="mx-auto max-w-admin px-5 py-10 lg:px-8">
	<a href="/admin" class="text-small text-accent hover:underline">← Back to dashboard</a>

	<AdminGate
		resource={res}
		errorTitle="Couldn't load the Bible versions"
		loadingText="Loading…"
		panelClass="mt-6"
	>
		{#snippet children(d)}
			<header class="mb-6 mt-3">
				<p class="eyebrow mb-2 text-accent">Admin · Quality</p>
				<h1 class="text-display">Bible versions</h1>
				<p class="mt-2 max-w-2xl text-body text-muted">
					The Bible each language quotes. For a language that moved to the Open Word Bible, the
					works whose translation notes still name the old Bible are its re-quote backlog. This is
					an estimate from the notes: a work re-quoted without updating its notes, or a verse kept
					on purpose, shows up too. A re-quote job starts by checking that.
				</p>
			</header>

			<section class="mb-8">
				<h2 class="mb-3 text-heading">Open Word Bible languages</h2>
				<div class="overflow-x-auto rounded-card border border-border bg-surface">
					<table class="w-full min-w-[36rem] text-small">
						<thead class="text-start text-muted">
							<tr class="border-b border-border">
								<th class="p-3 text-start">Language</th>
								<th class="p-3 text-start">Settings name</th>
								<th class="p-3 text-end">Still on the old Bible</th>
								<th class="p-3 text-end">Re-quotes filed</th>
								<th class="p-3"></th>
							</tr>
						</thead>
						<tbody>
							{#each owbLanguages as l (l.code)}
								<tr class="border-b border-border last:border-0">
									<td class="p-3 font-semibold">
										{l.name} <span class="text-muted">({l.code})</span>
									</td>
									<td class="p-3">
										{l.bible_label || l.bible_code || '—'}
										{#if l.settings_lag}
											<span class="block text-warning">
												Decided OWB, but the settings still name this Bible.
											</span>
										{/if}
									</td>
									<td class="p-3 text-end font-semibold">{l.backlog}</td>
									<td class="p-3 text-end">{l.queued}</td>
									<td class="p-3 text-end">
										{#if l.backlog}
											<button
												class="text-accent hover:underline"
												onclick={() => (open = open === l.code ? '' : l.code)}
											>
												{open === l.code ? 'Hide' : 'Show works'}
											</button>
										{/if}
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</section>

			{#if open}
				{@const lang = d.languages.find((l) => l.code === open)}
				<section class="mb-8">
					<div class="mb-3 flex flex-wrap items-center gap-3">
						<h2 class="text-heading">{lang?.name}: still on the old Bible</h2>
						{#if d.can_queue && d.github}
							<button
								class="ms-auto rounded-full border border-border px-4 py-1.5 text-small font-semibold hover:border-accent disabled:opacity-50"
								disabled={!!busy}
								onclick={() => requoteTop(10)}
							>
								Queue the next 10
							</button>
						{/if}
					</div>
					{#if !d.github}
						<p class="mb-2 text-small text-muted">
							The job queue isn't configured here (no GitHub token), so nothing can be filed.
						</p>
					{/if}
					{#if error}<p class="mb-2 text-small text-warning">{error}</p>{/if}
					<p class="mb-2 text-small text-muted">Most quotations first.</p>
					<ul class="divide-y divide-border rounded-card border border-border bg-surface">
						{#each openItems as i (key(i))}
							{@const url = i.job_url || filed[key(i)]}
							<li class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5">
								<span class="text-micro rounded-sm border border-border px-1.5 text-muted">
									{TYPE_LABEL[i.type]}
								</span>
								<a
									class="min-w-0 flex-1 truncate font-semibold hover:underline"
									href={href(i, open)}
								>
									{i.title}
								</a>
								<span class="text-small text-muted">
									{i.quotations} quotation{i.quotations === 1 ? '' : 's'}{i.source
										? ` · ${i.source}`
										: ''}
								</span>
								{#if url}
									<a class="text-small text-accent hover:underline" href={url}>Re-quote filed</a>
								{:else if d.can_queue && d.github}
									<button
										class="text-small font-semibold text-accent hover:underline disabled:opacity-50"
										disabled={!!busy}
										onclick={() => requote(i)}
									>
										{busy === key(i) ? 'Filing…' : 'Queue re-quote'}
									</button>
								{/if}
							</li>
						{/each}
					</ul>
				</section>
			{/if}

			<section>
				<h2 class="mb-3 text-heading">Other languages</h2>
				<ul class="space-y-1 text-small">
					{#each otherLanguages as l (l.code)}
						<li>
							<span class="font-semibold">{l.name}</span>
							<span class="text-muted">({l.code})</span>: {l.bible_label ||
								l.bible_code ||
								'—'}{l.bible_licence ? ` · ${l.bible_licence}` : ''}
						</li>
					{/each}
				</ul>
			</section>
		{/snippet}
	</AdminGate>
</div>
