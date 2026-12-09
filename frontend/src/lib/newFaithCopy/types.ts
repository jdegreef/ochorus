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

	/** The welcome letter's last word: a verse, where this language's page
	 *  quotes a Bible it can name (the OWB's languages). `ref` is the
	 *  reference as this language writes it. */
	signoff?: { text: string; ref: string; version: string };

	/** The four chapters the page is grouped into, and the sticky bar that
	 *  jumps between them (`SectionBar`). `label` names the bar. */
	chapters: { label: string; tonight: string; week: string; month: string; life: string };
	/** "Tonight": the one thing to do, before the plan has begun. `minutes`
	 *  holds `%m%`, a day's reading time; `day` holds `%t%`, Day 1's title.
	 *  `items` are the three small steps of tonight. */
	tonight: {
		eyebrow: string;
		minutes: string;
		day: string;
		items: [string, string, string];
	};
	/** The same card once the plan has begun on this device. `%n%` is the
	 *  next day; `bar` is the sticky bar's continue link. `doneTitle` and
	 *  `doneButton` once every day is read. */
	welcomeBack: {
		title: string;
		body: string;
		button: string;
		bar: string;
		doneTitle: string;
		doneButton: string;
	};
	/** "Three things that are true of you now", each [line, reference], the
	 *  reference as this language writes it, in TRUTHS' order
	 *  ($lib/newFaithVerses). */
	truths: { heading: string; note: string; items: [string, string][] };
	/** "However you feel is normal". */
	feelings: { heading: string; body: string };
	/** "What not to worry about yet": short lines. */
	notYet: { heading: string; items: string[] };
	/** The questions area's three tabs: the numbered path, the struggles,
	 *  and the answered questions. `label` names the tab list. */
	questionTabs: { label: string; order: string; struggling: string; quick: string };
	/** The fold that holds all ten words under the flashcards. */
	wordsAll: string;
	/** The page's close: three small columns, each [when, what]. */
	closeSteps: { tonight: [string, string]; tomorrow: [string, string]; sunday: [string, string] };

	/** "Having a hard day?" ($lib/components/HardDay): the button, the
	 *  question, its four answers, and the dialog's chrome. */
	hardDay: {
		button: string;
		heading: string;
		chips: { again: string; doubt: string; nothing: string; far: string };
		readNext: string;
		close: string;
	};
	/** "Day %n% of your new life" ($lib/newFaithLife). `since` holds `%d%`,
	 *  the date; `send` and `sendMessage` hold `%name%` and `%n%`. */
	newLife: {
		ask: string;
		askNote: string;
		dateLabel: string;
		set: string;
		change: string;
		clear: string;
		day: string;
		dayShort: string;
		since: string;
		trackLabel: string;
		milestones: { week: string; month: string; hundred: string; year: string };
		milestoneBody: string;
		save: string;
		send: string;
		sendMessage: string;
		later: string;
	};
	/** The sender's own link: name and note ($lib/components/SenderLink),
	 *  and the greeting it opens with (`banner`, `%name%`). */
	sender: {
		heading: string;
		body: string;
		name: string;
		note: string;
		linkLabel: string;
		copy: string;
		copied: string;
		banner: string;
	};
	/** The church band's line about baptism, over the article's link. */
	baptism: string;
	/** "Are you a teenager?", over the teens' plan. */
	teens: string;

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
		/** Over the first step not yet done. */
		next: string;
		/** The button that prints the seven days as a bookmark. */
		print: string;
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
	verses?: {
		heading: string;
		note: string;
		version: string;
		/** Over the day's verse, once the plan has begun ("Today's verse"). */
		today?: string;
		/** Keeping them: each as a lock screen (on one of the four `grounds`,
		 *  $lib/newFaithKeepsakes), all ten as printed wallet cards. */
		keep?: {
			heading: string;
			note: string;
			/** The ground picker's name. */
			ground: string;
			grounds: Record<'indigo' | 'amber' | 'moss' | 'plum', string>;
			save: string;
			saving: string;
			saved: string;
			print: string;
		};
	};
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
