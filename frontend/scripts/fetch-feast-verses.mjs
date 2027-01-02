#!/usr/bin/env node
/**
 * Regenerates src/lib/feast-verses/<locale>.json (and src/lib/shelf-verses/,
 * the shelves' epigraphs: SHELF_PASSAGES below): the verse the home hero
 * shows on each holy day (Christmas Eve, Christmas, the New Year, Epiphany,
 * Good Friday, Easter, Pentecost; #lib/holyDays), VERBATIM from each locale's
 * own Bible — the same Bibles, and the same small clean-ups, as the footer
 * blessings (scripts/fetch-benedictions.mjs, whose notes apply here too).
 * One file per locale, loaded only on a holy day, so no page carries them.
 *
 *   node scripts/fetch-feast-verses.mjs
 *   node scripts/fetch-feast-verses.mjs --only en
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT_DIR = join(HERE, '..', 'src', 'lib', 'feast-verses');
/** The shelves' epigraphs (#lib/shelfVerse): same Bibles, a file of their own,
 *  so a shelf page never loads the holy days' verses or the reverse. */
const SHELF_DIR = join(HERE, '..', 'src', 'lib', 'shelf-verses');
const owbFile = (code) =>
	join(HERE, '..', '..', 'backend', 'library', 'data', 'bible', `${code}-b.json.gz`);
const API = 'https://api.takeroot.bible/api/bible';

/** locale → Take Root code (mirrors language_seed.py). */
const BIBLES = {
	en: 'owb-en',
	es: 'rv1858',
	sw: 'owb-sw',
	lg: 'lug',
	pt: 'porbrbsl',
	ar: 'arb-vd',
	hi: 'irvhin',
	uk: 'ukr-kul',
	fr: 'fralsg',
	am: 'owb-am',
	vi: 'vietnamese',
	ko: 'korean',
	ja: 'owb-ja',
	ru: 'owb-ru',
	zh: 'owb-zh',
	id: 'owb-id',
	fa: 'owb-fa',
	tl: 'owb-tl',
	ha: 'owb-ha',
	pa: 'owb-pa',
	ur: 'owb-ur'
};

/** The verses, in KJV numbering (which OWB-ru keeps too). */
const PASSAGES = {
	birth: { usfm: 'LUK', chapter: 2, verses: [11] },
	glory: { usfm: 'LUK', chapter: 2, verses: [14] },
	mercies: { usfm: 'LAM', chapter: 3, verses: [22, 23] },
	arise: { usfm: 'ISA', chapter: 60, verses: [1] },
	finished: { usfm: 'JHN', chapter: 19, verses: [30] },
	risen: { usfm: 'MAT', chapter: 28, verses: [6] },
	tongues: { usfm: 'ACT', chapter: 2, verses: [6] },
	// The seven last words, said through the three hours on Good Friday.
	forgive: { usfm: 'LUK', chapter: 23, verses: [34] },
	paradise: { usfm: 'LUK', chapter: 23, verses: [43] },
	behold: { usfm: 'JHN', chapter: 19, verses: [26, 27] },
	forsaken: { usfm: 'MAT', chapter: 27, verses: [46] },
	thirst: { usfm: 'JHN', chapter: 19, verses: [28] },
	commend: { usfm: 'LUK', chapter: 23, verses: [46] }
};

/** The shelf epigraphs, keyed by what they head. */
const SHELF_PASSAGES = {
	// The Sermons shelf: "faith comes from hearing".
	hearing: { usfm: 'ROM', chapter: 10, verses: [17] }
};

