/**
 * The library A–Z (/authors/): every writer, alphabetically, each with the
 * books of theirs published in this language.
 *
 * It is the one page that links EVERY author and EVERY book in its language
 * from a single, visible, indexable document. The browse shelves can't: Books
 * and Biographies page 24 at a time, so their prerendered HTML names only the
 * first page, and the rest of the library was reached by crawlers only through
 * other books. With this page in the footer, any work is two clicks from
 * anywhere. It is also the prerender's crawl anchor for the localized author
 * and era pages — see svelte.config.js — so it must stay complete and
 * unpaginated.
 */

import { editionBase, splitEdition } from './edition';
import { isImprint } from './originals';
import { foldText } from './searchNormalize';

export interface IndexAuthor {
	slug: string;
	name: string;
	birth_year: number | null;
	death_year: number | null;
}

export interface IndexBook<A extends IndexAuthor = IndexAuthor> {
	slug: string;
	title: string;
	author: A;
}

export interface IndexEntry<A extends IndexAuthor, B extends IndexBook<IndexAuthor>> {
	author: A;
	books: B[];
}

export interface IndexGroup<A extends IndexAuthor, B extends IndexBook<IndexAuthor>> {
	/** A–Z for a Latin name; a name in another script files under its own first
	 *  letter (Б, ج, a Hangul initial consonant); '#' for anything else. */
	letter: string;
	entries: IndexEntry<A, B>[];
}

/**
 * The letter a name files under: its first letter, accents folded ("Á" → "A").
 * Names reach this page in the reader's script (Russian "Джон Беньян", Korean
 * "존 번연"), so a letter of another script files under itself rather than
 * all under '#'. Folding is NFD, so a Hangul syllable files under its initial
 * consonant (존 → ᄌ), the way Korean indexes group.
 */
export function initialOf(name: string): string {
	const c = foldText(name.trim())[0]?.toUpperCase() ?? '';
	if (c >= 'A' && c <= 'Z') return c;
	return /\p{L}/u.test(c) && !/\p{Script=Latin}/u.test(c) ? c : '#';
}

/** The letters of a jump rail: the full A–Z when every name is Latin (so its
 *  shape doesn't change with the filter), else the letters present, in order. */
export function railLetters(present: ReadonlySet<string>): string[] {
	const az = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');
	const other = [...present].filter((l) => l !== '#' && !az.includes(l));
	const letters = other.length ? [...present].filter((l) => l !== '#').sort((x, y) => x.localeCompare(y)) : az;
	return present.has('#') ? [...letters, '#'] : letters;
}

const GENERATIONAL = /^(?:jr|sr|ii|iii|iv)\.?,?$/i;
// "Augustine of Hippo", "Gregory the Great", "Thomas à Kempis" (or "a Kempis"):
// known by the given name, and filed under it, as library catalogues do.
const EPITHET = new Set(['of', 'the', 'à', 'a']);

/**
 * The name a writer is FILED under: "Tozer, A. W.", the way a library index
 * reads — readers look for Tozer under T, not under the initials he signed
 * with. Display keeps the name as written; only grouping and order use this.
 *
 *  - surname = the last word ("Charles H. Spurgeon" → "Spurgeon, Charles H.");
 *  - a lowercase particle stays with it ("Corrie ten Boom" → "ten Boom, Corrie");
 *  - a generational suffix is skipped ("… Jr." files under the surname);
 *  - an epithet name, or a single name, files as written
 *    ("Augustine of Hippo", "Athanasius");
 *  - a shared credit files under its first person, the rest kept as written
 *    ("James DeGreef and Ochorus" → "DeGreef, James and Ochorus"; citations
 *    print this, so the co-author stays) — else "and" reads as a particle and
 *    the credit files under A. A shared surname ("Charles and John Wesley")
 *    files under it, as before.
 */
export function filingName(name: string): string {
	const whole = name.trim();
	const [head] = whole.split(/\s+(?:and|&)\s+/i);
	if (head === whole || !/\s/.test(head)) return fileOne(whole);
	const filed = fileOne(head);
	const rest = whole.slice(head.length).trim();
	return filed === head ? whole : `${filed} ${rest}`;
}

