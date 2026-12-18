import { building } from '$app/environment';
import { apiFetch, ApiError, type Fetch } from './api';
import type { ScriptureResult } from './scripture.svelte';
import { SITE_URL } from './config';
import { absUrl } from './seo';
import { LANDSCAPE_HEIGHT, LANDSCAPE_WIDTH } from './coverArt';
import {
	ARTICLE_FIELDS,
	BOOK_FIELDS,
	CHAPTER_FIELDS,
	requireFields,
	SERMON_FIELDS
} from './payloadGuards';
import { bookChapterPath } from '$lib/reading-schema';

export interface Author {
	slug: string;
	name: string;
	bio: string;
	/** One line on who they were (English only; "" elsewhere or when unwritten).
	 *  Optional: only the card serializer sends it. */
	tagline?: string;
	photo_url: string;
	birth_year: number | null;
	death_year: number | null;
	/** A house byline (Ochorus Originals), not a person. Optional: only the card
	 *  serializer sends it, and the writers list never holds an imprint. */
	is_imprint?: boolean;
}

/** The author on a book or sermon CARD (list endpoints): no bio, which every
 *  row used to repeat. Pages that show the bio read it from their own detail
 *  endpoint (BookDetail.author, AuthorDetail, AuthorBio). */
export type CardAuthor = Omit<Author, 'bio'>;

export type SourceType = 'public_domain' | 'ai_translation';

/**
 * Whether a work reached this language by translation rather than being written
 * in it. It feeds the shelf's source filter, which segments a mixed shelf into
 * "Original" and "Translated".
 */
export const isTranslated = (sourceType: SourceType): boolean => sourceType !== 'public_domain';

/**
 * Content-language code of the Modern English edition (not a UI locale).
 * Defined in `reading-schema` (which imports nothing, so the storage contract
 * can hold it) and re-exported here, where the fetch helpers want it — one
 * definition, so a rename can't leave the fetched edition and the edition
 * stamped on a highlight disagreeing with no type error to show for it.
 */
export { MODERN_EDITION } from './reading-schema';

export interface BookSummary {
	slug: string;
	language: string;
	title: string;
	subtitle: string;
	/** The short title a cover sets in place of `title`; read through
	 *  `coverTitle`. Optional for the same reason as `series_position`. */
	cover_title?: string;
	/** The name a cover sets as its byline when it is not the author's — the
	 *  person a house-written life or companion is about. Blank = the author. */
	cover_byline?: string;
	/** An editor's one-line pitch ("Amy Carmichael refused to make missions
	 *  sound nice…"), in this edition's language; "" for most books. Optional:
	 *  an API behind this build omits it, and the card shows no line. */
	hook?: string;
	author: CardAuthor;
	source_type: SourceType;
	cover_color: string;
	/** A painting's average colour (#rrggbb), the placeholder while it loads;
	 *  "" or absent for any other cover. */
	cover_tone?: string;
	cover_url: string;
	/**
	 * This edition's volume in its series — the numeral its cover sets over the
	 * title. Null outside a series and in an unordered one. Optional for the
	 * same reason as `updated_at`, and for the resume cache, which holds cards
	 * stored before the field existed: absent reads as "no numeral".
	 */
	series_position?: number | null;
	/**
	 * The card's series line ("Book 2 of 6 in Rooted"): `BookSeries` without
	 * the neighbours. Null outside a series and where the series has no name in
	 * this language. Optional for the same reasons as `series_position`.
	 */
	series?: BookSeriesLine | null;
	chapter_count: number;
	word_count: number | null;
	/** Published topics this book belongs to (for the shelf's topic filter). */
	topics: TopicChip[];
	created_at: string;
	/**
	 * Last modification (ISO) — the sitemap's `<lastmod>`. Optional because the
	 * API and the reader deploy as separate services: an API running behind this
	 * build omits it, and the sitemap then omits the tag rather than guessing.
	 */
	updated_at?: string;
	/**
	 * A published Modern English edition exists — so a card's chapter link can
	 * honour "Prefer Modern English" (`chapterPath`). Optional for the same
	 * reasons as `series_position`: absent links the original.
	 */
	has_modern_edition?: boolean;
}

/**
 * What a book's cover and card draw — a `BookSummary` without the fields they
 * never read. Two places store or inline it, so its size is not free: the home
 * page's build-time snapshot (inlined into every locale's front page, see
 * `$lib/homeShelves`) and the reader's resume cache (`$lib/resumeBooks`). Every
 * other caller passes a full `BookSummary`, which fits.
 *
 * EVERY `BookSummary` field is classified, carried or dropped, and the check
 * below fails to compile on one that is neither. Both defaults were wrong: a
 * keep-list silently lost a new field from the home cards, a drop-list silently
 * inlined a new heavy one into every front page. Classifying makes it a choice.
 */
export const COVER_BOOK_KEYS = [
	'slug',
	'language',
	'title',
	'subtitle',
	'cover_title',
	'cover_byline',
	'source_type',
	'cover_color',
	'cover_tone',
	'cover_url',
	'series_position',
	'series',
	'chapter_count',
	'word_count',
	'has_modern_edition'
] as const;
// `hook`: only the teens hub's cards show it, and they read the full summary.
export const COVER_BOOK_DROPS = ['topics', 'created_at', 'updated_at', 'hook'] as const;
export const COVER_AUTHOR_KEYS = ['slug', 'name', 'birth_year'] as const;
export type CoverBook = Pick<BookSummary, (typeof COVER_BOOK_KEYS)[number]> & {
	author: Pick<Author, (typeof COVER_AUTHOR_KEYS)[number]>;
};
type Classified = (typeof COVER_BOOK_KEYS)[number] | (typeof COVER_BOOK_DROPS)[number] | 'author';
type Unclassified = Exclude<keyof BookSummary, Classified>;
/**
 * Fails to compile, naming the field, when `BookSummary` gains an unclassified
 * one ("Type '"blurb"' does not satisfy the constraint 'never'"). Type-only:
 * nothing of it reaches the bundle.
 */
type AssertEveryFieldClassified<T extends never> = T;
export type EveryBookFieldClassified = AssertEveryFieldClassified<Unclassified>;

/**
 * What `BookCover` DRAWS from — the fields it reads and nothing about the card.
 * A `CoverBook` fits it; so does a strip tile or a search hit, which carry
 * exactly these (the backend's `library/cover_face.py`) so their thumbnails can
 * set a title over a wordless plate instead of showing a bare ground.
 */
export const COVER_FACE_KEYS = [
	'slug',
	'language',
	'title',
	'subtitle',
	'cover_title',
	'cover_byline',
	'cover_color',
	'cover_tone',
	'cover_url',
	'series_position'
] as const;
export type CoverFace = Pick<CoverBook, (typeof COVER_FACE_KEYS)[number]> & {
	author: CoverBook['author'];
};

/** `obj` with only `keys` — the runtime half of a narrow type built from them. */
export function pick<T extends object, K extends keyof T>(obj: T, keys: readonly K[]): Pick<T, K> {
	return Object.fromEntries(keys.map((k) => [k, obj[k]])) as Pick<T, K>;
}

/** A book (or a `BookDetail`, which extends it) cut down to `CoverBook`. */
export const toCoverBook = (b: BookSummary): CoverBook => ({
	...pick(b, COVER_BOOK_KEYS),
	author: pick(b.author, COVER_AUTHOR_KEYS)
});

export interface ChapterToc {
	order: number;
	title: string;
	word_count: number;
}

/**
 * One part of a book published in parts (`Book.parts`): The Pilgrim's
 * Progress, Part One (1678) and Part Two (1684). A part runs from its
 * `first_chapter` (a chapter `order`) to the next part's. Plain text.
 */
export interface BookPart {
	title: string;
	first_chapter: number;
	year?: number;
	subtitle?: string;
}

/** A part as a chapter payload names it (`Chapter.part`): no chapter number. */
export type ChapterPart = Omit<BookPart, 'first_chapter'>;

/**
 * One end-of-book quiz question (`Book.quiz`), written from the work's own
 * text: four options, the right one's index, a line saying why, and the
 * chapter that answers it. Plain text.
 */
export interface QuizQuestion {
	question: string;
	options: string[];
	answer_index: number;
	explanation: string;
	chapter: number;
}

export interface TopicChip {
	slug: string;
	title: string;
}

/** How a person relates to a book they are named in but did not write. */
export type PersonRole = 'featured' | 'subject' | 'mentioned';

/**
 * A person FOUND IN a book who has a bio of their own — the book detail page
 * links out to their author page. Language-gated server-side: only people with a
 * bio in this edition's language appear, so the list is never a dead link.
 */
export interface FeaturedPerson {
	slug: string;
	name: string;
	photo_url: string;
	birth_year: number | null;
	death_year: number | null;
	/** Curated relationship to the book. Carried for a UI that phrases it ("the
	 * subject of", "mentioned in"); the reader doesn't render it yet. */
	role: PersonRole;
}

/** Relative reading-difficulty badge, computed server-side; null = unjudged. */
export type Difficulty = 'accessible' | 'moderate' | 'advanced' | null;

/** A neighbouring volume of a series, as `BookSeries` links to it. */
export interface SeriesVolume {
	slug: string;
	title: string;
}

/** What a card's series line needs — `BookListSerializer.series` in the API. */
export type BookSeriesLine = Pick<BookSeries, 'slug' | 'title' | 'position' | 'total'>;

/** `BookDetail.series` — see `series_block` in the API's serializers. */
export interface BookSeries {
	slug: string;
	/** The series' name in this edition's language. */
	title: string;
	/** This volume's number; null in an unordered series (a collection). */
	position: number | null;
	/** Volume numbers the series has (ordered), or books in it here (a collection). */
	total: number;
	/** The nearest published volumes IN THIS LANGUAGE; always null in a collection. */
	previous: SeriesVolume | null;
	next: SeriesVolume | null;
}

export interface BookDetail extends Omit<BookSummary, 'author'> {
	/** The full author, bio included (the card's has none). */
	author: Author;
	description: string;
	/** A hand-written search snippet (~90–125 chars), or "" when none has been
	 *  written for this edition — the page then trims `description` instead.
	 *  Optional: an API behind this build omits it. */
	meta_description?: string;
	/** Whether the page may mark this edition public domain in its JSON-LD —
	 *  decided by the API from the rights note and the author's dates
	 *  (library/rights). Optional: absent means no claim. */
	public_domain?: boolean;
	source_url: string;
	/** The edition's free-text rights and source note ("Public domain — first
	 *  published 1898 by … Text from …", or a © credit), in its own language;
	 *  "" for none. Shown in the book page's "About this text". */
	attribution?: string;
	/** A static PDF under /pdfs/ ("" = none). See library/book_export.py. */
	pdf_url: string;
	/**
	 * API path of this edition's EPUB ("" = not downloadable). Optional: an
	 * API behind this build omits it, and no button is drawn.
	 */
	epub_url?: string;
	chapters: ChapterToc[];
	topics: TopicChip[];
	related: BookSummary[];
	/**
	 * Other audience editions of the SAME work — the "(For Children)" /
	 * "(For Teens)" retellings and the full text they retell — cross-linked both
	 * ways, as cover cards (full → teens → children). Empty for the vast
	 * majority of works, which have no retelling. Derived server-side from the
	 * slug convention (`<base>` ⇄ `<base>-teens` ⇄ `<base>-children`) and gated
	 * on `is_published`, so an unpublished edition never appears here.
	 */
	editions: BookSummary[];
	/**
	 * The reading age a young readers' or teens' book is written for — its
	 * series' range, else its audience's. Null for
	 * everything else; optional, as an API behind this build omits it.
	 */
	ages?: Ages | null;
	/**
	 * Where this edition sits in its series — the book page's series line and
	 * the last chapter's "next in series". Null outside a series, and also when
	 * the series has no name in this edition's language (no English fallback).
	 * Optional: an API behind this build omits it, and nothing is drawn.
	 */
	series?: BookSeries | null;
	difficulty: Difficulty;
	/**
	 * The author's authoritative identifiers (Wikipedia, Wikidata), for the
	 * Person inside this page's Book markup. Only the book DETAIL payload
	 * carries them — a card emits no Person markup.
	 */
	author_same_as?: string[];
	alternate_titles?: string[];
	about_html?: string;
	/**
	 * Editorial Questions & Answers about the work — hand-authored, grounded in
	 * the book, per-language (English first). Preferred over the derived
	 * "Common questions"; the page shows a "Questions and Answers" section and
	 * emits FAQPage JSON-LD. Empty/absent = fall back to the derived set.
	 */
	qa?: { question: string; answer: string }[];
	/** The book's parts, in reading order; empty for a book in one piece.
	 *  Optional: an API behind this build omits it. */
	parts?: BookPart[];
	/** The end-of-book quiz; empty for most books. Optional, as `parts`. */
	quiz?: QuizQuestion[];
	/**
	 * The passages this book returns to most, derived from its chapters'
	 * citations — see library/scripture_graph.treated_passages. `chapters` is
	 * how many of the book's own chapters treat the passage, which is what the
	 * list is ranked by. `page` is null when the corpus-wide floor withheld a
	 * page; the server owns that floor, so only the server can say what is
	 * linkable. English editions only — the citation index is built from English
	 * bodies, so it is empty elsewhere.
	 */
	scripture?: { reference: string; chapters: number; page: ScripturePageRef | null }[];
	/**
	 * The book's first paragraph of actual prose, and the chapter it came from
	 * — see library/opening.py. Null when the front of the book yields nothing
	 * clean (an editorial synopsis, a chapter argument, an absorbed running
	 * head); the page simply shows no excerpt, which is the honest answer.
	 */
	opening?: { text: string; chapter: string } | null;
	/** Original publication year of the source work; null when unknown. */
	publication_year: number | null;
	/** This row IS the Modern English edition (language en-modern). */
	is_modern_edition: boolean;
	/** A Modern English edition of this work is published and can be read. */
	has_modern_edition: boolean;
	/** Content locales this work is actually published in (sorted, en-modern
	 * excluded) — the only locales an hreflang alternate should point at, since
	 * books are per-language rows with no English fallback. */
	available_languages: string[];
	/** Painter, title and year of the cover artwork, for the books that wear a
	 * real painting; null for every other cover. The art is Met Open Access
	 * (CC0), so this is courtesy rather than obligation — and provenance a
	 * reader can check. */
	artwork_credit: string | null;
	/**
	 * People found IN this work who have a bio of their own (not its author) —
	 * links to their author pages, in curated order. Optional so an API running
	 * behind this build simply renders no section; already language-gated, so
	 * every entry is a live link.
	 */
	featured_people?: FeaturedPerson[];
	/**
	 * How many reviewed quotations this book's author has — the page shows a
	 * "Quotes from {author}" link when it is non-zero (English only, as the quote
	 * pages are). Optional so an API running behind this build simply omits it.
	 */
	author_quote_count?: number;
	/**
	 * The reader's guide(s) for this work — the articles that explain it, linked
	 * back from a "Reader's guide" section (the reverse of an article's Read-next
	 * funnel; see library/serializers.guides_for_book). Per-language, matching
	 * `AuthorDetail.articles`: a localized edition gets its own translated guide
	 * or `[]`, never the English one. Optional so an API running behind this
	 * build omits it cleanly.
	 */
	guides?: ArticleLink[];
	/**
	 * A printable leader's guide exists for this edition (/books/<slug>/guide —
	 * `getBookGuide`). Optional so an API running behind this build omits it.
	 */
	has_leader_guide?: boolean;
	/**
	 * A year-long devotional read by the calendar: the page offers today's
	 * reading (/today/<slug>/ — `getDailyReading`). Optional so an API running
	 * behind this build omits it.
	 */
	daily?: boolean;
	/** This devotional's year-long plan in this language (plan_seed.DAILY_PLANS),
	 *  or "". Optional so an API running behind this build omits it. */
	daily_plan?: string;
	/** A book of the Bible: the library's sermons whose text is in it (the first
	 *  few, in canon order), their total, and the sermons shelf's facet name for
	 *  the book ("Psalms"). Null on any other book and where no sermon treats it;
	 *  optional so an API behind this build omits it. */
	bible_sermons?: { book: string; count: number; sermons: SermonSummary[] } | null;
	/** A book of the Bible: the classics written on it — commentaries, catenas,
	 *  an exposition of one passage (library/bible_companions) — as cards. []
	 *  on every other book; optional so an API behind this build omits it. */
	read_alongside?: BookSummary[];
	/** A book of the Bible: its overview card (library/bible_overview) — the
	 *  traditional author and date as the editorial words them, a one-line
	 *  theme, and a key verse quoted from the Open Word Bible with where it sits
	 *  in the reader. Null on every other book; optional so an API behind this
	 *  build omits it. */
	bible_overview?: BibleOverview | null;
}

