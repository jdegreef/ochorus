import { browser } from '$app/environment';
import { readJSON, writeJSON } from './persisted';

/**
 * A small set of strings kept on this device ($lib/persisted) and shared,
 * reactively, by every component that reads it: New to the Faith's first-week
 * ticks and its known words.
 *
 * Empty until `load()`: a prerendered page draws it empty, so a component
 * calls `load()` in `onMount` and the reader's own state arrives after
 * hydration. Re-read on `ochorus:sync` (another tab, a sign-in merge, the
 * sign-out wipe).
 */
export class DeviceSet {
	list = $state<string[]>([]);
	#loaded = false;

	constructor(private readonly key: string) {
		if (browser) window.addEventListener('ochorus:sync', () => this.#loaded && this.#read());
	}

	#read() {
		const v = readJSON<unknown>(this.key, []);
		this.list = Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [];
	}

	/** Read the device's copy; call in `onMount`. */
	load() {
		this.#loaded = true;
		this.#read();
	}

	has(item: string): boolean {
		return this.list.includes(item);
	}

	/** Add or remove `item`, and save. */
	toggle(item: string) {
		// Re-read first ($lib/persisted): another tab may have written since.
		this.#read();
		this.list = this.has(item) ? this.list.filter((x) => x !== item) : [...this.list, item];
		writeJSON(this.key, this.list);
	}
}
