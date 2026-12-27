import { SITE_URL } from '#lib/config.ts';
import { appOnlyDisallows, blockedGroupLines, userAgentLines } from '#lib/robots.ts';

export const prerender = true;

export function GET() {
	const body = [
		// One group for every crawler, AI agents named — see #lib/robots.
		...userAgentLines(),
		'Allow: /',
		// Account/admin shells and search results, in every locale — see #lib/robots.
		...appOnlyDisallows(),
		// NO blank line before the next block: a blank line TERMINATES a record
		// in robots.txt, so anything after one belongs to no user-agent. The
		// rules below have to stay inside the `User-agent: *` group above.
		//
		// The domain ran a WordPress site before this app, and Googlebot is
		// still working through its corpse: /wp-content/ PDFs, /wp-includes/
		// scripts and ?p= post ids make up nearly all of "Crawled - currently
		// not indexed". None of it exists any more (it answered 200 with the SPA
		// shell until render.yaml dropped its catch-all; now a 404), and each
		// fetch is crawl budget NOT spent on the chapter pages that are the
		// actual reason this site should rank.
		'Disallow: /wp-content/',
		'Disallow: /wp-includes/',
		'Disallow: /wp-admin/',
		'Disallow: /wp-json/',
		'Disallow: /*?p=',
		'Disallow: /*/feed/',
		'',
		// Crawlers that send no reader back, shut out of everything — see #lib/robots.
		...blockedGroupLines(),
		'',
		`Sitemap: ${SITE_URL}/sitemap.xml`,
		// A plain-Markdown map of the site for AI assistants (llmstxt.org).
		`# LLMs: ${SITE_URL}/llms.txt`,
		// The Atom feed is discovered via the <link rel="alternate"> in the app
		// shell, not here: `Feed:` is not a robots.txt directive, so a validator
		// (and Lighthouse) flags the file as invalid, which risks the whole file
		// being distrusted. Leave it as a comment for a human reader only.
		`# Feed: ${SITE_URL}/feed.xml`,
		''
	].join('\n');
	return new Response(body, { headers: { 'content-type': 'text/plain' } });
}
