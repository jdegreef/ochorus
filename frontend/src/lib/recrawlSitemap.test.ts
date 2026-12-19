import { describe, expect, it } from 'vitest';
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
	disallowed,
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
});
