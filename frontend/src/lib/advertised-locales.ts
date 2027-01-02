import { locales } from '#lib/paraglide/runtime.js';
import { LIVE_LOCALES } from '#lib/live-locales.generated.ts';

/**
 * The locales whose pages we ADVERTISE to search engines — in `sitemap.xml` and
 * in `hreflang` alternates. This is deliberately NOT the same as the UI locale
 * list.
 *
 * A locale can be fully wired in the interface and still have nothing to read.
 * Portuguese was exactly that when it landed: 0 books, 0 plans, 0 topics, 1
 * sermon — author bios fall back to English. Arabic followed days later with
 * zero of everything. Two in one week is why this is a list and not a
 * one-off exclusion. Advertising it publishes English
 * prose at a Portuguese URL while `hreflang="pt"` asserts that page IS the
 * Portuguese version. That is thin/duplicate content, and it is worse than the
 * empty shell it would replace: a shell gets ignored, a thin page gets indexed
 * and counted against the site.
 *
 * Both of those have since filled up — pt is at 7 books / 12 sermons / 6 plans,
 * ar at 10 / 12 / 4 — so they are named here as the cases that taught us the
 * rule, not as a current list of empty locales. **Hindi is today's example:** a
 * wired UI locale with zero books, zero sermons and zero bios. Do not read the
 * paragraph above as saying pt and ar are still empty; read it as why the gate
 * exists at all.
 *
 * **No longer maintained by hand.** Which locales are advertised is a decision
 * recorded in the `Language` registry — an admin presses "Go live" — and
 * `scripts/fetch-live-locales.mjs` bakes that decision into
 * `live-locales.generated.ts` before every build. The reader is a prerendered
 * static site, so this has to be a build-time constant; that script is how a
 * database decision becomes one. If the API can't be reached the build FAILS,
 * rather than shipping a stale list that search engines would act on.
 *
 * So: being a UI locale means a reader can use the app in that language. Being
 * ADVERTISED means someone decided there is something in it worth ranking.
 */
/**
 * Live languages held OUT of search for now, while the site recovers from the
 * December 2026 core-update demotion (recovery plan, phase 1, James 2026-12-19).
 * Persian and Tagalog went live Dec 14-16, in the middle of the drop, adding
 * ~650 machine-translated URLs to the sitemap. Held here they stay fully
 * readable and listed in the footer (#lib/footerLocales), but leave the sitemap and
 * hreflang and prerender with `noindex, follow` (markUnadvertisedNoindex).
 * Indonesian is listed before it goes live, so that pressing "Go live" opens it
 * to readers without adding its pages to search (James, 2027-01-01). Hausa
 * likewise, from its launch (2027-01-01): out of search until at least
 * February, when a core set of about 50 works can go in. Punjabi
 * and Urdu the same, from their launch (2027-01-01).
 * Empty this list to put them back; review at the end-of-January checkpoint.
 */
export const SEARCH_HOLD_LOCALES: readonly string[] = ['fa', 'id', 'tl', 'ha', 'pa', 'ur'];

export const ADVERTISED_LOCALES: readonly (typeof LIVE_LOCALES)[number][] = LIVE_LOCALES.filter(
	(l) => !SEARCH_HOLD_LOCALES.includes(l)
);

export type AdvertisedLocale = (typeof ADVERTISED_LOCALES)[number];

/** UI locales deliberately kept out of the sitemap and hreflang, for messages. */
export const UNADVERTISED_LOCALES = (locales as readonly string[]).filter(
	(l) => !(ADVERTISED_LOCALES as readonly string[]).includes(l)
);

export const isAdvertised = (locale: string): boolean =>
	(ADVERTISED_LOCALES as readonly string[]).includes(locale);

export const UNADVERTISED_ROBOTS = '<meta name="robots" content="noindex, follow" />';

/**
 * `noindex` for every prerendered page in a UI locale that is not advertised,
 * baked in at build time (hooks.server). Keeping such a locale out of the
 * sitemap and hreflang was only half the gate: its pages still prerendered
 * with self-canonicals and no robots directive, so a crawler that found one by
 * a link could index it anyway — English fallback prose at a /hi/ URL, the
 * exact thin page the gate exists to keep out. `follow`, so the links into the
 * advertised editions still count. Pressing "Go live" lifts it on the next
 * build. A page that already states its own robots directive is left alone.
 */
export function markUnadvertisedNoindex(html: string, locale: string): string {
	if (isAdvertised(locale) || html.includes('<meta name="robots"')) return html;
	return html.replace('</head>', `\t${UNADVERTISED_ROBOTS}\n\t</head>`);
}
