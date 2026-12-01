import type { IconName } from '$lib/components/Icon.svelte';
import { editionKind } from './edition';
import { FOR_CHROME, languageName, listOf } from './forChrome';
import type { ForLocale } from './forLinks';
import { FOR_PAGES_FR } from './forPagesFr';
import { withTrailingSlash } from './href';
import { localeName } from './lang.svelte';
import {
	toCoverBook,
	toCoverFace,
	type AuthorBio,
	type QuotePage,
	type SavedQuote,
	type CoverFace,
	type BookDetail,
	type BookSummary,
	type CoverBook,
	type EditionRung,
	type PlanSummary,
	type Sermon
} from './library-public';
import { LIVE_LOCALES } from './live-locales.generated';

/**
 * The "Ochorus for …" pages — one page per group we want to reach (churches,
 * homeschool families, parents), each saying what Ochorus is worth to THAT
 * reader and pointing into the library: plans to read together, themed
 * shelves, and — where the group needs them — printable leader's guides and an
 * offline pack. Linked from the /for/ index (the footer links the index).
 *
 * One route (`/for/[group]/`) renders every entry here, so a new group is a
 * new entry, not a new page. Written per language, not through the
 * catalogues: this is pitch copy the founder is still shaping, and putting it
 * into every catalogue before it settles would mean every edit lands many
 * times. So the copy lives here as content — English here, French in
 * $lib/forPagesFr, each written for what that language's library holds — the
 * footer link to the /for/ hub renders for those readers only, and each page advertises the URLs
 * of the languages it is written in (sitemap, hreflang).
 *
 * Keep every claim true of the live site. Nothing here mentions how a
 * translation was made — review state is admin-only (root CLAUDE.md).
 */

export interface ForLink {
	/** An unlocalized path, no trailing slash (the page applies `localizeHref`),
	 *  or an anchor on the page itself — `#plans`, `#shelves`, `#guides`,
	 *  `#offline` — when the most useful thing for the group is already here. */
	href: string;
	label: string;
}

export interface ForPoint {
	icon: IconName;
	title: string;
	body: string;
	link?: ForLink;
}

/** One themed row of covers ("For pastors and leaders"). */
export interface ForShelfSpec {
	title: string;
	note: string;
	/** Book slugs, in shelf order. The build keeps the first `SHELF_SIZE`
	 *  published in English (routes/for-shelves), so an unpublished slug drops
	 *  and the next one takes its place. */
	picks: string[];
}

export interface ForPage {
	/** The URL segment: /for/<slug>/ — one of `FOR_LINKS` ($lib/forLinks). */
	slug: string;
	title: string;
	lead: string;
	/** The search result: <title> (" — Ochorus" is added) and meta description. */
	seoTitle: string;
	seoDescription: string;
	primary: ForLink;
	secondary: ForLink;
	pointsHeading: string;
	points: ForPoint[];
	ideasHeading: string;
	ideas: { title: string; body: string }[];
	/** Themed starter shelves; the first one's covers also fan out in the hero. */
	shelves: ForShelfSpec[];
	/** Reading-plan slugs for the group, in order; the build shows the first
	 *  `PLANS_SHOWN` published in English, the rest are backups. */
	plans: string[];
	/** Show the printable leader's guides (the young-reader hubs' list). */
	guides?: boolean;
	/** An offline pack: books whose PDF / EPUB the build finds are listed with
	 *  their downloads and a "save them all to this device" button. */
	offline?: { note: string; picks: string[] };
	/** A quotation for the page's quote band: a slug from `quote_seed.py`
	 *  (`<author>-<hash>`). The build resolves it from the author's quote page,
	 *  so a line whose author is not yet approved simply doesn't show. None in
	 *  French: the quotation pages are English-only. */
	quote?: string;
	/** Writers to meet, by author slug, in order; the build keeps the first
	 *  `AUTHORS_SHOWN` with an English page. */
	authors: string[];
	/** Sermon discussion series: a sermon a week, each with its study
	 *  questions. The build keeps the first `SERIES_WEEKS` picks published in
	 *  English with questions, so the rest are backups. */
	series?: ForShelfSpec[];
	/** "Three levels": works shown as their children's edition, teens edition
	 *  and full text side by side — each slug the full text's, the young
	 *  editions found by the slug convention (root CLAUDE.md). A work whose
	 *  three are not all published is skipped; `LEVELS_SHOWN` are drawn. */
	levels?: string[];
	/** Show the library in each live language besides English: its counts,
	 *  a few covers and a way into that language's library. */
	languages?: boolean;
	/** The ready-made message a leader passes on — a bulletin line, a group
	 *  chat — and the page it points readers to (an unlocalized route path). */
	invite: { text: string; href: string };
	questions: { q: string; a: string }[];
	closeHeading: string;
	closeBody: string;
}

/** The anchors a `ForLink` may point at: each to the snapshot section that
 *  answers to it, and the page that holds the same things when that section
 *  is missing — empty in this build's API, or no snapshot at all (an offline
 *  reader). */
export const FOR_ANCHORS = {
	'#plans': { section: 'plans', fallback: '/plans' },
	'#shelves': { section: 'shelves', fallback: '/books' },
	'#guides': { section: 'guides', fallback: '/young-readers' },
	'#offline': { section: 'offline', fallback: '/books' },
	'#languages': { section: 'languages', fallback: '/books' },
	'#series': { section: 'series', fallback: '/sermons' }
} as const satisfies Record<string, { section: keyof ForShelfData; fallback: string }>;

export type ForAnchor = keyof typeof FOR_ANCHORS;

/** Every link a page draws from its copy: the two buttons and the points'. */
export const pageLinks = (p: ForPage): string[] => [
	p.primary.href,
	p.secondary.href,
	...p.points.flatMap((x) => x.link?.href ?? [])
];

/** Is this href one of the page's own sections? */
export const isForAnchor = (href: string): href is ForAnchor => Object.hasOwn(FOR_ANCHORS, href);

/** Where a page link really goes: an anchor whose section has nothing in this
 *  snapshot goes to its fallback page instead of nowhere. */
export const forHref = (href: string, shelf: ForShelfData): string =>
	isForAnchor(href) && !shelf[FOR_ANCHORS[href].section].length ? FOR_ANCHORS[href].fallback : href;

/** Is this a snapshot the page can draw? A tab still holding the earlier
 *  format (a bare array of books) or anything else gets the empty one. A
 *  section newer than the shelves may be absent — a cached copy of a release
 *  before it existed; the load fills it in from the empty snapshot — but one
 *  that is there is a list. */
export const isShelfData = (x: unknown): x is ForShelfData => {
	if (!x || typeof x !== 'object' || !Array.isArray((x as ForShelfData).shelves)) return false;
	const at = (section: string) => (x as Record<string, unknown>)[section];
	return Object.values(FOR_ANCHORS).every(({ section }) => at(section) === undefined || Array.isArray(at(section)));
};


/** The live languages besides English, by their English names, from the
 *  registry's "Go live" list — so the copy names exactly what the site
 *  serves, and a language taken live reaches it on the next build. */
const OTHER_LANGUAGES = LIVE_LOCALES.filter((l) => l !== 'en').map((l) => languageName(l, 'en'));

const FREE_ANSWER =
	'Yes. Every book and sermon on Ochorus is free to read, with no paywall, no subscription and no ads. The classics themselves are in the public domain, and Ochorus is a ministry, not a business.';

/** A sermon series two pages share, so a replaced pick changes both. */
const PRAYER_SERIES: ForShelfSpec = {
	title: 'Six weeks on prayer',
	note: 'Six preachers on the life of prayer: one sermon a week, read at home and talked through together.',
	picks: [
		'the-golden-key-of-prayer',
		'do-you-pray',
		'jesus-on-prayer',
		'prevailing-prayer',
		'intercession-every-christians-duty',
		'order-and-argument-in-prayer',
		'in-everything-by-prayer',
		'a-pattern-of-prayer'
	]
};

