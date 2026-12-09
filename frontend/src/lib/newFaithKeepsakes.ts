// New to the Faith's keepsakes (/new/): a verse drawn as a phone lock screen,
// and the milestone cards ("One week with Jesus"). Pure canvas, like the quote
// card ($lib/quoteCard), whose wrapping, fonts and hand-off they share.
//
// hex-ok-file: these render PNGs that leave the site — a lock screen and a
// card someone sends on. They have no theme to follow, so their grounds are
// fixed: four calm ones a reader picks between, all dark enough for white type.

import {
	CARD_SERIF,
	GOLD,
	INK,
	MUTED,
	SIZE,
	cardScript,
	drawFooter,
	drawMark,
	drawPaper,
	ensureFonts,
	fitQuote,
	quoteStyle,
	shareCardImage,
	wrapLines,
	type CardShareResult
} from './quoteCard';

/** A lock screen: a common phone's portrait screen (19.5:9). */
export const WALL_W = 1080;
export const WALL_H = 2340;

/** The grounds a wallpaper is drawn on: [top, bottom] of a soft gradient. */
export const GROUNDS = {
	indigo: ['#2b2970', '#121133'],
	amber: ['#a8742a', '#3f270b'],
	moss: ['#3f5a48', '#18231c'],
	plum: ['#6e4157', '#26141c']
} as const satisfies Record<string, readonly [string, string]>;
export type Ground = keyof typeof GROUNDS;
export const GROUND_NAMES = Object.keys(GROUNDS) as Ground[];

const LIGHT = '#f6efe2';
const SOFT = 'rgba(246, 239, 226, 0.72)';
const GOLD_LIGHT = '#e0b45c';

export interface Wallpaper {
	text: string;
	reference: string;
	/** "OWB": the Bible quoted, after the reference, when the caller knows it. */
	version?: string;
	ground: Ground;
	language?: string;
}

function paintGround(ctx: CanvasRenderingContext2D, w: number, h: number, ground: Ground) {
	const [top, bottom] = GROUNDS[ground];
	const g = ctx.createLinearGradient(0, 0, w * 0.3, h);
	g.addColorStop(0, top);
	g.addColorStop(1, bottom);
	ctx.fillStyle = g;
	ctx.fillRect(0, 0, w, h);
	// The page's sun, low and faint at the far side.
	ctx.save();
	ctx.globalAlpha = 0.16;
	ctx.fillStyle = GOLD_LIGHT;
	ctx.beginPath();
	ctx.arc(w * 0.82, h * 0.98, w * 0.3, 0, Math.PI * 2);
	ctx.fill();
	ctx.globalAlpha = 0.12;
	ctx.strokeStyle = GOLD_LIGHT;
	ctx.lineWidth = 3;
	for (const r of [0.45, 0.6]) {
		ctx.beginPath();
		ctx.arc(w * 0.82, h * 0.98, w * r, 0, Math.PI * 2);
		ctx.stroke();
	}
	ctx.restore();
}

async function toBlob(canvas: HTMLCanvasElement): Promise<Blob> {
	return new Promise((resolve, reject) =>
		canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('toBlob failed'))), 'image/png')
	);
}

/**
 * Draw a verse as a lock screen. The top third stays empty for the phone's
 * own clock; the verse sits in the middle, its reference under it, and the
 * mark small at the foot.
 */
