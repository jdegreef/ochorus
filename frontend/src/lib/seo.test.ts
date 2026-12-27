import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import {
	hreflangExact,
	hreflangTag,
	chapterHreflang,
	absUrl,
	jsonLd,
	breadcrumb,
	fitList,
	breadcrumbLd,
	collectionPage,
	faqPage,
	hreflangFor,
	organizationLd,
	itemList,
	toQa
} from './seo';
import { SITE_URL } from './config';

describe('absUrl', () => {
	it('makes a root-relative path absolute against the site origin', () => {
		// Detail paths gain the trailing slash — the non-slash form is the empty
		// SPA shell, so it must never be emitted as an absolute/canonical URL.
		expect(absUrl('/books/humility')).toBe(`${SITE_URL}/books/humility/`);
	});

	it('adds the leading slash when a path lacks one', () => {
		expect(absUrl('covers/x.png')).toBe(`${SITE_URL}/covers/x.png`);
	});

	it('passes an already-absolute URL through unchanged', () => {
		expect(absUrl('https://cdn.example.com/a.jpg')).toBe('https://cdn.example.com/a.jpg');
		expect(absUrl('http://x.test/y')).toBe('http://x.test/y');
	});

	it('returns the bare origin for an empty path', () => {
		expect(absUrl('')).toBe(SITE_URL);
	});
});

describe('jsonLd', () => {
	it('wraps data in an ld+json script tag', () => {
		const out = jsonLd({ '@type': 'Thing', name: 'x' });
		expect(out.startsWith('<script type="application/ld+json">')).toBe(true);
		expect(out.endsWith('</script>')).toBe(true);
	});

	it('escapes < so content can never break out of the script tag', () => {
		const out = jsonLd({ name: 'a </script><b>evil</b>' });
		// No literal "<" survives in the serialized JSON payload — only in the
		// wrapper tags themselves.
		const inner = out.slice('<script type="application/ld+json">'.length, -'</script>'.length);
		expect(inner).not.toContain('<');
		expect(inner).toContain('\\u003c');
	});

	it('round-trips to the original object once unescaped', () => {
		const data = { '@type': 'Article', headline: 'Faith < Hope' };
		const inner = jsonLd(data).replace(/^<script[^>]*>/, '').replace(/<\/script>$/, '');
		expect(JSON.parse(inner.replace(/\\u003c/g, '<'))).toEqual(data);
	});
});

describe('hreflangFor', () => {
	// Locale order follows the canonical set (en, es, sw, lg, pt, ar, hi, uk); en is
	// unprefixed, other locales carry a /<loc> prefix (localizeHref's behaviour).
	it('emits an alternate only for the locales the work exists in', () => {
		const { alternates } = hreflangFor('/books/humility/', ['en', 'sw']);
		expect(alternates.map((a) => a.loc)).toEqual(['en', 'sw']);
		expect(alternates[0].href).toBe(`${SITE_URL}/books/humility/`);
		expect(alternates[1].href).toContain(`${SITE_URL}/sw/books/humility`);
	});

	it('points x-default at the English URL when the work exists in English', () => {
		const { alternates, xDefault } = hreflangFor('/books/humility/', ['en', 'lg']);
		// x-default mirrors the English alternate's href exactly.
		expect(xDefault).toBe(alternates.find((a) => a.loc === 'en')!.href);
		expect(xDefault).toBe(`${SITE_URL}/books/humility/`);
	});

	it('points x-default at the first available locale when English is absent', () => {
		// A work translated to Swahili + Luganda but never published in English:
		// x-default must not claim an English URL that would soft-404 — it points
		// at the first available locale (the Swahili alternate) instead.
		const { alternates, xDefault } = hreflangFor('/sermons/himself/', ['sw', 'lg']);
		expect(alternates.map((a) => a.loc)).toEqual(['sw', 'lg']);
		expect(xDefault).toBe(alternates[0].href);
		expect(xDefault).toContain('/sw/sermons/himself');
	});

	it('ignores unknown/foreign locale codes from the API', () => {
		const { alternates } = hreflangFor('/plans/prayer/', ['en', 'fr', 'es']);
		expect(alternates.map((a) => a.loc)).toEqual(['en', 'es']);
	});

	it('falls back to the ADVERTISED locales when availability is empty (older API)', () => {
		// Never to every UI locale: this branch fires exactly when we know least
		// about what exists, so it must not invent an alternate for a locale that
		// has no content (ar today — wired in the UI, nothing to read; pt joined
		// the advertised set once it gained its first book).
		const { alternates, xDefault } = hreflangFor('/books/humility/', []);
		expect(alternates.map((a) => a.loc)).toEqual(['en', 'es', 'sw', 'lg', 'pt']);
		expect(xDefault).toBe(`${SITE_URL}/books/humility/`);
	});

	it('never advertises an unadvertised locale, even if the API reports it available', () => {
		// ar is wired in the UI but has no content yet; the API reporting it
		// available must not make it an alternate until it is advertised.
		const { alternates } = hreflangFor('/sermons/x/', ['en', 'ar']);
		expect(alternates.map((a) => a.loc)).toEqual(['en']);
	});
});

