<script lang="ts">
	import { page } from '$app/state';
	import Icon from '#lib/components/Icon.svelte';
	import type { IconName } from '#lib/components/Icon.svelte';
	import { auth } from '#lib/auth.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { accountHref } from '#lib/accountNav.ts';
	import {
		PRIMARY_NAV,
		SERIES_DEST,
		AUDIENCE_DESTS,
		ENGLISH_HUBS,
		ORIGINALS_DEST,
		AZ_INDEX_DEST,
		BIBLE_NAV
	} from '#lib/contentNav.ts';
	import { holdFlag, TABBAR_FLAG } from '#lib/presenceFlag.ts';
	import { goto } from '$app/navigation';
	import { appNav } from '#lib/appNav.svelte.ts';

	/**
	 * The phone app bar, in thumb reach; the layout decides where it shows.
	 *
	 * Home · Library · (+) · Bookshelf · More. The centre "+" is the feedback
	 * button for a signed-in reader — it replaces the floating FeedbackFab on
	 * phones, which used to sit on top of the "More" tab. Search is not a tab:
	 * the top bar's search pill is always one tap away.
	 */
	const t = i18n.t;
	// <html data-tabbar> while the bar is mounted: the top bar sheds what the
	// bar carries, and --tabbar-h is published (both keyed on it, not on a
	// document-wide :has()). hooks.server bakes it into a prerendered page.
	$effect(() => holdFlag(document.documentElement, TABBAR_FLAG));
	let moreOpen = $state(false);
	let feedbackOpen = $state(false);

	/** Every browse destination counts as "Library" — the tab is the shelf. */
	const LIBRARY = [
		...PRIMARY_NAV,
		SERIES_DEST,
		...AUDIENCE_DESTS,
		...ENGLISH_HUBS,
		ORIGINALS_DEST,
		AZ_INDEX_DEST,
		BIBLE_NAV
	].map((d) => d.href);
	const routeId = $derived(page.route.id ?? '');
	const under = (prefixes: string[]) => prefixes.some((p) => routeId === p || routeId.startsWith(`${p}/`));

	type Tab = { href: string; label: string; icon: IconName; active: boolean; section?: string };
	const LEFT = $derived<Tab[]>([
		{ href: localizeHref('/'), label: t('nav.home'), icon: 'grid', active: routeId === '/' },
		{
			href: localizeHref('/books'),
			label: t('common.library'),
			icon: 'book',
			active: under(LIBRARY),
			section: 'library'
		}
	]);
	const RIGHT = $derived<Tab[]>([
		{
			// The shelf is signed-in only: signed out, the tab opens "create
			// account" with the shelf pitch, as the footer and More sheet do.
			href: accountHref('/favorites', !auth.enabled || !!auth.user, true),
			// A tab-only word: the page's own title ("My bookshelf") ran to four
			// words in several languages and truncated in a quarter of the bar.
			label: t('nav.tabShelf'),
			icon: 'bookmark',
			active: under(['/favorites', '/notebook'])
		}
	]);
	const showFeedback = $derived(auth.enabled && !!auth.user);

	// In the installed app the Library tab returns to the shelf page it was
	// left on (app-navigation idea #5); tapped while in the Library it goes to
	// the Books front, as its href says.
	const inLibrary = $derived(under(LIBRARY));
	$effect(() => {
		if (inLibrary) appNav.rememberSection('library', page.url.pathname + page.url.search);
	});
	function onTab(e: MouseEvent, tab: Tab) {
		if (!tab.section || e.metaKey || e.ctrlKey) return;
		const target = appNav.sectionTarget(tab.section, inLibrary);
		if (!target) return;
		e.preventDefault();
		void goto(target);
	}
</script>

