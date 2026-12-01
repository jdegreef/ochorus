import { browser } from '$app/environment';
import { readJSON, writeJSON } from './persisted';

/**
 * Reader comfort preferences — font size, leading (line-height), measure (column
 * width) and typeface. Device-local in localStorage and shared across every
 * chapter. When login lands these sync to the user's profile (see auth store),
 * but localStorage stays as the instant-load cache.
 *
 * Each preference maps to a CSS custom property set on the reading <article>;
 * `.reading` in app.css consumes them.
 */

export type Leading = 'compact' | 'normal' | 'relaxed';
export type Measure = 'narrow' | 'normal' | 'wide' | 'xwide';
export type ReaderFont =
	| 'serif'
	| 'sans'
	| 'literata'
	| 'garamond'
	| 'sourceSerif'
	| 'lora'
	| 'baskerville'
	| 'merriweather'
	| 'hyperlegible'
	| 'dyslexic';
export type Align = 'left' | 'justify';
export type Margin = 'narrow' | 'normal' | 'generous';

export const LEADING: Record<Leading, number> = {
	compact: 1.55,
	normal: 1.85,
	relaxed: 2.2
};

/**
 * Column width, as a multiple of the reader's own text size.
 *
 * These were plain `rem`, i.e. independent of `--reading-scale` — so "normal"
 * held ~75 characters per line at 1x but only ~47 at the maximum 1.6x. The
 * comfortable 65-75 band held at exactly one setting, and the readers most
 * likely to enlarge the text got the most cramped, most ragged column.
 *
 * Scaling the width with the text keeps the character count roughly constant
 * instead. The measure is applied to the <article>, whose own font-size is the
 * root's, so this cannot be expressed in `em` — hence the explicit calc.
 */
export const MEASURE_REM: Record<Measure, number> = {
	narrow: 34,
	normal: 42,
	wide: 52,
	// For big displays: 52rem "wide" still reads as a ribbon on a 27" screen.
	xwide: 64
};

export const MEASURE: Record<Measure, string> = {
	narrow: `calc(${MEASURE_REM.narrow}rem * var(--reading-scale, 1))`,
	normal: `calc(${MEASURE_REM.normal}rem * var(--reading-scale, 1))`,
	wide: `calc(${MEASURE_REM.wide}rem * var(--reading-scale, 1))`,
	xwide: `calc(${MEASURE_REM.xwide}rem * var(--reading-scale, 1))`
};

/**
 * Side gutters of the reading column in scroll mode — the space between the
 * text and the screen edge on a phone or tablet, where the column runs edge
 * to edge and this is the knob that pulls it in. Page mode keeps its own tuned
 * gutters (`--pgpad`) and is unaffected.
 *
 * Honest caveat for wide viewports: the gutter is padding INSIDE the article's
 * measure-capped box (border-box), so once the screen is wider than the
 * column — desktop, where the auto margins already supply the whitespace —
 * "Generous" trims the text column rather than adding space around it. That is
 * how the fixed 1.25rem gutter always behaved; the setting just makes the
 * amount a choice. It does what the label says on the devices it's for.
 */
export const MARGIN: Record<Margin, string> = {
	narrow: '0.75rem',
	normal: '1.25rem',
	generous: '2.5rem'
};

// A tablet in portrait (or a small landscape one): wide enough that the normal
// 42rem column leaves the page looking like a phone column floating in
// whitespace, but below the 1024px at which the reader goes two-column paged.
const TABLET_MIN = 768;
const TABLET_MAX = 1024;

/**
 * The first-run column width for a viewport. Tablets default to `wide` so the
 * text fills the page; phones and desktops keep `normal` (desktops get the
 * two-column spread instead). Only the DEFAULT — a measure the reader has
 * chosen is stored and honoured everywhere. Pure, so it's unit-testable.
 */
export function defaultMeasureFor(innerWidth: number): Measure {
	return innerWidth >= TABLET_MIN && innerWidth < TABLET_MAX ? 'wide' : 'normal';
}

// NOTE: browse-page width is no longer derived from the reading measure. The
// page shell is driven by the independent `pageWidth` store (see
// $lib/pageWidth.svelte) and the shared `.page-col` class; MEASURE below stays
// purely the prose column inside a chapter.

