/**
 * The generated-cover fallback, in one place.
 *
 * Every published book now carries a committed cover (two fixture gates keep it
 * that way), so a cover-less book is the admin import before its file is drawn,
 * the unpublished draft, and the broken image. It was once half the library,
 * and it was drawn four different ways: a flat fill on the plans strip, a
 * `…, #0008` gradient on the book page, a local `cover()`/`shade()` pair on the
 * 404, and a `darken(0.55)` inside BookCover. The same book therefore looked
 * different on the shelf, on its own page and on the error page, and the brand
 * blue was hardcoded in five files.
 *
 * A book's own `cover_color` is data, not a UI colour (STYLE_GUIDE §1), which
 * is why it is a raw hex rather than a token. Only the DEFAULT belongs here.
 *
 * hex-ok-file: the constant below IS that default — the colour a book wears
 * when the data has none. It is a stand-in for a data value, not a surface, so
 * it must not follow the reader's theme.
 *
 * It has since become the app's home for colour ARITHMETIC generally — parsing,
 * scaling, and moving a hue into a usable range — for the same reason it was
 * written: that maths had been spelled four different ways in four files. A new
 * helper of that kind belongs here rather than in the component that needs it.
 */

/** The generator's default cover colour, for books with no `cover_color`. */
const COVER_FALLBACK = '#3b5bdb';

/**
 * The [r, g, b] of a `#rrggbb` colour, 0–255.
 *
 * Exported because the one-line parse was being retyped wherever a colour had
 * to be taken apart — `shade` below, the emblem accent derivation, the share
 * card's contrast floor — and only this copy ever had the malformed-input
 * guard, so the others quietly returned NaN channels on a bad hex.
 */
export function channels(hex: string): [number, number, number] {
	const n = (hex || COVER_FALLBACK).replace('#', '');
	const src = n.length === 6 ? n : COVER_FALLBACK.slice(1);
	return [0, 2, 4].map((i) => parseInt(src.slice(i, i + 2), 16)) as [number, number, number];
}

/** The inverse of `channels` — rounds and clamps, so callers can pass floats. */
export function toHex(rgb: number[]): string {
	return `#${rgb
		.map((c) =>
			Math.max(0, Math.min(255, Math.round(c)))
				.toString(16)
				.padStart(2, '0')
		)
		.join('')}`;
}

/**
 * Scale a hex colour's channels by `factor` (0–1 darkens, >1 lightens).
 *
 * Module-private, like `COVER_FALLBACK`: `coverGradient` is the whole public
 * surface for the fallback plate. A malformed `cover_color` (it is an
 * unvalidated CharField) returns the fallback UNSCALED, as it always has —
 * darkening it instead would change what a broken row looks like.
 */
function shade(hex: string, factor: number): string {
	const n = (hex || COVER_FALLBACK).replace('#', '');
	if (n.length !== 6) return COVER_FALLBACK;
	return toHex(channels(hex).map((c) => c * factor));
}

/**
 * The widths every raster cover is built at, and how a variant is named.
 * `backend/scripts/build_cover_assets.py` writes them and a fixture gate proves
 * they exist, so `srcset` here is a promise something keeps.
 */
/**
 * Where one edition's og:image twin lives.
 *
 * A twin carries the book's TITLE baked into its pixels, so it is per EDITION,
 * not per work — and this used to be `/covers/<slug>.png`, keyed by slug alone.
 * Sharing the Arabic page of a book therefore posted a card with the English
 * title on it, for every translated edition in the library, in prerendered HTML
 * that the runtime never got to correct.
 *
 * English keeps the historic root path so cards already shared do not 404;
 * every other language sits under its own directory. That is the layout
 * `covers.cover_path` already gives a plate, and `generate-cover-og.mjs` writes
 * to it through this same function rather than a second copy of the rule.
 */
export function twinUrl(slug: string, language: string): string {
	// An English edition — the Modern English one too (`en-modern`) — has the
	// same words on its cover, so the same twin. The backend's
	// `localization.is_english_edition` rule; inline because the cover scripts
	// load this file under bare Node, which can't resolve a sibling import.
	const english = language === 'en' || language.startsWith('en-');
	return english ? `/covers/${slug}.png` : `/covers/${language}/${slug}.png`;
}