export interface BibleOverview {
	author: string;
	date: string;
	theme: string;
	/** Null only if the Bible lookup cannot resolve the reference. `chapter` is
	 *  the Bible chapter; `verse` the reader's `#v<n>` anchor in it, or null
	 *  where it prints none there (a verse in a range, or in the chapter before). */
	key_verse: { reference: string; text: string; chapter: number; verse: number | null } | null;
}

/** An article surfaced on another page that links to it — a reader's guide on
 *  the book page it explains, or an author's articles on their own page. Both
 *  sides serve the same three fields (see `guides_for_book` /
 *  `articles_for_author`) and render through `ArticleLinkCard`. */
export interface ArticleLink {
	slug: string;
	h1: string;
	description: string;
}

export interface ChapterNav {
	order: number;
	title: string;
}

export interface Chapter {
	order: number;
	title: string;
	body_html: string;
	word_count: number;
	book_title: string;
	book_slug: string;
	author_name: string;
	author_slug: string;
	/** This edition's source: an original or an AI translation (chapters are
	 * per-language rows under a per-language Book).
	 * Optional: a chapter page prerendered before the API served the field
	 * bakes it absent, and an absent value must read as "not translated". */
	source_type?: SourceType;
	/** The book's rights, as `BookDetail.public_domain`. */
	public_domain?: boolean;
	/** The audience of the book's series ("young_readers", "teens", "adults"),
	 * or "" for a book in no series. Optional: an API behind this build omits it. */
	book_audience?: string;
	/** This chapter belongs to the Modern English edition. */
	is_modern_edition: boolean;
	/** A Modern English edition of this work exists (offer the toggle). */
	has_modern_edition: boolean;
	/** The book's published locales (en-modern excluded). Chapter counts match
	 * across a book's translations. */
	available_languages: string[];
	/** The subset whose chapter pages are offered to search — English plus
	 * reviewed or native editions — and so the chapter page's hreflang
	 * (`chapterHreflang`). Optional: an API behind this build omits it, and the
	 * page then carries no hreflang, as before. */
	indexed_languages?: string[];
	prev: ChapterNav | null;
	next: ChapterNav | null;
	/**
	 * The passages this chapter treats, for the scripture index at its foot.
	 * `page` is null when the citation floor withheld a page for that
	 * reference — the server owns the floor, so only the server can say what is
	 * linkable. English chapters only; optional so an API running behind this
	 * build simply renders no row.
	 */
	scripture_refs?: { ref: string; page: ScripturePageRef | null }[];
	/**
	 * For a chapter of the Bible itself: a few passages to read beside it, each
	 * a chapter of a Bible book the library has (`book` slug, reader `order`).
	 * From OpenBible.info's crowd-voted cross-references, CC BY — the page must
	 * credit them wherever it lists them. [] for every other chapter; optional
	 * so an API behind this build simply renders no row.
	 */
	related_passages?: { reference: string; book: string; order: number }[];
	/**
	 * For a chapter of the Bible itself (the `the-bible` series): the scripture
	 * page of the passage it is — the classics and sermons that quote it — when
	 * that chapter earned one (`chapter` set), else the book's overview
	 * (`chapter` null), which the introduction and conclusion link too. Null
	 * where the book has no page at all, and for every other book — the server
	 * owns the citation floor. Optional: an API behind this build omits it.
	 */
	classics_page?: {
		book: string;
		book_title: string;
		chapter: number | null;
		/** How many passages treat the chapter; null for the overview. */
		citing_count: number | null;
	} | null;
	/**
	 * For a chapter of a Bible book that has a catena (`catena-on-john` for
	 * `gospel-of-john`): the catena, its chapter on this one, and the verse
	 * spans it comments on ("3:14–16") — the "What the Church has said" chips.
	 * The excerpts come from `getChapterCatena` when a reader opens one. Null
	 * for every other chapter; optional: an API behind this build omits it.
	 */
	catena?: CatenaPointer | null;
	/**
	 * A chapter of the Bible itself: its verses the library's classics quote
	 * most ("Most quoted in the classics"), most-quoted first — `count` is the
	 * distinct passages quoting it, the figure its verse page publishes. Only
	 * verses whose /scripture/ page was built. [] for every other chapter;
	 * optional: an API behind this build omits it.
	 */
	quoted_verses?: { verse: number; reference: string; count: number; page: ScripturePageRef }[];
	/**
	 * A chapter of the Bible itself: the chapters of the classics written on it
	 * that treat it (library/bible_companions). `order` is null for a book on
	 * this one passage (Watson's Beatitudes on Matthew 5), which opens at its
	 * start. [] for every other chapter; optional: an API behind this build
	 * omits it.
	 */
	read_alongside?: {
		book: string;
		book_title: string;
		author_name: string;
		order: number | null;
		title: string;
	}[];
	/** A chapter of the Bible itself: the sermons preached on it, the first few,
	 *  with how many there are and the book's name on the sermons shelf's book
	 *  facet. Null for every other chapter and one no sermon is on. */
	chapter_sermons?: { book: string; count: number; sermons: SermonSummary[] } | null;
	/**
	 * The young-reader editions' end-of-chapter questions — plain text, the
	 * answers written for the adult reading along. Empty (or absent, from an
	 * API behind this build) everywhere else.
	 */
	study_questions?: { question: string; answer: string }[];
	/** One or two sentences on what happens in this chapter ("In this
	 *  chapter"), and the previous chapter's ("Previously:"); "" when none
	 *  has been written. Optional: an API behind this build omits them. */
	summary?: string;
	previously?: string;
	/** The part of the book this chapter is in; null for a book in one piece. */
	part?: ChapterPart | null;
	/** Another chapter of this edition has the same title, so the page names
	 *  this one with its part ("The First Stage (Part Two)"). */
	title_repeats?: boolean;
}

/** Where a cited reference's scripture page lives, when one exists. */
export interface ScripturePageRef {
	book: string;
	chapter: number;
	verse: number | null;
}

export interface Language {
	code: string;
	name: string;
	native_name: string;
	/** Right-to-left script — the reader flips direction for these. */
	rtl?: boolean;
	/** English: the language content is authored in. */
	is_source?: boolean;
	/** Registry lifecycle: 'draft' | 'translating' | 'live'. */
	status?: string;
}

export interface ChapterHit {
	type: 'chapter';
	book_slug: string;
	book_title: string;
	author_name: string;
	chapter_order: number;
	chapter_title: string;
	/** The book's cover, so a passage carries the same visual anchor as its book. */
	cover_url: string;
	cover_color: string;
	/** What the thumbnail's type needs; absent from an API behind this build. */
	cover?: CoverFace;
	snippet: string;
	/** Publish date (YYYY-MM-DD) for the "newest" sort; "" if unknown. */
	date: string;
}

export interface SermonHit {
	type: 'sermon';
	sermon_slug: string;
	sermon_title: string;
	author_name: string;
	scripture_ref: string;
	snippet: string;
	/** Publish date (YYYY-MM-DD) for the "newest" sort; "" if unknown. */
	date: string;
}

export interface AuthorHit {
	type: 'author';
	author_slug: string;
	author_name: string;
	/** May be "" — the row reads fine without one, so no placeholder is drawn. */
	photo_url: string;
	snippet: string;
	/** Publish date (YYYY-MM-DD) for the "newest" sort; "" if unknown. */
	date: string;
}

export interface BookHit {
	type: 'book';
	book_slug: string;
	book_title: string;
	author_name: string;
	cover_url: string;
	/** Dominant cover colour, filling the reserved box before/instead of the image. */
	cover_color: string;
	/** What the thumbnail's type needs; absent from an API behind this build. */
	cover?: CoverFace;
	snippet: string;
	/** Publish date (YYYY-MM-DD) for the "newest" sort; "" if unknown. */
	date: string;
}

export interface TopicHit {
	type: 'topic';
	topic_slug: string;
	topic_title: string;
	snippet: string;
	/** Publish date (YYYY-MM-DD) for the "newest" sort; "" if unknown. */
	date: string;
}

export interface PlanHit {
	type: 'plan';
	plan_slug: string;
	plan_title: string;
	snippet: string;
	/** Publish date (YYYY-MM-DD) for the "newest" sort; "" if unknown. */
	date: string;
}

export interface ArticleHit {
	type: 'article';
	article_slug: string;
	/** The article's on-page headline (`h1`) — the display title. */
	article_title: string;
	/** Excerpt of the standfirst; an article carries no author or cover. */
	snippet: string;
	/** Publish date (YYYY-MM-DD) for the "newest" sort; "" if unknown. */
	date: string;
}

export interface ScriptureHit {
	type: 'scripture';
	/** Book slug for the `/scripture/<book>/<chapter>[/<verse>]` link. */
	book_slug: string;
	chapter: number;
	/** A specific verse, or null for a whole-chapter page. */
	verse: number | null;
	/** The human label the row shows — "Romans 8:28" / "Romans 8". */
	reference: string;
	/** Always "" — a scripture page is an aggregation, with no prose of its own. */
	snippet: string;
	/** Always "" — a scripture page has no date to sort by. */
	date: string;
}

/**
 * A reviewed quotation whose words the query holds (search_quotes.py).
 * English-only, as the quotes are; links to the paragraph it was taken from.
 */
export interface QuoteHit {
	type: 'quote';
	quote_slug: string;
	text: string;
	author_slug: string;
	author_name: string;
	paragraph: number;
	source: Pick<QuoteSource, 'kind' | 'slug' | 'title' | 'work' | 'order'>;
	/** The quotation with the words that matched marked. */
	snippet: string;
	/** Always "" — a quote has no date of its own. */
	date: string;
	/** The query is a run of the quote's own words: the reader is quoting it. */
	phrase?: boolean;
}

/**
 * A question the library has already answered on one of its pages, matched to
 * the question the reader typed (search_answers.py).
 */
export interface AnswerHit {
	type: 'answer';
	/** The library's question, and its answer (plain text). */
	question: string;
	answer: string;
	/** The page it is answered on. */
	work_kind: 'book' | 'sermon' | 'topic' | 'article' | 'author';
	work_slug: string;
	work_title: string;
	/** The question with the words that matched marked. */
	snippet: string;
	date: string;
}

export type SearchHit = (
	| ChapterHit
	| SermonHit
	| AuthorHit
	| BookHit
	| TopicHit
	| PlanHit
	| ArticleHit
	| ScriptureHit
	| QuoteHit
	| AnswerHit
) & {
	/** An admin pinned this as the best match for the query; it leads the list. */
	pinned?: boolean;
	/** An author the query names, however spelt ("d l moody" → Dwight L. Moody). */
	named?: boolean;
	/** The result most readers open for this query (search.py apply_choices). */
	chosen?: boolean;
};

export type SearchType = SearchHit['type'];
export type SearchSort = 'relevance' | 'title' | 'newest';

export interface LanguageHint {
	code: string;
	name: string;
	native_name: string;
}

