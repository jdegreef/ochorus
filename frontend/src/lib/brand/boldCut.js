/**
 * The logo's "bold cut": the SAME traced book-and-quill, drawn with an outline
 * in its own colour so every hairline gains weight. Used only where the mark is
 * small (64px and below: the favicon, app icons, avatars, the loader, the
 * end-of-book colophon). At header size and up, the original hairline stays.
 *
 * Plain JS on purpose: scripts/generate-icons.mjs (Node, no TS) and the
 * Svelte components read the same weights, so a raster icon and the live mark
 * at the same size come out identical.
 */

/** The mark's viewBox size (ochorus-mark.svg, "0 0 612.7 616.3"). */
export const MARK_W = 612.7;
export const MARK_H = 616.3;

/**
 * Outline width in ARTWORK units for a mark drawn `px` pixels across. The
 * smaller the mark, the heavier the outline (about one extra screen pixel),
 * capped so the big sizes keep the hand-drawn line.
 * @param {number} px
 */
export function boldStroke(px) {
	return Math.min(38, Math.round((0.95 * 720) / Math.max(px, 1) + 5));
}

/**
 * Room to leave round the artwork so the outline is never clipped: half the
 * stroke plus a hair.
 * @param {number} px
 */
export function boldPad(px) {
	return Math.ceil(boldStroke(px) / 2) + 2;
}
