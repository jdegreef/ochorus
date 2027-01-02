/**
 * The admin's inventory lists: one page per kind of content (`/content/books`,
 * `/content/authors`, …), all drawn by `AdminCatalog.svelte` from the config
 * below over `GET /api/admin/catalog/<kind>/` (backend
 * `library/admin_views/catalog.py`, whose `KINDS` must offer the same kinds,
 * sorts and statuses).
 *
 * Pure: no Svelte, no fetch — so the columns, labels and links are unit-tested
 * (`adminCatalog.test.ts`). Admin copy is English-only.
 */
import type { ReadonlyURLSearchParams } from '$app/state';
import { adminWorkHref } from './adminLinks';
import type { SourceType } from './library-public';

export type CatalogKind =
	'books' | 'sermons' | 'authors' | 'plans' | 'topics' | 'articles' | 'quotes' | 'series';

/** One row as the API sends it — the union of every kind's fields. */
export interface CatalogRow {
	slug: string;
	title: string;
	language?: string;
	author?: { slug: string; name: string };
	source_type?: SourceType;
	is_published?: boolean;
	reviewed?: boolean;
	source?: { kind: 'book' | 'sermon'; slug: string; title: string } | null;
	created_at?: string | null;
	updated_at?: string | null;
	/** Signed-in readers, the share who finished (null below five readers) and
	 *  hearts; only books and sermons carry them. */
	readers?: number;
	finish_rate?: number | null;
	hearts?: number;
	/** One row per work: its editions that match the filters, most read first. */
	editions?: CatalogEdition[];
	[field: string]: unknown;
}

export interface CatalogEdition {
	language: string;
	is_published: boolean;
	readers: number;
}

export interface CatalogPage {
	kind: CatalogKind;
	total: number;
	page: number;
	pages: number;
	page_size: number;
	sort: string;
	/** Which way `sort` runs. Absent from an API from before sortable headers. */
	dir?: SortDir;
	sorts: string[];
	/** How many editions the listed works hold (one row per work only). */
	editions?: number | null;
	results: CatalogRow[];
	facets: {
		languages: { code: string; count: number }[];
		statuses: Record<string, number>;
		sources: SourceType[];
	};
}

export type SortDir = 'asc' | 'desc';

export interface CatalogQuery {
	q?: string;
	language?: string;
	status?: string;
	source?: string;
	sort?: string;
	/** Only when it runs against the sort's usual way. */
	dir?: SortDir | '';
	/** `editions` lists every edition of a kind that otherwise shows works. */
	view?: 'editions' | '';
	page?: number;
}

/** A number column: the row field it reads and its header. */
export interface CatalogColumn {
	field: string;
	label: string;
	/** The sort its header runs; a column without one has a plain header. */
	sort?: string;
	/** What the number means, as the header's tooltip. */
	title?: string;
	suffix?: string;
}

export interface CatalogConfig {
	label: string;
	/** Singular, for "1 book" / "No books match". */
	noun: string;
	/** The first column's header. */
	titleLabel: string;
	blurb: string;
	/** Number columns after the title, in order. */
	columns: CatalogColumn[];
	statusLabels: Record<string, string>;
	sortLabels: Record<string, string>;
	/** Lists one row per work, with a switch to one row per edition. */
	groups?: boolean;
	/** The work kind the bulk publish bar acts on, for kinds that have one. */
	bulkPublish?: 'book' | 'sermon';
	/** The row's admin page, when the kind has one. */
	adminHref?: (row: CatalogRow) => string;
	/** The row's page on the site (unlocalized — the page puts it in the row's language). */
	siteHref: (row: CatalogRow) => string;
	/** The small grey line under the title. */
	meta: (row: CatalogRow) => string;
}

const PUBLISHED = { published: 'Published', unpublished: 'Unpublished' };
const BASIC_SORTS = { title: 'Title', newest: 'Newest', updated: 'Recently changed' };

export const SOURCE_LABELS: Record<SourceType, string> = {
	public_domain: 'Public domain',
	ai_translation: 'AI translation'
};

