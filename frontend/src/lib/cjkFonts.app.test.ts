import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

// The native app's view of $lib/cjkFonts: the platform's offline files stood
// in for, `FontFace` / `document.fonts` (not in jsdom) recorded. The packs
// are the real ones (vitest.config.ts runs cjkFontsPlugin).
const p = vi.hoisted(() => ({
	saveFile: vi.fn(),
	del: vi.fn(),
	base: vi.fn(),
	locale: 'en'
}));

vi.mock('./platform', () => ({
	IS_APP: true,
	APP_ASSET_ORIGIN: 'https://ochorus.com',
	offlineSaveFile: p.saveFile,
	offlineDelete: p.del,
	offlineFileBase: p.base
}));
vi.mock('$lib/paraglide/runtime', () => ({ getLocale: () => p.locale }));

class FakeFace {
	constructor(
		public family: string,
		public source: string,
		public descriptors: FontFaceDescriptors
	) {}
}
const fonts = new Set<FakeFace>();

const BASE = 'https://localhost/_capacitor_file_/data/user/0/com.ochorus.app/files/offline';
const JA_FILES = 2 * 2 * 124; // serif + sans, 400 + 700, 124 slices

let m: typeof import('./cjkFonts');
const { OFFLINE_BOOKS_KEY } = await import('./offlineList');

const online = (v: boolean) =>
	Object.defineProperty(navigator, 'onLine', { value: v, configurable: true });
const languages = (v: string[]) =>
	Object.defineProperty(navigator, 'languages', { value: v, configurable: true });
const books = (...langs: string[]) =>
	localStorage.setItem(
		OFFLINE_BOOKS_KEY,
		JSON.stringify(langs.map((language) => ({ slug: 'x', language })))
	);
const installed = () => JSON.parse(localStorage.getItem('ochorus:cjk-fonts') ?? '{}');
/** A new launch: the module's in-memory state starts over, storage stays. */
const relaunch = async () => {
	vi.resetModules();
	fonts.clear();
	m = await import('./cjkFonts');
};

beforeEach(async () => {
	localStorage.clear();
	p.locale = 'en';
	p.saveFile.mockReset().mockResolvedValue(true);
	p.del.mockReset().mockResolvedValue(undefined);
	p.base.mockReset().mockResolvedValue(BASE);
	online(true);
	languages(['en-US']);
	vi.stubGlobal('FontFace', FakeFace);
	Object.defineProperty(document, 'fonts', { value: fonts, configurable: true });
	await relaunch();
});
afterEach(() => vi.unstubAllGlobals());

describe('which languages a phone needs', () => {
	it('maps any tag of the three languages to its pack', () => {
		expect(m.cjkOf('ja-JP')).toBe('ja');
		expect(m.cjkOf('zh-Hant-TW')).toBe('zh');
		expect(m.cjkOf('ko')).toBe('ko');
		expect(m.cjkOf('en-US')).toBeNull();
		expect(m.cjkOf(undefined)).toBeNull();
	});

	it("is the locale's, the phone's first language's and every downloaded book's", () => {
		expect(m.neededCjk('en', ['en-US', 'ja-JP'], [{ language: 'es' }])).toEqual(new Set());
		expect(m.neededCjk('ko', ['zh-CN'], [{ language: 'ja' }])).toEqual(new Set(['ko', 'zh', 'ja']));
	});
});

