/**
 * The Meat for the Believer covers (2026-12-28): Coram Deo and After His Heart
 * as a pair, "Title in a circle" — the series' name running round a ring, the
 * book's title inside it, on a deep field of the book's own colour.
 *
 *     node scripts/meat-for-the-believer-covers.mjs [OUTDIR] [SLUG.LANG ...]
 *
 * The founder picked this look (option 9) from fifty mockups. The words are
 * drawn INTO the picture, so each file is a DESIGNED cover, registered with its
 * digest in `library/designed_covers.py` and frozen. Unlike the English-only
 * series before it, BOTH works are translated, so every edition gets a file of
 * its own in its own language — `/covers/<slug>.jpg` for English and
 * `/covers/<lang>/<slug>.jpg` for the rest — with the series' name, title and
 * subtitle read from the fixture. This script is the receipt for how they were
 * made, not a step anything re-runs; replacing one on purpose is a new file
 * plus a new digest.
 *
 * The ring's words are measured in the page and repeated, then scaled, until
 * they go exactly once round, so a long series name (Luganda) and a short one
 * (Chinese) both close the circle. No letter-spacing is added to the ring: it
 * breaks the joining of Arabic and the conjuncts of Devanagari.
 *
 * Fonts (Fraunces, Noto Serif and its script families; OFL) load from Google
 * Fonts, so this needs the network. Playwright's Chromium draws at 2x, giving
 * 1200x1600 JPEGs. Run `backend/scripts/build_cover_assets.py` afterwards for
 * the webp variants.
 */
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const [out = 'static/covers', ...only] = process.argv.slice(2);
const OUT = path.resolve(out);
const CONTENT = path.resolve('../backend/library/fixtures/content');

const SERIES = 'meat-for-the-believer';
/** Each work's field and ink, as mocked: deep teal and gold, deep brown and mint. */
const LOOK = {
	'coram-deo': { field: '#0e3b43', glow: '#16525c', ink: '#e9b44c' },
	'after-his-heart': { field: '#3b2a14', glow: '#4f3a1e', ink: '#9fd3a8' }
};
const PAPER = '#f3ead8';
const TITLE_BREAK = { 'after-his-heart.ja': '御心にかなう\n牧者' };

/** The face for each script. Fraunces has Latin and Vietnamese; the rest are Noto. */
const FACE = {
	am: "'Noto Serif Ethiopic'",
	ar: "'Noto Naskh Arabic'",
	hi: "'Noto Serif Devanagari'",
	ja: "'Noto Serif JP'",
	ko: "'Noto Serif KR'",
	ru: "'Noto Serif'",
	uk: "'Noto Serif'"
};
const face = (lang) => `${FACE[lang] ?? "'Fraunces'"}, 'Noto Serif', serif`;
/** Scripts without capitals keep their letters; the rest set the ring in capitals. */
const CAPS = (lang) => !['am', 'ar', 'hi', 'pa', 'ja', 'ko'].includes(lang);
const FONTS =
	'https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,600;0,9..144,700;1,9..144,400' +
	'&family=Noto+Serif:ital,wght@0,600;0,700;1,400&family=Noto+Serif+Ethiopic:wght@400;700' +
	'&family=Noto+Naskh+Arabic:wght@400;700&family=Noto+Serif+Devanagari:wght@400;700' +
	'&family=Noto+Serif+JP:wght@400;700&family=Noto+Serif+KR:wght@400;700&display=block';

const read = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const seriesRows = read(path.join(CONTENT, 'series.json'));
const seriesName = (lang) =>
	lang === 'en'
		? seriesRows.find((r) => r.model === 'library.series' && r.fields.slug === SERIES).fields.title
		: seriesRows.find(
				(r) =>
					r.model === 'library.seriestranslation' &&
					r.fields.series[0] === SERIES &&
					r.fields.language === lang
			)?.fields.title;

