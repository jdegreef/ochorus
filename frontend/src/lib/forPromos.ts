import { FOR_LOCALES, type ForLocale } from './forLinks';
import type { ForSection } from './forSections';

/**
 * Where the rest of the site points a leader at the "Ochorus for …" pages, and
 * which page each place points to. The pages were reachable from the footer
 * alone; a leader meets Ochorus on a plan, a sermon or a hub, so each of those
 * now says, in one quiet line, "doing this with a group? — here is the page for
 * you". One table, so a new group page is wired in by editing it, and
 * forPromos.test.ts holds every slug and section to the pages that exist.
 *
 * The pages are written in English and French only (#lib/forLinks), so a line
 * shows only to readers in those two languages, as the footer row does.
 */
export const FOR_PLACES = [
	'plan',
	'plan-done',
	'plans-shelf',
	'sermon',
	'sermons-shelf',
	'young-readers',
	'teens',
	'guide',
	'book-download',
	'topic',
	'search'
] as const;
export type ForPlace = (typeof FOR_PLACES)[number];

/** A place's link: the groups it names, in order, and the section to land on. */
export interface ForPromo {
	slugs: string[];
	section?: ForSection;
}

export const FOR_PROMOS: Record<Exclude<ForPlace, 'topic' | 'search'>, ForPromo> = {
	plan: { slugs: ['small-groups', 'churches'], section: 'plans' },
	'plan-done': { slugs: ['small-groups'], section: 'plans' },
	'plans-shelf': { slugs: ['small-groups', 'churches', 'youth'], section: 'plans' },
	sermon: { slugs: ['small-groups'], section: 'series' },
	'sermons-shelf': { slugs: ['small-groups', 'pastors'], section: 'series' },
	'young-readers': { slugs: ['parents', 'homeschool', 'schools'], section: 'levels' },
	teens: { slugs: ['youth', 'parents'] },
	guide: { slugs: ['schools', 'homeschool'], section: 'guides' },
	'book-download': { slugs: ['missionaries', 'chaplains'], section: 'offline' }
};

/** A topic shelf whose readers are often leading others, and their page. */
export const TOPIC_FOR: Record<string, string> = {
	'for-those-who-lead': 'pastors',
	'the-preached-word': 'pastors',
	'grace-and-comfort': 'chaplains',
	'revival-and-missions': 'missionaries',
	'to-the-ends-of-the-earth': 'missionaries',
	'the-east-african-revival': 'african-churches',
	'saints-of-the-african-diaspora': 'african-churches',
	'for-young-readers': 'parents',
	'for-teens': 'youth',
	prayer: 'prayer-groups',
	'women-of-faith': 'womens-ministry',
	'men-of-valour': 'mens-ministry',
	'voices-of-the-early-church': 'bible-colleges',
	'the-puritans': 'bible-colleges',
	'foundations-of-the-faith': 'new-believers',
	'the-gospel-call': 'evangelism',
	'the-grace-of-god': 'new-believers'
};

/** Words in a search that name a group, and its page. Whole words, lower case. */
export const SEARCH_FOR: Record<string, string> = {
	church: 'churches',
	churches: 'churches',
	congregation: 'churches',
	'small group': 'small-groups',
	'small groups': 'small-groups',
	'bible study': 'small-groups',
	youth: 'youth',
	teens: 'youth',
	teenagers: 'youth',
	missionary: 'missionaries',
	missionaries: 'missionaries',
	missions: 'missionaries',
	chaplain: 'chaplains',
	chaplains: 'chaplains',
	hospital: 'chaplains',
	prison: 'prison-ministry',
	prisoners: 'prison-ministry',
	inmates: 'prison-ministry',
	pastor: 'pastors',
	pastors: 'pastors',
	preacher: 'pastors',
	preachers: 'pastors',
	preaching: 'pastors',
	'sermon prep': 'pastors',
	'new believer': 'new-believers',
	'new believers': 'new-believers',
	'new christian': 'new-believers',
	'new christians': 'new-believers',
	discipleship: 'new-believers',
	'bible college': 'bible-colleges',
	seminary: 'bible-colleges',
	school: 'schools',
	schools: 'schools',
	classroom: 'schools',
	homeschool: 'homeschool',
	homeschooling: 'homeschool',
	parents: 'parents',
	children: 'parents',
	kids: 'parents',
	'prayer group': 'prayer-groups',
	'prayer groups': 'prayer-groups',
	'prayer meeting': 'prayer-groups',
	intercession: 'prayer-groups',
	'women s ministry': 'womens-ministry',
	'womens ministry': 'womens-ministry',
	'women s group': 'womens-ministry',
	'men s ministry': 'mens-ministry',
	'mens ministry': 'mens-ministry',
	'men s group': 'mens-ministry',
	evangelism: 'evangelism',
	outreach: 'evangelism',
	'soul winning': 'evangelism',
	africa: 'african-churches',
	african: 'african-churches',
	uganda: 'african-churches',
	kenya: 'african-churches',
	student: 'campus',
	students: 'campus',
	university: 'campus',
	college: 'campus',
	campus: 'campus'
};