describe('itemList', () => {
	it('builds a positioned ItemList with absolute item URLs', () => {
		const out = itemList('Books', [
			{ name: 'Humility', url: '/books/humility' },
			{ name: 'All of Grace', url: '/books/all-of-grace' }
		]);
		const inner = out.replace(/^<script[^>]*>/, '').replace(/<\/script>$/, '');
		const data = JSON.parse(inner.replace(/\\u003c/g, '<'));
		expect(data['@type']).toBe('ItemList');
		expect(data.numberOfItems).toBe(2);
		expect(data.itemListElement[0]).toMatchObject({
			position: 1,
			name: 'Humility',
			url: `${SITE_URL}/books/humility/`
		});
		expect(data.itemListElement[1].position).toBe(2);
	});

	it('wraps the payload as an ld+json script', () => {
		const out = itemList('Empty', []);
		expect(out.startsWith('<script type="application/ld+json">')).toBe(true);
		expect(out.endsWith('</script>')).toBe(true);
	});
});

describe('collectionPage', () => {
	it('wraps the works as an ItemList hung off the page entity', () => {
		const out = collectionPage({
			name: 'Sermons',
			description: 'Classic Christian sermons.',
			url: `${SITE_URL}/sermons`,
			items: [
				{ name: 'Christ All in All', url: '/sermons/christ-all-in-all' },
				{ name: 'Himself', url: '/sermons/himself' }
			]
		});
		const inner = out.replace(/^<script[^>]*>/, '').replace(/<\/script>$/, '');
		const data = JSON.parse(inner.replace(/\\u003c/g, '<'));
		expect(data['@type']).toBe('CollectionPage');
		// url is an already-absolute canonical — passed through, not double-slashed.
		expect(data.url).toBe(`${SITE_URL}/sermons`);
		expect(data.isAccessibleForFree).toBe(true);
		// The list lives as mainEntity, not a floating top-level graph, and its
		// items reuse itemList()'s positioned-ListItem shape with absolute URLs.
		expect(data.mainEntity['@type']).toBe('ItemList');
		expect(data.mainEntity.numberOfItems).toBe(2);
		expect(data.mainEntity.itemListElement[0]).toMatchObject({
			position: 1,
			name: 'Christ All in All',
			url: `${SITE_URL}/sermons/christ-all-in-all/`
		});
		// The embedded list carries no name of its own — the CollectionPage names it.
		expect(data.mainEntity.name).toBeUndefined();
	});
});

describe('breadcrumb', () => {
	it('builds a positioned BreadcrumbList with absolute item URLs', () => {
		const bc = breadcrumb([
			{ name: 'Home', url: '/' },
			{ name: 'Books', url: '/books' },
			{ name: 'Humility', url: '/books/humility' }
		]);
		expect(bc['@type']).toBe('BreadcrumbList');
		expect(bc.itemListElement).toHaveLength(3);
		expect(bc.itemListElement[0]).toMatchObject({ position: 1, name: 'Home', item: `${SITE_URL}/` });
		expect(bc.itemListElement[2]).toMatchObject({
			position: 3,
			name: 'Humility',
			item: `${SITE_URL}/books/humility/`
		});
	});
});

