/**
 * Some browsers leave `localStorage` null (WebKit in-app browsers with storage
 * switched off) or make every call throw. The theme and page-width stores run
 * in the root layout's onMount, theme first: a throw there skipped every init
 * after it (fonts, palette, prefs, sign-in) for that page load (Sentry
 * OCHORUS-WEB-N / -P). Each must fall back to its default instead.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { theme } from './theme.svelte';
import { pageWidth } from './pageWidth.svelte';
import { storageHealth } from './storageHealth.svelte';
import { marks } from './marks.svelte';
import { migrateLegacySermonState } from './reading-schema';
import { readSavedSummary } from './savedSummary';
import { getScrollAnchor, saveScrollAnchor } from './progress';

const throwing = {
	getItem: () => {
		throw new DOMException('blocked', 'SecurityError');
	},
	setItem: () => {
		throw new DOMException('blocked', 'SecurityError');
	}
};

beforeEach(() => {
	vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {} }));
	storageHealth.acknowledge();
});
afterEach(() => vi.unstubAllGlobals());

describe.each([
	['null', null],
	['throwing', throwing]
])('with localStorage %s', (_, storage) => {
	beforeEach(() => vi.stubGlobal('localStorage', storage));

	it('theme.init falls back to following the system', () => {
		expect(() => theme.init()).not.toThrow();
		expect(theme.preference).toBe('system');
	});

	it('theme.set still applies the choice and flags the failed write', () => {
		expect(() => theme.set('sepia')).not.toThrow();
		expect(theme.preference).toBe('sepia');
		expect(storageHealth.writeFailed).toBe(true);
	});

	it('pageWidth.init keeps the default width', () => {
		const before = pageWidth.idx;
		expect(() => pageWidth.init()).not.toThrow();
		expect(pageWidth.idx).toBe(before);
	});

	it('pageWidth.step still moves and flags the failed write', () => {
		pageWidth.idx = 1;
		expect(() => pageWidth.step(1)).not.toThrow();
		expect(pageWidth.idx).toBe(2);
		expect(storageHealth.writeFailed).toBe(true);
	});
});

/**
 * Chrome's own block ("Not allowed to save data", or a frame it denies storage)
 * throws on merely READING `window.localStorage`, `typeof` included: "Failed to
 * read the 'localStorage' property from 'Window': Access is denied for this
 * document" (Sentry OCHORUS-WEB-13, the sign-up page counting a reader's saved
 * highlights). A guard of `typeof localStorage === 'undefined'` is no guard.
 */
describe('with reading localStorage itself throwing', () => {
	const real = Object.getOwnPropertyDescriptor(globalThis, 'localStorage')!;
	beforeEach(() => {
		Object.defineProperty(globalThis, 'localStorage', {
			configurable: true,
			get() {
				throw new DOMException(
					"Failed to read the 'localStorage' property from 'Window': Access is denied for this document.",
					'SecurityError'
				);
			}
		});
	});
	afterEach(() => Object.defineProperty(globalThis, 'localStorage', real));

	it('migrateLegacySermonState skips the fold', () => {
		expect(() => migrateLegacySermonState()).not.toThrow();
	});

	it('marks.allByEdition reads as no highlights', () => {
		expect(() => marks.allByEdition('en')).not.toThrow();
		expect(marks.allByEdition('en')).toEqual([]);
	});

	it("a sermon's open highlights and saved place survive (OCHORUS-WEB-10 / -11)", () => {
		// /sermons/the-christian-pilgrim/: the highlights load as the page opens
		// (-10) and the reading place saves on a timer as the reader scrolls (-11).
		// Both fold the legacy sermon keys first, which was the line that threw.
		expect(() => saveScrollAnchor('the-christian-pilgrim', 1, 12, 'sermon', 'en')).not.toThrow();
		expect(getScrollAnchor('the-christian-pilgrim', 1, 'sermon', 'en')).toBeNull();
	});

	it("the sign-up page's saved summary reads as nothing saved", () => {
		// The page that crashed: /login?redirect=/favorites counts what a reader
		// has saved on this device, across every store.
		for (const kind of ['shelf', 'notebook'] as const) {
			expect(() => readSavedSummary(kind)).not.toThrow();
			expect(readSavedSummary(kind).total).toBe(0);
		}
	});

	it('theme.init and pageWidth.init keep their defaults', () => {
		expect(() => theme.init()).not.toThrow();
		expect(theme.preference).toBe('system');
		expect(() => pageWidth.init()).not.toThrow();
	});
});
