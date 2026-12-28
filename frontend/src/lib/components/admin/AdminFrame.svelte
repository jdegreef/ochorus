<!--
	The admin's shared frame: the rail (the system switch, then the open
	system's menu) beside the page. Each system's +layout.svelte (/admin,
	/content, /languages, /crm) wraps its pages in it, so the four read as one
	admin with one menu list (#lib/adminSections).
-->
<script lang="ts">
	import { page } from '$app/state';
	import { deLocalizeUrl } from '#lib/paraglide/runtime.js';
	import type { Snippet } from 'svelte';
	import { auth } from '#lib/auth.svelte.ts';
	import { ADMIN_SECTIONS, ADMIN_SYSTEMS, opensSection, systemOfPath } from '#lib/adminSections.ts';
	import { SCRIPT_FONTS, linkSheet } from '#lib/fontSheets.ts';
	import { onMount } from 'svelte';
	import { prefetchAdmin } from '#lib/adminResource.svelte.ts';
	import {
		DEFAULT_ENGAGEMENT_RANGE,
		getAdminCoverage,
		getAdminEngagement,
		getAdminLanguageHealth,
		getAdminStats,
		getAdminStatus
	} from '#lib/library-admin.ts';

	let { children }: { children: Snippet } = $props();

	// The path without its locale prefix (`/es/content/books` → `/content/books`).
	const path = $derived(deLocalizeUrl(page.url).pathname);

	// Admin reviews every language's text on English pages, and each script's
	// faces load only on its own locale's pages (#lib/fontSheets) — so take all.
	onMount(() => Object.values(SCRIPT_FONTS).forEach(linkSheet));

	// Only the sections the signed-in user can reach (the list and the rule live
	// in #lib/adminSections, shared with the Help page's "Where things live").
	const visible = $derived(ADMIN_SECTIONS.filter((s) => opensSection(s, auth)));
	// The systems in the switch: only those the viewer can open something in,
	// each linking to its first section the viewer can open.
	const systems = $derived(
		ADMIN_SYSTEMS.map((sys) => ({ ...sys, home: visible.find((s) => s.system === sys.key)?.href })).filter(
			(sys) => sys.home
		)
	);
	// The open system follows the page; a page in a system the viewer has no
	// menu in (a drill-down reached by link) falls back to their first system.
	const current = $derived.by(() => {
		const key = systemOfPath(path);
		return systems.find((s) => s.key === key) ?? systems[0];
	});
	// The open system's sections, under their headings in list order; a heading
	// the viewer can open nothing under is left out rather than drawn empty.
	const groups = $derived.by(() => {
		const out: { name: string; sections: typeof visible }[] = [];
		for (const s of visible.filter((s) => s.system === current?.key)) {
			const g = out.find((g) => g.name === s.group);
			if (g) g.sections.push(s);
			else out.push({ name: s.group, sections: [s] });
		}
		return out;
	});

	// The heavier pages' first request, started when the pointer rests on (or
	// focus reaches) their menu link, so the page opens on data instead of
	// "Loading…" (#lib/adminResource prefetchAdmin). SvelteKit already preloads
	// the page's code on hover; the data is fetched by the page itself, so it
	// needs this. Each call must match the page's own first request exactly.
	// At most once a minute per link, and only after a short rest, so sweeping
	// the pointer down the menu fires nothing.
	const PREFETCH: Record<string, () => Promise<unknown>> = {
		'/admin': () => getAdminStats(),
		'/admin/status': () => getAdminStatus(),
		'/languages/coverage': () => getAdminCoverage(),
		'/languages/health': () => getAdminLanguageHealth(),
		'/crm/engagement': () => getAdminEngagement(DEFAULT_ENGAGEMENT_RANGE)
	};
	const prefetchedAt = new Map<string, number>();
	let hoverTimer: ReturnType<typeof setTimeout> | undefined;
	function warm(href: string) {
		const fetcher = PREFETCH[href];
		if (!fetcher || isActive(href, true)) return;
		clearTimeout(hoverTimer);
		hoverTimer = setTimeout(() => {
			if (Date.now() - (prefetchedAt.get(href) ?? 0) < 60_000) return;
			prefetchedAt.set(href, Date.now());
			prefetchAdmin(fetcher);
		}, 120);
	}
	const cool = () => clearTimeout(hoverTimer);

	// Exact match for the dashboard root; prefix match for sections (so a future
	// /languages/coverage/… detail page keeps its parent highlighted).
	const isActive = (href: string, exact = false) => {
		const p = path;
		return exact ? p === href : p === href || p.startsWith(href + '/');
	};
</script>

<svelte:head><meta name="robots" content="noindex" /></svelte:head>

<div class="md:flex md:items-start">
	<!-- Persistent admin navigation: a left rail on desktop, a scrollable pill row
	     on mobile. Sits inside the site chrome (same as the admin pages already do). -->
	<!-- Pinned below the app nav, not at viewport 0: the nav became sticky at
	     z-40, so `top-0` slid the rail's "Admin" header and first link behind it
	     — and `max-h-screen` with its own scroll meant no amount of scrolling
	     brought them back. -->
	<aside
		class="border-b border-border bg-surface md:sticky md:top-[var(--appnav-h,0px)] md:max-h-[calc(100vh_-_var(--appnav-h,0px))] md:w-56 md:shrink-0 md:self-start md:overflow-y-auto md:border-b-0 md:border-r"
	>
		<div class="px-5 pt-5">
			<a href="/admin" class="inline-block hover:no-underline">
				<span class="eyebrow block text-accent">Ochorus</span>
				<!-- A language admin (any non-super admin) sees "Language Admin"; the
				     super admin keeps "Admin". -->
				<span class="block text-h3 leading-tight text-text">{auth.adminLabel}</span>
			</a>
		</div>

		<!-- The four systems (Admin, Content, Languages, CRM): a segmented switch.
		     Shown only when the viewer can open more than one. -->
		{#if systems.length > 1}
			<nav aria-label="Admin systems" class="px-3 pt-3">
				<div class="grid gap-0.5 rounded-sm bg-surface-2 p-0.5" style:grid-template-columns="repeat({systems.length}, minmax(0, 1fr))">
					{#each systems as sys (sys.key)}
						{@const on = sys.key === current?.key}
						<a
							href={sys.home}
							title={sys.blurb}
							aria-current={on ? 'true' : undefined}
							class="truncate rounded-sm px-1 py-1.5 text-center text-micro font-semibold transition-colors hover:no-underline {on
								? 'bg-surface text-accent shadow-sm'
								: 'text-muted hover:text-text'}"
						>
							{sys.label}
						</a>
					{/each}
				</div>
			</nav>
		{/if}

		<!-- Mobile: one scrollable pill row. Desktop: the open system's links
		     under group headings. -->
		<nav
			aria-label="{current?.label ?? 'Admin'} sections"
			class="flex gap-1 overflow-x-auto px-3 py-3 md:mt-1 md:flex-col md:gap-0 md:overflow-visible"
		>
			{#each groups as g (g.name)}
				<p class="hidden px-3 pb-1 pt-3 text-micro font-semibold uppercase tracking-wide text-muted md:block">
					{g.name}
				</p>
				{#each g.sections as s (s.href)}
					{@const active = isActive(s.href, s.exact)}
					<a
						href={s.href}
						onpointerenter={() => warm(s.href)}
						onpointerleave={cool}
						onfocus={() => warm(s.href)}
						aria-current={active ? 'page' : undefined}
						class="shrink-0 whitespace-nowrap rounded-sm px-3 py-2 text-small font-semibold transition-colors hover:no-underline md:py-1.5 {active
							? 'bg-accent-soft text-accent'
							: 'text-muted hover:bg-surface-2 hover:text-text'}"
					>
						{s.label}
					</a>
				{/each}
			{/each}
		</nav>

		<div class="hidden px-3 pb-4 md:block">
			<a
				href="/"
				class="inline-block rounded-sm px-3 py-2 text-small text-muted transition-colors hover:text-accent"
				>← View site</a
			>
		</div>
	</aside>

	<div class="min-w-0 flex-1">
		{@render children()}
	</div>
</div>
