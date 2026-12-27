import adapter from '@sveltejs/adapter-static';

import { readFileSync, readdirSync } from 'node:fs';

import { APP, appAssetOrigin } from './app-target.js';
import { cspDirectives } from './csp.config.js';
import { prerenderConcurrency } from './prerender-concurrency.js';
import { missingIdHandler } from './prerender-warnings.js';

/**
 * The origin of a URL-shaped build env var, or '' when unset/unparseable.
 * @param {string | undefined} value
 */
function originOf(value) {
	try {
		return value ? new URL(value).origin : '';
	} catch {
		return '';
	}
}

/**
 * connect-src, plus the origins THIS build actually talks to.
 *
 * The CSP now ships baked into the built pages (a <meta>), so it is enforced
 * wherever the build runs — including the CI browser-smoke job, which drives the
 * built app against a local backend on http://localhost:8000. csp.config.js lists
 * only the production hosts (and must: csp.test.ts forbids http:// and localhost
 * in the shipped policy), so without this every API fetch in CI/local preview is
 * blocked by connect-src. PUBLIC_API_BASE_URL is the origin the build dials — in
 * production it is https://api.ochorus.com (already listed → deduped); in CI/local
 * it is the localhost backend. Adding it here (not in csp.config.js) keeps the
 * shipped-prod assertions clean while letting the app reach its own API anywhere.
 *
 * PUBLIC_SENTRY_DSN's origin (e.g. https://o123.ingest.us.sentry.io — the key in
 * the DSN's userinfo is not part of an origin) is added the same way: pinning the
 * exact ingest host rather than a `*.ingest.sentry.io` wildcard any Sentry
 * account could receive on. No DSN → Sentry never loads and no host is added.
 * @returns {NonNullable<NonNullable<import('@sveltejs/kit/vite').Config['csp']>['directives']>}
 */
function directivesForThisBuild() {
	const connect = cspDirectives['connect-src'];
	const extra = [
		originOf(process.env.PUBLIC_API_BASE_URL),
		originOf(process.env.PUBLIC_SENTRY_DSN)
	].filter((origin, i, all) => origin && !connect.includes(origin) && all.indexOf(origin) === i);
	const directives = extra.length
		? { ...cspDirectives, 'connect-src': [...connect, ...extra] }
		: cspDirectives;
	// csp.config.js is plain strings; Kit types each directive's sources by name.
	return /** @type {any} */ (APP ? withAppImages(directives) : directives);
}

/**
 * The app bundles no covers or portraits: `#lib/assetUrl` points them at the
 * website (`appAssetOrigin`, the same reading vite.config.ts bakes into the
 * bundle), which is not the app's own origin (`capacitor://localhost` /
 * `https://localhost`), so img-src must name it. That one origin only — never
 * a blanket `https:` (see csp.config.js). The website needs nothing: there
 * those images are same-origin (`self`).
 * @param {typeof cspDirectives} directives
 */
function withAppImages(directives) {
	return { ...directives, 'img-src': [...directives['img-src'], appAssetOrigin()] };
}

/** Non-English UI locales, read from the inlang project (the source of truth). */
const LOCALES = JSON.parse(
	readFileSync(new URL('./project.inlang/settings.json', import.meta.url), 'utf8')
).locales.filter((/** @type {string} */ l) => l !== 'en');

/** The languages New to the Faith (/new/) is written in: its copy files. */
const NEW_FAITH_LOCALES = readdirSync(new URL('./src/lib/newFaithCopy/', import.meta.url))
	.filter((f) => /^[a-z]{2,3}(-[a-z]+)?\.ts$/.test(f))
	.map((f) => f.replace(/\.ts$/, ''));

/**
 * The native app's build (scripts/build-app.mjs; `APP`) prerenders nothing.
 * The website prerenders every public page for search engines; the app ships
 * ONE shell (index.html, which Capacitor's local server answers every path
 * with) and fetches content from the live API like any client-side navigation
 * does. So it crawls nothing, needs no API at build time, and writes to its own
 * folder (the adapter below) so it never mixes with build/. With no crawl,
 * every prerenderable route is "unseen" by design and must not fail the build.
 * @type {import('@sveltejs/kit/vite').Config['prerender']}
 */
const APP_PRERENDER = { entries: [], handleUnseenRoutes: 'ignore' };

/**
 * Everything SvelteKit is told: Kit 3 reads no kit.config.js, so vite.config.ts
 * passes this to its `sveltekit()` plugin. A file of its own to keep the policies
 * and prerender rules (and the reasons for them) out of the bundler's config.
 * @type {import('@sveltejs/kit/vite').Config}
 */