export const FOR_PAGES: ForPage[] = [
	{
		slug: 'churches',
		title: 'A free Christian library for your whole congregation',
		lead: 'Ochorus puts the great classics of the faith in every member’s pocket. Murray, Spurgeon, Bunyan, Augustine, Müller and hundreds of other books and sermons, free to read on any phone or computer. No subscriptions, no licences, no budget line.',
		seoTitle: 'Free Christian Books for Churches',
		seoDescription:
			`Classic Christian books, sermons and reading plans for your whole congregation, free to read in ${LIVE_LOCALES.length} languages. No subscriptions and no account needed.`,
		primary: { href: '#plans', label: 'Choose a plan to read together' },
		secondary: { href: '/books', label: 'Explore the library' },
		pointsHeading: 'Why churches use Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Free for every member',
				body: 'Every book and sermon is free to read, and nobody needs an account. Share one link from the pulpit or in the church newsletter, and anyone can start reading that day.',
				link: { href: '/books', label: 'Browse the books' }
			},
			{
				icon: 'calendar',
				title: 'Read together, a chapter a day',
				body: 'Reading plans take a congregation through a book one short reading a day. They are ready-made for a sermon series, Lent, a season of prayer or a class for new believers.',
				link: { href: '/plans', label: 'See the reading plans' }
			},
			{
				icon: 'mic',
				title: 'Sermons from the great preachers',
				body: 'Hundreds of sermons by Spurgeon, Moody, Wesley, Whitefield, Edwards and others, many with study questions. A help in sermon preparation, and short enough for a one-week study.',
				link: { href: '/sermons', label: 'Read the sermons' }
			},
			{
				icon: 'globe',
				title: 'In the languages your people speak',
				body: `Books are published as full editions in ${listOf(OTHER_LANGUAGES, 'and')} as well as English, with more languages on the way, so members can read in their own language.`
			}
		],
		ideasHeading: 'Ways to use it in your church',
		ideas: [
			{
				title: 'A church-wide reading plan',
				body: 'Choose a plan, announce it on Sunday, and read the same chapter together all week. Small groups can pick up the conversation midweek.'
			},
			{
				title: 'A book for your small groups',
				body: 'Choose one classic for the term. Everyone can afford it because it costs nothing, and nobody is left out for want of a copy.'
			},
			{
				title: 'Help new believers grow',
				body: 'Start new Christians on clear, warm books like Moody’s The Way to God and Spurgeon’s All of Grace, then a short reading plan.'
			},
			{
				title: 'Children and youth, too',
				body: 'Young-reader editions retell the great classics for children and teens, so Sunday school and youth group can read the same stories at their own level.'
			}
		],
		shelves: [
			{
				title: 'For the whole congregation',
				note: 'Classics that have fed congregations for generations.',
				picks: [
					'school-of-prayer',
					'the-way-to-god',
					'all-of-grace',
					'pilgrims-progress',
					'absolute-surrender',
					'the-imitation-of-christ',
					'power-through-prayer'
				]
			},
			{
				title: 'For pastors and leaders',
				note: 'For the study: shepherding, preaching and the care of souls.',
				picks: [
					'the-reformed-pastor',
					'on-the-priesthood',
					'men-who-tended-the-flock-2',
					'how-to-bring-men-to-christ',
					'revival-lectures',
					'selected-sermons-whitefield',
					'key-teachings-of-charles-h-spurgeon'
				]
			},
			{
				title: 'For Sunday school and youth',
				note: 'The same classics, retold for children and teens.',
				picks: [
					'pilgrims-progress-children',
					'brave-for-god',
					'the-life-of-trust-children',
					'all-of-grace-teens',
					'rooted-1',
					'they-were-young-1',
					'pilgrims-progress-teens'
				]
			}
		],
		plans: [
			'grace-for-every-sinner',
			'new-to-the-faith',
			'school-of-prayer',
			'the-pilgrims-way'
		],
		guides: true,
		quote: 'e-m-bounds-d3d581c6',
		authors: [
			'charles-h-spurgeon',
			'dwight-l-moody',
			'andrew-murray',
			'richard-baxter',
			'john-wesley',
			'george-whitefield',
			'e-m-bounds'
		],
		series: [PRAYER_SERIES],
		invite: {
			text: 'Our church is reading the great Christian classics together on Ochorus: free books, sermons and reading plans on any phone, with no ads and no sign-up.',
			href: '/plans'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Do our members need to create an account?',
				a: 'No. Anyone can read without signing up. A free account is optional: it keeps a reader’s progress, notes and saved books in step across their devices.'
			},
			{
				q: 'Which writers are in the library?',
				a: 'The library spans the whole history of the church: early church fathers such as Augustine and Athanasius, Reformers such as Luther and Calvin, the Puritans, the great revival preachers, missionaries such as Hudson Taylor and Amy Carmichael, and leaders of the East African Revival.'
			},
			{
				q: 'Can we print books for our members?',
				a: 'Some books can be downloaded as free PDF and EPUB files from the book’s page. If you would like to print books for your church or an outreach, please contact us first. We would be glad to talk it through.'
			},
			{
				q: 'How can our church support the work?',
				a: 'Besides the free library, Ochorus prints books and gives them away at pastors’ conferences and in churches, schools and prisons across East Africa. If your church would like to take part, contact us.'
			}
		],
		closeHeading: 'Bring the classics to your congregation',
		closeBody:
			'Start with a reading plan everyone can follow, or browse the library and choose a book to read together.'
	},
	{
		slug: 'pastors',
		title: 'Free classics for pastors and preachers',
		lead: 'The great preachers on preaching, prayer and the care of souls, and hundreds of their sermons, free on any phone or computer. Baxter’s Reformed Pastor, Spurgeon’s Lectures to My Students and Chrysostom on the priesthood, for the study and for your own soul.',
		seoTitle: 'Free Christian Books for Pastors and Preachers',
		seoDescription:
			'Free classics on preaching, prayer and pastoral care, and hundreds of sermons by Spurgeon, Whitefield, Edwards and Wesley. No account needed.',
		primary: { href: '#shelves', label: 'Books for the study' },
		secondary: { href: '/sermons', label: 'Read the sermons' },
		pointsHeading: 'Why pastors use Ochorus',
		points: [
			{
				icon: 'mic',
				title: 'Sermons to learn from',
				body: 'Hundreds of sermons by Spurgeon, Whitefield, Edwards, Wesley, Moody and others, each with its text. Read how the great preachers opened a passage, built an argument and pressed it home.',
				link: { href: '/sermons', label: 'Read the sermons' }
			},
			{
				icon: 'search',
				title: 'Who preached on your text',
				body: 'Look up a passage of Scripture and see the sermons and books that take it up, a quick way to hear older voices on the text you are preparing.',
				link: { href: '/scripture', label: 'Search by Scripture' }
			},
			{
				icon: 'book',
				title: 'Classics on the work itself',
				body: 'Baxter on shepherding the flock, Spurgeon’s lectures to his students, Chrysostom on the priesthood and Torrey on personal work: books pastors have trained on for centuries.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'heart',
				title: 'For your own soul first',
				body: 'E. M. Bounds wrote that the preacher is made in the closet. Reading plans on prayer and the deeper life give you a short reading a day, before the work begins.',
				link: { href: '/plans', label: 'See the reading plans' }
			}
		],
		ideasHeading: 'Ways to use it in your ministry',
		ideas: [
			{
				title: 'Beside your commentaries',
				body: 'When you prepare a text, read how Spurgeon or Whitefield preached it. Older sermons see things that newer commentaries pass over.'
			},
			{
				title: 'A book for your elders',
				body: 'Read The Reformed Pastor or Men Who Tended the Flock with your elders or staff, a chapter before each meeting.'
			},
			{
				title: 'Training the next preachers',
				body: 'Spurgeon gave his Lectures to My Students to young men learning to preach. Give them to yours, free, with nothing to buy.'
			},
			{
				title: 'Point your people to what you preach',
				body: 'Preaching through a theme? Share a reading plan or a sermon on it so your congregation can keep reading through the week.'
			}
		],
		shelves: [
			{
				title: 'For the study',
				note: 'The work of the ministry, by those who did it.',
				picks: [
					'the-reformed-pastor',
					'lectures-to-my-students',
					'lectures-to-my-students-second-series',
					'on-the-priesthood',
					'men-who-tended-the-flock-2',
					'an-all-round-ministry',
					'the-soul-winner',
					'how-to-bring-men-to-christ'
				]
			},
			{
				title: 'Sermons to learn from',
				note: 'Collected sermons of the great preachers.',
				picks: [
					'selected-sermons-whitefield',
					'selected-sermons-edwards',
					'sermons-on-several-occasions',
					'revival-lectures',
					'till-he-come',
					'gleanings-among-the-sheaves',
					'unspoken-sermons'
				]
			},
			{
				title: 'For the pastor’s own soul',
				note: 'Prayer, humility and the hidden life.',
				picks: [
					'power-through-prayer',
					'prayer-and-praying-men',
					'ministry-of-intercession',
					'humility-2',
					'the-pursuit-of-god',
					'a-serious-call',
					'the-imitation-of-christ'
				]
			}
		],
		plans: ['praying-men', 'the-puritan-heart', 'key-teachings-four-teachers', 'send-the-fire', 'deeper-life-in-christ'],
		quote: 'hudson-taylor-6356623c',
		authors: [
			'charles-h-spurgeon',
			'richard-baxter',
			'george-whitefield',
			'jonathan-edwards',
			'john-chrysostom',
			'e-m-bounds',
			'charles-finney',
			'martyn-lloyd-jones'
		],
		series: [
			{
				title: 'Six sermons that shaped the church',
				note: 'Sermons preachers still learn from: one a week, read at home and talked through with your staff or elders.',
				picks: [
					'sinners-in-the-hands-of-an-angry-god',
					'the-method-of-grace',
					'salvation-by-faith',
					'free-grace',
					'justification-by-grace',
					'the-scripture-way-of-salvation',
					'grace-and-truth',
					'compel-them-to-come-in'
				]
			}
		],
		invite: {
			text: 'Free classics on preaching, prayer and the care of souls, and hundreds of sermons by the great preachers, on Ochorus. No account needed.',
			href: '/sermons'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Can I quote these sermons and books in my preaching?',
				a: 'Yes. The classic books and sermons are in the public domain, so you can quote them as freely as you like. The Ochorus Originals are new works; please contact us before reproducing them at length.'
			},
			{
				q: 'Can I find sermons on a particular passage?',
				a: 'Yes. Search by Scripture reference, or open the Scripture index, to see the sermons and books that take up a passage. Each sermon page also lists the passages it engages.'
			},
			{
				q: 'Is there anything for my congregation?',
				a: 'Yes. Reading plans, sermons with study questions and young-reader editions are all free for your whole church. The page for churches gathers them together.'
			}
		],
		closeHeading: 'Sit at the feet of the great preachers',
		closeBody: 'Start with a book for the study, or read how Spurgeon and Whitefield preached the text you are working on.'
	},
	{
		slug: 'small-groups',
		title: 'Free books for your small group or Bible study',
		lead: 'Choose a classic for the term and everyone in the group can read it, free, on their own phone. Prayer, holiness, grace and the life of faith, from Murray, Tozer, Brother Lawrence, Hannah Whitall Smith and many more.',
		seoTitle: 'Free Books for Small Groups and Bible Studies',
		seoDescription:
			'Free Christian classics, sermons and reading plans for small groups and Bible studies. Everyone reads the same book on their own phone, no account needed.',
		primary: { href: '#plans', label: 'Pick a plan for your group' },
		secondary: { href: '#series', label: 'Sermons with study questions' },
		pointsHeading: 'Why small groups use Ochorus',
		points: [
			{
				icon: 'users',
				title: 'Everyone can have the book',
				body: 'Every book is free, so nobody is left out for the price of a copy. Send one link to the group and everyone can start reading that evening.',
				link: { href: '/books', label: 'Browse the books' }
			},
			{
				icon: 'calendar',
				title: 'A pace the whole group can keep',
				body: 'Reading plans set out one short reading a day, so the group arrives at the meeting having read the same chapters.',
				link: { href: '/plans', label: 'See the reading plans' }
			},
			{
				icon: 'mic',
				title: 'Sermons that fit one evening',
				body: 'A sermon by Spurgeon, Moody or Wesley is short enough to read in the week and talk through in an hour, and many come with study questions.',
				link: { href: '/sermons', label: 'Read the sermons' }
			},
			{
				icon: 'tag',
				title: 'Find a book by its theme',
				body: 'Topics gather books and sermons on prayer, suffering, holiness, the Holy Spirit and more, so you can choose a study that meets the group where it is.',
				link: { href: '/topics', label: 'Browse the topics' }
			}
		],
		ideasHeading: 'Ways to use it in your group',
		ideas: [
			{
				title: 'A book a term',
				body: 'Pick one classic, read a chapter or two a week, and spend the meeting on what struck each person.'
			},
			{
				title: 'A sermon a week',
				body: 'Read one sermon before you meet and use its study questions to open the conversation.'
			},
			{
				title: 'Read together on a plan',
				body: 'Start a reading plan on the same day and talk through each week’s readings when you meet.'
			},
			{
				title: 'Meet the writers',
				body: 'Many writers have a full biography, so the group can hear the story behind a book before reading it.'
			}
		],
		shelves: [
			{
				title: 'Short books for a term',
				note: 'A chapter or two a week, and a good conversation every time.',
				picks: [
					'the-pursuit-of-god',
					'absolute-surrender',
					'the-practice-of-the-presence-of-god',
					'humility-2',
					'the-christians-secret-of-a-happy-life-4',
					'true-vine',
					'the-god-of-all-comfort'
				]
			},
			{
				title: 'For a group that wants to pray',
				note: 'Read about prayer together, then pray.',
				picks: [
					'school-of-prayer',
					'power-through-prayer',
					'prevailing-prayer',
					'ministry-of-intercession',
					'spurgeon-on-prayer',
					'the-inner-chamber',
					'waiting-on-god'
				]
			},
			{
				title: 'Lives to read together',
				note: 'True stories that give a group plenty to talk about.',
				picks: [
					'george-muller-of-bristol',
					'a-retrospect',
					'corrie-ten-boom-a-life',
					'amy-carmichael-a-life',
					'men-who-moved-heaven',
					'women-who-moved-heaven-2',
					'c-s-lewis-a-life'
				]
			}
		],
		plans: [
			'praying-men',
			'the-puritan-heart',
			'pursuit-of-holiness',
			'deeper-life-in-christ'
		],
		quote: 'john-wesley-6cc20b2f',
		authors: [
			'andrew-murray',
			'a-w-tozer',
			'brother-lawrence',
			'hannah-whitall-smith',
			'e-m-bounds',
			'george-muller',
			'john-wesley'
		],
		series: [
			PRAYER_SERIES,
			{
				title: 'Six weeks on grace',
				note: 'The heart of the gospel, from the great evangelical preachers: what grace is, and what it does.',
				picks: [
					'christ-crucified',
					'justification-by-grace',
					'the-method-of-grace',
					'salvation-by-faith',
					'the-almost-christian',
					'are-you-born-again',
					'free-grace',
					'grace-abounding'
				]
			}
		],
		invite: {
			text: 'Our group’s next book is free on Ochorus. Read it on your phone, with no sign-up, and we’ll talk it through when we meet.',
			href: '/books'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Does everyone in the group need an account?',
				a: 'No. Anyone can read without signing up. A free account is optional: it keeps a reader’s progress, notes and saved books in step across their devices.'
			},
			{
				q: 'Are there discussion questions?',
				a: 'Many sermons come with study questions and answers, drawn from the sermon itself. For books, a reading plan gives the group a shared pace, and the chapters are short enough to talk through.'
			},
			{
				q: 'Can we read it without a phone?',
				a: 'Yes. Ochorus works on any computer or tablet as well, and some books can be downloaded as free PDF and EPUB files from the book’s page.'
			}
		],
		closeHeading: 'Choose your group’s next book',
		closeBody: 'Start with a reading plan, or browse the library and pick a classic to read together.'
	},
	{
		slug: 'new-believers',
		title: 'Free books for new believers and those who disciple them',
		lead: 'Clear, warm first books, short reading plans and six weeks of sermons on the basics of the faith, free to read on any phone. Give one link to someone who has just come to Christ, or read alongside them.',
		seoTitle: 'Free Christian Books for New Believers',
		seoDescription:
			'Free first books for new Christians, short reading plans and six weeks of sermons on the basics, by Moody, Spurgeon, Ryle and Torrey. No account needed.',
		primary: { href: '#plans', label: 'Start with a reading plan' },
		secondary: { href: '#shelves', label: 'First books to read' },
		pointsHeading: 'Why it helps someone new to the faith',
		points: [
			{
				icon: 'book',
				title: 'Clear, warm first books',
				body: 'Moody’s The Way to God and Spurgeon’s All of Grace were written for people taking their first steps. They are short, plain and full of the gospel.',
				link: { href: '#shelves', label: 'See the first books' }
			},
			{
				icon: 'calendar',
				title: 'A plan for the first weeks',
				body: 'New to the Faith takes a beginner through five and a half weeks of short daily readings. Nobody has to wonder where to start.',
				link: { href: '#plans', label: 'See the plans' }
			},
			{
				icon: 'mic',
				title: 'Six weeks on the basics',
				body: 'Sermons on the new birth, forgiveness, assurance and growing in grace, each with study questions and answers to talk through together.',
				link: { href: '#series', label: 'See the six weeks' }
			},
			{
				icon: 'users',
				title: 'Read alongside them',
				body: 'Start a reading plan together and you are both on the same day’s reading. No accounts, and nothing about anyone is collected.',
				link: { href: '#plans', label: 'Start a reading group' }
			}
		],
		ideasHeading: 'Ways to use it in discipleship',
		ideas: [
			{
				title: 'One link, the week they believe',
				body: 'Send a new believer the New to the Faith page the same week: a first book, a short daily plan and plain answers, written to them. It costs nothing and they can start that night.'
			},
			{
				title: 'Read a plan side by side',
				body: 'Start a plan on the same day and meet once a week to talk about what you each read.'
			},
			{
				title: 'A course for new members',
				body: 'Use the six weeks of sermons as a short course for baptism or membership, one sermon and its questions a week.'
			},
			{
				title: 'Stories of changed lives',
				body: 'Bunyan, Augustine and Amanda Smith tell how they came to faith. A new Christian finds they are not the first to struggle.'
			}
		],
		shelves: [
			{
				title: 'First books',
				note: 'Short, plain and full of the gospel.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'how-to-succeed-in-the-christian-life',
					'the-fundamental-doctrines-of-the-christian-faith',
					'the-christians-secret-of-a-happy-life-4',
					'a-call-to-the-unconverted'
				]
			},
			{
				title: 'Lives that began again',
				note: 'How others came to faith, in their own words.',
				picks: [
					'grace-abounding',
					'confessions',
					'pilgrims-progress',
					'amanda-smith-autobiography',
					'finney-memoirs',
					'how-i-became-a-christian',
					'the-life-of-trust'
				]
			},
			{
				title: 'In simpler words',
				note: 'The same books, retold in plain language.',
				picks: [
					'the-way-to-god-teens',
					'all-of-grace-teens',
					'how-to-succeed-in-the-christian-life-teens',
					'pilgrims-progress-teens',
					'grace-abounding-teens',
					'confessions-teens',
					'the-practice-of-the-presence-of-god-teens'
				]
			}
		],
		plans: ['new-to-the-faith', 'grace-for-every-sinner', 'the-pilgrims-way', 'first-steps-for-teens', 'school-of-prayer-31-days'],
		quote: 'charles-h-spurgeon-b0f71ee3',
		authors: [
			'dwight-l-moody',
			'charles-h-spurgeon',
			'r-a-torrey',
			'j-c-ryle',
			'john-bunyan',
			'augustine-of-hippo',
			'andrew-murray'
		],
		series: [
			{
				title: 'Six weeks on the basics',
				note: 'The new birth, forgiveness, assurance and growth: one sermon a week, read at home and talked through together.',
				picks: [
					'are-you-born-again',
					'the-new-birth',
					'are-you-forgiven',
					'assurance-of-salvation',
					'faith-and-assurance',
					'how-to-grow-in-grace',
					'the-way-of-salvation-made-plain',
					'salvation-by-faith'
				]
			}
		],
		invite: {
			text: 'New to the faith? Ochorus has free first books and a short daily reading plan for your first weeks, on any phone. No account needed.',
			// The page written to the new believer themself ($lib/newFaith).
			href: '/new'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Where should someone new begin?',
				a: 'Most begin with The Way to God by D. L. Moody or All of Grace by C. H. Spurgeon, then the New to the Faith reading plan, one short reading a day.'
			},
			{
				q: 'Do they need an account?',
				a: 'No. Anyone can read without signing up. A free account is optional: it keeps their place, notes and saved books in step across devices.'
			},
			{
				q: 'Are these books hard to read?',
				a: 'Some of the classics use older English. Many are also published in editions for teens, which retell them in plain words that suit any adult.'
			}
		],
		closeHeading: 'Help someone take their first steps',
		closeBody: 'Send them a first book, or start a reading plan together this week.'
	},
	{
		slug: 'evangelism',
		title: 'Free books for evangelism and outreach',
		lead: 'Moody, Spurgeon, Torrey and Whitefield on bringing others to Christ, and the short, warm books they wrote to hand to a seeker, free to share by link, by QR code or as a printed PDF.',
		seoTitle: 'Free Christian Books for Evangelism and Outreach',
		seoDescription:
			'Free gospel books to give away and classics on evangelism by Moody, Spurgeon and Torrey, with PDFs to print and links to share. No account needed.',
		primary: { href: '#shelves', label: 'Books to give away' },
		secondary: { href: '#series', label: 'Six gospel sermons' },
		pointsHeading: 'Why outreach teams use Ochorus',
		points: [
			{
				icon: 'share',
				title: 'A book to give, for nothing',
				body: 'The Way to God and All of Grace were written for people who are not yet Christians. Share them by link, by QR code or in a message, and the reader needs no account.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'download',
				title: 'PDFs to print',
				body: 'Many books can be downloaded as free PDFs. If you would like to print copies to give away, please contact us first: Ochorus already prints and gives away books in East Africa.',
				link: { href: '#offline', label: 'See the downloads' }
			},
			{
				icon: 'book',
				title: 'Training for the team',
				body: 'Torrey’s How to Bring Men to Christ and Spurgeon’s The Soul-Winner are practical handbooks for personal evangelism, read by generations of evangelists.',
				link: { href: '#shelves', label: 'Books for the team' }
			},
			{
				icon: 'calendar',
				title: 'A next step for new believers',
				body: 'When someone comes to faith, give them the New to the Faith reading plan: one short reading a day for their first weeks.',
				link: { href: '#plans', label: 'See the plans' }
			}
		],
		ideasHeading: 'Ways to use it in outreach',
		ideas: [
			{
				title: 'A QR code on the table',
				body: 'Print the QR code for The Way to God on a card at your book table, outreach event or café night.'
			},
			{
				title: 'Train the team',
				body: 'Read How to Bring Men to Christ together before a mission, a chapter a week.'
			},
			{
				title: 'Follow up the same week',
				body: 'Send someone who showed interest a link to a book and a reading plan, so the conversation can carry on.'
			},
			{
				title: 'Pray first',
				body: 'Prepare with Send the Fire, a reading plan on praying for revival.'
			}
		],
		shelves: [
			{
				title: 'Books to give a seeker',
				note: 'Short, warm and written for those not yet in the faith.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'a-call-to-the-unconverted',
					'grace-abounding',
					'pilgrims-progress',
					'how-i-became-a-christian'
				]
			},
			{
				title: 'For the evangelist',
				note: 'Handbooks and lives of those who reached others.',
				picks: [
					'how-to-bring-men-to-christ',
					'the-soul-winner',
					'revival-lectures',
					'evangelization-of-the-world',
					'finney-memoirs',
					'selected-sermons-whitefield',
					'men-and-women-who-gave-everything-2'
				]
			},
			{
				title: 'In simpler words',
				note: 'Retellings to give to readers of any age.',
				picks: [
					'the-way-to-god-teens',
					'all-of-grace-teens',
					'pilgrims-progress-teens',
					'grace-abounding-teens',
					'how-to-succeed-in-the-christian-life-teens',
					'the-pursuit-of-god-teens',
					'confessions-teens'
				]
			}
		],
		plans: ['grace-for-every-sinner', 'new-to-the-faith', 'send-the-fire', 'the-pilgrims-way', 'everything-for-christ'],
		offline: {
			note: 'For a book table or a place with no signal. Download each book as a PDF to print or an EPUB for an e-reader, or save them all to this device. If you would like to print copies to give away, please contact us first.',
			picks: [
				'the-way-to-god',
				'all-of-grace',
				'around-the-wicket-gate',
				'a-call-to-the-unconverted',
				'how-to-bring-men-to-christ',
				'grace-abounding',
				'pilgrims-progress'
			]
		},
		quote: 'george-muller-dcfed640',
		authors: [
			'dwight-l-moody',
			'charles-h-spurgeon',
			'r-a-torrey',
			'george-whitefield',
			'charles-finney',
			'richard-baxter',
			'john-r-mott'
		],
		series: [
			{
				title: 'Six gospel sermons',
				note: 'Sermons that called people to Christ: one a week for your team to read, or to read with someone who is asking.',
				picks: [
					'compel-them-to-come-in',
					'the-way-of-salvation-made-plain',
					'one-word-gospel',
					'come-thou-into-the-ark',
					'the-sinners-friend',
					'the-right-kind-of-faith',
					'refuges-of-lies',
					'the-method-of-grace'
				]
			}
		],
		invite: {
			text: 'A free book that explains the good news of Jesus, on any phone, with no sign-up: The Way to God by D. L. Moody, on Ochorus.',
			href: '/books/the-way-to-god'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Can we print books to give away?',
				a: 'Many books can be downloaded as free PDF files. If you would like to print copies to give away, please contact us first; we would be glad to talk it through.'
			},
			{
				q: 'Does the person we share with need an account?',
				a: 'No. Anyone can open the link and read, with nothing to sign up for.'
			}
		],
		closeHeading: 'Give someone the good news to read',
		closeBody: 'Share a book by link or QR code, or train your team with the classics on evangelism.'
	},
	{
		slug: 'prayer-groups',
		title: 'Free classics for prayer groups and intercessors',
		lead: 'Andrew Murray, E. M. Bounds, George Müller, Praying Hyde and Spurgeon on prayer: the great books on prayer and the stories of answered prayer, free on any phone, with plans and sermons to pray through together.',
		seoTitle: 'Free Christian Books on Prayer for Prayer Groups',
		seoDescription:
			'Free classics on prayer by Andrew Murray, E. M. Bounds, George Müller and Spurgeon, with reading plans and sermons for prayer groups. No account needed.',
		primary: { href: '#plans', label: 'Pray through a plan together' },
		secondary: { href: '#series', label: 'Six weeks on prayer' },
		pointsHeading: 'Why prayer groups use Ochorus',
		points: [
			{
				icon: 'book',
				title: 'The great books on prayer',
				body: 'With Christ in the School of Prayer, Power Through Prayer, The Ministry of Intercession and A Short and Easy Method of Prayer, read by praying people for generations.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'sparkle',
				title: 'Stories of answered prayer',
				body: 'George Müller kept a record of answers to prayer for the orphans in his care. Praying Hyde, Men Who Moved Heaven and Women Who Moved Heaven tell more.',
				link: { href: '#shelves', label: 'Read the stories' }
			},
			{
				icon: 'calendar',
				title: 'A school of prayer in 31 days',
				body: 'Reading plans walk a group through Murray’s school of prayer and The Inner Chamber one short reading a day, so you come to the meeting already praying.',
				link: { href: '#plans', label: 'See the plans' }
			},
			{
				icon: 'mic',
				title: 'Six weeks on prayer',
				body: 'Six preachers on the life of prayer, one sermon a week, each with study questions and their answers.',
				link: { href: '#series', label: 'See the six weeks' }
			}
		],
		ideasHeading: 'Ways to use it in your prayer group',
		ideas: [
			{
				title: 'Read, then pray',
				body: 'Open the meeting with a short reading from the day’s plan, then pray out of it.'
			},
			{
				title: 'A month in the school of prayer',
				body: 'Take the 31-day School of Prayer plan together, a lesson a day, and meet weekly to share what you are learning.'
			},
			{
				title: 'Stories to stir faith',
				body: 'Read an answer to prayer from Müller or Praying Hyde aloud before you begin.'
			},
			{
				title: 'Before a season of prayer',
				body: 'Prepare a week of prayer or a revival meeting with Send the Fire, Finney and Bounds on praying for revival.'
			}
		],
		shelves: [
			{
				title: 'The classics of prayer',
				note: 'Books praying people have read for generations.',
				picks: [
					'school-of-prayer',
					'power-through-prayer',
					'necessity-of-prayer',
					'essentials-of-prayer',
					'purpose-in-prayer',
					'possibilities-of-prayer',
					'reality-of-prayer',
					'prevailing-prayer'
				]
			},
			{
				title: 'Answered prayer',
				note: 'True stories of men and women who prayed.',
				picks: [
					'answers-to-prayer',
					'john-hyde-a-life',
					'men-who-moved-heaven',
					'women-who-moved-heaven-2',
					'george-muller-of-bristol',
					'prayer-and-praying-men',
					'men-of-prayer-2'
				]
			},
			{
				title: 'The inner life of prayer',
				note: 'Prayer as communion with God.',
				picks: [
					'ministry-of-intercession',
					'a-short-and-easy-method-of-prayer',
					'the-practice-of-the-presence-of-god',
					'the-inner-chamber',
					'waiting-on-god',
					'the-lords-prayer',
					'spurgeon-on-prayer'
				]
			}
		],
		plans: ['school-of-prayer-31-days', 'school-of-prayer', 'the-inner-chamber-month', 'praying-men', 'send-the-fire', 'waiting-on-god-trust'],
		quote: 'e-m-bounds-49d3b925',
		authors: [
			'andrew-murray',
			'e-m-bounds',
			'george-muller',
			'charles-h-spurgeon',
			'jeanne-guyon',
			'brother-lawrence',
			'dwight-l-moody'
		],
		series: [PRAYER_SERIES],
		invite: {
			text: 'Our prayer group is reading the great books on prayer together on Ochorus: Murray, Bounds, Müller and Spurgeon, free on any phone with no sign-up.',
			href: '/plans'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Where should a prayer group begin?',
				a: 'Many begin with Andrew Murray’s With Christ in the School of Prayer, as a 31-day reading plan, or with E. M. Bounds’ Power Through Prayer.'
			},
			{
				q: 'Can we read the same thing on the same day?',
				a: 'Yes. Start a reading plan together and share the link: everyone who opens it is on the same day’s reading. Nobody needs an account.'
			}
		],
		closeHeading: 'Learn to pray with the great intercessors',
		closeBody: 'Start a plan on prayer together, or read one answer to prayer before your next meeting.'
	},
	{
		slug: 'womens-ministry',
		title: 'Free Christian classics for women’s ministry',
		lead: 'Amanda Smith, Hannah Whitall Smith, Catherine Booth, Amy Carmichael, Corrie ten Boom and Elisabeth Elliot: women who preached, wrote, prayed and gave their lives, with books, sermons and reading plans free on any phone.',
		seoTitle: 'Free Christian Books for Women’s Ministry',
		seoDescription:
			'Free Christian classics, sermons and reading plans for women’s ministry and Bible studies, by women of faith from Catherine Booth to Elisabeth Elliot.',
		primary: { href: '#plans', label: 'Choose a plan to read together' },
		secondary: { href: '#series', label: 'Six weeks with women who preached' },
		pointsHeading: 'Why women’s ministries use Ochorus',
		points: [
			{
				icon: 'heart',
				title: 'Women who lived it',
				body: 'Autobiographies and lives of women who preached, nursed, rescued children and survived the camps: Amanda Smith, Mary Slessor, Pandita Ramabai and Corrie ten Boom.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'calendar',
				title: 'Plans to read together',
				body: 'Women of Faith walks through the lives of godly women one reading a day, and Daughters of the King gives teenage girls three months of daily devotions.',
				link: { href: '#plans', label: 'See the plans' }
			},
			{
				icon: 'mic',
				title: 'Sermons by women',
				body: 'Catherine Booth, Corrie ten Boom and Elisabeth Elliot on faith, forgiveness and a quiet heart, each with study questions to talk through.',
				link: { href: '#series', label: 'See the six weeks' }
			},
			{
				icon: 'book',
				title: 'Free for every woman in the group',
				body: 'Nobody needs to buy a copy or make an account. Share one link and everyone can start reading that day.',
				link: { href: '/books', label: 'Browse the books' }
			}
		],
		ideasHeading: 'Ways to use it in your women’s ministry',
		ideas: [
			{
				title: 'A book for the term',
				body: 'Read The Christian’s Secret of a Happy Life or Clothed with Strength and Dignity together, a chapter a week.'
			},
			{
				title: 'A life a month',
				body: 'Read the life of one woman of faith each month and talk about what her story asks of you.'
			},
			{
				title: 'Mothers and daughters',
				body: 'Read Daughters of the King alongside a daughter or a young woman you mentor, the same day’s reading for each of you.'
			},
			{
				title: 'A study through a hard season',
				body: 'Turn to The God of All Comfort or the sermons of Corrie ten Boom when the group is carrying grief.'
			}
		],
		shelves: [
			{
				title: 'Women who wrote and preached',
				note: 'In their own words.',
				picks: [
					'the-christians-secret-of-a-happy-life-4',
					'amanda-smith-autobiography',
					'godliness',
					'a-brand-plucked-from-the-fire',
					'religious-experience-and-journal',
					'things-as-they-are',
					'revelations-of-divine-love',
					'the-god-of-all-comfort'
				]
			},
			{
				title: 'Lives of courage',
				note: 'Women who gave everything, told for today.',
				picks: [
					'women-who-moved-heaven-2',
					'corrie-ten-boom-a-life',
					'amy-carmichael-a-life',
					'mary-slessor-a-life',
					'pandita-ramabai-a-life',
					'elisabeth-elliot-a-life',
					'susanna-wesley-clarke'
				]
			},
			{
				title: 'For daily devotion',
				note: 'Short readings for every day.',
				picks: [
					'clothed-with-strength-and-dignity',
					'daughters-of-the-king-1',
					'daughters-of-the-king-2',
					'daughters-of-the-king-3',
					'a-short-and-easy-method-of-prayer',
					'prayer-the-pulse-of-life',
					'the-unselfishness-of-god'
				]
			}
		],
		plans: ['women-of-faith', 'daughters-of-the-king-three-months', 'waiting-on-god-trust', 'deeper-life-in-christ', 'school-of-prayer-31-days'],
		quote: 'amanda-berry-smith-d3999568',
		authors: [
			'amanda-berry-smith',
			'hannah-whitall-smith',
			'catherine-booth',
			'amy-carmichael',
			'corrie-ten-boom',
			'elisabeth-elliot',
			'julia-foote',
			'susanna-wesley'
		],
		series: [
			{
				title: 'Six weeks with women who preached',
				note: 'Catherine Booth, Corrie ten Boom and Elisabeth Elliot: one sermon a week, read at home and talked through together.',
				picks: [
					'women-that-make-a-difference',
					'i-keep-a-quiet-heart',
					'a-true-and-a-false-faith',
					'how-to-forgive',
					'the-greatest-of-these-is-love',
					'hearts-set-on-pilgrimage',
					'christ-lives-in-me',
					'how-to-find-rest'
				]
			}
		],
		invite: {
			text: 'Our women’s group is reading the lives and writings of women of faith on Ochorus: free books, sermons and reading plans on any phone, with no sign-up.',
			href: '/plans'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Do the women in our group need an account?',
				a: 'No. Anyone can read without signing up. A free account is optional: it keeps progress, notes and saved books in step across devices.'
			},
			{
				q: 'Is there something for teenage girls?',
				a: 'Yes. Daughters of the King is a three-month devotional for girls, and the lives of Amy Carmichael, Mary Slessor and Corrie ten Boom come in editions for teens and children.'
			}
		],
		closeHeading: 'Read with the women who went before',
		closeBody: 'Start a reading plan together, or choose one woman’s story to read this month.'
	},
	{
		slug: 'mens-ministry',
		title: 'Free Christian classics for men’s ministry',
		lead: 'Hudson Taylor, George Müller, C. T. Studd, David Livingstone and the praying men of revival: lives that call men to faith, prayer and courage, with books and reading plans free on any phone.',
		seoTitle: 'Free Christian Books for Men’s Ministry',
		seoDescription:
			'Free Christian classics, sermons and reading plans for men’s groups: lives of courage, books on prayer and holiness, and a three-month plan for young men.',
		primary: { href: '#plans', label: 'Choose a plan to read together' },
		secondary: { href: '#shelves', label: 'Books for men' },
		pointsHeading: 'Why men’s groups use Ochorus',
		points: [
			{
				icon: 'heart',
				title: 'Lives that call men higher',
				body: 'Studd gave away a fortune, Müller fed thousands of orphans by prayer, Livingstone crossed Africa and Watchman Nee died in prison. Their stories are told in full.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'calendar',
				title: 'A plan for the group',
				body: 'Praying Men, Everything for Christ and The Pursuit of Holiness give a group one short reading a day to talk about when you meet.',
				link: { href: '#plans', label: 'See the plans' }
			},
			{
				icon: 'users',
				title: 'For fathers and sons',
				body: 'Sons of the King gives young men three months of daily devotions, and many of the lives come in editions for teens.',
				link: { href: '/teens', label: 'See the teen editions' }
			},
			{
				icon: 'book',
				title: 'Free, with nothing to sign up for',
				body: 'Nobody needs to buy a copy or make an account. Share one link in the group chat and every man can start that night.',
				link: { href: '/books', label: 'Browse the books' }
			}
		],
		ideasHeading: 'Ways to use it in your men’s ministry',
		ideas: [
			{
				title: 'A breakfast book',
				body: 'Read a chapter of Rise Up, Men of God before each breakfast and talk it through over coffee.'
			},
			{
				title: 'A life a month',
				body: 'Read the life of one man of faith each month: what did he give up, and what did he gain?'
			},
			{
				title: 'Fathers and sons',
				body: 'Read Sons of the King alongside a son or a young man you mentor, the same reading each day.'
			},
			{
				title: 'Six weeks on faith',
				body: 'Read one sermon a week on faith that holds, and talk through its study questions.'
			}
		],
		shelves: [
			{
				title: 'For men',
				note: 'Books written to call men to Christ and to courage.',
				picks: [
					'rise-up-men-of-god-2',
					'men-who-moved-heaven',
					'men-of-prayer-2',
					'men-who-tended-the-flock-2',
					'prayer-and-praying-men',
					'mortification-of-sin',
					'orthodoxy'
				]
			},
			{
				title: 'Lives of courage',
				note: 'Men who gave everything, in their own words and in ours.',
				picks: [
					'a-retrospect',
					'the-life-of-trust',
					'c-t-studd-a-life',
					'david-livingstone-a-life',
					'john-hyde-a-life',
					'samuel-ajayi-crowther-a-life',
					'watchman-nee-a-life',
					'life-and-diary-of-david-brainerd'
				]
			},
			{
				title: 'For young men',
				note: 'Daily devotions and true stories for the next generation.',
				picks: [
					'sons-of-the-king-1',
					'sons-of-the-king-2',
					'sons-of-the-king-3',
					'c-t-studd-a-life-teens',
					'david-livingstone-a-life-teens',
					'mortification-of-sin-teens',
					'c-s-lewis-a-life-teens'
				]
			}
		],
		plans: ['praying-men', 'sons-of-the-king-three-months', 'everything-for-christ', 'pursuit-of-holiness', 'faith-in-the-fire'],
		quote: 'hudson-taylor-d8fd45a2',
		authors: [
			'hudson-taylor',
			'george-muller',
			'e-m-bounds',
			'john-owen',
			'david-brainerd',
			'c-s-lewis',
			'charles-h-spurgeon'
		],
		series: [
			{
				title: 'Six weeks on faith that holds',
				note: 'Simpson, Spurgeon, Tozer and Maclaren on faith under pressure: one sermon a week, read at home and talked through together.',
				picks: [
					'jephthah-or-the-faith-that-leads-to-faithfulness',
					'the-school-of-faith',
					'the-power-of-feeble-faith',
					'faith',
					'the-hidden-life-of-faith',
					'the-possibilities-of-faith',
					'working-out-our-own-salvation',
					'under-the-shepherds-care'
				]
			}
		],
		invite: {
			text: 'Our men’s group is reading the great Christian classics together on Ochorus: free books and reading plans on any phone, with no sign-up.',
			href: '/plans'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Do the men in our group need an account?',
				a: 'No. Anyone can read without signing up. A free account is optional: it keeps progress, notes and saved books in step across devices.'
			},
			{
				q: 'Is there something for teenage boys?',
				a: 'Yes. Sons of the King is a three-month devotional for young men, and the lives of C. T. Studd, David Livingstone and C. S. Lewis come in editions for teens.'
			}
		],
		closeHeading: 'Read with the men who went before',
		closeBody: 'Start a reading plan together, or choose one man’s story to read this month.'
	},
	{
		slug: 'youth',
		title: 'Free books your teenagers will actually read',
		lead: 'The great classics retold for teens, true stories of people who met God before they were grown, and thirty-day devotionals written for young people. Free on their own phone, with no ads and no account needed.',
		seoTitle: 'Free Christian Books for Youth Ministries',
		seoDescription:
			'Free Christian books for youth groups and teens: classics retold, true stories of faith and thirty-day devotionals. On any phone, no ads, no account needed.',
		primary: { href: '/teens', label: 'Books for teens' },
		secondary: { href: '#plans', label: 'Plans for your group' },
		pointsHeading: 'Why youth ministries use Ochorus',
		points: [
			{
				icon: 'layers',
				title: 'Classics in words teens read',
				body: 'The Pilgrim’s Progress, All of Grace and others, retold for teenagers without losing what they say. Each one links to the full original for when they want more.',
				link: { href: '/teens', label: 'See the teens editions' }
			},
			{
				icon: 'heart',
				title: 'True stories worth telling',
				body: 'C. S. Lewis, Corrie ten Boom, Elisabeth Elliot, Watchman Nee and others, told for teens: real people who trusted God when it cost them.',
				link: { href: '/teens', label: 'Meet them' }
			},
			{
				icon: 'calendar',
				title: 'Thirty days with God',
				body: 'Devotionals like Anchored and Rooted give a teenager a few minutes a day for a month, and reading plans keep a whole group on the same page.',
				link: { href: '/plans', label: 'See the reading plans' }
			},
			{
				icon: 'download',
				title: 'On their phone, even offline',
				body: 'Everything works on a phone with no sign-up, and a saved book keeps reading without a signal, for the bus, the walk or the drive home from camp.'
			}
		],
		ideasHeading: 'Ways to use it in your youth ministry',
		ideas: [
			{
				title: 'A thirty-day challenge',
				body: 'Start the group on the same devotional after a retreat or camp, and check in each week on how it is going.'
			},
			{
				title: 'A book for the term',
				body: 'Read a teens edition together, a chapter or two a week, and spend youth group on the questions it raises.'
			},
			{
				title: 'Heroes night',
				body: 'Tell one true story of faith each week, then point the group to the full biography to read at home.'
			},
			{
				title: 'Something to hand a new believer',
				body: 'Send a young person who has just come to faith a link to All of Grace for teens and a short reading plan.'
			}
		],
		shelves: [
			{
				title: 'Classics retold for teens',
				note: 'The great books in words teenagers read, each linked to the full original.',
				picks: [
					'pilgrims-progress-teens',
					'all-of-grace-teens',
					'absolute-surrender-teens',
					'the-pursuit-of-god-teens',
					'confessions-teens',
					'the-imitation-of-christ-teens',
					'grace-abounding-teens'
				]
			},
			{
				title: 'True stories',
				note: 'Real people who trusted God when it cost them.',
				picks: [
					'c-s-lewis-a-life-teens',
					'corrie-ten-boom-a-life-teens',
					'elisabeth-elliot-a-life-teens',
					'watchman-nee-a-life-teens',
					'they-were-young-1',
					'david-livingstone-a-life-teens',
					'mary-slessor-a-life-teens'
				]
			},
			{
				title: 'Thirty days with God',
				note: 'A few minutes a day for a month, on their own phone.',
				picks: [
					'anchored-1',
					'rooted-1',
					'daughters-of-the-king-1',
					'sons-of-the-king-1',
					'real-questions-1',
					'anchored-2',
					'growing-in-wisdom'
				]
			}
		],
		plans: [
			'first-steps-for-teens',
			'anchored-two-months',
			'they-were-young-two-weeks',
			'rooted-three-months-books-1-3'
		],
		quote: 'john-wesley-9a985cd4',
		authors: [
			'c-s-lewis',
			'corrie-ten-boom',
			'elisabeth-elliot',
			'watchman-nee',
			'amy-carmichael',
			'c-t-studd',
			'david-livingstone'
		],
		invite: {
			text: 'Free Christian books for teens on Ochorus: true stories, the classics retold and thirty-day devotionals. No ads and no sign-up.',
			href: '/teens'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Do teens need to sign up?',
				a: 'No. Anyone can read without an account. A free account is optional: it keeps reading progress, notes and saved books in step across devices.'
			},
			{
				q: 'What ages are the teens books for?',
				a: 'The teens editions are written for older children and teenagers. For younger members, the books for young readers retell the same classics more simply.'
			},
			{
				q: 'Is it safe to send teenagers to?',
				a: 'Ochorus has no ads and nothing to buy. It is a library of Christian books, and nothing else competes for their attention.'
			}
		],
		closeHeading: 'Give your group something good to read',
		closeBody: 'Start with the books for teens, or pick a reading plan to go through together.'
	},
	{
		slug: 'campus',
		title: 'Free Christian classics for campus ministries and students',
		lead: 'Pascal, Chesterton, Augustine and C. S. Lewis on faith and reason, and the students who changed the world: the Cambridge Seven, John R. Mott and the Student Volunteer Movement. Free on any phone, with nothing to buy for a student budget.',
		seoTitle: 'Free Christian Books for Students and Campus Ministries',
		seoDescription:
			'Free Christian classics for students and campus ministries: Pascal, Chesterton, Augustine and C. S. Lewis on faith and reason, and reading plans.',
		primary: { href: '#shelves', label: 'Books for big questions' },
		secondary: { href: '#plans', label: 'Read through the term' },
		pointsHeading: 'Why campus ministries use Ochorus',
		points: [
			{
				icon: 'search',
				title: 'Faith that thinks',
				body: 'Pascal’s Pensées, Chesterton’s Orthodoxy and The Everlasting Man, and Augustine’s Confessions take the hard questions seriously.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'globe',
				title: 'Students who changed the world',
				body: 'C. T. Studd left Cambridge for China, David Brainerd left Yale for the frontier, and John R. Mott led the Student Volunteer Movement. Their stories are here.',
				link: { href: '#shelves', label: 'Read their stories' }
			},
			{
				icon: 'calendar',
				title: 'A plan for the term',
				body: 'Reading plans give a student group one short reading a day: on the Puritans, on holiness, or on four great teachers of the faith.',
				link: { href: '#plans', label: 'See the plans' }
			},
			{
				icon: 'book',
				title: 'Free for every student',
				body: 'Nothing to buy and no account needed. Share one link in the group chat and everyone can read that night.',
				link: { href: '/books', label: 'Browse the books' }
			}
		],
		ideasHeading: 'Ways to use it on campus',
		ideas: [
			{
				title: 'A book club for skeptics',
				body: 'Read Orthodoxy or the Pensées with friends who are asking whether Christianity is true.'
			},
			{
				title: 'A term’s reading plan',
				body: 'Start a plan at the beginning of term and meet weekly to talk about what you read.'
			},
			{
				title: 'Mission week',
				body: 'Read The Evangelization of the World in This Generation, Mott’s call to students, before a mission week.'
			},
			{
				title: 'For the long vacation',
				body: 'Give each student a classic to read over the summer, and a reading plan to keep them going.'
			}
		],
		shelves: [
			{
				title: 'Faith and reason',
				note: 'Books for the big questions.',
				picks: [
					'orthodoxy',
					'pensees',
					'the-everlasting-man',
					'confessions',
					'heretics',
					'freedom-of-the-will',
					'on-the-incarnation'
				]
			},
			{
				title: 'Students who changed the world',
				note: 'Lives begun on campus and given away.',
				picks: [
					'evangelization-of-the-world',
					'c-t-studd-a-life',
					'life-and-diary-of-david-brainerd',
					'c-s-lewis-a-life',
					'key-teachings-of-c-s-lewis',
					'key-teachings-of-dietrich-bonhoeffer',
					'john-hyde-a-life'
				]
			},
			{
				title: 'For the inner life',
				note: 'Classics for the student who wants to grow.',
				picks: [
					'the-pursuit-of-god',
					'a-serious-call',
					'mortification-of-sin',
					'the-imitation-of-christ',
					'the-practice-of-the-presence-of-god',
					'religious-affections',
					'paradise-lost'
				]
			}
		],
		plans: ['everything-for-christ', 'the-puritan-heart', 'pursuit-of-holiness', 'key-teachings-four-teachers', 'voices-of-the-early-church'],
		quote: 'jonathan-edwards-2591b226',
		authors: [
			'c-s-lewis',
			'g-k-chesterton',
			'blaise-pascal',
			'augustine-of-hippo',
			'john-r-mott',
			'jonathan-edwards',
			'dietrich-bonhoeffer'
		],
		series: [
			{
				title: 'Six weeks of big questions',
				note: 'Sin, the cross, salvation and grace: one sermon a week for a student group, with questions to argue over.',
				picks: [
					'the-cross-is-a-radical-thing',
					'so-great-salvation',
					'sinners-in-the-hands-of-an-angry-god',
					'god-will-have-all-men-to-be-saved',
					'the-meaning-of-the-cross',
					'grace-and-truth',
					'full-salvation',
					'free-grace'
				]
			}
		],
		invite: {
			text: 'Our student group is reading the great Christian classics together on Ochorus: Pascal, Chesterton, Augustine and more, free on any phone with no sign-up.',
			href: '/plans'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Can students cite these books in essays?',
				a: 'Yes. The classic texts are in the public domain and can be quoted freely, and each book page names its author.'
			},
			{
				q: 'Do students need an account?',
				a: 'No. Anyone can read without signing up. A free account is optional: it keeps notes and progress in step across a phone and a laptop.'
			}
		],
		closeHeading: 'Bring the classics to campus',
		closeBody: 'Start a reading plan with your group, or hand a friend a book for the big questions.'
	},
	{
		slug: 'missionaries',
		title: 'Christian classics to share, free, in the languages you serve',
		lead: 'A free library you can hand to anyone with a link: no payment, no sign-up. The great classics, sermons and missionary biographies, many published as full editions in other languages.',
		seoTitle: 'Free Christian Books for Missionaries',
		seoDescription:
			'Free Christian classics, sermons and missionary biographies to share with the people you serve, with full editions in several languages. No payment or sign-up.',
		primary: { href: '#offline', label: 'Download books for offline' },
		secondary: { href: '/biographies', label: 'Missionary lives' },
		pointsHeading: 'Why missionaries use Ochorus',
		points: [
			{
				icon: 'share',
				title: 'Free to share with anyone',
				body: 'Every book and sermon is free, with no account needed, so a new believer can be sent a link and start reading straight away.',
				link: { href: '/books', label: 'Browse the books' }
			},
			{
				icon: 'globe',
				title: 'Full editions in other languages',
				body: `Books are published as full editions in ${listOf(OTHER_LANGUAGES, 'and')} as well as English, with more languages on the way, so people can read in their own language.`,
				link: { href: '#languages', label: 'See what each language has' }
			},
			{
				icon: 'compass',
				title: 'The lives of those who went before',
				body: 'Hudson Taylor, David Brainerd, Amy Carmichael, George Müller, Samuel Ajayi Crowther and others, in their own words and in biographies.',
				link: { href: '/biographies', label: 'Read the biographies' }
			},
			{
				icon: 'calendar',
				title: 'A path for new believers',
				body: 'Reading plans take a new Christian through a book one short reading a day, and clear books like The Way to God make a good first step.',
				link: { href: '/plans', label: 'See the reading plans' }
			}
		],
		ideasHeading: 'Ways to use it in your mission',
		ideas: [
			{
				title: 'Discipleship by link',
				body: 'Send each new believer the same short reading plan, and talk through what they read when you meet.'
			},
			{
				title: 'Training local leaders',
				body: 'Read Baxter’s The Reformed Pastor or Torrey’s How to Bring Men to Christ with the people you are training.'
			},
			{
				title: 'Strength for the long haul',
				body: 'When the work is hard, read the journals and letters of those who served before you.'
			},
			{
				title: 'Supporters at home',
				body: 'Point your praying friends to the same missionary biographies that shaped your own calling.'
			}
		],
		shelves: [
			{
				title: 'Lives that sent people out',
				note: 'The journals and lives of those who went before you.',
				picks: [
					'a-retrospect',
					'life-and-diary-of-david-brainerd',
					'things-as-they-are',
					'george-muller-of-bristol',
					'journal-of-an-expedition-up-the-niger',
					'amy-carmichael-a-life',
					'david-livingstone-a-life'
				]
			},
			{
				title: 'For training local leaders',
				note: 'Books to read with the people you are raising up.',
				picks: [
					'how-to-bring-men-to-christ',
					'the-reformed-pastor',
					'the-fundamental-doctrines-of-the-christian-faith',
					'how-to-succeed-in-the-christian-life',
					'evangelization-of-the-world',
					'separation-and-service',
					'men-who-tended-the-flock-2'
				]
			},
			{
				title: 'For new believers',
				note: 'Clear, warm first books to hand someone who has just believed.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'pilgrims-progress',
					'a-call-to-the-unconverted',
					'the-pursuit-of-god',
					'absolute-surrender'
				]
			}
		],
		plans: [
			'new-to-the-faith',
			'grace-for-every-sinner',
			'everything-for-christ',
			'waiting-on-god-trust'
		],
		offline: {
			note: 'Books to carry where the signal does not reach. Save them all to this device to read in the app with no connection, or take each one as a PDF to print or an EPUB for an e-reader.',
			picks: [
				'the-way-to-god',
				'all-of-grace',
				'around-the-wicket-gate',
				'how-to-succeed-in-the-christian-life',
				'the-fundamental-doctrines-of-the-christian-faith',
				'how-to-bring-men-to-christ',
				'pilgrims-progress',
				'a-retrospect'
			]
		},
		quote: 'hudson-taylor-f8d18af3',
		authors: [
			'hudson-taylor',
			'david-brainerd',
			'amy-carmichael',
			'george-muller',
			'samuel-ajayi-crowther',
			'john-r-mott',
			'mary-slessor'
		],
		languages: true,
		invite: {
			text: 'Free Christian classics to read on any phone, in several languages, with nothing to pay and no sign-up: Ochorus.',
			href: '/books'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Do the people I serve need an account?',
				a: 'No. Anyone with the link can read, with nothing to pay and no sign-up. A free account is optional and only keeps a reader’s progress and notes in step across devices.'
			},
			{
				q: 'Which languages are available?',
				a: `Besides English, books are published in ${listOf(OTHER_LANGUAGES, 'and')}. Each language has its own editions, so the shelf in each language shows only what has been published in it.`
			},
			{
				q: 'Can we read without an internet connection?',
				a: 'Yes. The offline pack on this page saves a set of books to your device in one step, and Download on any book’s page saves that book. Many books can also be downloaded as free PDF and EPUB files, to print or to read on an e-reader.'
			},
			{
				q: 'Can we request a book in a language we serve?',
				a: 'Please contact us. We would be glad to hear which books and languages would help your work most.'
			}
		],
		closeHeading: 'Share the classics with the people you serve',
		closeBody: 'Browse the library, or start with the lives of the missionaries who went before you.'
	},
	{
		slug: 'african-churches',
		title: 'Free Christian classics for churches in Africa',
		lead: 'Augustine, Athanasius, Cyprian and Antony were Africans. So were Samuel Ajayi Crowther and the brothers and sisters of the East African Revival. Their books, and the great classics in English, Swahili and Luganda, free on any phone.',
		seoTitle: 'Free Christian Books for Churches in Africa',
		seoDescription:
			'Free Christian classics for African churches: the African church fathers, the East African Revival and Samuel Ajayi Crowther, in English, Swahili and Luganda.',
		primary: { href: '#languages', label: 'Read in your language' },
		secondary: { href: '#shelves', label: 'Africa’s own story' },
		pointsHeading: 'Why African churches use Ochorus',
		points: [
			{
				icon: 'globe',
				title: 'In the languages your people speak',
				body: `Full editions in ${listOf(OTHER_LANGUAGES, 'and')} as well as English, with more languages on the way.`,
				link: { href: '#languages', label: 'See each language' }
			},
			{
				icon: 'flame',
				title: 'The East African Revival',
				body: 'Tukutendereza and A Hidden Fire tell the story of the Balokole revival that began in Uganda in 1929 and spread through six countries.',
				link: { href: '/topics', label: 'Browse the topics' }
			},
			{
				icon: 'book',
				title: 'Africa’s church fathers',
				body: 'Augustine of Hippo, Athanasius of Alexandria, Cyprian of Carthage and Antony of Egypt shaped the faith of the whole church. Their books are here in full.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'heart',
				title: 'Free, and printed too',
				body: 'Every book is free to read with no account. Ochorus also prints books and gives them away at pastors’ conferences and in churches, schools and prisons across East Africa.',
				link: { href: '/about', label: 'About the work' }
			}
		],
		ideasHeading: 'Ways to use it in your church',
		ideas: [
			{
				title: 'Read in Swahili or Luganda',
				body: 'Point each member to the library in their own language: the whole site reads in it.'
			},
			{
				title: 'Tell the revival story',
				body: 'Read Tukutendereza with your fellowship and ask what that revival asks of you today.'
			},
			{
				title: 'Africa’s fathers for students',
				body: 'Give Bible-school students Augustine’s Confessions and Athanasius On the Incarnation, written on African soil.'
			},
			{
				title: 'Heroes for children',
				body: 'Read the life of Samuel Ajayi Crowther with children: the boy from Osogun who became a bishop.'
			}
		],
		shelves: [
			{
				title: 'The church in Africa',
				note: 'Revival, mission, and the first African Anglican bishop.',
				picks: [
					'tukutendereza',
					'a-hidden-fire',
					'samuel-ajayi-crowther-a-life',
					'journal-of-an-expedition-up-the-niger',
					'mary-slessor-a-life',
					'amanda-smith-autobiography',
					'david-livingstone-a-life'
				]
			},
			{
				title: 'Africa’s church fathers',
				note: 'From Hippo, Alexandria, Carthage and the Egyptian desert.',
				picks: [
					'confessions',
					'on-the-incarnation',
					'life-of-antony',
					'treatises-of-cyprian',
					'enchiridion',
					'key-teachings-of-augustine-of-hippo',
					'key-teachings-of-athanasius-of-alexandria'
				]
			},
			{
				title: 'For children and teens',
				note: 'The same lives, told for young readers.',
				picks: [
					'samuel-ajayi-crowther-a-life-children',
					'samuel-ajayi-crowther-a-life-teens',
					'mary-slessor-a-life-children',
					'mary-slessor-a-life-teens',
					'life-of-antony-teens',
					'confessions-teens',
					'david-livingstone-a-life-teens'
				]
			}
		],
		plans: ['family-devotions-boy-from-osogun', 'voices-of-the-early-church', 'grace-for-every-sinner', 'new-to-the-faith', 'faith-in-the-fire'],
		quote: 'augustine-of-hippo-71005631',
		authors: [
			'augustine-of-hippo',
			'athanasius-of-alexandria',
			'cyprian-of-carthage',
			'samuel-ajayi-crowther',
			'simeon-nsibambi',
			'mary-slessor',
			'amanda-berry-smith'
		],
		languages: true,
		invite: {
			text: 'Free Christian classics in English, Swahili and Luganda, from Augustine to the East African Revival, on Ochorus. No account needed.',
			href: '/books'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Which African languages are there?',
				a: `Books are published as full editions in ${listOf(OTHER_LANGUAGES, 'and')} as well as English, and more languages are on the way. Each language has its own library.`
			},
			{
				q: 'Can we get printed books?',
				a: 'Ochorus prints books and gives them away at pastors’ conferences and in churches, schools and prisons across East Africa. If your church would like to take part, please contact us.'
			}
		],
		closeHeading: 'Africa’s story, in Africa’s languages',
		closeBody: 'Open the library in your language, or start with the story of the East African Revival.'
	},
	{
		slug: 'chaplains',
		title: 'Free Christian classics for prison, hospital and military chaplains',
		lead: 'Books and sermons for people facing confinement, illness, grief and danger, free to read with no account needed. Bunyan wrote in prison; Corrie ten Boom survived a concentration camp; Hannah Whitall Smith wrote of the God of all comfort.',
		seoTitle: 'Free Christian Books for Chaplains',
		seoDescription:
			'Free Christian classics and sermons for prison, hospital and military chaplains: books for suffering, grief and hope, with simpler editions. No account needed.',
		primary: { href: '#offline', label: 'Get the offline pack' },
		secondary: { href: '/sermons', label: 'Short sermons' },
		pointsHeading: 'Why chaplains use Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Free, with nothing to sign up for',
				body: 'Every book and sermon is free to read with no account, so it can be offered to anyone without a budget, a form or a login.',
				link: { href: '/books', label: 'Browse the books' }
			},
			{
				icon: 'heart',
				title: 'Written from the hard places',
				body: 'Classics written in prison, in sickness and under persecution: The Pilgrim’s Progress, Grace Abounding, the letters of Ignatius and the life of Corrie ten Boom.',
				link: { href: '/topics', label: 'Browse by topic' }
			},
			{
				icon: 'mic',
				title: 'A sermon for one visit',
				body: 'Short sermons by Spurgeon, Moody and others can be read in a single visit to a ward or a cell, and many come with study questions.',
				link: { href: '/sermons', label: 'Read the sermons' }
			},
			{
				icon: 'layers',
				title: 'Simpler words when they help',
				body: 'Many classics are retold in plain language in editions for young readers and teens, which suit adults who find the originals hard going.',
				link: { href: '/young-readers', label: 'See the simpler editions' }
			}
		],
		ideasHeading: 'Ways to use it in your chaplaincy',
		ideas: [
			{
				title: 'A book for the long days',
				body: 'Give someone facing a long stay a link to a single book and a reading plan to work through, one short reading a day.'
			},
			{
				title: 'A study group',
				body: 'Read a sermon together each week and talk through its questions.'
			},
			{
				title: 'Words for grief and fear',
				body: 'Turn to The God of All Comfort, All Things for Good or The Bruised Reed for those who are suffering.'
			},
			{
				title: 'Promises for each day',
				body: 'Spurgeon’s Cheque Book of the Bank of Faith gives one promise of Scripture for every day of the year.'
			}
		],
		shelves: [
			{
				title: 'For suffering and grief',
				note: 'Comfort for the long nights.',
				picks: [
					'the-god-of-all-comfort',
					'all-things-for-good',
					'the-bruised-reed',
					'he-holds-my-tomorrows',
					'cheque-book',
					'revelations-of-divine-love',
					'the-unselfishness-of-god'
				]
			},
			{
				title: 'Written from hard places',
				note: 'Books written in prison, in sickness and under persecution.',
				picks: [
					'pilgrims-progress',
					'grace-abounding',
					'corrie-ten-boom-a-life',
					'epistles-of-ignatius',
					'foxes-book-of-martyrs',
					'watchman-nee-a-life',
					'life-and-diary-of-david-brainerd'
				]
			},
			{
				title: 'In simpler words',
				note: 'Retellings that suit any adult who finds the originals hard going.',
				picks: [
					'pilgrims-progress-words-of-one-syllable',
					'all-of-grace-teens',
					'pilgrims-progress-teens',
					'the-practice-of-the-presence-of-god-teens',
					'corrie-ten-boom-a-life-teens',
					'grace-abounding-teens',
					'the-life-of-trust-teens'
				]
			}
		],
		plans: [
			'faith-in-the-fire',
			'grace-for-every-sinner',
			'the-pilgrims-way',
			'waiting-on-god-trust'
		],
		offline: {
			note: 'For a ward, a cell or a ship with no connection. Save them all to this device to read in the app, or download each one as a PDF to print or an EPUB for an e-reader. If you would like to print copies to give away, please contact us first.',
			picks: [
				'he-holds-my-tomorrows',
				'all-things-for-good',
				'the-bruised-reed',
				'pilgrims-progress',
				'cheque-book',
				'all-of-grace',
				'grace-abounding',
				'corrie-ten-boom-a-life'
			]
		},
		quote: 'charles-h-spurgeon-116882b5',
		authors: [
			'john-bunyan',
			'corrie-ten-boom',
			'hannah-whitall-smith',
			'richard-sibbes',
			'thomas-watson',
			'ignatius-of-antioch',
			'dietrich-bonhoeffer'
		],
		invite: {
			text: 'Free Christian books and short sermons for hard days, on Ochorus. No account needed: just open the link and read.',
			href: '/books'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Does the reader need an account?',
				a: 'No. Anyone can read without signing up, with nothing to fill in. A free account is optional and only keeps progress and notes in step across devices.'
			},
			{
				q: 'What about people with no internet access?',
				a: 'The offline pack on this page has books you can download as free PDF and EPUB files, or save to your own device in one step to read in the app with no connection. If you would like to print books for a prison, hospital or base, please contact us first.'
			},
			{
				q: 'Is there anything for people who struggle to read?',
				a: 'Yes. The editions for young readers and teens retell many classics in simpler words, and any chapter can be set in larger type with more space between the lines.'
			}
		],
		closeHeading: 'Bring the classics to the people you serve',
		closeBody: 'Browse the library, or start with a short sermon you can read in one visit.'
	},
	{
		slug: 'prison-ministry',
		title: 'Books of hope for prison ministry',
		lead: 'Bunyan wrote The Pilgrim’s Progress in a prison cell. Ignatius wrote his letters on the way to execution, and Corrie ten Boom survived a concentration camp. Their books, free to read and to download as PDFs, for the volunteers, chaplains and families who carry hope inside.',
		seoTitle: 'Free Christian Books for Prison Ministry',
		seoDescription:
			'Free Christian classics for prison ministry: books written behind bars, plain-language editions and PDFs to download. No account needed.',
		primary: { href: '#offline', label: 'Get the books to download' },
		secondary: { href: '#series', label: 'A six-week study' },
		pointsHeading: 'Why prison ministries use Ochorus',
		points: [
			{
				icon: 'download',
				title: 'Free to download',
				body: 'Many books can be downloaded as free PDF and EPUB files, for a facility with no internet. If you would like to print copies to give away, please contact us first.',
				link: { href: '#offline', label: 'See the downloads' }
			},
			{
				icon: 'heart',
				title: 'Written by people who knew prison',
				body: 'Bunyan, Ignatius, Watchman Nee, Dietrich Bonhoeffer and Corrie ten Boom all wrote or suffered behind bars. Their words carry weight with readers who are there now.',
				link: { href: '#shelves', label: 'See the books' }
			},
			{
				icon: 'mic',
				title: 'A study for a weekly visit',
				body: 'Six sermons on forgiveness, a fresh start and the dying thief, each with study questions and answers, short enough to read and discuss in one visit.',
				link: { href: '#series', label: 'See the six weeks' }
			},
			{
				icon: 'layers',
				title: 'Plain words for every reader',
				body: 'Many classics are retold in simpler language, and The Pilgrim’s Progress even comes in words of one syllable, for readers who find the originals hard going.',
				link: { href: '/young-readers', label: 'See the simpler editions' }
			}
		],
		ideasHeading: 'Ways to use it in your prison ministry',
		ideas: [
			{
				title: 'A weekly Bible study',
				body: 'Read one of the six sermons together each week and talk through its questions.'
			},
			{
				title: 'A book to leave behind',
				body: 'Download a book as a PDF to print for someone inside, if the facility allows it. Please contact us first if you plan to print copies to give away.'
			},
			{
				title: 'For families on the outside',
				body: 'Send the same book to a family member, so they can read it alongside the one they visit.'
			},
			{
				title: 'After release',
				body: 'Give a link to a reading plan for the first weeks outside. It costs nothing and works on any phone.'
			}
		],
		shelves: [
			{
				title: 'Written behind bars',
				note: 'Books written in prison, or by those who suffered there.',
				picks: [
					'pilgrims-progress',
					'grace-abounding',
					'epistles-of-ignatius',
					'corrie-ten-boom-a-life',
					'watchman-nee-a-life',
					'key-teachings-of-dietrich-bonhoeffer',
					'foxes-book-of-martyrs'
				]
			},
			{
				title: 'A fresh start',
				note: 'Grace for the worst of sinners, and a way to begin again.',
				picks: [
					'the-way-to-god',
					'all-of-grace',
					'around-the-wicket-gate',
					'a-call-to-the-unconverted',
					'the-bruised-reed',
					'cheque-book',
					'how-to-succeed-in-the-christian-life'
				]
			},
			{
				title: 'In plain words',
				note: 'Retellings for readers who find the originals hard going.',
				picks: [
					'pilgrims-progress-words-of-one-syllable',
					'pilgrims-progress-teens',
					'all-of-grace-teens',
					'the-way-to-god-teens',
					'grace-abounding-teens',
					'corrie-ten-boom-a-life-teens',
					'the-bruised-reed-teens'
				]
			}
		],
		plans: ['grace-for-every-sinner', 'new-to-the-faith', 'the-pilgrims-way', 'faith-in-the-fire', 'waiting-on-god-trust'],
		offline: {
			note: 'For a facility with no internet. Download each book as a PDF to print or an EPUB for an e-reader, or save them all to this device to read in the app. If you would like to print copies to give away, please contact us first.',
			picks: [
				'pilgrims-progress',
				'grace-abounding',
				'all-of-grace',
				'the-way-to-god',
				'the-bruised-reed',
				'cheque-book',
				'corrie-ten-boom-a-life',
				'he-holds-my-tomorrows'
			]
		},
		quote: 'george-muller-7716c8c8',
		authors: [
			'john-bunyan',
			'corrie-ten-boom',
			'watchman-nee',
			'dietrich-bonhoeffer',
			'ignatius-of-antioch',
			'charles-h-spurgeon',
			'dwight-l-moody'
		],
		series: [
			{
				title: 'Six weeks of hope',
				note: 'Forgiveness, a fresh start and the thief on the cross: one sermon a week, short enough to read and discuss in a single visit.',
				picks: [
					'the-dying-thief',
					'lord-remember-me',
					'the-sinners-friend',
					'are-you-forgiven',
					'how-to-forgive',
					'every-mans-need-of-a-refuge',
					'come-unto-him',
					'rest'
				]
			}
		],
		invite: {
			text: 'Free Christian books of hope, many written behind bars, on Ochorus. Read online or download them as PDFs. No account needed.',
			href: '/books'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Can we print books for people in prison?',
				a: 'Many books can be downloaded as free PDF files from this page or the book’s page. If you would like to print copies to give away, please contact us first. Ochorus already prints books and gives them away in prisons in East Africa, and we would be glad to talk it through.'
			},
			{
				q: 'What about readers who struggle with older English?',
				a: 'Many classics come in editions that retell them in plain words, and The Pilgrim’s Progress comes in words of one syllable. Online, any chapter can also be set in larger type with more space between the lines.'
			},
			{
				q: 'Is there a page for prison chaplains?',
				a: 'Yes. The page for chaplains covers prison, hospital and military chaplaincy together, with books for suffering and grief.'
			}
		],
		closeHeading: 'Carry hope inside',
		closeBody: 'Download a book to print, or start the six-week study on your next visit.'
	},
	{
		slug: 'bible-colleges',
		title: 'A free library of primary sources for Bible colleges and seminaries',
		lead: 'The church fathers, the Reformers, the Puritans and the great revival preachers, free for every student and teacher. A ready-made theological library for any college, whatever its budget.',
		seoTitle: 'Free Christian Primary Sources for Bible Colleges',
		seoDescription:
			'Free primary sources for Bible colleges and seminaries: the church fathers, Reformers, Puritans and revival preachers, with study companions and biographies.',
		primary: { href: '#shelves', label: 'See the reading lists' },
		secondary: { href: '/originals', label: 'Study companions' },
		pointsHeading: 'Why Bible colleges use Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Primary sources at no cost',
				body: 'Clement, Ignatius, Athanasius, Augustine, Chrysostom, Calvin, Owen, Baxter, Edwards and Wesley: the texts themselves, free for every student.',
				link: { href: '/authors', label: 'See every writer' }
			},
			{
				icon: 'list',
				title: 'Study companions',
				body: 'More than thirty Key Teachings companions introduce a writer’s life and thought, from Augustine and Luther to Spurgeon and Tozer.',
				link: { href: '/originals', label: 'See the companions' }
			},
			{
				icon: 'quote',
				title: 'Quotations you can cite',
				body: 'Each quotation is traced to the book, chapter and paragraph it comes from, so students can check it in context.',
				link: { href: '/quotes', label: 'Browse the quotes' }
			},
			{
				icon: 'page',
				title: 'Scripture in the classics',
				body: 'The Scripture index shows where the classics and sermons engage a book or chapter of the Bible, a help for exegesis and preaching classes.',
				link: { href: '/scripture', label: 'Open the Scripture index' }
			}
		],
		ideasHeading: 'Ways to use it in your college',
		ideas: [
			{
				title: 'Church history readers',
				body: 'Assign On the Incarnation, the Confessions and the Epistles of Ignatius alongside lectures, with every student reading the same text.'
			},
			{
				title: 'Pastoral theology',
				body: 'Read Baxter’s The Reformed Pastor and Chrysostom’s On the Priesthood with those preparing for ministry.'
			},
			{
				title: 'Preaching classes',
				body: 'Study sermons by Edwards, Whitefield, Wesley and Spurgeon, and trace how each handled a text.'
			},
			{
				title: 'Spiritual formation',
				body: 'Pair the academic reading with devotional classics like The Imitation of Christ and With Christ in the School of Prayer.'
			}
		],
		shelves: [
			{
				title: 'The early church',
				note: 'The fathers in their own words, for church history and patristics.',
				picks: [
					'first-epistle-of-clement',
					'epistles-of-ignatius',
					'on-the-incarnation',
					'life-of-antony',
					'confessions',
					'treatises-of-cyprian',
					'enchiridion'
				]
			},
			{
				title: 'Reformation to revival',
				note: 'Puritan, Reformed and Methodist divinity, and the preachers of the awakenings.',
				picks: [
					'mortification-of-sin',
					'the-reformed-pastor',
					'religious-affections',
					'freedom-of-the-will',
					'sermons-on-several-occasions',
					'selected-sermons-whitefield',
					'revival-lectures'
				]
			},
			{
				title: 'Pastoral and spiritual theology',
				note: 'For ministry formation and the inner life of the minister.',
				picks: [
					'on-the-priesthood',
					'the-imitation-of-christ',
					'a-serious-call',
					'on-loving-god',
					'plain-account-christian-perfection',
					'school-of-prayer',
					'the-bruised-reed'
				]
			}
		],
		plans: [
			'voices-of-the-early-church',
			'key-teachings-four-teachers',
			'the-puritan-heart',
			'send-the-fire'
		],
		offline: {
			note: 'Every text here can be downloaded free, as a PDF to print for a course pack or an EPUB for an e-reader, or saved to this device to read in the app with no connection.',
			picks: [
				'on-the-incarnation',
				'confessions',
				'the-reformed-pastor',
				'religious-affections',
				'mortification-of-sin',
				'on-the-priesthood',
				'first-epistle-of-clement',
				'freedom-of-the-will'
			]
		},
		quote: 'thomas-a-kempis-5e7c6a28',
		authors: [
			'augustine-of-hippo',
			'athanasius-of-alexandria',
			'john-owen',
			'jonathan-edwards',
			'richard-baxter',
			'john-calvin',
			'martin-luther'
		],
		invite: {
			text: 'The primary sources for this course are free on Ochorus: the church fathers, the Reformers and the Puritans, on any device, with no account needed.',
			href: '/books'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Do students need accounts?',
				a: 'No. Students can read without signing up. A free account is optional: it keeps progress, notes and saved books in step across devices.'
			},
			{
				q: 'Which traditions are represented?',
				a: 'The library spans the early church, the medieval church, the Reformation, the Puritans, Methodism and the revival and missionary movements, with writers from many traditions.'
			},
			{
				q: 'Can we download or print the texts?',
				a: 'Some books can be downloaded as free PDF and EPUB files from the book’s page. If you would like to print texts for your college, please contact us first.'
			}
		],
		closeHeading: 'Give your students the whole tradition',
		closeBody: 'Browse the library, or start with the biographies of the writers you teach.'
	},
	{
		slug: 'schools',
		title: 'Free Christian classics for your classroom',
		lead: 'Primary sources from twenty centuries of the church, free for every student on any device. Augustine, Athanasius, Bunyan and Chesterton, true lives of faith, and many classics retold for children and teens.',
		seoTitle: 'Free Christian Classics for Schools',
		seoDescription:
			'Free Christian classics for schools: primary sources for Bible, history and literature, missionary biographies, and editions for children and teens.',
		primary: { href: '#shelves', label: 'Reading lists by subject' },
		secondary: { href: '/teens', label: 'Books for teens' },
		pointsHeading: 'Why schools use Ochorus',
		points: [
			{
				icon: 'book',
				title: 'Assigned reading at no cost',
				body: 'Every book is free to read, so a whole class can read the same text with no textbook budget and no licences to manage.',
				link: { href: '/books', label: 'Browse the books' }
			},
			{
				icon: 'layers',
				title: 'One text, several reading levels',
				body: 'Many classics come in a children’s edition, a teens edition and the full original, so a mixed class can read the same story at different levels.',
				link: { href: '/young-readers', label: 'See the young-reader editions' }
			},
			{
				icon: 'users',
				title: 'Biographies for every era',
				body: 'Long-form lives of the writers, from the early church to the twentieth century, give students the history behind each book.',
				link: { href: '/biographies', label: 'Read the biographies' }
			},
			{
				icon: 'quote',
				title: 'Quotations with their sources',
				body: 'Each quotation links to the chapter it comes from, so students can check a quote in context and cite it properly.',
				link: { href: '/quotes', label: 'Browse the quotes' }
			}
		],
		ideasHeading: 'Ways to use it in your school',
		ideas: [
			{
				title: 'Church history from the sources',
				body: 'Read Athanasius’ On the Incarnation, Augustine’s Confessions and Foxe’s Book of Martyrs alongside the history they lived through.'
			},
			{
				title: 'Literature with a Christian heritage',
				body: 'Teach The Pilgrim’s Progress, George MacDonald and G. K. Chesterton, with editions for younger readers where they exist.'
			},
			{
				title: 'Biography projects',
				body: 'Let each student pick a writer, read the biography, and present what that person believed and why it mattered.'
			},
			{
				title: 'Chapel and devotions',
				body: 'Use a reading plan or a short sermon for a school chapel or a class devotion.'
			}
		],
		shelves: [
			{
				title: 'Primary sources for history',
				note: 'Twenty centuries of the church, read in the words of those who lived them.',
				picks: [
					'on-the-incarnation',
					'confessions',
					'foxes-book-of-martyrs',
					'first-epistle-of-clement',
					'journal-of-an-expedition-up-the-niger',
					'finney-memoirs',
					'life-of-antony'
				]
			},
			{
				title: 'Literature with a Christian heritage',
				note: 'Allegory, fantasy, poetry and essays for the literature class.',
				picks: [
					'pilgrims-progress',
					'orthodoxy',
					'paradise-lost',
					'the-princess-and-the-goblin',
					'at-the-back-of-the-north-wind',
					'phantastes',
					'the-everlasting-man'
				]
			},
			{
				title: 'For younger students',
				note: 'Teens and children’s editions for the lower years.',
				picks: [
					'pilgrims-progress-teens',
					'samuel-ajayi-crowther-a-life-teens',
					'c-s-lewis-a-life-teens',
					'foxes-book-of-martyrs-teens',
					'hurlbuts-life-of-christ',
					'pilgrims-progress-children',
					'mary-slessor-a-life-teens'
				]
			}
		],
		plans: [
			'voices-of-the-early-church',
			'brave-for-god-24-true-stories',
			'they-were-young-two-weeks',
			'the-pilgrims-way'
		],
		guides: true,
		quote: 'augustine-of-hippo-01e56d20',
		authors: [
			'augustine-of-hippo',
			'john-bunyan',
			'g-k-chesterton',
			'george-macdonald',
			'john-foxe',
			'samuel-ajayi-crowther',
			'c-s-lewis'
		],
		levels: ['pilgrims-progress', 'a-retrospect', 'the-life-of-trust'],
		invite: {
			text: 'Our class texts are free on Ochorus, on any device and at several reading levels, with no account needed.',
			href: '/books'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Do students need accounts?',
				a: 'No. Students can read without signing up. A free account is optional: it keeps a reader’s progress, notes and saved books in step across their devices.'
			},
			{
				q: 'What ages is it suitable for?',
				a: 'The children’s editions suit younger pupils and reading aloud, the teens editions suit older children and teenagers, and the full originals suit senior students.'
			},
			{
				q: 'Can we print or download the books?',
				a: 'Some books can be downloaded as free PDF and EPUB files from the book’s page. If you would like to print books for your school, please contact us first.'
			}
		],
		closeHeading: 'Bring the classics into your classroom',
		closeBody: 'Browse the library, or start with the books written for teens.'
	},
	{
		slug: 'homeschool',
		title: 'A free library of Christian classics for your homeschool',
		lead: 'Living books from twenty centuries of the church, free to read on any device. Bunyan, Augustine, Müller, Hudson Taylor and George MacDonald, with many classics retold in editions for children and for teens.',
		seoTitle: 'Free Christian Classics for Homeschool',
		seoDescription:
			'Free Christian living books for homeschool families and co-ops: classics, missionary biographies and editions for children and teens, with reading plans.',
		primary: { href: '#guides', label: 'Printable leader’s guides' },
		secondary: { href: '/young-readers', label: 'Books for young readers' },
		pointsHeading: 'Why homeschool families use Ochorus',
		points: [
			{
				icon: 'book',
				title: 'A free living-books shelf',
				body: 'Classic Christian books for history, literature, biography and Bible. No curriculum fees and no subscriptions, for one family or a whole co-op.',
				link: { href: '/books', label: 'Browse the books' }
			},
			{
				icon: 'layers',
				title: 'The same story at every level',
				body: 'Many classics come in a children’s edition, a teens edition and the full original. Brothers and sisters can read the same story together, each at their own level.',
				link: { href: '/young-readers', label: 'See the young-reader editions' }
			},
			{
				icon: 'calendar',
				title: 'A schedule already made',
				body: 'Reading plans set out one short reading a day, including five-minute family devotions. The notebook keeps highlights and notes, and prints.',
				link: { href: '/plans', label: 'See the reading plans' }
			},
			{
				icon: 'page',
				title: 'Easy on young eyes',
				body: 'Any chapter can be set in larger type with more space between the lines, for a young reader following the words or for reading aloud together.'
			}
		],
		ideasHeading: 'Ways to use it in your homeschool',
		ideas: [
			{
				title: 'Church history from the sources',
				body: 'Read Augustine’s Confessions, Athanasius’ On the Incarnation and Foxe’s Book of Martyrs alongside your history lessons, with the author biographies for background.'
			},
			{
				title: 'Missionary biographies',
				body: 'True stories of George Müller, Hudson Taylor, Mary Slessor and Samuel Ajayi Crowther, many retold for children and teens.'
			},
			{
				title: 'Co-op book clubs',
				body: 'Every family can read the same book at no cost. Share one link and meet to talk it over.'
			},
			{
				title: 'Morning time',
				body: 'Open the day with a family devotions plan or a reading from Spurgeon’s Morning by Morning.'
			}
		],
		shelves: [
			{
				title: 'Read-alouds for little ones',
				note: 'Stories to share at the kitchen table or at bedtime.',
				picks: [
					'pilgrims-progress-children',
					'the-life-of-trust-children',
					'samuel-ajayi-crowther-a-life-children',
					'divine-songs-for-children',
					'brave-for-god',
					'the-princess-and-the-goblin',
					'mary-slessor-a-life-children'
				]
			},
			{
				title: 'Middle and high school',
				note: 'The teens editions, and the classics older students are ready for.',
				picks: [
					'pilgrims-progress-teens',
					'samuel-ajayi-crowther-a-life-teens',
					'foxes-book-of-martyrs-teens',
					'confessions-teens',
					'hurlbuts-life-of-christ',
					'at-the-back-of-the-north-wind',
					'david-livingstone-a-life-teens'
				]
			},
			{
				title: 'Living books for history',
				note: 'Read the history of the church from the people who made it.',
				picks: [
					'on-the-incarnation',
					'confessions',
					'foxes-book-of-martyrs',
					'journal-of-an-expedition-up-the-niger',
					'a-retrospect',
					'george-muller-of-bristol',
					'st-francis-of-assisi'
				]
			}
		],
		plans: [
			'family-devotions-pilgrims-journey',
			'family-devotions-heroes-who-trusted-god',
			'family-devotions-brave-and-faithful',
			'brave-for-god-24-true-stories'
		],
		guides: true,
		quote: 'george-muller-06569328',
		authors: [
			'george-muller',
			'hudson-taylor',
			'mary-slessor',
			'samuel-ajayi-crowther',
			'george-macdonald',
			'john-bunyan',
			'pandita-ramabai'
		],
		levels: ['pilgrims-progress', 'the-life-of-trust', 'the-practice-of-the-presence-of-god'],
		invite: {
			text: 'A free library of Christian living books for every age, with editions for children and teens and printable leader’s guides: Ochorus.',
			href: '/young-readers'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'What ages is Ochorus for?',
				a: 'All of them. The children’s editions are written for younger readers and for reading aloud together, the teens editions for older children, and the full originals for older students and parents.'
			},
			{
				q: 'Are the children’s editions faithful to the originals?',
				a: 'Each young-reader edition retells the classic in simpler words, keeping its story and its message. Every edition’s page links to the others, so a reader can move up to the teens edition and the full text when they are ready.'
			},
			{
				q: 'Can we read without an internet connection?',
				a: 'Yes. Use Download on a book’s page to save it for reading offline, and some books can also be downloaded as free PDF and EPUB files.'
			},
			{
				q: 'Can our co-op or association share Ochorus with families?',
				a: 'Please do. Link to this page or to any book, plan or writer. If you would like to talk about using Ochorus with a larger group, contact us.'
			}
		],
		closeHeading: 'Start this term’s reading',
		closeBody:
			'Browse the editions for young readers, or pick a reading plan to work through together.'
	},
	{
		slug: 'parents',
		title: 'Great Christian books for your children, free',
		lead: 'True stories of faith and courage, classic tales and short family devotions, written for children and teens. Free to read on any device, with no ads and no account needed.',
		seoTitle: 'Free Christian Books for Your Children',
		seoDescription:
			'Free Christian books for children and teens: true stories of faith, the classics retold and five-minute family devotions. No ads and no account needed.',
		primary: { href: '/young-readers', label: 'Books for children' },
		secondary: { href: '#plans', label: 'Five-minute family devotions' },
		pointsHeading: 'Why parents use Ochorus',
		points: [
			{
				icon: 'heart',
				title: 'Heroes worth looking up to',
				body: 'Real men and women who trusted God, among them George Müller, Hudson Taylor, Mary Slessor, Amanda Smith and Samuel Ajayi Crowther, with their stories told for children and teens.',
				link: { href: '/young-readers', label: 'Meet them' }
			},
			{
				icon: 'calendar',
				title: 'Five-minute family devotions',
				body: 'Short reading plans made for families: one chapter a night, read aloud together at bedtime or the breakfast table.',
				link: { href: '/plans', label: 'See the reading plans' }
			},
			{
				icon: 'layers',
				title: 'Books that grow with them',
				body: 'Many classics come in a children’s edition, a teens edition and the original. A child who loves The Pilgrim’s Progress at seven can read the whole book at seventeen.',
				link: { href: '/teens', label: 'Books for teens' }
			},
			{
				icon: 'users',
				title: 'Read together',
				body: 'Any chapter can be set in larger type, so children can follow the words as you read it aloud to them.'
			}
		],
		ideasHeading: 'Ways families use it',
		ideas: [
			{
				title: 'Bedtime stories',
				body: 'Read a chapter of a children’s edition together, and let them follow the words as you go.'
			},
			{
				title: 'A daily habit for teens',
				body: 'Thirty-day devotionals like Anchored and Rooted are written for teenagers to read on their own phone, a few minutes a day.'
			},
			{
				title: 'Talk about it',
				body: 'The chapters are short, so there is time to talk about what you read and pray together afterwards.'
			},
			{
				title: 'Something safe to hand them',
				body: 'No ads, no feeds and nothing to buy. Just good books, ready whenever they want to read.'
			}
		],
		shelves: [
			{
				title: 'Bedtime stories',
				note: 'Favourites for reading together.',
				picks: [
					'pilgrims-progress-children',
					'brave-for-god',
					'the-life-of-trust-children',
					'samuel-ajayi-crowther-a-life-children',
					'amanda-smith-autobiography-children',
					'corrie-ten-boom-a-life-children',
					'the-princess-and-the-goblin'
				]
			},
			{
				title: 'For teens to read on their own',
				note: 'Thirty-day devotionals and true stories for a teenager’s own phone.',
				picks: [
					'anchored-1',
					'daughters-of-the-king-1',
					'sons-of-the-king-1',
					'they-were-young-1',
					'real-questions-1',
					'pilgrims-progress-teens',
					'c-s-lewis-a-life-teens'
				]
			},
			{
				title: 'More heroes for young readers',
				note: 'True stories of courage, told for children.',
				picks: [
					'divine-songs-for-children',
					'a-retrospect-children',
					'elisabeth-elliot-a-life-children',
					'amy-carmichael-a-life-children',
					'david-livingstone-a-life-children',
					'pandita-ramabai-a-life-children',
					'c-t-studd-a-life-children'
				]
			}
		],
		plans: [
			'family-devotions-talking-with-god',
			'family-devotions-boy-from-osogun',
			'family-devotions-heroes-who-trusted-god',
			'anchored-two-months'
		],
		guides: true,
		quote: 'e-m-bounds-fa8348c7',
		authors: [
			'amanda-berry-smith',
			'george-muller',
			'susanna-wesley',
			'isaac-watts',
			'corrie-ten-boom',
			'mary-slessor',
			'hudson-taylor'
		],
		levels: ['pilgrims-progress', 'amanda-smith-autobiography', 'the-life-of-trust'],
		invite: {
			text: 'Free Christian books for children and teens on Ochorus: true stories, classic tales and five-minute family devotions. No ads and nothing to buy.',
			href: '/young-readers'
		},
		questions: [
			{ q: 'Is Ochorus really free?', a: FREE_ANSWER },
			{
				q: 'Does my child need an account?',
				a: 'No. Anyone can read without signing up. A free account is optional: it keeps reading progress, notes and saved books in step across devices.'
			},
			{
				q: 'What ages are the books for?',
				a: 'The books for young readers are for children to read with a grown-up or on their own, the teens books are for older children and teenagers, and the full classics are there when they are ready for more.'
			},
			{
				q: 'Is it safe for children to use?',
				a: 'Ochorus has no ads and nothing to buy. It is a library of Christian books, and nothing else competes for your child’s attention.'
			}
		],
		closeHeading: 'Find a book to read together tonight',
		closeBody: 'Start with the books for children, or the books for teens.'
	}
];

