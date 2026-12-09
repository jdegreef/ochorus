#!/usr/bin/env node
/**
 * Publish the Chinese, Japanese and Korean woff2 slices at stable paths on the
 * website — `build/fonts/cjk/<file>` — for the native app, which downloads a
 * language's pack from there the first time it needs it instead of carrying
 * ~37 MB of fonts in every install (cjk-fonts.js; MOBILE.md, "CJK fonts in
 * the app"). A `postbuild` step of the website build.
 *
 * The website's own pages never ask for these: they link `fonts-<lang>.css`,
 * whose slices Vite hashes under /_app/immutable/. Those names change with a
 * build and are not what an installed app was built against, so the app gets
 * its own unhashed copy whose names follow @fontsource's alone. Keep these
 * paths: an app installed today asks for them for as long as it is kept
 * (cjkFontPacks.test.ts fingerprints them, so a @fontsource bump that renames
 * or re-cuts a slice fails the build instead of breaking installed apps).
 */

import { copyFileSync, existsSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { CJK_FONT_DIR, allSliceFiles, packageDir } from '../cjk-fonts.js';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'build', CJK_FONT_DIR);

if (!existsSync(join(ROOT, 'build'))) {
	console.error('build-cjk-fonts: build/ is missing — run after `vite build`.');
	process.exit(1);
}
mkdirSync(OUT, { recursive: true });
const files = allSliceFiles();
for (const [pkg, file] of files)
	copyFileSync(join(packageDir(pkg), 'files', file), join(OUT, file));
console.log(`build-cjk-fonts: ${files.length} woff2 slices → build/${CJK_FONT_DIR}/`);
