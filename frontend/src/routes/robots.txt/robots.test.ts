import { describe, expect, it } from 'vitest';
import { GET } from './+server';

/**
 * The whole robots.txt as Google reads it. A broken robots.txt is the one file
 * that can take every page out of Google at once, so these check the file the
 * build ships rather than its parts ($lib/robots.test.ts covers those).
 */
const body = await GET().text();

/** The rules of the group Googlebot obeys: its own if named, else `*`. */
function groupFor(agent: string): string[][] {
	const groups: { agents: string[]; rules: string[][] }[] = [];
	let current: { agents: string[]; rules: string[][] } | null = null;
	for (const raw of body.split('\n')) {
		const line = raw.replace(/#.*/, '').trim();
		if (!line) continue;
		const [field, ...rest] = line.split(':');
		const key = field.trim().toLowerCase();
		const value = rest.join(':').trim();
		if (key === 'user-agent') {
			if (!current || current.rules.length) groups.push((current = { agents: [], rules: [] }));
			current.agents.push(value.toLowerCase());
		} else if ((key === 'allow' || key === 'disallow') && current) {
			current.rules.push([key, value]);
		}
	}
	const own = groups.find((g) => g.agents.includes(agent.toLowerCase()));
	return (own ?? groups.find((g) => g.agents.includes('*')))?.rules ?? [];
}

/** Google's matching: the longest matching rule wins, Allow on a tie. */
function allowed(agent: string, path: string): boolean {
	let best: [number, boolean] = [-1, true];
	for (const [kind, pattern] of groupFor(agent)) {
		if (!pattern) continue;
		const re = new RegExp(
			'^' +
				pattern
					.replace(/[.+?^${}()|[\]\\]/g, (c) => (c === '$' ? c : `\\${c}`))
					.replace(/\*/g, '.*')
					.replace(/\\\$$/, '$')
		);
		if (!re.test(path)) continue;
		const allow = kind === 'allow';
		if (pattern.length > best[0] || (pattern.length === best[0] && allow)) {
			best = [pattern.length, allow];
		}
	}
	return best[1];
}

describe('robots.txt as Googlebot reads it', () => {
	it('stays far under the 500 KiB Google reads (past that it ignores the rest)', () => {
		expect(new TextEncoder().encode(body).length).toBeLessThan(100 * 1024);
	});

	it('lets Googlebot reach every kind of content page, in every language', () => {
		for (const path of [
			'/',
			'/books/',
			'/books/a-hidden-fire/',
			'/books/a-hidden-fire/1/',
			'/sermons/',
			'/articles/',
			'/authors/',
			'/es/books/',
			'/sw/sermons/',
			'/search',
			'/sitemap.xml',
			'/covers/a-hidden-fire.webp',
			'/_app/immutable/entry/app.js'
		]) {
			expect(allowed('Googlebot', path), path).toBe(true);
			expect(allowed('Bingbot', path), path).toBe(true);
		}
	});

	it('still keeps Googlebot out of what it should not crawl', () => {
		for (const path of ['/admin', '/search?q=grace', '/es/search?q=gracia', '/wp-content/x.pdf']) {
			expect(allowed('Googlebot', path), path).toBe(false);
		}
	});

	it('names the sitemap', () => {
		expect(body).toMatch(/^Sitemap: https?:\/\/\S+\/sitemap\.xml$/m);
	});
});