export interface SearchResponse {
	query: string;
	results: SearchHit[];
	/** A "did you mean" term when the query found nothing (fuzzy-matched). */
	suggestion?: string;
	/** The word actually searched, when an admin's synonym replaced the query. */
	searched_for?: string;
	/** The query with a misspelt word corrected, searched alongside it. */
	also_searched_for?: string;
	/** Another live language the query names ("español", "kitabu"): the page
	    offers a link to that language's site (search.py language_hint). */
	language_hint?: LanguageHint;
	/** The verse the query quotes by its words ("John 3:16"). */
	verse?: string;
	/**
	 * How many matches EXIST per type, which is not how many `results` holds:
	 * the merged list is capped per type so no one kind crowds out the others.
	 * Absent types have no matches at all.
	 */
	totals?: Partial<Record<SearchType, number>>;
	/** True where counting stopped at the server's ceiling — show "N+". */
	totals_capped?: Partial<Record<SearchType, boolean>>;
	/** Rows per "show more" page. */
	page_size?: number;
	/**
	 * The shelf this search was narrowed to, resolved server-side so the page can
	 * name it. Present only when `?in=` was sent; **null** when it named a place
	 * that doesn't exist in this language — an empty list under a confident
	 * label would be a lie, so the page says the shelf isn't there.
	 */
	scope?: SearchScope | null;
}

/** A place a search was narrowed to — see `library.search.scope_entry`. */
export interface SearchScope {
	kind: 'author' | 'topic' | 'book';
	slug: string;
	label: string;
}

/** One type's matches, ordered over ALL of them — the "show more" response. */
export interface SearchPageResponse {
	query: string;
	type: SearchType;
	sort: SearchSort;
	offset: number;
	results: SearchHit[];
}

export interface SermonSummary {
	slug: string;
	language: string;
	title: string;
	scripture_ref: string;
	scripture_book: string | null;
	scripture_book_order: number | null;
	/** "In brief" TL;DR (plain text); "" when none has been written yet. */
	summary: string;
	preached_on: string | null;
	word_count: number;
	/** `bio` comes only when the author has no `tagline` (the shelf heading
	 *  reads `tagline || bio`). */
	author: CardAuthor & { bio?: string };
	/** Published topics this sermon belongs to (for the shelf's topic filter). */
	topics: TopicChip[];
	/** When the sermon was added to Ochorus (ISO) — powers the "recent" feed. */
	created_at: string;
	/** Last modification (ISO) — the sitemap's `<lastmod>`; see BookSummary. */
	updated_at?: string;
}

/** The slim row "Sermon of the day" picks from (`?fields=pick`): only what
 *  its cards draw. The pick is made in the browser from EVERY sermon in the
 *  language, so the whole shelf was being fetched for one card. */
export type SermonPick = Pick<
	SermonSummary,
	'slug' | 'language' | 'title' | 'scripture_ref' | 'word_count'
> & { author: CardAuthor };

/** Adjacent sermon in the author's corpus, for prev/next navigation. */
export interface SermonNeighbour {
	slug: string;
	title: string;
}

export interface Sermon extends SermonSummary {
	body_html: string;
	source_type: SourceType;
	source_url: string;
	/** Free-text rights/credit note. Blank for a public-domain sermon (the page
	 * shows its generic public-domain line); set for one used by permission,
	 * where it replaces that line so the sermon is never mislabelled. */
	attribution?: string;
	author_name: string;
	author_slug: string;
	author_photo: string;
	/** The preacher's entity identifiers (Wikidata, Wikipedia…) for JSON-LD
	 *  `sameAs`. Optional: an API behind this build omits it. */
	author_same_as?: string[];
	/** Previous / next sermon by the same author (shelf order); null at the ends. */
	prev: SermonNeighbour | null;
	next: SermonNeighbour | null;
	/** Distinct passages the sermon engages (its text + body citations). */
	scripture_refs: string[];
	/** Reference → `/scripture/<book>/<chapter>/` page URL, for the refs whose
	 * chapter cleared the scripture-graph floor. The chip row links there (a
	 * crawlable internal link) and falls back to search for refs not present. */
	scripture_links: Record<string, string>;
	/** Answered study questions (plain text), shown as a "Questions for
	 * reflection" section and emitted as FAQPage JSON-LD. Empty = none written. */
	study_questions: { question: string; answer: string }[];
	/** "Main points": 3–5 plain-text points in the sermon's own order; optional
	 * so an API behind this build simply shows no box. */
	main_points?: string[];
	difficulty: Difficulty;
	/** Topical shelves this sermon belongs to (localized), for cross-links. */
	topics: TopicChip[];
	/** Content locales this sermon is published in (sorted, en-modern excluded)
	 * — the only locales an hreflang alternate should point at (per-language
	 * rows, no English fallback). */
	available_languages: string[];
	/**
	 * How many reviewed quotations this sermon's author has — the page shows a
	 * "Quotes from {author}" link when it is non-zero (English only, as the quote
	 * pages are). Optional so an API running behind this build simply omits it.
	 */
	author_quote_count?: number;
	/** The preacher's years, for the byline. Optional: an API behind this build omits them. */
	author_birth_year?: number | null;
	author_death_year?: number | null;
	/**
	 * Whether the body opens with a quotation of its own preaching text (a
	 * leading blockquote of the verse; backend `scripture.opens_with_text`). The
	 * page then prints the verse once — the preacher's wording — rather than its
	 * house-Bible copy as well. Optional: an older API omits it, and both show.
	 */
	text_in_body?: boolean;
}

export interface AuthorBio {
	slug: string;
	name: string;
	bio: string;
	photo_url: string;
	birth_year: number | null;
	death_year: number | null;
	book_count: number;
	sermon_count: number;
	/** A full long-form biography exists (vs. a one-line stub). */
	has_long_bio: boolean;
	/**
	 * Words in that long biography in this language (0 without one) — what the
	 * home page's "Tonight" shelf times a one-sitting read by. Optional: an API
	 * behind this build omits it, and no biography makes that shelf.
	 */
	bio_word_count?: number;
	/**
	 * How many REVIEWED quotations /quotes/<slug>/ lists; 0 means no quote page.
	 * Language-independent (the quote pages are English). Optional so an API
	 * running behind this build reads as none.
	 */
	quote_count?: number;
}

/** What `AuthorTile` draws — see `CoverBook`. A field the tile starts reading
 *  goes in this list, and the home snapshot then carries it too. */
export const AUTHOR_TILE_KEYS = ['slug', 'name', 'photo_url', 'book_count'] as const;
export type AuthorTileData = Pick<AuthorBio, (typeof AUTHOR_TILE_KEYS)[number]>;

/** A writer's dates as displayed: "1843–1919", or "b. 1938" when there is no
 * death year — a bare "1938–" reads as a typo rather than as "still living".
 * Empty when the birth year is unknown, so callers can drop the whole element.
 *
 * Shared because the same lifespan appears on the biographies list, the author
 * page (twice) and a book's byline; inlined, the four drifted apart.
 * `bornLabel` is passed in because translation lives in the component layer.
 */
export const formatLifespan = (
	birth: number | null,
	death: number | null,
	bornLabel: string
): string => (!birth ? '' : death ? `${birth}–${death}` : `${bornLabel} ${birth}`);

/** Whether the "Full life" badge/filter still discriminates the roster: the
 * share of writers with a full-length bio sits in a middle band. Below it the
 * badge is on almost no card; above it on almost every card (English is ~98%) —
 * either way it is noise, not signal. `has_long_bio` is per-language, so this
 * self-tunes per locale. Judge it over the WHOLE locale roster, not a slice, so
 * a card's badge doesn't flicker between the index and an era page.
 *
 * Shared because the biographies index and the per-era pages both need it, and
 * the band literals must live in exactly one place. */
export const fullLifeDiscriminates = (authors: AuthorBio[]): boolean => {
	if (!authors.length) return false;
	const share = authors.filter((a) => a.has_long_bio).length / authors.length;
	return share >= 0.05 && share <= 0.85;
};

/** A book this person is found IN but did not write, with the role they play. */
export interface AppearsInBook extends BookSummary {
	role: PersonRole;
	/** Their lone subject: a book ABOUT them (a life, a Key Teachings
	 *  companion), shelved under its own heading rather than "Also appears in". */
	about?: boolean;
}

export interface AuthorDetail extends AuthorBio {
	bio_html: string;
	/** A reading plan drawn from this author's books (the API prefers one made
	 *  only of them), for the page's "a day at a time" card. Optional: a
	 *  prerender against an older API omits it. */
	plan?: { slug: string; title: string; day_count: number } | null;
	/** How the bio in the requested language got here: "public_domain" for the
	 * source-language original, "ai_translation" otherwise.
	 * Optional for the same prerender-before-API reason as Chapter.source_type. */
	bio_source_type?: SourceType;
	books: BookSummary[];
	sermons: SermonSummary[];
	/** Topical shelves this author appears in (via their books/sermons). */
	topics: TopicChip[];
	/**
	 * Books this person is found IN but did not write (the reverse of a book's
	 * featured_people) — books they wrote are under `books`. Optional so an API
	 * running behind this build simply renders no section.
	 */
	appears_in?: AppearsInBook[];
	/**
	 * Articles ABOUT this person — the guides to their books and the essays whose
	 * Read-next funnel names them (see `articles_for_author`). Per-language like
	 * the rest of the page, as a book's `guides` is: a locale with translated
	 * articles gets those, one without gets `[]` and no section. Optional so an
	 * API running behind this build omits it cleanly.
	 */
	articles?: ArticleLink[];
	/**
	 * The biography hubs this writer is on that exist in this language — their
	 * traditions, then their place (see `Hub`). Optional so an API running
	 * behind this build renders no chips.
	 */
	hubs?: HubChip[];
	/** How many REVIEWED quotations this author has; 0 means no quote page. */
	quote_count?: number;
	/**
	 * The locales where this page has something of the writer's own — a bio, a
	 * book or a sermon: `hasOwnContent`'s rule, across languages. The page's
	 * hreflang set, so no alternate names a noindexed page. Optional so an API
	 * running behind this build falls back to every advertised locale.
	 */
	available_languages?: string[];
	/**
	 * A short question-and-answer set shown at the foot of the page and emitted as
	 * schema.org `FAQPage` markup. Plain-text pairs, in the requested language only
	 * (empty/absent when this locale has no translated set — the no-fallback rule
	 * the bio follows). Optional so an API behind this build renders no Q&A band.
	 */
	faq?: { q: string; a: string }[];
	/**
	 * "Where to start with <author>": 3–5 of the books listed below, best first,
	 * each with a one-line reason. English only for now (empty elsewhere), and
	 * optional so an API behind this build renders no list.
	 */
	start_with?: { slug: string; why: string }[];
	/**
	 * Authoritative identifiers for this person — Wikipedia, Wikidata — emitted
	 * as schema.org `sameAs`. Empty for the house byline and for contemporary
	 * contributors, and optional besides: an API running behind this build
	 * simply omits the property rather than breaking the markup.
	 */
	same_as?: string[];
	/**
	 * Visible credit for the portrait, shown as a colophon on this page. Set only
	 * when the portrait is a Creative Commons image whose licence requires
	 * attribution; blank/absent for a public-domain portrait or none at all.
	 * Optional so an API behind this build simply renders no credit line.
	 */
	photo_attribution?: string;
	/** The portrait's source page (Wikimedia Commons File:), used as the credit
	 * link. Optional for the same prerender-before-API reason. */
	photo_source_url?: string;
	/**
	 * Life-and-ministry events for the timeline, oldest first. Present only for
	 * the handful of authors that have been curated; everyone else keeps the
	 * plain lifespan bar. Optional for the same prerender-before-API reason.
	 */
	milestones?: Milestone[];
}

/** One dot on the author-page timeline. `key` marks a turning point to emphasise. */
export interface Milestone {
	year: number;
	label: string;
	key?: boolean;
}

/**
 * Fetch a single localized item, falling back to English when it doesn't exist
 * in the requested language. Content is currently English-only, and even once
 * translations exist a missing one should degrade to the original rather than
 * throw — otherwise a reader whose language has no copy of a book gets a raw
 * 500 on the page load instead of readable text.
 */
async function localized<T>(
	path: (lang: string) => string,
	language: string,
	f?: Fetch
): Promise<T> {
	return (await localizedWithLang<T>(path, language, f)).data;
}

/**
 * As `localized`, but reports which language actually answered.
 *
 * The fallback above is deliberately silent, which is right for rendering the
 * text but wrong for describing it: a caller that assumes it got the language it
 * asked for will label English prose as Arabic. That is worse than saying
 * nothing — `lang` drives hyphenation and how a screen reader pronounces the
 * words, so a wrong value actively misleads where a missing one merely
 * abstains. Payloads that carry their own `language` (sermons) should use that;
 * this is for the ones that do not (chapters, biographies).
 */
export async function localizedWithLang<T>(
	path: (lang: string) => string,
	language: string,
	f?: Fetch
): Promise<{ data: T; language: string }> {
	try {
		return { data: await apiFetch<T>(path(language), {}, f), language };
	} catch (e) {
		if (language !== 'en' && e instanceof ApiError && e.status === 404) {
			return { data: await apiFetch<T>(path('en'), {}, f), language: 'en' };
		}
		throw e;
	}
}

export const listBooks = (language = 'en', f?: Fetch) =>
	apiFetch<BookSummary[]>(`/api/library/books/?language=${language}`, {}, f);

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

/** `{slug: order}` for the books whose own text starts past a leading preface,
 *  dedication or apology (backend `front_matter`, the twin of `$lib/frontMatter`).
 *  English only; other languages answer `{}`. The sitemap's opening chapters. */
export const listStoryStarts = (language = 'en', f?: Fetch) =>
	apiFetch<Record<string, number>>(`/api/library/books/story-starts/?language=${language}`, {}, f);