/** Every language's pages, each list in `FOR_LINKS` order. */
export const FOR_PAGES_BY_LOCALE: Record<ForLocale, ForPage[]> = { en: FOR_PAGES, fr: FOR_PAGES_FR };

/** The page for a URL segment in a language, or undefined. */
export const forPage = (slug: string, locale: ForLocale = 'en'): ForPage | undefined =>
	FOR_PAGES_BY_LOCALE[locale].find((p) => p.slug === slug);

/** How many books one starter shelf shows: one row of the desktop grid. Each
 *  shelf's `picks` runs longer, so an unpublished pick leaves a backup in its
 *  place. */
export const SHELF_SIZE = 6;

/** How many plan cards a page shows: one row of the plan grid. */
export const PLANS_SHOWN = 3;

/** `slugs` out of `all`, in `slugs` order, missing ones dropped, the first `n`
 *  — the one selection rule behind a page's shelves and plans, so an
 *  unpublished pick leaves its backup in its place. */
const pickBySlug = <T extends { slug: string }>(all: T[], slugs: string[], n: number): T[] => {
	const bySlug = new Map(all.map((x) => [x.slug, x]));
	return slugs.flatMap((s) => bySlug.get(s) ?? []).slice(0, n);
};

/** A starter shelf: its picks out of the live English list (pass
 *  `listBooks('en')`), trimmed to what a cover card draws. Built once at build
 *  time (routes/for-shelves). */