const QUOTES = /^[\s“”‘’"«»]+|[\s“”‘’"«»]+$/g;
// OWB quotes with straight marks: Numbers 6:26 closes on ."' (the Lord's
// speech, then Moses'). Only the ends are trimmed, so a word-internal
// apostrophe (Swahili aung'aze) is kept.
const STRAIGHT = /^[\s“”‘’"'«»]+|[\s“”‘’"'«»]+$/g;

/** Locales written without spaces between words: a passage's verses join bare. */
const UNSPACED = new Set(['ja', 'zh']);

function clean(text, locale, bible, first = true) {
	let s = text.replace(bible.startsWith('owb-') ? STRAIGHT : QUOTES, '');
	if (locale === 'fr') s = s.replace(/’ /g, '’').replace(/ ’/g, '’');
	if (locale === 'vi') s = s.replace(/Ð/g, 'Đ');
	// Van Dyck closes a quoted verse with »., the stop after the mark.
	if (locale === 'ar') s = s.replace(/»(?=[.!؟]?$)/, '');
	// Japanese: OWB sets the Aaronic blessing inside the speech that frames
	// it (「…」), and Japanese writes no spaces (the bundle is built without
	// them; stripping here only guards a passage join).
	if (locale === 'ja') s = s.replace(/^[\s「『]+|[\s」』]+。?$/g, '');
	// Chinese is built without spaces too; its speech marks are the curly
	// ones the trim above already takes.
	if (UNSPACED.has(locale)) s = s.replace(/\s+/g, '');
	// Russian: a passage that opens mid-sentence in lower case starts the
	// blessing with a capital (its FIRST verse only — a later verse continues
	// the sentence); any editor's [brackets] print as text.
	if (locale === 'ru') {
		s = s.replace(/[[\]]/g, '');
		if (first) s = s.charAt(0).toUpperCase() + s.slice(1);
	}
	return s.replace(/\s{2,}/g, ' ');
}

/** The bundled Open Word Bible, as Take Root shapes a chapter. */
const OWB_BOOKS = {
	LUK: [42, 'Luke'],
	LAM: [25, 'Lamentations'],
	ISA: [23, 'Isaiah'],
	JHN: [43, 'John'],
	MAT: [40, 'Matthew'],
	ACT: [44, 'Acts'],
	ROM: [45, 'Romans']
};
/**
 * Book names for the OWB locales other than English, as each library already
 * cites them (counted across its fixtures), not OWB's own spellings. Amharic
 * moved to OWB on 2026-11-18, Swahili and Japanese on 2026-11-19, Russian on
 * 2026-11-28 (founder decisions: every work in those languages quotes OWB).
 * Swahili, Japanese and Russian keep the forms their earlier Bibles printed
 * here (Russian in the short forms its library cites: Иуды, 2 Коринфянам); Chinese
 * uses the full mainland names its translations cite (路加福音, 使徒行传);
 * Persian cites OWB-fa's own book names (لوقا, اعمال رسولان), and Tagalog
 * OWB-tl's (Lucas, Mga Gawa), Hausa OWB-ha's (Luka, Ayyukan Manzanni),
 * Punjabi OWB-pa's (ਲੂਕਾ, ਰਸੂਲਾਂ ਦੇ ਕਰਤੱਬ), and Urdu OWB-ur's (لوقا, اعمال).
 */
const OWB_BOOK_NAMES = {
	'owb-am': {
		LUK: 'ሉቃስ',
		LAM: 'ሰቆቃወ ኤርምያስ',
		ISA: 'ኢሳይያስ',
		JHN: 'ዮሐንስ',
		MAT: 'ማቴዎስ',
		ACT: 'የሐዋርያት ሥራ',
		ROM: 'ሮሜ'
	},
	'owb-sw': {
		LUK: 'Luka',
		LAM: 'Maombolezo',
		ISA: 'Isaya',
		JHN: 'Yohana',
		MAT: 'Mathayo',
		ACT: 'Matendo',
		ROM: 'Warumi'
	},
	'owb-ja': {
		LUK: 'ルカ',
		LAM: '哀歌',
		ISA: 'イザヤ',
		JHN: 'ヨハネ',
		MAT: 'マタイ',
		ACT: '使徒',
		ROM: 'ローマ'
	},
	'owb-ru': {
		LUK: 'Луки',
		LAM: 'Плач Иеремии',
		ISA: 'Исаия',
		JHN: 'Иоанна',
		MAT: 'Матфея',
		ACT: 'Деяния',
		ROM: 'Римлянам'
	},
	'owb-zh': {
		LUK: '路加福音',
		LAM: '耶利米哀歌',
		ISA: '以赛亚书',
		JHN: '约翰福音',
		MAT: '马太福音',
		ACT: '使徒行传',
		ROM: '罗马书'
	},
	'owb-id': {
		LUK: 'Lukas',
		LAM: 'Ratapan',
		ISA: 'Yesaya',
		JHN: 'Yohanes',
		MAT: 'Matius',
		ACT: 'Kisah Para Rasul',
		ROM: 'Roma'
	},
	'owb-fa': {
		LUK: 'لوقا',
		LAM: 'مراثی',
		ISA: 'اشعیا',
		JHN: 'یوحنا',
		MAT: 'متی',
		ACT: 'اعمال رسولان',
		ROM: 'رومیان'
	},
	'owb-tl': {
		LUK: 'Lucas',
		LAM: 'Mga Panaghoy',
		ISA: 'Isaias',
		JHN: 'Juan',
		MAT: 'Mateo',
		ACT: 'Mga Gawa',
		ROM: 'Mga Taga-Roma'
	},
	'owb-ha': {
		LUK: 'Luka',
		LAM: 'Makoki',
		ISA: 'Ishaya',
		JHN: 'Yohanna',
		MAT: 'Matiyu',
		ACT: 'Ayyukan Manzanni',
		ROM: 'Romawa'
	},
	'owb-pa': {
		LUK: 'ਲੂਕਾ',
		LAM: 'ਵਿਰਲਾਪ',
		ISA: 'ਯਸਾਯਾਹ',
		JHN: 'ਯੂਹੰਨਾ',
		MAT: 'ਮੱਤੀ',
		ACT: 'ਰਸੂਲਾਂ ਦੇ ਕਰਤੱਬ',
		ROM: 'ਰੋਮੀਆਂ'
	},
	'owb-ur': {
		LUK: 'لوقا',
		LAM: 'نوحہ',
		ISA: 'یسعیاہ',
		JHN: 'یوحنا',
		MAT: 'متی',
		ACT: 'اعمال',
		ROM: 'رومیوں'
	}
};
const owbCache = {};
function owbChapter(code, usfm, ch) {
	const owb = (owbCache[code] ??= JSON.parse(
		gunzipSync(readFileSync(owbFile(code))).toString('utf-8')
	).verses);
	const [number, english] = OWB_BOOKS[usfm];
	const name = OWB_BOOK_NAMES[code]?.[usfm] ?? english;
	const base = number * 1_000_000 + ch * 1000;
	// Every verse of the chapter, past any OWB lacks; a verse it prints joined
	// to the one before (Psalm 13:5-6) is that one's entry, as Take Root gives it.
	const verses = Object.keys(owb)
		.map(Number)
		.filter((id) => Math.floor(id / 1000) === base / 1000)
		.sort((a, b) => a - b)
		.map((id) => ({ number: id % 1000, text: owb[id] }));
	return { book_name: name, verses };
}

async function chapter(bible, usfm, ch) {
	if (bible.startsWith('owb-')) return owbChapter(bible, usfm, ch);
	const res = await fetch(`${API}/${bible}/${usfm}/${ch}/`, {
		signal: AbortSignal.timeout(20_000)
	});
	if (!res.ok) throw new Error(`${bible} ${usfm} ${ch}: HTTP ${res.status}`);
	return res.json();
}

function span(numbers) {
	return numbers.length === 1 ? `${numbers[0]}` : `${numbers[0]}–${numbers[numbers.length - 1]}`;
}

// `--only <locale>` refetches one locale and keeps every other as generated:
// Take Root is unreachable from some sessions, and the English text is local.
const only = process.argv.includes('--only')
	? process.argv[process.argv.indexOf('--only') + 1]
	: null;
async function build(passages, dir) {
	const out = {};
	for (const [locale, bible] of Object.entries(BIBLES)) {
		if (only && locale !== only) continue;
		out[locale] = { bible };
		for (const [key, p] of Object.entries(passages)) {
			const data = await chapter(bible, p.usfm, p.chapter);
			const all = data.verses.map((v) => ({ n: Number(v.number), text: String(v.text).trim() }));
			const picked = p.last ? all.slice(-p.last) : all.filter((v) => p.verses.includes(v.n));
			// Some editions merge verses (am-ulb prints Hebrews 13:20–21 as one
			// entry numbered 20): a requested verse may be absent only when the
			// verse before it was printed, i.e. it was folded into that one.
			const ok = p.last
				? picked.length === p.last
				: picked[0]?.n === p.verses[0] &&
					p.verses.every(
						(n, i) =>
							all.some((v) => v.n === n) || (i > 0 && all.some((v) => v.n === p.verses[i - 1]))
					);
			if (!ok || picked.some((v) => !v.text)) {
				throw new Error(
					`${locale} ${key}: verses missing (got ${picked.map((v) => v.n).join(', ')})`
				);
			}
			out[locale][key] = {
				book: String(data.book_name).trim(),
				// Jude is one chapter: cited by verse alone, as Bibles print it.
				passage: (() => {
					const nums = p.last ? picked.map((v) => v.n) : p.verses;
					return `${p.chapter}:${span(nums)}`;
				})(),
				text: picked
					.map((v, i) => clean(v.text, locale, bible, i === 0))
					.join(UNSPACED.has(locale) ? '' : ' ')
			};
		}
		mkdirSync(dir, { recursive: true });
		writeFileSync(
			join(dir, `${locale}.json`),
			JSON.stringify(out[locale], null, '\t') + '\n',
			'utf-8'
		);
		console.log(`✓ ${locale} (${bible})`);
	}
}

await build(PASSAGES, OUT_DIR);
await build(SHELF_PASSAGES, SHELF_DIR);
