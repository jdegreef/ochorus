/**
 * The Not One Failed covers (2026-12-14): one mid-century travel-poster cover
 * per book of the series on the promises of God, the title set in a tall
 * condensed band across the top and a flat-colour scene below it.
 *
 *     node scripts/not-one-failed-covers.mjs [OUTDIR]
 *
 * The founder picked this look ("Travel poster", style 8) from twenty mockups.
 * The words are drawn INTO the picture, so each file is a DESIGNED cover:
 * registered with its digest in `library/designed_covers.py` and frozen. This
 * script is the receipt for how they were made, not a step anything re-runs;
 * replacing one on purpose is a new file plus a new digest.
 *
 * The scenes keep the series' first ones (`original_grounds/not_one_failed.py`):
 * - yes-in-him: Genesis 15:5, a robed man on a hill, arm lifted to the stars,
 *   in front of a big rising moon.
 * - great-things: Jeremiah 33:3, the sun behind range after range of mountains
 *   and a road running out toward them.
 * - hide-it-post-it-say-it: Deuteronomy 6:9, a small house with its door lit
 *   and a scroll on the doorpost.
 *
 * Fonts (Bebas Neue, Space Grotesk; OFL) load from Google Fonts, so this needs
 * the network. Playwright's Chromium draws at 2x, giving 1200x1600 JPEGs.
 */
import { createRequire } from 'node:module';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const OUT = path.resolve(process.argv[2] ?? 'static/covers');

const rnd = (seed) => {
	let s = seed * 9301 + 49297;
	return () => (s = (s * 9301 + 49297) % 233280) / 233280;
};
const sparkle = (x, y, s, fill) => {
	const k = s * 0.12;
	return `<path d="M${x} ${y - s}C${x + k} ${y - k} ${x + k} ${y - k} ${x + s} ${y}C${x + k} ${y + k} ${x + k} ${y + k} ${x} ${y + s}C${x - k} ${y + k} ${x - k} ${y + k} ${x - s} ${y}C${x - k} ${y - k} ${x - k} ${y - k} ${x} ${y - s}Z" fill="${fill}"/>`;
};
/** A robed figure with a staff and one arm lifted; feet at (x, y). */
const figure = (x, y, h, fill) =>
	`<g transform="translate(${x} ${y}) scale(${h / 100})" fill="${fill}"><path d="M-14 0 L-11 -52 Q-10 -62 -2 -64 L6 -64 Q13 -62 14 -52 L16 0Z"/><circle cx="2" cy="-74" r="9"/><path d="M8 -60 L26 -96 L31 -93 L15 -56Z"/><path d="M-9 -58 L-22 -28 L-17 -26 L-5 -50Z"/><path d="M-24 0 L-27 -70 L-23 -70 L-20 0Z"/></g>`;
/** A small house, door and window lit, a scroll on the doorpost; base at (x, y). */
const house = (x, y, w, body, light, scroll = '#f3e3b0') => {
	const h = w * 0.72,
		d = w * 0.22;
	return `<g transform="translate(${x} ${y})"><path d="M${-w / 2 - w * 0.08} ${-h} L0 ${-h - w * 0.42} L${w / 2 + w * 0.08} ${-h}Z" fill="${body}"/><rect x="${-w / 2}" y="${-h}" width="${w}" height="${h}" fill="${body}"/><rect x="${-d / 2 + w * 0.12}" y="${-h * 0.78}" width="${d}" height="${h * 0.78}" fill="${light}"/><rect x="${-w * 0.38}" y="${-h * 0.72}" width="${w * 0.2}" height="${w * 0.18}" fill="${light}" opacity=".85"/><rect x="${d / 2 + w * 0.16}" y="${-h * 0.66}" width="${w * 0.05}" height="${w * 0.16}" rx="${w * 0.02}" fill="${scroll}"/></g>`;
};
const road = (top, bot, w, fill, cx = 300) =>
	`<path d="M${cx - 3} ${top} L${cx + 3} ${top} L${cx + w} ${bot} L${cx - w} ${bot}Z" fill="${fill}"/>`;

const BOOKS = [
	{
		n: 1,
		slug: 'yes-in-him',
		lines: ['Yes', 'in Him'],
		band: '#111',
		art: `<rect width="600" height="800" fill="#0d3b66"/><circle cx="300" cy="470" r="150" fill="#f4d35e"/>${sparkle(150, 340, 26, '#faf0ca')}${sparkle(470, 300, 18, '#faf0ca')}${sparkle(500, 470, 12, '#faf0ca')}<path d="M0 640 Q300 540 600 640 L600 800 L0 800Z" fill="#ee964b"/>${figure(320, 600, 120, '#0a1f33')}`
	},
	{
		n: 2,
		slug: 'great-things',
		lines: ['Great', 'Things'],
		band: '#30638e',
		art: `<rect width="600" height="800" fill="#edae49"/><circle cx="300" cy="480" r="120" fill="#fff4d6"/><path d="M0 620 L120 440 L230 560 L330 400 L460 580 L600 460 L600 800 L0 800Z" fill="#d1495b"/><path d="M0 690 L160 560 L300 660 L440 560 L600 680 L600 800 L0 800Z" fill="#30638e"/>${road(640, 800, 120, '#fff4d6')}`
	},
	{
		n: 3,
		slug: 'hide-it-post-it-say-it',
		lines: ['Hide It,', 'Post It,', 'Say It'],
		band: '#111',
		art: `<rect width="600" height="800" fill="#1b4332"/><circle cx="300" cy="560" r="190" fill="#f4a259"/><path d="M0 680 Q300 620 600 680 L600 800 L0 800Z" fill="#2d6a4f"/>${house(300, 690, 170, '#0f2a1f', '#ffe8a3')}`
	}
];

const page = (b) => {
	const three = b.lines.length > 2;
	const bandH = three ? 330 : 300;
	return `<!doctype html><html><head>
<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Space+Grotesk:wght@600&display=block" rel="stylesheet">
<style>*{margin:0}body{width:600px;height:800px;position:relative;overflow:hidden}
svg{position:absolute;inset:0}
.band{position:absolute;left:0;right:0;top:0;height:${bandH}px;background:${b.band}}
.t{position:absolute;left:30px;right:30px;top:40px;font:400 ${three ? 92 : 132}px/0.9 'Bebas Neue';color:#fff;text-align:center;letter-spacing:.02em}
.n{position:absolute;left:0;right:0;top:${bandH - 40}px;text-align:center;font:600 20px 'Space Grotesk';letter-spacing:.3em;color:#fffc}
</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 800" width="600" height="800">${b.art}</svg>
<div class="band"></div><div class="t">${b.lines.join('<br>')}</div><div class="n">NOT ONE FAILED · ${b.n}</div>
</body></html>`;
};

const browser = await chromium.launch();
const tab = await browser.newPage({ viewport: { width: 600, height: 800 }, deviceScaleFactor: 2 });
for (const b of BOOKS) {
	await tab.setContent(page(b), { waitUntil: 'networkidle' });
	await tab.evaluate(() => document.fonts.ready);
	const file = path.join(OUT, `${b.slug}.jpg`);
	await tab.screenshot({ path: file, type: 'jpeg', quality: 90 });
	console.log(file);
}
await browser.close();