export async function renderWallpaper(wp: Wallpaper): Promise<Blob> {
	const script = cardScript(wp.language ?? 'en');
	await ensureFonts(script, `${wp.text} ${wp.reference}`);
	const canvas = document.createElement('canvas');
	canvas.width = WALL_W;
	canvas.height = WALL_H;
	const ctx = canvas.getContext('2d');
	if (!ctx) throw new Error('canvas 2d unavailable');
	paintGround(ctx, WALL_W, WALL_H, wp.ground);

	const margin = 120;
	const top = WALL_H * 0.4;
	const box = WALL_H * 0.36;
	const { lines, fontSize, lineHeight } = fitQuote(
		ctx,
		wp.text,
		WALL_W - margin * 2,
		box,
		quoteStyle(script),
		76,
		40
	);
	ctx.fillStyle = LIGHT;
	ctx.textBaseline = 'alphabetic';
	ctx.font = `${quoteStyle(script)} ${fontSize}px ${CARD_SERIF}`;
	let y = top + (box - lines.length * lineHeight) / 2 + fontSize;
	for (const line of lines) {
		ctx.fillText(line, margin, y);
		y += lineHeight;
	}
	ctx.fillStyle = GOLD_LIGHT;
	ctx.fillRect(margin, y + 10, 72, 4);
	ctx.fillStyle = SOFT;
	ctx.font = `600 38px ${CARD_SERIF}`;
	ctx.fillText(wp.version ? `${wp.reference} · ${wp.version}` : wp.reference, margin, y + 78);

	drawMark(ctx, margin, WALL_H - 230, 56, SOFT);
	ctx.font = `600 34px ${CARD_SERIF}`;
	ctx.fillText('ochorus.com', margin + 76, WALL_H - 190);
	return toBlob(canvas);
}

export async function shareWallpaper(wp: Wallpaper): Promise<CardShareResult> {
	const blob = await renderWallpaper(wp);
	const slug = wp.reference.toLowerCase().replace(/[^a-z0-9]+/g, '-');
	return shareCardImage(blob, `ochorus-${slug}.png`, `${wp.text} (${wp.reference})`);
}

export interface MilestoneCard {
	/** "Day 7". */
	eyebrow: string;
	/** "One week with Jesus". */
	title: string;
	body: string;
	/** A verse to close on, where the page quotes one. */
	verse?: { text: string; ref: string };
	language?: string;
}

/** Draw a milestone as a square paper card, the quote card's family: a
 *  double gold rule, the day, the title, a line, and a verse to close. */
export async function renderMilestone(m: MilestoneCard): Promise<Blob> {
	const script = cardScript(m.language ?? 'en');
	await ensureFonts(script, [m.eyebrow, m.title, m.body, m.verse?.text ?? ''].join(' '));
	const canvas = document.createElement('canvas');
	canvas.width = SIZE;
	canvas.height = SIZE;
	const ctx = canvas.getContext('2d');
	if (!ctx) throw new Error('canvas 2d unavailable');
	drawPaper(ctx);
	ctx.strokeStyle = GOLD;
	ctx.lineWidth = 3;
	ctx.strokeRect(78, 78, SIZE - 156, SIZE - 156);

	const margin = 140;
	const width = SIZE - margin * 2;
	ctx.textAlign = 'center';
	ctx.textBaseline = 'alphabetic';
	ctx.fillStyle = GOLD;
	ctx.font = `700 34px ${CARD_SERIF}`;
	ctx.fillText(m.eyebrow.toUpperCase(), SIZE / 2, 230);

	ctx.fillStyle = INK;
	ctx.font = `600 76px ${CARD_SERIF}`;
	let y = 330;
	for (const line of wrapLines(ctx, m.title, width)) {
		ctx.fillText(line, SIZE / 2, y);
		y += 88;
	}
	ctx.fillStyle = MUTED;
	ctx.font = `400 36px ${CARD_SERIF}`;
	y += 10;
	for (const line of wrapLines(ctx, m.body, width)) {
		ctx.fillText(line, SIZE / 2, y);
		y += 50;
	}
	if (m.verse) {
		const room = 900 - y - 40;
		const fit = fitQuote(ctx, `“${m.verse.text}”`, width, room - 50, quoteStyle(script), 38, 26);
		ctx.fillStyle = INK;
		ctx.font = `${quoteStyle(script)} ${fit.fontSize}px ${CARD_SERIF}`;
		y += 40;
		for (const line of fit.lines) {
			y += fit.lineHeight;
			ctx.fillText(line, SIZE / 2, y);
		}
		ctx.fillStyle = GOLD;
		ctx.font = `600 28px ${CARD_SERIF}`;
		ctx.fillText(m.verse.ref, SIZE / 2, y + 48);
	}
	ctx.textAlign = 'left';
	drawFooter(ctx, margin, 'ochorus.com');
	return toBlob(canvas);
}

export async function shareMilestone(m: MilestoneCard, text: string): Promise<CardShareResult> {
	return shareCardImage(await renderMilestone(m), 'ochorus-milestone.png', text);
}
