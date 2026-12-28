<script lang="ts">
	import type { Quote } from '#lib/library-public.ts';
	import { quoteHref } from '#lib/library-public.ts';
	import { SITE_URL } from '#lib/config.ts';
	import FavoriteButton from '#lib/components/FavoriteButton.svelte';
	import QuoteText from '#lib/components/QuoteText.svelte';
	import QuoteContext from '#lib/components/QuoteContext.svelte';
	import { sourceProse } from '#lib/quoteSource.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { dismissable } from '#lib/actions/dismissable.ts';
	import { menuShift } from '#lib/menuShift.ts';

	const t = i18n.t;

	// One quotation card: the sentence, the citation that sources it (a link to
	// the exact paragraph), and a copy button that takes the attribution WITH it.
	// Shared by the author page and the theme pages so the card never drifts.
	// `cite` is passed in because it differs by context: on the author page the
	// work is the group heading, so the card need not repeat it; on a theme page
	// the works are mixed, so the citation names the work (see citeLine).
	// `later`: past the first page of a long list on a phone (#lib/phonePager).
	// `featured` sets the quotation larger — the /quotes index's lead line.
	let {
		quote,
		authorName,
		cite,
		featured = false,
		later = false
	}: { quote: Quote; authorName: string; cite: string; featured?: boolean; later?: boolean } = $props();

	// "In context": the paragraph the line was taken from, opened in place.
	// Mounted on first open and then only hidden, so it fetches once.
	let contextOpen = $state(false);
	let contextMounted = $state(false);

	let copied = $state(false);
	let timer: ReturnType<typeof setTimeout>;
	async function copy() {
		// Copy the quotation WITH its citation. The attribution travelling with
		// the text is the whole point — stripping it is how the aggregators ended
		// up publishing these words under nobody's name.
		const cited = `"${quote.text}"\n— ${authorName}, ${sourceProse(quote.source)}\n${SITE_URL}${quoteHref(quote)}`;
		try {
			await navigator.clipboard.writeText(cited);
			copied = true;
			clearTimeout(timer);
			timer = setTimeout(() => (copied = false), 2000);
		} catch {
			// A denied clipboard permission is not worth an error state; the text
			// is on the page and selectable either way.
		}
	}

	// The reader turns a highlighted line into a branded PNG (see SelectionBar);
	// a quotation on this page is the same shareable unit, so it gets the same
	// action. The renderer is pure canvas that also inlines the brand mark, so
	// it is imported on first tap rather than at module load — it has no place in
	// the initial bundle of a page that is mostly read. `cardBusy` guards the
	// gap while it loads and rasterizes. Quotes are English-only, so `language`
	// is left to its Latin default.
	let cardBusy = $state(false);
	// `postcard` is the second style (`#lib/postcardCard`): the stamp wears the
	// book's cover colour. No postmark year here — a quote's source carries none,
	// and the postmark prints only what the data says.
	async function quoteCard(style: 'quote' | 'postcard' = 'quote') {
		if (cardBusy) return;
		cardBusy = true;
		try {
			const card = {
				quote: quote.text,
				author: authorName,
				source: sourceProse(quote.source),
				site: 'ochorus.com'
			};
			if (style === 'postcard') {
				const { sharePostcard } = await import('#lib/postcardCard.ts');
				await sharePostcard({ ...card, color: quote.source.cover_color });
			} else {
				const { shareQuoteCard } = await import('#lib/quoteCard.ts');
				await shareQuoteCard(card);
			}
		} catch {
			// Rendering or sharing failed (or the user dismissed the sheet) — the
			// quotation is still on the page, so there is nothing to surface.
		} finally {
			cardBusy = false;
		}
	}

	// The Share menu, placed from its button so it can't hang off a phone's edge.
	let shareOpen = $state(false);
	let shareRoot = $state<HTMLDivElement>();
	let shareWidth = $state(176);
	let shareShift = $state(0);
	function toggleShare() {
		if (!shareOpen && shareRoot) ({ width: shareWidth, shift: shareShift } = menuShift(shareRoot, 176));
		shareOpen = !shareOpen;
	}
	function shareAs(style: 'quote' | 'postcard') {
		shareOpen = false;
		void quoteCard(style);
	}
</script>

