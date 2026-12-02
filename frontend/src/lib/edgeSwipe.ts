/**
 * Geometry for the home-screen app's edge swipe (EdgeSwipe.svelte), kept pure
 * so it is tested without a DOM (edgeSwipe.test.ts).
 */

/** How close to the edge (px) a touch must start to be a back/forward swipe. */
export const EDGE = 20;
/** How far (px) the finger travels before letting go counts. */
export const COMMIT = 90;

/**
 * Which way a touch starting at `x` would go: the left edge is Back (the
 * right edge in a right-to-left page), the other edge Forward; null elsewhere.
 */
export function edgeSide(x: number, width: number, rtl: boolean): 'back' | 'forward' | null {
	if (width <= 0) return null;
	const left = x <= EDGE;
	const right = x >= width - EDGE;
	if (!left && !right) return null;
	return left !== rtl ? 'back' : 'forward';
}

/** 0 at the edge, 1 once the swipe has travelled far enough to count. */
export function swipeProgress(dx: number): number {
	return Math.max(0, Math.min(dx / COMMIT, 1.2));
}
