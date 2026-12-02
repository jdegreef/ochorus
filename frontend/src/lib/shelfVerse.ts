import { verseLoader, type VerseFile, type VerseText } from './verseFiles';

/**
 * A shelf's epigraph: one verse from the reader's own Bible (the same Bibles
 * and clean-ups as the footer blessings and the holy-day verses), in
 * ./shelf-verses/<locale>.json, loaded only by the shelf that prints it.
 */
export type ShelfVerse = 'hearing';
export type ShelfVerseText = VerseText;

export const shelfVerse = verseLoader<ShelfVerse>(
	import.meta.glob<VerseFile<ShelfVerse>>('./shelf-verses/*.json', { import: 'default' }),
	'./shelf-verses'
);
