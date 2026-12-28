import type { OnNavigate } from '$app/navigation';
import { canViewTransition, ignoreSkip } from './crossfade';

/**
 * A gentle slide between neighbouring chapters (beauty review #53): Next
 * slides the old chapter out toward the reading start and the new one in from
 * the end, Previous the other way, while the reader's chrome holds still.
 *
 * Only the chapter's <article> carries the transition name, and only for the
 * length of one turn, so the theme crossfade and the cover flight are
 * untouched. Skipped when a view transition may not run (no API, a hidden tab,
 * reduced motion — `canViewTransition`), in page mode, which turns pages its own
 * way, and for any navigation that is not chapter N to N±1 of one book.
 * The slide itself is `::view-transition-*(chapter)` in app.css.
 */
const CHAPTER_ROUTE = '/books/[slug]/[order]';
const NAME = 'chapter';
const ARTICLE = 'article.reading-article';

/** 'next' or 'prev' for a turn to a neighbouring chapter of the same book,
 *  else null. */
export function turnDirection(nav: Pick<OnNavigate, 'from' | 'to'>): 'next' | 'prev' | null {
	const { from, to } = nav;
	if (from?.route.id !== CHAPTER_ROUTE || to?.route.id !== CHAPTER_ROUTE) return null;
	if (from.params?.slug !== to.params?.slug) return null;
	// A language switch keeps the chapter; it is not a turn.
	if (from.url.pathname.split('/')[1] !== to.url.pathname.split('/')[1]) return null;
	const a = Number(from.params?.order);
	const b = Number(to.params?.order);
	if (!Number.isFinite(a) || !Number.isFinite(b)) return null;
	if (b === a + 1) return 'next';
	if (b === a - 1) return 'prev';
	return null;
}

/** The layout's onNavigate: slide a chapter turn, or return nothing and let
 *  the navigation happen as usual. */
export function turnChapter(nav: OnNavigate): Promise<void> | void {
	const dir = turnDirection(nav);
	if (!dir || !canViewTransition()) return;
	const article = document.querySelector<HTMLElement>(ARTICLE);
	if (!article || article.classList.contains('paged')) return;

	const root = document.documentElement;
	root.dataset.turn = dir;
	article.style.viewTransitionName = NAME;
	const clear = () => {
		delete root.dataset.turn;
		document.querySelector<HTMLElement>(ARTICLE)?.style.removeProperty('view-transition-name');
		article.style.removeProperty('view-transition-name');
	};

	return new Promise<void>((resolve) => {
		const t = document.startViewTransition(async () => {
			resolve();
			try {
				await nav.complete;
			} catch {
				return;
			}
			const next = document.querySelector<HTMLElement>(ARTICLE);
			if (next && next !== article) {
				article.style.removeProperty('view-transition-name');
				next.style.viewTransitionName = NAME;
			}
		});
		ignoreSkip(t);
		t.finished.then(clear, clear);
	});
}
