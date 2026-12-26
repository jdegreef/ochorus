/**
 * The Those Who Called on His Name covers (2026-12-26): eighteen tooled-leather
 * bindings, one per book of the series on prayer in Bible lives, with the title
 * and one emblem stamped in gold.
 *
 *     node scripts/those-who-called-covers.mjs [OUTDIR] [SLUG ...]
 *
 * The founder picked this look ("Leather and gold", style 34) from forty
 * mockups. The words are drawn INTO the picture, so each file is a DESIGNED
 * cover: registered with its digest in `library/designed_covers.py` and frozen.
 * This script is the receipt for how they were made, not a step anything
 * re-runs; replacing one on purpose is a new file plus a new digest.
 *
 * The title carries the cover at the ~62px "Read in order" thumbnail, so each
 * one is broken by hand into big words and small joining words (`*` marks a
 * small line), and the page then grows the big words until they fill the box. A
 * title with one long big word (On the Watchtower) is drawn taller instead.
 *
 * Fonts (Cinzel, Cinzel Decorative; OFL) load from Google Fonts, so this needs
 * the network. Playwright's Chromium draws at 2x, giving 1200x1600 JPEGs.
 */
import { createRequire } from 'node:module';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [out = 'static/covers', ...only] = process.argv.slice(2);
const OUT = path.resolve(out);

const G = 'url(#gold)';
/** A gold shape, a gold line, and a line or shape in the leather's own dark. */
const fill = (d) => `<path d="${d}" fill="${G}"/>`;
const line = (d, w = 6) =>
	`<path d="${d}" fill="none" stroke="${G}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const cut = (d, w = 5) =>
	`<path d="${d}" fill="none" stroke="var(--dark)" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const hole = (d) => `<path d="${d}" fill="var(--dark)"/>`;
const disc = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${G}"/>`;
const at = (x, y, s, inner) => `<g transform="translate(${x} ${y}) scale(${s})">${inner}</g>`;
const spokes = (cx, cy, r0, r1, n, from = 0, to = 360, w = 6) => {
	let d = '';
	for (let i = 0; i < n; i++) {
		const a = ((from + ((to - from) * i) / (to - from === 360 ? n : n - 1)) * Math.PI) / 180;
		const [c, s] = [Math.cos(a), Math.sin(a)];
		d += `M${(cx + r0 * c).toFixed(1)} ${(cy + r0 * s).toFixed(1)}L${(cx + r1 * c).toFixed(1)} ${(cy + r1 * s).toFixed(1)}`;
	}
	return line(d, w);
};
const star = (x, y, s) =>
	fill(
		`M${x} ${y - s}Q${x + s * 0.1} ${y - s * 0.1} ${x + s} ${y}Q${x + s * 0.1} ${y + s * 0.1} ${x} ${y + s}Q${x - s * 0.1} ${y + s * 0.1} ${x - s} ${y}Q${x - s * 0.1} ${y - s * 0.1} ${x} ${y - s}Z`
	);
/** A flame standing on (0, 0), 100 tall. */
const FLAME =
	'M0 0C-44 -5 -40 -42 -14 -62C-2 -72 0 -88 8 -100C20 -80 18 -68 30 -52C48 -28 36 -2 0 0Z';
const flame = (x, y, s) => at(x, y, s, fill(FLAME) + at(0, -4, 0.52, hole(FLAME)));
const cloud = (x, y, s) =>
	at(
		x,
		y,
		s,
		fill(
			'M-88 0C-116 0 -118 -36 -88 -38C-90 -66 -56 -80 -38 -62C-28 -94 26 -98 36 -62C56 -78 86 -62 80 -38C114 -40 116 0 88 0Z'
		)
	);

