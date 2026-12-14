/**
 * The few post-2021 built-ins the reader leans on, for browsers that predate
 * them: Safari / iOS before 15.4 and Chrome / Android before 93–97. Those
 * readers are real (an old phone on the Swahili site was the first Sentry
 * report, `Object.hasOwn is not a function` in readerPrefs on every page), and
 * the site is otherwise usable there — the build's syntax parses for them.
 *
 * Each shim installs only when the built-in is missing, so a modern browser
 * runs none of it. hooks.client.ts loads this file only on a browser that
 * lacks one of them, in `init`, which the first render waits on.
 * `structuredClone` is deliberately absent: only the admin CRM uses it.
 */

type Indexed = { length: number; [i: number]: unknown };

function define(target: object, name: string, value: unknown): void {
	if (name in target) return;
	Object.defineProperty(target, name, { value, writable: true, configurable: true });
}

function at(this: Indexed, n: number) {
	let i = Math.trunc(n) || 0;
	if (i < 0) i += this.length;
	return i < 0 || i >= this.length ? undefined : this[i];
}

function findLastIndex(
	this: Indexed,
	fn: (v: unknown, i: number, a: Indexed) => unknown,
	thisArg?: unknown
): number {
	for (let i = this.length - 1; i >= 0; i--) if (fn.call(thisArg, this[i], i, this)) return i;
	return -1;
}

function findLast(
	this: Indexed,
	fn: (v: unknown, i: number, a: Indexed) => unknown,
	thisArg?: unknown
) {
	const i = findLastIndex.call(this, fn, thisArg);
	return i < 0 ? undefined : this[i];
}

export function installPolyfills(): void {
	define(Object, 'hasOwn', (o: object, k: PropertyKey) =>
		Object.prototype.hasOwnProperty.call(Object(o), k)
	);
	define(Array.prototype, 'at', at);
	define(String.prototype, 'at', function (this: string, n: number) {
		return at.call(String(this), n) as string | undefined;
	});
	define(Array.prototype, 'findLast', findLast);
	define(Array.prototype, 'findLastIndex', findLastIndex);
}

installPolyfills();