<li class="quote" class:featured class:phone-later={later}>
	<blockquote><QuoteText text={quote.text} /></blockquote>
	<div class="foot">
		<!-- The citation IS the product: an unsourced card is what the aggregators
		     already publish. It links to the paragraph, not just the chapter,
		     using the reader's own `?p=` jump. -->
		<a class="cite eyebrow" href={quoteHref(quote)}>{cite}</a>
		<div class="actions">
			<!-- Save this line to "My Library". A quote is favorited by its own
			     permanent slug, so the saved-quotes shelf can resolve it back to
			     this same card (see resolveQuotes). -->
			<FavoriteButton kind="quote" slug={quote.slug} />
			<button class="tap act" aria-expanded={contextOpen} onclick={() => {
					contextOpen = !contextOpen;
					contextMounted = true;
				}}
				>{contextOpen ? t('quotes.hideContext') : t('quotes.inContext')}</button
			>
			<!-- Text, not a glyph: the icon set has no copy mark, and extending a
			     curated set for a minor affordance is not worth it. -->
			<button class="tap act" onclick={copy}>{copied ? t('quotes.copied') : t('quotes.copy')}</button>
			<!-- The two pictures of the line, behind one Share: side by side with
			     the rest they ran past a phone's row, and Postcard sat alone under
			     it. "Quote card" is the reader's own on a highlight (a branded PNG
			     with the line and its source), Postcard its second style; both
			     reuse the reader's labels. -->
			<div class="share" bind:this={shareRoot} use:dismissable={{ open: shareOpen, onDismiss: () => (shareOpen = false) }}>
				<button
					class="tap act"
					onclick={toggleShare}
					disabled={cardBusy}
					aria-busy={cardBusy}
					aria-expanded={shareOpen}>{t('reader.share')}</button
				>
				{#if shareOpen}
					<div
						class="account-menu share-menu"
						style:width="{shareWidth}px"
						style:left="{shareShift}px"
						role="group"
						aria-label={t('reader.share')}
					>
						<button type="button" class="account-item" onclick={() => shareAs('quote')}>{t('reader.quoteCard')}</button>
						<button type="button" class="account-item" onclick={() => shareAs('postcard')}>{t('reader.postcard')}</button>
					</div>
				{/if}
			</div>
		</div>
	</div>
	{#if contextMounted}
		<div hidden={!contextOpen}><QuoteContext {quote} /></div>
	{/if}
</li>

<style>
	.quote {
		padding: 1.1rem 1.3rem;
		border: 1px solid var(--color-border);
		border-radius: var(--radius-card);
		background: var(--color-surface);
	}
	.quote blockquote {
		margin: 0;
		font-family: var(--font-display, Georgia, serif);
		/* A step up from body: this is the content of the card. A token from the
		   scale, not an invented size (STYLE_GUIDE §2). */
		font-size: var(--fs-h3);
		/* Looser than the 1.3 the scale gives --fs-h3, because that leading is for
		   headings and this is reading prose. */
		line-height: 1.45;
		color: var(--color-text);
	}
	/* The index's lead line: a size up, the one quotation the page opens on. */
	.featured blockquote {
		font-size: var(--fs-h2);
		line-height: 1.35;
	}
	.foot {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		margin-top: 0.7rem;
	}
	.actions {
		display: inline-flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
	}
	.share {
		position: relative;
	}
	/* Physical `left` from the script, in screen pixels — the same in RTL. Two
	   classes, to outrank the unlayered .account-menu. */
	.account-menu.share-menu {
		inset-inline: auto;
		min-width: 0;
	}
	.cite {
		color: var(--color-muted);
		text-decoration: none;
	}
	.cite:hover {
		color: var(--color-accent);
		text-decoration: underline;
	}
	/* Quiet until wanted: the quotation is the content, these are affordances.
	   Shared by Copy and Quote card so the row reads as one set of controls. */
	.act {
		display: inline-flex;
		align-items: center;
		gap: 0.3rem;
		padding: 0.2rem 0.5rem;
		border: 0;
		border-radius: var(--radius-sm);
		background: transparent;
		font-size: var(--fs-small);
		color: var(--color-muted);
		cursor: pointer;
	}
	.act:hover {
		background: var(--color-surface-2);
		color: var(--color-text);
	}
	.act:disabled {
		cursor: default;
	}
	/* A button disabled only to block a second tap while it works must still read
	   as working, not greyed-out — it marks itself `aria-busy`, so only an inertly
	   disabled button fades. Mirrors the `.btn` pattern in app.css (STYLE_GUIDE §6). */
	.act:disabled:not([aria-busy='true']) {
		opacity: 0.5;
	}
</style>
