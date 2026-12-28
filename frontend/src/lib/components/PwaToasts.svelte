<script lang="ts">
	import { publishHeight } from '#lib/actions/publishHeight.ts';
	import { pwa } from '#lib/pwa.svelte.ts';
	import { storageHealth } from '#lib/storageHealth.svelte.ts';
	import { undo } from '#lib/undo.svelte.ts';
	import { midBook } from '#lib/midBook.svelte.ts';
	import FavoriteButton from '#lib/components/FavoriteButton.svelte';
	import Icon from '#lib/components/Icon.svelte';
	import { page } from '$app/state';
	import { install } from '#lib/install.svelte.ts';
	import { chromeIntentUrl } from '#lib/installPrompt.ts';
	import { isReaderRoute } from '#lib/readerRoutes.ts';
	import { readerUi } from '#lib/readerUi.svelte.ts';
	import { signupNudge } from '#lib/signupNudge.svelte.ts';
	import { seenOnView } from '#lib/signupSource.ts';
	import { openFrom } from '#lib/signInSheet.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { getLang } from '#lib/lang.svelte.ts';

	const t = i18n.t;
	// Never over the text being read: the install offer waits for a page that
	// isn't the reader (see #lib/installPrompt for when it's offered at all).
	const showInstall = $derived(install.offer && !readerUi.focus && !isReaderRoute(page.route.id));
	const chromeHref = $derived(
		showInstall && install.platform === 'inapp-android' ? chromeIntentUrl(page.url.href) : null
	);
	$effect(() => {
		if (showInstall) install.shown();
	});
</script>

