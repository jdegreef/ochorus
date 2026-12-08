import { describe, expect, it } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import {
	CJK_FONT_PACKAGES,
	CJK_WEIGHTS,
	allSliceFiles,
	cjkPack,
	packageDir,
	parseFaces
} from '../../cjk-fonts.js';
import { CJK_LANGS, packFiles } from '../../cjk-font-packs.js';

const face = (pkg: string, id: string, weight: number, range: string, family = 'Noto Sans JP') => `
/* ${pkg}-[${id}]-${weight}-normal */
@font-face {
  font-family: '${family}';
  font-style: normal;
  font-display: swap;
  font-weight: ${weight};
  src: url(./files/${pkg}-${id}-${weight}-normal.woff2) format('woff2'), url(./files/${pkg}-${id}-${weight}-normal.woff) format('woff');
  unicode-range: ${range};
}`;

describe('parseFaces', () => {
	it('reads family, weight, woff2 file and unicode-range', () => {
		expect(parseFaces(face('noto-sans-jp', '12', 400, 'U+4e00-4e09,U+4e0b'))).toEqual([
			{
				family: 'Noto Sans JP',
				weight: 400,
				file: 'noto-sans-jp-12-400-normal.woff2',
				range: 'U+4e00-4e09,U+4e0b'
			}
		]);
	});

	it('refuses a rule it cannot read rather than guessing', () => {
		expect(() => parseFaces('@font-face { font-family: X; }')).toThrow(/unreadable/);
	});
});

describe('cjkPack', () => {
	it('builds one slice list shared by every face, including hyphenated ids', () => {
		const sheet = (pkg: string, w: number) =>
			face(pkg, '0', w, 'U+4e00', pkg.includes('serif') ? 'Noto Serif JP' : 'Noto Sans JP') +
			face(
				pkg,
				'latin-ext',
				w,
				'U+0100-02af',
				pkg.includes('serif') ? 'Noto Serif JP' : 'Noto Sans JP'
			);
		expect(cjkPack('ja', sheet)).toEqual({
			families: [
				{ family: 'Noto Serif JP', prefix: 'noto-serif-jp' },
				{ family: 'Noto Sans JP', prefix: 'noto-sans-jp' }
			],
			slices: [
				{ id: '0', range: 'U+4e00' },
				{ id: 'latin-ext', range: 'U+0100-02af' }
			]
		});
	});

	it('fails the build when one face is sliced differently', () => {
		const sheet = (pkg: string, w: number) =>
			face(pkg, '0', w, pkg === 'noto-sans-jp' && w === 700 ? 'U+4e01' : 'U+4e00');
		expect(() => cjkPack('ja', sheet)).toThrow(/not sliced like/);
	});

	it('knows only the languages it has packages for', () => {
		expect(() => cjkPack('ar')).toThrow(/no pack/);
		expect(Object.keys(CJK_FONT_PACKAGES).sort()).toEqual([...CJK_LANGS].sort());
	});
});

describe('the installed packs', () => {
	it('match what each fonts-<lang>.css imports, so the app and the website draw the same faces', () => {
		for (const [lang, pkgs] of Object.entries(CJK_FONT_PACKAGES)) {
			const sheet = readFileSync(join(__dirname, `fonts-${lang}.css`), 'utf8');
			const imported = [...sheet.matchAll(/@import '@fontsource\/([^/]+)\/(\d+)\.css'/g)].map(
				(m) => `${m[1]}/${m[2]}`
			);
			expect(imported.sort()).toEqual(
				pkgs.flatMap((p) => CJK_WEIGHTS.map((w) => `${p}/${w}`)).sort()
			);
		}
	});

	it('name a file on disk for every slice the app will ask the website for', () => {
		const files = allSliceFiles();
		expect(files.length).toBeGreaterThan(1000);
		for (const [pkg, file] of files)
			expect(existsSync(join(packageDir(pkg), 'files', file)), file).toBe(true);
	});

	// An app installed today asks the website for these exact files, with these
	// ranges, for as long as it is kept. A @fontsource bump (Dependabot's weekly
	// group) that renames or re-cuts a slice would leave every installed app
	// asking for files the website no longer publishes. So a change here is a
	// release decision, not a routine bump: keep the old files published beside
	// the new ones (build-cjk-fonts.mjs) until no installed app asks for them,
	// then update the fingerprint.
	it('stay the files every installed app asks for', () => {
		const fingerprint = Object.fromEntries(
			CJK_LANGS.map((lang) => {
				const files = packFiles(cjkPack(lang)).map((f) => [f.file, f.family, f.weight, f.range]);
				return [
					lang,
					createHash('sha256').update(JSON.stringify(files)).digest('hex').slice(0, 16)
				];
			})
		);
		expect(fingerprint).toEqual({
			ja: '962f50ec98a9d6c3',
			ko: 'd98ad5302495d53d',
			zh: '3554d2188fe7cc03'
		});
	});
});
