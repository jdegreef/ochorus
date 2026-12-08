import mark from './ochorus-mark.svg?raw';

/**
 * The bare mark's paths, for BrandGlyph / QuillLoader. Loaded by
 * BrandSprite AFTER mount (a dynamic import), not in the root bundle: every
 * user of it is small and drawn late (a loader, a watermark, a colophon), and
 * a <use> whose symbol arrives a moment later simply starts drawing then.
 */
const inner = mark
	.replace(/<!--[\s\S]*?-->/g, '')
	.replace(/<svg\b[^>]*>/, '')
	.replace(/<\/svg>\s*$/, '')
	.trim();

/** The mark's paths, poured into the <symbol> BrandSprite always renders
 *  (empty until this loads, so the prerender's link check finds its id). */
export const MARK_PATHS = inner;
