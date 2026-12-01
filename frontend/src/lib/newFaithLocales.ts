/**
 * The languages the New to the Faith page (/new/) is written in: one file each
 * in $lib/newFaithCopy (newFaith.test.ts checks the two lists agree). Kept in a
 * module with no imports so the menus ($lib/contentNav) can ask it without
 * pulling the page's copy or its helpers into every page.
 */
export const NEW_FAITH_LOCALES = [
	'en',
	'es',
	'fr',
	'pt',
	'sw',
	'am',
	'lg',
	'ar',
	'hi',
	'ja',
	'ko',
	'vi',
	'ru',
	'uk'
] as const;

export const NEW_FAITH_PATH = '/new';

/** Whether the page exists in `locale` (no English fallback). */
export const newFaithIn = (locale: string): boolean =>
	(NEW_FAITH_LOCALES as readonly string[]).includes(locale);
