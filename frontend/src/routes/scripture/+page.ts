import { listScriptureHub, type ScripturePageEntry } from '#lib/library-public.ts';
import type { PageLoad } from './$types';

// The hub for the scripture graph, and the reason its pages are not orphans: a
// page reachable only from the sitemap tells search engines you do not value it
// either. From here every chapter page is one click, every verse page two.
export const prerender = true;
export const trailingSlash = 'always';

export const load: PageLoad = async ({ fetch }) => {
	// A lagging API is REPORTED, not silently baked as an empty index that
	// reads "still being built": the page shows Try again instead, and a later
	// rebuild picks the pages up. Same treatment as /topics (loadShelf).
	// The hub's own cut of the page list (`listScriptureHub`), not the whole
	// build list: the load's response is inlined in the prerendered HTML.
	try {
		const hub = await listScriptureHub(fetch);
		// An API from before `?hub=1` answers with the whole list: still right,
		// only heavier, so a web build that runs ahead of its API is fine.
		if (Array.isArray(hub)) {
			const all = hub as ScripturePageEntry[];
			return {
				pages: all,
				verseCount: all.filter((p) => p.verse !== null).length,
				loadError: false
			};
		}
		return { pages: hub.pages, verseCount: hub.verse_count, loadError: false };
	} catch {
		return { pages: [], verseCount: 0, loadError: true };
	}
};
