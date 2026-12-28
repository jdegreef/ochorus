import { building } from '$app/env';
import { EMPTY_INDEX_DATA, isIndexData } from '#lib/forIndex.ts';
import { forLocale } from '#lib/forLinks.ts';
import { getLang } from '#lib/lang.svelte.ts';
import { IS_APP } from '#lib/platform/index.ts';
import type { PageLoad } from './$types';

// The "Ochorus for …" index: every group page as a card. In English and
// French, like the pages it lists. The cards' words are #lib/forLinks.ts and
// #lib/forMeta.ts; their covers and the hero's book count are the build's small
// snapshot (routes/for-shelves/index.json) — loud while building, quiet at
// runtime, as the group pages' are. The app prerenders nothing, so it builds
// the covers from the live book list, importing the builder (and the pages'
// copy it reads) only there.
export const prerender = true;
export const trailingSlash = 'always';

export const load: PageLoad = async ({ fetch }) => {
	const locale = forLocale(getLang());
	try {
		if (IS_APP) {
			const { buildForIndex } = await import('#lib/forShelves.ts');
			return { index: await buildForIndex(locale, fetch, { full: false }) };
		}
		const file = locale === 'en' ? '/for-shelves/index.json' : `/for-shelves/${locale}/index.json`;
		const res = await fetch(file);
		if (!res.ok) throw new Error(`${file}: ${res.status}`);
		const index: unknown = await res.json();
		if (!isIndexData(index)) throw new Error(`${file}: not a snapshot`);
		return { index };
	} catch (err) {
		if (building) throw err;
		return { index: EMPTY_INDEX_DATA };
	}
};