const config = {
	compilerOptions: {
		// Force runes mode except for node_modules libraries.
		runes: ({ filename }) =>
			filename.split(/[/\\]/).includes('node_modules') ? undefined : true
	},
	// Static SPA: serve the app shell for every route via the 200.html
	// fallback. (SEO prerendering can be added later for the web target.)
	adapter: APP
		? adapter({ pages: 'build-app', assets: 'build-app', fallback: 'index.html' })
		: adapter({ fallback: '200.html' }),
	paths: { relative: false },
	// Inline every stylesheet under 1 KB into the page's <head> (mobile speed,
	// 2026-12-20). SvelteKit links the CSS of a page's lazy components too (so
	// they never flash unstyled), which left ~35 separate render-blocking
	// stylesheets in front of first paint on a phone, most of them tiny. 1 KB
	// takes ~9 of them off a typical page for ~3 KB more HTML. 4 KB took ~15
	// but added ~14 KB (up to 34 KB) to every one of ~60k prerendered pages,
	// roughly doubling the HTML the deploy uploads and href.test.ts scans
	// (11.7 s -> 34 s in CI, past its timeout). The bigger sheets stay
	// external and cached. style-src already allows 'unsafe-inline'
	// (csp.config.js), so SvelteKit adds no hashes for these.
	inlineStyleThreshold: 1024,
	// The app reads its settings from app-env/ alone (see app-env/.env).
	...(APP ? { env: { dir: 'app-env' } } : {}),
	// Content-Security-Policy in `hash` mode: SvelteKit computes the hash of
	// each inline script it emits (the per-build bootstrap) at build time and
	// injects the policy as a <meta> on every prerendered page + the 200.html
	// fallback. This is what lets `script-src` drop `'unsafe-inline'`. The
	// directives (and the rationale) live in ./csp.config.js — a plain-data
	// module so src/lib/csp.test.ts can assert them without running this file.
	// connect-src also picks up this build's own PUBLIC_API_BASE_URL origin
	// (see directivesForThisBuild) so the app can reach its API in CI/local.
	// No hourly "is there a new build?" request (Kit 3's default): a stale tab is
	// noticed when a file goes missing (#lib/staleBuild).
	version: { pollInterval: 0 },
	csp: { mode: 'hash', directives: directivesForThisBuild() },
	// We register src/service-worker.ts ourselves (see lib/pwa.svelte.ts) so we
	// can surface an "update available" prompt instead of updating silently.
	serviceWorker: { register: false },
	prerender: APP ? APP_PRERENDER : {
		// Pages rendered at once: 1, unless the build sets
		// PRERENDER_CONCURRENCY (CI uses 8 against its own API). Why Render is
		// back at 1: prerender-concurrency.js. The build-time
		// fetch layer (#lib/buildFetch, #lib/chapterBatch) keys everything by
		// URL, so a page built alongside others carries the same responses —
		// only the ORDER of a page's inlined responses can differ, when its load
		// makes two requests at once; hydration replays them by URL.
		concurrency: prerenderConcurrency(process.env),
		// A prerendered page that errors still fails the build — never ship a
		// half-broken page — but the default message buries the diagnosis. Say
		// what died and where, and point at the build-time retry layer: apiFetch
		// already retries 5xx/network blips during prerender (see #lib/api.ts),
		// so an error surviving to here is persistent, not a flaky deploy.
		handleHttpError: ({ status, path, referrer, message }) => {
			throw new Error(
				`Prerender got ${status} on ${path}` +
					(referrer ? ` (linked from ${referrer})` : '') +
					`: ${message}\n` +
					'apiFetch already retried transient API failures during the build, ' +
					'so this page is persistently broken — check the API response for ' +
					'its data before re-deploying.'
			);
		},
		// A link to a missing heading fails CI but only warns in a deploy.
		handleMissingId: missingIdHandler(process.env),
		// The crawler only follows links from the live index pages, so
		// unpublished books/authors are dropped from the prerendered set on the
		// next build (a backend-only unpublish doesn't rebuild the web service —
		// force one; see the deploy skill, gotcha #2). 2026-07-10.
		// Seed the crawler with each locale's landing page + localized index
		// pages. From these it follows the localizeHref() links to discover the
		// localized dynamic pages (/es/books/<slug>, /es/authors/<slug>, …).
		// English pages are covered by the default '*' crawl from '/'.
		entries: [
			'*',
			// Derived from the inlang project — the same file the Paraglide
			// runtime compiles from — so a new locale is crawled the moment it is
			// registered. Hardcoding this list is how /pt and /ar shipped with no
			// prerendered pages at all: navigable, in the sitemap, serving the SPA
			// shell to crawlers.
			...LOCALES.flatMap((/** @type {string} */ l) => [
				`/${l}`,
				`/${l}/books`,
				`/${l}/biographies`,
				// The CRAWL ANCHOR, and it has to be seeded explicitly because
				// nothing links to it. /biographies paginates client-side (24 of 35
				// writers reached the built HTML) and its era links live behind a
				// client-side sort state (so no built page in any locale carried
				// one), which left 49 sitemap URLs served as the SPA shell and
				// reported by Search Console as "Excluded by 'noindex'".
				// /authors/ — the library A–Z — carries the full link set; see
				// #lib/authorIndex. Slashed: the route prerenders to authors/index.html.
				`/${l}/authors/`,
				// Each locale's Articles hub lists that language's own articles —
				// the crawl's way to the translated ones (routes/articles/+page.ts).
				`/${l}/articles/`,
				`/${l}/sermons`,
				`/${l}/plans`,
				// Prerendered shell, readings drawn client-side (routes/today/+page.ts);
				// the home page only links it once the day's picks have loaded.
				`/${l}/today`,
				`/${l}/topics`,
				`/${l}/about`,
				`/${l}/contact`,
				`/${l}/rss/`,
				// The gift landing shell (routes/gift/+page.ts): nothing links to it.
				`/${l}/gift/`
			]),
			// New to the Faith, in each language it is written in (one copy file
			// each, #lib/newFaithCopy). Seeded rather than left to the crawl: a
			// language without a file has no page, so the list is the files.
			...NEW_FAITH_LOCALES.map((l) => (l === 'en' ? '/new/' : `/${l}/new/`))
		],
		// Routes that are prerenderable but legitimately unreached at build:
		// /sermons/[slug], /plans/[slug] and /topics/[slug] have no pages when
		// their API endpoints have no content (or lag a simultaneous deploy),
		// and /account is only linked at runtime (signed-in header). Any other
		// unseen prerenderable route is still a real error.
		//
		// The two /scripture detail routes are the same case with a sharper
		// edge: their pages exist only where `ChapterCitation` has rows, and
		// citations are indexed by the `index_citations` RELEASE step — not by
		// `seed_if_empty`. So a build against a freshly seeded database (CI
		// does exactly this, and so does a first deploy) legitimately finds no
		// scripture page to render, and must not fail for it. The pages appear
		// on the next build after the release chain has run.
		handleUnseenRoutes: ({ routes }) => {
			const expected = new Set([
				'/sermons/[slug]',
				'/plans/[slug]',
				'/topics/[slug]',
				// Articles have no pages until the articles API serves content
				// (or when the web build lags the backend deploy that adds it) —
				// same case as /sermons/[slug]. The index still prerenders.
				'/articles/[slug]',
				// A book's sermons page needs SERMONS_ON_FLOOR sermons on it
				// (#lib/sermonsOn): none against an empty or lagging sermons API.
				'/sermons/on/[book]',
				// Biography hubs exist only once the hubs API serves them (and a
				// hub needs enough listed writers), so a build against an API that
				// lags this deploy, or a fresh seed, can legitimately reach none.
				'/biographies/tradition/[slug]',
				'/biographies/place/[slug]',
				// Book hubs need enough books by two or more writers (#lib/bookHubs):
				// none against an empty or lagging books API.
				'/books/tradition/[slug]',
				'/books/era/[era]',
				'/scripture/[book]',
				'/scripture/[book]/[chapter]',
				'/scripture/[book]/[chapter]/[verse]',
				// Quote pages exist only for an author whose quotations a
				// person has approved. Until `approve_quotes` runs there are
				// none, which is the correct state — not a broken build.
				'/quotes/[author]',
				// The Modern English edition's own pages exist only for a work
				// with a published `en-modern` row — none until one is
				// contemporized and shipped (contemporize-book skill).
				'/books/[slug]/modern/[order]',
				// A leader's guide page exists only for an edition with a guide
				// file (library/data/leader_guides) — none until one ships, and
				// none against an API deployed before the guides endpoint.
				'/books/[slug]/guide',
				'/account'
			]);
			const unexpected = routes.filter((id) => !expected.has(id));
			if (unexpected.length) {
				throw new Error(
					'Prerenderable routes were never reached:\n' +
						unexpected.map((r) => `  - ${r}`).join('\n')
				);
			}
		}
	}
};

export default config;
