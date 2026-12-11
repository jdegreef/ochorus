/**
 * Generate the app icons and the favicon from the real Ochorus logo.
 *
 * Output: frontend/static/icons/*.png — committed to the repo and served as
 * static assets — and frontend/resources/*.png, the 1024px sources the native
 * app's icons and splash screens are cut from (MOBILE.md). This script is NOT
 * part of the build or CI; run it by hand when the logo changes:
 *
 *     cd frontend
 *     node scripts/generate-icons.mjs
 *     npx @capacitor/assets@3.0.5 generate --ios --android --iconBackgroundColor '#3f3d9a' \
 *       --splashBackgroundColor '#faf6ef'    # re-cut the native app's sizes
 *     node scripts/generate-icons.mjs --appearances   # AFTER the line above:
 *       # re-adds the iOS dark + tinted icons and Android's themed (monochrome)
 *       # layer, which @capacitor/assets does not know about and overwrites.
 *
 * WHY THIS EXISTS
 * The icons were a placeholder blue "O" until the real logo landed (#873), and
 * the replacements were rasterized by hand. Every decision below — the plate
 * colour, how much of the square the glyph fills, the maskable inset, and which
 * glyph the favicon uses — then lived only in a pull-request description. This
 * file is that knowledge, in a form that can be re-run.
 *
 * IT READS THE BACKEND COPY ON PURPOSE
 * `backend/library/data/brand/` is the canonical artwork (the api's Docker image
 * has rootDir `backend/`, so covers.py cannot reach into frontend/). The
 * frontend mirrors two of those files for Vite's `?raw` imports, but a
 * dev-time script has the whole monorepo and should read the original rather
 * than add a third copy — `ochorus-o.svg` is not mirrored at all.
 */
/*
 * THE BOLD CUT (2026-12-07). Every icon here is SMALL on screen even when the
 * file is big — a 1024px app icon is shown ~60pt wide — so the mark is drawn
 * with the bold cut ($lib/brand/boldCut.js): the same traced drawing with an
 * outline in its own colour, weighted for the size it is SEEN at (`seenAt`),
 * not the file's pixel size. The tab icon is the bold mark too now; the old
 * capital O (ochorus-o.svg) smudged less than the hairline mark, but the bold
 * mark holds up at 16px and matches the home-screen icon.
 *
 * The plate is the site's indigo (#3f3d9a, app.css --accent on paper); it was
 * a brighter #3b5bdb the site itself never used.
 */
import { Resvg } from '@resvg/resvg-js';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve, join } from 'node:path';
import { boldStroke } from '../src/lib/brand/boldCut.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const BRAND = resolve(HERE, '../../backend/library/data/brand');
const OUT_DIR = resolve(HERE, '../static/icons');
const AVATAR_DIR = resolve(HERE, '../static/brand');
const NATIVE_DIR = resolve(HERE, '../resources');
const IOS_ICONSET = resolve(HERE, '../ios/App/App/Assets.xcassets/AppIcon.appiconset');
const ANDROID_RES = resolve(HERE, '../android/app/src/main/res');

/** The plate the glyph sits on: the house indigo (app.css --accent, paper). */
const PLATE = '#3f3d9a';
/** The reader's cream paper — the native splash screen's ground. */
const PAPER = '#faf6ef';
/** The night theme's accent — the iOS dark icon's ink. */
const NIGHT_INK = '#9c9af2';

const MARK = 'ochorus-mark.svg';
/** A phone shows its app icons ~60pt wide; the mark fills ~3/4 of that. */
const HOME_SCREEN = 48;

