import { NEW_BELIEVER_PATH, newBelieverPath } from './articleIndex';
import {
	listArticles,
	listAuthors,
	listBooks,
	listPlans,
	listSermons,
	type ArticleSummary,
	type AuthorBio,
	type BookSummary,
	type PlanSummary,
	type SermonSummary
} from './library-public';
import type { NewFaithCopy } from './newFaithCopy/types';
import { readingMinutes } from './reading';

import { LADDER } from './newFaithReturn';

export { NEW_FAITH_LOCALES, NEW_FAITH_PATH, newFaithIn } from './newFaithLocales';
export { LADDER, isFirstBook } from './newFaithReturn';
export type { NewFaithCopy } from './newFaithCopy/types';

/**
 * New to the Faith (/new/): one page, written TO someone who has just come to
 * Christ, that a pastor or friend can send them the week they believe. It is
 * mostly an arrangement of what the library already holds — the New to the
 * Faith plan, Moody's and Spurgeon's first books, the articles' new-believer
 * path — in the order a beginner needs them. The page for the people who
 * disciple them is /for/new-believers ($lib/forPages), which links here.
 *
 * Everything below is a list of slugs. Each section shows what the page's
 * language has of its list and nothing else (no English fallback), and a
 * section with nothing to show is left out, so one page serves a language
 * with the whole library and one with a few books alike.
 */

/** The Plausible event: props `{ action }` (`start-plan`, `first-book`,
 *  `share-copy`, `share-whatsapp`, `share-email`, …). Visits are pageviews. */
export const NEW_FAITH_EVENT = 'New to the Faith';

/** The Bible hub's path for someone who has just believed (bibleHub's
 *  BIBLE_PATHS): /new's way into the Bible, in the hub's languages. */
export const BIBLE_START = 'new-christians';

/** The article the church band's baptism line opens, and the plan
 *  "Are you a teenager?" offers. */
export const BAPTISM = 'what-is-baptism';
export const TEENS_PLAN = 'first-steps-for-teens';

/** The plan the page's one big button starts. */
export const START_PLAN = 'new-to-the-faith';

/** How others came to faith, in their own words. */
export const LIVES = [
	'grace-abounding',
	'confessions',
	'amanda-smith-autobiography',
	'how-i-became-a-christian',
	'pilgrims-progress',
	'the-life-of-trust'
] as const;

/** The writers a new believer meets first. */
export const FRIENDS = [
	'dwight-l-moody',
	'charles-h-spurgeon',
	'r-a-torrey',
	'john-bunyan',
	'augustine-of-hippo',
	'amanda-berry-smith',
	'j-c-ryle'
] as const;

/** Six weeks on the basics: the /for/new-believers series, as a list. */
export const BASICS = [
	'are-you-born-again',
	'the-new-birth',
	'are-you-forgiven',
	'assurance-of-salvation',
	'faith-and-assurance',
	'how-to-grow-in-grace',
	'the-way-of-salvation-made-plain',
	'salvation-by-faith'
] as const;
export const BASICS_WEEKS = 6;

/** Plans for after the first one. */
export const NEXT_PLANS = [
	'school-of-prayer-31-days',
	'grace-for-every-sinner',
	'the-pilgrims-way',
	'first-steps-for-teens'
] as const;

/** "Questions you might be asking", by how the reader feels. Each group shows
 *  the articles its language has, and a group with none is left out. */
export const ASKING = {
	doubt: [
		'is-it-normal-to-feel-this-way-as-a-new-christian',
		'can-i-be-a-christian-and-have-doubts',
		'how-to-overcome-doubt',
		'how-do-we-know-jesus-rose',
		'is-the-bible-reliable',
		'is-jesus-the-only-way'
	],
	again: [
		'what-if-i-sin-again-after-becoming-a-christian',
		'what-is-grace',
		'how-to-deal-with-guilt-and-shame',
		'how-to-overcome-sin-and-temptation',
		'what-is-repentance'
	],
	now: [
		'who-is-the-holy-spirit',
		'how-to-pray-the-psalms',
		'how-to-share-your-faith',
		'what-is-the-lords-supper',
		'how-to-memorize-scripture'
	]
} as const satisfies Record<keyof NewFaithCopy['asking'], readonly string[]>;

/** The article each daily habit links to (the plan is "Read"'s link). */
export const DAILY_LINKS = {
	pray: ['how-to-pray-the-psalms', 'how-to-pray-so-god-answers'],
	tell: ['how-to-tell-your-family-you-became-a-christian', 'how-to-share-your-faith']
} as const;