describe('breadcrumbLd', () => {
	it('bridges the Breadcrumb `href` field into the schema `url`', () => {
		// The one thing the helper adds over breadcrumb(): it reads a Breadcrumb
		// trail's `href`, not `url`, so a page can feed the same {name, href} array
		// to both the visible <Breadcrumb> and the head — the field-name mismatch
		// that the old hand-typed `crumbs.map` shipped wrong with no error.
		const out = breadcrumbLd([{ name: 'Humility', href: '/books/humility' }]);
		const inner = out.replace(/^<script[^>]*>/, '').replace(/<\/script>$/, '');
		const data = JSON.parse(inner.replace(/\\u003c/g, '<'));
		expect(data.itemListElement[0].item).toBe(`${SITE_URL}/books/humility/`);
	});
});

describe('faqPage', () => {
	const parse = (out: string) =>
		JSON.parse(
			out
				.replace(/^<script[^>]*>/, '')
				.replace(/<\/script>$/, '')
				.replace(/\\u003c/g, '<')
		);

	it('maps each {q, a} to a Question with a single accepted Answer', () => {
		const out = faqPage([
			{ q: 'When did A. B. Simpson live?', a: 'A. B. Simpson lived from 1843 to 1919.' },
			{ q: 'Where can I read the books?', a: 'Free on Ochorus, without an account.' }
		]);
		const data = parse(out);
		expect(data['@type']).toBe('FAQPage');
		expect(data.mainEntity).toHaveLength(2);
		expect(data.mainEntity[0]).toMatchObject({
			'@type': 'Question',
			name: 'When did A. B. Simpson live?',
			acceptedAnswer: { '@type': 'Answer', text: 'A. B. Simpson lived from 1843 to 1919.' }
		});
	});

	it('escapes < so answer/question prose cannot break out of the script tag', () => {
		// Same guarantee jsonLd() gives every block — asserted here because a FAQ
		// answer is free author-derived prose, the likeliest place a stray `<` lands.
		const out = faqPage([{ q: 'A <b>bold</b> question?', a: 'An <i>answer</i>.' }]);
		expect(out).not.toMatch(/<b>|<i>/);
		expect(parse(out).mainEntity[0].name).toBe('A <b>bold</b> question?');
	});
});

describe('hreflangExact', () => {
	it('names exactly the advertised locales it is given', () => {
		const h = hreflangExact('/authors/x/', ['en', 'sw', 'not-a-locale'])!;
		expect(h.alternates.map((a) => a.loc)).toEqual(['en', 'sw']);
		expect(h.xDefault).toBe(`${SITE_URL}/authors/x/`);
	});

	it('is null, not every locale, when none of them is advertised', () => {
		// hreflangFor treats an empty set as "unknown" and names every locale; for
		// an author page every one of those would be a noindexed sibling.
		expect(hreflangExact('/authors/x/', [])).toBeNull();
		expect(hreflangExact('/authors/x/', ['not-a-locale'])).toBeNull();
	});
});