export const forShelf = (english: BookSummary[], slugs: string[]): CoverBook[] =>
	pickBySlug(english, slugs, SHELF_SIZE).map(toCoverBook);

/** A page's plans out of the live English plan list. */
export const forPlans = (english: PlanSummary[], slugs: string[]): PlanSummary[] =>
	pickBySlug(english, slugs, PLANS_SHOWN);

/** One book in an offline pack: its cover card and its two file downloads.
 *  Saving it to the device needs no more — `ShelfDownloadControl` fetches the
 *  chapter list itself, as it does for a Bookshelf shelf. */
export interface ForOfflineBook {
	/** Only what the row draws: its cover, title and author. */
	book: CoverFace;
	pdf_url: string;
	epub_url: string;
}

/** A book detail as an offline-pack entry, or null when it has nothing to
 *  download — an edition `export_policy` does not list has neither file. */
export function toOfflineBook(b: BookDetail): ForOfflineBook | null {
	const epub = b.epub_url ?? '';
	if (!b.pdf_url && !epub) return null;
	return { book: toCoverFace(b), pdf_url: b.pdf_url, epub_url: epub };
}


/** A writer card's fields (`PersonCard`). */
export type ForPerson = Pick<AuthorBio, 'slug' | 'name' | 'photo_url' | 'birth_year' | 'death_year'>;

