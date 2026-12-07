/**
 * Is this page being rendered by a crawler rather than read by a person?
 *
 * Googlebot, Bingbot and the AI answer engines run the reader's JavaScript, so
 * every chapter they render used to cost the API two extra reads a person
 * would want and a crawler never uses: the NEXT chapter (prefetched to make the
 * next tap instant) and the whole book (for "x% through" figures), plus a
 * POST counting a sign-up prompt nobody saw. Across ~20,000 crawlable pages
 * that was most of what the 1-worker API did for bots. Skipping them changes
 * nothing a crawler indexes: the chapter text, links and JSON-LD are in the
 * prerendered HTML, and those three only feed client-side extras. (A book's
 * last chapter keeps its book fetch: that is what draws the link on to the
 * next book, which a crawler should follow.)
 *
 * Matches on the User-Agent only. A false positive (a phone brand ending in
 * "bot") only loses those extras, never content. Not `navigator.webdriver`:
 * the e2e suite runs a webdriver browser and asserts the reader's prefetches.
 * The API's census names the same crawlers (backend/common/traffic.py).
 */
const CRAWLER_UA =
	/bot\b|crawler|spider|slurp|mediapartners|google-inspectiontool|chrome-lighthouse|facebookexternalhit|bingpreview|meta-externalagent|facebookcatalog|googleother/i;

export function isCrawlerUA(ua: string): boolean {
	return CRAWLER_UA.test(ua);
}

let cached: boolean | undefined;

/** True in a crawler's renderer; false on the server (prerender) and for people. */
export function isCrawler(): boolean {
	if (typeof navigator === 'undefined') return false;
	cached ??= isCrawlerUA(navigator.userAgent || '');
	return cached;
}
