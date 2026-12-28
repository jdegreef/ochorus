<!--
	The landing page of an admin system (/content, /languages, /crm): what the
	system is for, and the sections in it this viewer can open, under the same
	headings as the rail.
-->
<script lang="ts">
	import { auth } from '#lib/auth.svelte.ts';
	import { localizeHref } from '#lib/paraglide/runtime.js';
	import { loginHref } from '#lib/loginHref.ts';
	import {
		ADMIN_SECTIONS,
		ADMIN_SYSTEMS,
		opensSection,
		type AdminSystemKey
	} from '#lib/adminSections.ts';

	let { system }: { system: AdminSystemKey } = $props();

	const sys = $derived(ADMIN_SYSTEMS.find((s) => s.key === system)!);
	const groups = $derived.by(() => {
		const out: { name: string; sections: typeof ADMIN_SECTIONS }[] = [];
		for (const s of ADMIN_SECTIONS.filter((s) => s.system === system && opensSection(s, auth))) {
			const g = out.find((g) => g.name === s.group);
			if (g) g.sections.push(s);
			else out.push({ name: s.group, sections: [s] });
		}
		return out;
	});
</script>

<svelte:head><title>Admin · {sys.label} — Ochorus</title></svelte:head>

<div class="px-5 py-8 md:px-8">
	<p class="eyebrow text-accent">Ochorus admin</p>
	<h1 class="text-display">{sys.label}</h1>
	<p class="mt-1 text-body text-muted">{sys.blurb}.</p>

	{#if !auth.initialized}
		<p class="mt-6 text-body text-muted">Loading…</p>
	{:else if !auth.user}
		<!-- A reader after another language can land on /languages/ by guessing. -->
		<p class="mt-6 text-body text-muted">This page is for Ochorus editors.</p>
		<div class="mt-4 flex flex-wrap items-center gap-4">
			<a class="btn btn-primary" href={localizeHref(loginHref(`/${system}/`))}>Sign in</a>
			{#if system === 'languages'}
				<a class="text-body text-accent hover:underline" href="/#footer-lang-heading">
					Read Ochorus in another language
				</a>
			{/if}
		</div>
	{:else if !groups.length}
		<p class="mt-6 text-body text-muted">
			Your access doesn't open anything in {sys.label}.
			<a href="/admin/help#where-things-live" class="text-accent hover:underline">
				Where things live
			</a> says what each section needs.
		</p>
	{:else}
		{#each groups as g (g.name)}
			<h2 class="mt-8 text-micro font-semibold uppercase tracking-wide text-muted">{g.name}</h2>
			<ul class="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
				{#each g.sections as s (s.href)}
					<li>
						<a
							href={s.href}
							class="block rounded-card border border-border bg-surface px-4 py-3 font-semibold text-text transition-colors hover:border-accent hover:text-accent hover:no-underline"
						>
							{s.label}
						</a>
					</li>
				{/each}
			</ul>
		{/each}
	{/if}
</div>