describe('ensureCjkFonts', () => {
	it('downloads the whole pack from the website, records it, and registers each slice', async () => {
		await m.ensureCjkFonts('ja');

		expect(p.saveFile).toHaveBeenCalledTimes(JA_FILES);
		expect(p.saveFile).toHaveBeenCalledWith(
			'fonts/noto-sans-jp-0-400-normal.woff2',
			'https://ochorus.com/fonts/cjk/noto-sans-jp-0-400-normal.woff2'
		);
		expect(installed().ja).toHaveLength(JA_FILES);
		expect(fonts.size).toBe(JA_FILES);
		const face = [...fonts].find((f) => f.source.includes('noto-serif-jp-0-700-normal'))!;
		expect(face.family).toBe('Noto Serif JP');
		expect(face.source).toBe(
			`url("${BASE}/fonts/noto-serif-jp-0-700-normal.woff2") format("woff2")`
		);
		expect(face.descriptors).toMatchObject({ weight: '700', style: 'normal', display: 'swap' });
		expect(face.descriptors.unicodeRange).toMatch(/^U\+/);
	});

	it('does nothing more once a pack is in, and asks for it once however often it is called', async () => {
		await Promise.all([m.ensureCjkFonts('ja'), m.ensureCjkFonts('ja')]);
		await m.ensureCjkFonts('ja');
		expect(p.saveFile).toHaveBeenCalledTimes(JA_FILES);
	});

	it('registers a pack already on the phone at the next launch without downloading it', async () => {
		await m.ensureCjkFonts('ko');
		await relaunch();
		p.saveFile.mockClear();

		await m.ensureCjkFonts('ko');
		expect(p.saveFile).not.toHaveBeenCalled();
		expect(fonts.size).toBe(installed().ko.length);
	});

	it('offline, registers what it has and downloads nothing', async () => {
		online(false);
		await m.ensureCjkFonts('zh');
		expect(p.saveFile).not.toHaveBeenCalled();
		expect(fonts.size).toBe(0);
	});

	it('keeps what arrived, fetches only the rest later, and does not hammer a failing server', async () => {
		p.saveFile.mockImplementation(async (file: string) => !file.includes('-700-'));
		await m.ensureCjkFonts('ja');
		expect(installed().ja).toHaveLength(JA_FILES / 2);
		expect(fonts.size).toBe(JA_FILES / 2);

		// Right away (the layout asks on every navigation): no new attempt.
		p.saveFile.mockClear().mockResolvedValue(true);
		await m.ensureCjkFonts('ja');
		expect(p.saveFile).not.toHaveBeenCalled();

		// Later: only the missing half.
		vi.useFakeTimers({ toFake: ['Date'] });
		vi.setSystemTime(Date.now() + 6 * 60_000);
		await m.ensureCjkFonts('ja');
		vi.useRealTimers();
		expect(p.saveFile).toHaveBeenCalledTimes(JA_FILES / 2);
		expect(p.saveFile.mock.calls.every(([file]) => file.includes('-700-'))).toBe(true);
		expect(installed().ja).toHaveLength(JA_FILES);
	});

	it('saves the first file alone, so the folders exist before the parallel downloads', async () => {
		let running = 0;
		const overlap: number[] = [];
		p.saveFile.mockImplementation(async () => {
			overlap.push(++running);
			await new Promise((r) => setTimeout(r, 1));
			running--;
			return true;
		});
		await m.ensureCjkFonts('ja');
		expect(overlap[0]).toBe(1);
		expect(overlap[1]).toBe(1);
		expect(Math.max(...overlap)).toBe(6);
	});

	it('ignores every other language', async () => {
		await m.ensureCjkFonts('en');
		await m.ensureCjkFonts('ar');
		expect(p.saveFile).not.toHaveBeenCalled();
	});
});

describe('cjkFontsFor (launch and locale changes)', () => {
	it("fetches the phone's own language and downloaded books' — nothing for an English reader", async () => {
		m.cjkFontsFor('en');
		await new Promise((r) => setTimeout(r, 20));
		expect(p.saveFile).not.toHaveBeenCalled();

		languages(['ja-JP', 'en-US']);
		books('ko');
		m.cjkFontsFor('en');
		await vi.waitFor(() => expect(Object.keys(installed()).sort()).toEqual(['ja', 'ko']));
	});

	it("leaves out the phone's language when it asks to save data", async () => {
		languages(['ja-JP']);
		Object.defineProperty(navigator, 'connection', {
			value: { saveData: true },
			configurable: true
		});
		try {
			m.cjkFontsFor('en');
			await new Promise((r) => setTimeout(r, 20));
			expect(p.saveFile).not.toHaveBeenCalled();
		} finally {
			Object.defineProperty(navigator, 'connection', { value: undefined, configurable: true });
		}
	});
});

describe('pruneCjkFonts (after a downloaded book is removed)', () => {
	it('deletes a pack nothing needs, and its registered faces', async () => {
		await m.ensureCjkFonts('ja');
		const files = installed().ja as string[];
		books('es');

		await m.pruneCjkFonts();
		expect(installed().ja).toBeUndefined();
		expect(p.del).toHaveBeenCalledWith(files.map((f) => `fonts/${f}`));
		expect(fonts.size).toBe(0);
	});

	it('keeps a pack that a remaining book, the locale or the phone still needs', async () => {
		await m.ensureCjkFonts('ja');
		await m.ensureCjkFonts('ko');
		await m.ensureCjkFonts('zh');
		books('ja');
		p.locale = 'ko';
		languages(['zh-CN']);

		await m.pruneCjkFonts();
		expect(Object.keys(installed()).sort()).toEqual(['ja', 'ko', 'zh']);
		expect(p.del).not.toHaveBeenCalled();
	});
});
