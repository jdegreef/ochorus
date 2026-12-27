<script lang="ts">
	import type { PlatePortrait } from '#lib/portraits.ts';
	import { assetSrcset, assetUrl } from '#lib/assetUrl.ts';
	import {
		channels,
		coverGradient,
		coverSrcset,
		coverThumbSrcset,
		isArtCover,
		isPlateCover,
		relativeLuminance
	} from '#lib/coverArt.ts';
	import { bylineEchoesTitle, isLongTitle, titleFit } from '#lib/coverCardMarkup.ts';
	import { coverSubtitle, coverTitle, editionOf, phrases } from '#lib/coverTitle.ts';
	import { longestWordEm } from '#lib/titleFit.ts';
	import { editionKind } from '#lib/edition.ts';
	import { coverLayoutFor, groundQuery, inkDarkFor, typeTopFor } from '#lib/coverLayouts.ts';
	import { framedBar, groundBar } from '#lib/groundBars.ts';
	import { scrimStrength } from '#lib/coverScrim.ts';
	import { groundLift } from '#lib/coverLift.ts';
	import { medallionFor } from '#lib/coverMedallions.ts';
	import {
		coverStyleFor,
		coverVolume,
		matteFor,
		photoFadeFor,
		scriptOf,
		scrimTintFor,
		siteMarkFor,
		smallCapsFor,
		verticalTitleFor
	} from '#lib/coverStyles.ts';
	import { contentLang } from '#lib/reading.ts';
	import { eraOf } from '#lib/eras.ts';
	// The cover's whole drawing, in the one file that also feeds the share-card
	// script (see its header). Global rather than scoped, like app.css's other
	// component classes, and namespaced under `.cover-*` so it cannot collide.
	import './cover-type.css';
	import type { CoverFace } from '#lib/library-public.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { hydrateSrc, type ImgSource } from '#lib/hydrateSrc.ts';
	import BrandMark from './BrandMark.svelte';

	const t = i18n.t;

	/**
	 * A book's cover: a committed GROUND — a painting, or the plate drawn from
	 * the book's own colour — with the book's type set over it here. The box
	 * keeps a fixed 3:4 aspect so nothing shifts while a lazy image loads.
	 *
	 * THE TYPE IS DRAWN HERE, FOR EVERY TIER. It used to be drawn here only over
	 * `covers/art/` paintings; a generated plate arrived from `covers.py` with
	 * its words already in the file, and this component had a hand-built SVG
	 * replica of that plate for the rare book carrying no file at all.
	 *
	 * Two implementations of one drawing is a promise nobody could keep, and it
	 * wasn't kept: the replica had its own type ramp (58/46 against the
	 * generator's 60/50/42/34), its own wrap budget, line height, title centre,
	 * rule offset and gradient angle, no vignette at all, and — worse than any
	 * measurement — no RTL, no per-script font stacks and no script scaling, so
	 * an Arabic book's fallback came out in Georgia, set left-to-right.
	 *
	 * CSS has all of that for free. The title below is real text: the browser
	 * shapes Arabic, picks the Devanagari face, honours `dir` from the document,
	 * wraps where the words actually are (rather than at a character count that
	 * means nothing off the Latin script), and scales with the card through
	 * container units.
	 *
	 * And it can be set in a WEBFONT, which is what turned this from a tidy-up
	 * into the point. An SVG served through `<img>` renders in an isolated
	 * document that cannot reach the page's fonts, so `covers.py` could only name
	 * faces a device already has — Georgia, on every book in the library. The
	 * type here is styled per author by `#lib/coverStyles`: Bunyan in the Fell
	 * types his century printed, Spurgeon in a Victorian display face, Augustine
	 * in Roman capitals. That is not expressible in a file the generator writes.
	 *
	 * WHAT THE COMMITTED FILE STILL CARRIES is everything that is NOT words: the
	 * painting, or the plate's gradient, vignette and topic emblem. So there is
	 * one drawing of the type (here) and one of the ground (the file), and
	 * neither is a copy of the other. The proportions the two share — the frame
	 * inset, the emblem band, where the mark sits — are copied deliberately and
	 * named on both sides (STYLE_GUIDE §5); the algorithms never are.
	 *
	 * THE COLOURED PLATE BELOW is now only the missing-file case: the
	 * admin-imported book whose ground isn't drawn yet, and the broken image. It
	 * paints in CSS what the plate file paints in SVG, and wears the same type as
	 * everything else.
	 *
	 * hex-ok-file: the ink is white ON the book's own `cover_color` — data, not a
	 * theme surface (STYLE_GUIDE §1), so it must not follow the reader's theme.
	 * White is safe here because a plate colour is floored for contrast where it
	 * is minted (`covers.ink_safe`), so what reaches this component already
	 * carries white type at AA.
	 */
	let {
		book,
		rounded = 'rounded-card',
		priority = false,
		eager = false,
		byline = false,
		thumb = false,
		full = false,
		portrait = null
	}: {
		/** Any `CoverBook` fits; a tile or search hit carries just these fields. */
		book: CoverFace;
		rounded?: string;
		/** The page's main image (a book's own page): load it eagerly, declare its
		 * intrinsic size so space is reserved before app.css lands, and skip the
		 * skeleton — an LCP image should not wait for a lazy queue or fade in. */
		priority?: boolean;
		/** A shelf's first row: fetched at once rather than from the lazy queue,
		 * but at the browser's own priority. The same row is above the fold on a
		 * desktop and a screen down on a phone (/books: y≈864 of 844, measured),
		 * where `priority`'s high fetch would race the fonts and the page's real
		 * LCP for an image nobody can see yet. Implied by `priority`. */
		eager?: boolean;
		/** Name the author in the cover's label too ("Cover of The Pilgrim's
		 * Progress, John Bunyan") — where the cover stands for the book with no
		 * caption beside it (the home hero), so the image says whose it is. */
		byline?: boolean;
		/** Drawn in a fixed slot no wider than 80px (a search row, a list fan):
		 * ask for the 160px variant at 1x rather than the 320 (`coverThumbSrcset`). */
		thumb?: boolean;
		/** Drawn LARGE, to be read (the book page's full-cover view): ask for the
		 *  cover file itself, the largest asset there is, rather than the srcset's
		 *  320/640 variants, whose density descriptors pick by screen alone, so a
		 *  1x desktop would get the 320 stretched across a 500px card. Fetched at
		 *  once: the reader asked to see it. */
		full?: boolean;
		/** A face for a PLATE — a sermon's preacher, a writer's biography — worn
		 *  in the biographies' medallion above the title (homepage beauty #5),
		 *  toned sepia in CSS as `build_medallions.py` tones a cut one. A shelf of
		 *  sermon plates was one tile repeated; the face tells them apart. */
		portrait?: PlatePortrait | null;
	} = $props();

	// Keyed by the URL they describe, not free-floating: the book page renders
	// ONE BookCover and SvelteKit reuses it across /books/a → /books/b, so a
	// plain `failed = true` from a broken cover on A would leave B showing the
	// plate for the rest of the session. Derived rather than reset in an effect —
	// an $effect that writes state is a $derived in disguise (frontend/CLAUDE.md).
	let loadedUrl = $state('');
	let failedUrl = $state('');
	// The loaded cover's intrinsic aspect, and the url it was measured for. A
	// designed cover composed narrower (or wider) than 3:4 is matted below so
	// `object-cover` cannot crop its baked-in byline and mark; that decision is
	// keyed by url for the same reason `loaded`/`failed` are — SvelteKit reuses
	// one BookCover across books, and a ratio measured for A must not mat B.
	let ratioUrl = $state('');
	let ratio = $state(0);
	const loaded = $derived(loadedUrl === book.cover_url);
	const failed = $derived(failedUrl === book.cover_url);

	/**
	 * The book's cover url, or null when the book is no longer there to ask.
	 *
	 * An image's `load` / `error` event can arrive after the shelf that drew
	 * this cover has let go of its book: the reader taps away from the homepage
	 * as a cover finishes, and the parent's `book={c.book}` (Tonight's shelf) or
	 * `book={lead.book}` (the week's book) now reads `undefined.book` and throws
	 * (Sentry OCHORUS-WEB-D / -Z). The cover is on its way out, so there is
	 * nothing to record.
	 */
	function liveUrl(): string | null {
		try {
			return book.cover_url;
		} catch {
			return null;
		}
	}

	/** What a cover that has loaded tells us: that it is here (the placeholder
	 *  can go), and its shape (whether a designed cover needs its mat). */
	function onLoaded(img: HTMLImageElement) {
		const url = liveUrl();
		if (url === null) return;
		loadedUrl = url;
		if (img.naturalHeight) {
			ratio = img.naturalWidth / img.naturalHeight;
			ratioUrl = url;
		}
	}

	function onFailed() {
		const url = liveUrl();
		if (url !== null) failedUrl = url;
	}

	/**
	 * Run `onLoaded` for an image that finished BEFORE this component hydrated.
	 *
	 * These pages are prerendered, so a cover's `<img>` is in the HTML and the
	 * browser fetches it long before the scripts arrive — often it has finished,
	 * and fired its `load` event, before Svelte attaches `onload`. That event is
	 * gone; nothing replays it. Measured on /books/: the first-row cover loaded
	 * at 1.0s and was only seen as loaded at 2.3s, when the grid re-rendered.
	 * So on attach, an image that is already complete is treated as loaded now.
	 */
	function whenComplete(img: HTMLImageElement, source: ImgSource) {
		// Repoint FIRST, in the same action rather than a second one beside it:
		// a cover prerendered for another book must not be measured as this one's.
		// Two actions would make that depend on the order Svelte attaches them.
		const repoint = hydrateSrc(img, source);
		if (img.complete && img.naturalWidth) onLoaded(img);
		return repoint;
	}

	// The two grounds that carry no words and want type over them. A DESIGNED
	// raster (the ministry titles, `/covers/<slug>.jpg`) is excluded by both:
	// its words are in the file, and a second set over them would be a mess.
	const isArt = $derived(isArtCover(book.cover_url));
	const isPlate = $derived(isPlateCover(book.cover_url));
	const overFile = $derived(isArt || isPlate);
	// A designed raster: a cover file that is neither a painting nor a plate
	// ground, so its words are IN the pixels and nothing is drawn over it.
	const isDesigned = $derived(!!book.cover_url && !overFile);
	// A designed cover is composed at the artwork's OWN aspect, not always 3:4:
	// the byline sits near the top edge and the Ochorus mark near the foot, and
	// `object-cover` on an off-3:4 file scales it to fill the card and crops
	// exactly those. So one that isn't 3:4 is CONTAINED whole (no crop) and the
	// 3:4 remainder filled by a blurred, dimmed copy of itself — a soft mat that
	// reads as intentional. One already 3:4 fills the card as it always has and
	// gets no mat; the grounds above are drawn at 3:4 to be covered, never here.
	const needsMat = $derived(
		isDesigned && ratioUrl === book.cover_url && Math.abs(ratio - 3 / 4) > 0.01
	);
	/** Checked here as well as where it is written: it lands in a `style`. */
	const tone = $derived(/^#[0-9a-f]{6}$/i.test(book.cover_tone ?? '') ? book.cover_tone : null);
	/** The brightest fifth of the library's grounds, by their measured tones
	 *  (`cover_tones/tones.json`, 2026-11-29): pale skies and the Bible parchment. */
	const BRIGHT_GROUND = 0.33;
	/** A painting bright enough to glare on a dark page (a pale sky, a snowfield):
	 *  Lamplight dims it a little (cover ideas #68). Measured from its tone. */
	const bright = $derived(tone ? relativeLuminance(channels(tone)) > BRIGHT_GROUND : false);
	/** Eager for the page's LCP image and a shelf's first row; lazy otherwise. */
	const loading = $derived<'eager' | 'lazy'>(priority || eager || full ? 'eager' : 'lazy');
	const setTitle = $derived(coverTitle(book));
	/** The words set large, and a young edition's edition line under them. */
	const edition = $derived(editionOf(book.slug, setTitle));
	/**
	 * Which edition of a work this is, as a ribbon on the corner — or null for
	 * the full text in its own language. The edition line under the title says
	 * the same thing, in tracked capitals about 3px tall at shelf size, so the
	 * full, teens and children editions of a work were the same picture side by
	 * side; and a Modern English edition wears its original's very file and had
	 * no mark at all. Drawn here, outside the cover's type, so it lands on a
	 * designed raster too (The Inner Chamber's Modern English edition is one)
	 * without touching the frozen file, and so the share twins never carry it.
	 *
	 * A young edition wears it only when its cover does NOT already print the
	 * audience: a designed young raster has "FOR TEENS" in its pixels, and a
	 * drawn cover sets the edition line under the title, so a ribbon there said
	 * "for teens" twice on one cover (founder, 2026-11-30). Kept for a drawn
	 * young cover whose title carries no "(For Teens)" suffix to set.
	 */
	const ribbon = $derived<{ kind: 'teens' | 'children' | 'modern'; text: string } | null>(
		book.language === 'en-modern'
			? { kind: 'modern', text: t('reader.modern_edition') }
			: isDesigned || edition.edition
				? null
				: /-teens$/.test(book.slug)
					? { kind: 'teens', text: t('audience.rung_teens') }
					: /-children$/.test(book.slug)
						? { kind: 'children', text: t('audience.rung_children') }
						: null
	);
	const label = $derived(
		`${t('a11y.coverOf')} ${book.title}${ribbon?.kind === 'modern' ? ` (${ribbon.text})` : ''}${byline && book.author?.name ? `, ${book.author.name}` : ''}`
	);
	/** The subtitle the cover sets — the whole of it unless it is a paragraph. */
	const subtitle = $derived(coverSubtitle(book.subtitle));

	/** The address set where the Ochorus mark goes, or null for the mark. */
	const sitemark = $derived(siteMarkFor(book.author.slug));
	/** The author's house style — a class name; `cover-type.css` holds the rest. */
	const style = $derived(
		coverStyleFor(eraOf(book.author.birth_year), book.author.slug, book.slug)
	);
	/** This edition's language as a browser will accept it. `en-modern` is
	 *  Ochorus' own edition marker, not a BCP-47 subtag, so a browser drops it
	 *  whole and shapes the title in the UI locale instead — which is the defect
	 *  `contentLang` exists for, and every other content-language attribute in
	 *  the app already goes through it. */
	const lang = $derived(contentLang(book.language));
	const titleParts = $derived(phrases(edition.words, book.language));
	const subtitleParts = $derived(phrases(subtitle, book.language));
	/** The script whose metrics this edition needs correcting for; null for
	 *  Latin. The FACE needs no class — app.css's stacks fall back per glyph. */
	const script = $derived(scriptOf(lang));
	/** This book's place in its series, in its edition's digits; null outside one. */
	const volume = $derived(coverVolume(book.series_position, lang, book.author.slug));
	/** `dir="rtl"` on an Arabic edition's type block, and NO attribute at all
	 *  otherwise — a spread rather than `dir={…}`, which Svelte writes as the
	 *  `dir` property and so leaves `dir=""` behind on every other cover. */
	const blockDir = $derived(script === 'arabic' ? { dir: 'rtl' as const } : {});
	/** A right-to-left edition is bound on the right, so its spine is there. */
	const rtl = $derived(script === 'arabic');
	/** The layout a painting is composed in (`coverLayouts.ts`); null for the
	 *  framed composition, and always null off a painting. */
	const layout = $derived(isArt ? coverLayoutFor(book.author.slug, script, book.slug, book.title) : null);
	/** `groundQuery`: a ground drawn for its layout is asked for under that
	 *  layout's key, so a cached ground from an earlier design can never sit
	 *  under this type. */
	const groundKey = $derived(groundQuery(layout));
	const keyedSrcset = (srcset: string) =>
		groundKey ? srcset.replace(/ (\d+x)/g, `${groundKey} $1`) : srcset;
	/** The cover's `src`/`srcset`, stated once for the markup and the action
	 *  that keeps them on this book (see `#lib/hydrateSrc`). */
	const source = $derived({
		src: assetUrl(book.cover_url && book.cover_url + groundKey),
		srcset:
			assetSrcset(
				full ? '' : keyedSrcset((thumb ? coverThumbSrcset : coverSrcset)(book.cover_url))
			) || undefined
	});
	/** How far a painting is cropped to clear its scan border (`groundBars.ts`):
	 *  a layout by its measured bar, a framed painting only past a thin strip
	 *  (`framedBar`), which its scrim does not hide. */
	const bar = $derived(
		layout ? groundBar(book.cover_url) : isArt ? framedBar(book.cover_url) : 0
	);
	/** A plate's face: the `portrait` a caller passes, on a coverless plate. */
	const plateFace = $derived(!isArt && !book.cover_url ? (portrait ?? null) : null);
	/** A biography's portrait medallion (`coverMedallions.ts`), over a framed
	 *  painting only: a layout composes its own page. Else the plate's face. */
	const medallion = $derived((isArt && !layout ? medallionFor(book.slug) : null) ?? plateFace?.src ?? null);
	const medallionSource = $derived(
		medallion ? { src: assetUrl(medallion) } : { src: '' }
	);
	/** How far a dark painting is brightened (`coverLift.ts`); `cover-type.css`
	 *  applies it under a scrim only. */
	const lift = $derived(isArt ? groundLift(book.slug) : 1);
	const groundStyle = $derived(
		[bar ? `--ground-bar: ${bar}` : '', lift !== 1 ? `--ground-lift: ${lift}` : '']
			.filter(Boolean)
			.join('; ') || undefined
	);
	/** The plate's custom properties over a painting: its scrim's strength,
	 *  and its colour where the picture asks for one (`scrimTintFor`). The
	 *  order matches `coverPlateMarkup`, which the parity gate compares. */
	const plateStyle = $derived(
		[
			`--scrim-strength: ${scrimStrength(book.slug)}`,
			scrimTintFor(book.slug) && `--scrim-rgb: ${scrimTintFor(book.slug)}`,
			!layout && photoFadeFor(book.slug) != null && `--fade: ${photoFadeFor(book.slug)}`
		]
			.filter(Boolean)
			.join('; ')
	);
</script>

<!-- The cover's type. Identical over a painting, over a plate file and over the
     CSS plate — the only difference is what is behind it, and whether an emblem
     is down there to leave room for. -->
{#snippet plateType(reserveEmblem: boolean)}
	<!-- `script` IS the class suffix, so it is used as one rather than compared
	     against three times; a falsy entry is dropped, so a Latin cover emits no
	     script class at all and the fourth script is a table entry, not an edit
	     here. -->
	<!-- Right-to-left for an Arabic edition: the title sets its own direction,
	     but the Latin byline and the wordless rule take the block's, so a layout
	     that ranges its type to the start edge would otherwise split them
	     across both sides. `coverTypeMarkup` does the same. -->
	<div
		class={[
			'cover-type',
			`style-${style}`,
			script && `script-${script}`,
			isLongTitle(edition.words, book.language) && 'long-title',
			titleFit(edition.words),
			isArt && typeTopFor(book.slug, layout) && 'type-top',
			isArt && !layout && verticalTitleFor(book.slug, script) && 'vertical',
			smallCapsFor(book.slug) && 'caps-small',
			bylineEchoesTitle(book.cover_byline || book.author.name, edition.words) && 'byline-echo'
		]}
		{...blockDir}
	>
		<!-- The byline takes no `lang`: an author's name is one row for every
		     edition (`Author` has no per-language name), so it is Latin on an
		     Arabic cover too, and claiming otherwise would tell a screen reader
		     to pronounce "Andrew Murray" as Arabic. -->
		<!-- `cover_byline` when the book is ABOUT someone its author is not: a
		     Portraits of Courage life is by Ochorus Originals, yet its cover
		     names the person across the top. -->
		<div class="byline" dir="auto">{book.cover_byline || book.author.name}</div>
		<!-- Title, rule and subtitle move as one block so the auto margins centre
		     THEM between the byline and the mark. Left as three siblings, the
		     leftover space split three ways and the title rode up the plate. -->
		<div class="middle">
			<!-- A series volume rides with the title block, so the auto margins
			     centre the numeral and the words together. -->
			<!-- A biography's subject in a medallion above the title
			     (`coverMedallions.ts`); its volume numeral rides on the rim. -->
			{#if medallion}<div class="medallion" class:toned={!!plateFace}>
					<img src={medallionSource.src} alt="" {loading} style:object-position={plateFace?.position} use:hydrateSrc={medallionSource} />{#if volume}<div class="volume" {lang}>{volume}</div>{/if}
				</div>
			{:else if volume}<div class="volume" {lang}>{volume}</div>{/if}
			<!-- `lang` on the words themselves, not on the plate: it is what lets
			     a browser shape and hyphenate the title correctly. NOT an
			     accessibility win, though it looks like one — the plate is
			     `role="img"` with an `aria-label`, so a screen reader never
			     reaches these nodes and reads the label instead. The metrics come
			     from the class above, which the LANGUAGE decides — never the
			     characters (see `scriptOf`). -->
			<!-- Japanese is cut into phrases joined by <wbr> (`phrases`), so under
			     keep-all a line breaks between phrases and nowhere else. -->
			<div class="title" {lang} dir="auto" style:--title-word={layout?.layout === 'linocut' ? longestWordEm(edition.words) || undefined : undefined}>
				{#each titleParts as part, i (i)}{#if i}<wbr />{/if}{part}{/each}
			</div>
			{#if edition.edition}<div class="edition" data-audience={editionKind(book.slug)} {lang} dir="auto">{edition.edition}</div>{/if}
			<div class="rule"></div>
			{#if subtitle}<div class="subtitle" {lang} dir="auto">
				{#each subtitleParts as part, i (i)}{#if i}<wbr />{/if}{part}{/each}
			</div>{/if}
		</div>
		<!-- The band the plate file draws its topic emblem into. Reserved here
		     rather than drawn here: which emblem a book wears is decided from its
		     TOPICS, and `emblemNames.ts` was split out of `emblems.ts` precisely
		     so that a shelf need not pull all 51 drawings onto the critical path
		     to answer that (measured: 37 KB raw, on the home page). So the file
		     keeps the drawing, and this keeps the type off it — the auto margins
		     above centre the title in what is left.
		     Empty on a book whose topics have no emblem, which costs that cover a
		     little air and every OTHER plate a geometry that agrees with its
		     file. Paintings don't reserve it: there is no emblem under them. -->
		{#if reserveEmblem}<div class="emblem-band" aria-hidden="true"></div>{/if}
		<!-- The shared mark, not a second copy of the inline-the-lockup recipe:
		     it sizes off the plate's container, hence a cq height. A work with a
		     home of its own (`siteMarkFor`) sets its address there instead. -->
		{#if sitemark}<div class="sitemark">{sitemark}</div>{:else}<BrandMark height="13.7cqw" />{/if}
	</div>
{/snippet}

<div class="cover-edge relative aspect-[3/4] w-full overflow-hidden {rounded} shadow-sm" class:bright>
	{#if book.cover_url && !failed}
		<!-- The placeholder sits UNDER the image, not instead of it: an image
		     paints the moment it decodes and covers it, with no script involved.
		     It used to be the other way round — every cover held at opacity 0
		     until an `onload` handler revealed it — which on a prerendered shelf
		     meant a cover that had arrived at 1.0s stayed invisible until
		     hydration re-rendered the grid at 2.3s, and the page's LCP waited
		     with it. `loaded` now only retires the shimmer, which would otherwise
		     animate under every cover forever. -->
		{#if !loaded && !priority}
			<!-- A painting waits in its own average colour (`cover_tone`), so a
			     shelf fills in the colours it is about to show rather than a
			     band of shimmer; any other cover keeps the shimmer. -->
			{#if tone}
				<div class="absolute inset-0" style="background-color: {tone}"></div>
			{:else}
				<div class="skeleton absolute inset-0"></div>
			{/if}
		{/if}
		<img
			src={source.src}
			srcset={source.srcset}
			alt={overFile ? '' : label}
			{loading}
			fetchpriority={priority ? 'high' : undefined}
			width={priority ? 300 : undefined}
			height={priority ? 400 : undefined}
			onload={(e) => onLoaded(e.currentTarget as HTMLImageElement)}
			onerror={onFailed}
			use:whenComplete={source}
			style={groundStyle}
			class="cover-ground absolute inset-0 h-full w-full {needsMat
				? 'object-contain'
				: 'object-cover'}"
		/>
		{#if needsMat}
			<!-- The mat: the same cover, cover-filled, blurred and dimmed, behind the
			     contained one so the off-3:4 remainder is a soft continuation of the
			     art rather than a bare bar. `-z-10` puts it behind the foreground the
			     contained image lets show through; `scale-110` hides the blur's
			     transparent bleed at the edges. Decorative — the foreground `<img>`
			     already carries the label — and after it in the DOM so the real cover
			     stays `querySelector('img')`. -->
			<img
				src={source.src}
				srcset={source.srcset}
				use:hydrateSrc={source}
				alt=""
				aria-hidden="true"
				{loading}
				class="absolute inset-0 -z-10 h-full w-full scale-110 object-cover blur-xl brightness-[.82]"
			/>
		{/if}
		{#if overFile}
			<!-- The ground carries no words, so the cover's type is drawn here —
			     one shared image, a title per language. -->
			<!-- `--scrim-strength` only reaches a painting: the scrim it scales is on
			     `.over-art`, and a plate has none. Measured per work rather than
			     chosen, because how much darkening a picture needs is a property of
			     the picture — the library spans 0.30x to 1.00x, and one strength for
			     all of them has to be the palest one's. -->
			<!-- A layout's classes ride on the plate, beside the scrim they replace;
			     `cover-ground` above is how a layout moves the painting into its
			     window. The order matches `coverPlateMarkup`, which the parity gate
			     compares against. -->
			<div
				class={[
					'cover-plate over-file',
					isArt && 'over-art',
					book.subtitle && 'has-subtitle',
					isArt && inkDarkFor(book.slug, layout) && 'ink-dark',
					layout && ['has-layout', `cover-layout-${layout.layout}`, `cover-hue-${layout.hue}`],
					isArt && !layout && matteFor(book.slug) && 'matte',
					isArt && !layout && photoFadeFor(book.slug) != null && 'photo-fade'
				]}
				style={isArt ? plateStyle : undefined}
				role="img"
				aria-label={label}
			>
				{@render plateType(isPlate)}
			</div>
		{/if}
	{:else}
		<div
			class="cover-plate"
			style="--plate: {coverGradient(book.cover_color)}"
			role="img"
			aria-label={label}
		>
			{@render plateType(false)}
		</div>
	{/if}
	<!-- The spine: a book's left edge in shade, so a shelf of covers reads as a
	     shelf of books. Here and not in `cover-type.css`, because it belongs to
	     the cover as the site shows it: share cards and downloads are flat
	     prints of the face and must not carry it. -->
	<div class={['cover-spine', rtl && 'rtl']} aria-hidden="true"></div>
	{#if ribbon}<span class="cover-ribbon {ribbon.kind}" aria-hidden="true">{ribbon.text}</span>{/if}
</div>

<style>
	/* A plate's face (the `portrait` prop): the author photo as it is, toned to
	   the cut medallions' sepia so a photograph sits with the plate's colour.
	   Scoped here, not in cover-type.css, which the og twins are drawn from. */
	.medallion.toned img {
		filter: grayscale(1) sepia(0.35) contrast(1.05);
	}
	/* They Were Young's one-word titles are set at 16–18% of the cover, which a
	   nine-letter word in a wide script ("Покликані") overran, losing its first
	   and last letters. The longest word (`longestWordEm`, in em) now caps the
	   size at the 84% the block has between its margins; a shorter word keeps
	   the recipe's size. The two sizes are cover-type.css's own. */
	.cover-plate.over-art.cover-layout-linocut .cover-type:not(.long-title) .title {
		font-size: min(16cqw, calc(84cqw / var(--title-word, 1)));
	}
	@container (max-width: 220px) {
		.cover-plate.over-art.cover-layout-linocut .cover-type:not(.long-title) .title {
			font-size: min(18cqw, calc(84cqw / var(--title-word, 1)));
		}
	}
	/* A thumbnail's title is zoomed 1.25 (cover-type.css), so its cap is less. */
	@container (max-width: 110px) {
		.cover-plate.over-art.cover-layout-linocut .cover-type:not(.long-title) .title {
			font-size: min(18cqw, calc(67.2cqw / var(--title-word, 1)));
		}
	}
	/* Lamplight only: the page is dark, and a bright painting beside it glares. */
	:global(:root:not([data-theme='light'], [data-theme='sepia'])) .cover-edge.bright {
		filter: brightness(0.88);
	}
	/* On the paper themes a pale cover (Murray's wash, Chesterton's fade, the
	   floral girls' series — 50 of 358 English covers start within 1.15:1 of the
	   page) dissolved into the page under shadow-sm alone. A warm hairline holds
	   its edge and a soft lift sets it on the shelf. Lamplight keeps shadow-sm:
	   there every cover is lighter than the page. */
	:global(:root[data-theme='light']) .cover-edge,
	:global(:root[data-theme='sepia']) .cover-edge {
		box-shadow:
			0 0 0 1px rgb(60 45 30 / 0.14),
			0 1px 2px rgb(0 0 0 / 0.06),
			0 6px 14px -6px rgb(60 45 30 / 0.28);
	}
	.cover-spine {
		position: absolute;
		inset: 0;
		z-index: 5;
		pointer-events: none;
		background: linear-gradient(
			90deg,
			rgb(0 0 0 / 0.38) 0,
			rgb(255 255 255 / 0.1) 1.6%,
			rgb(0 0 0 / 0.12) 3.2%,
			transparent 7%
		);
	}
	.cover-spine.rtl {
		transform: scaleX(-1);
	}
	/* The edition ribbon: a tab hung from the foot of the cover, over the
	   painting's least busy corner (the mark is centred, the spine is left).
	   Sized off the cover — it is a container — with a floor, so it is still
	   a word at 64px and no louder than a caption at 300px. `inset-inline-end`
	   so an Arabic cover hangs it on its left, away from its right-hand spine. */
	.cover-edge {
		container-type: inline-size;
	}
	.cover-ribbon {
		position: absolute;
		z-index: 6;
		bottom: 0;
		inset-inline-end: 7cqw;
		max-width: 80%;
		padding: max(3px, 2.6cqw) max(4px, 3cqw) max(4px, 3.4cqw);
		border-radius: 2px 2px 0 0;
		font: 700 max(9px, 5.2cqw) / 1 var(--font-sans);
		letter-spacing: 0.01em;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		box-shadow: 0 -1px 3px rgb(0 0 0 / 0.25);
		pointer-events: none;
	}
	@container (min-width: 220px) {
		.cover-ribbon {
			font-size: 3.6cqw;
		}
	}
	.cover-ribbon.teens {
		background: #f2c14e;
		color: #241a04;
	}
	.cover-ribbon.children {
		background: #86d4b0;
		color: #08281b;
	}
	.cover-ribbon.modern {
		background: #dfe6ff;
		color: #12205a;
	}
</style>

