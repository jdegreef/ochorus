/**
 * Chinese, Japanese and Korean fonts in the native app, downloaded when a
 * reader needs them instead of bundled into every install (MOBILE.md, "CJK
 * fonts in the app").
 *
 * The six Noto faces (serif + sans, 400 + 700, per language) are ~37 MB of
 * woff2 — most of what the app once weighed — and a reader of any other
 * language never draws a glyph of them. So the app build leaves them out
 * (vite.config.ts, `cjkFonts`), the website publishes their slices at
 * `/fonts/cjk/<file>` (scripts/build-cjk-fonts.mjs), and this module fetches
 * a language's pack onto the phone the first time it is needed:
 *
 * - **at launch**, for the app's locale, the phone's own language (unless the
 *   reader asked the phone to save data), and every downloaded book's;
 * - **on a switch** to Chinese, Japanese or Korean (the root layout);
 * - **with a download** of a book in one ($lib/offlineBooks).
 *
 * Removing a downloaded book drops a pack nothing needs any more
 * (`pruneCjkFonts`). Until a pack has arrived, text in that script draws in
 * the phone's own font (Android and iOS both ship CJK faces), so nothing is
 * ever blank — it only changes face once the pack is in.
 *
 * Files are fetched natively (`offlineSaveFile`, as a downloaded book's
 * images are) into the app's offline folder and registered with the CSS Font
 * Loading API, one `FontFace` per slice with its `unicode-range`, under the
 * family names app.css's stacks already list. Served from the app's own
 * origin, so CSP `font-src 'self'` admits them; registered, not injected as
 * CSS, so `style-src` is untouched. The browser still loads only the slices a
 * page draws. The website never runs this: every entry checks `IS_APP`.
 */
import { getLocale } from '$lib/paraglide/runtime';
import { inPool } from './inPool';
import { readOfflineList } from './offlineList';
import { readJSON, writeJSON } from './persisted';
import {
	APP_ASSET_ORIGIN,
	IS_APP,
	offlineDelete,
	offlineFileBase,
	offlineSaveFile
} from './platform';
import { fontFile, offlineFileUrl } from './platform/offlineFiles';

export const CJK_LANGS = ['ja', 'ko', 'zh'] as const;
export type CjkLang = (typeof CJK_LANGS)[number];

/** A language's pack (cjk-fonts.js `cjkPack`): its faces, and the slices
 *  every face is cut into — `<prefix>-<id>-<weight>-normal.woff2` covers
 *  `range`. */
export interface CjkPack {
	families: { family: string; prefix: string }[];
	weights: number[];
	slices: { id: string; range: string }[];
}

/** One woff2 of a pack, as registered. */
export interface CjkFontFile {
	file: string;
	family: string;
	weight: number;
	range: string;
}

/** What is on the phone: each language's files that arrived. localStorage,
 *  like the downloaded books' list — a few hundred names per language. */
export const CJK_FONTS_KEY = 'ochorus:cjk-fonts';
type Installed = Partial<Record<CjkLang, string[]>>;

/** The website folder the slices are published under (cjk-fonts.js `CJK_FONT_DIR`). */
const SITE_DIR = '/fonts/cjk/';
/** Downloads at a time: a pack is ~500 small files. */
const PARALLEL = 6;
/** After an attempt that left files missing, how long before another — the
 *  layout asks on every navigation, and a failing server should not be asked
 *  for hundreds of files on each. */
const RETRY_MS = 5 * 60_000;

export const isCjk = (lang: string): lang is CjkLang =>
	(CJK_LANGS as readonly string[]).includes(lang);

/** The pack's language for a BCP 47 tag (`ja-JP`, `zh-Hant-TW`, `ko`), if any.
 *  Every Chinese tag maps to the one Chinese pack, Simplified. */
export function cjkOf(tag: string | undefined): CjkLang | null {
	const lang = (tag ?? '').toLowerCase().split(/[-_]/)[0];
	return isCjk(lang) ? lang : null;
}

/** The languages whose fonts this phone should hold: the app's locale, the
 *  phone's first language (`deviceLangs`, empty to leave it out), and every
 *  downloaded book's. */
export function neededCjk(
	locale: string,
	deviceLangs: readonly string[],
	books: readonly { language: string }[]
): Set<CjkLang> {
	const out = new Set<CjkLang>();
	for (const tag of [locale, deviceLangs[0], ...books.map((b) => b.language)]) {
		const lang = cjkOf(tag);
		if (lang) out.add(lang);
	}
	return out;
}

/** Every woff2 of a pack: each face, at each weight, in each slice. */
export function packFiles(pack: CjkPack): CjkFontFile[] {
	return pack.families.flatMap(({ family, prefix }) =>
		pack.weights.flatMap((weight) =>
			pack.slices.map(({ id, range }) => ({
				file: `${prefix}-${id}-${weight}-normal.woff2`,
				family,
				weight,
				range
			}))
		)
	);
}