/** How readers take to a work: signed-in readers only, as on Engagement. */
const READING_COLUMNS: CatalogColumn[] = [
	{ field: 'readers', label: 'Readers', sort: 'readers', title: 'Signed-in readers, all time' },
	{
		field: 'finish_rate',
		label: 'Finished',
		sort: 'finish_rate',
		title: 'Share of readers who finished it (shown from 5 readers)',
		suffix: '%'
	},
	{ field: 'hearts', label: 'Hearts', sort: 'hearts', title: 'Hearts, across all languages' }
];
const READING_SORTS = {
	readers: 'Most read',
	finish_rate: 'Most finished',
	hearts: 'Most loved'
};

const enc = encodeURIComponent;
const byline = (r: CatalogRow) => r.author?.name ?? '';
const join = (...parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(' · ');

export const CATALOG: Record<CatalogKind, CatalogConfig> = {
	books: {
		label: 'Books',
		noun: 'book',
		titleLabel: 'Title',
		blurb: 'Every book, with its languages and how readers take to it.',
		columns: [
			...READING_COLUMNS,
			{ field: 'chapters', label: 'Chapters', sort: 'chapters' },
			{ field: 'words', label: 'Words', sort: 'words' }
		],
		statusLabels: { ...PUBLISHED, retired: 'Retired' },
		sortLabels: {
			...BASIC_SORTS,
			words: 'Longest',
			author: 'Author',
			chapters: 'Most chapters',
			...READING_SORTS,
			editions: 'Most languages'
		},
		groups: true,
		bulkPublish: 'book',
		adminHref: (r) => adminWorkHref('book', r.slug),
		siteHref: (r) => `/books/${enc(r.slug)}`,
		meta: (r) => join(byline(r), r.series as string)
	},
	sermons: {
		label: 'Sermons',
		noun: 'sermon',
		titleLabel: 'Title',
		blurb: 'Every sermon, one row per language.',
		columns: [
			...READING_COLUMNS,
			{ field: 'words', label: 'Words', sort: 'words' },
			{ field: 'questions', label: 'Q&A' }
		],
		statusLabels: PUBLISHED,
		sortLabels: { ...BASIC_SORTS, words: 'Longest', author: 'Author', ...READING_SORTS },
		bulkPublish: 'sermon',
		adminHref: (r) => adminWorkHref('sermon', r.slug),
		siteHref: (r) => `/sermons/${enc(r.slug)}`,
		meta: (r) => join(byline(r), r.scripture_ref as string)
	},
	authors: {
		label: 'Authors',
		noun: 'author',
		titleLabel: 'Name',
		blurb: 'The people (and imprints) behind the library, with what each still lacks.',
		columns: [
			{ field: 'books', label: 'Books', sort: 'works' },
			{ field: 'sermons', label: 'Sermons', sort: 'sermons' },
			{ field: 'translations', label: 'Bio translations', sort: 'translations' }
		],
		statusLabels: { no_long_bio: 'No long biography', no_photo: 'No photo', imprint: 'Imprints' },
		sortLabels: {
			title: 'Name',
			works: 'Most works',
			newest: 'Newest',
			sermons: 'Most sermons',
			translations: 'Most translations'
		},
		siteHref: (r) => `/authors/${enc(r.slug)}`,
		meta: (r) =>
			join(
				r.years as string,
				r.is_imprint ? 'imprint' : false,
				!r.is_imprint && !r.has_bio && 'no long biography',
				!r.is_imprint && !r.has_photo && 'no photo'
			)
	},
	plans: {
		label: 'Plans',
		noun: 'plan',
		titleLabel: 'Title',
		blurb: 'Reading plans, one row per language.',
		columns: [{ field: 'days', label: 'Days', sort: 'days' }],
		statusLabels: PUBLISHED,
		sortLabels: { title: 'Title', newest: 'Newest', days: 'Longest' },
		siteHref: (r) => `/plans/${enc(r.slug)}`,
		meta: (r) => r.slug
	},
	topics: {
		label: 'Topics',
		noun: 'topic',
		titleLabel: 'Title',
		blurb: 'Topic shelves and how much each holds. Works are counted once, in any language.',
		columns: [
			{ field: 'books', label: 'Books', sort: 'works' },
			{ field: 'sermons', label: 'Sermons', sort: 'sermons' },
			{ field: 'articles', label: 'Articles', sort: 'articles' },
			{ field: 'translations', label: 'Translations', sort: 'translations' }
		],
		statusLabels: PUBLISHED,
		sortLabels: {
			title: 'Title',
			works: 'Most works',
			newest: 'Newest',
			sermons: 'Most sermons',
			articles: 'Most articles',
			translations: 'Most translations'
		},
		siteHref: (r) => `/topics/${enc(r.slug)}`,
		meta: (r) => r.slug
	},
	articles: {
		label: 'Articles',
		noun: 'article',
		titleLabel: 'Title',
		blurb: 'Articles, one row per language.',
		columns: [{ field: 'words', label: 'Words', sort: 'words' }],
		statusLabels: PUBLISHED,
		sortLabels: { ...BASIC_SORTS, words: 'Longest' },
		siteHref: (r) => `/articles/${enc(r.slug)}`,
		meta: (r) => r.slug
	},
	quotes: {
		label: 'Quotes',
		noun: 'quote',
		titleLabel: 'Quote',
		blurb: 'Every sourced quote, with the work it comes from.',
		columns: [],
		statusLabels: { reviewed: 'Reviewed', unreviewed: 'Not reviewed' },
		sortLabels: { newest: 'Newest', author: 'Author' },
		siteHref: (r) => `/quotes/${enc(r.author?.slug ?? '')}`,
		meta: (r) => join(byline(r), r.source?.title)
	},
	series: {
		label: 'Series',
		noun: 'series',
		titleLabel: 'Title',
		blurb: 'Named runs of works, with how far each has got.',
		columns: [
			{ field: 'books', label: 'Books', sort: 'books' },
			{ field: 'planned', label: 'Planned', sort: 'planned' },
			{ field: 'translations', label: 'Translations', sort: 'translations' }
		],
		statusLabels: {},
		sortLabels: {
			title: 'Title',
			books: 'Most books',
			newest: 'Newest',
			planned: 'Most planned',
			translations: 'Most translations'
		},
		siteHref: (r) => `/series/${enc(r.slug)}`,
		meta: (r) => join(r.audience as string, r.slug)
	}
};

/** `n noun(s)` — "1 book", "3 series" (series is its own plural). */
export function countLabel(n: number, noun: string): string {
	const plural = noun.endsWith('s') ? noun : `${noun}s`;
	return `${new Intl.NumberFormat('en').format(n)} ${n === 1 ? noun : plural}`;
}

/** A query as a search string ('' when unfiltered); empty filters and page 1
 *  are left off, so the plain list has the plain URL. */
export function urlSearch(query: CatalogQuery & { group?: 'work' }): string {
	const params = new URLSearchParams();
	for (const [k, v] of Object.entries(query))
		if (v !== undefined && v !== '' && !(k === 'page' && v === 1)) params.set(k, String(v));
	const qs = params.toString();
	return qs ? `?${qs}` : '';
}

/** The API path for one page of a list. */
export function catalogPath(kind: CatalogKind, query: CatalogQuery): string {
	const { view, ...filters } = query;
	const grouped = CATALOG[kind].groups && view !== 'editions';
	return `/api/admin/catalog/${kind}/${urlSearch(grouped ? { group: 'work', ...filters } : filters)}`;
}

/** What a click on a header asks for: its sort the usual way, or, when the list
 *  already runs by it, the other way round. */
export const headerSort = (
	sort: string,
	current: { sort: string; dir?: SortDir }
): { sort: string; dir: SortDir | '' } => ({
	sort,
	dir: current.sort === sort && current.dir ? (current.dir === 'asc' ? 'desc' : 'asc') : ''
});

/** The query a list page's URL carries (`?q=&language=&status=&source=&sort=&dir=&view=&page=`),
 *  so a filtered list can be bookmarked, shared and returned to with Back. */
export function queryFromUrl(params: ReadonlyURLSearchParams): CatalogQuery {
	const page = Number(params.get('page'));
	const dir = params.get('dir');
	return {
		q: params.get('q') ?? '',
		language: params.get('language') ?? '',
		status: params.get('status') ?? '',
		source: params.get('source') ?? '',
		sort: params.get('sort') ?? '',
		dir: dir === 'asc' || dir === 'desc' ? dir : '',
		view: params.get('view') === 'editions' ? 'editions' : '',
		page: Number.isInteger(page) && page > 1 ? page : 1
	};
}
