/**
 * The installed app's own chrome, as ONE lazy chunk for the root layout to
 * import where appNav.enabled (never in a browser tab): one dynamic import
 * costs the always-loaded layout less than three (bundle budget).
 */
export { default as BackButton } from './components/AppBackButton.svelte';
export { default as PageMenu } from './components/AppPageMenu.svelte';
export { default as EdgeSwipe } from './components/EdgeSwipe.svelte';

/** iOS / iPadOS, where an installed web app has no back gesture at all. */
export const appleTouch =
	/iPad|iPhone|iPod/.test(navigator.userAgent) ||
	(/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
