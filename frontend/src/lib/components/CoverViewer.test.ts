import { flushSync, mount, unmount } from 'svelte';
import { afterEach, describe, expect, it, vi } from 'vitest';

import CoverViewer from './CoverViewer.svelte';
import type { BookSummary } from '#lib/library-public.ts';

/**
 * The book page's full-cover view: the cover whole and large, so its small
 * type can be read. These pin what makes it usable — the file itself rather
 * than a small variant, and every way out (Escape, Close, a tap off the cover).
 */
const book = (over: Partial<BookSummary> = {}): BookSummary =>
	({
		slug: 'coram-deo',
		title: 'Coram Deo',
		subtitle: 'Living every day before the face of God',
		author: { slug: 'james-degreef', name: 'James DeGreef', birth_year: null },
		cover_url: '/covers/coram-deo.png',
		cover_color: '#1864ab',
		chapter_count: 31,
		word_count: 20000,
		language: 'en',
		source_type: 'original',
		...over
	}) as BookSummary;

let component: Record<string, unknown> | undefined;

type Props = { book: BookSummary; onClose: () => void; onSeePainting?: () => void };

const render = (props: Props) => {
	component = mount(CoverViewer, { target: document.body, props }) as Record<string, unknown>;
	flushSync();
	return document.querySelector<HTMLElement>('.cover-viewer')!;
};

afterEach(() => {
	if (component) unmount(component);
	component = undefined;
	document.body.innerHTML = '';
});

describe('CoverViewer', () => {
	it('is a named modal dialog', () => {
		const dialog = render({ book: book(), onClose: () => {} });
		expect(dialog.getAttribute('role')).toBe('dialog');
		expect(dialog.getAttribute('aria-modal')).toBe('true');
		expect(dialog.getAttribute('aria-label')).toContain('Coram Deo');
	});

	it('shows the cover file itself, not the srcset variants', () => {
		const dialog = render({ book: book(), onClose: () => {} });
		const img = dialog.querySelector('img')!;
		expect(img.getAttribute('src')).toContain('/covers/coram-deo.png');
		expect(img.hasAttribute('srcset')).toBe(false);
		// A designed raster's words are in its pixels, so the image carries the alt.
		expect(img.getAttribute('alt')).toContain('Coram Deo');
	});

	it('closes on Escape, on Close and on a tap off the cover — not on the cover', () => {
		const onClose = vi.fn();
		const dialog = render({ book: book(), onClose });

		dialog.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
		expect(onClose).toHaveBeenCalledTimes(1);

		dialog.querySelector<HTMLButtonElement>('.cover-viewer-close')!.click();
		expect(onClose).toHaveBeenCalledTimes(2);

		dialog.querySelector<HTMLElement>('.cover-viewer-cover')!.click();
		expect(onClose).toHaveBeenCalledTimes(2);

		dialog.click();
		expect(onClose).toHaveBeenCalledTimes(3);
	});

	it('offers the painting only when there is one', () => {
		let dialog = render({ book: book(), onClose: () => {} });
		expect(dialog.querySelectorAll('button')).toHaveLength(1);
		unmount(component!);
		component = undefined;

		const onSeePainting = vi.fn();
		dialog = render({ book: book(), onClose: () => {}, onSeePainting });
		const buttons = dialog.querySelectorAll('button');
		expect(buttons).toHaveLength(2);
		buttons[0].click();
		expect(onSeePainting).toHaveBeenCalledOnce();
	});
});
