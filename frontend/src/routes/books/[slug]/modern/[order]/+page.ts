import { redirect } from '@sveltejs/kit';
import { building } from '$app/env';
import { ApiError } from '#lib/api.ts';
import { getChapterExact, listBooks, MODERN_EDITION } from '#lib/library-public.ts';
import { localizeHref } from '#lib/href.ts';
import { bookChapterPath } from '#lib/reading-schema.ts';
import { retiredChapterHref } from '#lib/retiredBooks.ts';
import { chapterEntries } from '#lib/loadHelpers.ts';
import { chapterFetch, takeChapterSeed } from '#lib/chapterSeed.ts';
import type { EntryGenerator, PageLoad } from './$types';

// The Modern English edition at its own address. It used to exist only as
// `/books/<slug>/<n>?edition=modern`, whose canonical pointed at the original —
// so the one text no other library carries could never be indexed, and the
// query param meant the build never baked it at all. Here it prerenders like
// any chapter, canonicalizes to itself, and is listed in the sitemap once
// reviewed. `?edition=modern` still works: the original route redirects here.
export const prerender = true;
export const trailingSlash = 'always';

// One entry per Modern English chapter, from the edition's own rows — its
// chapter count is its own, not assumed from the original's.
export const entries: EntryGenerator = async () => chapterEntries(await listBooks(MODERN_EDITION));

export const load: PageLoad = async ({ params, url, fetch }) => {
	// A retired duplicate (#lib/retiredBooks): the same lesson in its successor's
	// ORIGINAL edition, in one hop (the successor has no Modern edition),
	// keeping plan context but not ?p=.
	const moved = retiredChapterHref(params.slug, Number(params.order), building ? '' : url.search);
	if (moved) redirect(308, localizeHref(moved));
	const order = Number(params.order);
	// Hydrating, from the page's own seed and prose, as the original route does
	// (#lib/chapterSeed) — the build reads the chapter without inlining it.
	const seeded = takeChapterSeed(url.pathname);
	if (seeded) return { chapter: seeded.data, slug: params.slug, language: MODERN_EDITION, edition: 'modern' as const, tableQ: null };
	try {
		const chapter = await getChapterExact(params.slug, order, MODERN_EDITION, chapterFetch(fetch));
		return { chapter, slug: params.slug, language: MODERN_EDITION, edition: 'modern' as const, tableQ: null };
	} catch (e) {
		if (!(e instanceof ApiError && e.status === 404)) throw e;
		// No Modern English chapter here — an old `?edition=modern` link to a
		// work with no modern edition, or a modern edition shorter than the
		// original that the toggle still links. Read the original instead, at
		// runtime and in the build alike: a 404 would fail the whole prerender.
		// The edition flag is dropped, or the original route would send it
		// straight back here.
		const qs = new URLSearchParams(building ? '' : url.search);
		qs.delete('edition');
		const q = qs.toString();
		redirect(307, localizeHref(`${bookChapterPath(params.slug, order, false)}${q ? `?${q}` : ''}`));
	}
};