/** The slim book row the A–Z draws (`?fields=index`): title, link, writer, and
 * the series that tells the Bible's books apart. A fraction of the full shelf,
 * which the prerender would otherwise inline into /authors/ (bug #19). */
export type BookIndexRow = Pick<BookSummary, 'slug' | 'title' | 'author' | 'series'>;

export const listBookIndex = (language = 'en', f?: Fetch) =>
	apiFetch<BookIndexRow[]>(`/api/library/books/?language=${language}&fields=index`, {}, f);

export const listAuthors = (language = 'en', f?: Fetch) =>
	apiFetch<AuthorBio[]>(`/api/library/authors/?language=${language}`, {}, f);

/** Birth years (null = undated) of the writers on each live language's
 * Biographies shelf — what the era pages bucket (via `eraOf`) to know which
 * locales have writers in their era, for hreflang. */
export const listEraPresence = (f?: Fetch) =>
	apiFetch<Record<string, (number | null)[]>>('/api/library/authors/eras/', {}, f);

/** A series the house imprint's books run in, named in the requested language;
 * `books` holds their slugs in volume order. */
/** A series on /originals; `audience` (from SeriesFor) groups the shelf. */
export interface OriginalsSeries extends Pick<SeriesFor, 'audience'> {
	slug: string;
	title: string;
	description: string;
	books: string[];
}

/** The /originals shelf: Ochorus' own books in one language, the series they
 * run in, and how many the imprint has in each language (most first). */
export interface OriginalsShelf {
	books: BookSummary[];
	series: OriginalsSeries[];
	languages: { code: string; count: number }[];
}

export const getOriginals = (language = 'en', f?: Fetch) =>
	apiFetch<OriginalsShelf>(`/api/library/originals/?language=${language}`, {}, f);

export const getAuthor = (slug: string, language = 'en') =>
	localized<AuthorDetail>((l) => `/api/library/authors/${slug}/?language=${l}`, language);

/** An author plus the language their biography is actually in — see getChapterWithLang. */
/** Whether an author page has anything of the writer's OWN in its language —
 * a bio (it no longer falls back to English), a book or a sermon. Without one
 * the page is a name and dates, and is kept out of the index; the sitemap's
 * author entries apply the same rule from the per-locale lists. */
export const hasOwnContent = (
	a: Pick<AuthorDetail, 'bio' | 'bio_html' | 'books' | 'sermons'>
): boolean => !!(a.bio_html || a.bio) || a.books.length > 0 || a.sermons.length > 0;

export const getAuthorWithLang = (slug: string, language = 'en', f?: Fetch) =>
	localizedWithLang<AuthorDetail>(
		(l) => `/api/library/authors/${slug}/?language=${l}`,
		language,
		f
	);

/** A book edition's API path — also what a download stores it under
 * ($lib/offlineBooks), so the two must stay one function. */
export const bookApiPath = (slug: string, language: string) =>
	`/api/library/books/${slug}/?language=${language}`;

export const getBook = async (slug: string, language = 'en', f?: Fetch) =>
	requireFields<BookDetail>(
		`book ${slug}`,
		await localized<BookDetail>((l) => bookApiPath(slug, l), language, f),
		BOOK_FIELDS
	);

/** A book in exactly `language` — no English fallback: a 404 means that
 *  language has no edition (the season calendar must not stand English in). */
export const getBookExact = async (slug: string, language: string) =>
	requireFields<BookDetail>(
		`book ${slug}`,
		await apiFetch<BookDetail>(bookApiPath(slug, language)),
		BOOK_FIELDS
	);

/** A chapter's API path. The build's chapter batcher ($lib/chapterBatch) must
 * recognise exactly this shape, so its test builds requests with it; a
 * download ($lib/offlineBooks) stores each chapter under it. */
export const chapterApiPath = (slug: string, order: number, language: string) =>
	`/api/library/books/${slug}/chapters/${order}/?language=${language}`;

/**
 * A run of one book edition's chapters, each exactly as the single-chapter
 * endpoint serves it: chapters `from`..`from + limit - 1`. For the web build's
 * chapter batcher ($lib/chapterBatch); the API caps `limit` (CHAPTER_BATCH_MAX).
 */
export const getChapterRun = (
	slug: string,
	language: string,
	from: number,
	limit: number,
	f?: Fetch
) =>
	apiFetch<Chapter[]>(
		`/api/library/books/${slug}/chapters/?language=${encodeURIComponent(language)}&from=${from}&limit=${limit}`,
		{},
		f
	);

export const getChapter = async (slug: string, order: number, language = 'en') =>
	requireFields<Chapter>(
		`chapter ${slug}/${order}`,
		await localized<Chapter>((l) => chapterApiPath(slug, order, l), language),
		CHAPTER_FIELDS
	);

/**
 * A chapter plus the language its body is actually in. The Chapter payload
 * carries no language of its own, and the reader needs the real one for the
 * prose's `lang` attribute — see localizedWithLang.
 */
export const getChapterWithLang = async (
	slug: string,
	order: number,
	language = 'en',
	f?: Fetch
) => {
	// The route the chapter reader actually takes, so this is where the guard
	// has to be: `getChapter` above is the notebook's and the search drawer's
	// path, and guarding only that would leave the reader itself unchecked.
	const res = await localizedWithLang<Chapter>((l) => chapterApiPath(slug, order, l), language, f);
	return {
		...res,
		data: requireFields<Chapter>(`chapter ${slug}/${order}`, res.data, CHAPTER_FIELDS)
	};
};

/** A chapter in exactly `language` — a 404 is a 404, with no English fallback.
 *  The Modern English route's fetch: falling back there would put the original
 *  text at the modern edition's address, and fetch a whole chapter to discard. */
export const getChapterExact = async (slug: string, order: number, language: string, f?: Fetch) =>
	requireFields<Chapter>(
		`chapter ${slug}/${order}`,
		await apiFetch<Chapter>(chapterApiPath(slug, order, language), {}, f),
		CHAPTER_FIELDS
	);

/** A Bible chapter's catena: which book, and its chapter on this one. */
export interface CatenaPointer {
	slug: string;
	title: string;
	/** The catena's chapter order (its reader URL), not the Bible chapter. */
	chapter: number;
	/** The verse spans it comments on, in order ("3:1–2", "7:53–8:11"). */
	verses: string[];
}

/** One span of verses the catena quotes, and the openings of the excerpts it
 *  gives them, oldest commentator first. */
export interface CatenaPassage {
	/** "3:14–16" — matches an entry of `CatenaPointer.verses`. */
	ref: string;
	/** "John 3:14–16". */
	reference: string;
	/** The opening of the verses' text (Open Word Bible). */
	text: string;
	/** The catena chapter the block is in — usually `CatenaPointer.chapter`,
	 *  but a span the catena files with the next chapter (John 7:53–8:11) is
	 *  in that one. */
	chapter: number;
	/** The block's paragraph index in that chapter — its `?p=` link. */
	p: number;
	excerpts: { author: string; work: string; text: string }[];
}

/** What the Church has said on one chapter of a Bible book (404 where its
 *  catena has nothing — the chapter's `catena` field says when to ask). */
export const getChapterCatena = (slug: string, order: number, f?: Fetch) =>
	apiFetch<{ catena: Omit<CatenaPointer, 'verses'>; passages: CatenaPassage[] }>(
		`/api/library/books/${slug}/chapters/${order}/catena/`,
		{},
		f
	);

/** The queries readers search most (aggregate, public). Empty when the log is
 * too sparse — the caller falls back to browse-topic chips. */
export const getPopularSearches = (language = 'en') =>
	apiFetch<{ queries: string[] }>(`/api/library/popular-searches/?language=${language}`);

export const listSermons = (language = 'en', f?: Fetch) =>
	apiFetch<SermonSummary[]>(`/api/library/sermons/?language=${language}`, {}, f);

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

/** Every sermon in `language` as a `SermonPick` — what the daily pick needs. */
export const listSermonPicks = (language = 'en') =>
	apiFetch<SermonPick[]>(`/api/library/sermons/?language=${language}&fields=pick`);

/** One sermon's outline (its main points), for the shelf's Sermon of the day
 *  band — `?fields=outline`, so the body never comes with it. */
export const getSermonOutline = (slug: string, language = 'en') =>
	apiFetch<{ slug: string; main_points: string[] }>(
		`/api/library/sermons/${encodeURIComponent(slug)}/?language=${language}&fields=outline`
	);

// Every language the library supports publishing in — not just ones that
// already have content — so the admin import picker can start a new language.
export const listImportLanguages = () => apiFetch<Language[]>('/api/admin/import/languages/');

// Create a name-only stub author from the import flow when the writer isn't in
// the system yet (bio/portrait filled in later). Returns the AuthorBio new row.
export const createAuthor = (name: string) =>
	apiFetch<AuthorBio>('/api/admin/authors/', { method: 'POST', body: JSON.stringify({ name }) });

// Falls back to English on a 404, like getBook/getChapter: a sermon detail view
// filters by (slug, language), so a language-switch on a sermon page or a shared
// /lg/sermons/<slug> link to an untranslated sermon would otherwise dead-end at
// the not-found page instead of degrading to the readable English original.
export const getSermon = async (slug: string, language = 'en', f?: Fetch) =>
	requireFields<Sermon>(
		`sermon ${slug}`,
		await localized<Sermon>((l) => `/api/library/sermons/${slug}/?language=${l}`, language, f),
		SERMON_FIELDS
	);

/**
 * A sermon's preaching text — its verse(s), for the card at the head of its
 * page — or null when the reference resolves to none or can't be fetched (the
 * card then shows the reference alone). Fetched in the page's load, so it is
 * baked into the prerendered HTML: fetched after hydration, the verses landed
 * after first paint and pushed "In brief" and the opening of the sermon down by
 * their own height (measured: CLS 0.07 on a desktop against a local API, and
 * 0.38 on a phone in dev — a real network only widens the gap). One cheap
 * local lookup per sermon page at build time (the bundled Bible text is in the API).
 *
 * It is decoration, so it may cost the page nothing it needs:
 *   - In the BUILD, a failure that is not a plain 404 switches the lookup off
 *     for the rest of the crawl. The prerender runs at concurrency 1 against
 *     the live API and retries a 5xx for 15s (api.ts), so an endpoint that is
 *     down would otherwise add 15s to every one of ~900 sermon pages; this way
 *     it costs the first one, and the rest ship the reference alone.
 *   - In the BROWSER — a client-side navigation, or the phone app, which
 *     prerenders nothing — the sermon must not wait on it: past ~1.2s it is
 *     dropped and the card shows the reference. Hydrating a prerendered page
 *     is unaffected: SvelteKit replays the response baked into the page.
 */
let preachingTextOff = false;
export async function getPreachingText(ref: string, f?: Fetch): Promise<ScriptureResult | null> {
	if (preachingTextOff) return null;
	const init: RequestInit = building ? {} : { signal: AbortSignal.timeout?.(1200) };
	try {
		return await apiFetch<ScriptureResult>(
			`/api/library/scripture/?ref=${encodeURIComponent(ref)}`,
			init,
			f
		);
	} catch (e) {
		if (building && !(e instanceof ApiError && e.status === 404)) preachingTextOff = true;
		return null;
	}
}

// --- Articles ----------------------------------------------------------------
// Original devotional/theological writing — no author, no chapters. Per-language
// rows like everything else, and translations exist (fr, lg, es, pt, sw) — do
// not assume English. See backend Article model.

export interface ArticleSummary {
	slug: string;
	language: string;
	/** The on-page headline / display title (the warm H1). */
	h1: string;
	/** SEO <title> text; "" falls back to h1. */
	meta_title: string;
	/** Standfirst — shown under the H1 and used as the meta description. */
	description: string;
	/** An English original is `public_domain`; a translation is
	 *  `ai_translation`. Shared vocabulary with Book/Sermon. */
	source_type: SourceType;
	/** Words in the body, derived server-side — feeds `readingTime()`. */
	word_count: number;
	sort_order: number;
	created_at: string;
	/** Last modification (ISO) — the sitemap's `<lastmod>`; see BookSummary. */
	updated_at?: string;
	/** Topics this article belongs to (localized chips) — the index builds its
	 *  filter tabs from these. Empty for an untagged article. */
	topics: TopicChip[];
	/** The cover card of the article's primary book — the first book its Read
	 *  next sends the reader to — or null when it names none that is published
	 *  in this language. Drawn as the card's cover and its "Leads to" line.
	 *  Optional (like `updated_at`): an API running behind this build omits it. */
	lead_book?: CoverBook | null;
	/** `guide` for a reader's guide to one book, else `article` — the index's
	 *  Questions / Book guides switch. Optional for the same reason; read it
	 *  through `isGuide()` in `$lib/articleIndex`, which falls back to the slug. */
	kind?: 'guide' | 'article';
}

/** A resolved "Read next" link the article funnels the reader to. */
export interface ArticleRelated {
	type: 'book' | 'sermon' | 'author';
	slug: string;
	title: string;
	/** Reader path, trailing-slashed (e.g. `/books/the-life-of-trust/`). */
	url: string;
	/** Thumbnail fields, present per kind so the card renders a cover/portrait,
	 *  not a bare link: a book carries `cover_url` + `cover_color`, an author
	 *  `photo_url`; a sermon carries neither (its tile is a drawn emblem). */
	cover_url?: string;
	cover_color?: string;
	photo_url?: string;
}

