import { biblePlans } from '#lib/bible.ts';

/**
 * The Plans page's quick filters beside its lengths: plans that read the Bible
 * itself, plans for a family or a child, and plans for a season of the Church
 * year. Named rather than derived, for `BIBLE_PLANS`' reason: a list row does
 * not say who a plan is for. A plan missing from a language is simply absent,
 * and a new plan joins by its slug (planThemes.test.ts checks each is real).
 */
export type PlanTheme = 'bible' | 'family' | 'season';
export const PLAN_THEMES: readonly PlanTheme[] = ['bible', 'family', 'season'];

export const PLAN_THEME_LABEL: Record<PlanTheme, string> = {
	bible: 'nav.bibleTab',
	family: 'notebook.groupFamily',
	season: 'palette.liturgical'
};

/** The Bible's own plans that the hub's row leaves out: a season's, and two
 *  read beside a commentator. */
const MORE_BIBLE: readonly string[] = [
	'john-with-the-great-commentators',
	'romans-with-the-great-commentators',
	'romans-with-luther',
	'advent-in-scripture',
	'lent-the-road-to-the-cross',
	'easter-the-risen-lord',
	'holy-week-day-by-day'
];

const FAMILY: readonly string[] = [
	'family-devotions-pilgrims-journey',
	'family-devotions-heroes-who-trusted-god',
	'family-devotions-brave-and-faithful',
	'family-devotions-talking-with-god',
	'family-devotions-boy-from-osogun',
	'tell-me-the-christmas-story',
	'tell-me-the-easter-story',
	'brave-for-god-24-true-stories',
	'rooted-three-months-books-1-3',
	'rooted-three-months-books-4-6',
	'daughters-of-the-king-three-months',
	'sons-of-the-king-three-months'
];

const SEASON: readonly string[] = [
	'advent-with-the-classics',
	'advent-in-scripture',
	'tell-me-the-christmas-story',
	'twelve-days-of-christmas',
	'week-of-prayer-for-unity',
	'lent-the-road-to-the-cross',
	'holy-week-day-by-day',
	'easter-the-risen-lord',
	'tell-me-the-easter-story'
];

export const inTheme = (slug: string, theme: PlanTheme): boolean =>
	theme === 'bible'
		? biblePlans([{ slug }]).length > 0 || MORE_BIBLE.includes(slug)
		: (theme === 'family' ? FAMILY : SEASON).includes(slug);

/** Every slug named here, for the test. */
export const THEMED_SLUGS: readonly string[] = [...MORE_BIBLE, ...FAMILY, ...SEASON];
