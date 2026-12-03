/**
 * The Chinese, Japanese and Korean webfonts the native app downloads on demand
 * instead of bundling (MOBILE.md, "CJK fonts in the app"). Plain data plus a
 * parser, read by both halves of that promise so they cannot disagree:
 *
 *   * scripts/build-cjk-fonts.mjs copies these packages' woff2 slices into the
 *     website's build, at `/fonts/cjk/<file>`, where the app fetches them;
 *   * `cjkFontsPlugin` (vite.config.ts) serves each language's slice list to
 *     the app as `virtual:cjk-fonts/<lang>` ($lib/cjkFonts), and stubs the
 *     three `fonts-<lang>.css` sheets out of the app build so their ~37 MB of
 *     woff2 never enter build-app/.
 *
 * The website is unchanged: it still links `fonts-<lang>.css` on that
 * language's pages and the browser fetches only the slices a page draws.
 *
 * A CJK face is split by @fontsource into ~100–120 numbered unicode-range
 * slices (plus latin / cyrillic / vietnamese ones). Every face of a language —
 * serif and sans, 400 and 700 — is cut into the SAME slices, so a pack is one
 * slice list times its faces; `cjkPack` checks that rather than assuming it.
 */

import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';

/** Locale → the @fontsource packages its `fonts-<locale>.css` imports. */
export const CJK_FONT_PACKAGES = {
	ja: ['noto-serif-jp', 'noto-sans-jp'],
	ko: ['noto-serif-kr', 'noto-sans-kr'],
	zh: ['noto-serif-sc', 'noto-sans-sc']
};

/** The weights `fonts-<locale>.css` imports for each package. */
export const CJK_WEIGHTS = [400, 700];

/** Where the website serves the slices (under build/), and the app asks. */
export const CJK_FONT_DIR = 'fonts/cjk';

const require = createRequire(import.meta.url);

/** An installed @fontsource package's folder. @param {string} pkg */
export const packageDir = (pkg) => dirname(require.resolve(`@fontsource/${pkg}/package.json`));

/**
 * The `@font-face` rules of one @fontsource weight sheet.
 * @param {string} css
 * @returns {{ family: string, weight: number, file: string, range: string }[]}
 */
export function parseFaces(css) {
	return [...css.matchAll(/@font-face\s*\{([^}]*)\}/g)].map(([, block]) => {
		const get = (/** @type {string} */ prop) =>
			new RegExp(`${prop}:\\s*([^;]+);`).exec(block)?.[1].trim() ?? '';
		const file = /url\(\.\/files\/([^)]+\.woff2)\)/.exec(block)?.[1];
		const family = get('font-family').replace(/^['"]|['"]$/g, '');
		const weight = Number(get('font-weight'));
		const range = get('unicode-range');
		if (!file || !family || !weight || !range)
			throw new Error(`cjk-fonts: unreadable @font-face: ${block.trim()}`);
		return { family, weight, file, range };
	});
}

/**
 * One language's pack, as the app needs it: each face's family and file
 * prefix, and the slices every face shares (`<prefix>-<id>-<weight>-normal.woff2`
 * covers `range`). Throws if the faces are not cut alike — the app would then
 * declare a slice for glyphs its file does not hold.
 * @param {string} lang a key of CJK_FONT_PACKAGES
 * @param {(pkg: string, weight: number) => string} [readSheet]
 */
export function cjkPack(
	lang,
	readSheet = (pkg, w) => readFileSync(join(packageDir(pkg), `${w}.css`), 'utf8')
) {
	const packages = CJK_FONT_PACKAGES[/** @type {keyof typeof CJK_FONT_PACKAGES} */ (lang)];
	if (!packages) throw new Error(`cjk-fonts: no pack for "${lang}"`);
	/** @type {{ family: string, prefix: string }[]} */
	const families = [];
	/** @type {Map<string, string> | undefined} */
	let slices;
	for (const pkg of packages) {
		for (const weight of CJK_WEIGHTS) {
			const faces = parseFaces(readSheet(pkg, weight));
			/** @type {Map<string, string>} */
			const these = new Map();
			for (const f of faces) {
				const m = new RegExp(`^${pkg}-([a-z0-9-]+?)-${weight}-normal\\.woff2$`).exec(f.file);
				if (!m || f.weight !== weight)
					throw new Error(`cjk-fonts: unexpected file ${f.file} in ${pkg}/${weight}.css`);
				these.set(m[1], f.range);
			}
			if (!families.some((x) => x.prefix === pkg))
				families.push({ family: faces[0].family, prefix: pkg });
			if (!slices) slices = these;
			else if (
				these.size !== slices.size ||
				[...these].some(([id, range]) => slices?.get(id) !== range)
			)
				throw new Error(
					`cjk-fonts: ${pkg}/${weight}.css is not sliced like the rest of the "${lang}" pack`
				);
		}
	}
	return {
		families,
		weights: CJK_WEIGHTS,
		slices: [...(slices ?? [])].map(([id, range]) => ({ id, range }))
	};
}

/**
 * The woff2 file of one face's slice — the same name on the website and on
 * the phone.
 * @param {string} prefix @param {string} id @param {number} weight
 */
export const sliceFile = (prefix, id, weight) => `${prefix}-${id}-${weight}-normal.woff2`;

/** Every woff2 the website must serve, as [package, file] pairs. */
export function allSliceFiles() {
	return Object.keys(CJK_FONT_PACKAGES).flatMap((lang) => {
		const pack = cjkPack(lang);
		return pack.families.flatMap(({ prefix }) =>
			pack.weights.flatMap((w) => pack.slices.map(({ id }) => [prefix, sliceFile(prefix, id, w)]))
		);
	});
}

const VIRTUAL = 'virtual:cjk-fonts/';
const NO_SHEET = '\0app-no-cjk-sheet';
const CJK_SHEET = new RegExp(
	`(^|/)fonts-(${Object.keys(CJK_FONT_PACKAGES).join('|')})\\.css\\?url$`
);

/**
 * The Vite plugin (vite.config.ts; vitest.config.ts, so tests read the real
 * packs):
 *
 * - `virtual:cjk-fonts/<lang>`: that language's pack (`cjkPack`) — its own
 *   chunk, imported by the app only, only for a language it downloads.
 * - `app` builds only: `fonts-ja.css`, `fonts-ko.css` and `fonts-zh.css`
 *   (`?url`) resolve to '', so their woff2 never enter build-app/ and
 *   `SCRIPT_FONTS` ($lib/fontSheets) links nothing for those locales. The
 *   website build is untouched.
 * @param {{ app: boolean }} opts
 * @returns {import('vite').Plugin}
 */
export const cjkFontsPlugin = ({ app }) => ({
	name: 'cjk-fonts',
	enforce: 'pre',
	resolveId(source) {
		if (source.startsWith(VIRTUAL)) return `\0${source}`;
		if (app && CJK_SHEET.test(source)) return NO_SHEET;
		return null;
	},
	load(id) {
		if (id === NO_SHEET) return 'export default "";';
		if (!id.startsWith(`\0${VIRTUAL}`)) return null;
		return `export default ${JSON.stringify(cjkPack(id.slice(VIRTUAL.length + 1)))};`;
	}
});
