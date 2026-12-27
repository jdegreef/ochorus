/**
 * Chinese, Japanese and Korean fonts in the native app, downloaded when a
 * reader needs them instead of bundled into every install (MOBILE.md, "CJK
 * fonts in the app").
 *
 * The six Noto faces (serif + sans, 400 + 700, per language) are ~37 MB of
 * woff2 — most of what the app once weighed — and a reader of any other
 * language never draws a glyph of them. So the app build leaves them out
 * (cjk-fonts.js, `cjkFontsPlugin`), the website publishes their slices at
 * `/fonts/cjk/<file>` (scripts/build-cjk-fonts.mjs), and this module fetches
 * a language's pack onto the phone the first time it is needed:
 *
 * - **at launch**, for the app's locale, the phone's own language (unless the
 *   reader asked the phone to save data), and every downloaded book's — and
 *   again on a switch of language and when the connection comes back
 *   (`startCjkFonts`, the root layout);
 * - **with a download** of a book in one (#lib/offlineBooks).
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
import { getLocale } from '#lib/paraglide/runtime.js';
import {
	CJK_FONT_DIR,
	CJK_LANGS,
	packFiles,
	type CjkLang,
	type CjkPack
} from '../../cjk-font-packs.js';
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

export { CJK_LANGS, type CjkLang, type CjkPack };
type CjkFontFile = ReturnType<typeof packFiles>[number];

/** What is on the phone: each language's files that arrived. localStorage,
 *  like the downloaded books' list — a few hundred names per language. */
export const CJK_FONTS_KEY = 'ochorus:cjk-fonts';
type Installed = Partial<Record<CjkLang, string[]>>;

/** Downloads at a time: a pack is ~500 small files. */
const PARALLEL = 6;
/** Arrivals between progress records, so an app closed mid-pack keeps (and
 *  can later prune) what it already saved. */
const RECORD_EVERY = 50;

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

/** Each language's pack: its own chunk, fetched from the bundle on first use. */
const PACKS: Record<CjkLang, () => Promise<{ default: CjkPack }>> = {
	ja: () => import('virtual:cjk-fonts/ja'),
	ko: () => import('virtual:cjk-fonts/ko'),
	zh: () => import('virtual:cjk-fonts/zh')
};
/** Each pack's files, read once a launch. */
const filesOf = new Map<CjkLang, Promise<CjkFontFile[]>>();
const packFilesOf = (lang: CjkLang): Promise<CjkFontFile[]> => {
	let files = filesOf.get(lang);
	if (!files) {
		files = PACKS[lang]().then((m) => packFiles(m.default));
		// A chunk that failed to load is asked for again next time.
		files.catch(() => filesOf.delete(lang));
		filesOf.set(lang, files);
	}
	return files;
};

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
	const all = await packFilesOf(lang);
	const have = new Set(readInstalled()[lang] ?? []);
	const present = () => all.filter((f) => have.has(f.file));
	const base = await offlineFileBase();
	if (!base) return;
	register(present(), base);
	const missing = all.filter((f) => !have.has(f.file));
	if (missing.length && navigator.onLine) {
		const record = () =>
			recordInstalled(
				lang,
				present().map((f) => f.file)
			);
		let arrived = 0;
		await inPool(missing, PARALLEL, async (f) => {
			const url = `${APP_ASSET_ORIGIN}/${CJK_FONT_DIR}/${f.file}`;
			if (!(await offlineSaveFile(fontFile(f.file), url))) return;
			have.add(f.file);
			if (++arrived % RECORD_EVERY === 0) record();
		});
		record();
		// Registered once the attempt is over, not slice by slice, so a page
		// changes face once rather than glyph range by glyph range.
		register(present(), base);
	}
	if (all.every((f) => faces.has(f.file))) ready.add(lang);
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

/** Every pack this phone should hold for `locale`. */
export function cjkFontsFor(locale: string): void {
	if (!IS_APP) return;
	for (const lang of neededCjk(locale, deviceLangs(), readOfflineList())) void ensureCjkFonts(lang);
}

let lastLocale: string | undefined;
/**
 * The root layout, at launch and on each navigation: every pack this phone
 * should hold, asked again only when the app's language changes, when the
 * connection comes back and when the app returns to the foreground (what a
 * short attempt left missing; a complete pack is a no-op). At launch it also
 * drops the packs nothing needs any more — a language the reader left.
 */
export function startCjkFonts(locale: string): void {
	if (!IS_APP || locale === lastLocale) return;
	const first = lastLocale === undefined;
	lastLocale = locale;
	cjkFontsFor(locale);
	if (!first) return;
	void pruneCjkFonts();
	const again = () => cjkFontsFor(lastLocale ?? getLocale());
	window.addEventListener('online', again);
	document.addEventListener('visibilitychange', () => {
		if (document.visibilityState === 'visible') again();
	});
}

/**
 * Delete the packs nothing needs any more — at launch, and after a downloaded
 * book is removed. `downloading` is the language of a book still on its way
 * (not yet in the downloaded list), whose pack it keeps. A pack still
 * downloading is left alone too (its next need would only fetch it again).
 */
export async function pruneCjkFonts(downloading?: string): Promise<void> {
	if (!IS_APP) return;
	const keep = neededCjk(getLocale(), navigator.languages, [
		...readOfflineList(),
		...(downloading ? [{ language: downloading }] : [])
	]);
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
