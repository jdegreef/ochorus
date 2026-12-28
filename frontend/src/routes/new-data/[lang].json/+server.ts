/**
 * New to the Faith's sections for one language (#lib/newFaith), as a static
 * JSON file written at build time: only the rows the page shows, where the
 * page's own load would inline five whole lists into its HTML.
 */
import { error, json } from '@sveltejs/kit';
import { NEW_FAITH_LOCALES, loadNewFaithData, newFaithIn } from '#lib/newFaith.ts';
import type { EntryGenerator } from './$types';

export const prerender = true;

export const entries: EntryGenerator = () => NEW_FAITH_LOCALES.map((lang) => ({ lang }));

export async function GET({ params }) {
	if (!newFaithIn(params.lang)) error(404, `No New to the Faith page in '${params.lang}'.`);
	return json(await loadNewFaithData(params.lang));
}
