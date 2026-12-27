/**
 * Mouse wheel and trackpad → page turns, for the paged reader. Nothing scrolls
 * there, so on a desktop (where paged is the default) the wheel used to do
 * nothing at all.
 *
 * One gesture turns one page. A mouse notch is a single event, but a trackpad
 * flick is a burst of them followed by a second or so of decaying inertia,
 * which must not run on through the chapter. So after a turn the wheel is held
 * until the gesture ends (a quiet gap), reverses, or is plainly still being
 * driven: past HOLD_MS and at least as strong as at its peak, which inertia,
 * always fading, never is.
 */
const QUIET_MS = 160;
const HOLD_MS = 500;
/** Travel that counts as meaning it, in px: under one mouse notch (~100). */
const THRESHOLD = 40;
/** Firefox reports wheel travel in lines (deltaMode 1); 2 is pages. */
const UNIT = [1, 24, 400];

export function createWheelTurn() {
	let sum = 0;
	let last = -Infinity;
	let turnedAt = 0;
	let peak = 0;
	let held = 0; // the direction of the turn being held, 0 when free

	/** Feed one wheel event; answers the turn it completes, if any. */
	return function feed(deltaY: number, deltaMode: number, now: number): 1 | -1 | 0 {
		const d = deltaY * (UNIT[deltaMode] ?? 1);
		if (!d) return 0;
		const dir = d > 0 ? 1 : -1;
		const size = Math.abs(d);
		if (now - last > QUIET_MS) {
			sum = 0;
			held = 0;
		}
		last = now;
		if (held) {
			const driven = now - turnedAt > HOLD_MS && size >= peak;
			peak = Math.max(peak, size);
			if (dir === held && !driven) return 0;
			held = 0;
			sum = 0;
		}
		if (sum * dir < 0) sum = 0;
		sum += d;
		if (Math.abs(sum) < THRESHOLD) return 0;
		held = dir;
		turnedAt = now;
		peak = size;
		sum = 0;
		return dir;
	};
}

/** Whether something between `el` and the page scrolls by itself (a panel, a
 *  text box, a dialog): the wheel is that element's. */
export function wheelBelongsElsewhere(el: Element | null): boolean {
	for (let n = el; n && n !== document.body; n = n.parentElement) {
		if (n.matches('dialog, [role="dialog"], select')) return true;
		if (n.scrollHeight > n.clientHeight && /auto|scroll/.test(getComputedStyle(n).overflowY)) {
			return true;
		}
	}
	return false;
}