export interface Article extends ArticleSummary {
	body_html: string;
	/** Table of contents — the body's `<h2>` sections as `{id, text}` jump
	 *  targets. The ids are already present on the headings in `body_html`
	 *  (injected server-side in one pass), so the page renders this as an
	 *  on-this-page nav and never parses the body itself. */
	toc: { id: string; text: string }[];
	/** The funnel: books / sermons / bios to read next, already resolved to
	 *  titles + URLs server-side (unresolvable references are dropped). */
	related: ArticleRelated[];
	source_url: string;
	// `topics` (the localized chips linking back to the topic pages — the other
	// half of the bidirectional funnel) is inherited from ArticleSummary.
	/** Content locales this article is published in — the only locales an
	 *  hreflang alternate should point at (per-language rows, no fallback). */
	available_languages: string[];
	/** Up to three other articles sharing a topic with this one, closest first
	 *  — the "More on …" row. Optional: an API running behind this build omits it. */
	more_articles?: ArticleSummary[];
	/** The passages the body cites (first mention first, capped) and their
	 *  `/scripture/…` pages where one exists — the same pair a sermon carries. */
	scripture_refs?: string[];
	scripture_links?: Record<string, string>;
	/** Answer-first Questions and Answers (plain text), drawn from the body.
	 *  Optional: an API running behind this build omits it. */
	qa?: { question: string; answer: string }[];
}

export const listArticles = (language = 'en', f?: Fetch) =>
	apiFetch<ArticleSummary[]>(`/api/library/articles/?language=${language}`, {}, f);

/**
 * Every article a reader in `language` can have read, for naming them (reading
 * history, the export): that language's rows, then the English originals it
 * falls back to (`getArticle` serves English where a translation is missing),
 * one entry per slug with the reader's own language winning. Best-effort —
 * a failed fetch is an empty list, as the other catalogues there are.
 */
export async function listArticlesWithFallback(language: string): Promise<ArticleSummary[]> {
	const [own, en] = await Promise.all([
		listArticles(language).catch(() => [] as ArticleSummary[]),
		language === 'en'
			? Promise.resolve([] as ArticleSummary[])
			: listArticles('en').catch(() => [] as ArticleSummary[])
	]);
	const bySlug = new Map(en.map((a) => [a.slug, a]));
	for (const a of own) bySlug.set(a.slug, a);
	return [...bySlug.values()];
}

// Falls back to English on a 404, like getSermon: an article detail filters by
// (slug, language), so a language switch or a shared /lg link to an
// untranslated article degrades to the English original rather than a 404.
export const getArticle = async (slug: string, language = 'en', f?: Fetch) =>
	requireFields<Article>(
		`article ${slug}`,
		await localized<Article>((l) => `/api/library/articles/${slug}/?language=${l}`, language, f),
		ARTICLE_FIELDS
	);

/**
 * Suggestions as you type: the people, books, topics and plans the letters so
 * far already name ("mo" → Dwight L. Moody). Same hit shape as `search`;
 * navigational kinds only, and never logged server-side.
 */
export const searchComplete = (q: string, language = 'en') =>
	apiFetch<SearchResponse>(`/api/library/search/complete/?${new URLSearchParams({ q, language })}`);

/**
 * The longest query the search box takes. A longer one is no search anyone
 * means, and past about 4 KB of URL the API's server refused the request line
 * with an HTML error page the search page could not read (bug review
 * 2026-11-22, #35). The API trims to the same length.
 */
export const SEARCH_MAX_CHARS = 200;

export const search = (q: string, language = 'en', scope = '') => {
	const params = new URLSearchParams({ q: q.slice(0, SEARCH_MAX_CHARS), language });
	if (scope) params.set('in', scope);
	return apiFetch<SearchResponse>(`/api/library/search/?${params}`);
};

/**
 * Tell the server a search result was opened — anonymous, fire-and-forget.
 *
 * The only signal that separates "the search found forty things" from "the
 * search found the thing". `position` is the 1-based rank in the list the
 * reader was actually shown.
 */
export const recordSearchClick = (
	query: string,
	type: SearchType,
	position: number,
	language = 'en',
	key = ''
) =>
	// The language rides in the query string because that is the only place the
	// server reads it from (`language_from_request`). Posting without it recorded
	// every click as English, which would have made the first per-language
	// click-through report read as "nobody but English readers finds anything".
	apiFetch<void>(`/api/library/search-click/?language=${encodeURIComponent(language)}`, {
		method: 'POST',
		// `key` names WHICH result was opened, so readers' choices can shape the
		// ranking (library/search.py apply_choices).
		body: JSON.stringify({ query, type, position, key })
	});

/**
 * More of ONE type, ordered over every match rather than over the page the
 * merged search happened to return. Sorting is the server's job for exactly
 * that reason — see library/search.py `page_by_type`.
 */
export const searchPage = (
	q: string,
	language: string,
	type: SearchType,
	opts: { offset?: number; sort?: SearchSort; scope?: string } = {}
) => {
	const params = new URLSearchParams({ q, language, type });
	if (opts.offset) params.set('offset', String(opts.offset));
	if (opts.sort && opts.sort !== 'relevance') params.set('sort', opts.sort);
	// Same scope the merged list used, or "show more" would page out of the shelf.
	if (opts.scope) params.set('in', opts.scope);
	return apiFetch<SearchPageResponse>(`/api/library/search/?${params}`);
};

export interface PlanSummary {
	slug: string;
	language: string;
	title: string;
	description: string;
	day_count: number;
	/** Total words across all the plan's days (for a reading-time estimate). */
	total_words: number;
	/**
	 * Distinct book covers the plan draws from (first-appearance order).
	 * Books only, and the type says so: a plan's days reference a book chapter
	 * or an article (`PlanDay`), so no sermon can reach this strip, and an
	 * article day adds no tile.
	 */
	covers: BookTile[];
	/** Where the plan starts, for a "begin here" teaser. Null if day 1's
	 * chapter can't be resolved (e.g. an untranslated book in this locale).
	 * An article day 1 has an empty `book_title` and its headline as the chapter. */
	day_one: { book_title: string; chapter_title: string } | null;
}

/**
 * One plan day: a book chapter, or — when `article_slug` is set — an article
 * (then `book_slug` and `book_title` are empty, `chapter_order` is null, and
 * `chapter_title` is the article's headline). Link to it with `planDayPath`.
 */
export interface PlanDay {
	day: number;
	book_slug: string;
	chapter_order: number | null;
	/** How many chapters the day reads, from `chapter_order` on, in its one
	 *  book: 1 but on a several-chapter day (Bible in a Year), whose titles and
	 *  length are the run's. Optional: an older API omits it — read as 1
	 *  (`$lib/planRun`). */
	chapter_count?: number;
	/** Optional: an API predating article days omits it (rolling-deploy skew). */
	article_slug?: string;
	/** A year-long devotional's day: the one dated entry ("MM-DD") it reads out
	 *  of `chapter_order`'s month chapter — on the book's day page, not the
	 *  chapter. "" (or absent, from an older API) on every other day. */
	entry_date?: string;
	book_title: string;
	chapter_title: string;
	/** A Bible chapter's first section heading ("The Sermon on the Mount"): what
	 *  the day is about, where the title is only a number. "" for other books;
	 *  absent from an API behind this build. */
	heading?: string;
	word_count: number;
	/** The book has a published Modern English edition — so a day's link can
	 *  honour "Prefer Modern English". Optional: a plan page prerendered before
	 *  the API served it bakes it absent (and then links the original). */
	has_modern_edition?: boolean;
	/** The verse the day's chapter opens on ("Ruth 1:16"), or "" — the day row's
	 *  chip. Optional: an API predating it serves none (rolling-deploy skew). */
	key_verse?: string;
}

export interface PlanDetail extends PlanSummary {
	days: PlanDay[];
	/** Content locales this plan is published in (sorted) — the only locales an
	 * hreflang alternate should point at. A plan materializes per language only
	 * once its source books are all translated, so this can be a subset. */
	available_languages: string[];
	/** The distinct writers the plan reads through, in first-appearance order —
	 * a link to each author page. Optional so an API predating the field renders
	 * no byline (rolling-deploy skew). `photo_url` is the hero byline's small
	 * portrait — optional too, so an older API draws initials. */
	authors?: { slug: string; name: string; photo_url?: string }[];
	/** A verse for each week (the day whose chapter holds it), quoted in the
	 *  plan's language. Only plans that carry them; absent from an older API. */
	verses?: { day: number; reference: string; text: string }[];
}

/**
 * Where a book of the Bible leads in the rest of the library (the /bible hub's
 * per-book links): how many sermons preach from it, the sermons shelf's
 * `?book=` name for it, and its `/scripture/<slug>/` page (the classics'
 * passages on it) where one exists. Only books with either are listed.
 */
export interface BibleBookLinks {
	/** Canonical position: 1 Genesis … 66 Revelation (`series_position`). */
	position: number;
	sermons: number;
	sermon_book: string;
	scripture: string | null;
	/** The book's short house overview (its /scripture/ page's opening), "" if none. */
	intro: string;
}

export const getBibleLinks = (language = 'en', f?: Fetch) =>
	apiFetch<{ books: BibleBookLinks[] }>(
		`/api/library/bible/links/?language=${language}`,
		{},
		f
	).then((r) => r.books);

export const listPlans = (language = 'en', f?: Fetch) =>
	apiFetch<PlanSummary[]>(`/api/library/plans/?language=${language}`, {}, f);

// English fallback on 404, same reasoning as getSermon: a plan detail view
// filters by (slug, language), so an untranslated plan opened under a locale
// prefix should degrade to English rather than 404.
export const getPlan = (slug: string, language = 'en', f?: Fetch) =>
	localized<PlanDetail>((l) => `/api/library/plans/${slug}/?language=${l}`, language, f);

/**
 * A book in one of the small fanned strips — a plan's, or a topic's.
 *
 * `kind` is what makes `TopicCover` a discriminated union rather than a bag of
 * maybe-fields. Both strips emit it, from the one builder
 * (`serializers._book_cover`), so it is required here: a type that hedged would
 * only be describing a payload neither endpoint sends. Wire data is unchecked
 * either way — a tile arriving without `kind` still falls to the book branch,
 * because `isSermonTile` asks for `'sermon'` rather than assuming.
 */
export interface BookTile extends Partial<
	Omit<CoverFace, 'slug' | 'title' | 'cover_url' | 'cover_color'>
> {
	kind: 'book';
	slug: string;
	cover_url: string;
	cover_color: string;
	title: string;
}

/**
 * A tile as the cover it can draw, or null from an API running behind this
 * build (no `author`/`language` yet) — the caller then shows the bare ground,
 * as every tile did before.
 */
export const tileFace = (t: BookTile): CoverFace | null =>
	t.author && t.language ? (t as CoverFace) : null;

/** A book as a strip tile, for the fans built in the browser from books the
 *  page already has — the same shape the API's `_book_cover` sends. */
/** Any book trimmed to what a cover draws. */
export const toCoverFace = (b: CoverFace): CoverFace => ({
	...pick(b, COVER_FACE_KEYS),
	author: pick(b.author, COVER_AUTHOR_KEYS)
});

export const toBookTile = (b: CoverFace): BookTile => ({ kind: 'book', ...toCoverFace(b) });

/**
 * A sermon in a topic's strip. It carries no cover fields because it is not
 * drawn as one: `ShelfCard` renders the round passage monogram a sermon wears
 * everywhere else, tinted from the slug through the frontend art catalogue.
 */
export interface SermonTile {
	kind: 'sermon';
	slug: string;
	title: string;
	/** Absent from payloads that predate the monogram — the tile then wears the title's initial. */
	scripture_ref?: string;
}

/** A tile in a strip. Topics hold both kinds; plans hold only `BookTile`. */
export type TopicCover = BookTile | SermonTile;

/**
 * Narrows a tile to a sermon.
 *
 * A type predicate rather than a boolean, so the sermon branch gets a `slug`
 * TypeScript knows is there. Without it the call site needs a `?? ''` fallback,
 * which would quietly draw a hash-picked emblem instead of failing.
 */
export const isSermonTile = (cover: TopicCover): cover is SermonTile => cover.kind === 'sermon';

export interface TopicSummary {
	slug: string;
	title: string;
	description: string;
	book_count: number;
	sermon_count: number;
	covers: TopicCover[];
	/**
	 * The shelf's epigraph passage in this language, worn by the card badge as a
	 * monogram; "" when untranslated. Optional: an API predating it on the list
	 * (rolling deploy) leaves it undefined and the card keeps its emblem.
	 */
	scripture_ref?: string;
	/**
	 * Whether the shelf holds enough in this language to be indexed (the API's
	 * TOPIC_INDEX_MIN_WORKS). False → the page is noindex and the sitemap skips
	 * it. Optional: an API predating it leaves it undefined, read as indexable.
	 */
	indexable?: boolean;
}

/** What a topic chip draws — see `AuthorTileData`. */
export const TOPIC_COUNT_KEYS = ['slug', 'title', 'book_count', 'sermon_count'] as const;
export type TopicCount = Pick<TopicSummary, (typeof TOPIC_COUNT_KEYS)[number]>;

/** An author behind a shelf's works — exactly the shape `PersonCard` renders. */
export interface TopicAuthor {
	slug: string;
	name: string;
	photo_url: string;
	birth_year: number | null;
	death_year: number | null;
}