/**
 * The faces a reader can choose, as CSS `font-family` values, in picker order.
 *
 * Each names at most one family and then a HOUSE token, never a spelled-out
 * stack and never --font-display / --font-sans: the tail is where the Arabic,
 * Devanagari and Cyrillic faces live, and the house tokens are the ones a site
 * style cannot move (site-fonts.css explains the mechanism). A `var()` is legal
 * here because these land in a custom property on the reading article.
 * `fontStacks.test.ts` gates every entry for script coverage and imports.
 */
export const FONT_STACK: Record<ReaderFont, string> = {
	serif: 'var(--house-display)',
	sans: 'var(--house-sans)',
	literata: "'Literata Variable', var(--house-display)",
	garamond: "'EB Garamond Variable', var(--house-display)",
	sourceSerif: "'Source Serif 4 Variable', var(--house-display)",
	lora: "'Lora Variable', var(--house-display)",
	baskerville: "'Libre Baskerville', var(--house-display)",
	merriweather: "'Merriweather Variable', var(--house-display)",
	hyperlegible: "'Atkinson Hyperlegible Next Variable', var(--house-sans)",
	dyslexic: "'OpenDyslexic', 'Comic Sans MS', var(--house-display)"
};

/** The faces that describe a kind rather than name a family; each picker
 *  translates these in its own words. */
export type FontKind = 'serif' | 'sans' | 'dyslexic';

/** Display names of the named faces. Proper nouns, so not in the message
 *  catalogues — a typeface is called Lora in every language. */
const FONT_NAME: Record<Exclude<ReaderFont, FontKind>, string> = {
	literata: 'Literata',
	garamond: 'EB Garamond',
	sourceSerif: 'Source Serif',
	lora: 'Lora',
	baskerville: 'Baskerville',
	merriweather: 'Merriweather',
	hyperlegible: 'Atkinson Hyperlegible'
};

/** A picker label: the face's own name, or the caller's word for its kind. */
export function fontLabel(v: ReaderFont, kinds: Record<FontKind, string>): string {
	return Object.hasOwn(FONT_NAME, v) ? FONT_NAME[v as keyof typeof FONT_NAME] : kinds[v as FontKind];
}

/** Every reader face, in picker order. */
export const READER_FONTS = Object.keys(FONT_STACK) as ReaderFont[];

const SCALE_MIN = 0.8;
const SCALE_MAX = 1.6;
/** A young reader's edition may go larger — very early or low-vision readers. */
const SCALE_MAX_YOUNG = 2;

/** The settings the young-reader layout fills in. */
export type YoungField = 'scale' | 'leading' | 'measure' | 'font' | 'paged';
const YOUNG_FIELDS: readonly YoungField[] = ['scale', 'leading', 'measure', 'font', 'paged'];

/**
 * The young-reader layout: what a children's edition reads in until the reader
 * says otherwise — big, clear, roomy text in a short column, scrolling rather
 * than turning pages (simpler for small hands). It is a LAYER, never written to
 * storage: each field applies only while the reader hasn't chosen that setting
 * themselves (`chosen`), and the whole layer goes off with the Aa panel's
 * toggle (`youngLayout`).
 */
type YoungValues = Pick<Stored, YoungField>;
export const YOUNG_LAYOUT: Readonly<YoungValues> = {
	scale: 1.3,
	leading: 'relaxed',
	measure: 'narrow',
	font: 'hyperlegible',
	paged: false
};

// Viewport width (px) at/above which the page-turn layout is the first-run
// default — wide enough for a comfortable two-column spread. Matches the
// reader's own two-column threshold.
export const WIDE_SCREEN_MIN = 1024;

export const READER_PREFS_KEY = 'ochorus:reader-prefs';
const KEY = READER_PREFS_KEY;

