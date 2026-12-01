import { building } from '$app/environment';
import { error } from '@sveltejs/kit';
import { getLang } from '$lib/lang.svelte';
import {
	getPreachingText,
	listArticles,
	listAuthors,
	listBooks,
	listPlans,
	listSermons
} from '$lib/library-public';
import { loadCopy, newFaithData } from '$lib/newFaith';
import { HOLD_VERSES, VERSES_LANG, heldVerse } from '$lib/newFaithVerses';
import type { PageLoad } from './$types';

// New to the Faith ($lib/newFaith): prerendered to [/<l>]/new/index.html in
// each language it is written in (svelte.config.js seeds them), so its links
// carry the slash (isSlashedPath). A language with no copy file has no page.
export const prerender = true;
export const trailingSlash = 'always';

/** A list the page can live without at runtime: a request that fails costs
 *  its section, not the page (its words are its own). Loud while building, as
 *  the "Ochorus for …" pages are, so a page can't ship with its shelves
 *  silently missing. */
const optional = <T>(p: Promise<T>): Promise<T | null> =>
	p.catch((err) => {
		if (building) throw err;
		return null;
	});

export const load: PageLoad = async ({ fetch }) => {
	const lang = getLang();
	const copy = await loadCopy(lang);
	if (!copy) error(404, 'Not found');
	const [books, articles, plans, authors, sermons, verses] = await Promise.all([
		optional(listBooks(lang, fetch)),
		optional(listArticles(lang, fetch)),
		optional(listPlans(lang, fetch)),
		optional(listAuthors(lang, fetch)),
		optional(listSermons(lang, fetch)),
		// "Ten verses to hold on to": the text is English ($lib/newFaithVerses).
		// Decoration, so a lookup that fails shows the reference alone.
		lang === VERSES_LANG
			? Promise.all(
					HOLD_VERSES.map(async (v) => heldVerse(v, await getPreachingText(v.ref, fetch)))
				)
			: []
	]);
	return {
		lang,
		copy,
		verses,
		...newFaithData({ books, articles, plans, authors, sermons })
	};
};