export interface TopicDetail extends TopicSummary {
	scripture_ref: string;
	scripture_text: string;
	/**
	 * SEO override for the page <title>. The full tag text (already ends in
	 * "— Ochorus"); "" when the shelf has no override, so the reader falls back
	 * to `${title} — Ochorus`. English-owned; "" in a locale until localized.
	 * Optional so an API without the field yet (rolling deploy) reads undefined.
	 */
	seo_title?: string;
	/** SEO override for <meta description>; "" (or absent) → falls back to `description`. */
	meta_description?: string;
	/**
	 * Editorial Questions & Answers about the shelf — hand-authored, grounded in
	 * the topic, per-language via qa_for (English first). The page shows a
	 * "Questions and Answers" section and emits FAQPage JSON-LD; empty/absent =
	 * nothing shown (topics have no derived fallback).
	 */
	qa?: { question: string; answer: string }[];
	/** Locales this shelf exists in — it 404s elsewhere, so hreflang uses this. */
	available_languages: string[];
	books: BookSummary[];
	sermons: SermonSummary[];
	/** Articles about this topic — the bidirectional funnel back to the essays. */
	articles: ArticleSummary[];
	/** Distinct authors behind the shelf's works, curated order. Optional so a
	 *  rolling-deploy skew (an API without the field yet) renders no section. */
	authors?: TopicAuthor[];
	/** Sibling shelves that share books, most-shared first — the lateral "see also". */
	related_topics?: TopicChip[];
	/**
	 * "In the Bible": the Bible chapters this shelf's own classics return to
	 * most, derived from their citations (`scripture_graph.topic_bible_chapters`),
	 * each a chapter of the library's Bible (`/books/<slug>/<order>`). English
	 * only — `[]` elsewhere. Optional for a rolling-deploy skew.
	 */
	bible_chapters?: TopicBibleChapter[];
}

/** One chapter of a topic's "In the Bible" row. */
export interface TopicBibleChapter {
	/** The reader chapter's own title: "Matthew 6", "Psalm 23". */
	reference: string;
	/** The Bible book's library slug and reader order (Bible chapter + 1). */
	slug: string;
	order: number;
	/** That chapter's one-line summary; "" when it has none. */
	summary: string;
	/** Distinct citing chapters and sermons on the shelf. */
	count: number;
}

/**
 * A biography hub: a browse page of writers grouped by tradition ("Puritan
 * writers") or by place ("Christian writers from Wales"). A region's members
 * include those of the places under it. The API lists only the hubs that
 * exist in the requested language — prose there and enough listed writers —
 * and `members` only the writers that language's Biographies page lists.
 */
export interface Hub {
	kind: HubKind;
	slug: string;
	/** For a place: the region it sits in, when it has one. */
	region: string | null;
	/** The page title ("Christian writers from Wales"). */
	name: string;
	/** Its short form, for chips and link rows ("Wales"). */
	label: string;
	intro: string;
	qa: { q: string; a: string }[];
	members: string[];
	/** Every language the hub exists in — its hreflang set. */
	available_languages: string[];
}

export type HubKind = 'tradition' | 'region' | 'place';

export type HubChip = Pick<Hub, 'kind' | 'slug' | 'label'>;

export const listHubs = (language = 'en', f?: Fetch) =>
	apiFetch<Hub[]>(`/api/library/hubs/?language=${language}`, {}, f);

export const listTopics = (language = 'en', f?: Fetch) =>
	apiFetch<TopicSummary[]>(`/api/library/topics/?language=${language}`, {}, f);

export const getTopic = (slug: string, language = 'en', f?: Fetch) =>
	apiFetch<TopicDetail>(`/api/library/topics/${slug}/?language=${language}`, {}, f);

/** Who a series is written for — `Series.Audience` in the API; "" when untagged. */
export type SeriesAudience = 'young_readers' | 'teens' | 'adults';

/** The audience and age range a series row carries (the API's list and page). */
export interface SeriesFor {
	/** Optional: an API behind this build omits it, and the index is ungrouped. */
	audience?: SeriesAudience | '';
	/** The age range, when the series has one; null draws no age line. */
	min_age?: number | null;
	max_age?: number | null;
}

/** A series with a page in the requested language — the /series index, the
 *  Books page's Book Series shelf, the prerender entries and the sitemap. */
export interface SeriesSummary extends SeriesFor {
	slug: string;
	title: string;
	/** In the requested language; "" where the series has no description there. */
	description: string;
	book_count: number;
	/** Its first few books in reading order — the card's fan. */
	covers: BookTile[];
	/** Every book's slug in reading order — the reader's progress on the card.
	 *  Optional: an API behind this build omits it, and no progress is drawn. */
	books?: string[];
	/** Every book's title, in the same order as `books` — the card's book list.
	 *  Optional: an API behind this build omits it, and no list is drawn. */
	titles?: string[];
	/** Read in order (volume numbers) or a collection; optional from an API
	 *  behind this build, which then draws no order line. */
	ordered?: boolean;
	/** Average words per chapter — the card's "~N min/day"; null with no
	 *  chapter text yet. */
	chapter_words?: number | null;
	/** Languages the series has a page in; the index's hreflang is their union. */
	languages: string[];
	/** The series page's promise line and art, for the card ("" / null = none). */
	tagline?: string;
	hero?: { image: string; tone: 'dark' | 'light' } | null;
}

/** A volume on its series page: the shelf card plus the blurb its row pitches
 *  it with. Optional: an API behind this build omits it, and the row draws
 *  only the hook. */
export interface SeriesBook extends BookSummary {
	description?: string;
	/** Free downloads: a PDF URL and the API path of the EPUB ("" = none). */
	pdf_url?: string;
	epub_url?: string;
	/** Chapter titles in order — the chapter a returning reader is on. */
	toc?: string[];
}

/** A volume's place on a series' map, in percent of the image. */
export interface SeriesMapMarker {
	position: number;
	x: number;
	y: number;
}

/** One series page: see `SeriesDetailView` in the API. Everything after
 *  `available_languages` is the selling head (2026-11) and is optional: an API
 *  behind this build omits it, and the page draws the plain head. */
export interface SeriesDetail extends SeriesFor {
	slug: string;
	/** Name and description in the requested language (no English fallback). */
	title: string;
	description: string;
	/** False for a collection (no volume numbers, no reading order). */
	ordered: boolean;
	/** Ordered and short enough (≤ 12) to pitch one row per volume, with its
	 *  blurb; otherwise the page keeps the cover grid. */
	pitched?: boolean;
	/** Its published books in this language, in volume order. */
	books: SeriesBook[];
	/** Languages the series has a page in — for hreflang. */
	available_languages: string[];
	/** One line that promises what the series is; "" where it has none here. */
	tagline?: string;
	/** The verse the series is built on, in this language; null without one. */
	verse?: { text: string; ref: string } | null;
	/** Wordless art behind the head and which way its type reads. */
	hero?: { image: string; tone: 'dark' | 'light' } | null;
	/** Volumes planned in all, when more are to come; null when not stated. */
	planned_count?: number | null;
	/** A map of the series' world with each volume's place on it. */
	map?: { image: string; markers: SeriesMapMarker[] } | null;
	/** Volume one's first paragraph of prose and the chapter it opens. */
	opening?: { text: string; chapter: string; order: number } | null;
	/** The real people the volumes tell, one face per story chapter. */
	people?: HubPerson[];
	/** The pictures inside the books, one per chapter (Lamplighters). */
	plates?: SeriesPlate[];
	/** Book 1's own questions and answers, lifted to the series. */
	qa?: { question: string; answer: string }[];
	/** A daily devotional's shape: days per volume, and Book 1's Day 1 in its
	 *  parts (null where that day did not split). Null for other series. */
	daily?: { days: number; sample: SampleDay | null } | null;
}

/** One plate on a series page: the picture, and the chapter it opens. */
export interface SeriesPlate {
	src: string;
	alt: string;
	book: string;
	order: number;
	chapter: string;
}

/** One day of a daily series, as its parts — each in the book's own words,
 *  prompt labels included ("Think about it", "Piénsalo"). */
export interface SampleDay {
	title: string;
	order: number;
	words: number;
	verse: { text: string; ref: string };
	teaching: string;
	prompts: { label: string; text: string }[];
	prayer: string;
}

export const listSeries = (language = 'en', f?: Fetch) =>
	apiFetch<SeriesSummary[]>(`/api/library/series/?language=${language}`, {}, f);

/** No English fallback, like `getTopic`: a series with no page here 404s. */
export const getSeries = (slug: string, language = 'en', f?: Fetch) =>
	apiFetch<SeriesDetail>(`/api/library/series/${slug}/?language=${language}`, {}, f);

/** The two audiences with a hub of their own — /young-readers/ and /teens/. */
export type HubAudience = Exclude<SeriesAudience, 'adults'>;

/**
 * Everything written for one young audience in a language (`AudienceShelfView`).
 * Each book appears once: in its series, else as a retold edition, else under
 * `more` (the rest of the audience's curated topic). `plans` read nothing but
 * those books. No English fallback — a language with none gets empty lists.
 */
/** One face in a hub's people strip: a life its series' anthologies tell in
 *  one chapter (`_audience_people`). `name` and `hook` are that chapter's own
 *  title in the page's language, split at its colon. */
export interface HubPerson {
	/** The person's bio — the portrait's crop. */
	slug: string;
	name: string;
	hook: string;
	photo_url: string;
	/** Where the story is: `/books/<book>/<chapter>`. */
	book: string;
	chapter: number;
	/** The chapter's words — its reading time; null with no text yet. */
	words: number | null;
}

/** One step of a work's edition ladder — children, teens, the full text —
 *  as a cover tile (`_edition_ladders`). */
export type EditionRung = BookTile & { rung: 'children' | 'teens' | 'full' };

/**
 * A "30 Days with God" series framed as a challenge (`AUDIENCE_CHALLENGES`):
 * Anchored for teens, Rooted for young readers. Each volume is an
 * introduction (chapter 1), then one chapter a day (chapter n + 1 is day n) —
 * the convention `tests_audience_shelf` holds the fixture to — so a reader's
 * furthest chapter is the day they've reached, with no new data.
 */
export interface HubChallenge {
	series: string;
	days: number;
}

/** The reading age a hub card carries (backend `book_ages`); absent from an
 *  API behind this build, and null for a book with none. */
export interface AgeRange {
	min_age?: number | null;
	max_age?: number | null;
}

export interface AudienceShelf {
	series: SeriesSummary[];
	/** The series' anthologies as faces, each opening its chapter. Optional: an
	 *  API behind this build omits it, and the page draws no strip. */
	people?: HubPerson[];
	/** A few short quotations by those people, one each — English only, like
	 *  every quote. Optional for the same reason as `people`. */
	quotes?: SavedQuote[];
	/** The "(For Children)" / "(For Teens)" retellings no series above holds,
	 *  each with its reading age (`min_age` / `max_age`, as on a series). */
	editions: (BookSummary & AgeRange)[];
	/** The rest of the audience's topic shelf, in its curator's order. */
	more: (BookSummary & AgeRange)[];
	plans: PlanSummary[];
	/** That topic, when it has a title in this language — the "whole shelf" link. */
	topic: { slug: string; title: string } | null;
	/** The "Start here" book's slug (one of `editions` / `more`), or null. */
	start: string | null;
	/** The story the hub sells hardest (`AUDIENCE_SPOTLIGHTS`), or null.
	 *  Optional: an API behind this build omits it. */
	spotlight?: BookSummary | null;
	/** The hub's challenge, when its series is here. Optional, as above. */
	challenge?: HubChallenge | null;
	/** Each retold edition's (and the spotlight's) family here, youngest first,
	 *  itself included — keyed by that edition's slug. Optional, as above. */
	ladders?: Record<string, EditionRung[]>;
	/** Slugs among all the above with a free PDF / EPUB download. */
	printable: string[];
	/** Every language the hub has something in — its hreflang and sitemap. */
	languages: string[];
	/** The audience topic's articles here, in its curator's order — the teens'
	 *  Big Questions. Optional: an API behind this build omits it. */
	articles?: ArticleSummary[];
	/** The hub's books with a printable leader's guide in this language, in
	 *  shelf order. Optional: an API behind this build omits it. */
	leader_guides?: BookSummary[];
}

/** A reading age — a series' own fields, which a book's reuse, so
 *  `seriesAges` words both. `max_age` null = "and up". */
export interface Ages {
	min_age: number;
	max_age: number | null;
}

export const getAudienceShelf = (audience: HubAudience, language = 'en', f?: Fetch) =>
	apiFetch<AudienceShelf>(`/api/library/audiences/${audience}/?language=${language}`, {}, f);

/** One week of a leader's guide: the guide file's own summary, memory verse
 *  and activity, joined to its chapter's title, answered questions, opening
 *  verse and closing prayer (`BookGuideView`). `verse` / `prayer` are "" when
 *  the chapter has none. All plain text. */
export interface GuideWeek {
	chapter: number;
	title: string;
	summary: string;
	memory_verse: { text: string; reference: string };
	activity: { title: string; materials: string; steps: string[] };
	questions: { question: string; answer: string }[];
	verse: string;
	prayer: string;
}

/** A young-reader edition's printable leader's guide. */
export interface BookGuide {
	book: BookSummary;
	/** Every language this work has a guide in — the page's hreflang. */
	available_languages: string[];
	intro: string[];
	weeks: GuideWeek[];
}

/** A leader's guide in exactly `language` — no English fallback: a language
 *  with no guide is a 404, as the API answers. */
export const getBookGuide = (slug: string, language = 'en', f?: Fetch) =>
	apiFetch<BookGuide>(
		`/api/library/books/${slug}/guide/?language=${encodeURIComponent(language)}`,
		{},
		f
	);

/** One dated entry of a year-long devotional, as the Today shelf lists it.
 *  Dates are `MM-DD`; `date` is the entry shown, `requested` the date asked
 *  for — they differ when the book has no entry that day (29 February in a
 *  365-day book), and the entry is then the nearest one before it. */
export interface DailyEntry {
	book: BookSummary;
	date: string;
	requested: string;
	/** The book's own date line, in its language ("1 de enero", "Jan. 1"). */
	label: string;
	/** The entry's title, where the book gives one ("" otherwise). */
	heading: string;
	/** The opening line — usually the day's verse. */
	excerpt: string;
	/** Outside English, where the language has an Open Word Bible: the OWB's
	 *  words for the verse the excerpt opens on (null when it has none). The
	 *  excerpt itself quotes the language's older Bible. Absent in English and
	 *  in a language with no OWB. */
	verse?: string | null;
	/** Where the entry sits in the book: its month chapter and the reader's
	 *  `?p=` index of its date line. */
	chapter: number;
	paragraph: number;
}

