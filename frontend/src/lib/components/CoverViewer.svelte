<script lang="ts">
	import { focusTrap } from '#lib/actions/focusTrap.ts';
	import { portal } from '#lib/actions/portal.ts';
	import type { CoverFace } from '#lib/library-public.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import BookCover from './BookCover.svelte';

	/**
	 * A book's cover, whole and as large as the screen allows, so the small
	 * type on it — a byline, a subtitle, a series line — can be read. Opened by
	 * tapping the cover on the book page.
	 *
	 * The cover is drawn by `BookCover` itself, `full`: one component decides
	 * what a cover is, so this view cannot drift from the one on the page. Its
	 * type is live text sized in container units, so a drawn cover is sharp at
	 * any size; a designed raster is its own file, the largest there is.
	 *
	 * A lightbox, not `ModalShell`: there is no draft here to lose, so a tap on
	 * the dark ground around the cover closes it, as a reader expects of a
	 * picture viewer. Escape closes it too, focus moves to Close on open and
	 * returns to the cover on close (`focusTrap`).
	 */
	let {
		book,
		onClose,
		onSeePainting
	}: {
		book: CoverFace;
		onClose: () => void;
		/** Where the cover is set over a credited painting: the way on to it
		 *  (`PaintingSheet`), which shows the picture without the type. */
		onSeePainting?: () => void;
	} = $props();
	const t = i18n.t;
</script>

<!-- The ground's click closes; a click on the cover or the buttons lands on
     their own elements first and is not the ground's. Keyboard users have
     Escape and the Close button, so the ground needs no key handler. -->
<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
<div
	class="cover-viewer"
	use:portal
	role="dialog"
	tabindex="-1"
	aria-modal="true"
	aria-label="{t('a11y.coverOf')} {book.title}"
	use:focusTrap={{ onEscape: onClose, initialFocus: '.cover-viewer-close' }}
	onclick={(e) => {
		if (e.target === e.currentTarget) onClose();
	}}
>
	<div class="cover-viewer-cover">
		<BookCover {book} full byline />
	</div>
	<div class="cover-viewer-actions">
		{#if onSeePainting}
			<button type="button" class="btn btn-sm cover-viewer-btn" onclick={onSeePainting}>
				{t('book.seePainting')}
			</button>
		{/if}
		<button type="button" class="btn btn-sm cover-viewer-btn cover-viewer-close" onclick={onClose}>
			{t('about.close')}
		</button>
	</div>
</div>

<style>
	/* hex-ok-file: a picture viewer's ground is dark in every theme, so the
	   cover's own colours are what the eye reads — like a photo viewer. */
	.cover-viewer {
		position: fixed;
		inset: 0;
		z-index: var(--z-modal);
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 1rem;
		padding: max(1rem, env(safe-area-inset-top)) 1rem max(1rem, env(safe-area-inset-bottom));
		background: rgb(0 0 0 / 0.92);
		cursor: zoom-out;
		overscroll-behavior: contain;
	}
	/* As large as the screen allows at 3:4, leaving room for the buttons
	   (~2.25rem + the gap) — and no larger than 40rem, past which a 600px
	   cover file is only being stretched. */
	.cover-viewer-cover {
		width: min(100%, calc((100dvh - 6rem) * 0.75), 40rem);
		cursor: default;
	}
	.cover-viewer-actions {
		display: flex;
		gap: 0.5rem;
		cursor: default;
	}
	/* Light on the dark ground: the theme's button ink is for the page. */
	.cover-viewer-btn {
		border: 1px solid rgb(255 255 255 / 0.4);
		background: rgb(255 255 255 / 0.12);
		color: #fff;
	}
	.cover-viewer-btn:hover {
		background: rgb(255 255 255 / 0.22);
	}
	.cover-viewer-btn:focus-visible {
		outline: 2px solid #fff;
		outline-offset: 2px;
	}
</style>