/** The church section's articles. */
export const CHURCH = [
	'do-i-have-to-go-to-church',
	'what-is-the-church',
	'what-is-baptism',
	'what-is-the-lords-supper'
] as const;

/** How many links a "Questions you might be asking" group shows. */
const ASKING_MAX = 4;

/** `slugs`' items that `items` has, in `slugs`' order. */
export function pick<T extends { slug: string }>(
	items: readonly T[],
	slugs: readonly string[]
): T[] {
	const bySlug = new Map(items.map((i) => [i.slug, i]));
	return slugs.flatMap((s) => bySlug.get(s) ?? []);
}

/** One rung of "Three books to start with": the book, and its simpler
 *  retelling where the language has one (the `-teens` edition — the slug
 *  convention is the link, root CLAUDE.md). */
export interface LadderRung {
	book: BookSummary;
	simpler: BookSummary | null;
}

export function ladder(books: readonly BookSummary[]): LadderRung[] {
	const bySlug = new Map(books.map((b) => [b.slug, b]));
	return LADDER.flatMap((slug) => {
		const book = bySlug.get(slug);
		return book ? [{ book, simpler: bySlug.get(`${slug}-teens`) ?? null }] : [];
	});
}

/** The books "Send a first book" offers: each rung, then its simpler edition. */
export const giftChoices = (rungs: readonly LadderRung[]): { slug: string; title: string }[] =>
	rungs
		.flatMap((r) => [r.book, ...(r.simpler ? [r.simpler] : [])])
		.map(({ slug, title }) => ({ slug, title }));

/** Minutes an average chapter of `book` takes, or 0 when it can't be told. */
export function chapterMinutes(book: Pick<BookSummary, 'word_count' | 'chapter_count'>): number {
	if (!book.word_count || !book.chapter_count) return 0;
	return readingMinutes(book.word_count / book.chapter_count);
}

export interface AskingGroup {
	key: keyof NewFaithCopy['asking'];
	articles: ArticleSummary[];
}

/** The question groups this language can answer, each with what it has.
 *  An article already on the numbered path isn't repeated. */
export function askingGroups(articles: readonly ArticleSummary[]): AskingGroup[] {
	const onPath = new Set<string>(NEW_BELIEVER_PATH);
	const rest = articles.filter((a) => !onPath.has(a.slug));
	return (Object.keys(ASKING) as AskingGroup['key'][]).flatMap((key) => {
		const found = pick(rest, ASKING[key]).slice(0, ASKING_MAX);
		return found.length ? [{ key, articles: found }] : [];
	});
}

/** Everything the page shows, from this language's own lists. */
export interface NewFaithData {
	plan: PlanSummary | null;
	ladder: LadderRung[];
	/** The numbered path ($lib/articleIndex NEW_BELIEVER_PATH). */
	path: ArticleSummary[];
	asking: AskingGroup[];
	pray: ArticleSummary | null;
	tell: ArticleSummary | null;
	church: ArticleSummary[];
	lives: BookSummary[];
	friends: AuthorBio[];
	basics: SermonSummary[];
	plans: PlanSummary[];
	/** "Ten words to know", English only like the glossary they come from. */
	words: KeyWord[];
	/** "What is baptism?", for the church band's baptism line. */
	baptism: ArticleSummary | null;
	/** The plan written for teenagers, for "Are you a teenager?". */
	teens: PlanSummary | null;
}

/** One of the ten words, ready to draw (no glossary on the page itself). */
export interface KeyWord {
	word: string;
	definition: string;
	href: string;
}

/**
 * The page's sections from the language's lists. Any list may be null — a
 * request that failed costs its section, not the page.
 */