<!-- Fixed, unobtrusive stack in the bottom-right. Layered above the reader. -->
<div class="pwa-stack" aria-live="polite">
	{#if !pwa.online}
		<div class="pwa-pill pwa-offline">
			<span class="pwa-dot"></span>
			{t('pwa.offline')}
		</div>
	{/if}

	<!-- Auto-dismissed after a beat: purely informational, unlike the update and
	     storage toasts below, which ask the reader to do something. -->
	{#if pwa.offlineReady}
		<div class="pwa-toast">
			<span>{t('pwa.ready')}</span>
			<button class="pwa-link" onclick={() => pwa.dismissOfflineReady()}>{t('pwa.dismiss')}</button>
		</div>
	{/if}

	{#if pwa.updateReady}
		<div class="pwa-toast pwa-update">
			<span>{t('pwa.updateReady')}</span>
			<button class="btn btn-sm btn-primary" onclick={() => pwa.applyUpdate()}>{t('pwa.refresh')}</button>
		</div>
	{/if}

	<!-- "Removed · Undo" — a removed highlight, note or bookmark, for a few
	     seconds (see #lib/undo). Same stack, same styles: it is one more short
	     message that asks for one tap. An `inline` offer is drawn by the modal
	     that made it instead (the stack's aria-live already announces the rest). -->
	{#if undo.current && !undo.current.inline}
		<div class="pwa-toast">
			<span
				>{t(
					undo.current.kind === 'finished'
						? 'undo.finished'
						: undo.current.kind === 'moved'
							? 'undo.moved'
							: undo.current.kind === 'note'
							? 'undo.noteCleared'
							: 'undo.removed'
				)}</span
			>
			<button class="btn btn-sm btn-primary" onclick={() => undo.act()}>{t('undo.action')}</button>
			<button class="pwa-link" onclick={() => undo.dismiss()}>{t('pwa.dismiss')}</button>
		</div>
	{/if}

	<!-- A one-line sign-up suggestion after the reader saved something an
	     account would keep (see #lib/signupNudge). Signed-out readers only. -->
	{#if signupNudge.current}
		{@const n = signupNudge.current}
		<div class="pwa-toast nudge">
			<span>
				{n.n == null ? t(n.textKey) : t(n.textKey).replace('%n%', new Intl.NumberFormat(getLang()).format(n.n))}
				<a href={n.href} class="nudge-link" use:seenOnView={n.source} onclick={(e) => {
						// Read before dismissing: `n` is derived from the slot dismiss empties.
						const source = n.source;
						signupNudge.dismiss();
						openFrom(e, source);
					}}>{t(n.linkKey)}</a
				>
			</span>
			<button class="pwa-link" onclick={() => signupNudge.dismiss()}>{t('pwa.dismiss')}</button>
		</div>
	{/if}

	<!-- Landed mid-book (see #lib/midBook): where you are, the way to the
	     beginning, and a Save. -->
	{#if midBook.current}
		{@const w = midBook.current}
		<div class="pwa-toast midbook" role="region" aria-label={w.bookTitle} use:publishHeight={'--midbook-h'}>
			<span class="text-small">
				{t('midBook.where')
					.replace('%n%', String(w.order))
					.replace('%author%', () => w.author)
					.replace('%title%', () => w.bookTitle)}
			</span>
			<div class="midbook-actions">
				<a class="btn btn-sm btn-primary" href={w.firstHref} onclick={() => midBook.clear()}>{t('midBook.fromStart')}</a>
				<!-- On a phone the card keeps to one action and a close: the
				     bar's back button already opens the book's page (About, Save),
				     and the full card sat on a fifth of the chapter's first screen
				     (phone review 2026-12-18). -->
				<a class="btn btn-sm btn-ghost midbook-extra" href={w.bookHref} onclick={() => midBook.clear()}
					>{t('midBook.aboutBook')}</a
				>
				<span class="midbook-extra"><FavoriteButton kind="book" slug={w.slug} /></span>
				<button class="pwa-link midbook-extra" onclick={() => midBook.dismiss()}>{t('pwa.dismiss')}</button>
				<button
					class="midbook-close"
					onclick={() => midBook.dismiss()}
					aria-label={t('pwa.dismiss')}
					title={t('pwa.dismiss')}><Icon name="close" size={18} /></button
				>
			</div>
		</div>
	{/if}

	<!-- Add to home screen (see #lib/install). Native: the browser's own
	     dialog. iPhone Safari: the two taps. In another app's browser: open
	     the page in the real browser first. -->
	{#if showInstall}
		<div class="pwa-toast install" role="region" aria-label={t('install.title')}>
			<div class="install-text">
				<b>{t('install.title')}</b>
				<span class="text-small text-muted">
					{install.platform === 'ios'
						? t('install.iosSteps')
						: install.platform === 'inapp-android'
							? t('install.inappAndroid')
							: install.platform === 'inapp-ios'
								? t('install.inappIos')
								: t('install.body')}
				</span>
			</div>
			<div class="install-actions">
				{#if install.platform === 'native'}
					<button class="btn btn-sm btn-primary" onclick={() => install.install()}>{t('install.button')}</button>
					<button class="pwa-link" onclick={() => install.later()}>{t('install.later')}</button>
				{:else if chromeHref}
					<a class="btn btn-sm btn-primary" href={chromeHref} onclick={() => install.later('open_browser')}
						>{t('install.openChrome')}</a
					>
					<button class="pwa-link" onclick={() => install.later()}>{t('install.later')}</button>
				{:else}
					<!-- iPhone steps / open in Safari: nothing to tap here but "done". -->
					<button class="btn btn-sm btn-primary" onclick={() => install.later('done')}>{t('install.gotIt')}</button>
					<button class="pwa-link" onclick={() => install.later()}>{t('install.later')}</button>
				{/if}
			</div>
		</div>
	{/if}

	{#if storageHealth.writeFailed}
		<div class="pwa-toast" role="alert">
			<span>{t('storage.saveFailed')}</span>
			<button class="pwa-link" onclick={() => storageHealth.acknowledge()}>{t('pwa.dismiss')}</button>
		</div>
	{/if}
</div>

<style>
	.pwa-stack {
		position: fixed;
		inset-inline-end: 1rem;
		/* Clear the audio player when one is up (it publishes --listenbar-h) and
		   the home-indicator strip below it. Listening offline used to put the
		   "reading from your device" pill straight over the transport controls.
		   The phone tab bar (--tabbar-h, safe area included) never shows with the
		   Listen bar, so clear whichever is up — plus any bar docked ON TOP of
		   that, which publishes its height as --dockbar-h (use:publishHeight;
		   ReadBar, the book and plan pages' phone read bar), whose button the pill
		   would cover. The reader's own bottom bar (--foot-h, safe area included)
		   counts too: the welcome card sat on its Previous, Aa and Next. */
		bottom: calc(
			1rem +
				max(
					env(safe-area-inset-bottom) + var(--listenbar-h, 0px),
					var(--tabbar-h, 0px),
					var(--foot-h, 0px)
				) + var(--dockbar-h, 0px) + var(--selbar-clear, 0px) + var(--midbook-clear, 0px)
		);
		z-index: var(--z-toast);
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		gap: 0.5rem;
		pointer-events: none;
	}
	/* On touch a selection's bar docks just above the reader's bottom bar, where
	   the stack now sits: stand on top of it, not over its buttons. */
	:global(body:has(.selbar.docked)) .pwa-stack {
		--selbar-clear: calc(var(--selbar-h, 0px) + 0.5rem);
	}
	.pwa-pill,
	.pwa-toast {
		pointer-events: auto;
		display: flex;
		align-items: center;
		gap: 0.6rem;
		border-radius: var(--radius-pill);
		border: 1px solid var(--border);
		background: var(--surface);
		padding: 0.5rem 0.9rem;
		font-size: var(--fs-small);
		color: var(--text);
		box-shadow: var(--shadow-popover);
	}
	.pwa-toast {
		border-radius: var(--radius-card);
	}
	.pwa-offline {
		color: var(--muted);
	}
	.pwa-dot {
		width: 0.5rem;
		height: 0.5rem;
		border-radius: var(--radius-pill);
		background: var(--muted);
	}
	/* From sm one slim bar along the foot of the window: as a card in the
	   corner it lay over the last lines of the page being read. */
	.midbook {
		position: fixed;
		inset-inline: 0;
		bottom: calc(max(env(safe-area-inset-bottom) + var(--listenbar-h, 0px), var(--foot-h, 0px)));
		justify-content: center;
		gap: 1rem;
		padding-block: 0.3rem;
		/* Clear of a notch, on a phone held sideways. */
		padding-inline: max(0.9rem, env(safe-area-inset-left)) max(0.9rem, env(safe-area-inset-right));
		border-width: 1px 0 0;
		border-radius: 0;
		box-shadow: none;
	}
	/* Any other message stands on top of it. */
	.pwa-stack:has(.midbook) {
		--midbook-clear: var(--midbook-h, 0px);
	}
	.midbook-actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
	}
	.midbook-close {
		display: none;
	}
	/* Below a laptop's width the bar keeps to one line: one action and a close,
	   as on a phone. */
	@media (max-width: 1023.98px) {
		.midbook-extra {
			display: none;
		}
		.midbook-close {
			display: inline-grid;
			place-items: center;
			width: 2.75rem;
			height: 2.75rem;
			margin-inline-end: -0.6rem;
			color: var(--muted);
		}
	}
	@media (max-width: 639.98px) {
		.pwa-stack:has(.midbook) {
			--midbook-clear: 0px;
		}
		.midbook {
			position: static;
			flex-direction: column;
			align-items: stretch;
			gap: 0.25rem;
			max-width: min(24rem, calc(100vw - 2rem));
			padding-block: 0.4rem;
			padding-inline: 0.9rem;
			border-width: 1px;
			border-radius: var(--radius-card);
			box-shadow: var(--shadow-popover);
		}
		.midbook-actions {
			flex-wrap: nowrap;
			justify-content: space-between;
		}
	}
	/* A drawer or sheet (the reader's Contents, Text settings) owns the screen:
	   the card would otherwise sit on top of its list. So does a verse, a
	   definition or a selection's bar the reader has just asked for. */
	:global(body:has(.drawer-panel, .scripture-pop, .define-pop, .selbar)) .midbook {
		display: none;
	}
	.install {
		flex-direction: column;
		align-items: stretch;
		max-width: min(22rem, calc(100vw - 2rem));
	}
	.install-text {
		display: flex;
		flex-direction: column;
		gap: 0.15rem;
	}
	.install-actions {
		display: flex;
		align-items: center;
		gap: 0.75rem;
	}
	.nudge {
		max-width: min(24rem, calc(100vw - 2rem));
	}
	.nudge-link {
		font-weight: 600;
		color: var(--accent);
	}
	.pwa-link {
		color: var(--muted);
		text-decoration: underline;
		font-size: var(--fs-small);
	}
</style>