// Emblems live in a circle of radius 118 centred on (0, 0).
const EMBLEM = {
	// Genesis 5:24, a robed walker with a staff against the sun.
	walker:
		line('M-60 45A80 80 0 1 1 57 48', 7) +
		spokes(0, -8, 92, 106, 17, 150, 390, 5) +
		line('M-92 66C-56 40 -10 46 20 52C52 58 76 52 92 44', 7) +
		line('M-58 86C-20 72 26 86 58 76', 5) +
		at(
			-4,
			50,
			1.22,
			line('M-3 -20L-12 -3L-5 -2M6 -20L12 -2L19 -2', 6) +
				fill(
					'M-16 -13C-15 -34 -14 -52 -10 -66C-8 -74 -4 -77 2 -77C9 -77 13 -72 14 -64C15 -50 15 -34 20 -14C8 -9 -6 -9 -16 -13Z'
				) +
				fill(
					'M-10 -62C-13 -78 -10 -97 3 -99C13 -100 17 -92 15 -85C17 -82 14 -77 11 -76C8 -72 -2 -64 -10 -62Z'
				) +
				line('M6 -66L18 -52L29 -58', 6) +
				line('M27 -92L34 -1', 3.4)
		),
	// Exodus: the mountain of God, the fire on it, the river running from it.
	mountain:
		fill('M-98 44L-44 -34L-22 -6L14 -64L98 44Z') +
		cut('M14 -64L2 -26L18 -8L6 24M-44 -34L-50 -4L-38 14') +
		flame(14, -58, 0.46) +
		line('M-84 62Q-63 50 -42 62T0 62T42 62T84 62M-64 82Q-48 71 -32 82T0 82T32 82T64 82', 7),
	// Exodus 34: the two tablets.
	tablets:
		fill('M-78 74V-40C-78 -86 -6 -86 -6 -40V74Z') +
		fill('M6 74V-40C6 -86 78 -86 78 -40V74Z') +
		cut(
			'M-60 -32H-24M-60 -10H-24M-60 12H-24M-60 34H-24M-60 56H-24M24 -32H60M24 -10H60M24 12H60M24 34H60M24 56H60',
			6
		),
	// Judges 7: Gideon's torch in the broken jar.
	torch:
		flame(0, 8, 1.06) +
		fill('M-24 14H24L22 26C62 42 60 82 26 98H-26C-60 82 -62 42 -22 26Z') +
		cut('M-4 26L12 46L-12 62L8 80L-4 98', 6) +
		spokes(0, -30, 76, 98, 9, 200, 340, 6),
	// 1 Samuel 3: the lamp of God had not yet gone out.
	lamp:
		flame(62, -4, 0.72) +
		fill(
			'M-78 -6C-60 -14 -30 -16 0 -16C24 -16 44 -12 74 -6C70 26 44 48 10 48H-22C-50 46 -74 24 -78 -6Z'
		) +
		`<path d="M-70 -2C-106 -20 -112 32 -56 28" fill="none" stroke="${G}" stroke-width="9"/>` +
		cut('M-52 6C-24 14 20 14 48 6', 5) +
		fill('M-28 52H16L30 74H-42Z') +
		spokes(62, -34, 52, 66, 7, 205, 335, 5),
	// 1 Samuel 16: David's harp.
	harp:
		line('M-52 78C-98 20 -84 -44 -40 -66C-52 -82 -40 -98 -24 -90', 12) +
		line('M52 78C98 20 84 -44 40 -66C52 -82 40 -98 24 -90', 12) +
		line('M-64 -34H64', 10) +
		fill('M-60 66H60L48 94H-48Z') +
		line('M-40 -34V66M-20 -34V66M0 -34V66M20 -34V66M40 -34V66', 4),
	// 2 Samuel, Psalm 51: the crown over the broken heart.
	crown:
		fill('M-56 -28L-68 -82L-36 -58L-18 -96L0 -62L18 -96L36 -58L68 -82L56 -28Z') +
		disc(-70, -88, 7) +
		disc(-18, -102, 7) +
		disc(18, -102, 7) +
		disc(70, -88, 7) +
		fill('M0 98C-88 40 -78 -10 -40 -10C-18 -10 -4 4 0 16C4 4 18 -10 40 -10C78 -10 88 40 0 98Z') +
		cut('M0 14L-14 34L12 50L-10 68L2 98', 8),
	// 2 Kings 19: Hezekiah spreads the letter before the LORD.
	scroll:
		fill('M-66 -62H66V62H-66Z') +
		fill('M-88 -78H88C100 -78 100 -52 88 -52H-88C-100 -52 -100 -78 -88 -78Z') +
		fill('M-88 52H88C100 52 100 78 88 78H-88C-100 78 -100 52 -88 52Z') +
		cut('M-72 -52H72M-72 52H72', 4) +
		cut('M-44 -32H44M-44 -14H44M-44 4H44M-44 22H6', 6) +
		`<circle cx="34" cy="28" r="12" fill="var(--dark)"/>`,
	// 1 Kings 18:44: a cloud as small as a man's hand.
	cloud:
		cloud(0, -36, 0.86) +
		at(
			3,
			104,
			0.76,
			fill('M-34 0L-38 -70C-40 -84 -36 -96 -30 -100L32 -100C38 -92 38 -74 34 -60L26 0Z') +
				line('M-25 -94L-34 -146', 16) +
				line('M-8 -96L-10 -160', 16) +
				line('M10 -96L14 -156', 16) +
				line('M25 -92L36 -136', 15) +
				line('M-30 -52C-46 -62 -54 -76 -62 -96', 17)
		),
	// Habakkuk 2:1: the watchtower.
	tower:
		fill('M-38 92L-30 -28H30L38 92Z') +
		fill('M-52 -34V-84H-32V-66H-10V-84H10V-66H32V-84H52V-34Z') +
		cut('M-46 -34H46', 5) +
		hole('M-12 14V-6C-12 -22 12 -22 12 -6V14Z') +
		hole('M-14 92V62C-14 44 14 44 14 62V92Z') +
		line('M-98 92H98', 8) +
		star(-76, -48, 20) +
		star(80, -18, 14) +
		star(-72, 22, 10),
	// Daniel 6:10: windows open toward Jerusalem.
	window:
		`<path d="M-46 84V-26C-46 -88 46 -88 46 -26V84Z" fill="none" stroke="${G}" stroke-width="10"/>` +
		spokes(0, 20, 26, 46, 9, 180, 360, 5) +
		`<path d="M-18 24A18 18 0 0 1 18 24Z" fill="${G}"/>` +
		line('M-40 26H40', 6) +
		fill('M-34 78V52H-22V42H-10V56H2V36H14V50H24V78Z') +
		fill('M-56 84L-94 98V-24L-56 -44Z') +
		fill('M56 84L94 98V-24L56 -44Z') +
		cut(
			'M-84 0L-66 -8M-84 24L-66 16M-84 48L-66 40M-84 72L-66 64M84 0L66 -8M84 24L66 16M84 48L66 40M84 72L66 64',
			5
		) +
		line('M-60 90H60', 9),
	// Nehemiah: the wall and the open gate, and the road that leads in.
	gate:
		fill(
			'M-100 34V-20H-82V-6H-68V-20H-50V-66H-32V-52H-10V-66H10V-52H32V-66H50V-20H68V-6H82V-20H100V34Z'
		) +
		hole('M-24 34V-8C-24 -36 24 -36 24 -8V34Z') +
		cut('M-92 14H-34M34 14H92M-50 -20V34M50 -20V34M-72 14V34M72 14V34', 4) +
		fill('M-22 40H22C34 62 -4 70 40 100H-62C-52 72 -12 64 -22 40Z') +
		star(0, -90, 17),
	// Genesis 16 and 21: the well of the God who sees and hears.
	well:
		fill('M-76 -40L0 -92L76 -40Z') +
		line('M-54 -40V26M54 -40V26', 9) +
		line('M0 -40V-14', 4) +
		fill('M-17 -14H17L12 16H-12Z') +
		fill('M-74 26H74V42H-74Z') +
		fill('M-64 48H64L56 96H-56Z') +
		cut(
			'M-60 64H60M-58 80H58M-30 48V64M10 48V64M40 48V64M-44 64V80M-8 64V80M26 64V80M-26 80V96M12 80V96',
			4
		),
	// Mark 1:35: the morning star before the sun is up.
	dawn:
		star(0, -62, 40) +
		`<path d="M-46 32A46 46 0 0 1 46 32Z" fill="${G}"/>` +
		spokes(0, 32, 58, 80, 11, 190, 350, 6) +
		line('M-100 40H100', 8) +
		line('M-74 60Q-55 49 -37 60T0 60T37 60T74 60M-50 80Q-37 70 -25 80T0 80T25 80T50 80', 6),
	// Luke 9:51: the road up to the city on the hill.
	road:
		fill('M-58 -26V-50H-42V-64H-26V-48H-12V-60C-12 -84 16 -84 16 -60V-46H30V-66H44V-50H58V-26Z') +
		hole('M-6 -26V-38C-6 -46 8 -46 8 -38V-26Z') +
		line('M-102 10C-64 -12 -40 -20 0 -20C40 -20 64 -12 102 10', 7) +
		fill(
			'M-4 -12H8C24 8 -44 18 -34 38C-22 58 66 56 38 102H-54C-14 66 -84 62 -76 34C-68 8 2 8 -4 -12Z'
		) +
		spokes(0, -34, 70, 84, 7, 212, 328, 5),
	// Luke 23, Hebrews 1: the cross in the light of the throne.
	cross:
		spokes(0, -14, 76, 104, 24, 0, 360, 9) +
		fill('M-12 98L-10 -70H10L12 98Z') +
		fill('M-50 -42H50V-20H-50Z'),
	// Acts 1 to 12: the house, the lit upper room, the fire above it.
	house:
		flame(0, -48, 0.56) +
		flame(-44, -40, 0.34) +
		flame(44, -40, 0.34) +
		fill('M-86 -32H86V-18H76V92H-76V-18H-86Z') +
		hole('M-52 22V2C-52 -12 -28 -12 -28 2V22Z') +
		hole('M-12 22V2C-12 -12 12 -12 12 2V22Z') +
		hole('M28 22V2C28 -12 52 -12 52 2V22Z') +
		cut('M-76 36H76', 5) +
		hole('M-18 92V66C-18 46 18 46 18 66V92Z') +
		line('M-100 92H100', 7),
	// Acts 16:25: midnight, and the chains fall open.
	chains:
		fill('M10 -98A46 46 0 1 0 44 -28A38 38 0 1 1 10 -98Z') +
		star(54, -78, 15) +
		`<g fill="none" stroke="${G}" stroke-width="10"><circle cx="-72" cy="48" r="27"/><circle cx="72" cy="48" r="27"/><rect x="-50" y="8" width="42" height="21" rx="10.5" transform="rotate(-28 -29 18)"/><rect x="8" y="8" width="42" height="21" rx="10.5" transform="rotate(28 29 18)"/></g>` +
		line('M0 44V62M-20 50L-28 66M20 50L28 66', 6)
};

