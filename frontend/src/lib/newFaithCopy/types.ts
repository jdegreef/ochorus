import type { ForChrome } from '../forChrome';
import type { StepKey } from '../newFaithSteps';

/**
 * The words of the New to the Faith page (/new/, `$lib/newFaith`), one file per
 * language beside this one. Written as content, not catalogue keys, for the
 * reason the "Ochorus for …" pages are ($lib/forPages): it is a page of prose
 * the founder is still shaping, and a page's worth of prose in every catalogue
 * would load on every page of the site (bundle-budget.json's largestCatalogue)
 * when only this one reads it. Each language's file loads lazily, on this page
 * only.
 *
 * A language with no file has no page: the route 404s and nothing links to it
 * (no English fallback — root CLAUDE.md). Adding a language is one new file
 * plus its code in `NEW_FAITH_LOCALES` ($lib/newFaithLocales; a test checks
 * the two agree).
 *
 * Every sentence is addressed to the new believer, in the second person. The
 * page for the people who disciple them is /for/new-believers.
 */
export interface NewFaithCopy {
	/** The <title> before " — Ochorus", and the search snippet. */
	seoTitle: string;
	seoDescription: string;
	/** The page's name, as the footer and the menus say it. */
	eyebrow: string;
	title: string;
	/** The welcome letter: three or four short paragraphs. */
	letter: string[];
	/** Under the letter: the page is free and needs no account. */
	free: string;

	/** The plan button. */
	startPlan: string;
	/** Under it: `%n%` is the plan's number of days. */
	planMeta: string;
	/** The first-book card. `%m%` is the minutes a chapter takes. */
	firstBookEyebrow: string;
	firstBookWhy: string;
	readChapterOne: string;
	chapterMinutes: string;

	/** "Send this page to someone" and the message it carries. */
	share: string;
	shareHeading: string;
	shareBody: string;
	shareSubject: string;
	shareMessage: string;
	/** The pass-it-on kit's words (`ForInvite`): copy, QR code, printed card. */
	invite: ForChrome['invite'];
	qr: ForChrome['qr'];
	/** The printed card (`PrintFlyer`): two to a page, to cut in half. */
	flyer: {
		print: string;
		eyebrow: string;
		title: string;
		line: string;
		scan: string;
		free: string;
	};

	/** "Send a first book, with a note from you": the gift sheet ($lib/gift)
	 *  over the page's books. */
	gift: { heading: string; body: string; button: string; choose: string };
	/** "Your first seven days" ($lib/newFaithSteps). `count` holds `%n%` (done)
	 *  and `%m%` (all); each item is [title, hint]. */
	steps: {
		heading: string;
		note: string;
		count: string;
		allDone: string;
		mark: string;
		unmark: string;
		items: Record<StepKey, [string, string]>;
	};

	/** Section headings and their one-line notes. */
	pathHeading: string;
	pathNote: string;
	/** "Step %n%" over each numbered article. */
	pathStep: string;
	askingHeading: string;
	askingNote: string;
	asking: { doubt: string; again: string; now: string };
	ladderHeading: string;
	ladderNote: string;
	rungs: [string, string, string];
	simpler: string;
	bibleHeading: string;
	bibleBody: string;
	bibleStart: string;
	bibleStory: string;
	noBible: string;
	wordsHeading: string;
	wordsNote: string;
	wordsMore: string;
	/** The ten words as flashcards (WordCards). Only where the page has the
	 *  words, which is where the glossary is: English. */
	cards?: {
		open: string;
		label: string;
		/** %n% of %m% */
		card: string;
		/** %n% of %m% */
		known: string;
		tap: string;
		know: string;
		knew: string;
		back: string;
		next: string;
	};
	/** "Ten verses to hold on to" ($lib/newFaithVerses): only where its verse
	 *  text is, which is English. `version` names the Bible quoted. */
	verses?: { heading: string; note: string; version: string };
	dailyHeading: string;
	dailyNote: string;
	daily: { read: [string, string]; pray: [string, string]; tell: [string, string] };
	churchHeading: string;
	churchBody: string;
	sermonsHeading: string;
	sermonsNote: string;
	livesHeading: string;
	livesNote: string;
	friendsHeading: string;
	friendsNote: string;
	plansHeading: string;
	plansNote: string;

	/** Answered questions (FAQPage). Keep each answer true of the live site. */
	questionsHeading: string;
	questions: { q: string; a: string }[];

	closeHeading: string;
	closeBody: string;
	/** "Helping someone else? …" — the link to /for/new-believers, where it
	 *  exists in this language. */
	leaders: string;
}
