import { afterEach, describe, expect, it } from 'vitest';
import { installPolyfills } from './polyfills';

// Remove the built-ins, install the shims, and check they behave like the
// real ones; then put the real ones back.
const saved = {
	hasOwn: Object.hasOwn,
	at: Array.prototype.at,
	strAt: String.prototype.at,
	findLast: Array.prototype.findLast,
	findLastIndex: Array.prototype.findLastIndex
};

/* eslint-disable @typescript-eslint/no-explicit-any */
function strip() {
	delete (Object as any).hasOwn;
	delete (Array.prototype as any).at;
	delete (String.prototype as any).at;
	delete (Array.prototype as any).findLast;
	delete (Array.prototype as any).findLastIndex;
}

afterEach(() => {
	strip();
	Object.assign(Object, { hasOwn: saved.hasOwn });
	for (const [proto, name, fn] of [
		[Array.prototype, 'at', saved.at],
		[String.prototype, 'at', saved.strAt],
		[Array.prototype, 'findLast', saved.findLast],
		[Array.prototype, 'findLastIndex', saved.findLastIndex]
	] as const)
		Object.defineProperty(proto, name, { value: fn, writable: true, configurable: true });
});

describe('polyfills', () => {
	it('leaves a built-in that exists alone', () => {
		installPolyfills();
		expect(Object.hasOwn).toBe(saved.hasOwn);
		expect(Array.prototype.at).toBe(saved.at);
	});

	it('shims Object.hasOwn without walking the prototype', () => {
		strip();
		installPolyfills();
		expect(Object.hasOwn).not.toBe(saved.hasOwn);
		expect(Object.hasOwn({ a: 1 }, 'a')).toBe(true);
		expect(Object.hasOwn({ a: 1 }, 'constructor')).toBe(false);
		expect(Object.hasOwn(Object.create(null), 'x')).toBe(false);
	});

	it('shims .at, .findLast and .findLastIndex', () => {
		strip();
		installPolyfills();
		const xs = [1, 2, 3, 4];
		expect(xs.at(0)).toBe(1);
		expect(xs.at(-1)).toBe(4);
		expect(xs.at(9)).toBeUndefined();
		expect('abc'.at(-1)).toBe('c');
		expect(xs.findLast((x) => x % 2 === 1)).toBe(3);
		expect(xs.findLastIndex((x) => x > 9)).toBe(-1);
		expect(Object.keys(xs)).toEqual(['0', '1', '2', '3']); // not enumerable
	});
});
