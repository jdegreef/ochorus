/**
 * Draw New to the Faith's share card (/new/): `static/og/new.png`, 1200x630,
 * committed. NOT part of the build or CI; run it by hand when the copy or the
 * drawing should move:
 *
 *     cd frontend && npm run og:new
 *
 * WHAT IT IS
 * The page a pastor or friend sends to someone who has just believed, so its
 * card is the page's own morning: the hero's dawn redrawn in daylight, a whole
 * sun rising over the hills, the page's eyebrow and welcome as the headline.
 * It replaced a house-ground card (`generate-og.mjs`) that was mostly empty
 * dark ground with the sun cut off at the frame, and read at phone size as any
 * other Ochorus page rather than a welcome.
 *
 * The eyebrow and headline are the page's own words (`newFaithCopy/en.ts`), so
 * the card and the page say the same thing. English only, like the card it
 * replaced: the page links this one file in every language.
 *
 * WHY CHROMIUM, like `generate-home-og.mjs`: the card is set in the brand faces
 * (Fraunces with its italic, Hanken Grotesk), which ship as variable woff2 that
 * satori cannot read.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { chromium } from 'playwright';

import copy from '../src/lib/newFaithCopy/en.ts';

const HERE = dirname(fileURLToPath(import.meta.url));
const MODULES = resolve(HERE, '../node_modules');
const OUT = resolve(HERE, '../static/og/new.png');
const W = 1200;
const H = 630;

/** Below the headline: what the page is, and what it costs. */
const SUBTITLE = 'Your first weeks with Jesus, one short reading at a time.';
const FOOTER = 'Free on any phone · No sign-up · ochorus.com/new';

const esc = (s) =>
	s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** The Latin faces of one fontsource stylesheet, their woff2 inlined
 *  (Chromium renders a string; there is no directory for url() to resolve). */
function faces(sheet) {
	const file = resolve(MODULES, sheet);
	return readFileSync(file, 'utf8')
		.split('@font-face')
		.slice(1)
		.map((b) => `@font-face${b.slice(0, b.indexOf('}') + 1)}`)
		.filter((b) => /-(latin|latin-ext)-/.test(b))
		.map((b) =>
			b
				.replace(/,\s*url\(\.\/files\/[^)]+\)\s*format\('woff'\)/g, '')
				.replace(
					/url\(\.\/files\/([^)]+)\)/g,
					(_m, name) =>
						`url(data:font/woff2;base64,${readFileSync(resolve(dirname(file), 'files', name)).toString('base64')})`
				)
		)
		.join('');
}

// "Welcome. You’ve just begun." → a roman lead and a gold italic answer.
const split = copy.title.indexOf('. ');
const lead = split > 0 ? copy.title.slice(0, split + 1) : copy.title;
const accent = split > 0 ? copy.title.slice(split + 2) : '';

const page = `<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
${faces('@fontsource-variable/fraunces/opsz.css')}
${faces('@fontsource-variable/fraunces/opsz-italic.css')}
${faces('@fontsource-variable/hanken-grotesk/index.css')}
*{margin:0;box-sizing:border-box}
html,body{width:${W}px;height:${H}px;overflow:hidden}
body{position:relative;background:linear-gradient(180deg,#f6efe4 0%,#f7e6c6 58%,#f2cf8c 100%);font-family:'Hanken Grotesk Variable',sans-serif}
svg{position:absolute;right:-40px;bottom:-10px}
.k{position:absolute;left:80px;top:72px;color:#86601a;font-size:22px;font-weight:600;letter-spacing:.32em}
.t{position:absolute;left:80px;top:150px;width:760px}
.e{color:#86601a;font-size:22px;font-weight:600;letter-spacing:.18em;text-transform:uppercase}
h1{margin-top:22px;color:#221c15;font-family:'Fraunces Variable',serif;font-size:92px;font-weight:600;line-height:1;letter-spacing:-.025em}
h1 em{font-weight:500;color:#86601a}
.s{margin-top:28px;color:#5a4f44;font-size:30px;font-weight:500;line-height:1.35}
.f{position:absolute;left:80px;bottom:46px;color:#6e6358;font-size:22px;font-weight:500}
</style></head><body>
<svg width="660" height="420" viewBox="0 0 660 420" aria-hidden="true">
	<circle cx="380" cy="330" r="140" fill="#e9b24f" opacity=".85"/>
	<circle cx="380" cy="330" r="200" fill="none" stroke="#c98d2a" stroke-width="2.5" opacity=".45"/>
	<circle cx="380" cy="330" r="265" fill="none" stroke="#c98d2a" stroke-width="2" opacity=".25"/>
	<g stroke="#c98d2a" stroke-width="5" stroke-linecap="round" opacity=".55">
		<line x1="380" y1="20" x2="380" y2="80"/><line x1="170" y1="110" x2="210" y2="150"/><line x1="590" y1="110" x2="550" y2="150"/>
	</g>
	<path d="M0 360 Q170 320 340 350 T660 340 V420 H0Z" fill="#cfa765" opacity=".55"/>
	<path d="M0 395 Q200 365 400 388 T660 380 V420 H0Z" fill="#b88a45" opacity=".55"/>
</svg>
<div class="k">OCHORUS</div>
<div class="t">
	<div class="e">${esc(copy.eyebrow)}</div>
	<h1>${esc(lead)}${accent ? ` <em>${esc(accent)}</em>` : ''}</h1>
	<div class="s">${esc(SUBTITLE)}</div>
</div>
<div class="f">${esc(FOOTER)}</div>
</body></html>`;

const browser = await chromium.launch();
const tab = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
await tab.setContent(page, { waitUntil: 'load' });
await tab.evaluate(() => document.fonts.ready);
writeFileSync(OUT, await tab.screenshot({ type: 'png' }));
await browser.close();
console.log('  ✓ og/new.png  (New to the Faith)');