// `*` marks a small joining line. [r, g, b] is the leather's dye.
const BOOKS = [
	['walking-with-god-in-genesis', ['Walking', '*with', 'God'], 'walker', [0.4, 0.2, 0.09]],
	[
		'from-the-river-to-the-mountain',
		['*From the', 'River', '*to the', 'Mountain'],
		'mountain',
		[0.09, 0.17, 0.38]
	],
	['from-sinai-to-nebo', ['*From', 'Sinai', '*to', 'Nebo'], 'tablets', [0.2, 0.27, 0.13]],
	['torches-in-the-dark', ['Torches', '*in the', 'Dark'], 'torch', [0.37, 0.07, 0.06]],
	[
		'your-servant-is-listening',
		['*Your', 'Servant', '*is', 'Listening'],
		'lamp',
		[0.17, 0.13, 0.38]
	],
	[
		'from-the-fields-to-the-caves',
		['*From the', 'Fields', '*to the', 'Caves'],
		'harp',
		[0.06, 0.26, 0.16]
	],
	[
		'the-crown-and-the-broken-heart',
		['*The', 'Crown', '*and the broken', 'Heart'],
		'crown',
		[0.38, 0.06, 0.17]
	],
	['spread-before-the-lord', ['Spread', '*before the', 'Lord'], 'scroll', [0.1, 0.13, 0.23]],
	[
		'a-cloud-the-size-of-a-hand',
		['*A', 'Cloud', '*the size of a', 'Hand'],
		'cloud',
		[0.05, 0.26, 0.31]
	],
	['on-the-watchtower', ['*On the', 'Watchtower'], 'tower', [0.27, 0.13, 0.26]],
	['windows-toward-jerusalem', ['Windows', '*toward', 'Jerusalem'], 'window', [0.05, 0.21, 0.36]],
	['the-long-way-home', ['*The', 'Long Way', 'Home'], 'gate', [0.34, 0.15, 0.07]],
	['the-god-who-hears-her', ['*The', 'God', '*who', 'Hears Her'], 'well', [0.4, 0.1, 0.24]],
	['long-before-daylight', ['Long', '*before', 'Daylight'], 'dawn', [0.07, 0.11, 0.33]],
	['on-the-road-to-jerusalem', ['*On the', 'Road', '*to', 'Jerusalem'], 'road', [0.33, 0.23, 0.06]],
	[
		'the-cross-and-the-throne',
		['*The', 'Cross', '*and the', 'Throne'],
		'cross',
		[0.25, 0.08, 0.31]
	],
	[
		'the-house-where-they-prayed',
		['*The', 'House', '*where they', 'Prayed'],
		'house',
		[0.05, 0.25, 0.23]
	],
	['singing-at-midnight', ['Singing', '*at', 'Midnight'], 'chains', [0.08, 0.09, 0.2]]
];

