import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
	LEADING,
	MEASURE,
	MARGIN,
	FONT_STACK,
	load
} from './readerPrefs.svelte';

const KEY = 'ochorus:reader-prefs';
const stored = () => JSON.parse(localStorage.getItem(KEY) || '{}');

// The store is a module singleton: each test gets a fresh instance, as a fresh
// page load would, so no preference set by one test leaks into the next.
let readerPrefs: typeof import('./readerPrefs.svelte').readerPrefs;
const innerWidth = window.innerWidth;
beforeEach(async () => {
	localStorage.clear();
	document.documentElement.removeAttribute('data-candle');
	vi.resetModules();
	({ readerPrefs } = await import('./readerPrefs.svelte'));
});
// The device-default tests narrow the window; reset() reads it too.
afterEach(() => {
	Object.defineProperty(window, 'innerWidth', { value: innerWidth, configurable: true, writable: true });
});

describe('readerPrefs store', () => {
	it('keeps a stored face this build offers and drops one it does not', () => {
		localStorage.setItem(KEY, JSON.stringify({ font: 'lora' }));
		expect(load().font).toBe('lora');
		// A face removed in a later build, or a hand-edited value, lands on the
		// default rather than on an --reading-font nothing defines.
		localStorage.setItem(KEY, JSON.stringify({ font: 'comic-neue' }));
		expect(load().font).toBe('serif');
		// `in` would walk the prototype and accept this.
		localStorage.setItem(KEY, JSON.stringify({ font: 'constructor' }));
		expect(load().font).toBe('serif');
	});

	it('clamps font scale to the supported range', () => {
		readerPrefs.setScale(5);
		expect(readerPrefs.scale).toBe(1.6);
		readerPrefs.setScale(0.1);
		expect(readerPrefs.scale).toBe(0.8);
	});

	it('snaps the scale to 0.05 steps', () => {
		readerPrefs.setScale(1.13);
		expect(readerPrefs.scale).toBe(1.15);
	});

	it('bumpScale is relative to the current scale', () => {
		readerPrefs.setScale(1);
		readerPrefs.bumpScale(0.1);
		expect(readerPrefs.scale).toBeCloseTo(1.1, 5);
	});

	it('persists preferences to localStorage', () => {
		readerPrefs.setPaged(true);
		readerPrefs.setFont('dyslexic');
		expect(stored().paged).toBe(true);
		expect(stored().font).toBe('dyslexic');
	});

	it('reset() restores every preference to its default', () => {
		readerPrefs.setScale(1.4);
		readerPrefs.setFont('dyslexic');
		readerPrefs.setMeasure('wide');
		readerPrefs.setTapToScroll(true);
		readerPrefs.setCandlelight(false);
		readerPrefs.setPreferModern(true);
		readerPrefs.reset();
		expect(readerPrefs.scale).toBe(1);
		expect(readerPrefs.font).toBe('serif');
		expect(readerPrefs.measure).toBe('normal');
		expect(readerPrefs.tapToScroll).toBe(false);
		expect(readerPrefs.candlelight).toBe(true);
		expect(readerPrefs.preferModern).toBe(false);
		expect(stored().scale).toBe(1);
		expect(stored().font).toBe('serif');
	});

	it('persists the tap-to-page-down default (off by default)', () => {
		expect(readerPrefs.tapToScroll).toBe(false);
		readerPrefs.setTapToScroll(true);
		expect(stored().tapToScroll).toBe(true);
	});

	it('lights candlelight by default, and remembers a reader turning it off', () => {
		const lit = () => document.documentElement.hasAttribute('data-candle');
		readerPrefs.init();
		expect(readerPrefs.candlelight).toBe(true);
		expect(lit()).toBe(true);
		readerPrefs.setCandlelight(false);
		expect(lit()).toBe(false);
		expect(stored()).toMatchObject({ candlelight: false, candlelightChosen: true });
		readerPrefs.reset();
		expect(lit()).toBe(true);
	});

	it('keeps a reader\'s own "off" across a reload', () => {
		localStorage.setItem(KEY, JSON.stringify({ candlelight: false, candlelightChosen: true }));
		readerPrefs.init();
		expect(readerPrefs.candlelight).toBe(false);
		expect(document.documentElement.hasAttribute('data-candle')).toBe(false);
	});

	it('lights it for a reader whose stored "off" was only the old default, never chosen', () => {
		// Saved while Candlelight was off by default: every save wrote it.
		localStorage.setItem(KEY, JSON.stringify({ scale: 1.2, candlelight: false }));
		readerPrefs.init();
		expect(readerPrefs.candlelight).toBe(true);
		expect(document.documentElement.hasAttribute('data-candle')).toBe(true);
	});

	it('persists the prefer-Modern-English default (off by default)', () => {
		expect(readerPrefs.preferModern).toBe(false);
		readerPrefs.setPreferModern(true);
		expect(readerPrefs.preferModern).toBe(true);
		expect(stored().preferModern).toBe(true);
		readerPrefs.setPreferModern(false);
		expect(stored().preferModern).toBe(false);
	});

	it('persists the side-by-side mode across a reload, and reset turns it off', async () => {
		expect(readerPrefs.parallel).toBe(false);
		readerPrefs.setParallel(true);
		expect(stored().parallel).toBe(true);
		// A fresh page load reads it back.
		vi.resetModules();
		({ readerPrefs } = await import('./readerPrefs.svelte'));
		readerPrefs.init();
		expect(readerPrefs.parallel).toBe(true);
		readerPrefs.reset();
		expect(readerPrefs.parallel).toBe(false);
		expect(stored().parallel).toBe(false);
	});

	it('ignores a stored side-by-side value that is not a boolean', () => {
		localStorage.setItem(KEY, JSON.stringify({ parallel: 'yes' }));
		expect(load().parallel).toBe(false);
	});

	it('persists text alignment and enables hyphenation when justified', () => {
		readerPrefs.setAlign('justify');
		expect(stored().align).toBe('justify');
		expect(readerPrefs.style).toContain('--reading-align:justify');
		expect(readerPrefs.style).toContain('--reading-hyphens:auto');
		// Justified is set book-style: indents, not gaps, between paragraphs.
		expect(readerPrefs.style).toContain('--reading-para-gap:0');
		expect(readerPrefs.style).toContain('--reading-para-indent:1.5em');
		readerPrefs.setAlign('left');
		expect(readerPrefs.style).toContain('--reading-align:start');
		expect(readerPrefs.style).not.toContain('--reading-para-gap');
	});

	it('reads left-ragged in page mode until the reader picks Justified', () => {
		// The desktop spread's narrow columns opened rivers between words.
		readerPrefs.reset();
		expect(readerPrefs.effectiveAlign(true)).toBe('left');
		expect(readerPrefs.styleFor(true)).toContain('--reading-align:start');
		readerPrefs.setAlign('justify');
		expect(readerPrefs.effectiveAlign(true)).toBe('justify');
		expect(readerPrefs.styleFor(true)).toContain('--reading-hyphens:auto');
	});

	it('builds a CSS custom-property string the reader can consume', () => {
		readerPrefs.setLeading('relaxed');
		readerPrefs.setMeasure('wide');
		readerPrefs.setFont('serif');
		const style = readerPrefs.style;
		expect(style).toContain(`--reading-leading:${LEADING.relaxed}`);
		expect(style).toContain(`--reading-measure:${MEASURE.wide}`);
		expect(style).toContain(`--reading-font:${FONT_STACK.serif}`);
	});

	it('offers an extra-wide measure and emits it', () => {
		readerPrefs.setMeasure('xwide');
		expect(stored().measure).toBe('xwide');
		expect(readerPrefs.style).toContain(`--reading-measure:${MEASURE.xwide}`);
	});

	it('persists the margin pref, emits it, and resets it', () => {
		expect(readerPrefs.margin).toBe('normal');
		readerPrefs.setMargin('generous');
		expect(stored().margin).toBe('generous');
		expect(readerPrefs.style).toContain(`--reading-margin:${MARGIN.generous}`);
		readerPrefs.reset();
		expect(readerPrefs.margin).toBe('normal');
	});
});

