import { describe, expect, it } from 'vitest';
import { createWheelTurn, wheelBelongsElsewhere } from './wheelTurn';

/** Feed [time, deltaY] pairs; the turns that came out. */
function run(events: [number, number][], mode = 0) {
	const feed = createWheelTurn();
	return events.map(([t, d]) => feed(d, mode, t)).filter(Boolean);
}

describe('createWheelTurn', () => {
	it('turns one page per mouse notch, both ways', () => {
		expect(
			run([
				[0, 100],
				[400, 100],
				[800, -100]
			])
		).toEqual([1, 1, -1]);
	});

	it('reads line-mode deltas (Firefox)', () => {
		expect(run([[0, 3]], 1)).toEqual([1]);
	});

	/** A trackpad flick from `start`: eight rising events, then inertia. */
	const flick = (start: number, peak: number, events = 90): [number, number][] =>
		Array.from({ length: events }, (_, i) => [
			start + i * 16,
			i < 8 ? (peak * (i + 1)) / 8 : peak * 0.95 ** (i - 7)
		]);

	it('turns once for a trackpad flick and its inertia', () => {
		expect(run(flick(0, 80))).toEqual([1]);
		expect(run(flick(0, 300))).toEqual([1]);
	});

	it('turns once per flick, even inside the inertia of the last', () => {
		expect(run([...flick(0, 100, 37), ...flick(600, 80, 37), ...flick(1200, 75)])).toEqual([1, 1, 1]);
	});

	it('is not reversed by a stray opposite event as the fingers lift', () => {
		const f = flick(0, 80);
		f[12] = [f[12][0], -1];
		expect(run(f)).toEqual([1]);
	});

	it('counts quick separate notches, up to a few a second', () => {
		expect(run([[0, 100], [210, 100]])).toEqual([1, 1]);
		expect(run([0, 100, 200, 300, 400].map((t) => [t, 100]))).toEqual([1, 1, 1]);
	});

	it('keeps turning, slowly, while a mouse wheel is spun steadily', () => {
		const spin: [number, number][] = Array.from({ length: 21 }, (_, i) => [i * 60, 100]);
		expect(run(spin)).toEqual([1, 1, 1]);
	});

	it('answers a reversal at once', () => {
		expect(
			run([
				[0, 100],
				[50, -100]
			])
		).toEqual([1, -1]);
	});

	it('ignores a brush of the trackpad', () => {
		expect(
			run([
				[0, 6],
				[16, 8],
				[400, 6]
			])
		).toEqual([]);
	});
});

describe('wheelBelongsElsewhere', () => {
	it('leaves dialogs their wheel and takes it over the text', () => {
		document.body.innerHTML =
			'<main><p id="text"></p></main><div role="dialog"><b id="pop"></b></div>';
		expect(wheelBelongsElsewhere(document.getElementById('text'))).toBe(false);
		expect(wheelBelongsElsewhere(document.getElementById('pop'))).toBe(true);
	});
});
