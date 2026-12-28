// prerender refresh 2026-09-30: eighteen more Key Teachings companions (Torrey to Gareth Evans) on their topic shelves.
// prerender refresh 2026-09-30: the last five Key Teachings companions on their shelves — Amanda Berry
// Smith + Julia Foote → saints-of-the-african-diaspora + women-of-faith, Hudson Taylor → to-the-ends-of-the-earth +
// abiding-in-christ, Athanasius → voices-of-the-early-church + foundations-of-the-faith, Guyon → the-inner-life + women-of-faith.
// prerender refresh 2026-09-29: five more Key Teachings companions on their shelves — Spurgeon →
// the-preached-word + the-grace-of-god, Murray → abiding-in-christ, Hannah Whitall Smith → deeper-life +
// women-of-faith, Catherine Booth → women-of-faith + the-way-of-holiness, Augustine → voices-of-the-early-church.
// prerender refresh 2026-09-18: added the Key Teachings companion books to their topic shelves —
// Simpson + Nee → deeper-life, Edwards → the-way-of-holiness, Baxter → the-preached-word. These are
// Ochorus's own works, currently is_published=False, so they stay hidden until the founder publishes
// them; the membership is wired now and this rebuild keeps the content-version digest in sync.
// prerender refresh 2026-09-18: swept the remaining topic Q&A that named copyright-blocked,
// unpublished books as "included" — Nee's "Let Us Pray"/"The Normal Christian Life", Carmichael's
// "If", "Grace for Grace", and "The Body of Christ: A Reality" — across prayer, the-way-of-holiness,
// grace-and-comfort, the-gospel-call, the women shelf, and the body-of-christ topic (reframed on its
// published members). Also dropped the dead blocked slugs from topic memberships. Rebuilds those
// /topics/<slug>/ pages to bake the corrected grounded Q&A.
// prerender refresh 2026-09-18: corrected the For Teens shelf Q&A — it had named two
// copyright-blocked, unpublished titles ("The Body of Christ" for teens, Amy Carmichael's
// "If") as included works; replaced with published shelf titles (Growing in Wisdom, etc.)
// and dropped the two dead slugs from the shelf membership. Topic pages are prerendered
// per topic, so /topics/for-teens/ must rebuild to bake the corrected grounded Q&A.
import { getTopic, listQuoteTopics, listTopics } from '#lib/library-public.ts';
import { quoteThemesFor } from '#lib/topicQuotes.ts';
import { orNotFound } from '#lib/loadHelpers.ts';
import { getLang } from '#lib/lang.svelte.ts';
import type { EntryGenerator, PageLoad } from './$types';

// Trailing-slash canonical -> prerenders to topics/<slug>/index.html, which the
// static host serves as a directory index (see books/[slug] for the full note).
// Prerender refresh 2026-08-10: re-bake /topics after the four new shelves
// (the-gospel-call, enduring-classics, the-way-of-holiness,
// the-preached-word) seeded — the same-deploy web build can prerender
// before seed_topics runs, so this trailing touch forces the rebuild that
// actually sees them.
export const trailingSlash = 'always';

// Prerender refresh 2026-08-19 (queue jobs #799 #800 #801 #802 #847 #848 #894
// #895 #945 #946 #947 #948, PR #993): the Ukrainian shelf prose — all ten
// topics at once, because topic prose has no English fallback and a partial
// file leaves shelves HIDDEN rather than untranslated. Before this, every
// /uk/topics/<slug> page 404'd; they now render, so the built pages have to be
// re-baked. uk seeds status=draft, so they stay out of the sitemap until the
// language is switched live — which is the point of touching this now rather
// than at launch.
//
// Prerender refresh 2026-08-19 (queue jobs #701 #702 #703 #844 #845 #846 #994
// #995 #996 #997, PR #998): the Hindi shelf prose, all ten topics, same
// all-or-nothing reason as the Ukrainian set above. Four of the ten had never
// been filed, so the set was unshippable until this run queued them. Every
// /hi/topics/<slug> page 404'd before this and now renders. hi seeds
// status=draft like uk, so they stay out of the sitemap until the language is
// switched live.
//
// Prerender refresh 2026-09-10 (queue jobs #1826 #1827 #1828 #1829 #1845 #1846
// #1849 #1850 #1851 #1852): the French shelf prose — the eleven non-pending
// topics at once (the ten queued jobs plus christ-and-the-cross, which the
// coverage gate requires), same all-or-nothing reason as the uk/hi sets above.
// Every /fr/topics/<slug> page 404'd before this and now renders. fr seeds
// status=draft, so they stay out of the sitemap until the language is
// switched live.
//
// Prerender refresh 2026-09-24 (queue jobs #2749 #2750 #2751 #2752 #2753): the
// first five Luganda pending-shelf translations — the-puritans, abiding-in-christ,
// women-of-faith, voices-of-the-early-church, day-by-day. Topic prose has no
// English fallback, so each /lg/topics/<slug> page 404'd before this and now
// renders; the built pages have to be re-baked. These five stay in
// TRANSLATION_PENDING (partial coverage across languages is allowed) until every
// language covers them.
//
// Prerender one page per topic — the slug list comes from the API at build
// time. The topics endpoint may lag on a fresh deploy (api + web build
// together), so degrade to no topic pages rather than fail the whole build;
// a later rebuild picks them up once the API is serving them.
export const entries: EntryGenerator = async () => {
	try {
		const topics = await listTopics('en');
		return topics.map((tp) => ({ slug: tp.slug }));
	} catch {
		return [];
	}
};

export const load: PageLoad = async ({ params, fetch }) => {
	// orNotFound turns the API's 404 into SvelteKit's, so an unpublished or
	// mistyped slug gets the not-found page (with its daily picks) instead of the
	// generic "something went wrong — try again" shell, which offers a retry for
	// a page that will never exist. Books, chapters, sermons and authors have
	// always done this; topics and plans were the two that missed it.
	const lang = getLang();
	// The quote themes this shelf reads as (#lib/topicQuotes), for its "Quotes
	// on …" links: English only, as the quote pages are, and only themes with a
	// page (the list the quote route prerenders from). Global fetch, so the list
	// is not inlined; a failure just drops the links.
	const [topic, quoteThemes] = await Promise.all([
		orNotFound(() => getTopic(params.slug, lang, fetch)),
		lang === 'en'
			? listQuoteTopics()
					.then((all) =>
						quoteThemesFor(params.slug, all).map(({ slug, title }) => ({ slug, title }))
					)
					.catch(() => [])
			: Promise.resolve([])
	]);
	return { topic, quoteThemes };
};
