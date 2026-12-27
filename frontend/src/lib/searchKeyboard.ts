/**
 * Opening the phone keyboard for the search page.
 *
 * iOS shows the keyboard only for a `focus()` made inside the tap itself. The
 * search box is on another page, so by the time it exists the tap is over and
 * focusing it does nothing visible. So the tap focuses a stand-in field at
 * once, which raises the keyboard, and the search page moves the focus into its
 * own box when it mounts (`takeSearchFocus`); iOS keeps the keyboard up while
 * focus passes from field to field. Anything typed in between comes along.
 *
 * Only the header's search button calls this. A shared /search?q=… link has no
 * stand-in, so its results are never covered by a keyboard nobody asked for.
 */

/** Long enough for the search page's code to arrive on a slow connection. */
const GIVE_UP_MS = 6000;

let standIn: HTMLInputElement | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;

function drop() {
	clearTimeout(timer);
	standIn?.remove();
	standIn = null;
}

/** Call synchronously from the tap, before navigating. */
export function openSearchKeyboard(label: string) {
	drop();
	const el = document.createElement('input');
	el.type = 'search';
	el.autocomplete = 'off';
	el.setAttribute('aria-label', label);
	// 16px, or iOS zooms the page in on focus. On screen, or it scrolls to it.
	el.style.cssText =
		'position:fixed;top:0;inset-inline-start:0;width:1px;height:1px;padding:0;border:0;opacity:0;font-size:16px;pointer-events:none';
	document.body.append(el);
	el.focus({ preventScroll: true });
	standIn = el;
	timer = setTimeout(drop, GIVE_UP_MS);
}

/** Move the focus into the search box if a tap asked for it. Returns what was
 *  typed on the way, or null when nothing asked. */
export function takeSearchFocus(input: HTMLInputElement): string | null {
	if (!standIn) return null;
	const typed = standIn.value;
	input.focus({ preventScroll: true });
	drop();
	return typed;
}
