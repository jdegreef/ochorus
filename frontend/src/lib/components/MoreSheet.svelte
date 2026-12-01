<script lang="ts">
	import { page } from '$app/stores';
	import DrawerShell from '$lib/components/DrawerShell.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import { i18n } from '$lib/i18n.svelte';
	import { localizeHref } from '$lib/href';
	import { auth } from '$lib/auth.svelte';
	import { lang, localeName } from '$lib/lang.svelte';
	import { loginHref, withSignup } from '$lib/loginHref';
	import { seenOnView, withSource } from '$lib/signupSource';
	import { openFrom } from '$lib/signInSheet.svelte';
	import { PRIMARY_NAV, BIBLE_NAV, ORIGINALS_DEST, hubDests, newFaithDests, primaryNav } from '$lib/contentNav';
	import { AUDIENCE_HUBS } from '$lib/audienceHub';
	import { ACCOUNT_NAV } from '$lib/accountNav';
	import { theme, THEME_OPTIONS } from '$lib/theme.svelte';
	import { FOR_EYEBROW } from '$lib/forLinks';
	import { promoLocale } from '$lib/forPromos';

	/**
	 * The phone tab bar's "More": what the top nav's hamburger, gear and sign-in
	 * button hold on wider screens, in one bottom sheet (the gear's theme
	 * switch included — phones never show the gear). Every list comes from
	 * the source the footer uses, so the two can't drift. (A signed-in reader's
	 * avatar menu — sign out, admin, feedback — stays in the top bar.)
	 */
	let { open = $bindable(false) }: { open?: boolean } = $props();
	const t = i18n.t;
	/** The "Ochorus for …" pages, where they are written (English, French). */
	const forLoc = $derived(promoLocale(lang.current));

	const signIn = $derived(
		withSource(localizeHref(loginHref($page.url.pathname, $page.url.search)), 'menu')
	);

	// The hub row: the Bible where its books have shipped, then the English-only
	// hubs (`contentNav.hubDests`). The Bible is a primary section on the wider
	// menus (`primaryNav`), but here it stays in this row, labelled in full ("The
	// Bible"): the Explore grid above is two across, and an odd ninth tile would
	// end it on a lone one. Two across for an even count and three for an odd
	// one, so no row ends on a lone tile; a single tile takes the row.
	const hubTiles = $derived(
		// Gated by `primaryNav`, the one list the other menus read, so the sheet
		// offers the Bible exactly where they do.
		[
			...(primaryNav(lang.current).includes(BIBLE_NAV) ? [{ href: BIBLE_NAV.href, labelKey: 'nav.bible' }] : []),
			...hubDests(lang.current),
			...newFaithDests(lang.current)
		].map(
			(d) => ({ href: localizeHref(d.href), labelKey: d.labelKey })
		)
	);

	/** Every link in the sheet navigates, so any link tap closes it — one
	 *  handler rather than one per link that a new row could forget. */
	function closeOnLink(e: MouseEvent) {
		if ((e.target as Element).closest('a')) open = false;
	}
</script>

