import { describe, expect, it } from 'vitest';
import { markTitleEcho } from './titleEcho';

const count = (html: string) => {
	const d = document.createElement('div');
	d.innerHTML = html;
	return d.children.length;
};

describe('markTitleEcho', () => {
	// pilgrims-progress ch. 1, as the body reaches the reader.
	const APOLOGY =
		'THE AUTHOR’S APOLOGY<br> FOR HIS BOOK <p>WHEN at the first I took my pen in hand </p> <p>Thus for to write</p>';

	it('hides a bare-text heading that repeats the title, keeping the paragraph count', () => {
		const out = markTitleEcho(APOLOGY, "The Author's Apology for His Book");
		expect(
			out.startsWith('<span class="title-echo">THE AUTHOR’S APOLOGY  FOR HIS BOOK </span><p>')
		).toBe(true);
		expect(count(out)).toBe(count(APOLOGY));
	});

	it('marks a leading heading with the same words', () => {
		const html = '<h2>The First Stage</h2><p>As I walked</p>';
		expect(markTitleEcho(html, 'The First Stage')).toBe(
			'<h2 class="title-echo">The First Stage</h2><p>As I walked</p>'
		);
	});

	it.each([
		['a heading with other words', '<h2>Part One</h2><p>x</p>', 'The First Stage'],
		['bare text with no break', 'THE FIRST STAGE <p>x</p>', 'The First Stage'],
		['bare text with two breaks', 'THE<br>FIRST<br>STAGE<p>x</p>', 'The First Stage'],
		['a body opening on prose', '<p>The First Stage of the journey</p>', 'The First Stage'],
		['no title', APOLOGY, '']
	])('leaves %s alone', (_, html, title) => {
		expect(markTitleEcho(html, title)).toBe(html);
	});
});
