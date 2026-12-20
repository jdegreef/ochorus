// Straight from the generated list, not $lib/advertised-locales: the footer is
// on every page, and that module is not needed in the root bundle.
import { LIVE_LOCALES } from './live-locales.generated';

/**
 * Which locales the footer language switcher lists.
 *
 * The base rule is LIVE (an admin pressed "Go live"): the list is a promise ("Ochorus is
 * available in your language"), and a locale with nothing to read delivers a
 * fully translated interface wrapped around an empty library. The sitemap and
 * hreflang use the same rule minus SEARCH_HOLD_LOCALES.
 *
 * The exception is the locale the reader is ACTUALLY IN. Filtering on
 * the live set alone meant that on an unadvertised-but-wired locale (/hi
 * today, /ar until it filled up) the list named five other languages and not
 * the reader's own — no "you are here" marker anywhere, because the current
 * locale had been filtered out before the list could mark it. Withholding the
 * advertisement is the point; withholding the reader's own position in the list
 * is just a broken control.
 *
 * A live language held out of search (SEARCH_HOLD_LOCALES) is still listed:
 * the hold is about search engines, not readers.
 *
 * Lives here rather than inline in the layout so it can be asserted: the two
 * locale lists this sits between (compiled UI locales, and the registry's live
 * set) are maintained independently and have disagreed in both directions.
 */
export function footerLocales<T extends { code: string }>(available: T[], current: string): T[] {
	return available.filter(
		(l) => (LIVE_LOCALES as readonly string[]).includes(l.code) || l.code === current
	);
}
