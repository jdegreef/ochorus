/**
 * A chapter body that repeats its own title.
 *
 * Many imported chapters open on the printed book's heading — "THE AUTHOR'S
 * APOLOGY<br> FOR HIS BOOK" — directly under the reader's own <h1> of the same
 * words, so the title shows twice. This marks that echo `class="title-echo"`
 * (app.css hides it) at render time, never in the stored body.
 *
 * The paragraph index is `body.children` (bookmarks, highlights, `?p=N`), so
 * the mark may not add or remove a top-level element:
 * - a leading heading (<h1>-<h4>) whose words are the title gets the class;
 * - a leading run of bare text broken by exactly ONE <br> — the shape the
 *   PDF importer leaves — has that <br> replaced by one
 *   <span class="title-echo"> holding the run: still one element.
 * Anything else (bare text with no <br>, or several) is left as it was.
 */

const norm = (s: string) =>
	s
		.replace(/<[^>]+>/g, '')
		.replace(/&[#\w]+;/g, '')
		.normalize('NFKD')
		.replace(/\p{M}/gu, '')
		.toLowerCase()
		.replace(/[^\p{L}\p{N}]/gu, '');

const HEADING = /^(\s*<h([1-4])\b)([^>]*)>([\s\S]*?)<\/h\2>/i;
const BR = /<br\b[^>]*>/gi;

/** `html` with a leading repeat of `title` marked `title-echo`. */
export function markTitleEcho(html: string, title: string | null | undefined): string {
	if (!html || !title) return html;
	const want = norm(title);
	if (want.length < 3) return html;

	const h = HEADING.exec(html);
	if (h) {
		if (norm(h[4]) !== want || /\bclass\s*=/i.test(h[3])) return html;
		return `${h[1]} class="title-echo"${h[3]}>` + html.slice(h[1].length + h[3].length + 1);
	}

	const first = html.search(/<(?!br\b)[a-z]/i);
	const head = first < 0 ? html : html.slice(0, first);
	if (
		!head.trim() ||
		(head.match(BR) ?? []).length !== 1 ||
		/<(?!br\b|\/?(?:i|em|b|strong|span)\b)/i.test(head)
	)
		return html;
	if (norm(head) !== want) return html;
	const lead = head.match(/^\s*/)![0];
	return (
		`${lead}<span class="title-echo">${head.slice(lead.length).replace(BR, ' ')}</span>` +
		html.slice(head.length)
	);
}