/** The library's size in English, for the page's numbers strip. `books`
 *  counts works, not editions: a young-reader retelling is its own row
 *  (`<slug>-children` / `<slug>-teens`) but not another work. */
export interface ForCounts {
	books: number;
	sermons: number;
	plans: number;
}

/** Everything a page draws from the live library, snapshotted at build time
 *  (routes/for-shelves) — the page's only fetch. */
export interface ForShelfData {
	shelves: { title: string; note: string; books: CoverBook[] }[];
	plans: PlanSummary[];
	guides: CoverBook[];
	offline: ForOfflineBook[];
	authors: ForPerson[];
	/** The quotation, as the favorites shelf carries one: the quote and its author. */
	quote: SavedQuote | null;
	counts: ForCounts | null;
	series: { title: string; note: string; sermons: ForSermon[] }[];
	/** Each work's editions, youngest first: children, teens, the full text. */
	levels: ForRung[][];
	languages: ForLanguage[];
}

/** What the page shows when the snapshot is missing (offline, a stale tab). */
export const EMPTY_SHELF_DATA: ForShelfData = {
	shelves: [],
	plans: [],
	guides: [],
	offline: [],
	authors: [],
	quote: null,
	counts: null,
	series: [],
	levels: [],
	languages: []
};

/** How many writer cards a page shows: two rows of the person grid. */
export const AUTHORS_SHOWN = 6;