/** A whole day of one devotional, for the day page. */
export interface DailyReading extends DailyEntry {
	/** Server-sanitized entry body (date line excluded). */
	html: string;
	prev: string;
	next: string;
}

/** `date` in exactly `language`: 404 for a book not read by the calendar, or
 *  an edition this language doesn't publish. */
export const getDailyReading = (slug: string, date: string, language = 'en', f?: Fetch) =>
	apiFetch<DailyReading>(
		`/api/library/books/${slug}/daily/${date}/?language=${encodeURIComponent(language)}`,
		{},
		f
	);

/** Every dated devotional this language publishes, at `date`. */
export const getDailyShelf = (date: string, language = 'en', f?: Fetch) =>
	apiFetch<{ readings: DailyEntry[] }>(
		`/api/library/daily/${date}/?language=${encodeURIComponent(language)}`,
		{},
		f
	);

/** A chapter the time picker suggests (`/api/library/fit/`): its book as a
 *  cover face, and whether it carries on a book the reader is in. */
export interface FitChapter {
	book: CoverFace;
	order: number;
	title: string;
	word_count: number;
	continuing: boolean;
}

/** "How long do you have?" — a sermon and a chapter that fit a word window. */
export interface TimeFit {
	sermon: SermonSummary | null;
	chapter: FitChapter | null;
}

/** Something to read in the time there is: the window in words (the caller
 *  converts minutes at the reader's pace), the reader's local day as `seed`,
 *  and their in-progress books as `slug:order` pairs (`$lib/timeFit`). */
export const getTimeFit = (
	q: { language: string; minWords: number; maxWords: number; seed: number; reading: string },
	f?: Fetch
) =>
	apiFetch<TimeFit>(
		`/api/library/fit/?${new URLSearchParams({
			language: q.language,
			min_words: String(q.minWords),
			max_words: String(q.maxWords),
			seed: String(q.seed),
			...(q.reading ? { reading: q.reading } : {})
		})}`,
		{},
		f
	);

/** The books the hubs list with a leader's guide, each once, in hub order (a
 *  Map keeps a key's first position). */
export const guideBooks = (shelves: Pick<AudienceShelf, 'leader_guides'>[]): BookSummary[] => [
	...new Map(shelves.flatMap((s) => s.leader_guides ?? []).map((b) => [b.slug, b])).values()
];

/** The slugs the hubs list with a leader's guide — the guide route's prerender
 *  entries. */
export const guideSlugs = (shelves: Pick<AudienceShelf, 'leader_guides'>[]): string[] =>
	guideBooks(shelves).map((b) => b.slug);

/** A `BookCard` link that opens a book's printable leader's guide instead of
 *  the book. `t` is the caller's i18n lookup. */
export const guideCardLink = (
	book: Pick<BookSummary, 'slug' | 'title'> & { author: { name: string } },
	t: (key: string) => string
) => ({
	href: `/books/${book.slug}/guide`,
	cta: t('guide.open'),
	label: t('guide.label'),
	ariaLabel: `${t('guide.title').replace('%t%', book.title)} — ${book.author.name}`
});

/** Each hub's `languages` without building either shelf (`AudienceLanguagesView`). */
export const listAudienceLanguages = (f?: Fetch) =>
	apiFetch<Record<HubAudience, string[]>>('/api/library/audiences/', {}, f);

// --- The scripture graph ------------------------------------------------------
// Which passages in the library treat a given verse — the reverse of the
// reader's cross-reference popover, and the one thing here that has no locale
// parameter. Citations are extracted by validating against pythonbible's
// ENGLISH book names, so a Spanish or Swahili edition indexes essentially
// nothing ("Juan 3:16" parses as no reference at all). These pages therefore
// exist in English only, and are advertised that way.

/** One scripture page the build should render — the API decides which qualify. */
export interface ScripturePageEntry {
	book: string;
	book_title: string;
	book_order: number;
	chapter: number;
	/** null for a whole-Bible-chapter page. */
	verse: number | null;
	citing_count: number;
	/** Newest edit among the books the page quotes — the sitemap's <lastmod>.
	 *  Optional: an API behind this build omits it. */
	updated_at?: string | null;
}

/** A library passage that cites the reference this page is about. */
export interface CitingPassage {
	book_slug: string;
	book_title: string;
	author_name: string;
	author_slug: string;
	chapter_order: number;
	chapter_title: string;
	/** The reference AS PRINTED in that book ("Rom. viii. 28"), not normalised. */
	ref: string;
	/** Excerpt centred on the citation, matches wrapped in the search markers. */
	excerpt: string;
}

export interface ScripturePage {
	reference: string;
	book: { slug: string; title: string; order: number };
	chapter: number;
	verse: number | null;
	version: string;
	/** Total citing chapters — NOT the length of `passages`, which is capped. */
	citing_count: number;
	passages: CitingPassage[];
	passages_shown: number;
	/** Verse pages only: the Bible text of the verse (Open Word Bible). */
	text?: string;
	/**
	 * Chapter pages only: the verses the library actually treats, most-cited
	 * first. `has_page` says whether that verse cleared the (higher) verse floor
	 * and so has a page to link to — the floor lives on the server, so only the
	 * server can answer it.
	 */
	verses?: { number: number; text: string; citing_count: number; has_page: boolean }[];
	/** Chapter pages only: the adjacent chapter pages in Bible order, if any. */
	prev?: ScriptureNeighbour | null;
	next?: ScriptureNeighbour | null;
}

export interface ScriptureNeighbour {
	book: string;
	book_title: string;
	chapter: number;
}

export const listScripturePages = (f?: Fetch) =>
	apiFetch<ScripturePageEntry[]>('/api/library/scripture/pages/', {}, f);

/** What the /scripture/ hub draws: every chapter page, each book's most-cited
 *  verse pages (`scriptureIndex.TOP_VERSES_PER_BOOK`), and how many verse pages
 *  there are. The full list rode inside the prerendered hub as 866 KB of
 *  inlined JSON; this is the part the page shows. */
export interface ScriptureHubList {
	pages: ScripturePageEntry[];
	verse_count: number;
}

export const listScriptureHub = (f?: Fetch) =>
	apiFetch<ScriptureHubList>('/api/library/scripture/pages/?hub=1', {}, f);

/** One Bible book across the library — the /scripture/<book>/ page. */
export interface ScriptureBookPage {
	book: { slug: string; title: string; order: number };
	/** A short house overview of the book; "" when none (or an older API). */
	intro?: string;
	version: string;
	/** Distinct library passages (chapters) citing any part of the book; null
	 *  when the page was built from the page list (see bookFromPageList). */
	citing_count: number | null;
	/** Distinct library works those passages come from (null: as above). */
	books_count: number | null;
	/** The book's chapter pages, in order, each with its own citing count. */
	chapters: { chapter: number; citing_count: number }[];
	/** Its most-quoted verse pages, with their Bible text. */
	verses: { chapter: number; verse: number; citing_count: number; text: string }[];
	/** One excerpt from each of the top books, at its narrowest citation of
	 *  this book; absent from an API predating it. */
	passages?: CitingPassage[];
	/** The library books that return to it most. */
	top_books: {
		slug: string;
		title: string;
		author_name: string;
		author_slug: string;
		citing_count: number;
	}[];
	/** Adjacent books that have a page, in canonical order. */
	prev: { book: string; book_title: string } | null;
	next: { book: string; book_title: string } | null;
}

/** The Scripture section's share card (`npm run og:pages`), as `<Seo>` props:
 *  the hub and chapter pages forward as Scripture rather than the generic house
 *  card. Book and verse pages draw their own (verseCard). */
export const SCRIPTURE_OG = {
	ogImage: absUrl('/og/scripture.png'),
	ogImageWidth: LANDSCAPE_WIDTH,
	ogImageHeight: LANDSCAPE_HEIGHT,
	ogImageAlt: 'Scripture in the classics — every Bible reference, and who preached it'
};

/** The /scripture/<book>/ page: one Bible book across the library. */
export const scriptureBookHref = (book: string): string => `/scripture/${book}/`;

export const getScriptureBook = (book: string, f?: Fetch) =>
	apiFetch<ScriptureBookPage>(`/api/library/scripture/${book}/`, {}, f);

export const getScripturePage = (book: string, chapter: number, verse?: number, f?: Fetch) =>
	apiFetch<ScripturePage>(
		`/api/library/scripture/${book}/${chapter}/` + (verse ? `${verse}/` : ''),
		{},
		f
	);

/**
 * The reader-facing scripture page URL — `/scripture/<book>/<chapter>/` with a
 * trailing `<verse>/` for a verse page. One place for the shape the search hit
 * and the command palette both link to; `null`/`0` verse means the whole chapter.
 */
export const scripturePageHref = (book: string, chapter: number, verse: number | null): string =>
	`/scripture/${book}/${chapter}/` + (verse ? `${verse}/` : '');

// --- Quotes -------------------------------------------------------------------
// Sourced quotations, by author. English-only for the same reason the scripture
// graph is: they are lifted from the English works, and the citation names an
// English chapter. Every card carries its source — that is the product, and the
// one thing the unattributed aggregators cannot copy.

export interface QuoteSource {
	kind: 'chapter' | 'sermon';
	slug: string;
	/** Chapter title, or the sermon's own title. */
	title: string;
	/** The work: the book's title, or the sermon's. */
	work: string;
	/** Chapter order; null for a sermon. */
	order: number | null;
	/** The book's own hue, for the group heading. "" for a sermon. */
	cover_color: string;
}

export interface Quote {
	slug: string;
	text: string;
	/** Index among the body's top-level children — the reader's `?p=` unit. */
	paragraph: number;
	source: QuoteSource;
}

/** A theme the author has enough quotes on to earn a page — a chip on the author page. */
export interface QuoteTopicChip {
	slug: string;
	title: string;
	count: number;
}

export interface QuotePage {
	author: { slug: string; name: string; photo_url: string; birth_year: number | null };
	/** The themes this author has a deep-enough page on ("on Prayer" chips). */
	topics: QuoteTopicChip[];
	/**
	 * In READING ORDER — books before sermons, then each work from its first
	 * chapter to its last. Consecutive quotations therefore share a work, which
	 * is what lets the page group them (and, per STYLE_GUIDE §5, what earns the
	 * group its hue). Do not re-sort without regrouping.
	 */
	quotes: Quote[];
}

/** One work's run of quotations — the unit the page renders and tints. */
export interface QuoteGroup {
	work: string;
	kind: 'chapter' | 'sermon';
	/** Book slug for a chapter group; "" for the sermons group. */
	slug: string;
	hue: string;
	/** Anchor id for the jump row. */
	id: string;
	quotes: Quote[];
}

/**
 * Split quotations in reading order into one group per work, with the sermons
 * gathered into a single trailing group.
 *
 * Six sermons carrying nine quotations between them would otherwise be six
 * groups of one or two, which reads as debris rather than structure.
 */
export function groupQuotes(page: QuotePage, eraHue: string): QuoteGroup[] {
	const groups: QuoteGroup[] = [];
	for (const q of page.quotes) {
		const sermon = q.source.kind === 'sermon';
		const work = sermon ? 'Sermons' : q.source.work;
		const last = groups[groups.length - 1];
		if (last && last.work === work) {
			last.quotes.push(q);
			continue;
		}
		groups.push({
			work,
			kind: q.source.kind,
			slug: sermon ? '' : q.source.slug,
			// A sermon has no cover of its own, so its group takes the writer's
			// era hue — the same one their row wears on the sermons index.
			hue: sermon ? eraHue : q.source.cover_color || eraHue,
			id: sermon ? 'sermons' : `w-${q.source.slug}`,
			quotes: [q]
		});
	}
	return groups;
}

/** Authors with at least one REVIEWED quotation — the pages that may be built. */
/** One row of the /quotes index: an author with a reviewed quote page. */
export interface QuoteAuthorSummary {
	slug: string;
	name: string;
	birth_year: number | null;
	/** Blank for authors with no free image; the card falls back to initials. */
	photo_url: string;
	count: number;
	/** The author's shortest reviewed quote — the card's teaser line. "" if none. */
	teaser: string;
	/** The teaser's work and chapter order (null for a sermon). Optional: an API
	 *  behind this build omits it. */
	teaser_source?: { work: string; order: number | null } | null;
	/** Distinct works (books + sermons) the author is quoted from. */
	work_count: number;
	/** When the newest reviewed quotation was added — the sitemap's <lastmod>.
	 *  Optional: an API behind this build omits it. */
	updated_at?: string | null;
}

export const listQuoteAuthors = (f?: Fetch) =>
	apiFetch<QuoteAuthorSummary[]>('/api/library/quotes/', {}, f);

export const getQuotePage = (author: string, f?: Fetch) =>
	apiFetch<QuotePage>(`/api/library/quotes/${author}/`, {}, f);

/** A saved quote as the favorites shelf shows it: the quote plus the author it
 *  belongs to, since that shelf mixes authors and each card must name its own. */
export interface SavedQuote extends Quote {
	author: { slug: string; name: string };
}

/** The /quotes index's featured pool — short reviewed quotes, writers interleaved. */
export const listFeaturedQuotes = (f?: Fetch) =>
	apiFetch<SavedQuote[]>('/api/library/quotes/featured/', {}, f);

/** The featured pool's sermon quotations only — the lines the Sermons shelf
 *  hangs between its rows. Filtered here as well, so an API from before
 *  `?kind=sermon` still yields only sermons. */
export const listSermonQuotes = async (f?: Fetch) =>
	(await apiFetch<SavedQuote[]>('/api/library/quotes/featured/?kind=sermon', {}, f)).filter(
		(q) => q.source.kind === 'sermon'
	);

// --- Glossary examples -----------------------------------------------------------

