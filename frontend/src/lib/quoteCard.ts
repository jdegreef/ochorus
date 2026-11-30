// Render a selected quote into a branded, shareable PNG — a sermon or chapter
// line is the most shareable unit in the whole library, so this turns one into
// organic reach. Pure canvas (no external libs); the palette is a deliberate
// "paper" look, fixed regardless of the viewer's theme so a shared image reads
// the same everywhere.
//
// hex-ok-file: that fixed palette is the whole point. This renders a PNG that
// leaves the site — it has no theme to follow, and a card shared from lamplight
// must look identical to one shared from paper.

import markSvg from '$lib/brand/ochorus-mark.svg?raw';

import { scriptOf } from '$lib/coverStyles';
import { IS_APP, share, shareFile } from '$lib/platform';

export interface QuoteCardOptions {
	quote: string;
	author: string;
	/** Where it's from, e.g. "Humility, Chapter 1" — shown under the author. */
	source: string;
	/** Footer site label, e.g. "ochorus.com". */
	site?: string;
	/** The edition's language, so the card can be set in the reader's script.
	 *  Optional, and Latin when absent — a caller that does not know is no worse
	 *  off than before, rather than broken. */
	language?: string;
	/** The book's wordless cover painting (`/covers/art/…`, same origin), to
	 *  frame the card as a print mounted on the book's own art (beauty review
	 *  #98). Optional: without one, or if it fails to load or would taint the
	 *  canvas, the card is the plain paper it always was. */
	ground?: string;
}

/**
 * The serif stack, as a canvas literal.
 *
 * A LITERAL BECAUSE CANVAS CANNOT READ A CUSTOM PROPERTY. Everywhere else in
 * the app this list is `var(--font-display)` and there is one copy; `ctx.font`
 * takes a plain font shorthand, so this is the one place that genuinely has to
 * restate it. `quoteCard.test.ts` checks it against app.css so the copy cannot
 * drift.
 *
 * It matters here for the same reason it matters in the reader: this card draws
 * the reader's OWN SENTENCE, and it was set in `'Fraunces Variable', Georgia,
 * serif` — neither of which has an Arabic or Devanagari glyph. An Arabic reader
 * highlighting a line and tapping "Quote card" got a PNG in whatever serif the
 * device chose, on the one surface built to leave the site.
 */
export const CARD_SERIF =
	"'Fraunces Variable', 'Amiri', 'Tiro Devanagari Hindi', 'Noto Serif Ethiopic', 'Noto Serif JP', 'Noto Serif KR', 'Noto Serif SC', 'PT Serif', Georgia, 'Times New Roman', serif";

/**
 * How the quote itself is set, per script.
 *
 * UPRIGHT AND 400 OUTSIDE LATIN, where the Latin card is `italic 600`. Not
 * taste: Amiri and Tiro have no italic at all and Amiri ships 400 and 700 with
 * nothing between, so `italic 600` asked all three faces for two things they
 * have not got and got a synthesised slant over a synthesised bold. An upright
 * pull-quote is right in each of these traditions anyway.
 */
export const quoteStyle = (script: string | null) => (script ? '400' : 'italic 600');

// The card's fixed paper palette and size — shared by every card Ochorus draws
// (the quote card here, the testimony card in testimonyCard.ts).
export const SIZE = 1080;
export const PAPER = '#f7f1e5';
export const INK = '#221c15';
export const MUTED = '#6e6358';
export const GOLD = '#b07d22';

// Keep a card legible: an over-long selection is trimmed at a word boundary.
const MAX_CHARS = 300;

export function trimQuote(q: string, max = MAX_CHARS): string {
	const s = q.replace(/\s+/g, ' ').trim();
	if (s.length <= max) return s;
	const cut = s.slice(0, max);
	const lastSpace = cut.lastIndexOf(' ');
	return (lastSpace > 0 ? cut.slice(0, lastSpace) : cut).replace(/[,;:.\s]+$/, '') + '…';
}

/** A wrap unit: a space-separated word, or — in a script written without
 *  spaces (kana, kanji) — one character, since a line may break between any two.
 *  Closing punctuation rides with the character before it, so 。and 」 never
 *  open a line. */
const WRAP_UNIT =
	/[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff][、。，．！？」』）]*|[^\s\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]+/g;

