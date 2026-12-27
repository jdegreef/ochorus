import { HEADER_OFFSET, popoverPlacement } from '#lib/reading.ts';

/** The line a reading popover hangs from: its bottom edge in page coordinates
 *  (what the popover stores keep) and its height. */
export interface PopoverAnchor {
	top: number;
	height: number;
}

/**
 * Keep a reading popover (a verse, a definition) on the screen vertically:
 * below its line when it fits there, above when it doesn't, and scrolling
 * inside itself when it fits neither way. In the paged reader the page can't
 * scroll, so whatever ran past the bottom edge was unreachable. Re-measured as
 * the text arrives, since the popover opens on a one-line placeholder.
 */
export function fitPopover(node: HTMLElement, anchor: PopoverAnchor) {
	function place() {
		node.style.maxHeight = '';
		const { top, maxHeight } = popoverPlacement({
			lineBottom: anchor.top - window.scrollY,
			lineHeight: anchor.height,
			height: node.offsetHeight,
			viewport: window.innerHeight,
			header: HEADER_OFFSET
		});
		node.style.top = `${top + window.scrollY}px`;
		node.style.maxHeight = `${maxHeight}px`;
	}
	const ro = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(place);
	// The popover's own box stops growing once capped, so its children are
	// watched for arriving text; a changed set of children is a new text.
	const mo = typeof MutationObserver === 'undefined' ? null : new MutationObserver(place);
	place();
	ro?.observe(node);
	mo?.observe(node, { childList: true, subtree: true, characterData: true });
	return {
		update(next: PopoverAnchor) {
			anchor = next;
			place();
		},
		destroy() {
			ro?.disconnect();
			mo?.disconnect();
		}
	};
}