const editions = fs
	.readdirSync(path.join(CONTENT, 'books'))
	.filter((f) => /^(coram-deo|after-his-heart)\.[a-z]+\.json$/.test(f))
	.map((f) => read(path.join(CONTENT, 'books', f))[0].fields)
	.filter((b) => !only.length || only.includes(`${b.slug}.${b.language}`))
	.sort((a, b) => `${a.slug}.${a.language}`.localeCompare(`${b.slug}.${b.language}`));

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function page(b) {
	const { field, glow, ink } = LOOK[b.slug];
	const lang = b.language;
	const ring = seriesName(lang);
	if (!ring) throw new Error(`no series name in ${lang}`);
	const dir = lang === 'ar' ? 'rtl' : 'ltr'; // the title and subtitle; the ring takes the text's own direction
	const words = CAPS(lang) ? ring.toLocaleUpperCase(lang) : ring;
	// Japanese has no spaces to wrap at, so its title breaks between phrases here.
	const title = TITLE_BREAK[`${b.slug}.${lang}`] ?? b.title;
	// The ring: centre (300, 330), the gold circle at r 214, the words on r 236.
	return `<!doctype html><html lang="${lang}"><head><meta charset="utf-8">
<link rel="stylesheet" href="${FONTS}">
<style>
html,body{margin:0}
.c{position:relative;width:600px;height:800px;overflow:hidden;background:radial-gradient(circle at 50% 41%, ${glow} 0, ${field} 62%)}
svg{position:absolute;inset:0}
.t{position:absolute;left:120px;top:190px;width:360px;height:280px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:${PAPER};font-family:${face(lang)};font-weight:700;line-height:1.08;overflow-wrap:normal;word-break:keep-all}
#title{width:100%;white-space:pre-line}
.rule{width:56px;height:3px;background:${ink};margin-top:22px;flex:none}
.s{position:absolute;left:70px;width:460px;top:612px;text-align:center;color:${PAPER};font-family:${face(lang)};font-style:${['en', 'es', 'fr', 'pt', 'sw', 'lg', 'vi', 'ru', 'uk'].includes(lang) ? 'italic' : 'normal'};font-weight:400;font-size:25px;line-height:1.3;opacity:.92}
.a{position:absolute;left:0;right:0;bottom:46px;text-align:center;color:${ink};font-family:'Fraunces',serif;font-weight:600;font-size:21px;letter-spacing:6px}
</style></head><body>
<div class="c">
<svg viewBox="0 0 600 800" width="600" height="800">
<circle cx="300" cy="330" r="214" fill="none" stroke="${ink}" stroke-width="3.5"/>
<circle cx="300" cy="330" r="200" fill="none" stroke="${ink}" stroke-width="1" opacity=".55"/>
<path id="ring" d="M300 330m0 -236a236 236 0 1 1 0 472a236 236 0 1 1 0 -472" fill="none"/>
<text id="rt" fill="${ink}" style="font-family:${face(lang)};font-weight:700;font-size:24px" dominant-baseline="central"><textPath href="#ring" startOffset="0"></textPath></text>
</svg>
<div class="t" dir="${dir}"><div id="title" lang="${lang}">${esc(title)}</div><div class="rule"></div></div>
<div class="s" id="sub" dir="${dir}" lang="${lang}">${esc(b.subtitle || '')}</div>
<div class="a">JAMES DEGREEF</div>
</div>
<script>window.RING=${JSON.stringify(words)};</script>
</body></html>`;
}

/** In the page: fill the ring exactly, and grow the title to fill its box. */
function fit() {
	const C = 2 * Math.PI * 236;
	const tp = document.querySelector('#rt textPath');
	const text = document.getElementById('rt');
	const sep = '\u00a0 \u2022 \u00a0';
	tp.textContent = sep + window.RING;
	const one = tp.getComputedTextLength();
	const n = Math.max(1, Math.round(C / one));
	// The separator leads each copy: a trailing one was lost at the seam
	// next to Arabic and Japanese words.
	tp.textContent = (sep + window.RING).repeat(n);
	const size = Math.min(30, Math.max(14, (24 * C) / (n * one) - 0.4));
	text.style.fontSize = size + 'px';
	// Close any small gap left by rounding with even spacing between the copies.
	const len = tp.getComputedTextLength();
	// Not for Arabic: spacing letters out along the path pulls its joined
	// letters apart, so there the rounding gap is left at the seam.
	if (len < C - 2 && document.documentElement.lang !== 'ar') {
		text.setAttribute('textLength', String(C - 1));
		text.setAttribute('lengthAdjust', 'spacing');
		tp.setAttribute('textLength', String(C - 1));
	}
	const t = document.getElementById('title');
	const box = t.parentElement;
	let s = 84;
	const fits = () => t.scrollWidth <= t.clientWidth && box.scrollHeight <= 280;
	t.style.fontSize = s + 'px';
	while (s > 30 && !fits()) t.style.fontSize = --s + 'px';
	return { ring: n, ringSize: size.toFixed(1), title: s };
}

const browser = await chromium.launch();
const ctx = await browser.newContext({
	viewport: { width: 600, height: 800 },
	deviceScaleFactor: 2
});
const pg = await ctx.newPage();
for (const b of editions) {
	await pg.setContent(page(b), { waitUntil: 'networkidle' });
	await pg.evaluate(() => document.fonts.ready);
	const m = await pg.evaluate(fit);
	const dest =
		b.language === 'en'
			? path.join(OUT, `${b.slug}.jpg`)
			: path.join(OUT, b.language, `${b.slug}.jpg`);
	fs.mkdirSync(path.dirname(dest), { recursive: true });
	await pg.locator('.c').screenshot({ path: dest, type: 'jpeg', quality: 90 });
	console.log(path.relative(OUT, dest), JSON.stringify(m));
}
await browser.close();
