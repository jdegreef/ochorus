import type { CoverBook } from './library-public';
import type { ForSection } from './forSections';

/**
 * The /for/ index's own pieces, kept apart from the group pages' copy
 * (#lib/forPages.ts) so the index ships none of it: the three bands that sort the
 * groups, and the shape of the build's snapshot (routes/for-shelves/index.json)
 * — the library's book count for the hero and each group's first covers.
 */

/** The bands the index sorts the groups into, in order. Every FOR_LINKS slug
 *  sits in exactly one (forCards.test.ts); within a band, FOR_LINKS order. */
export const FOR_BANDS = [
	{
		key: 'church',
		slugs: [
			'churches',
			'pastors',
			'small-groups',
			'prayer-groups',
			'womens-ministry',
			'mens-ministry',
			'youth'
		]
	},
	{
		key: 'reach',
		slugs: [
			'new-believers',
			'evangelism',
			'missionaries',
			'african-churches',
			'chaplains',
			'prison-ministry'
		]
	},
	{ key: 'learn', slugs: ['campus', 'bible-colleges', 'schools', 'homeschool', 'parents'] }
] as const;
export type ForBand = (typeof FOR_BANDS)[number]['key'];

/** How many covers an index card fans out: its first shelf's front, the same
 *  books its own page fans out in its hero. */
export const INDEX_COVERS = 3;

export interface ForIndexData {
	/** Every book in the page's language, as the home page counts them. */
	books: number;
	/** Group slug → its first covers. */
	covers: Record<string, CoverBook[]>;
	/** Group slug → the sections its page will show (plans, guides, …), so
	 *  a card names only what is there. */
	sections: Record<string, ForSection[]>;
}

export const EMPTY_INDEX_DATA: ForIndexData = { books: 0, covers: {}, sections: {} };

/** A snapshot read back: a count and a slug → covers map (a cached HTML
 *  fallback, or anything else, is not one). */
export const isIndexData = (x: unknown): x is ForIndexData =>
	!!x &&
	typeof x === 'object' &&
	typeof (x as ForIndexData).books === 'number' &&
	!!(x as ForIndexData).covers &&
	typeof (x as ForIndexData).covers === 'object' &&
	!!(x as ForIndexData).sections &&
	typeof (x as ForIndexData).sections === 'object';