/** Greedy word-wrap for the current ctx.font. */
export function wrapLines(ctx: CanvasRenderingContext2D, text: string, maxWidth: number): string[] {
	const lines: string[] = [];
	let line = '';
	for (const chunk of text.split(' ')) {
		// A space-separated word is one unit; an unspaced run, one per character.
		const units = chunk.match(WRAP_UNIT) ?? [];
		units.forEach((u, i) => {
			const trial = line ? (i === 0 ? `${line} ${u}` : line + u) : u;
			if (ctx.measureText(trial).width > maxWidth && line) {
				lines.push(line);
				line = u;
			} else {
				line = trial;
			}
		});
	}
	if (line) lines.push(line);
	return lines;
}

/** Pick the largest quote font size whose wrapped lines fit the target box. */
export function fitQuote(
	ctx: CanvasRenderingContext2D,
	text: string,
	maxWidth: number,
	maxHeight: number,
	style: string,
	largest = 70,
	smallest = 30
): { lines: string[]; fontSize: number; lineHeight: number } {
	for (let fs = largest; fs >= smallest; fs -= 2) {
		ctx.font = `${style} ${fs}px ${CARD_SERIF}`;
		const lines = wrapLines(ctx, text, maxWidth);
		const lineHeight = fs * 1.34;
		if (lines.length * lineHeight <= maxHeight) return { lines, fontSize: fs, lineHeight };
	}
	ctx.font = `${style} ${smallest}px ${CARD_SERIF}`;
	return { lines: wrapLines(ctx, text, maxWidth), fontSize: smallest, lineHeight: smallest * 1.34 };
}

/**
 * The Ochorus mark, from the real artwork.
 *
 * This was the THIRD hand-drawn copy of the logo — 24×24 stroke paths captioned
 * "from BrandMark.svelte", carrying the same wrong-way quill as the other two,
 * and left behind when those were replaced. Quote cards are shared publicly, so
 * it was the retired mark that went out on them.
 *
 * The artwork is fills, not strokes, so this fills; and its viewBox is
 * normalised to `0 0 w h`, so fitting it into a box is one uniform scale.
 */
const markPath = (() => {
	let cached: { path: Path2D; vw: number; vh: number } | null = null;
	return (size: number) => {
		if (!cached) {
			const [, vw, vh] = /viewBox="0 0 ([\d.]+) ([\d.]+)"/.exec(markSvg)!.map(Number);
			const path = new Path2D();
			for (const [, d] of markSvg.matchAll(/ d="([^"]+)"/g)) path.addPath(new Path2D(d));
			cached = { path, vw, vh };
		}
		const k = size / Math.max(cached.vw, cached.vh);
		const fitted = new Path2D();
		fitted.addPath(cached.path, new DOMMatrix().scale(k));
		return fitted;
	};
})();

export function drawMark(ctx: CanvasRenderingContext2D, x: number, y: number, size: number, color: string) {
	ctx.save();
	ctx.translate(x, y);
	ctx.fillStyle = color;
	ctx.fill(markPath(size));
	ctx.restore();
}

/** The face each script's quote is actually drawn in — what has to be LOADED
 *  before the canvas paints, since `ctx.fillText` does not wait for a webfont
 *  the way the DOM does: it silently falls back and the PNG keeps the fallback
 *  forever. Mirrors the non-Latin families in `SERIF`. */
export const SCRIPT_FACE: Record<string, string> = {
	arabic: 'Amiri',
	devanagari: 'Tiro Devanagari Hindi',
	cyrillic: 'PT Serif',
	ethiopic: 'Noto Serif Ethiopic',
	korean: 'Noto Serif KR',
	japanese: 'Noto Serif JP',
	chinese: 'Noto Serif SC'
};

/** Scripts a card draws that the COVER table (`scriptOf`) leaves out: covers
 *  correct only the scripts whose metrics differ from the Latin recipes, but a
 *  card still has to preload these faces and must not slant them. Before this,
 *  an Amharic card never preloaded Noto Serif Ethiopic: `scriptOf('am')` is
 *  null, so the entry above was unreachable. */
const CARD_ONLY_SCRIPT: Record<string, string> = {
	Ethi: 'ethiopic',
	Kore: 'korean',
	Jpan: 'japanese',
	// Until covers carry a Chinese correction (`coverStyles.COVER_SCRIPTS`),
	// which lands with the first Chinese book: a cover-type.css change redraws
	// every share twin, so it rides with the twins that need it.
	Hans: 'chinese'
};

/** The script a card in this language is set for; null for Latin. */
export function cardScript(language: string): string | null {
	const cover = scriptOf(language);
	if (cover) return cover;
	try {
		return CARD_ONLY_SCRIPT[new Intl.Locale(language).maximize().script ?? ''] ?? null;
	} catch {
		return null;
	}
}