/** The og twin's pixel size. `generate-cover-og.mjs` draws every card at it
 *  by importing these, and `coverArt.test.ts` reads a committed twin so the
 *  files on disk are held to them too. */
export const TWIN_WIDTH = 600;
export const TWIN_HEIGHT = 800;

/**
 * Does an edition with this cover get an og twin? The wordless grounds do —
 * a plate and a painting — because neither can be its own card.
 *
 * One predicate for both sides of the twin: `generate-cover-og.mjs` draws a
 * twin for exactly these, and `shareImage` publishes a twin URL for exactly
 * these, so a disagreement cannot publish a card that was never drawn.
 */
export function hasTwin(coverUrl: string | null | undefined): boolean {
	return isArtCover(coverUrl) || isPlateCover(coverUrl);
}

/**
 * The raster that stands for one edition's COVER anywhere outside the page:
 * its `Book.image` structured data, its image-sitemap entry, and the source
 * the landscape share card is built from (`shareCard`, which is what a link
 * preview shows).
 *
 * A DESIGNED cover is its own image — its title is in its pixels. The two
 * wordless grounds are not: a plate is an `.svg`, which WhatsApp, Facebook and
 * X refuse outright, and a painting has no title on it at all. Both are
 * represented by the edition's twin instead. An edition with no cover file yet
 * (an admin import before its ground is drawn) has no twin either, so it gets
 * nothing, and the caller falls back to the site card rather than a 404.
 *
 * One function because three callers need the rule, and the copy on the author
 * page was the one that got it wrong — it handed a plate's `.svg` to scrapers
 * as the card for every author without a portrait.
 */
export function shareImage(book: { slug: string; language: string; cover_url: string }): {
	url: string;
	width?: number;
	height?: number;
} | null {
	if (!book.cover_url) return null;
	if (hasTwin(book.cover_url)) {
		return { url: twinUrl(book.slug, book.language), width: TWIN_WIDTH, height: TWIN_HEIGHT };
	}
	return { url: book.cover_url };
}

/** The landscape share card's canvas: 1.91:1, what Facebook, X and LinkedIn
 *  crop a link preview to. A 3:4 cover shown there loses its top and bottom —
 *  which is where a cover keeps its byline and its title. The same canvas as
 *  `scripts/og-card.mjs`'s drawn cards; not imported there, because that file's
 *  bytes are in the sermon cards' staleness digest and touching it would redraw
 *  them all for no change in pixels. */
export const LANDSCAPE_WIDTH = 1200;
export const LANDSCAPE_HEIGHT = 630;

/**
 * Where one edition's landscape share card is served.
 *
 * Not committed: `scripts/build-share-cards.mjs` composes it into the build
 * on every deploy, for every card a prerendered page names, from the cover
 * that page's `Book.image` names — so it cannot go stale against a cover that
 * changed, nor be missing for a page the build made. One directory per language for every language,
 * English included — unlike the twins, no card here was ever shared at an
 * older address that has to keep working.
 */
export function landscapeUrl(slug: string, language: string): string {
	return `/og/covers/${language}/${slug}.jpg`;
}

/**
 * The card a link preview shows: the edition's shareable cover, set on a
 * landscape ground so a 1.91:1 crop keeps all of it. Null exactly where
 * `shareImage` is — an edition with no cover has nothing to set.
 */
export function shareCard(book: {
	slug: string;
	language: string;
	cover_url: string;
}): { url: string; width: number; height: number } | null {
	if (!shareImage(book)) return null;
	return {
		url: landscapeUrl(book.slug, book.language),
		width: LANDSCAPE_WIDTH,
		height: LANDSCAPE_HEIGHT
	};
}

export const COVER_WIDTHS = [320, 640];
/** The tiny variant the book page blurs into its hero band — `WASH_WIDTH` in
 *  covers.py. Not a srcset candidate (see `coverSrcset`). */
export const WASH_WIDTH = 96;
/** The variant a fixed slot of 80px or less asks for at 1x — `THUMB_WIDTH` in
 *  covers.py, and `coverThumbSrcset` below. */
export const THUMB_WIDTH = 160;
const RASTER = /\.(jpe?g|png)$/;

/**
 * A cover under `covers/art/` is a PAINTING, not a finished cover: one file per
 * work, shared by every language, with the title drawn over it. It carries no
 * words, which is why it needs no translation — and why it cannot stand in as
 * an og:image, where a preview card is often all a reader sees.
 */