/** A language's pack: its own chunk, fetched from the bundle on first use. */
function loadPack(lang: CjkLang): Promise<CjkPack> {
	const mod =
		lang === 'ja'
			? import('virtual:cjk-fonts/ja')
			: lang === 'ko'
				? import('virtual:cjk-fonts/ko')
				: import('virtual:cjk-fonts/zh');
	return mod.then((m) => m.default);
}

const readInstalled = (): Installed => {
	const raw = readJSON<Installed>(CJK_FONTS_KEY, {});
	return raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : {};
};

/** Record `lang`'s files (re-read first: another language may have changed). */
function recordInstalled(lang: CjkLang, files: string[] | undefined): void {
	const all = readInstalled();
	if (files?.length) all[lang] = files;
	else delete all[lang];
	writeJSON(CJK_FONTS_KEY, all);
}

/** The FontFaces this launch registered, by file. */
const faces = new Map<string, FontFace>();
/** Languages whose whole pack is registered this launch: nothing left to do. */
const ready = new Set<CjkLang>();
const inflight = new Map<CjkLang, Promise<void>>();
/** When each language's last download attempt ended short. */
const triedAt = new Map<CjkLang, number>();

function register(files: CjkFontFile[], base: string): void {
	for (const f of files) {
		if (faces.has(f.file)) continue;
		const face = new FontFace(
			f.family,
			`url("${offlineFileUrl(base, fontFile(f.file))}") format("woff2")`,
			{
				weight: String(f.weight),
				style: 'normal',
				unicodeRange: f.range,
				display: 'swap'
			}
		);
		document.fonts.add(face);
		faces.set(f.file, face);
	}
}

async function install(lang: CjkLang): Promise<void> {
	const all = packFiles(await loadPack(lang));
	const have = new Set(readInstalled()[lang] ?? []);
	const base = await offlineFileBase();
	if (base)
		register(
			all.filter((f) => have.has(f.file)),
			base
		);
	const missing = all.filter((f) => !have.has(f.file));
	const resting = Date.now() - (triedAt.get(lang) ?? -Infinity) < RETRY_MS;
	if (missing.length && navigator.onLine && !resting) {
		const save = async (f: CjkFontFile) => {
			if (await offlineSaveFile(fontFile(f.file), `${APP_ASSET_ORIGIN}${SITE_DIR}${f.file}`))
				have.add(f.file);
		};
		// The first file alone: it creates the folders the rest land in, and
		// several downloads creating the same folder at once can fail on it (seen
		// with Capacitor's web Filesystem: the first parallel batch lost a few).
		const [first, ...rest] = missing;
		await save(first);
		await inPool(rest, PARALLEL, save);
		recordInstalled(
			lang,
			all.filter((f) => have.has(f.file)).map((f) => f.file)
		);
		// Registered once the attempt is over, not slice by slice, so a page
		// changes face once rather than glyph range by glyph range.
		if (base)
			register(
				all.filter((f) => have.has(f.file)),
				base
			);
		if (all.some((f) => !have.has(f.file))) triedAt.set(lang, Date.now());
	}
	if (base && all.every((f) => faces.has(f.file))) ready.add(lang);
}

/**
 * Make `lang`'s fonts available, downloading what the phone lacks (online
 * only — offline it registers what it has, and the rest waits for the next
 * call). Never rejects. A no-op on the website and for any other language.
 */
export function ensureCjkFonts(lang: string): Promise<void> {
	if (!IS_APP || !isCjk(lang) || ready.has(lang)) return Promise.resolve();
	let run = inflight.get(lang);
	if (!run) {
		run = install(lang)
			.catch(() => {})
			.finally(() => inflight.delete(lang));
		inflight.set(lang, run);
	}
	return run;
}

/** The phone's languages, left out when the reader asked it to save data:
 *  then only an explicit need (the app's language, a download) fetches a pack. */
function deviceLangs(): readonly string[] {
	const conn = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection;
	return conn?.saveData ? [] : navigator.languages;
}

/** Every pack this phone should hold for `locale` (the root layout, at launch
 *  and as the locale changes). */
export function cjkFontsFor(locale: string): void {
	if (!IS_APP) return;
	for (const lang of neededCjk(locale, deviceLangs(), readOfflineList())) void ensureCjkFonts(lang);
}

/**
 * Delete the packs nothing needs any more — after a downloaded book is
 * removed. A pack still downloading is left alone (its next need would only
 * fetch it again).
 */
export async function pruneCjkFonts(): Promise<void> {
	if (!IS_APP) return;
	const keep = neededCjk(getLocale(), navigator.languages, readOfflineList());
	const installed = readInstalled();
	for (const lang of CJK_LANGS) {
		const files = installed[lang];
		if (!files || keep.has(lang) || inflight.has(lang)) continue;
		recordInstalled(lang, undefined);
		ready.delete(lang);
		for (const file of files) {
			const face = faces.get(file);
			if (face) document.fonts.delete(face);
			faces.delete(file);
		}
		await offlineDelete(files.map(fontFile));
	}
}
