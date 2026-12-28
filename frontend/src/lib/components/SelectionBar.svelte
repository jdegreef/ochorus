<script lang="ts">
	import Icon from '#lib/components/Icon.svelte';
	import { tick } from 'svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { segmentsFromSelection } from '#lib/rangeMarks.ts';
	import { readerProse } from '#lib/listenText.ts';
	import { HIGHLIGHT_COLORS } from '#lib/reading-schema.ts';
	import { shareQuoteCard } from '#lib/quoteCard.ts';
	import { paragraphUrl } from '#lib/paragraphAnchor.ts';
	import { onBack, share as shareSheet } from '#lib/platform/index.ts';
	import { clampPopoverLeft, HEADER_OFFSET } from '#lib/reading.ts';
	import type { Segment } from '#lib/marks.svelte.ts';
	import { publishHeight } from '#lib/actions/publishHeight.ts';
	import { portal } from '#lib/actions/portal.ts';

	/**
	 * The bar's size before it has ever been drawn — its max-width and two rows.
	 * Only the first placement uses these: the bar is then measured as drawn
	 * (`place`), so a language with longer labels, a row that wraps on a phone,
	 * or a button added later needs no retuning here.
	 */
	const FIRST_WIDTH = 448;
	const FIRST_HEIGHT = 84;
	/** Keep this much clear of either viewport edge. */
	const GUTTER = 12;

	interface Cite {
		author: string;
		book: string;
		chapter: string;
		url: string;
		color?: string;
		year?: number | null;
		ground?: string;
	}

	let {
		container,
		cite,
		language,
		onHighlight,
		onNote,
		highlightColor,
		onDefine,
		onDefineClose,
		onJournal,
		onSuggestEdit
	}: {
		container: HTMLElement | undefined;
		cite: Cite;
		/** The edition's language, so a quote card is set in its own script. */
		language: string;
		/** Toggle/recolour: called with the picked colour key. */
		onHighlight?: (segments: Segment[], color: string) => void;
		onNote?: (segments: Segment[]) => void;
		/** Current highlight colour of the selection, or null if not highlighted. */
		highlightColor?: (segments: Segment[]) => string | null;
		onDefine?: (word: string, top: number, left: number, height: number) => void;
		/** Retire a definition opened for a word the selection has since outgrown. */
		onDefineClose?: () => void;
		/** Start a Notebook note or prayer about the selected passage. */
		onJournal?: (kind: 'note' | 'prayer', quote: string, segments: Segment[]) => void;
		/** Send feedback / suggest an edit on the selected passage. */
		onSuggestEdit?: (quote: string, segments: Segment[]) => void;
	} = $props();
	const t = i18n.t;

	let visible = $state(false);
	let bar = $state<HTMLElement>();
	let top = $state(0);
	let left = $state(0);
	/** Bar sits below the selection when there is no room above it. */
	let below = $state(false);
	let selectedText = $state('');
	let segments = $state<Segment[]>([]);
	let copied = $state(false);
	/** The docked bar's second tier (Copy, the cards, the Notebook, a suggested
	 *  edit) is open. Closed again by each new selection. */
	let moreOpen = $state(false);
	let cardBusy = $state(false);
	/**
	 * Touch screens get the bar docked above the reader's footer instead of
	 * floating over the selection: the phone's own Copy/Look Up menu and the
	 * selection handles sit exactly where a floating bar went, and it covered
	 * the words being selected.
	 */
	/** Decided by the gesture that made the selection (a hybrid device can be
	 *  either); a keyboard selection falls back to the primary pointer. */
	let touch = $state(typeof window !== 'undefined' && window.matchMedia('(pointer: coarse)').matches);
	/** A single word the docked bar offers a definition for (see update), and
	 *  where to open it — kept, because a tap on the button can clear the
	 *  selection before its click lands. */
	let defineWord = $state('');
	let defineAt = { top: 0, left: 0, height: 0 };

	/**
	 * A pointer-driven selection in progress. Its intermediate states are not
	 * what the reader means yet, so the define branch waits for the gesture.
	 */
	let dragging = false;
	let defineTimer: ReturnType<typeof setTimeout>;

	/**
	 * How long a selection with no pointer gesture behind it must hold before a
	 * definition is looked up. Keyboard selection (shift+arrow) has no pointerup
	 * to settle on and would otherwise fire on every two-character state it
	 * passes through.
	 */
	const DEFINE_SETTLE_MS = 250;

	/** The page's address pointed at the paragraph the selection starts in, so
	 *  a copied or shared quote lands on its own words (`#lib/paragraphAnchor`). */
	const quoteUrl = () => paragraphUrl(cite.url, segments[0]?.p);

	function attribution(): string {
		const where = cite.chapter ? `${cite.book}, ${cite.chapter}` : cite.book;
		return `“${selectedText}”\n— ${cite.author}, ${where}\n${quoteUrl()}`;
	}

	/**
	 * `immediate` marks a gesture that has definitively ENDED (a pointerup), so
	 * a double-click or long-press still opens its definition at once. Every
	 * other caller debounces, which is what covers keyboard selection.
	 */
	function update(immediate = false) {
		clearTimeout(defineTimer);
		const sel = window.getSelection();
		const text = sel?.toString().trim() ?? '';
		const inContainer =
			!!sel &&
			sel.rangeCount > 0 &&
			!!container &&
			container.contains(sel.anchorNode) &&
			container.contains(sel.focusNode);

		// A single selected word (double-click) opens the definition popover
		// instead of the action bar — only where a definition can exist: the
		// dictionary is English, so ReaderOverlays passes `onDefine` for English
		// editions alone, and this is Latin-script (accents and all) on top.
		//
		// Anything else — an Arabic word, say — deliberately FALLS THROUGH to the
		// action bar below, which is the part that must work in every language.
		// Routing it here instead would strip it to nothing and show neither.
		const define = inContainer && /^[\p{Script=Latin}\p{M}’'-]{2,}$/u.test(text) ? onDefine : undefined;
		// On a phone a long-press selects one word by default, so opening the
		// dictionary for it made a single word impossible to highlight or copy.
		// There the bar opens as usual and offers the definition as a button.
		defineWord = define && touch ? text : '';
		if (defineWord && sel) {
			const r = sel.getRangeAt(0).getBoundingClientRect();
			defineAt = {
				top: r.bottom + window.scrollY,
				left: r.left + window.scrollX + r.width / 2,
				height: r.height
			};
		}
		if (define && sel && !touch) {
			visible = false;
			// DEFERRED, never immediate. `selectionchange` fires on every
			// intermediate state of a drag, so starting a drag mid-word — inside
			// "**Go**spel" — used to open the dictionary on "Go" and send a lookup
			// for it, mid-gesture, on nearly every selection that begins mid-word.
			// The popover then sat there next to the action bar until the next
			// mousedown, for a word the reader never chose.
			if (dragging) return;
			const rect = sel.getRangeAt(0).getBoundingClientRect();
			const word = text;
			const top = rect.bottom + window.scrollY;
			const left = rect.left + window.scrollX + rect.width / 2;
			if (immediate) define(word, top, left, rect.height);
			else defineTimer = setTimeout(() => define(word, top, left, rect.height), DEFINE_SETTLE_MS);
			return;
		}

		// Past one word now, so retire a definition opened for a word this
		// selection has grown beyond — `update()` used to fall straight through
		// to the action bar and leave it open alongside.
		//
		// Guarded on there BEING a selection: an empty one is a click, possibly
		// into the popover itself, and must not dismiss it.
		if (inContainer && text.length >= 2) onDefineClose?.();

		// Two characters, not four: the old floor silently refused to highlight or
		// share a short quote, and "God", "Amen" and most Arabic words are under
		// it.
		if (!inContainer || text.length < 2) {
			visible = false;
			return;
		}
		if (text !== selectedText || !visible) moreOpen = false;
		selectedText = text;
		segments = segmentsFromSelection(container, sel);
		copied = false;
		visible = true;
		// Docked, CSS places it; floating, it goes by the selection — and again
		// once it is drawn with this selection's buttons, by its real size.
		const rect = sel.getRangeAt(0).getBoundingClientRect();
		if (!touch) {
			place(rect);
			tick().then(() => place(rect));
		} else {
			// Docked over the last lines on screen: lift a selection made there
			// above the bar, or it hides the handles the reader needs to adjust.
			tick().then(() => {
				const barTop = bar?.getBoundingClientRect().top;
				if (barTop !== undefined && rect.bottom > barTop - 8) {
					window.scrollBy({ top: rect.bottom - barTop + 16 });
				}
			});
		}
	}

	/**
	 * Selecting the first line of a chapter used to put the bar above the top of
	 * the page (and behind the sticky chrome). Flip it under the selection when
	 * there isn't room, and keep it inside the viewport horizontally — a
	 * selection near either margin ran half off-screen.
	 */
	function place(rect: DOMRect) {
		const width = bar?.offsetWidth || FIRST_WIDTH;
		const height = bar?.offsetHeight || FIRST_HEIGHT;
		below = rect.top < HEADER_OFFSET + height + 8;
		top = below ? rect.bottom + window.scrollY + 8 : rect.top + window.scrollY - 8;
		left = clampPopoverLeft(rect.left + rect.width / 2 + window.scrollX, width, GUTTER);
	}

	async function copy() {
		try {
			await navigator.clipboard.writeText(attribution());
			copied = true;
		} catch {
			copied = false;
		}
	}

	async function share() {
		const data = { title: cite.book, text: `“${selectedText}” — ${cite.author}`, url: quoteUrl() };
		// The OS sheet (the app's native one, or the browser's); a dismissed
		// sheet does nothing, no sheet at all copies instead.
		if ((await shareSheet(data)) === 'unavailable') {
			await copy();
			// The ✓ is on Copy, which a docked bar keeps behind ⋯: show it.
			if (touch) moreOpen = true;
		}
	}

	/** `postcard` picks the card's second style (`#lib/postcardCard`); the
	 *  plain quote card stays the default the first button makes. */
	async function quoteCard(style: 'quote' | 'postcard' = 'quote') {
		if (cardBusy) return;
		// The quote card is the one artifact built to leave the site, so strip the
		// footnote markers (a `<sup>4</sup>`, an inline `[4]`) the selection carries
		// for the eye. Computed here from the live selection, not captured on every
		// `selectionchange`: it is only ever needed on this tap, and the bar's
		// mousedown-preventDefault keeps the range alive for the click (the same
		// reason `onHighlight` can still read the selection below).
		const sel = window.getSelection();
		if (!sel || sel.rangeCount === 0) return;
		const quote = readerProse(sel.getRangeAt(0).cloneContents());
		if (!quote) return; // a selection of nothing but a marker — no card to make
		cardBusy = true;
		try {
			const card = {
				quote,
				author: cite.author,
				source: cite.chapter ? `${cite.book}, ${cite.chapter}` : cite.book,
				site: 'ochorus.com',
				language
			};
			if (style === 'postcard') {
				// Imported on tap: most readers never send one, so it stays out of
				// the reader's bundle.
				const { sharePostcard } = await import('#lib/postcardCard.ts');
				await sharePostcard({ ...card, color: cite.color, year: cite.year });
			} else {
				await shareQuoteCard({ ...card, ground: cite.ground });
			}
		} catch {
			/* rendering/sharing failed — nothing to surface, the quote is still selected */
		} finally {
			cardBusy = false;
		}
	}

	/** The pointer gesture is over: re-evaluate, which is what actually opens a
	 *  definition for a deliberate double-click or long-press. */
	function settle() {
		if (!dragging) return;
		dragging = false;
		update(true);
	}

	/** Hand the passage to the Notebook — its text cleaned of footnote
	 *  markers, as the quote card does, since it will be quoted back. */
	function journal(kind: 'note' | 'prayer') {
		const sel = window.getSelection();
		const quote = sel && sel.rangeCount ? readerProse(sel.getRangeAt(0).cloneContents()) : selectedText;
		onJournal?.(kind, quote || selectedText, segments);
		sel?.removeAllRanges();
		visible = false;
	}

	/** Send feedback on the selected passage — same quote-cleaning as above. */
	function suggestEdit() {
		const sel = window.getSelection();
		const quote = sel && sel.rangeCount ? readerProse(sel.getRangeAt(0).cloneContents()) : selectedText;
		onSuggestEdit?.(quote || selectedText, segments);
		sel?.removeAllRanges();
		visible = false;
	}

	const activeColor = $derived(
		highlightColor && segments.length > 0 ? highlightColor(segments) : null
	);

	// In the phone app, Android's Back puts the selection down too, like Escape.
	$effect(() => {
		if (!visible) return;
		return onBack(() => {
			window.getSelection()?.removeAllRanges();
			visible = false;
		});
	});
</script>

<svelte:document
	onselectionchange={() => update()}
	onkeydown={(e) => {
		// Escape puts the selection down, like any popup. Stopped here, so the
		// same press doesn't also leave focus mode in the reader underneath.
		if (e.key !== 'Escape' || !visible) return;
		e.stopPropagation();
		window.getSelection()?.removeAllRanges();
		visible = false;
	}}
	onpointerdown={(e) => {
		dragging = true;
		touch = e.pointerType !== 'mouse';
	}}
	onpointerup={settle}
	onpointercancel={settle}
/>

{#snippet copyButton()}
	<button class="selbar-btn" onclick={copy}>
		{copied ? '✓ ' : ''}{t('reader.copyQuote')}
	</button>
{/snippet}
{#snippet cardButtons()}
	<button class="selbar-btn" onclick={() => quoteCard()} disabled={cardBusy}>
		{t('reader.quoteCard')}
	</button>
	<span class="selbar-sep"></span>
	<button class="selbar-btn" onclick={() => quoteCard('postcard')} disabled={cardBusy}>
		{t('reader.postcard')}
	</button>
{/snippet}

{#if visible}
	<!--
	  Pressing a button must not collapse the selection. Without this, mousedown
	  clears the range, the queued `selectionchange` runs `update()`, `visible`
	  goes false, and the button unmounts BEFORE `click` fires — so Copy, Share
	  and the swatches silently did nothing, intermittently, per browser timing.
	  Suppressing the default mousedown behaviour keeps the selection (and the
	  bar) alive long enough for the click to land. Keyboard focus is unaffected:
	  Tab doesn't go through mousedown.
	-->
	<div
		bind:this={bar}
		class="selbar"
		use:portal
		use:publishHeight={'--selbar-h'}
		class:below
		class:docked={touch}
		style={touch ? undefined : `top: ${top}px; left: ${left}px`}
		role="toolbar"
		aria-label={t('a11y.selectionActions')}
		tabindex="-1"
		onmousedown={(e) => e.preventDefault()}
	>
		<span class="selbar-main">
			{#if defineWord}
				<button
					class="selbar-btn"
					onclick={() => {
						onDefine?.(defineWord, defineAt.top, defineAt.left, defineAt.height);
						visible = false;
					}}>{t('reader.definition')}</button
				>
				<span class="selbar-sep"></span>
			{/if}
			<!-- Docked on a phone the bar covers the text, so it keeps to one row:
			     Share, the colours, Note, and ⋯ for the rest. Share and ⋯ are icons,
			     so the row holds on a 320px phone and in the longer languages. -->
			{#if !touch}{@render copyButton()}<span class="selbar-sep"></span>{/if}
			<button
				class="selbar-btn"
				onclick={share}
				aria-label={touch ? t('reader.share') : undefined}
				title={touch ? t('reader.share') : undefined}
				>{#if touch}<Icon name="share" size={18} />{:else}{t('reader.share')}{/if}</button
			>
			{#if !touch}<span class="selbar-sep"></span>{@render cardButtons()}{/if}
			{#if onHighlight && segments.length > 0}
				<span class="selbar-sep"></span>
				<span class="selbar-swatches" role="group" aria-label={t('reader.highlight')}>
					{#each HIGHLIGHT_COLORS as color (color)}
						<button
							class="hl-swatch"
							data-color={color}
							class:active={activeColor === color}
							aria-pressed={activeColor === color}
							aria-label="{t('reader.highlight')}: {t(`reader.hl_${color}`)}"
							title={t(`reader.hl_${color}`)}
							onclick={() => {
								onHighlight(segments, color);
								window.getSelection()?.removeAllRanges();
								visible = false;
							}}
						></button>
					{/each}
				</span>
			{/if}
			{#if onNote && segments.length > 0}
				<span class="selbar-sep"></span>
				<button
					class="selbar-btn selbar-note"
					aria-label={t('reader.note')}
					onclick={() => {
						onNote(segments);
						window.getSelection()?.removeAllRanges();
						visible = false;
					}}
					><span class="selbar-note-label">{t('reader.note')}</span><span class="selbar-note-icon"
						><Icon name="pen" size={18} /></span
					></button
				>
			{/if}
			{#if touch}
				<button
					class="selbar-btn selbar-more"
					aria-expanded={moreOpen}
					aria-controls={moreOpen ? 'selbar-more' : undefined}
					aria-label={t('nav.more')}
					title={t('nav.more')}
					onclick={() => (moreOpen = !moreOpen)}><Icon name="more" size={20} /></button
				>
			{/if}
		</span>
		{#if touch && moreOpen}
			<span class="selbar-row selbar-rest" id="selbar-more">
				{@render copyButton()}
				{@render cardButtons()}
			</span>
		{/if}
		{#if onJournal && segments.length > 0 && (!touch || moreOpen)}
			<!-- A second row: taking the passage into the Notebook. -->
			<span class="selbar-row">
				<button class="selbar-btn" onclick={() => journal('note')}>✎ {t('reader.writeAbout')}</button>
				<span class="selbar-sep"></span>
				<button class="selbar-btn" onclick={() => journal('prayer')}>🙏 {t('reader.prayThis')}</button>
			</span>
		{/if}
		{#if onSuggestEdit && segments.length > 0 && (!touch || moreOpen)}
			<!-- Feedback on the passage — a suggested edit, into the admin queue. -->
			<span class="selbar-row">
				<button class="selbar-btn" onclick={suggestEdit}>{t('reader.suggestEdit')}</button>
			</span>
		{/if}
	</div>
{/if}

<style>
	.selbar {
		position: absolute;
		z-index: var(--z-chrome);
		display: flex;
		align-items: center;
		gap: 0.25rem;
		transform: translate(-50%, -100%);
		max-width: min(28rem, calc(100vw - 1.5rem));
		padding: 0.25rem;
		border-radius: var(--radius-sm);
		background: var(--surface);
		border: 1px solid var(--border);
		box-shadow: var(--shadow-popover);
		white-space: nowrap;
		flex-direction: column;
		align-items: stretch;
		/* Sized by its rows, not by the room between `left` and the container's
		   edge — an absolutely placed box shrinks to that, and the two-row bar
		   would otherwise squeeze its first row out past its own border. */
		width: max-content;
	}
	.selbar-main,
	.selbar-row {
		display: flex;
		align-items: center;
		gap: 0.25rem;
	}
	/* On a phone narrower than the row, wrap it rather than run past the edge. */
	.selbar-main {
		flex-wrap: wrap;
	}
	.selbar-row {
		padding-top: 0.25rem;
		border-top: 1px solid var(--border);
	}
	.selbar-rest {
		flex-wrap: wrap;
	}
	/* Colours a little under the 44px touch size, so the row stays one row. */
	@media (max-width: 379.98px) {
		.docked .hl-swatch {
			width: 2.1rem;
			height: 2.1rem;
		}
	}
	@media (max-width: 359.98px) {
		.docked .hl-swatch {
			width: 1.9rem;
			height: 1.9rem;
		}
	}
	.selbar-more {
		margin-inline-start: auto;
	}
	.selbar-more[aria-expanded='true'] {
		background: var(--surface-2);
	}
	/* The second tier wraps, so a rule between two buttons can end a line. */
	.selbar-rest .selbar-sep {
		display: none;
	}
	.selbar-note-icon {
		display: none;
	}
	/* The smallest phones: Note as its pen, for the same one row. */
	@media (max-width: 359.98px) {
		.docked .selbar-note-label {
			display: none;
		}
		.docked .selbar-note-icon {
			display: inline;
		}
		.docked .selbar-main {
			gap: 0.1rem;
		}
		.docked .selbar-swatches {
			gap: 0.25rem;
			padding: 0 0.1rem;
		}
	}
	/* Flipped under the selection — see `below` in update(). */
	.selbar.below {
		transform: translate(-50%, 0);
	}
	/* Docked above the reader's footer on touch screens (see `touch`). Fixed,
	   not absolute: it stays put while the reader adjusts the selection. */
	.selbar.docked {
		position: fixed;
		inset-inline: 0.75rem;
		/* Clear whichever bottom bar is tallest here — the chapter footer,
		   Listen's bar, the phone tab bar — as the PWA toasts do. */
		bottom: calc(
			max(
				var(--foot-h, 0px),
				var(--listenbar-h, 0px) + env(safe-area-inset-bottom),
				var(--tabbar-h, 0px),
				env(safe-area-inset-bottom)
			) + 0.5rem
		);
		/* Between the insets, not max-content: the floating bar sizes to its
		   rows, but docked it spans the column and its buttons wrap inside it. */
		width: auto;
		/* A tablet or touch laptop is also "touch": don't span its screen. */
		max-width: 32rem;
		margin-inline: auto;
		white-space: normal;
		transform: none;
	}
	.selbar-btn {
		padding: 0.35rem 0.6rem;
		border-radius: 6px;
		font-size: var(--fs-small);
		font-weight: 600;
		color: var(--text);
		cursor: pointer;
	}
	.selbar-btn:hover {
		background: var(--surface-2);
	}
	.selbar-swatches {
		display: flex;
		align-items: center;
		gap: 0.3rem;
		padding: 0 0.35rem;
	}
	.selbar-sep {
		width: 1px;
		align-self: stretch;
		background: var(--border);
	}
	/* .selbar-btn's 44px touch target lives in the global app.css
	   `@media (pointer: coarse)` block (a global selector matches this scoped
	   class by name), beside the other reader controls. */
</style>