export function isArtCover(url: string | null | undefined): boolean {
	return (url ?? '').startsWith('/covers/art/');
}

/**
 * A cover under `/covers/` ending `.svg` is a plate GROUND: the book's colour,
 * the vignette and its topic emblem, and no words at all — `BookCover` sets the
 * edition's title over it, exactly as it does over a painting.
 *
 * The words used to be IN this file, and moving them out is what let a cover be
 * set in a webfont: an SVG served through `<img>` renders in a document that
 * cannot reach the page's fonts, so every generated cover in the library came
 * out in Georgia. See `$lib/coverStyles`.
 *
 * The extension is the whole test, and it is the same one `generate_covers`
 * uses to decide what it may redraw (`is_generated`). A `.jpg`/`.png` under
 * `/covers/` is a DESIGNED cover with its type baked in — drawing a second
 * title over those would be the mess this distinguishes.
 *
 * Still per-(slug, language) on disk, and no longer needs to be: a ground with
 * no words in it is language-neutral, like the paintings, so the eight copies
 * of each are eight identical files. Consolidating them means repointing every
 * translated row's `cover_url`, which is a fixture change and its own PR.
 */
export function isPlateCover(url: string | null | undefined): boolean {
	return (url ?? '').startsWith('/covers/') && url!.endsWith('.svg');
}

/**
 * The webp variant files beside a raster cover; empty when there are none.
 *
 * A generated plate is a few KB of vector with nothing to resize, so it gets no
 * variants and must not claim any — and the same goes for anything outside
 * `/covers/`. That scope is load-bearing rather than tidiness: a srcset
 * candidate that 404s renders a BROKEN image (with an explicit `1x` the browser
 * never falls back to `src`), `build_cover_assets.py` walks book editions
 * alone, and search paints author portraits (`/portraits/<slug>.jpg`) through
 * this same helper while an admin may paste an external cover URL. Neither has
 * variants, and neither has BookCover's onerror plate to catch it. Promise only
 * what the builder actually writes.
 *
 * Two callers, which is why this returns the files rather than the markup:
 * `coverSrcset` renders them, and the offline download precaches them (the
 * browser asks for a variant, never the original, so caching `cover_url` alone
 * left a downloaded book coverless after the next deploy).
 */
export function coverVariants(url: string | null | undefined): string[] {
	if (!url?.startsWith('/covers/') || !RASTER.test(url)) return [];
	const base = url.replace(RASTER, '');
	return COVER_WIDTHS.map((w) => `${base}-${w}.webp`);
}

/**
 * The ~3 KB variant a book page blurs into its hero band; null where
 * `coverVariants` offers nothing (a plate, a portrait, an external URL). Blurred
 * to a colour, a larger file shows nothing more and only races the page for
 * bandwidth — and the band is the page's largest image, so its LCP.
 */
export function coverWash(url: string | null | undefined): string | null {
	if (!url?.startsWith('/covers/') || !RASTER.test(url)) return null;
	return `${url.replace(RASTER, '')}-${WASH_WIDTH}.webp`;
}

/**
 * Those variants as a `srcset`; '' when there are none to offer.
 *
 * Lives here rather than in BookCover because the small fans — CoverStrip,
 * ShelfCard, ContinueReading — draw covers at 2.5rem WITHOUT that component,
 * and were fetching 397 KB PNGs to paint 40 pixels.
 *
 * DENSITY descriptors (`1x`/`2x`), not width descriptors. A `w` descriptor is a
 * claim about the file's real pixel width, and the builder never upscales — so
 * `godliness-640.webp` is actually 424px wide and `640w` would be a lie the
 * browser makes selection decisions on. Every cover is painted in a box whose
 * CSS size the layout already fixes (40px in a fan, 128px beside a book's
 * details), which is exactly the case `x` descriptors describe: no `sizes` to
 * keep in step with the CSS, and nothing claimed that isn't true.
 */
export function coverSrcset(url: string | null | undefined): string {
	return coverVariants(url)
		.map((file, i) => `${file} ${i + 1}x`)
		.join(', ');
}

/** The 160px variant beside a raster cover; null where `coverVariants` offers
 *  nothing. */