export async function ensureFonts(script: string | null, text = ''): Promise<void> {
	try {
		const fonts = (document as Document & { fonts?: FontFaceSet }).fonts;
		if (!fonts) return;
		const face = script && SCRIPT_FACE[script];
		await Promise.all([
			fonts.load("italic 600 64px 'Fraunces Variable'"),
			fonts.load("600 40px 'Fraunces Variable'"),
			// The script face at both sizes the card sets it at. Without this the
			// card drew Arabic in the device serif even though the stack named
			// Amiri, because nothing had asked the browser to fetch it yet.
			// WITH the card's text: `load` fetches only the faces whose
			// unicode-range covers the text it is given, and defaults to " ". For a
			// face split into numbered slices (Noto Serif KR, ~120 of them) that means
			// the Latin slice alone, and every syllable on the card draws in the
			// device font the canvas falls back to.
			...(face
				? [fonts.load(`400 64px '${face}'`, text || ' '), fonts.load(`600 34px '${face}'`, text || ' ')]
				: [])
		]);
		await fonts.ready;
	} catch {
		/* fall back to Georgia — still a serif, still legible */
	}
}

/** The card's paper, and a hairline frame inset from its edge. */
export function drawPaper(ctx: CanvasRenderingContext2D) {
	ctx.fillStyle = PAPER;
	ctx.fillRect(0, 0, SIZE, SIZE);
	ctx.strokeStyle = 'rgba(34,28,21,0.14)';
	ctx.lineWidth = 2;
	ctx.strokeRect(48.5, 48.5, SIZE - 97, SIZE - 97);
}

/** Load a same-origin image for a canvas, or null if it does not load. */
async function loadImage(src: string): Promise<HTMLImageElement | null> {
	const img = new Image();
	img.decoding = 'async';
	img.src = src;
	try {
		await img.decode();
		return img;
	} catch {
		return null;
	}
}

/** The card mounted on the book's painting: the art cover-fitted to the whole
 *  card, and the paper laid over it with a thin margin of painting showing
 *  round it, like a print in a mat of its own picture. */
export function drawGround(ctx: CanvasRenderingContext2D, img: HTMLImageElement) {
	const scale = Math.max(SIZE / img.naturalWidth, SIZE / img.naturalHeight);
	const w = img.naturalWidth * scale;
	const h = img.naturalHeight * scale;
	ctx.drawImage(img, (SIZE - w) / 2, (SIZE - h) / 2, w, h);
	const inset = 64;
	ctx.save();
	ctx.shadowColor = 'rgba(20,14,8,0.35)';
	ctx.shadowBlur = 28;
	ctx.shadowOffsetY = 6;
	ctx.fillStyle = PAPER;
	ctx.fillRect(inset, inset, SIZE - inset * 2, SIZE - inset * 2);
	ctx.restore();
	ctx.strokeStyle = 'rgba(176,125,34,0.45)';
	ctx.lineWidth = 2;
	ctx.strokeRect(inset + 14.5, inset + 14.5, SIZE - inset * 2 - 29, SIZE - inset * 2 - 29);
}

/** The card's foot: a gold rule, the mark and wordmark, and the site. */
export function drawFooter(ctx: CanvasRenderingContext2D, margin: number, site?: string) {
	const footY = 946;
	ctx.strokeStyle = 'rgba(176,125,34,0.5)';
	ctx.lineWidth = 1.5;
	ctx.beginPath();
	ctx.moveTo(margin, footY);
	ctx.lineTo(SIZE - margin, footY);
	ctx.stroke();

	drawMark(ctx, margin, footY + 16, 40, INK);
	ctx.fillStyle = INK;
	ctx.font = `700 30px ${CARD_SERIF}`;
	ctx.textBaseline = 'alphabetic';
	ctx.fillText('Ochorus', margin + 54, footY + 47);

	if (site) {
		ctx.fillStyle = MUTED;
		ctx.font = '400 26px Georgia, serif';
		ctx.textAlign = 'right';
		ctx.fillText(site, SIZE - margin, footY + 47);
		ctx.textAlign = 'left';
	}
}

/** Render the card to a PNG Blob. */
export async function renderQuoteCard(opts: QuoteCardOptions): Promise<Blob> {
	const ground = opts.ground ? await loadImage(opts.ground) : null;
	try {
		return await paintQuoteCard(opts, ground);
	} catch (e) {
		// A painting the canvas may not read back (cross-origin, as in the app)
		// makes toBlob throw: send the plain card rather than nothing.
		if (ground) return await paintQuoteCard(opts, null);
		throw e;
	}
}

