/**
 * Mouse wheel and trackpad → page turns, for the paged reader. Nothing scrolls
 * there, so on a desktop (where paged is the default) the wheel used to do
 * nothing at all.
 *
 * One gesture turns one page. A mouse notch is a single event, but a trackpad
 * flick is a burst of them followed by a second or so of decaying inertia,
 * which must not run on through the chapter. So after a turn the wheel is held
 * until something inertia never does: a quiet gap, real travel the other way,
 * a delta that swells again after fading (the next flick), a lone full-sized
 * event (the next mouse notch), or full strength kept up past HOLD_MS.
 */
const QUIET_MS = 160;
const HOLD_MS = 500;
/** Trackpads report every frame; events further apart than this are notches. */
const NOTCH_MS = 80;
/** However hard it is driven, no two turns closer than this. */
const MIN_TURN_MS = 200;
/** Travel that counts as meaning it, in px: under one mouse notch (~100). */
const THRESHOLD = 40;
/** Wheel travel is reported in px, lines (Firefox) or pages. */
const UNIT = [1, 24, 400];

export function createWheelTurn() {
	let sum = 0;
	let last = -Infinity;
	let turnedAt = -Infinity;
	let held = 0; // the direction of the turn being held, 0 when free
	let peak = 0; // the held gesture's strongest event, and its weakest since
	let low = 0;

	/** Whether a same-way event during a hold starts something new. */
	function fresh(size: number, gap: number, now: number): boolean {
		if (now - turnedAt < MIN_TURN_MS) return false;
		if (gap >= NOTCH_MS && size >= THRESHOLD) return true;
		if (now - turnedAt > HOLD_MS && size >= peak) return true;
		return low < peak * 0.6 && size > low * 1.5 + 5;
	}

	/** Feed one wheel event; answers the turn it completes, if any. */
	return function feed(deltaY: number, deltaMode: number, now: number): 1 | -1 | 0 {
		const d = deltaY * (UNIT[deltaMode] ?? 1);
		if (!d) return 0;
		const dir = d > 0 ? 1 : -1;
		const size = Math.abs(d);
		const gap = now - last;
		last = now;
		if (gap > QUIET_MS) held = sum = 0;
		// While held, `sum` gathers only travel the other way: a stray opposite
		// event as the fingers lift is not a reversal.
		if (held === dir) {
			sum = 0;
			if (!fresh(size, gap, now)) {
				if (size >= peak) peak = low = size;
				else low = Math.min(low, size);
				return 0;
			}
			held = 0;
		}
		if (sum * dir < 0) sum = 0;
		sum += d;
		if (Math.abs(sum) < THRESHOLD) return 0;
		held = dir;
		turnedAt = now;
		peak = low = size;
		sum = 0;
		return dir;
	};
}

/** Whether something between `el` and the page scrolls by itself (a panel, a
 *  text box, a dialog): the wheel is that element's. */
export function wheelBelongsElsewhere(el: Element | null): boolean {
	for (let n = el; n && n !== document.body; n = n.parentElement) {
		if (n.matches('dialog, [role="dialog"], [role="alertdialog"], select')) return true;
		if (n.scrollHeight > n.clientHeight && /auto|scroll/.test(getComputedStyle(n).overflowY)) {
			return true;
		}
	}
	return false;
}