const CORNERS = [
	[46, 46, 0],
	[554, 46, 90],
	[554, 754, 180],
	[46, 754, 270]
];

const page = ([, lines, emblem, dye], i) => `<!doctype html><html><head>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&family=Cinzel+Decorative:wght@900&display=block" rel="stylesheet">
<style>*{margin:0;box-sizing:border-box}
body{width:600px;height:800px;position:relative;overflow:hidden;--dark:rgb(${dye.map((v) => Math.round(v * 120)).join(' ')})}
svg{position:absolute;inset:0}
#t{position:absolute;left:54px;right:54px;top:62px;height:${lines.length < 3 ? 320 : 380}px;display:flex;flex-direction:column;align-items:center;justify-content:center;filter:drop-shadow(0 3px 1.5px #000d) drop-shadow(0 -1px 0 #fff6)}
#t span{display:block;width:max-content;white-space:nowrap;line-height:1;background:linear-gradient(172deg,#fff6cf 8%,#ffdf8c 42%,#eab54c 62%,#ffeeb0 92%);-webkit-background-clip:text;color:transparent}
.big{font-family:'Cinzel Decorative';font-weight:900;-webkit-text-stroke:1.6px #ffe39a}
.tall{transform:scaleY(1.45);margin-top:22px;letter-spacing:-.02em}
.small{font-family:Cinzel;font-weight:900;text-transform:uppercase;letter-spacing:.06em;margin:9px 0 3px}
#s{position:absolute;left:0;right:0;bottom:45px;text-align:center;font:700 21px/1 Cinzel;color:#ffdf96;text-shadow:0 2px 2px #000c}
</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 800" width="600" height="800"><defs>
<filter id="leather" x="0" y="0" width="100%" height="100%"><feTurbulence type="turbulence" baseFrequency=".05" numOctaves="4" seed="${i + 3}"/><feDiffuseLighting surfaceScale="2" lighting-color="#fff"><feDistantLight azimuth="235" elevation="50"/></feDiffuseLighting><feColorMatrix values="${dye[0]} 0 0 0 0 0 ${dye[1]} 0 0 0 0 0 ${dye[2]} 0 0 0 0 0 1 0"/></filter>
<radialGradient id="vignette"><stop offset=".4" stop-opacity="0"/><stop offset="1" stop-opacity=".62"/></radialGradient>
<filter id="stamp" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="0" dy="2.5" stdDeviation="1.3" flood-opacity=".9"/></filter>
<linearGradient id="gold" gradientUnits="userSpaceOnUse" x1="-110" y1="-110" x2="110" y2="110"><stop offset="0" stop-color="#fff2c0"/><stop offset=".35" stop-color="#f0c462"/><stop offset=".6" stop-color="#ffe7a0"/><stop offset="1" stop-color="#d79d3a"/></linearGradient>
<linearGradient id="rule" gradientUnits="userSpaceOnUse" x2="600" y2="800"><stop offset="0" stop-color="#ffeeb4"/><stop offset=".3" stop-color="#d9a441"/><stop offset=".6" stop-color="#ffe9a4"/><stop offset="1" stop-color="#c58d30"/></linearGradient></defs>
<rect width="600" height="800" filter="url(#leather)"/><rect width="600" height="800" fill="url(#vignette)"/>
<g filter="url(#stamp)" fill="none" stroke="url(#rule)"><rect x="18" y="18" width="564" height="764" rx="10" stroke-width="7"/><rect x="32" y="32" width="536" height="736" rx="6" stroke-width="2.5"/>
${CORNERS.map(([x, y, a]) => `<path transform="translate(${x} ${y}) rotate(${a}) scale(.62)" stroke-width="5" stroke-linejoin="round" d="M-8 66C-8 16 16 -8 66 -8M-8 66C10 50 12 26 -8 -8C26 12 50 10 66 -8M14 14C26 36 40 40 56 40C40 26 36 26 14 14Z"/>`).join('')}</g>
<g filter="url(#stamp)">${lines.length < 3 ? at(300, 556, 1.32, EMBLEM[emblem]) : at(300, 580, 1.08, EMBLEM[emblem])}</g></svg>
<div id="t">${lines.map((l) => (l[0] === '*' ? `<span class="small">${l.slice(1)}</span>` : `<span class="big${lines.length < 3 ? ' tall' : ''}">${l}</span>`)).join('')}</div>
<div id="s">Those Who Called on His Name · ${i + 1}</div>
</body></html>`;

