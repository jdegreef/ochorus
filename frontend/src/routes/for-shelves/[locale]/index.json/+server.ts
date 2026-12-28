/**
 * The /for/ index's snapshot in a language besides English
 * (/for-shelves/fr/index.json), from that language's own book list.
 */
import { error, json } from '@sveltejs/kit';
import { FOR_LOCALES, forLocale } from '#lib/forLinks.ts';
import { buildForIndex } from '#lib/forShelves.ts';
import type { EntryGenerator } from './$types';

export const prerender = true;

export const entries: EntryGenerator = () =>
	FOR_LOCALES.filter((l) => l !== 'en').map((locale) => ({ locale }));

export async function GET({ params, fetch }) {
	const locale = forLocale(params.locale);
	if (locale === 'en' || locale !== params.locale) error(404, `No index for '${params.locale}'.`);
	return json(await buildForIndex(locale, fetch));
}