const ICONS = [
	// The book-and-quill mark, bold cut, filling about three quarters of the tile.
	{ out: 'icon-192.png', size: 192, glyph: MARK, fill: 0.74, seenAt: HOME_SCREEN },
	{ out: 'icon-512.png', size: 512, glyph: MARK, fill: 0.74, seenAt: HOME_SCREEN },
	// Maskable: Android crops to a circle ~80% of the square and may round the
	// corners hard, so the glyph is pulled inside the safe zone.
	{ out: 'icon-maskable-512.png', size: 512, glyph: MARK, fill: 0.56, seenAt: HOME_SCREEN },
	// The tab icon: the bold mark nearly edge to edge, as the tab draws it 16-32px.
	{ out: 'favicon-32.png', size: 32, glyph: MARK, fill: 0.8, seenAt: 26 },
	{ out: 'favicon-16.png', size: 16, glyph: MARK, fill: 0.84, seenAt: 14 },

	// The native app (iOS + Android): the file names are @capacitor/assets'
	// inputs. The App Store rejects an icon with an alpha channel, so the
	// square icon is the opaque plate, as on the web.
	{ out: 'icon-only.png', dir: NATIVE_DIR, size: 1024, glyph: MARK, fill: 0.74, seenAt: HOME_SCREEN },
	// Android's adaptive icon is two layers the launcher masks to its own
	// shape and may scale by ~10%: the plate alone, and the glyph on nothing,
	// held inside the 66% safe zone like the maskable one.
	{ out: 'icon-background.png', dir: NATIVE_DIR, size: 1024, glyph: null },
	{ out: 'icon-foreground.png', dir: NATIVE_DIR, size: 1024, glyph: MARK, fill: 0.56, seenAt: HOME_SCREEN, plate: null },
	// Launch screen: the WHOLE logo (name included) in indigo on the reader's
	// paper. The square is cropped to the phone's shape, so a portrait phone
	// sees only the middle ~46% of its width: 0.25 makes the lockup about half
	// the screen wide.
	{ out: 'splash.png', dir: NATIVE_DIR, size: 2732, glyph: 'ochorus-lockup.svg', fill: 0.25, plate: PAPER, ink: PLATE },

	// A profile picture for every social account (YouTube, Facebook, WhatsApp,
	// Instagram crop it to a circle): the bold mark on indigo, inside the circle,
	// nudged left because the quill pulls the drawing's weight right.
	{ out: 'ochorus-avatar.png', dir: AVATAR_DIR, size: 1024, glyph: MARK, fill: 0.6, seenAt: 64, nudge: -0.02 },

	// Email: the frame every email is sent in (backend
	// emails/templates/emails/base.html) links these by URL, so they must stay
	// at these paths: the whole logo for the masthead, shown
	// 186 × 112 at 2x, and the small mark that signs off above the unsubscribe
	// line, shown at 26px. Both are gold on NOTHING: a mail app's dark mode
	// darkens the card but leaves images alone, so a white plate showed as a
	// white box, and dark ink would vanish on the dark card. Gold reads on both
	// (as the recap's lamps do). Redrawn? Bump BRAND_VERSION in backend
	// emails/rendering.py, or Gmail keeps showing its cached copy.
	{ out: 'email-lockup.png', dir: AVATAR_DIR, size: 372, height: 225, glyph: 'ochorus-lockup.svg', fill: 1, plate: null, ink: '#b07d22' },
	{ out: 'email-mark.png', dir: AVATAR_DIR, size: 52, glyph: MARK, fill: 0.9, seenAt: 26, plate: null, ink: '#b07d22' }
];

/** Run after @capacitor/assets (it overwrites these): see the header. */
const APPEARANCES = [
	// iOS 18 dark: the glyph on nothing (the system lays it on its own dark
	// ground), in the night theme's indigo.
	{ out: 'AppIcon-512@2x-dark.png', dir: IOS_ICONSET, size: 1024, glyph: MARK, fill: 0.74, seenAt: HOME_SCREEN, plate: null, ink: NIGHT_INK },
	// iOS 18 tinted: a greyscale glyph the system tints with the user's colour.
	{ out: 'AppIcon-512@2x-tinted.png', dir: IOS_ICONSET, size: 1024, glyph: MARK, fill: 0.74, seenAt: HOME_SCREEN, plate: '#000000', ink: '#ffffff' }
];

/** The glyph's paths, and its viewBox size. */
function readGlyph(name) {
	const src = readFileSync(join(BRAND, name), 'utf-8');
	const box = /viewBox="0 0 ([\d.]+) ([\d.]+)"/.exec(src);
	if (!box) throw new Error(`${name}: expected a viewBox normalised to "0 0 w h"`);
	const inner = /<svg[^>]*>([\s\S]*)<\/svg>/.exec(src);
	if (!inner) throw new Error(`${name}: no <svg> body`);
	// The artwork carries `fill="currentColor"` on its ROOT <svg>, which this
	// throws away — so the extracted paths inherit nothing and rasterize BLACK
	// on the blue plate. The caller paints the wrapping <g> instead.
	// (`currentColor` is replaced too, for any file that sets it further down.)
	return { body: inner[1].replaceAll('currentColor', '#ffffff'), w: +box[1], h: +box[2] };
}

/**
 * `plate: null` leaves the square transparent; `glyph: null` draws the plate
 * alone; `seenAt` (px the mark is SEEN at) draws the bold cut.
 */