interface Stored {
	scale: number;
	leading: Leading;
	measure: Measure;
	font: ReaderFont;
	align: Align;
	// Whether the reader has explicitly picked an alignment. Until they do,
	// `effectiveAlign` picks it per layout (today left-ragged in both).
	alignChosen: boolean;
	margin: Margin;
	paged: boolean;
	tapToScroll: boolean;
	/** Verse numbers in a book of the Bible (on unless the reader hides them). */
	verseNumbers: boolean;
	/** A candle's warm glow over the top of the page, in Lamplight (on unless
	 *  the reader turns it off). */
	candlelight: boolean;
	// Whether the reader has flipped Candlelight themselves. It shipped off by
	// default, and every save since wrote `candlelight: false` — so a stored
	// value counts only once it was chosen; otherwise the default applies.
	candlelightChosen: boolean;
	preferModern: boolean;
	/** Read the Original beside its Modern English edition ("Side by side"),
	 *  where the work has one and the screen is wide ($lib/parallelReading). */
	parallel: boolean;
	/** The young-reader-layout settings the reader has set themselves — those
	 *  the layer leaves alone. */
	chosen: YoungField[];
	/** The young-reader layout on children's editions (the Aa panel's toggle). */
	youngLayout: boolean;
}

const DEFAULTS: Stored = {
	scale: 1,
	leading: 'normal',
	measure: 'normal',
	font: 'serif',
	align: 'left',
	alignChosen: false,
	margin: 'normal',
	paged: false,
	// Off by default: tapping the body to scroll is opt-in. An implicit version
	// of the sibling idea (edge-tap to change chapter) was a footgun on phones
	// and was removed; this one only turns on when a reader asks for it.
	tapToScroll: false,
	verseNumbers: true,
	candlelight: true,
	candlelightChosen: false,
	preferModern: false,
	parallel: false,
	chosen: [],
	youngLayout: true
};

/**
 * Which young-layout settings a stored prefs object counts as the reader's own.
 * A `chosen` list is the record; prefs saved before it existed carry every
 * field (every save writes them all), so there a field counts as chosen only
 * when it differs from what a first run would have given this device.
 */
function chosenFrom(
	raw: Record<string, unknown>,
	s: Omit<Stored, 'chosen'>,
	firstRun: YoungValues
): YoungField[] {
	if (Array.isArray(raw.chosen))
		return YOUNG_FIELDS.filter((f) => (raw.chosen as unknown[]).includes(f));
	return YOUNG_FIELDS.filter((f) => f in raw && s[f] !== firstRun[f]);
}

/**
 * What a first run gives THIS device for the young-layout fields: the column
 * and layout follow the screen (a wide column on a tablet, the page-turn spread
 * on a wide screen); the rest are the constants. The one copy — load()'s
 * fallbacks, reset() and the `chosen` migration all read it.
 */
function firstRunDefaults(): YoungValues {
	const width = browser ? viewportClassWidth() : 0;
	return {
		scale: DEFAULTS.scale,
		leading: DEFAULTS.leading,
		measure: browser ? defaultMeasureFor(width) : DEFAULTS.measure,
		font: DEFAULTS.font,
		paged: browser && width >= WIDE_SCREEN_MIN
	};
}

/**
 * The viewport width rounded down to the breakpoint it clears (0, TABLET_MIN or
 * WIDE_SCREEN_MIN) — all firstRunDefaults needs. Asked of media queries, not
 * `window.innerWidth`: init() runs while the first page is being built, and
 * reading innerWidth then forces the browser to lay out the whole half-built
 * page (~400 ms on a mid-range phone, inside the startup task a reader's first
 * tap waits behind — mobile INP). A `min-width` query uses the same width
 * innerWidth reports (scrollbar included) and needs no layout.
 */
function viewportClassWidth(): number {
	// No matchMedia (jsdom): innerWidth, which there costs nothing.
	const atLeast = (px: number) =>
		typeof matchMedia === 'function'
			? matchMedia(`(min-width: ${px}px)`).matches
			: window.innerWidth >= px;
	return atLeast(WIDE_SCREEN_MIN) ? WIDE_SCREEN_MIN : atLeast(TABLET_MIN) ? TABLET_MIN : 0;
}

const ALIGNS: readonly Align[] = ['left', 'justify'];

/** The CSS value for a reader alignment: justify → `justify`, left → `start`
 *  (logical, so it flips correctly in RTL). One owner for the mapping, shared by
 *  the article style pipeline and the settings-panel preview. */
export function cssAlign(a: Align): 'justify' | 'start' {
	return a === 'justify' ? 'justify' : 'start';
}