describe('load(): a stored measure beats the device default', () => {
	// load() asks min-width media queries, not innerWidth. jsdom 31.2+ has a
	// matchMedia of its own that answers for its fixed 1024px window, so stub it
	// to answer for `w` too (older jsdom has none and falls back to innerWidth).
	const setWidth = (w: number) => {
		Object.defineProperty(window, 'innerWidth', { value: w, configurable: true, writable: true });
		vi.stubGlobal('matchMedia', (query: string) => {
			const min = /\(min-width:\s*(\d+)px\)/.exec(query);
			return { matches: min ? w >= Number(min[1]) : false, media: query } as MediaQueryList;
		});
	};
	afterEach(() => vi.unstubAllGlobals());

	it('is the normal column on every device, as the prerendered page draws it', () => {
		for (const w of [375, 768, 820, 1023, 1024, 1440]) {
			setWidth(w);
			localStorage.removeItem('ochorus:reader-prefs');
			expect(load().measure, `${w}px`).toBe('normal');
		}
	});

	it("honours a stored choice on a tablet (a saved 'narrow' is never overridden)", () => {
		setWidth(800);
		localStorage.setItem('ochorus:reader-prefs', JSON.stringify({ measure: 'narrow' }));
		expect(load().measure).toBe('narrow');
	});

	it('lets go of the wide column a tablet’s first run used to store', () => {
		setWidth(800);
		const store = (v: object) => localStorage.setItem('ochorus:reader-prefs', JSON.stringify(v));
		store({ measure: 'wide', font: 'lora' });
		expect(load()).toMatchObject({ measure: 'normal', chosen: ['font'] });
		store({ measure: 'wide', chosen: ['font'] });
		expect(load().measure).toBe('normal');
		// Chosen, or saved on a screen that never had that default: kept.
		store({ measure: 'wide', chosen: ['measure'] });
		expect(load().measure).toBe('wide');
		setWidth(1440);
		store({ measure: 'wide', font: 'lora' });
		expect(load().measure).toBe('wide');
	});

	it('drops a junk margin (prototype key) to the default rather than injecting it', () => {
		localStorage.setItem('ochorus:reader-prefs', JSON.stringify({ margin: 'constructor' }));
		expect(load().margin).toBe('normal');
	});
});