export function newFaithData(lists: {
	books: readonly BookSummary[] | null;
	articles: readonly ArticleSummary[] | null;
	plans: readonly PlanSummary[] | null;
	authors: readonly AuthorBio[] | null;
	sermons: readonly SermonSummary[] | null;
}): NewFaithData {
	const books = lists.books ?? [];
	const articles = lists.articles ?? [];
	const plans = lists.plans ?? [];
	const path = newBelieverPath([...articles]);
	return {
		plan: plans.find((p) => p.slug === START_PLAN) ?? null,
		ladder: ladder(books),
		path,
		asking: askingGroups(articles),
		pray: pick(articles, DAILY_LINKS.pray)[0] ?? null,
		tell: pick(articles, DAILY_LINKS.tell)[0] ?? null,
		// Not again where the numbered path already has it.
		church: pick(articles, CHURCH).filter((a) => !path.some((p) => p.slug === a.slug)),
		lives: pick(books, LIVES),
		friends: pick(lists.authors ?? [], FRIENDS),
		basics: pick(lists.sermons ?? [], BASICS).slice(0, BASICS_WEEKS),
		plans: pick(plans, NEXT_PLANS),
		words: [],
		baptism: pick(articles, [BAPTISM])[0] ?? null,
		teens: plans.find((p) => p.slug === TEENS_PLAN) ?? null
	};
}

/**
 * A language's page data, from its live lists. The page reads it from the
 * build's snapshot (routes/new-data) rather than calling this itself: SvelteKit
 * inlines a load's fetched responses into the prerendered HTML, and the five
 * whole lists are over a megabyte for the twenty-odd rows the page shows. The
 * app, which prerenders nothing, calls it directly. Loud: a list that fails
 * fails the snapshot, so a page can't ship with its shelves silently missing.
 */
export async function loadNewFaithData(lang: string): Promise<NewFaithData> {
	const [books, articles, plans, authors, sermons] = await Promise.all([
		listBooks(lang),
		listArticles(lang),
		listPlans(lang),
		listAuthors(lang),
		listSermons(lang)
	]);
	// The glossary is English only ($lib/glossary), like its pages; resolved
	// here so no other language's page loads it.
	const words =
		lang === 'en'
			? await import('./glossary').then((g) =>
					g.KEY_WORDS.map((word) => ({
						word,
						definition: g.definitionOf(word),
						href: g.glossaryHref(word)
					}))
				)
			: [];
	return { ...newFaithData({ books, articles, plans, authors, sermons }), words };
}

/** The message "Send this page to someone" copies: the copy's words, then the
 *  page's address on its own line, so a chat app previews it. */
export const shareMessage = (copy: Pick<NewFaithCopy, 'shareMessage'>, url: string): string =>
	`${copy.shareMessage}\n${url}`;

/** Each language's words, loaded on this page only (`$lib/newFaithCopy`). */
const COPIES = import.meta.glob<NewFaithCopy>(['./newFaithCopy/*.ts', '!./newFaithCopy/types.ts'], {
	import: 'default'
});

/** The languages with a copy file — what NEW_FAITH_LOCALES must list. */
export const copyLocales = (): string[] =>
	Object.keys(COPIES).map((k) => k.replace(/^.*\/(.+)\.ts$/, '$1'));

/** The page's words in `locale`, or null where it isn't written. */
export async function loadCopy(locale: string): Promise<NewFaithCopy | null> {
	const load = COPIES[`./newFaithCopy/${locale}.ts`];
	return load ? load() : null;
}

/**
 * What the hero's "Tonight" card offers, from the plan's progress on this
 * device: the first evening's three steps before the plan has begun, the next
 * day once it has, and what to read next once every day is done.
 */
export type TonightState = { kind: 'start' } | { kind: 'back'; day: number } | { kind: 'done' };

export function tonightState(
	plan: Pick<PlanSummary, 'day_count'> | null,
	started: boolean,
	doneDays: readonly number[]
): TonightState {
	if (!plan || !started) return { kind: 'start' };
	const done = new Set(doneDays);
	for (let d = 1; d <= plan.day_count; d++) if (!done.has(d)) return { kind: 'back', day: d };
	return { kind: 'done' };
}

/** "Having a hard day?"'s answers, each with the verse from the ten it
 *  offers (HOLD_VERSES, where the page has them) and the "When it's hard"
 *  group whose articles answer it. */
export const HARD_DAY_VERSES = {
	again: '1 John 1:9',
	doubt: '1 John 5:13',
	nothing: 'Romans 5:1',
	far: 'John 10:28'
} as const;
export type HardDayKey = keyof typeof HARD_DAY_VERSES;
export const hardDayGroup = (k: HardDayKey): AskingGroup['key'] =>
	k === 'again' ? 'again' : 'doubt';

/** The day's verse for someone part-way through the plan: the ten in turn,
 *  so each return visit opens on a new one. */
export const verseForDay = <T>(verses: readonly T[], day: number): T =>
	verses[(Math.max(1, day) - 1) % verses.length];
