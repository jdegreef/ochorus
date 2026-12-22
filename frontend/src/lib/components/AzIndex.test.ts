import { mount, unmount } from 'svelte';
import { afterEach, describe, expect, it } from 'vitest';

import AzIndex from './AzIndex.svelte';

/**
 * The hub's A–Z fold exists so a crawler reaches EVERY work from /books/ and
 * /sermons/, not only the shelf's first page. So: every item is a real <a href>
 * in the markup even while the fold is closed, sorted by the page language.
 */
let app: ReturnType<typeof mount> | undefined;
afterEach(() => {
	if (app) unmount(app);
	app = undefined;
	document.body.innerHTML = '';
});

const items = [
	{ href: '/books/the-way-to-god/', title: 'The Way to God', byline: 'D. L. Moody' },
	{ href: '/books/abide-in-christ/', title: 'Abide in Christ', byline: 'Andrew Murray' },
	{ href: '/books/humility-2/', title: 'Humility', byline: '' }
];

describe('AzIndex', () => {
	it('links every item, closed, in title order', () => {
		app = mount(AzIndex, {
			target: document.body,
			props: { items, label: 'All books, A to Z', lang: 'en' }
		});
		const details = document.querySelector('details')!;
		expect(details.open).toBe(false);
		const hrefs = [...details.querySelectorAll('a')].map((a) => a.getAttribute('href'));
		expect(hrefs).toEqual([
			'/books/abide-in-christ/',
			'/books/humility-2/',
			'/books/the-way-to-god/'
		]);
		expect(details.querySelector('summary')!.textContent).toContain('3');
		expect(details.textContent).toContain('· Andrew Murray');
	});

	it('renders nothing for an empty hub', () => {
		app = mount(AzIndex, {
			target: document.body,
			props: { items: [], label: 'All books, A to Z', lang: 'en' }
		});
		expect(document.querySelector('details')).toBeNull();
	});
});
