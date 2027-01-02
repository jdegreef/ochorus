import { browser } from '$app/env';
import type { ReaderFont } from './readerPrefs.svelte';
import amFonts from './fonts-am.css?url';
import cjkSheets from './cjkFontSheets';
import arFonts from './fonts-ar.css?url';
import faFonts from './fonts-fa.css?url';
import hiFonts from './fonts-hi.css?url';
import paFonts from './fonts-pa.css?url';
import ukFonts from './fonts-uk.css?url';
import ruFonts from './fonts-ru.css?url';
import urFonts from './fonts-ur.css?url';
import readerFonts from './fonts-reader.css?url';

/**
 * The font stylesheets app.css does NOT carry, and who links them (app.css's
 * header says why: it is render-blocking on every page, and an @font-face
 * costs CSS bytes whether or not its font is ever drawn).
 *
 * A script's faces, by locale: the root layout links the document's own in
 * <svelte:head>, so a prerendered Arabic page has Amiri before first paint, as
 * it did when app.css carried it. The Latin locales need none.
 */
export const SCRIPT_FONTS: Readonly<Record<string, string>> = {
	ar: arFonts,
	fa: faFonts,
	hi: hiFonts,
	pa: paFonts,
	uk: ukFonts,
	am: amFonts,
	ru: ruFonts,
	ur: urFonts,
	// Korean, Japanese, Chinese — absent from the app's build, which downloads
	// those faces on demand (#lib/cjkFontSheets, #lib/cjkFonts).
	...cjkSheets
};

/** The reader's optional faces (fonts-reader.css). */
export const READER_FONTS_SHEET = readerFonts;

/** Reader faces whose files live in fonts-reader.css. The others are the house
 *  tokens or faces app.css declares for its own reasons — EB Garamond (a cover
 *  face, and the "classic" site style, upright and italic) and Atkinson (the
 *  "hyperlegible" site style). fontStacks.test.ts holds this list to the files. */
export const READER_SHEET_FONTS: readonly ReaderFont[] = [
	'literata',
	'sourceSerif',
	'lora',
	'baskerville',
	'merriweather',
	'dyslexic'
];

/**
 * Link a stylesheet into <head>, once. Client-only and never removed: a sheet
 * of @font-face rules does nothing until a glyph asks for one, so leaving it
 * after the choice changes costs nothing, and re-adding it would refetch. A
 * <link> the layout server-rendered counts as already linked.
 */
export function linkSheet(href: string): void {
	if (!browser) return;
	for (const l of document.head.querySelectorAll<HTMLLinkElement>('link[rel="stylesheet"]')) {
		if (l.getAttribute('href') === href) return;
	}
	const link = document.createElement('link');
	link.rel = 'stylesheet';
	link.href = href;
	document.head.append(link);
}

/** Link a content language's script faces when it has its own sheet — for a
 *  page that draws covers in other scripts than its own (/for's languages
 *  band; admin takes them all). A Latin language is a no-op. So, in the app,
 *  is Chinese, Japanese or Korean: a pack is ~12 MB, too much to fetch for a
 *  cover or a name in a script the reader does not read, so that text draws
 *  in the phone's own CJK font, unless the pack is already on the phone for
 *  the reader's own use (#lib/cjkFonts). */
export function linkScriptFonts(language: string): void {
	const href = SCRIPT_FONTS[language];
	if (href) linkSheet(href);
}
