import { describe, expect, it } from 'vitest';
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
	chunk,
	disallowed,
	MAX_URLS,
	recrawlIndexXml,
	noindexedPaths,
	recrawlXml,
	RECRAWL_LASTMOD
} from '../../scripts/build-recrawl-sitemap.mjs';

const page = (dir: string, path: string, head: string) => {
	mkdirSync(join(dir, path), { recursive: true });
	writeFileSync(join(dir, path, 'index.html'), `<html><head>${head}</head><body></body></html>`);
};

describe('the temporary recrawl sitemap (Google recovery, 2026-12-19)', () => {
	it('lists the built pages that say noindex, and only those Google may fetch', () => {
		const dir = mkdtempSync(join(tmpdir(), 'recrawl-'));
		page(
			dir,
			'books/psalms/2',
			'<script>' + 'x'.repeat(40000) + '</script><meta name="robots" content="noindex" />'
		);
		page(dir, 'fa/books/x', '<meta name="robots" content="noindex, follow" />');
		page(dir, 'fr/books/new', '<meta name="robots" content="noindex" data-search-held=""/>');
		page(dir, 'books/humility', '<title>Humility</title>');
		page(dir, 'admin/users', '<meta name="robots" content="noindex" />');
		page(dir, '', '<meta name="googlebot" content="max-image-preview:large" />');
		writeFileSync(join(dir, 'robots.txt'), 'User-agent: *\nAllow: /\nDisallow: /admin\n');
		expect(noindexedPaths(dir)).toEqual(['/books/psalms/2/', '/fa/books/x/']);
	});

	it('reads only the robots.txt rules Googlebot obeys', () => {
		// The live file blocks SEO crawlers with `Disallow: /`; that group is not Google's.
		const robots =
			'User-agent: *\nUser-agent: GPTBot\nAllow: /\nDisallow: /admin\n\nUser-agent: AhrefsBot\nDisallow: /\n';
		expect(disallowed(robots)).toEqual(['/admin']);
	});

	it('dates every URL to the day the pages left search', () => {
		expect(recrawlXml(['https://ochorus.com/x/'])).toContain(
			`<url><loc>https://ochorus.com/x/</loc><lastmod>${RECRAWL_LASTMOD}</lastmod></url>`
		);
	});

	it('splits past the 50,000-URL cap behind one index address', () => {
		const parts = chunk(
			Array.from({ length: MAX_URLS + 2 }, (_, i) => `u${i}`),
			MAX_URLS
		);
		expect(parts.map((p: string[]) => p.length)).toEqual([MAX_URLS, 2]);
		expect(recrawlIndexXml(['https://ochorus.com/sitemap-recrawl-1.xml'])).toContain(
			'<sitemap><loc>https://ochorus.com/sitemap-recrawl-1.xml</loc>'
		);
	});
});