async function paintQuoteCard(opts: QuoteCardOptions, ground: HTMLImageElement | null): Promise<Blob> {
	const script = cardScript(opts.language ?? 'en');
	const style = quoteStyle(script);
	await ensureFonts(script, [opts.quote, opts.author, opts.source].join(' '));
	const canvas = document.createElement('canvas');
	canvas.width = SIZE;
	canvas.height = SIZE;
	const ctx = canvas.getContext('2d');
	if (!ctx) throw new Error('canvas 2d unavailable');

	if (ground) drawGround(ctx, ground);
	else drawPaper(ctx);

	const margin = 132;
	const maxWidth = SIZE - margin * 2;

	// Opening quotation glyph.
	ctx.fillStyle = GOLD;
	ctx.font = "700 190px Georgia, 'Times New Roman', serif";
	ctx.textBaseline = 'alphabetic';
	ctx.textAlign = 'left';
	ctx.fillText('“', margin - 6, 268);

	// Quote text, auto-fit and vertically centred in the body region.
	const quote = trimQuote(opts.quote);
	const bodyTop = 300;
	const bodyBottom = 812;
	const { lines, fontSize, lineHeight } = fitQuote(ctx, quote, maxWidth, bodyBottom - bodyTop, style);
	ctx.fillStyle = INK;
	ctx.font = `${style} ${fontSize}px ${CARD_SERIF}`;
	ctx.textBaseline = 'top';
	const blockHeight = lines.length * lineHeight;
	let y = bodyTop + Math.max(0, (bodyBottom - bodyTop - blockHeight) / 2);
	for (const line of lines) {
		ctx.fillText(line, margin, y);
		y += lineHeight;
	}

	// Attribution.
	ctx.fillStyle = INK;
	ctx.font = `600 34px ${CARD_SERIF}`;
	ctx.fillText(`— ${opts.author}`, margin, 864);
	if (opts.source) {
		ctx.fillStyle = MUTED;
		// The source is a BOOK TITLE, so it is translated — Georgia alone has no
		// Devanagari, and this line was the last one still naming it.
		ctx.font = `400 26px ${CARD_SERIF}`;
		ctx.fillText(opts.source, margin, 910);
	}

	drawFooter(ctx, margin, opts.site);

	return await new Promise<Blob>((resolve, reject) => {
		try {
			canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('toBlob failed'))), 'image/png');
		} catch (e) {
			reject(e);
		}
	});
}

/** What became of a card: shared, saved as a download (website), closed by
 *  the reader, or (app only) not handed over at all. */
export type CardShareResult = 'shared' | 'downloaded' | 'dismissed' | 'unavailable';

/**
 * Produce the card and hand it off: the native share sheet with the image file
 * where supported (mobile), otherwise a PNG download. Returns 'shared' |
 * 'downloaded' so the caller can reflect what happened.
 */
export async function shareQuoteCard(opts: QuoteCardOptions): Promise<CardShareResult> {
	const blob = await renderQuoteCard(opts);
	return shareCardImage(blob, 'ochorus-quote.png', `"${trimQuote(opts.quote)}" — ${opts.author}`);
}

/**
 * Hand a rendered card off: the native share sheet with the image file where
 * supported (mobile, and always in the app), otherwise a PNG download. Returns
 * 'shared' | 'downloaded' so the caller can reflect what happened. The app's
 * web view cannot download, so there it is the sheet or nothing: 'dismissed'
 * when the reader closed it, and when the image could not be handed over, the
 * card's words through the sheet instead — 'unavailable' only if even that
 * fails.
 */
export async function shareCardImage(
	blob: Blob,
	filename: string,
	text: string
): Promise<CardShareResult> {
	// The app's native sheet, or the browser's where it takes files. On the
	// website, dismissed or failed, it falls through to a download, as it
	// always has.
	const shared = await shareFile(blob, filename, text);
	if (shared === 'shared') return 'shared';
	if (IS_APP) {
		if (shared === 'aborted') return 'dismissed';
		const words = await share({ text });
		return words === 'shared' ? 'shared' : words === 'aborted' ? 'dismissed' : 'unavailable';
	}
	const url = URL.createObjectURL(blob);
	const a = document.createElement('a');
	a.href = url;
	a.download = filename;
	document.body.appendChild(a);
	a.click();
	a.remove();
	URL.revokeObjectURL(url);
	return 'downloaded';
}
