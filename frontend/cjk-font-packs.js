/**
 * The Chinese, Japanese and Korean font packs the native app downloads on
 * demand (MOBILE.md, "CJK fonts in the app"): which @fontsource faces make
 * each one, where the website publishes their files, and what each file is
 * called. Plain data with no Node imports — like app-assets.js — so both
 * halves read the same rule and cannot disagree:
 *
 *   * the build (cjk-fonts.js: the website's copy of the files, and the
 *     `virtual:cjk-fonts/<lang>` pack the app reads);
 *   * the app ($lib/cjkFonts: which files to fetch, and from where).
 */

/** Locale → the @fontsource packages its `fonts-<locale>.css` imports. */
export const CJK_FONT_PACKAGES = {
	ja: ['noto-serif-jp', 'noto-sans-jp'],
	ko: ['noto-serif-kr', 'noto-sans-kr'],
	zh: ['noto-serif-sc', 'noto-sans-sc']
};

/** @typedef {keyof typeof CJK_FONT_PACKAGES} CjkLang */

/** @type {readonly CjkLang[]} */
export const CJK_LANGS = /** @type {CjkLang[]} */ (Object.keys(CJK_FONT_PACKAGES));

/** The weights `fonts-<locale>.css` imports for each package. */
export const CJK_WEIGHTS = [400, 700];

/** Where the website publishes the files (under build/), and the app asks. */
export const CJK_FONT_DIR = 'fonts/cjk';

/**
 * A language's pack, as `cjkPack` (cjk-fonts.js) reads it from the @fontsource
 * sheets: each face's family and file prefix, and the slices every face is cut
 * into, each covering `range`.
 * @typedef {{ families: { family: string, prefix: string }[], slices: { id: string, range: string }[] }} CjkPack
 */

/**
 * Every woff2 of a pack — each face, at each weight, in each slice — under the
 * one name the website publishes it by and the phone saves it as.
 * @param {CjkPack} pack
 * @returns {{ file: string, family: string, prefix: string, weight: number, range: string }[]}
 */
export function packFiles(pack) {
	return pack.families.flatMap(({ family, prefix }) =>
		CJK_WEIGHTS.flatMap((weight) =>
			pack.slices.map(({ id, range }) => ({
				file: `${prefix}-${id}-${weight}-normal.woff2`,
				family,
				prefix,
				weight,
				range
			}))
		)
	);
}
