import mark from './ochorus-mark.svg?raw';
import { MARK_SYMBOL_ID } from './lockup';

/**
 * The bare mark as a <symbol>, for BrandGlyph / QuillLoader. Loaded by
 * BrandSprite AFTER mount (a dynamic import), not in the root bundle: every
 * user of it is small and drawn late (a loader, a watermark, a colophon), and
 * a <use> whose symbol arrives a moment later simply starts drawing then.
 */
const inner = mark
	.replace(/<!--[\s\S]*?-->/g, '')
	.replace(/<svg\b[^>]*>/, '')
	.replace(/<\/svg>\s*$/, '')
	.trim();

/** The mark's viewBox, read from the file (boldCut.js's MARK_W/MARK_H must
 *  match it; brandAssets.test.ts checks). */
export const MARK_VIEWBOX = /viewBox="([^"]+)"/.exec(mark)?.[1] ?? '0 0 612.7 616.3';

export const MARK_SYMBOL = `<symbol id="${MARK_SYMBOL_ID}" viewBox="${MARK_VIEWBOX}" overflow="visible">${inner}</symbol>`;