/** The group page a search names, if any: the longest phrase it contains. */
export function searchFor(query: string): string | null {
	const q = ` ${query.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim()} `;
	const hit = Object.keys(SEARCH_FOR)
		.filter((k) => q.includes(` ${k} `))
		.sort((a, b) => b.length - a.length)[0];
	return hit ? SEARCH_FOR[hit] : null;
}

/** The page language a promo shows in, or null where the pages aren't written. */
export const promoLocale = (lang: string): ForLocale | null =>
	(FOR_LOCALES as readonly string[]).includes(lang) ? (lang as ForLocale) : null;

/** Each place's opening question, in each page language. */
export const PROMO_LEAD: Record<ForLocale, Record<ForPlace, string>> = {
	en: {
		plan: 'Reading this with a group?',
		'plan-done': 'Read the next one with others:',
		'plans-shelf': 'Reading with a group?',
		sermon: 'Discussing this sermon with a group?',
		'sermons-shelf': 'Leading a study?',
		'young-readers': 'Teaching children?',
		teens: 'Leading young people?',
		guide: 'Using this guide with a class?',
		'book-download': 'Taking books where there’s no signal?',
		topic: 'Leading others through this?',
		search: 'Looking for help as a leader?'
	},
	fr: {
		plan: 'Vous lisez ce plan en groupe ?',
		'plan-done': 'Lisez le suivant avec d’autres :',
		'plans-shelf': 'Vous lisez en groupe ?',
		sermon: 'Vous étudiez ce sermon en groupe ?',
		'sermons-shelf': 'Vous animez une étude ?',
		'young-readers': 'Vous enseignez aux enfants ?',
		teens: 'Vous accompagnez des jeunes ?',
		guide: 'Vous utilisez ce guide en classe ?',
		'book-download': 'Des livres à emporter là où il n’y a pas de réseau ?',
		topic: 'Vous accompagnez d’autres sur ce thème ?',
		search: 'Vous cherchez de l’aide pour votre groupe ?'
	}
};

/** "See" before the page names, and the index link's words. */
export const PROMO_WORDS: Record<ForLocale, { see: string; or: string; all: string; allLead: string }> = {
	en: { see: 'See', or: 'or', all: 'See who Ochorus is for', allLead: 'Leading a church, school or ministry?' },
	fr: {
		see: 'Voir',
		or: 'ou',
		all: 'Voir pour qui est Ochorus',
		allLead: 'Vous dirigez une Église, une école ou un ministère ?'
	}
};

/** The home hero's way in to the group pages: a question, a line, the groups
 *  in HOME_HERO_GROUPS as pills and a link to all of them (`n` is
 *  FOR_LINKS.length). */
export const HOME_HERO_FOR: Record<ForLocale, { lead: string; line: string; all: (n: number) => string }> = {
	en: { lead: 'Reading with others?', line: 'There’s a page for your church, group or class.', all: (n) => `All ${n}` },
	fr: {
		lead: 'Vous lisez avec d’autres ?',
		line: 'Une page pour votre Église, votre groupe ou votre classe.',
		all: (n) => `Les ${n}`
	}
};

/** The four groups the hero names: one each for the church, the group, the
 *  classroom and the home. */
export const HOME_HERO_GROUPS = ['churches', 'small-groups', 'schools', 'parents'];

/** The home page's "Who Ochorus is for" line under its heading: what the pages offer, and
 *  how many kinds of ministry they cover — `n` is FOR_LINKS.length, so a new
 *  group page moves the figure without an edit here. */
export const HOME_FOR_LINE: Record<ForLocale, (n: number) => string> = {
	en: (n) =>
		`Free books, reading plans and leader’s guides for ${n} kinds of ministry, from small groups to prison chaplaincy.`,
	fr: (n) =>
		`Des livres, des plans de lecture et des guides d’animation gratuits pour ${n} formes de ministère, des petits groupes à l’aumônerie de prison.`
};
