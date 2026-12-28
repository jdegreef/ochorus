import { flushSync, mount, unmount } from 'svelte';
import { afterEach, describe, expect, it, vi } from 'vitest';

// The card's Quote-card button hands the branded PNG renderer the SAME source
// line the copy text uses. Mock the renderer (it is pure canvas, which jsdom
// has no context for) and assert the attribution it receives, because a card
// that leaves the site under the wrong citation is the one failure this whole
// component exists to prevent.
vi.mock('#lib/quoteCard.ts', () => ({
	shareQuoteCard: vi.fn(() => Promise.resolve('downloaded' as const))
}));

import QuoteCard from './QuoteCard.svelte';
import { shareQuoteCard } from '#lib/quoteCard.ts';
import type { Quote } from '#lib/library-public.ts';

const mockShare = vi.mocked(shareQuoteCard);

const quote = (over: Partial<Quote> = {}, source: Partial<Quote['source']> = {}): Quote => ({
	slug: 'faith-does-not-deliver',
	text: 'Faith does not deliver us from the chisel or hammer of the Divine sculptor.',
	paragraph: 45,
	source: {
		kind: 'chapter',
		slug: 'he-holds-my-tomorrows',
		title: 'Chapter 16',
		work: 'He Holds My Tomorrows',
		order: 16,
		cover_color: '#6f9d8b',
		...source
	},
	...over
});

let target: HTMLElement;
let component: Record<string, unknown> | undefined;

const render = (props: { quote: Quote; authorName: string; cite: string }): HTMLElement => {
	teardown();
	target = document.createElement('div');
	document.body.appendChild(target);
	component = mount(QuoteCard, { target, props }) as Record<string, unknown>;
	return target;
};

const teardown = () => {
	if (component) unmount(component);
	target?.remove();
	component = undefined;
};

const button = (el: HTMLElement, label: string) =>
	[...el.querySelectorAll('button')].find((b) => b.textContent?.trim() === label);

/** Opens Share if it is closed, and finds "Quote card" in its menu. */
const cardButton = (el: HTMLElement): HTMLButtonElement => {
	if (!button(el, 'Quote card')) {
		button(el, 'Share')?.click();
		flushSync();
	}
	const btn = button(el, 'Quote card');
	if (!btn) throw new Error('Quote card button not found');
	return btn;
};

afterEach(() => {
	teardown();
	mockShare.mockClear();
});

describe('the quote card offers a shareable Quote card', () => {
	it('keeps Quote card and Postcard behind one Share button', () => {
		const el = render({
			quote: quote(),
			authorName: 'Gareth Evans',
			cite: 'Chapter 16 ¶45'
		});
		expect(button(el, 'Quote card')).toBeUndefined();
		expect(cardButton(el)).toBeTruthy();
		expect(button(el, 'Postcard')).toBeTruthy();
	});

	it('shares the line with author and "Work, chapter N" as its source', async () => {
		const el = render({
			quote: quote(),
			authorName: 'Gareth Evans',
			cite: 'Chapter 16 ¶45'
		});
		cardButton(el).click();
		// The handler dynamically imports the renderer before calling it, so wait
		// for the call rather than flushing a single microtask.
		await vi.waitFor(() => expect(mockShare).toHaveBeenCalledTimes(1));
		expect(mockShare).toHaveBeenCalledWith({
			quote: 'Faith does not deliver us from the chisel or hammer of the Divine sculptor.',
			author: 'Gareth Evans',
			source: 'He Holds My Tomorrows, chapter 16',
			site: 'ochorus.com'
		});
	});

	it('omits the chapter for a sermon (order null)', async () => {
		const el = render({
			quote: quote({ paragraph: 7 }, { kind: 'sermon', order: null, work: 'A Sermon on Faith' }),
			authorName: 'Gareth Evans',
			cite: 'A Sermon on Faith'
		});
		cardButton(el).click();
		await vi.waitFor(() =>
			expect(mockShare).toHaveBeenCalledWith(
				expect.objectContaining({ source: 'A Sermon on Faith' })
			)
		);
	});
});