describe('site entity and locale helpers', () => {
	it('names one publisher node, with a logo, by a stable @id', async () => {
		const { publisherLd, ORG_ID } = await import('./seo');
		const a = publisherLd();
		expect(a['@id']).toBe(ORG_ID);
		expect(a.logo.url).toMatch(/\/icons\/icon-512\.png$/);
		expect(publisherLd()).toEqual(a);
	});

	it('has an og:locale for every UI locale', async () => {
		const { OG_LOCALES } = await import('./seo');
		const { locales } = await import('#lib/paraglide/runtime.js');
		for (const l of locales) expect(OG_LOCALES[l], l).toMatch(/^[a-z]{2}_[A-Z]{2}$/);
	});

	it('derives book and person ids from the page URL', async () => {
		const { bookId, personId } = await import('./seo');
		expect(bookId('https://x/books/humility/')).toBe('https://x/books/humility/#book');
		expect(personId('https://x/authors/andrew-murray/')).toBe('https://x/authors/andrew-murray/#person');
	});

	it("names a byline's author node as an organization, a writer's as a person", async () => {
		const { authorNodeId } = await import('./seo');
		expect(authorNodeId('https://x/open-word-bible/', 'Organization')).toBe('https://x/open-word-bible/#organization');
		expect(authorNodeId('https://x/authors/andrew-murray/', 'Person')).toBe('https://x/authors/andrew-murray/#person');
	});
});

describe('toQa', () => {
	it('maps stored {question, answer} to the {q, a} the Q&A helpers take', () => {
		expect(toQa([{ question: 'Why?', answer: 'Because.' }])).toEqual([{ q: 'Why?', a: 'Because.' }]);
	});

	it('treats a missing set as empty', () => {
		expect(toQa(undefined)).toEqual([]);
		expect(toQa(null)).toEqual([]);
	});
});

describe('fitList', () => {
	it('names as many as fit, once each, and keeps the head when none do', () => {
		expect(fitList('Today', ['A', 'B', 'A'], 60)).toBe('Today: A, B');
		expect(fitList('Today', ['Alpha', 'Beta'], 14)).toBe('Today: Alpha');
		expect(fitList('Today', ['A very long name'], 10)).toBe('Today');
		expect(fitList('Today', [])).toBe('Today');
	});
});

describe('chapterHreflang', () => {
	const path = '/books/humility/1/';

	it('names English and the reviewed or native editions, never itself alone', () => {
		const h = chapterHreflang(path, ['en', 'es'], 'en');
		expect(h?.alternates.map((a) => a.loc)).toEqual(['en', 'es']);
		expect(h?.xDefault).toBe(`${SITE_URL}/books/humility/1/`);
		expect(chapterHreflang(path, ['en'], 'en')).toBeNull();
		expect(chapterHreflang(path, [], 'en')).toBeNull();
	});

	it('gives an AI-translated edition (not in the indexed set) no alternates', () => {
		expect(chapterHreflang(path, ['en', 'es'], 'sw')).toBeNull();
	});

	it('never names a locale the site does not advertise', () => {
		const h = chapterHreflang(path, ['en', 'es', 'xx'], 'es');
		expect(h?.alternates.map((a) => a.loc)).not.toContain('xx');
	});
});

describe('organizationLd', () => {
	it('points answer engines at the editorial standards page', () => {
		expect(organizationLd('About.', 'hi@example.org').publishingPrinciples).toBe(
			absUrl('/editorial')
		);
	});
});

describe('hreflangTag', () => {
	it('names the script for Chinese and leaves every other code as it is', () => {
		expect(hreflangTag('zh')).toBe('zh-Hans');
		expect(hreflangTag('ja')).toBe('ja');
		expect(hreflangTag('en')).toBe('en');
	});

	it('is what every hreflang attribute in a component prints', () => {
		// A bare `hreflang={a.loc}` would say "zh" where the sitemap says
		// "zh-Hans": mixed signals for one URL set.
		const walk = (dir: string): string[] =>
			readdirSync(dir).flatMap((f) => {
				const p = join(dir, f);
				return statSync(p).isDirectory() ? walk(p) : p.endsWith('.svelte') ? [p] : [];
			});
		const bare = walk(join(__dirname, '..'))
			.flatMap((f) =>
				[...readFileSync(f, 'utf8').matchAll(/hreflang=\{([\w.]+)\}/g)]
					// A bare name or member is a locale code; `null` and an Hreflang
					// object (`headHreflang`, Seo's own prop) are not.
					.filter((m) => !/^(null|\w*[hH]reflang)$/.test(m[1]))
					.map((m) => `${f}: ${m[1]}`)
			);
		expect(bare).toEqual([]);
	});
});
