import { building } from '$app/env';
import { error } from '@sveltejs/kit';
import { getLang } from '#lib/lang.svelte.ts';
import { IS_APP } from '#lib/platform/index.ts';
import {
	loadCopy,
	loadNewFaithData,
	newFaithData,
	newFaithIn,
	type NewFaithData
} from '#lib/newFaith.ts';
import type { PageLoad } from './$types';

// New to the Faith (#lib/newFaith): prerendered to [/<l>]/new/index.html in
// each language it is written in (kit.config.js seeds them), so its links
// carry the slash (isSlashedPath). A language with no copy file has no page.
export const prerender = true;
export const trailingSlash = 'always';

/** Every section empty: the page still has its words. */
const NONE = newFaithData({
	books: null,
	articles: null,
	plans: null,
	authors: null,
	sermons: null
});

/** The page's sections: the build's snapshot (routes/new-data), or in the app,
 *  which has none, the live lists. Loud while building, as the "Ochorus for …"
 *  pages are, so a page can't ship with its shelves silently missing; at
 *  runtime a failure costs the sections, not the page. */
async function sections(lang: string, fetch: typeof globalThis.fetch): Promise<NewFaithData> {
	try {
		if (IS_APP) return await loadNewFaithData(lang);
		const res = await fetch(`/new-data/${lang}.json`);
		if (!res.ok) throw new Error(`/new-data/${lang}.json: ${res.status}`);
		return { ...NONE, ...((await res.json()) as NewFaithData) };
	} catch (err) {
		if (building) throw err;
		return NONE;
	}
}

export const load: PageLoad = async ({ fetch }) => {
	const lang = getLang();
	if (!newFaithIn(lang)) error(404, 'Not found');
	const [copy, data] = await Promise.all([loadCopy(lang), sections(lang, fetch)]);
	if (!copy) error(404, 'Not found');
	return { lang, copy, ...data };
};
