<script lang="ts">
	// #lib/href, not the raw Paraglide runtime: a non-final detail crumb (the
	// reader's book link) must get its trailing slash or it falls through to the
	// SPA shell instead of the prerendered page. Index-page crumbs are left
	// unslashed by that helper, so nothing else changes.
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { appNav } from '#lib/appNav.svelte.ts';

	// A visible breadcrumb trail for detail pages — the on-page counterpart of
	// the JSON-LD BreadcrumbList in the head (see seo.ts breadcrumb()), so the
	// two describe the same path. Items run from the site root; the LAST item is
	// the current page, rendered as plain text with aria-current rather than a
	// link. Hrefs are unlocalized app paths — localizeHref adds the locale prefix.
	let { items }: { items: { name: string; href: string }[] } = $props();
	const t = i18n.t;

	// The trail's parent is where the installed app's Back button goes when
	// there is no history to step back through (a shared link, a notification).
	$effect(() => {
		const p = items.at(-2);
		const parent = p ? { href: localizeHref(p.href), name: p.name } : null;
		appNav.parent = parent;
		// Only clear what this trail set: the next page's trail may already be up.
		return () => {
			if (appNav.parent === parent) appNav.parent = null;
		};
	});
</script>

<!-- A list, so a screen reader announces "list, N items" and each crumb's
     place in the trail. -->
<nav class="mb-5 text-small text-muted" aria-label={t('a11y.breadcrumb')}>
	<ol class="flex flex-wrap items-center gap-1.5">
		{#each items as item, i (item.href)}
			{#if i < items.length - 1}
				<li class="flex items-center gap-1.5">
					<!-- 24px tall to the finger (WCAG 2.2 target size), the line unchanged:
					     the padding is taken back by the margin; touch screens get more. -->
					<a href={localizeHref(item.href)} class="crumb -my-1 py-1 hover:text-text">
						<bdi>{item.name}</bdi>
					</a>
					<!-- No flip: › is a bidi-mirrored character, drawn as ‹ in RTL already. -->
					<span aria-hidden="true">›</span>
				</li>
			{:else}
				<li class="flex min-w-0">
					<span class="truncate text-text" aria-current="page"><bdi>{item.name}</bdi></span>
				</li>
			{/if}
		{/each}
	</ol>
</nav>

<style>
	/* A finger-sized target on touch screens, without moving the trail: an
	   invisible hit area around each crumb (the nav buttons' pattern). */
	@media (pointer: coarse) {
		.crumb {
			position: relative;
		}
		.crumb::after {
			content: '';
			position: absolute;
			inset: -0.8rem -0.3rem;
		}
	}
</style>