/** Grow each big word to the box's width (at most MAX), then shrink all to fit its height. */
const fit = () => {
	const MAX = 138;
	const box = document.getElementById('t');
	const spans = [...box.children];
	const sizes = spans.map((s) => {
		s.style.fontSize = '100px';
		const full = (100 * box.clientWidth) / s.offsetWidth;
		return s.classList.contains('big') ? Math.min(MAX, full) : Math.min(46, full);
	});
	const set = (k) =>
		spans.forEach(
			(s, i) => (s.style.fontSize = `${sizes[i] * (s.classList.contains('big') ? k : 1)}px`)
		);
	let k = 1;
	set(k);
	while (
		spans.reduce((h, s) => h + s.offsetHeight + (s.classList.contains('big') ? 0 : 12), 0) >
		box.clientHeight
	)
		set((k -= 0.01));
};

const browser = await chromium.launch();
const tab = await browser.newPage({ viewport: { width: 600, height: 800 }, deviceScaleFactor: 2 });
for (const [i, b] of BOOKS.entries()) {
	if (only.length && !only.includes(b[0])) continue;
	await tab.setContent(page(b, i), { waitUntil: 'networkidle' });
	await tab.evaluate(() => document.fonts.ready);
	const loaded = await tab.evaluate(
		() => [...document.fonts].filter((f) => f.status === 'loaded').length
	);
	if (loaded < 3) throw new Error(`${b[0]}: the Cinzel faces did not load`);
	await tab.evaluate(fit);
	const file = path.join(OUT, `${b[0]}.jpg`);
	await tab.screenshot({ path: file, type: 'jpeg', quality: 90 });
	console.log(file);
}
await browser.close();