describe('the young-reader layout', () => {
	it('lays a children’s edition out big, clear and scrolling until the reader chooses', () => {
		readerPrefs.init();
		readerPrefs.youngEdition = true;
		expect(readerPrefs.youngActive).toBe(true);
		expect([readerPrefs.scale, readerPrefs.leading, readerPrefs.measure]).toEqual([1.3, 'relaxed', 'narrow']);
		expect([readerPrefs.font, readerPrefs.paged]).toEqual(['hyperlegible', false]);
		// Never written down: leaving the edition restores the reader's own layout.
		readerPrefs.youngEdition = false;
		expect([readerPrefs.scale, readerPrefs.font]).toEqual([1, 'serif']);
		expect(stored().font).toBeUndefined();
	});

	it('steps aside for each setting the reader picks, and only that one', () => {
		readerPrefs.init();
		readerPrefs.youngEdition = true;
		readerPrefs.setFont('garamond');
		readerPrefs.bumpScale(0.1); // from the layout's 1.3, not the stored 1
		expect([readerPrefs.font, readerPrefs.scale, readerPrefs.leading]).toEqual(['garamond', 1.4, 'relaxed']);
		expect(stored().chosen).toEqual(['font', 'scale']);
	});

	it('lets a young reader go up to 200%, capped back to 160% elsewhere', () => {
		readerPrefs.init();
		readerPrefs.youngEdition = true;
		readerPrefs.setScale(5);
		expect(readerPrefs.scale).toBe(2);
		readerPrefs.youngEdition = false;
		expect(readerPrefs.scale).toBe(1.6);
		expect(readerPrefs.canGrow).toBe(false);
	});

	it('goes off with the toggle, and the toggle is remembered', () => {
		readerPrefs.init();
		readerPrefs.youngEdition = true;
		readerPrefs.setYoungLayout(false);
		expect([readerPrefs.youngActive, readerPrefs.font]).toEqual([false, 'serif']);
		expect(stored().youngLayout).toBe(false);
	});

	it('counts an older saved preference as chosen only where it differs from a first run', () => {
		// Saved before `chosen` existed: every field present, only the font changed.
		localStorage.setItem(
			KEY,
			JSON.stringify({ scale: 1, leading: 'normal', measure: 'normal', font: 'lora', paged: window.innerWidth >= 1024 })
		);
		expect(load().chosen).toEqual(['font']);
	});

	it('keeps the account in step with the reader’s own values, never the layer', () => {
		readerPrefs.init();
		readerPrefs.youngEdition = true;
		expect(readerPrefs.scale).toBe(1.3);
		expect(readerPrefs.own.scale).toBe(1); // what the account sync sends
	});

	it('takes the account’s default size on sign-in without counting it as chosen', () => {
		readerPrefs.init();
		readerPrefs.applySyncedScale(1);
		readerPrefs.youngEdition = true;
		expect(readerPrefs.scale).toBe(1.3);
		// …but a size the reader did set somewhere is theirs.
		readerPrefs.applySyncedScale(1.5);
		expect(readerPrefs.scale).toBe(1.5);
	});

	it('keeps a children’s 200% out of the reader’s own values everywhere else', () => {
		readerPrefs.init();
		readerPrefs.youngEdition = true;
		readerPrefs.setScale(2);
		expect(readerPrefs.own.scale).toBe(1.6);
	});
});

describe('load(): the device default asks media queries, not innerWidth', () => {
	// innerWidth forces a layout of the half-built page at startup (mobile INP);
	// a min-width query answers the same question without one.
	afterEach(() => {
		delete (window as { matchMedia?: unknown }).matchMedia;
	});
	const viewport = (w: number) => {
		window.matchMedia = ((q: string) => ({
			matches: w >= Number(/min-width:\s*(\d+)px/.exec(q)?.[1])
		})) as unknown as typeof window.matchMedia;
		// Poisoned: a read of innerWidth would pick the wrong class.
		Object.defineProperty(window, 'innerWidth', { value: w >= 1024 ? 320 : 1600, configurable: true, writable: true });
	};

	it.each([
		[390, 'normal', false],
		[800, 'normal', false],
		[1280, 'normal', true]
	])('a %ipx viewport gets measure %s, paged %s', (w, measure, paged) => {
		viewport(w);
		localStorage.removeItem(KEY);
		expect(load()).toMatchObject({ measure, paged });
	});
});
