/**
 * Build-time side of the Chinese, Japanese and Korean fonts the native app
 * downloads on demand (MOBILE.md, "CJK fonts in the app"). Which faces make
 * each pack, and what their files are called, is cjk-font-packs.js; this
 * reads them from the installed @fontsource sheets, for:
 *
 *   * scripts/build-cjk-fonts.mjs, which copies every slice into the website's
 *     build at `/fonts/cjk/<file>`, where the app fetches them;
 *   * `cjkFontsPlugin` (vite.config.ts), which serves each language's slice
 *     list to the app as `virtual:cjk-fonts/<lang>` ($lib/cjkFonts) and keeps
 *     the CJK stylesheets (~37 MB of woff2) out of the app build.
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

import { CJK_FONT_PACKAGES, CJK_LANGS, CJK_WEIGHTS, packFiles } from './cjk-font-packs.js';

export { CJK_FONT_DIR, CJK_FONT_PACKAGES, CJK_WEIGHTS } from './cjk-font-packs.js';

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
 * One language's pack (cjk-font-packs.js `CjkPack`): each face's family and
 * file prefix, and the slices every face shares. Throws if the faces are not
 * cut alike — the app would then declare a slice for glyphs its file does not
 * hold.
 * @param {string} lang a key of CJK_FONT_PACKAGES
 * @param {(pkg: string, weight: number) => string} [readSheet]
 * @returns {import('./cjk-font-packs.js').CjkPack}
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
			if (weight === CJK_WEIGHTS[0]) families.push({ family: faces[0].family, prefix: pkg });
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
	return { families, slices: [...(slices ?? [])].map(([id, range]) => ({ id, range })) };
}

/** Every woff2 the website must serve, as [package, file] pairs. */
export const allSliceFiles = () =>
	CJK_LANGS.flatMap((lang) => packFiles(cjkPack(lang)).map((f) => [f.prefix, f.file]));

const VIRTUAL = 'virtual:cjk-fonts/';
/** The module that imports the three CJK stylesheets (`?url`). */
const SHEETS_MODULE = /[\\/]src[\\/]lib[\\/]cjkFontSheets\.ts$/;

/**
 * The Vite plugin (vite.config.ts; vitest.config.ts, so tests read the real
 * packs):
 *
 * - `virtual:cjk-fonts/<lang>`: that language's pack (`cjkPack`) — its own
 *   chunk, imported by the app only, only for a language it downloads.
 * - `app` builds only: `$lib/cjkFontSheets` — the one module that imports
 *   `fonts-ja.css`, `fonts-ko.css` and `fonts-zh.css` — loads as an empty map,
 *   so their woff2 never enter build-app/ and `SCRIPT_FONTS` ($lib/fontSheets)
 *   has no sheet for those locales. The website build is untouched.
 * @param {{ app: boolean }} opts
 * @returns {import('vite').Plugin}
 */
export const cjkFontsPlugin = ({ app }) => ({
	name: 'cjk-fonts',
	enforce: 'pre',
	resolveId(source) {
		return source.startsWith(VIRTUAL) ? `\0${source}` : null;
	},
	load(id) {
		if (app && SHEETS_MODULE.test(id)) return 'export default {};';
		if (!id.startsWith(`\0${VIRTUAL}`)) return null;
		return `export default ${JSON.stringify(cjkPack(id.slice(VIRTUAL.length + 1)))};`;
	}
});