/** A page's writers out of the live English author list — only those with a
 *  full biography, which is what the section promises. */
export const forAuthors = (english: AuthorBio[], slugs: string[]): ForPerson[] =>
	pickBySlug(
		english.filter((a) => a.has_long_bio),
		slugs,
		AUTHORS_SHOWN
	).map((a) => ({
		slug: a.slug,
		name: a.name,
		photo_url: a.photo_url,
		birth_year: a.birth_year,
		death_year: a.death_year
	}));

/** The author a quote slug belongs to: `quote_seed.py` slugs are the author's
 *  slug and an 8-hex hash of the text. */
export const quoteAuthor = (slug: string): string => slug.replace(/-[0-9a-f]{8}$/, '');

/** A page's quotation out of its author's quote page, or null when that page
 *  doesn't list it (the author not approved yet, the line retired). */
export function forQuote(page: QuotePage, slug: string): SavedQuote | null {
	const q = page.quotes.find((x) => x.slug === slug);
	return q ? { ...q, author: { slug: page.author.slug, name: page.author.name } } : null;
}

/** The message a leader passes on: the page's line and the link it promises. */
export const inviteMessage = (invite: ForPage['invite'], siteUrl: string): string =>
	`${invite.text}\n${siteUrl}${withTrailingSlash(invite.href)}`;