export function coverThumb(url: string | null | undefined): string | null {
	if (!url?.startsWith('/covers/') || !RASTER.test(url)) return null;
	return `${url.replace(RASTER, '')}-${THUMB_WIDTH}.webp`;
}

/** Every variant file a reader may ask for beside a raster cover — what an
 *  offline download caches (the srcset pair and the thumb). */
export function coverFiles(url: string | null | undefined): string[] {
	const thumb = coverThumb(url);
	return thumb ? [...coverVariants(url), thumb] : [];
}

/**
 * `coverSrcset` for a slot of 80px or less (the 40px topic fans, a 36px search
 * row): the 160 at 1x and the 320 at 2x. Those slots fetched the 320 at 1x —
 * four times the pixels they paint, ~10 KB a cover where ~3 KB will do. Density
 * descriptors for `coverSrcset`'s reason; the slot is fixed by the layout.
 */
export function coverThumbSrcset(url: string | null | undefined): string {
	const thumb = coverThumb(url);
	const [small] = coverVariants(url);
	return thumb ? `${thumb} 1x, ${small} 2x` : '';
}

/**
 * The cover gradient: the book's colour, falling to a darker tone of itself.
 *
 * Now only the FALLBACK for the small fans (`CoverStrip`, `ShelfCard`): a tile
 * carries its `CoverFace` and is drawn by `BookCover`, because with every cover
 * a wordless ground a bare 2.5rem image read as a blank block (mobile review
 * #3). The gradient remains for a tile with no cover file, and for one from an
 * API that predates the face fields.
 * `0.55` is the same factor `generate_covers` bakes into the real artwork, so a
 * generated cover and this fallback sit at the same value.
 */
const GROUND_RIB = 0.959;

export function coverGradient(color: string | null | undefined): string {
	// Both stops go through `shade`, which returns the fallback for anything that
	// isn't a six-digit hex. `cover_color` is a free-text CharField the admin
	// import can set, and this string lands in a `style` attribute — an unchecked
	// value could carry a `;` and a second declaration into it.
	// `GROUND_RIB` is the real plate's ribbing, averaged. `covers.build_ground`
	// lays a black rib over its gradient — 1.5 of every 4 user units at alpha
	// 0.11 — which multiplies the whole plate by 1 - (1.5/4 x 0.11) = 0.959.
	// The rib itself is NOT restated here and should not be: its period is in the
	// file's user units, so at the 2.5rem these fans draw at it is a quarter of a
	// pixel wide and averages away to exactly this darkening. What would be wrong
	// is leaving it out, which is the failure the note below already describes —
	// a fallback lighter than the artwork quietly spends `ink_safe`'s margin.
	// Measured against the rendered plates rather than taken from the algebra:
	// 0.9590-0.9596 across four books, against 0.9587 predicted.
	const base = shade(color ?? '', GROUND_RIB);
	// `165deg … 89%` is covers.py's gradient written in CSS, not an eyeball
	// match. The file runs its gradient from (0, 0) to (0.35, 1) in bounding-box
	// units — on a 600x800 plate a vector of (210, 800), atan(210/800) off
	// vertical, i.e. 165deg — and SVG PADS past its end point while CSS stretches
	// its gradient line corner to corner. Projecting the file's end point onto
	// that line puts it at 89.3% along, so the dark stop goes there; left at 100%
	// the whole plate sits lighter than the artwork it stands in for.
	//
	// Not only cosmetic. `covers.ink_safe` floors a plate colour against the tone
	// under the byline in the FILE'S geometry, so a lighter gradient here quietly
	// spends that margin: at the old `150deg … 100%` the byline measured 4.37:1
	// against a 4.5 bar.
	return `linear-gradient(165deg, ${base} 0%, ${shade(base, 0.55)} 89%)`;
}

