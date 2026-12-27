/**
 * Where a static image is fetched from: the ONE place that knows the native app
 * does not bundle `static/covers/`, `portraits/`, `illustrations/`, … and loads
 * them from the website instead (MOBILE.md, "How the app loads images").
 *
 * On the website every function here returns its input unchanged — `IS_APP` is
 * a build-time constant, so the web bundle carries none of the rewriting. In
 * the app, a root-relative path under one of `REMOTE_DIRS` (app-assets.js, the
 * same list scripts/build-app.mjs deletes from the bundle) is prefixed with the
 * site's origin (`APP_ASSET_ORIGIN` from #lib/platform: PUBLIC_SITE_URL, baked
 * in at build by the same reading the app's CSP img-src admits). Anything
 * else — an icon, a mark, an emblem, an already-absolute URL, `data:`/`blob:` —
 * is left alone.
 *
 * Apply it where an `<img>`'s `src`/`srcset` is built, never inside the pure
 * helpers (`coverArt`, `portraits`) that also feed scripts, the share cards and
 * the offline cache, which all want the site path.
 *
 * One exception in the app: an image saved with a downloaded book (its cover,
 * the cover's variants, its illustrations) loads from the phone's copy —
 * `localAsset`, #lib/appOffline — so the book reads with its pictures offline.
 * That map is reactive, so a picture switches over when its book is
 * downloaded or removed.
 */
import { localAsset } from '#lib/appOffline.svelte.ts';
import { APP_ASSET_ORIGIN, IS_APP } from '#lib/platform/index.ts';
import { KEEP_LOCAL, REMOTE_DIRS } from '../../app-assets.js';

/** `path` against `origin` (an origin: no trailing slash) when the app does
 *  not bundle it; else `path`. Pure, so the rule is testable without an app
 *  build. (No module-level tables: the
 *  website's bundle drops this function whole, and a top-level `new RegExp`
 *  would stay behind as a side effect.) */
export function remoteAsset(path: string, origin: string): string {
	const [lead, dir, ...rest] = path.split('/');
	if (lead !== '' || !rest.length || !REMOTE_DIRS.includes(dir)) return path;
	if (KEEP_LOCAL.includes(path.slice(1).replace(/[?#].*$/, ''))) return path;
	return origin + path;
}

/** A `srcset`'s every candidate through `map`, descriptors kept. */
function mapSrcset(srcset: string, map: (url: string) => string): string {
	return srcset
		.split(',')
		.map((candidate) => {
			const [url, ...descriptors] = candidate.trim().split(/\s+/);
			return [map(url), ...descriptors].join(' ');
		})
		.join(', ');
}

/** Body HTML's `<img src>`s through `map`. The sanitizer admits only
 *  `src="/illustrations/…"` (library/sanitize.py), so a pattern finds every one. */
function mapHtml(html: string, map: (url: string) => string): string {
	return html.replace(/(<img\b[^>]*?\ssrc=")([^"]+)"/gi, (_, head, src) => `${head}${map(src)}"`);
}

/** A `srcset`'s every candidate through `remoteAsset`, descriptors kept. */
export function remoteSrcset(srcset: string, origin: string): string {
	return mapSrcset(srcset, (url) => remoteAsset(url, origin));
}

/** Server-sanitized body HTML with its `<img src>`s (in-chapter illustrations)
 *  through `remoteAsset`. */
export function remoteHtml(html: string, origin: string): string {
	return mapHtml(html, (src) => remoteAsset(src, origin));
}

/** In the app: the downloaded copy when there is one, else the website's.
 *
 *  A drawn ground asked for under its layout's key (`groundQuery`) was saved
 *  under its plain path, and may have been saved under an EARLIER design: the
 *  saved file is never refreshed. So online it comes from the website, where
 *  the key is what keeps ground and type in step, and only offline from the
 *  phone. The pattern is `groundQuery`'s shape, written out here rather than
 *  imported: this module is in every page's closure and coverLayouts is not. */
const appAsset = (path: string) =>
	localAsset(path) ??
	(globalThis.navigator?.onLine === false
		? localAsset(path.replace(/\?v=[a-z]+-[a-z]+$/, ''))
		: undefined) ??
	remoteAsset(path, APP_ASSET_ORIGIN);

/** An image path as this build should fetch it (see the header). */
export function assetUrl<T extends string | null | undefined>(path: T): T {
	return (IS_APP && path ? appAsset(path) : path) as T;
}

/** A `srcset` as this build should fetch it. */
export function assetSrcset<T extends string | null | undefined>(srcset: T): T {
	return (IS_APP && srcset ? mapSrcset(srcset, appAsset) : srcset) as T;
}

/** Body HTML whose images this build should fetch from where `assetUrl` says. */
export function assetHtml(html: string): string {
	return IS_APP && html ? mapHtml(html, appAsset) : html;
}