/** Exported for tests: the store's own `init()` runs it once per page load. */
export function load(): Stored & { migrated: boolean } {
	const raw = readJSON<Record<string, unknown>>(KEY, {});
	const firstRun = firstRunDefaults();
	const scale =
		typeof raw.scale === 'number' && Number.isFinite(raw.scale)
			? Math.min(SCALE_MAX_YOUNG, Math.max(SCALE_MIN, raw.scale))
			: DEFAULTS.scale;
	const s = {
		scale,
		leading: (raw.leading as Leading) in LEADING ? (raw.leading as Leading) : DEFAULTS.leading,
		// A stored measure always wins; only a first run picks by device class.
		measure: (raw.measure as Measure) in MEASURE ? (raw.measure as Measure) : firstRun.measure,
		// hasOwn for the reason `margin` gives below. A face this build no longer
		// ships lands on the default rather than on an unset --reading-font.
		font: Object.hasOwn(FONT_STACK, String(raw.font)) ? (raw.font as ReaderFont) : DEFAULTS.font,
		align: ALIGNS.includes(raw.align as Align) ? (raw.align as Align) : DEFAULTS.align,
		alignChosen:
			typeof raw.alignChosen === 'boolean' ? raw.alignChosen : DEFAULTS.alignChosen,
		// hasOwn, not `in`: `in` walks the prototype, so a stored "constructor"
		// would pass and inject `function Object()` into the article's style.
		margin: Object.hasOwn(MARGIN, String(raw.margin)) ? (raw.margin as Margin) : DEFAULTS.margin,
		// Default to the page-turn (two-column) layout on wide screens, where it
		// reads like an open book; keep scrolling on phones/tablets. Once the
		// reader picks a layout it's stored and honoured everywhere.
		paged: typeof raw.paged === 'boolean' ? raw.paged : firstRun.paged,
		tapToScroll:
			typeof raw.tapToScroll === 'boolean' ? raw.tapToScroll : DEFAULTS.tapToScroll,
		verseNumbers:
			typeof raw.verseNumbers === 'boolean' ? raw.verseNumbers : DEFAULTS.verseNumbers,
		candlelight:
			raw.candlelightChosen === true && typeof raw.candlelight === 'boolean'
				? raw.candlelight
				: DEFAULTS.candlelight,
		candlelightChosen: raw.candlelightChosen === true,
		preferModern: typeof raw.preferModern === 'boolean' ? raw.preferModern : DEFAULTS.preferModern,
		parallel: typeof raw.parallel === 'boolean' ? raw.parallel : DEFAULTS.parallel,
		youngLayout: typeof raw.youngLayout === 'boolean' ? raw.youngLayout : DEFAULTS.youngLayout
	};
	return { ...s, chosen: chosenFrom(raw, s, firstRun), migrated: !Array.isArray(raw.chosen) && Object.keys(raw).length > 0 };
}

class ReaderPrefs {
	/**
	 * The reader's own values for the young-layout fields — what they set, what is
	 * stored and what the account syncs. The public `scale`, `font` … are the
	 * values in force, which on a children's edition fill in the young-reader
	 * layout wherever the reader hasn't chosen (`chosen`).
	 */
	#own = $state<YoungValues>(firstRunDefaults());
	#chosen = $state<YoungField[]>([]);
	/** The open text is a children's edition — set by the chapter reader, never stored. */
	youngEdition = $state(false);
	/** The young-reader layout on children's editions — the Aa panel's toggle. */
	youngLayout = $state(DEFAULTS.youngLayout);
	align = $state<Align>(DEFAULTS.align);
	/** True once the reader picks an alignment; until then it's layout-derived. */
	alignChosen = $state(DEFAULTS.alignChosen);
	/** Side gutters of the reading column in scroll mode. */
	margin = $state<Margin>(DEFAULTS.margin);
	/** Opt-in: in scroll mode, a tap in the lower part of the screen pages down. */
	tapToScroll = $state(DEFAULTS.tapToScroll);
	verseNumbers = $state(DEFAULTS.verseNumbers);
	/** The open text is a book of the Bible — set by the chapter reader, never
	 *  stored. It is what offers the Verse numbers switch. */
	scripture = $state(false);
	candlelight = $state(DEFAULTS.candlelight);
	candlelightChosen = $state(DEFAULTS.candlelightChosen);
	/** When a Modern English edition exists, open it by default (device-local). */
	preferModern = $state(DEFAULTS.preferModern);
	/** "Side by side": the Original beside its Modern English edition. */
	parallel = $state(DEFAULTS.parallel);
	#loaded = false;