/**
 * The same colour, moved into a lightness band that actually tints.
 *
 * A hue used through `color-mix` at single-digit percentages contributes
 * almost nothing when it is very dark: the raven emblem's slate (#273748,
 * lightness 0.22) mixed at 9% left its sermon plate looking untinted in dark
 * mode while every other sermon wore a visible wash — one sermon looking like
 * the feature was broken.
 *
 * `emblemHue` deliberately does NOT do this, because how light a hue needs to
 * be depends on the surface it lands on, which the catalogue cannot know. This
 * is the app-side half of that split (the share card's half is
 * `scripts/og-card.mjs:liftToContrast`, which solves the opposite problem —
 * type ON the hue rather than a wash OF it).
 *
 * `covers.py:palette_from_artwork` floors a colour sampled off artwork for the
 * same REASON — a hue picked from a drawing arrives at whatever lightness the
 * drawing used, and everything downstream assumes a usable one — though not to
 * the same numbers: its 0.30-0.46 is tuned for type on a plate, this for a wash
 * under one. Hue and saturation are untouched, so a lifted slate still reads as
 * that emblem's slate.
 *
 * The band is fixed rather than measured against the surface, unlike its
 * counterpart on the share card. A plate has to work in light AND dark from one
 * value, so this is the mid-tone intersection that survives both grounds — not
 * a theme-aware calculation, and it should not be mistaken for one.
 */
export function tintable(hex: string, min = 0.34, max = 0.52): string {
	const rgb = channels(hex);
	const lightness = (Math.max(...rgb) + Math.min(...rgb)) / 510;
	const target = Math.min(Math.max(lightness, min), max);
	if (target === lightness) return toHex(rgb);
	// Scaled about the end it is heading for rather than about zero: pushing
	// toward white going up and toward black going down keeps the saturation the
	// eye reads, where a flat multiply washes a light colour out as it climbs.
	// (Going down that IS a flat multiply, which is exactly `shade`.)
	if (target < lightness) return shade(toHex(rgb), target / lightness);
	const scale = (1 - target) / (1 - lightness);
	return toHex(rgb.map((c) => 255 - (255 - c) * scale));
}

/**
 * WCAG relative luminance of an [r, g, b], 0–1.
 *
 * Here rather than beside its caller because this module's header already
 * claims colour ARITHMETIC generally, and a constant like 0.03928 typed out per
 * call site is one that gets corrected in a single place and stays wrong in the
 * others.
 *
 * TWO OTHER COPIES SURVIVE, both for a reason. `covers.py` cannot import
 * anything under `frontend/` — the API image is built from `backend/` alone.
 * And `scripts/og-card.mjs` could import this, but `sermonCards.test.ts`
 * digests that file's SOURCE to catch composition drift, so even a
 * behaviour-preserving edit demands every sermon card be redrawn — and those
 * can only be drawn on Linux, since the generator wants the Liberation faces.
 * Deduplicating it needs to be done from a machine that can re-run
 * `npm run og:sermons`, not from here.
 */
export function relativeLuminance(rgb: number[]): number {
	const [r, g, b] = rgb.map((value) => {
		const c = value / 255;
		return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
	});
	return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** WCAG contrast ratio between two [r, g, b] colours — 1 (same) to 21. */
export function contrastRatio(a: number[], b: number[]): number {
	const [hi, lo] = [relativeLuminance(a), relativeLuminance(b)].sort((x, y) => y - x);
	return (hi + 0.05) / (lo + 0.05);
}

/** WCAG AA for normal-size text — what white cover ink has to clear. */
export const INK_MIN_CONTRAST = 4.5;

/**
 * A colour darkened just enough for white cover ink to clear AA on the plate
 * `coverGradient` paints from it — the client half of `covers.ink_safe`, for
 * a ground minted HERE rather than in the fixture (a sermon's `sermonArt`
 * hue, which `tintable` lifts for a wash and so can sit far too light for
 * type: the gold emblems come out near 2.8:1).
 *
 * Same method as the backend: scale the channels, never move the hue, and
 * walk in 1% steps rather than bisect. Measured against the gradient's
 * LIGHTEST point (the ribbed base at 0%), where `ink_safe` measures the tone
 * under the byline — so it can land a step or two darker than the backend
 * would, never lighter. A colour that already passes comes back unchanged.
 */
export function inkSafe(hex: string): string {
	const passes = (c: string) =>
		contrastRatio([255, 255, 255], channels(shade(c, GROUND_RIB))) >= INK_MIN_CONTRAST;
	if (!/^#[0-9a-f]{6}$/i.test(hex)) return COVER_FALLBACK;
	if (passes(hex)) return hex;
	for (let step = 99; step > 0; step--) {
		const candidate = shade(hex, step / 100);
		if (passes(candidate)) return candidate;
	}
	return '#000000';
}