/** How many sermons a discussion series runs to: a sermon a week, a
 *  six-week term. */
export const SERIES_WEEKS = 6;

/** One week of a sermon series: what its row draws. */
export interface ForSermon {
	slug: string;
	title: string;
	scripture_ref: string;
	author: { slug: string; name: string };
	/** How many study questions the sermon carries. */
	questions: number;
	word_count: number;
}

/** A sermon detail as a series week, or null when it has no study questions
 *  to discuss — the one thing the series promises. */
export const toForSermon = (
	s: Pick<Sermon, 'slug' | 'title' | 'scripture_ref' | 'word_count' | 'author_name' | 'author_slug'> &
		Partial<Pick<Sermon, 'study_questions'>>
): ForSermon | null =>
	s.study_questions?.length
		? {
				slug: s.slug,
				title: s.title,
				scripture_ref: s.scripture_ref,
				author: { slug: s.author_slug, name: s.author_name },
				questions: s.study_questions.length,
				word_count: s.word_count
			}
		: null;

/** How many works a "three levels" section shows. */
export const LEVELS_SHOWN = 2;

/** A work's rungs, youngest first, as the hubs' edition ladders order them. */
const RUNGS = ['children', 'teens', 'full'] as const satisfies EditionRung['rung'][];

/** One edition in a "three levels" row. */
export interface ForRung {
	rung: EditionRung['rung'];
	book: CoverBook;
}