	/** Whether the young-reader layout is in force: a children's edition is open
	 *  and the reader hasn't switched the layout off. */
	readonly youngActive = $derived(this.youngEdition && this.youngLayout);
	#scaleMax = $derived(this.youngActive ? SCALE_MAX_YOUNG : SCALE_MAX);
	#young<F extends YoungField>(f: F, own: YoungValues[F]): YoungValues[F] {
		return this.youngActive && !this.#chosen.includes(f) ? YOUNG_LAYOUT[f] : own;
	}
	// Each value in force, derived once: a dependent re-runs only when ITS value
	// changes, not whenever another field is chosen.
	readonly scale = $derived(this.#young('scale', Math.min(this.#scaleMax, this.#own.scale)));
	readonly leading = $derived(this.#young('leading', this.#own.leading));
	readonly measure = $derived(this.#young('measure', this.#own.measure));
	readonly font = $derived(this.#young('font', this.#own.font));
	readonly paged = $derived(this.#young('paged', this.#own.paged));

	/** The reader's own values — never the young-reader layout, and their size
	 *  held to the everyday cap (a children's edition's 200% stays there). For
	 *  what is saved beyond this device (the account) and the app-wide defaults. */
	readonly own: Readonly<YoungValues> = $derived({
		...this.#own,
		scale: Math.min(SCALE_MAX, this.#own.scale)
	});

	/** Hydrate from localStorage. Safe to call repeatedly (runs once). */
	init() {
		if (this.#loaded || !browser) return;
		const { scale, leading, measure, font, paged, chosen, migrated, ...rest } = load();
		this.#own = { scale, leading, measure, font, paged };
		this.#chosen = chosen;
		this.align = rest.align;
		this.alignChosen = rest.alignChosen;
		this.margin = rest.margin;
		this.tapToScroll = rest.tapToScroll;
		this.verseNumbers = rest.verseNumbers;
		this.candlelight = rest.candlelight;
		this.candlelightChosen = rest.candlelightChosen;
		this.#applyCandle();
		this.preferModern = rest.preferModern;
		this.parallel = rest.parallel;
		this.youngLayout = rest.youngLayout;
		this.#loaded = true;
		// Prefs saved before `chosen` existed: settle the migration's guess once,
		// so it doesn't move with the window size on every later load.
		if (migrated) this.#save();
	}

	#save() {
		const s: Stored = {
			...this.#own,
			align: this.align,
			alignChosen: this.alignChosen,
			margin: this.margin,
			tapToScroll: this.tapToScroll,
			verseNumbers: this.verseNumbers,
			candlelight: this.candlelight,
			candlelightChosen: this.candlelightChosen,
			preferModern: this.preferModern,
			parallel: this.parallel,
			chosen: this.#chosen,
			youngLayout: this.youngLayout
		};
		writeJSON(KEY, s);
	}

	/** The reader sets one of their own young-layout values: it is theirs now, so
	 *  the young-reader layout leaves that field alone from here on. */
	#setOwn<F extends YoungField>(f: F, v: YoungValues[F]) {
		this.#own[f] = v;
		if (!this.#chosen.includes(f)) this.#chosen = [...this.#chosen, f];
		this.#save();
	}

	setYoungLayout(v: boolean) {
		this.youngLayout = v;
		this.#save();
	}

	/** Room to make the text smaller / larger (the A− / A+ buttons). */
	get canShrink(): boolean {
		return this.scale > SCALE_MIN;
	}
	get canGrow(): boolean {
		return this.scale < this.#scaleMax;
	}

	#clampScale(next: number, max = this.#scaleMax): number {
		return Math.min(max, Math.max(SCALE_MIN, Math.round(next * 20) / 20));
	}
	setScale(next: number) {
		this.#setOwn('scale', this.#clampScale(next));
	}
	/**
	 * The account's text size, applied on sign-in. Not the reader's choice made
	 * HERE — the account can't say whether it was ever chosen — so it counts as
	 * one only when it isn't the default; otherwise a children's edition would
	 * never get its layout for a signed-in reader.
	 */
	applySyncedScale(next: number) {
		const scale = this.#clampScale(next, SCALE_MAX_YOUNG);
		if (scale !== DEFAULTS.scale || this.#chosen.includes('scale')) this.#setOwn('scale', scale);
	}
	bumpScale(delta: number) {
		this.setScale(this.scale + delta);
	}
	setLeading(v: Leading) {
		this.#setOwn('leading', v);
	}
	setMeasure(v: Measure) {
		this.#setOwn('measure', v);
	}
	setFont(v: ReaderFont) {
		this.#setOwn('font', v);
	}
	setAlign(v: Align) {
		this.align = v;
		this.alignChosen = true;
		this.#save();
	}
	setMargin(v: Margin) {
		this.margin = v;
		this.#save();
	}
	setPaged(v: boolean) {
		this.#setOwn('paged', v);
	}
	setTapToScroll(v: boolean) {
		this.tapToScroll = v;
		this.#save();
	}
	setVerseNumbers(v: boolean) {
		this.verseNumbers = v;
		this.#save();
	}
	setCandlelight(v: boolean) {
		this.candlelight = v;
		this.candlelightChosen = true;
		this.#save();
		this.#applyCandle();
	}
	/** The `data-candle` attribute on <html> that app.css draws the glow from. */
	#applyCandle() {
		if (browser) document.documentElement.toggleAttribute('data-candle', this.candlelight);
	}
	setPreferModern(v: boolean) {
		this.preferModern = v;
		this.#save();
	}
	setParallel(v: boolean) {
		this.parallel = v;
		this.#save();
	}

	/** Restore every reader comfort preference to its default (Settings → reset).
	 *  Does not touch reading data (progress, highlights) — only preferences. */
	reset() {
		// The first-run defaults for THIS device, not the bare constants —
		// otherwise a tablet reader who resets can never regain the wide column
		// its first run gave it (reset() saves, so the no-pref branch never fires).
		// (paged keeps its old reset to the constant: scroll.)
		this.#own = { ...firstRunDefaults(), paged: DEFAULTS.paged };
		this.#chosen = [];
		this.align = DEFAULTS.align;
		this.alignChosen = DEFAULTS.alignChosen;
		this.margin = DEFAULTS.margin;
		this.tapToScroll = DEFAULTS.tapToScroll;
		this.verseNumbers = DEFAULTS.verseNumbers;
		this.candlelight = DEFAULTS.candlelight;
		this.candlelightChosen = DEFAULTS.candlelightChosen;
		this.#applyCandle();
		this.preferModern = DEFAULTS.preferModern;
		this.parallel = DEFAULTS.parallel;
		this.youngLayout = DEFAULTS.youngLayout;
		this.#save();
	}

	/**
	 * The alignment actually in force for a given layout. An explicit choice wins
	 * everywhere; until the reader makes one, both layouts read left-ragged.
	 * Paged mode used to justify by default (a printed-page look), but the
	 * desktop spread's narrow columns opened rivers of space between words
	 * ("be   the   need   of") — so justified is now the reader's choice, in Text
	 * settings. The layout stays a parameter: a per-layout default is one line.
	 */
	effectiveAlign(_paged: boolean): Align {
		return this.alignChosen ? this.align : 'left';
	}

	/**
	 * Inline `style` string for the reading <article>, with alignment resolved for
	 * a given layout (`effectiveAlign`) — the one place align/hyphens become CSS.
	 * The paged chapter reader calls `styleFor(true)`; everything else uses
	 * `style` (= `styleFor(false)`).
	 */
	styleFor(paged = false): string {
		const align = this.effectiveAlign(paged);
		return [
			`--reading-scale:${this.scale}`,
			`--reading-leading:${LEADING[this.leading]}`,
			`--reading-measure:${MEASURE[this.measure]}`,
			`--reading-font:${FONT_STACK[this.font]}`,
			`--reading-align:${cssAlign(align)}`,
			`--reading-margin:${MARGIN[this.margin]}`,
			`--reading-hyphens:${align === 'justify' ? 'auto' : 'manual'}`,
			// Justified text is set as a printed book sets it: paragraphs marked by
			// a first-line indent, not a blank line (app.css `.reading p`).
			...(align === 'justify' ? ['--reading-para-gap:0', '--reading-para-indent:1.5em'] : [])
		].join(';');
	}

	/** Inline `style` string for a scroll reading surface (the common case). */
	get style(): string {
		return this.styleFor(false);
	}
}

export const readerPrefs = new ReaderPrefs();