function fileOne(name: string): string {
	const words = name.split(/\s+/);
	if (words.length < 2 || words.slice(1).some((w) => EPITHET.has(w.toLowerCase()))) return name;
	const parts = words.filter((w) => !GENERATIONAL.test(w));
	let i = parts.length - 1;
	while (i > 1 && /^\p{Ll}/u.test(parts[i - 1])) i--;
	if (i < 1) return name;
	return `${parts.slice(i).join(' ')}, ${parts.slice(0, i).join(' ')}`;
}

/**
 * `filingName` as a sort key: apostrophes dropped so "M’Cheyne" files with the
 * Mac/Mc names, as indexes do. Only apostrophes — a collator told to ignore ALL
 * punctuation also ignores the ", " and spaces, and "Smith, Zoe" would sort
 * after "Smithers, Al".
 */
export const filingKey = (name: string): string => filingName(name).replace(/[’'ʼ]/g, '');

/**
 * How many people the library credits — THE "authors" number, so no two pages
 * can disagree on it (home said 128, the Books shelf 63, the A–Z 130, for one
 * library). The writers list (everyone with a book, sermon or bio in the
 * language) plus any book's writer it leaves out — someone withheld from
 * Biographies — and never a house byline, which is not a person.
 */
export function countWriters(
	authors: { slug: string }[],
	books: { author: { slug: string; is_imprint?: boolean } }[]
): number {
	const people = new Set(authors.map((a) => a.slug));
	for (const { author } of books) if (!isImprint(author)) people.add(author.slug);
	return people.size;
}

/**
 * Writers grouped by the initial of their filing name (`filingName`) and
 * ordered by it in `locale` collation, each with their books sorted by title. `skip` drops a slug that is not a person (the house
 * imprint, whose books have their own shelf).
 *
 * A book's author who is missing from `authors` is added from the book: the
 * writers list leaves out anyone hidden from Biographies or with nothing in
 * English, and their books would otherwise vanish from a page that promises
 * every book.
 */
export function authorIndex<A extends IndexAuthor, B extends IndexBook<IndexAuthor>>(
	authors: A[],
	books: B[],
	locale = 'en',
	skip: string[] = []
): IndexGroup<A | B['author'], B>[] {
	const collator = new Intl.Collator(locale, { sensitivity: 'base' });
	const byAuthor = new Map<string, B[]>();
	for (const b of books) {
		const list = byAuthor.get(b.author.slug) ?? [];
		list.push(b);
		byAuthor.set(b.author.slug, list);
	}
	const writers = new Map<string, A | B['author']>(authors.map((a) => [a.slug, a]));
	for (const b of books) if (!writers.has(b.author.slug)) writers.set(b.author.slug, b.author);
	const groups = new Map<string, IndexEntry<A | B['author'], B>[]>();
	const filed = [...writers.values()]
		.filter((a) => !skip.includes(a.slug))
		.map((a) => ({ a, key: filingKey(a.name) }))
		.sort((x, y) => collator.compare(x.key, y.key));
	for (const { a, key } of filed) {
		const letter = initialOf(key);
		const own = (byAuthor.get(a.slug) ?? []).sort((x, y) => collator.compare(x.title, y.title));
		const list = groups.get(letter) ?? [];
		list.push({ author: a, books: own });
		groups.set(letter, list);
	}
	// '#' last, the letters in order.
	return [...groups.entries()]
		.sort(([x], [y]) => (x === '#' ? 1 : y === '#' ? -1 : x.localeCompare(y)))
		.map(([letter, entries]) => ({ letter, entries }));
}

/**
 * One line of a writer's list: a book, with any young-reader editions of it
 * (`<base>-teens`, `<base>-children` — see CLAUDE.md "young-reader edition")
 * folded beneath it as chips. Without this, one memoir with both retellings
 * reads as three books.
 */
export interface IndexRow<B extends IndexBook<IndexAuthor>> {
	book: B;
	/** Teens first, then Children — the backend's full → teens → children order. */
	editions: IndexEdition<B>[];
}

export interface IndexEdition<B extends IndexBook<IndexAuthor>> {
	book: B;
	/** "For Teens", read from the edition's own (already translated) title. */
	audience: string;
}

export interface IndexRowEntry<A extends IndexAuthor, B extends IndexBook<IndexAuthor>> {
	author: A;
	rows: IndexRow<B>[];
}

export interface IndexRowGroup<A extends IndexAuthor, B extends IndexBook<IndexAuthor>> {
	letter: string;
	entries: IndexRowEntry<A, B>[];
}

/**
 * Fold each young-reader edition under its full text, by slug alone — the same
 * link `serializers.sibling_editions` derives. An edition whose `<base>` is not
 * in this list (e.g. a translated retelling whose full text has no row in this
 * language, or `the-body-of-christ-teens` whose parent has another slug) stays
 * a line of its own, so nothing is dropped — as does one whose title carries
 * no "(For …)" to label its chip with. Order of the input is kept.
 */
export function foldEditions<B extends IndexBook<IndexAuthor>>(books: B[]): IndexRow<B>[] {
	const bySlug = new Map(books.map((b) => [b.slug, b]));
	const editionsOf = new Map<string, IndexEdition<B>[]>();
	const folded = new Set<string>();
	for (const b of books) {
		const base = editionBase(b);
		const split = splitEdition(b.slug, b.title);
		if (!base || !split || !bySlug.has(base)) continue;
		const list = editionsOf.get(base) ?? [];
		list.push({ book: b, audience: split.audience });
		editionsOf.set(base, list);
		folded.add(b.slug);
	}
	const rank = (e: IndexEdition<B>) => (e.book.slug.endsWith('-teens') ? 0 : 1);
	return books
		.filter((b) => !folded.has(b.slug))
		.map((book) => ({
			book,
			editions: (editionsOf.get(book.slug) ?? []).sort((x, y) => rank(x) - rank(y))
		}));
}

/**
 * File one extra, non-author entry into the index — a pinned link the A–Z
 * stands in place of a shelf it does not list (the Bible's books, under "Bible,
 * The", linking the hub). It goes under the initial of `pin.key` (a
 * `filingKey`), at its place among that letter's writers in `locale`
 * collation; a letter with no writers gets a group of its own, in order. A null
 * pin returns the groups unchanged.
 */
export function withPin<E, P extends { key: string }>(
	groups: { letter: string; entries: E[] }[],
	pin: P | null,
	keyOf: (entry: E) => string,
	locale = 'en'
): { letter: string; entries: (E | P)[] }[] {
	const out: { letter: string; entries: (E | P)[] }[] = groups.map((g) => ({ ...g, entries: [...g.entries] }));
	if (!pin) return out;
	const collator = new Intl.Collator(locale, { sensitivity: 'base' });
	const letter = initialOf(pin.key);
	let group = out.find((g) => g.letter === letter);
	if (!group) {
		group = { letter, entries: [] };
		const at = out.findIndex((g) => letter !== '#' && (g.letter === '#' || g.letter > letter));
		out.splice(at === -1 ? out.length : at, 0, group);
	}
	const at = group.entries.findIndex((e) => collator.compare(keyOf(e as E), pin.key) > 0);
	group.entries.splice(at === -1 ? group.entries.length : at, 0, pin);
	return out;
}

/** `authorIndex` groups, with each writer's books folded into rows. */
export function indexRows<A extends IndexAuthor, B extends IndexBook<IndexAuthor>>(
	groups: IndexGroup<A, B>[]
): IndexRowGroup<A, B>[] {
	return groups.map((g) => ({
		letter: g.letter,
		entries: g.entries.map((e) => ({
			author: e.author,
			rows: foldEditions(e.books)
		}))
	}));
}

/**
 * Narrow the index to a typed query. A writer whose NAME matches keeps every
 * book; otherwise a writer stays only for the rows whose title (or an
 * edition's title) matches, so "humility" finds Murray with just that book.
 * Empty writers and letters drop out. A blank query returns the input as is.
 */
export function filterIndex<A extends IndexAuthor, B extends IndexBook<IndexAuthor>>(
	groups: IndexRowGroup<A, B>[],
	query: string
): IndexRowGroup<A, B>[] {
	const q = foldText(query.trim());
	if (!q) return groups;
	const hit = (s: string) => foldText(s).includes(q);
	return groups
		.map((g) => ({
			letter: g.letter,
			entries: g.entries.flatMap((e) => {
				if (hit(e.author.name)) return [e];
				const rows = e.rows.filter((r) => hit(r.book.title) || r.editions.some((x) => hit(x.book.title)));
				return rows.length ? [{ author: e.author, rows }] : [];
			})
		}))
		.filter((g) => g.entries.length > 0);
}
