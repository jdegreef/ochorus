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
/** The mark's viewBox, read from the file (boldCut.js's MARK_W/MARK_H must
 *  match it; brandAssets.test.ts checks). */
export const MARK_VIEWBOX = /viewBox="([^"]+)"/.exec(mark)?.[1] ?? '0 0 612.7 616.3';

export const MARK_SYMBOL = `<symbol id="${MARK_SYMBOL_ID}" viewBox="${MARK_VIEWBOX}" overflow="visible">${markInner}</symbol>`;

/** The clip-paths QuillLoader splits the mark with (BrandSprite defines them). */
export const QUILL_CLIP_ID = 'ochorus-quill-clip';
export const BOOK_CLIP_ID = 'ochorus-book-clip';