/** Each full-text slug's editions out of the live English list, youngest
 *  first, a young edition found by the slug convention — only works with all
 *  three published, the first `LEVELS_SHOWN` of them. */
export function forLevels(english: BookSummary[], fullSlugs: string[]): ForRung[][] {
	const bySlug = new Map(english.map((b) => [b.slug, b]));
	return fullSlugs
		.map((base) => RUNGS.map((rung) => ({ rung, book: bySlug.get(rung === 'full' ? base : `${base}-${rung}`) })))
		.filter((family): family is { rung: ForRung['rung']; book: BookSummary }[] => family.every((r) => r.book))
		.slice(0, LEVELS_SHOWN)
		.map((family) => family.map((r) => ({ rung: r.rung, book: toCoverBook(r.book) })));
}

/** One live language's library, for the missionaries' language shelves. */
export interface ForLanguage {
	code: string;
	/** Its name in the page's language ("Swahili"), and its own ("Kiswahili")
	 *  as the registry spells it — the language picker's word for it. */
	name: string;
	native: string;
	counts: ForCounts;
	/** A few of its covers: the page's own picks where that language has
	 *  them, then the rest of its works. */
	covers: CoverBook[];
}

/** "61 books · 59 sermons", leaving out what there is none of. */
export const countsLine = (c: ForCounts, locale: ForLocale = 'en'): string => {
	const w = FOR_CHROME[locale].countWords;
	return (
		[
			[c.books, w.book],
			[c.sermons, w.sermon],
			[c.plans, w.plan]
		] as const
	)
		.filter(([n]) => n)
		.map(([n, [one, many]]) => `${n} ${n === 1 ? one : many}`)
		.join(' · ');
};

/** How many covers a language's row shows. */
export const LANGUAGE_COVERS = 4;


/** One language's row from its own lists (no English fallback: a language's
 *  row holds only what it has), named in the page's language. */
export function forLanguage(
	code: string,
	lists: { books: BookSummary[]; sermons: number; plans: number },
	picks: string[],
	locale: ForLocale = 'en'
): ForLanguage {
	// Covers show works only (a retelling would repeat its book's cover); each
	// pick once (shelves may share one). The count beside them is every book,
	// the number the language's Books shelf shows.
	const works = lists.books.filter((b) => !editionKind(b.slug));
	const own = new Set(picks);
	const covers = [
		...pickBySlug(works, [...own], LANGUAGE_COVERS),
		...works.filter((b) => !own.has(b.slug))
	].slice(0, LANGUAGE_COVERS);
	return {
		code,
		name: languageName(code, locale),
		native: localeName(code),
		counts: { books: lists.books.length, sermons: lists.sermons, plans: lists.plans },
		covers: covers.map(toCoverBook)
	};
}
