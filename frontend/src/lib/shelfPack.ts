// The /books and /sermons hubs' packed shelf. Its own module so the bytes
// load with those two pages only, not in every page's entry closure.
import { apiFetch, type Fetch } from './api';
import type { BookSummary, CardAuthor, SermonSummary } from './library-public';

/**
 * The packed shelf (`?fields=shelf`, backend `shelf_pack`): every author and
 * topic once, rows naming them by slug, no `language`/`updated_at`. The /books
 * and /sermons hubs read it because the prerender inlines what a load fetched,
 * and the plain list was most of each page (SEO review 2026-12-18: 409 KB of
 * /books' 890 KB, 594 KB of /sermons' 845 KB). `unpackShelf` rebuilds ordinary
 * cards, so nothing past the load sees a different shape.
 * The packing itself is the backend's (`shelf_pack.pack`): keep the two in step.
 */
export interface PackedShelf<A> {
	authors: Record<string, A>;
	topics: Record<string, string>;
	/** Each field's blank value ("", null, false), left out of the rows that have it. */
	blank?: Record<string, unknown>;
	items: ({ author: string; topics: string[] } & Record<string, unknown>)[];
}

export function unpackShelf<T, A>(packed: PackedShelf<A> | T[], language: string): T[] {
	// An API running behind this build ignores `fields=shelf` and answers the
	// plain list: already cards.
	if (Array.isArray(packed)) return packed;
	return packed.items.map(
		(row) =>
			({
				...packed.blank,
				...row,
				language,
				author: packed.authors[row.author],
				topics: row.topics.map((slug) => ({ slug, title: packed.topics[slug] ?? slug }))
			}) as T
	);
}

/** Every book in `language`, as the /books hub's packed shelf (`unpackShelf`). */
export const listShelfBooks = async (language = 'en', f?: Fetch) =>
	unpackShelf<BookSummary, CardAuthor>(
		await apiFetch<PackedShelf<CardAuthor> | BookSummary[]>(
			`/api/library/books/?language=${language}&fields=shelf`,
			{},
			f
		),
		language
	);

/** Every sermon in `language`, as the /sermons hub's packed shelf
 *  (`unpackShelf`): briefs clipped to the two lines a row shows. */
export const listShelfSermons = async (language = 'en', f?: Fetch) =>
	unpackShelf<SermonSummary, SermonSummary['author']>(
		await apiFetch<PackedShelf<SermonSummary['author']> | SermonSummary[]>(
			`/api/library/sermons/?language=${language}&fields=shelf`,
			{},
			f
		),
		language
	);
