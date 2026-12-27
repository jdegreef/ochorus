import { listAuthors, listEraPresence, type BookSummary } from '#lib/library-public.ts';
import { loadShelf } from '#lib/loadShelf.ts';
import { listShelfBooks } from '#lib/shelfPack.ts';
import { getLang } from '#lib/lang.svelte.ts';
import { error, redirect } from '@sveltejs/kit';
import { localizeHref } from '#lib/href.ts';
import { ERAS, RETIRED_ERAS, eraById, eraOf } from '#lib/eras.ts';
import type { EntryGenerator, PageLoad } from './$types';

// Trailing-slash canonical -> prerenders to era/<id>/index.html, served as a
// directory index by the static host (see authors/[slug] for the full note).
export const trailingSlash = 'always';

// One prerendered page per church-history era that actually has writers — an
// empty era (e.g. no pre-1480 authors) is skipped rather than baking a bare
// page. Authors render in every locale via the bio fallback, so the 'en' set
// is the same set every locale would show; presence is locale-independent.
export const entries: EntryGenerator = async () => {
	const authors = await listAuthors('en');
	const present = new Set(authors.map((a) => eraOf(a.birth_year)));
	return ERAS.filter((e) => present.has(e.id)).map((e) => ({ era: e.id }));
};

// Prerendered per locale, baking whatever bios the API returns for getLang() at
// build time — same content-race as the biographies index: a bio translation
// must be live on the API before the web build to bake the localized text.
//
// Prerender refresh 2026-09-07: migration 0127's 13 new portraits bake into
// these era shelves too (each card's photo_url and schema.org image). Force a
// rebuild AFTER the API migration lands so the era pages show them.
export const load: PageLoad = async ({ params, fetch }) => {
	const merged = RETIRED_ERAS[params.era];
	if (merged) redirect(308, localizeHref(`/biographies/era/${merged}/`));
	const era = eraById(params.era);
	if (!era) throw error(404, 'Unknown era');
	const lang = getLang();
	// A failed author fetch is REPORTED (loadShelf) so the page offers Try again
	// rather than crashing to the 500 route (this loader was unguarded).
	const { items: authors, loadError } = await loadShelf(listAuthors(lang, fetch));
	// Books power the per-writer cover strips; degrade to none if unavailable so
	// the page still renders.
	let books: BookSummary[] = [];
	try {
		books = await listShelfBooks(lang, fetch);
	} catch {
		books = [];
	}
	// The locales whose shelf has a writer in this era — the page's hreflang
	// names only those (the rest are an empty, noindexed state). Null when the
	// endpoint is unavailable (an API behind this build), and the page then
	// keeps its old every-locale alternates rather than naming none.
	let eraLocales: string[] | null = null;
	try {
		const years = await listEraPresence(fetch);
		eraLocales = Object.keys(years).filter((l) => years[l].some((y) => eraOf(y) === era.id));
	} catch {
		eraLocales = null;
	}
	return { eraId: era.id, authors, books, loadError, eraLocales };
};