<DrawerShell bind:open title={t('nav.more')} placement="bottom">
	<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
	<div class="more-body" onclick={closeOnLink}>
		{#if auth.enabled && !auth.user}
			<!-- The site's account-band copy (see AccountCta), plus sign-in: the
			     top bar's Sign in button is hidden where this sheet exists. -->
			<div class="more-card">
				<p class="text-h3 text-text">{t('home.signupTitle')}</p>
				<p class="mt-1 text-small text-muted">{t('login.syncNote')}</p>
				<div class="mt-3 grid grid-cols-2 gap-2">
					<a href={signIn} class="btn btn-primary">{t('account.signIn')}</a>
					<a
						href={withSignup(signIn)}
						class="btn btn-ghost"
						use:seenOnView={'menu'}
						onclick={(e) => openFrom(e, 'menu')}
					>{t('login.createAccountBtn')}</a>
				</div>
			</div>
		{/if}

		<h3 class="more-heading" id="more-theme">{t('nav.theme')}</h3>
		<div class="seg more-theme" role="group" aria-labelledby="more-theme">
			{#each THEME_OPTIONS as o (o.v)}
				<button
					class:active={theme.preference === o.v}
					aria-pressed={theme.preference === o.v}
					onclick={() => theme.set(o.v)}>{t(o.k)}</button
				>
			{/each}
		</div>

		<h3 class="more-heading">{t('footer.explore')}</h3>
		<div class="grid grid-cols-2 gap-2">
			{#each PRIMARY_NAV as d (d.href)}
				<a href={localizeHref(d.href)} class="more-tile" data-section={d.section}><Icon name={d.icon} size={20} />{t(d.labelKey)}</a>
			{/each}
			<a href={localizeHref(ORIGINALS_DEST.href)} class="more-tile" data-section="originals"
				><Icon name="sparkle" size={20} />{t(ORIGINALS_DEST.labelKey)}</a
			>
			{#each AUDIENCE_HUBS as h (h.href)}
				<a href={localizeHref(h.href)} class="more-tile"
					><Icon name={h.icon} size={20} />{t(h.labelKey)}</a
				>
			{/each}
		</div>
		{#if hubTiles.length}
			<div class="mt-2 grid gap-2" class:grid-cols-2={hubTiles.length % 2 === 0} class:grid-cols-3={hubTiles.length > 1 && hubTiles.length % 2 === 1}>
				{#each hubTiles as d (d.href)}
					<a href={d.href} class="more-tile justify-center">{t(d.labelKey)}</a>
				{/each}
			</div>
		{/if}

		<h3 class="more-heading">{t('account.title')}</h3>
		<!-- Straight to each page, signed in or out — they all work signed out
		     (device-local first), and the tab bar's Bookshelf goes straight there
		     too. The footer's login detour is its sign-up funnel, not a gate. -->
		{#each ACCOUNT_NAV as d (d.path)}
			<a href={localizeHref(d.path)} class="more-row"
				><Icon name={d.icon} size={20} /><span>{t(d.labelKey)}</span></a
			>
		{/each}
		<!-- The Language picker lives in Settings → Reading. -->
		<a href="{localizeHref('/settings')}?section=reading" class="more-row"
			><Icon name="compass" size={20} /><span>{t('nav.language')}</span><span class="more-value"
				>{localeName(lang.current)}</span
			></a
		>

		<div class="mt-3 flex gap-5">
			<a href={localizeHref('/about')} class="more-link">{t('nav.about')}</a>
			<a href={localizeHref('/contact')} class="more-link">{t('nav.contact')}</a>
			{#if forLoc}<a href={localizeHref('/for')} class="more-link">{FOR_EYEBROW[forLoc]}…</a>{/if}
		</div>
	</div>
</DrawerShell>

<style>
	/* Full width, four equal cells; a long label (sw, lg) wraps inside its
	   cell rather than being clipped by .seg's overflow. */
	.more-theme button {
		flex: 1 1 0;
		min-width: 0;
		min-height: 2.75rem;
		white-space: normal;
		font-size: var(--fs-body);
	}
	.more-card {
		margin-bottom: 0.5rem;
		padding: 1rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-card);
		background: var(--surface-2);
	}
	.more-heading {
		margin: 1.25rem 0 0.5rem;
		font-size: var(--fs-small);
		font-weight: 600;
		color: var(--muted);
	}
	.more-tile {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		min-height: 3rem;
		padding-inline: 0.8rem;
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		font-size: var(--fs-body);
		color: var(--text);
		text-decoration: none;
	}
	/* Each destination's icon wears its section hue (app.css, data-section);
	   the language tiles below carry no section and keep the accent. */
	.more-tile :global(svg) {
		color: var(--section-hue, var(--accent));
		flex-shrink: 0;
	}
	.more-row {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		min-height: 3rem;
		border-bottom: 1px solid var(--border);
		font-size: var(--fs-body);
		color: var(--text);
		text-decoration: none;
	}
	.more-row :global(svg) {
		color: var(--muted);
	}
	.more-value {
		margin-inline-start: auto;
		color: var(--muted);
	}
	.more-link {
		min-height: 2.75rem;
		display: inline-flex;
		align-items: center;
		font-size: var(--fs-small);
		color: var(--muted);
	}
	.more-tile:hover,
	.more-row:hover {
		text-decoration: none;
		background: var(--surface-2);
	}
</style>
