/**
 * Ochorus's sister sites, from the same studio (Bible.Tech), for the footer's
 * "Our family of sites". The names are brands, so they stay as written in
 * every language; the one-line description is a UI message (`footer.family*`).
 * The Open Word Bible leads: it is the Bible Ochorus quotes (English and a
 * growing list of languages).
 */
import { OWB_URL } from './openWordBible';

export interface FamilySite {
	name: string;
	href: string;
	aboutKey: string;
}

export const FAMILY_SITES: readonly FamilySite[] = [
	{ name: 'Open Word Bible', href: `${OWB_URL}/`, aboutKey: 'footer.familyOwb' },
	{ name: 'Logia', href: 'https://logia.faith/', aboutKey: 'footer.familyLogia' },
	{ name: 'Take Root', href: 'https://takeroot.bible/', aboutKey: 'footer.familyTakeroot' },
	{ name: 'Bible.Tech', href: 'https://www.bible.tech/', aboutKey: 'footer.familyBibletech' }
];
