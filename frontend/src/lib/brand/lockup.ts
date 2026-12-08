import lockup from './ochorus-lockup.svg?raw';

/**
 * The Ochorus wordmark as a reusable SVG `<symbol>`, so the ~4.3 KB of path is
 * defined ONCE per document and every BrandMark is a tiny `<use>` reference.
 *
 * BrandMark previously inlined the whole file (`{@html lockup}`) on every
 * instance, and the book shelf renders one per cover — 85 copies, ~365 KB of
 * duplicated path, made /books a 630 KB page. `<symbol>` + `<use>` keeps the
 * mark inline (so `fill="currentColor"` still resolves per theme, which an
 * `<img>` cannot) while paying for the geometry only once.
 *
 * Built from the committed asset at build time, so the source of truth stays the
 * SVG file `brandAssets.test.ts` guards — never a hand-copied path.
 */
export const LOCKUP_SYMBOL_ID = 'ochorus-lockup';

/** The wordmark's viewBox, for the `<svg>` wrapper that `<use>`s the symbol. */
export const LOCKUP_VIEWBOX = /viewBox="([^"]+)"/.exec(lockup)?.[1] ?? '0 0 1020.6 616.3';

const inner = lockup
	.replace(/<!--[\s\S]*?-->/g, '') // the generated-by comment
	.replace(/<svg\b[^>]*>/, '') // the opening <svg …>
	.replace(/<\/svg>\s*$/, '') // and its close
	.trim();

/** The `<symbol>` markup, injected once by BrandSprite. `fill="currentColor"`
 *  so each `<use>` takes the surrounding text colour. */
export const LOCKUP_SYMBOL = `<symbol id="${LOCKUP_SYMBOL_ID}" viewBox="${LOCKUP_VIEWBOX}" fill="currentColor">${inner}</symbol>`;

import mark from './ochorus-mark.svg?raw';

/** The book-and-quill alone (no name), for BrandGlyph's small bold cut. */
export const MARK_SYMBOL_ID = 'ochorus-mark';

const markInner = mark
	.replace(/<!--[\s\S]*?-->/g, '')
	.replace(/<svg\b[^>]*>/, '')
	.replace(/<\/svg>\s*$/, '')
	.trim();

/** Defined once per document beside the lockup (BrandSprite). */
export const MARK_SYMBOL = `<symbol id="${MARK_SYMBOL_ID}" viewBox="0 0 612.7 616.3" overflow="visible">${markInner}</symbol>`;

/**
 * The mark split into its two parts, for QuillLoader: the book stays still and
 * the quill (everything up-right of the nib, in the mark's own units) lifts and
 * dips like a pen. Defined once beside the symbols.
 */
export const QUILL_CLIP_ID = 'ochorus-quill-clip';
export const BOOK_CLIP_ID = 'ochorus-book-clip';
export const MARK_CLIPS =
	`<clipPath id="${QUILL_CLIP_ID}" clipPathUnits="userSpaceOnUse"><rect x="300" y="-80" width="420" height="425"/></clipPath>` +
	`<clipPath id="${BOOK_CLIP_ID}" clipPathUnits="userSpaceOnUse"><path d="M-80-80H300V345H720V720H-80Z"/></clipPath>`;