function render({ out, dir = OUT_DIR, size, height = size, glyph, fill, seenAt, nudge = 0, plate = PLATE, ink = '#ffffff' }) {
	let mark = '';
	if (glyph) {
		const { body, w, h } = readGlyph(glyph);
		// Fit the glyph inside `fill` of the box, then centre it.
		const k = Math.min((size * fill) / w, (height * fill) / h);
		const x = (size - w * k) / 2 + nudge * size;
		const y = (height - h * k) / 2;
		const stroke = seenAt ? ` stroke="${ink}" stroke-width="${boldStroke(seenAt)}" stroke-linejoin="round"` : '';
		mark = `<g fill="${ink}"${stroke} transform="translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${k.toFixed(5)})">${body.replaceAll('#ffffff', ink)}</g>`;
	}
	const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${height}" viewBox="0 0 ${size} ${height}">
  ${plate ? `<rect width="${size}" height="${height}" fill="${plate}"/>` : ''}
  ${mark}
</svg>`;
	const png = new Resvg(svg, { fitTo: { mode: 'width', value: size } }).render().asPng();
	mkdirSync(dir, { recursive: true });
	writeFileSync(join(dir, out), png);
	return png;
}

/** A .ico holding PNG images (every browser since IE Vista reads these). */
function ico(images) {
	const head = Buffer.alloc(6 + 16 * images.length);
	head.writeUInt16LE(0, 0);
	head.writeUInt16LE(1, 2);
	head.writeUInt16LE(images.length, 4);
	let offset = head.length;
	images.forEach(({ size, png }, i) => {
		const e = 6 + 16 * i;
		head.writeUInt8(size % 256, e);
		head.writeUInt8(size % 256, e + 1);
		head.writeUInt16LE(1, e + 4); // colour planes
		head.writeUInt16LE(32, e + 6); // bits per pixel
		head.writeUInt32LE(png.length, e + 8);
		head.writeUInt32LE(offset, e + 12);
		offset += png.length;
	});
	return Buffer.concat([head, ...images.map((i) => i.png)]);
}

/** iOS: list the dark + tinted icons beside the plain one. */
function writeIosContents() {
	const base = { idiom: 'universal', platform: 'ios', size: '1024x1024' };
	const contents = {
		images: [
			{ ...base, filename: 'AppIcon-512@2x.png' },
			{ ...base, filename: 'AppIcon-512@2x-dark.png', appearances: [{ appearance: 'luminosity', value: 'dark' }] },
			{ ...base, filename: 'AppIcon-512@2x-tinted.png', appearances: [{ appearance: 'luminosity', value: 'tinted' }] }
		],
		info: { author: 'xcode', version: 1 }
	};
	writeFileSync(join(IOS_ICONSET, 'Contents.json'), JSON.stringify(contents, null, 2) + '\n');
}

/**
 * Android 13+ themed icons: a <monochrome> layer the launcher recolours. The
 * adaptive foreground is already the glyph alone, so it IS that layer.
 */
function writeAndroidMonochrome() {
	for (const name of ['ic_launcher.xml', 'ic_launcher_round.xml']) {
		const file = join(ANDROID_RES, 'mipmap-anydpi-v26', name);
		let xml = readFileSync(file, 'utf-8');
		if (xml.includes('<monochrome')) continue;
		xml = xml.replace(
			'</adaptive-icon>',
			'    <monochrome>\n        <inset android:drawable="@mipmap/ic_launcher_foreground" android:inset="16.7%" />\n    </monochrome>\n</adaptive-icon>'
		);
		writeFileSync(file, xml);
	}
}

if (process.argv.includes('--appearances')) {
	for (const icon of APPEARANCES) console.log(`  ✓ ${icon.out.padEnd(28)} ${render(icon).length} bytes`);
	writeIosContents();
	writeAndroidMonochrome();
	console.log('Wrote the iOS dark + tinted icons and the Android themed-icon layer');
} else {
	const favicons = [];
	for (const icon of ICONS) {
		const png = render(icon);
		if (icon.out.startsWith('favicon-')) favicons.push({ size: icon.size, png });
		console.log(`  ✓ ${icon.out.padEnd(24)} ${String(icon.size).padStart(4)}px  ${png.length} bytes`);
	}
	favicons.sort((a, b) => a.size - b.size);
	writeFileSync(resolve(HERE, '../static/favicon.ico'), ico(favicons));
	console.log(`Wrote ${ICONS.length} icons and favicon.ico`);
}
