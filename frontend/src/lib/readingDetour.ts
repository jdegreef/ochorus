import type { NavigationTarget } from '$app/navigation';
import { isReaderRoute } from './readerRoutes';
import { appNav } from './appNav.svelte';

export { default as ReadingReturn } from './components/ReadingReturn.svelte';

/**
 * "Back to reading" (app-navigation idea #4): a chapter or sermon left by a
 * link in its text — a glossary word, an author, a verse page — is offered
 * back (ReadingReturn) until the reader returns to a reading surface or
 * closes it. Loaded by the root layout once a reading surface opens, since
 * nothing can be a detour before that; kept off every other page's bundle.
 *
 * Not when the reader went Back, nor to the book's own page (its Continue
 * already does this), nor chapter to chapter, nor from the reader's own
 * controls (its bars and "⋯" menu are navs / menus), nor a redirect with no
 * tap behind it.
 */

let lastTap: { at: number; inText: boolean } | null = null;

document.addEventListener(
	'click',
	(e) => {
		const a = (e.target as Element | null)?.closest?.('a');
		if (a)
			lastTap = { at: Date.now(), inText: !a.closest('nav, header, .account-menu, [role="menu"]') };
	},
	true
);

export function noteDetour(
	from: NavigationTarget | null,
	to: NavigationTarget | null,
	type: string,
	data: { chapter?: { book_title?: string }; sermon?: { title?: string } }
) {
	if (type === 'popstate' || type === 'leave' || !from || !to) return;
	if (!lastTap || Date.now() - lastTap.at > 1500 || !lastTap.inText) return;
	if (!isReaderRoute(from.route.id) || isReaderRoute(to.route.id)) return;
	if (to.route.id === '/books/[slug]' && to.params?.slug === from.params?.slug) return;
	const title = data.chapter?.book_title ?? data.sermon?.title;
	if (title) appNav.detour = { href: from.url.pathname + from.url.search, title };
}
