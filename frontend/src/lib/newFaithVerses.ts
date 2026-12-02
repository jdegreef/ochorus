import type { PassageLookup } from './bible';

/**
 * New to the Faith's "Ten verses to hold on to" (/new/, English only, like
 * the glossary's ten words): the promises a new believer most needs on a hard
 * day, that they are forgiven, kept and made new.
 *
 * The text is the Open Word Bible's (CC0, root CLAUDE.md), written in here
 * rather than looked up: the verses never change, and ten lookups would be
 * ten requests on every visit. newFaithVerses.test.ts checks each against the
 * bundled owb-en-b text, so a re-edit of the Bible can't leave them stale.
 * `bible_chapter` is where the library's Bible prints it (`passageHref`).
 */
export interface HoldVerse extends PassageLookup {
	/** The verse text, verses joined. */
	text: string;
	/** What it says to someone new, in a line. */
	why: string;
}

export const HOLD_VERSES: readonly HoldVerse[] = [
	{
		reference: 'John 3:16',
		verses: [{ number: 16 }],
		bible_chapter: { slug: 'gospel-of-john', order: 4 },
		text: 'For God’s love for the world was such that he gave his one and only Son, so that everyone who believes in him may not perish but have eternal life.',
		why: 'Why God sent Jesus: because he loves you.'
	},
	{
		reference: 'John 1:12',
		verses: [{ number: 12 }],
		bible_chapter: { slug: 'gospel-of-john', order: 2 },
		text: 'But to all who received him, who believed in his name, he gave the right to become children of God—',
		why: 'You are God’s child now, not a visitor.'
	},
	{
		reference: 'Ephesians 2:8-9',
		verses: [{ number: 8 }, { number: 9 }],
		bible_chapter: { slug: 'ephesians', order: 3 },
		text: 'For it is by this grace that you have been saved, through faith. None of this comes from you; it is God’s gift. It is not the result of what anyone has done, so there is no room for anyone to boast.',
		why: 'Saved as a gift, not earned.'
	},
	{
		reference: 'Romans 5:1',
		verses: [{ number: 1 }],
		bible_chapter: { slug: 'romans', order: 6 },
		text: 'So now that we have been declared righteous by faith, we are at peace with God through our Lord Jesus Christ.',
		why: 'You are at peace with God.'
	},
	{
		reference: 'Romans 8:1',
		verses: [{ number: 1 }],
		bible_chapter: { slug: 'romans', order: 9 },
		text: 'So then, those who are in Christ Jesus now face no sentence of condemnation.',
		why: 'No condemnation, even on a bad day.'
	},
	{
		reference: '1 John 1:9',
		verses: [{ number: 9 }],
		bible_chapter: { slug: '1-john', order: 2 },
		text: 'If we confess our sins, he is faithful and righteous: he will forgive our sins and cleanse us from every kind of wrongdoing.',
		why: 'When you sin again, come back. He forgives.'
	},
	{
		reference: '2 Corinthians 5:17',
		verses: [{ number: 17 }],
		bible_chapter: { slug: '2-corinthians', order: 6 },
		text: 'So if anyone is in Christ, that person is part of a new creation. The old things have gone, and look, new things have come into being.',
		why: 'You are a new person, not the old one tidied up.'
	},
	{
		reference: 'John 10:28',
		verses: [{ number: 28 }],
		bible_chapter: { slug: 'gospel-of-john', order: 11 },
		text: 'I give them eternal life, and they will never perish. No one will snatch them out of my hand.',
		why: 'No one can take you out of his hand.'
	},
	{
		reference: 'Philippians 1:6',
		verses: [{ number: 6 }],
		bible_chapter: { slug: 'philippians', order: 2 },
		text: 'Of this I am convinced: the one who started a good work in you will keep working at it until it is finished on the day of Christ Jesus.',
		why: 'God finishes what he starts in you.'
	},
	{
		reference: '1 John 5:13',
		verses: [{ number: 13 }],
		bible_chapter: { slug: '1-john', order: 6 },
		text: 'I have written this to you who believe in the name of the Son of God, so that you may be sure you have eternal life.',
		why: 'You can know you have eternal life.'
	}
];

/**
 * "Three things that are true of you now", under /new's welcome: three of the
 * ten, by reference. Each language's copy (`truths.items`) says them in its
 * own words, in this order, with the reference as it writes it; the verse
 * text itself shows only where the page has the ten (English).
 */
export const TRUTHS = ['1 John 1:9', 'John 1:12', 'Romans 5:1'] as const;

/** TRUTHS' verses, from the ten. */
export const truthVerses = (): HoldVerse[] =>
	TRUTHS.map((r) => HOLD_VERSES.find((v) => v.reference === r)!);
