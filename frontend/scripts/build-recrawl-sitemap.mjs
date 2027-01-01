#!/usr/bin/env node
/**
 * Write build/sitemap-recrawl.xml: every built page that says `noindex`, for
 * Google to fetch again soon. TEMPORARY (Google recovery plan, phase 1,
 * 2026-12-19); delete this script and its `postbuild` step in early February
 * 2027, and remove the sitemap in Search Console.
 *
 * WHY. After the December 2026 core-update demotion we took ~25,000 pages out
 * of search: every Bible chapter (BIBLE_CHAPTERS_INDEXED), thin author,
 * scripture and glossary pages (#lib/thinPages), and the languages held back in
 * SEARCH_HOLD_LOCALES (#lib/advertised-locales). A noindex only counts once
 * Googlebot fetches the page again, and for low-priority URLs that can take
 * months. Submitting this list once in Search Console, every URL dated
 * RECRAWL_LASTMOD, asks for that fetch now.
 *
 * WHICH PAGES. Read off the built HTML itself, the one record that cannot
 * drift from the rules that wrote it: every index.html whose robots meta says
 * noindex. Left out: the SPA fallbacks (404.html, 200.html), the tombstones
 * (build-tombstones runs after this, and must stay last), a new translation
 * held until its release (`data-search-held`), and any path
 * robots.txt disallows (Google could not fetch it to see the noindex anyway).
 *
 * It is NOT linked from sitemap.xml: it advertises nothing. Over the protocol's
 * 50,000-URL cap it becomes a sitemap index over sitemap-recrawl-1.xml, -2.xml
 * …, so the one address James submits still covers every page.
 *
 *   node scripts/build-recrawl-sitemap.mjs [buildDir]
 */
import {
	closeSync,
	existsSync,
	openSync,
	readdirSync,
	readFileSync,
	readSync,
	writeFileSync
} from 'node:fs';
import { join, relative, sep } from 'node:path';

export const RECRAWL_LASTMOD = '2026-12-19';

/** A new translation waiting for its release (Seo.svelte `searchHeld`). Google
 *  was never asked to index it, so it is not asked to fetch it again either. */
const HELD = /<meta\s+name="robots"[^>]*\sdata-search-held/i;

const NOINDEX = /<meta\s+name="robots"\s+content="[^"]*noindex/i;

/**
 * Every index.html under `dir`, as a site path ('/books/x/').
 * @param {string} dir
 * @param {string} [root]
 * @returns {Generator<{ file: string, path: string }>}
 */
function* pages(dir, root = dir) {
	for (const e of readdirSync(dir, { withFileTypes: true })) {
		const p = join(dir, e.name);
		if (e.isDirectory()) yield* pages(p, root);
		else if (e.name === 'index.html') {
			const rel = relative(root, dir).split(sep).join('/');
			yield { file: p, path: rel ? `/${rel}/` : '/' };
		}
	}
}

/**
 * The Disallow prefixes that apply to Googlebot: those of every robots.txt
 * group naming `*` or `Googlebot`. Groups for other bots (an SEO crawler's
 * `Disallow: /`) are not Google's rules and are skipped.
 * @param {string} robots
 * @returns {string[]}
 */
export function disallowed(robots) {
	/** @type {string[]} */
	const out = [];
	let agents = /** @type {string[]} */ ([]);
	let inRules = false;
	for (const raw of robots.split('\n')) {
		const line = raw.replace(/#.*/, '').trim();
		const m = line.match(/^([a-z-]+)\s*:\s*(.*)$/i);
		if (!m) continue;
		const [key, value] = [m[1].toLowerCase(), m[2].trim()];
		if (key === 'user-agent') {
			if (inRules) agents = [];
			inRules = false;
			agents.push(value.toLowerCase());
		} else {
			inRules = true;
			const google = agents.some((a) => a === '*' || a === 'googlebot');
			if (key === 'disallow' && value && google) out.push(value);
		}
	}
	return out;
}

/** The protocol's cap on URLs in one sitemap file. */
export const MAX_URLS = 50000;

/**
 * @param {string[]} list
 * @param {number} size
 * @returns {string[][]}
 */
export const chunk = (list, size) =>
	Array.from({ length: Math.ceil(list.length / size) }, (_, i) =>
		list.slice(i * size, (i + 1) * size)
	);

/** @param {string[]} files */
export function recrawlIndexXml(files) {
	return (
		'<?xml version="1.0" encoding="UTF-8"?>\n' +
		'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
		files
			.map((f) => `  <sitemap><loc>${f}</loc><lastmod>${RECRAWL_LASTMOD}</lastmod></sitemap>`)
			.join('\n') +
		'\n</sitemapindex>\n'
	);
}

/** @param {string[]} urls */
export function recrawlXml(urls) {
	return (
		'<?xml version="1.0" encoding="UTF-8"?>\n' +
		'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
		urls
			.map((u) => `  <url><loc>${u}</loc><lastmod>${RECRAWL_LASTMOD}</lastmod></url>`)
			.join('\n') +
		'\n</urlset>\n'
	);
}

/**
 * A page's <head>, read in 64 KB steps until `</head>` (or the end of the
 * file), so a ~50,000-page build is not read whole. The robots meta can sit
 * deep: `markUnadvertisedNoindex` adds it just before `</head>`, after the
 * JSON-LD, which is past 130 KB on the biggest hub pages.
 * @param {string} file
 */
function head(file) {
	const fd = openSync(file, 'r');
	try {
		const step = 64 * 1024;
		let text = '';
		for (let pos = 0; ; pos += step) {
			const buf = Buffer.alloc(step);
			const n = readSync(fd, buf, 0, step, pos);
			text += buf.toString('latin1', 0, n);
			if (n < step || text.includes('</head>')) return text;
		}
	} finally {
		closeSync(fd);
	}
}

/**
 * @param {string} buildDir
 * @returns {string[]}
 */
export function noindexedPaths(buildDir) {
	const robotsFile = join(buildDir, 'robots.txt');
	const blocked = existsSync(robotsFile) ? disallowed(readFileSync(robotsFile, 'utf8')) : [];
	const out = [];
	for (const { file, path } of pages(buildDir)) {
		if (blocked.some((b) => path.startsWith(b))) continue;
		const html = head(file);
		if (NOINDEX.test(html) && !HELD.test(html)) out.push(path);
	}
	return out.sort();
}

if (import.meta.url === `file://${process.argv[1]}`) {
	const buildDir = process.argv[2] || 'build';
	const site = (process.env.PUBLIC_SITE_URL || 'https://ochorus.com').replace(/\/+$/, '');
	const urls = noindexedPaths(buildDir).map((p) => site + encodeURI(p));
	const parts = chunk(urls, MAX_URLS);
	if (parts.length <= 1) {
		writeFileSync(join(buildDir, 'sitemap-recrawl.xml'), recrawlXml(urls));
	} else {
		parts.forEach((part, i) =>
			writeFileSync(join(buildDir, `sitemap-recrawl-${i + 1}.xml`), recrawlXml(part))
		);
		writeFileSync(
			join(buildDir, 'sitemap-recrawl.xml'),
			recrawlIndexXml(parts.map((_, i) => `${site}/sitemap-recrawl-${i + 1}.xml`))
		);
	}
	console.log(
		`recrawl sitemap: ${urls.length} noindexed pages in ${Math.max(parts.length, 1)} file(s)`
	);
}