/** A real sentence from the English library that uses a glossary word, split
 *  around the word so the page can mark it; `href` opens its paragraph. */
export interface WordPassage {
	before: string;
	match: string;
	after: string;
	kind: 'chapter' | 'sermon';
	/** The book's title, or the sermon's. */
	work: string;
	/** The chapter's title; "" for a sermon. */
	title: string;
	/** `photo_url` optional: an API behind this build sends name and slug only. */
	author: { slug: string; name: string; photo_url?: string };
	href: string;
}

/** A Bible verse that uses a glossary word, split like a passage; `href`
 *  opens its chapter in the library's Bible ("" when it isn't printed).
 *  `bible` names the translation quoted: the Open Word Bible, or the ASV for
 *  an old word OWB doesn't use (optional from an API behind this build). */
export interface WordVerse {
	ref: string;
	before: string;
	match: string;
	after: string;
	href: string;
	bible?: string;
}

/** Up to three passages using `word` (backend `library.word_passages`), and
 *  up to three OWB verses (`bible`; optional from an API behind this build).
 *  Only sentences containing the word itself — an empty list is a real answer. */
export const getWordPassages = (word: string, f?: Fetch) =>
	apiFetch<{ word: string; passages: WordPassage[]; bible?: WordVerse[] }>(
		`/api/library/words/${word}/passages/`,
		{},
		f
	);

/** A writer offered as an answer in "Whose words?" — always with a portrait. */
export interface QuoteGameChoice {
	slug: string;
	name: string;
	photo_url: string;
	birth_year: number | null;
	death_year: number | null;
}

/** One day of "Whose words?" (/quotes/game/): the same for every reader on a
 *  date. `answer` is one of `choices`' slugs; the quote is that writer's. */
export interface QuoteGame {
	/** Puzzle No. — 1 on the game's first day. */
	number: number;
	/** The date asked for, `YYYY-MM-DD`. */
	date: string;
	quote: Quote;
	answer: string;
	choices: QuoteGameChoice[];
}

/** The puzzle for `date` — the reader's LOCAL `YYYY-MM-DD` ($lib/streak
 *  `localToday`), so the game turns over at their midnight, not the server's. */
export const getQuoteGame = (date: string, f?: Fetch) =>
	apiFetch<QuoteGame>(`/api/library/quotes/game/${date}/`, {}, f);

/** A quotation's whole source paragraph, as plain text — "read it in context". */
export interface QuoteContext {
	slug: string;
	paragraph_text: string;
}

export const getQuoteContext = (slug: string, f?: Fetch) =>
	apiFetch<QuoteContext>(`/api/library/quotes/context/${slug}/`, {}, f);

/**
 * Resolve stored quote slugs to their cards — the reader's saved-quotes shelf.
 *
 * A quote is favorited by its own slug, but there is no per-quote page and the
 * shelf can hold quotes from any author, so we POST the stored slugs and get
 * back exactly those cards in the same order. Unknown or now-unreviewed slugs
 * are dropped by the server, so a saved quote that was pulled simply falls off
 * the shelf. Called only when there are quote favorites to resolve.
 */
export const resolveQuotes = (slugs: string[]) =>
	slugs.length
		? apiFetch<SavedQuote[]>('/api/library/quotes/resolve/', {
				method: 'POST',
				body: JSON.stringify({ slugs })
			})
		: Promise.resolve([] as SavedQuote[]);

/**
 * Where a quote's card sends the reader: the exact paragraph it came from.
 *
 * TRAILING SLASH BEFORE THE QUERY. Chapter and sermon pages prerender as
 * directory indexes, so the static host serves them at the slashed URL and
 * 301s the bare one to it. Sixty cards linking the bare form is sixty
 * redirects a reader pays for and a crawler follows, which is what
 * `href.test.ts` scans the built output for.
 */
export const quoteHref = (q: Quote): string =>
	q.source.kind === 'sermon'
		? `/sermons/${q.source.slug}/?p=${q.paragraph}`
		: `${bookChapterPath(q.source.slug, q.source.order ?? 1, false)}/?p=${q.paragraph}`;

/** A quote search hit's link: the same paragraph its card links to. */
export const quoteHitHref = (h: QuoteHit): string =>
	quoteHref({
		slug: h.quote_slug,
		text: h.text,
		paragraph: h.paragraph,
		source: { ...h.source, cover_color: '' }
	});

/**
 * The landing page of the WORK a quote sits in (not the paragraph) — its title
 * links here, and its JSON-LD names it as the source's `isPartOf.url`. Shares
 * quoteHref's books-vs-sermons root split so the two never drift apart.
 */
export const workHref = (q: Quote): string =>
	q.source.kind === 'sermon' ? `/sermons/${q.source.slug}/` : `/books/${q.source.slug}/`;

// --- Quote themes -------------------------------------------------------------
// "Quotes on Prayer" (every author) and "Andrew Murray Quotes on Prayer" (one).
// A SEPARATE vocabulary from the work-topic shelves under /topics: this files
// the memorable LINES on a theme, not the books about it. English-only, like the
// quotes themselves. Pages are built only above a quote-count threshold (the
// server applies it), so a thin theme simply has no page until it is tagged
// deeper — the doorway shape a quote page must never take (see quote_seed.py).

/** The standalone label ("The Holy Spirit") lowered for the running "Quotes on …" form. */
export const onPhrase = (title: string): string =>
	title.replace(/^(The|A|An) /, (m) => m.toLowerCase());

/**
 * A full citation for a quote where the work is NOT already the heading — the
 * theme pages mix works under one author, so the card must name the work.
 */
export const citeLine = (q: Quote): string =>
	q.source.kind === 'sermon'
		? `${q.source.work} ¶${q.paragraph}`
		: `${q.source.work}, ch. ${q.source.order} ¶${q.paragraph}`;

/**
 * The shorter citation for pages that GROUP by work, so the work is already the
 * heading and the card need only name the chapter/paragraph. Used by the author
 * page and the author-theme page.
 */
export const citeChapter = (q: Quote): string =>
	q.source.kind === 'sermon'
		? `${q.source.work} ¶${q.paragraph}`
		: `Chapter ${q.source.order} ¶${q.paragraph}`;

export const quoteTopicHref = (slug: string): string => `/quotes/topics/${slug}/`;
export const authorTopicHref = (author: string, topic: string): string =>
	`/quotes/${author}/${topic}/`;

/** One card on the /quotes/topics index. */
export interface QuoteTopicSummary {
	slug: string;
	title: string;
	blurb: string;
	count: number;
	/** As `QuoteAuthorSummary.updated_at`. */
	updated_at?: string | null;
}

/** The theme's own furniture — heading, blurb and Scripture epigraph. */
export interface QuoteTopicBrief {
	slug: string;
	title: string;
	blurb: string;
	scripture_ref: string;
	scripture_text: string;
}

/** One author's run of quotes on a theme, on the "Quotes on X" page. */
export interface QuoteAuthorGroup {
	author: { slug: string; name: string; birth_year: number | null };
	count: number;
	/** Whether this author has their own "<Author> Quotes on X" page to link to. */
	has_page: boolean;
	quotes: Quote[];
}

/** "Quotes on X" — the theme across every author. */
export interface QuoteTopicPage {
	topic: QuoteTopicBrief;
	/** Grouped by author, alphabetical; each links to that author's own theme page. */
	authors: QuoteAuthorGroup[];
}

/** "<Author> Quotes on X" — one author, one theme, in reading order. */
export interface QuoteAuthorTopicPage {
	author: { slug: string; name: string; photo_url: string; birth_year: number | null };
	topic: QuoteTopicBrief;
	quotes: Quote[];
}

/** Themes deep enough to earn a page — the /quotes/topics index and its prerender list. */
export const listQuoteTopics = (f?: Fetch) =>
	apiFetch<QuoteTopicSummary[]>('/api/library/quote-topics/', {}, f);

export const getQuoteTopicPage = (topic: string, f?: Fetch) =>
	apiFetch<QuoteTopicPage>(`/api/library/quote-topics/${topic}/`, {}, f);

/** Every (author, theme) pair deep enough to earn a page — the prerender list. */
export const listQuoteTopicPages = () =>
	apiFetch<{ author: string; topic: string; updated_at?: string | null }[]>(
		'/api/library/quote-topics/pages/'
	);

export const getQuoteAuthorTopicPage = (author: string, topic: string, f?: Fetch) =>
	apiFetch<QuoteAuthorTopicPage>(`/api/library/quotes/${author}/${topic}/`, {}, f);

/**
 * The `CollectionPage` → `ItemList` of `Quotation`s that both single-author
 * quote pages carry (the author page, and the author-theme page). Each quote is
 * a `Quotation` whose `creator` shares the author's `@id` with their /authors
 * Person node — that shared id is what fuses "the person quoted here" with "the
 * person whose life is here" into one entity — and whose `isPartOf` names the
 * work it was sourced from. Returns the object; the caller wraps it in `jsonLd`.
 */
export function quoteCollectionLd(opts: {
	name: string;
	description: string;
	/** Canonical URL of the page carrying the list. */
	url: string;
	authorSlug: string;
	authorName: string;
	/** In the order the page shows them; positions preserve it. */
	quotes: Quote[];
}) {
	const authorUrl = `${SITE_URL}/authors/${opts.authorSlug}/`;
	return {
		'@context': 'https://schema.org',
		'@type': 'CollectionPage',
		name: opts.name,
		description: opts.description,
		url: opts.url,
		about: { '@type': 'Person', '@id': authorUrl, name: opts.authorName, url: authorUrl },
		mainEntity: {
			'@type': 'ItemList',
			numberOfItems: opts.quotes.length,
			itemListElement: opts.quotes.map((q, i) => ({
				'@type': 'ListItem',
				position: i + 1,
				item: {
					'@type': 'Quotation',
					text: q.text,
					creator: { '@id': authorUrl },
					isPartOf: {
						'@type': q.source.kind === 'sermon' ? 'CreativeWork' : 'Book',
						name: q.source.work,
						url: absUrl(workHref(q))
					},
					url: `${SITE_URL}${quoteHref(q)}`
				}
			}))
		}
	};
}

/** The five kinds a reader can file feedback under — mirrors the backend
 *  `FeedbackCategory`. */
export type FeedbackCategory = 'language' | 'content' | 'feature' | 'bug' | 'other';

/** The surface the reader used to file it — mirrors the backend `FeedbackSource`. */
export type FeedbackSource = 'menu' | 'fab' | 'highlight';

/** A piece of reader feedback, with whatever page context the client could
 *  resolve. Signed-in only — the server stamps the submitter and their role. */
export interface FeedbackSubmission {
	category: FeedbackCategory;
	body: string;
	source?: FeedbackSource;
	page_url?: string;
	content_kind?: string;
	content_slug?: string;
	content_language?: string;
	chapter_ref?: string;
	ui_locale?: string;
	// Highlight-to-feedback (source: 'highlight'): the exact selected text (the
	// durable anchor), an optional proposed correction, and the starting block
	// index for a deep-link back to the spot.
	selected_text?: string;
	suggested_text?: string;
	anchor_block?: number;
}

/** File a suggestion. Requires a signed-in reader; the endpoint is throttled. */
export const submitFeedback = (body: FeedbackSubmission) =>
	apiFetch<{ id: number; ok: boolean }>('/api/feedback/', {
		method: 'POST',
		body: JSON.stringify(body)
	});

// --- Email preference center (by email token, or signed in) -------------------

export interface EmailStreamPref {
	key: string;
	label: string;
	description: string;
	enabled: boolean;
}

export interface EmailLocaleOption {
	code: string;
	name: string;
}

export interface EmailPreferences {
	streams: EmailStreamPref[];
	locales: EmailLocaleOption[];
	email_locale: string;
	unsubscribed_all: boolean;
	suppressed: boolean;
	/** Signed-in only: the plans that send this reader reminders, newest first. */
	plans?: EmailReminderPlan[];
	/** Signed-in only: why no plan reminder can reach this reader, or null. */
	plan_reminders_blocked?: 'suppressed' | 'all' | 'language' | 'stream' | null;
}

export interface EmailReminderPlan {
	slug: string;
	title: string;
	/** "HH:MM", the reader's own wall-clock time. */
	remind_at: string;
}

/** What the reader may change — any subset is honored server-side. */
export interface EmailPreferencesUpdate {
	streams?: Record<string, boolean>;
	email_locale?: string;
	unsubscribed_all?: boolean;
}

/**
 * The preference center is keyed by the unguessable unsubscribe token in the
 * email footer, so it needs no sign-in (a reader manages email from any device).
 * Both calls go through apiFetch; a Bearer token, if the reader happens to be
 * signed in, is ignored by the endpoint.
 */
export const getEmailPreferences = (token: string, f?: Fetch) =>
	apiFetch<EmailPreferences>(`/api/emails/preferences/${encodeURIComponent(token)}/`, {}, f);

export const saveEmailPreferences = (token: string, update: EmailPreferencesUpdate) =>
	apiFetch<EmailPreferences>(`/api/emails/preferences/${encodeURIComponent(token)}/`, {
		method: 'POST',
		body: JSON.stringify(update)
	});

/**
 * The signed-in reader's own email preferences (Settings → Email): the same
 * subscription the token page edits, found by the account's Bearer token.
 */
export const getMyEmailPreferences = () =>
	apiFetch<EmailPreferences>('/api/emails/me/preferences/');

/** Just why no plan reminder can reach the signed-in reader (the plan-page note). */
export const getPlanRemindersBlocked = () =>
	apiFetch<Pick<EmailPreferences, 'plan_reminders_blocked'>>(
		'/api/emails/me/preferences/?only=blocked'
	);

export const saveMyEmailPreferences = (update: EmailPreferencesUpdate) =>
	apiFetch<EmailPreferences>('/api/emails/me/preferences/', {
		method: 'POST',
		body: JSON.stringify(update)
	});