{#snippet tabLink(tab: Tab)}
	<a
		href={tab.href}
		class="tab"
		class:active={tab.active}
		aria-current={tab.active ? 'page' : undefined}
		onclick={(e) => onTab(e, tab)}
	>
		<span class="tab-icon"><Icon name={tab.icon} size={22} /></span>
		<span class="tab-label">{tab.label}</span>
	</a>
{/snippet}

<nav class="tabbar" aria-label={t('nav.tabBar')}>
	{#each LEFT as tab (tab.href)}
		{@render tabLink(tab)}
	{/each}
	{#if showFeedback}
		<span class="tab tab-centre">
			<button
				class="add"
				aria-label={t('feedback.send')}
				title={t('feedback.send')}
				aria-haspopup="dialog"
				onclick={() => (feedbackOpen = true)}
			>
				<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4"
					stroke-linecap="round"><path d="M12 5v14M5 12h14" /></svg>
			</button>
		</span>
	{/if}
	{#each RIGHT as tab (tab.href)}
		{@render tabLink(tab)}
	{/each}
	<button
		class="tab"
		class:active={moreOpen}
		aria-haspopup="dialog"
		aria-expanded={moreOpen}
		onclick={() => (moreOpen = true)}
	>
		<span class="tab-icon"><Icon name="more" size={22} /></span>
		<span class="tab-label">{t('nav.more')}</span>
	</button>
</nav>

<!-- Both sheets load on first open; neither shows until a tap asks. The More
     sheet unmounts with its drawer (DrawerShell renders nothing while closed),
     so mounting it only while open changes nothing on screen. -->
{#if moreOpen}
	{#await import('#lib/components/MoreSheet.svelte') then { default: MoreSheet }}
		<MoreSheet bind:open={moreOpen} />
	{/await}
{/if}
{#if feedbackOpen}
	{#await import('#lib/components/FeedbackDialog.svelte') then { default: FeedbackDialog }}
		<FeedbackDialog source="fab" onClose={() => (feedbackOpen = false)} />
	{/await}
{/if}

<style>
	/* Phones only — upright (narrow), or held sideways (short + touch: no
	   tablet is under 500px tall). The scoped `display` lives in the media
	   query — a `sm:hidden` utility would be out-ranked by it and leak the bar
	   onto desktop. */
	.tabbar {
		display: none;
	}
	@media (max-width: 639.98px), (max-height: 499.98px) and (pointer: coarse) {
		.tabbar {
			position: fixed;
			inset-inline: 0;
			bottom: 0;
			z-index: var(--z-chrome);
			display: flex;
			padding-bottom: env(safe-area-inset-bottom);
			border-top: 1px solid var(--border);
			background: var(--surface);
			/* Slides away while a page's read bar takes its place (ReadBar). */
			transition: transform var(--duration-base) ease;
		}
		/* Published for fixed bottom UI (the PWA toasts, the layout's clearance)
		   so nothing sits underneath the bar. */
		:global(:root[data-tabbar]) {
			/* .tab's min-height + the 1px top border + the home-indicator strip. */
			--tabbar-h: calc(3.6rem + 1px + env(safe-area-inset-bottom));
		}
	}
	.tab {
		flex: 1 1 0;
		min-width: 0;
		min-height: 3.6rem;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 0.15rem;
		color: var(--muted);
		text-decoration: none;
	}
	.tab:hover {
		color: var(--text);
		text-decoration: none;
	}
	.tab-icon {
		width: 3.5rem;
		height: 1.9rem;
		display: flex;
		align-items: center;
		justify-content: center;
		border-radius: var(--radius-pill);
	}
	.tab-label {
		max-width: 100%;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		/* micro, which the phone scale sets at 12px: a tab bar's labels are
		   read at a glance, and a quarter of the width can't take 13px. */
		font-size: var(--fs-micro);
		font-weight: 600;
	}
	.tab.active {
		color: var(--accent);
	}
	.tab.active .tab-icon {
		background: var(--accent-soft);
		/* Never the soft fill alone (STYLE_GUIDE §5): the accent ring. */
		box-shadow: inset 0 0 0 var(--selected-edge) var(--accent);
	}

	/* The centre "+" — the same round accent button the floating FeedbackFab
	   was, lifted a little proud of the bar so it reads as the primary action. */
	.add {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 3.25rem;
		height: 3.25rem;
		margin-top: -1.1rem;
		border-radius: var(--radius-pill);
		border: 1px solid var(--accent-soft-border);
		background: var(--accent);
		color: var(--accent-contrast);
		box-shadow: var(--shadow-popover);
		cursor: pointer;
		transition:
			transform 0.15s ease,
			filter 0.15s ease;
	}
	.add:hover {
		filter: brightness(1.06);
	}
	.add:active {
		transform: scale(0.96);
	}
	.add:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 3px;
	}
	.add svg {
		width: 1.5rem;
		height: 1.5rem;
	}
	/* Sideways: a compact bar, icon beside label, so it takes 48px of a
	   ~390px-tall screen rather than 58. The notch side gets its inset. */
	@media (max-height: 499.98px) and (pointer: coarse) and (min-width: 640px) {
		.tabbar {
			padding-inline: env(safe-area-inset-left) env(safe-area-inset-right);
		}
		:global(:root[data-tabbar]) {
			--tabbar-h: calc(3rem + 1px + env(safe-area-inset-bottom));
		}
		.tab {
			min-height: 3rem;
			flex-direction: row;
			gap: 0.4rem;
		}
		.tab-icon {
			width: auto;
			height: auto;
			padding: 0.3rem 0.5rem;
		}
		.tab-label {
			font-size: var(--fs-small);
		}
		.add {
			width: 2.5rem;
			height: 2.5rem;
			margin-top: 0;
		}
	}
	@media (prefers-reduced-motion: reduce) {
		.add {
			transition: none;
		}
	}
</style>
