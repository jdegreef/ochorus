<script lang="ts">
	import { appNav } from '$lib/appNav.svelte';
	import { ledger } from '$lib/appNavHistory.svelte';
	import { i18n } from '$lib/i18n.svelte';
	import { IS_APP, canShare, share } from '$lib/platform';
	import { SITE_URL } from '$lib/config';
	import { dismissable } from '$lib/actions/dismissable';
	import Icon from '$lib/components/Icon.svelte';

	/**
	 * The installed app's "•••" page menu (app-navigation idea #6): what the
	 * browser's chrome did and an installed app has no other way to do —
	 * Forward, Reload, and the address bar's link (copy it, share it). Mounted
	 * by the root layout only where appNav.enabled; the website in a tab never
	 * loads it.
	 */
	const t = i18n.t;
	let open = $state(false);
	let copied = $state(false);

	/** The page's public address: the website's, even inside the native app
	 *  (whose own origin is capacitor://localhost or https://localhost). */
	function pageUrl(): string {
		const origin = IS_APP ? SITE_URL : location.origin;
		return origin + location.pathname + location.search;
	}

	function forward() {
		open = false;
		history.forward();
	}
	function reload() {
		open = false;
		location.reload();
	}
	async function copyLink() {
		try {
			await navigator.clipboard.writeText(pageUrl());
			copied = true;
			setTimeout(() => {
				copied = false;
				open = false;
			}, 1200);
		} catch {
			open = false;
		}
	}
	async function sharePage() {
		open = false;
		await share({ title: document.title, url: pageUrl() });
	}
</script>

<div class="app-page-menu" use:dismissable={{ open, onDismiss: () => (open = false) }}>
	<button
		class="prefs-btn"
		aria-expanded={open}
		aria-controls={open ? 'app-page-menu' : undefined}
		aria-label={t('nav.pageMenu')}
		title={t('nav.pageMenu')}
		onclick={() => (open = !open)}
	>
		<Icon name="more" size={20} />
	</button>
	{#if open}
		<div
			id="app-page-menu"
			class="account-menu more-group"
			role="group"
			aria-label={t('nav.pageMenu')}
		>
			{#if ledger.canForward}
				<button class="account-item more-item" onclick={forward}>
					<Icon name="chevron-right" size={18} />
					<span class="grow">{t('nav.forward')}</span>
					{#if ledger.forwardLabel}
						<span class="hint"><bdi>{ledger.forwardLabel}</bdi></span>
					{/if}
				</button>
			{/if}
			<button class="account-item more-item" onclick={reload}>
				<svg
					width="18"
					height="18"
					viewBox="0 0 24 24"
					fill="none"
					stroke="currentColor"
					stroke-width="1.8"
					stroke-linecap="round"
					stroke-linejoin="round"
					aria-hidden="true"
				>
					<path d="M20 11a8 8 0 1 0-2.3 5.7" /><path d="M20 4v7h-7" />
				</svg>
				<span class="grow">{t('pwa.refresh')}</span>
			</button>
			<button class="account-item more-item" onclick={copyLink} aria-live="polite">
				{#if copied}<Icon name="check" size={18} />{:else}<svg
						width="18"
						height="18"
						viewBox="0 0 24 24"
						fill="none"
						stroke="currentColor"
						stroke-width="1.8"
						stroke-linecap="round"
						stroke-linejoin="round"
						aria-hidden="true"
					>
						<path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1" /><path
							d="M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"
						/>
					</svg>{/if}
				<span class="grow">{copied ? t('share.linkCopied') : t('share.copyLink')}</span>
			</button>
			{#if canShare()}
				<button class="account-item more-item" onclick={sharePage}>
					<Icon name="share" size={18} />
					<span class="grow">{t('reader.share')}</span>
				</button>
			{/if}
		</div>
	{/if}
</div>

<style>
	/* Not .prefs: the tab bar's phone rule hides that wrapper, and this menu is
	   most needed on a phone. */
	.app-page-menu {
		position: relative;
	}
	.grow {
		flex: 1;
	}
	.hint {
		max-width: 9rem;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		color: var(--muted);
		font-size: var(--fs-small);
	}
</style>
