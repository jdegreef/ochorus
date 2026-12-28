import { isHttpError } from '@sveltejs/kit';
import {
	getBibleLinks,
	getSeries,
	listPlans,
	listTopics,
	type BibleBookLinks,
	type PlanSummary,
	type SeriesDetail
} from '#lib/library-public.ts';
import { BIBLE_SERIES, bibleIn, biblePlans } from '#lib/bible.ts';
import { BIBLE_TOPIC_LOCALES, bibleTopics } from '#lib/bibleHub.ts';
import { orNotFound } from '#lib/loadHelpers.ts';
import { getLang } from '#lib/lang.svelte.ts';
import type { PageLoad } from './$types';

// Prerenders to bible/index.html (isSlashedPath), reached by the footer's
// Library group and the Bible tab. Only the locales in BIBLE_LOCALES link it, so the
// crawl bakes no copy where there is no Bible to show.
export const prerender = true;
export const trailingSlash = 'always';

export const load: PageLoad = async ({ fetch }) => {
	const lang = getLang();
	// The primary list is the `the-bible` series. In a language with no Bible
	// book the API 404s (no English fallback) and orNotFound turns that into the
	// not-found page, as a series page does — never English books at a
	// localized URL. A hub locale (`bibleIn`) is where the chrome links the hub,
	// so there any failure (a 404 included: a web build that runs ahead of the API release
	// that seeds the series) bakes the error panel instead of failing the build,
	// and its Try again re-runs this against the live API (loadShelf's reason).
	// The plans and the per-book links (sermons, the classics) are decoration:
	// each has its own silent catch, costing only what it draws.
	const fetchSeries = () => getSeries(BIBLE_SERIES, lang);
	const [result, plans, links, topics] = await Promise.all([
		(bibleIn(lang) ? fetchSeries() : orNotFound(fetchSeries)).then(
			(series): { series: SeriesDetail | null; loadError: boolean } => ({ series, loadError: false }),
			(e) => {
				if (isHttpError(e)) throw e;
				return { series: null, loadError: true };
			}
		),
		listPlans(lang, fetch).catch((): PlanSummary[] => []),
		getBibleLinks(lang, fetch).catch((): BibleBookLinks[] => []),
		// Only where the topic pages have an "In the Bible" section to open.
		BIBLE_TOPIC_LOCALES.includes(lang)
			? listTopics(lang, fetch).catch((): { slug: string }[] => [])
			: Promise.resolve([])
	]);
	return {
		...result,
		plans: result.series ? biblePlans(plans) : [],
		links,
		// Decoration too: the "Passages on…" row's subjects, by topic shelf.
		topics: result.series ? bibleTopics(topics) : []
	};
};
