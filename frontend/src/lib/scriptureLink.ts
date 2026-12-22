/**
 * Where a cited reference links from a book or chapter page: the Bible-CHAPTER
 * page, with the verse as an anchor (`/scripture/john/3/#v16`).
 *
 * Verse pages are noindexed (`scriptureIndexable` in `$lib/thinPages`), so a
 * link to one from every book and chapter spent the site's commonest internal
 * links on pages Google is told to drop. The chapter page lists the same verse
 * (`<li id="v16">`) and is indexed. Mirrors the backend's
 * `scripture_graph.link_url`, which links the references inside the text.
 * A verse page always has its chapter page (VERSE_FLOOR >= CHAPTER_FLOOR).
 */
export const scriptureLinkHref = (page: {
	book: string;
	chapter: number;
	verse: number | null;
}): string => `/scripture/${page.book}/${page.chapter}/` + (page.verse ? `#v${page.verse}` : '');
