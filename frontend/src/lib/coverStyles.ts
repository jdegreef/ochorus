/**
 * WHICH house style a book's cover is set in — and nothing about how it looks.
 *
 * WHY THIS EXISTS
 * Until now a cover varied in exactly one way: its colour. The frame, the
 * byline, the wrap, the face and the size were identical on every book, so a
 * grid of them read as coloured slabs — `covers.py` says as much in its own
 * comments, and the topic emblem was added to give the composition a second
 * variable. This is the third, and the loudest: the TYPE.
 *
 * A cover is drawn in the browser now (see `BookCover.svelte`), which is what
 * makes this possible at all. The generated plate used to be an SVG served
 * through `<img>`, and such a document cannot reach the page's webfonts — so it
 * could only name faces the device already had, which in practice meant Georgia
 * on every cover in the library. Type in HTML can be set in anything we ship.
 *
 * THE DRAWING IS NOT HERE. This module returns a recipe's NAME; the recipe
 * itself — face, weight, size, tracking, case, ornament — is the matching
 * `.style-*` block in `components/cover-type.css`, in the only language that
 * renders it. Two renderers draw a cover (the component, and the share-card
 * script that photographs one), so the numbers live in the one file both of
 * them read rather than being carried through here into an inline `style`
 * attribute. This module decides; that file draws.
 *
 * KEYED BY AUTHOR, DEFAULTED BY ERA
 * Every author is entitled to a style; almost none needs a bespoke one. So the
 * table below lists an author only where they differ from what their century
 * would suggest, and `eraOf` supplies the rest. A new author therefore arrives
 * already dressed — an Ochorus contributor with no birth year included —
 * rather than falling back to a house default that would make them look
 * unfinished.
 *
 * DELIBERATELY IMPORT-FREE AT RUNTIME, like `emblems.ts` and for the same
 * reason: `scripts/generate-cover-og.mjs` loads this module straight from Node
 * under its type stripping, to set a book's share card in the style its cover
 * is set in. Bare Node resolves neither the `$lib` alias nor an extensionless
 * `./eras`, while naming the extension instead fails `svelte-check`. So the era
 * arrives as an argument — `eraOf` is called by the caller, one line either
 * side — rather than being reached for in here. `nodeLoadable.test.ts` fails if
 * a runtime import creeps back in.
 */
import type { EraId } from './eras';

/**
 * The recipes. Each is a century's printing seen from a distance, not a
 * reproduction: the point is that Augustine and Spurgeon should not look like
 * the same publisher had them, and that a reader who has met one Andrew Murray
 * cover recognises the next.
 *
 * Each id is a class — `.style-<id>` in `components/cover-type.css`, which is
 * where each of these is actually described. `coverStyles.test.ts` fails if one
 * of these has no block, or a block has no id here.
 */
export const COVER_STYLE_IDS = [
	'inscriptional', // Roman capitals, for the world Augustine wrote in
	'devotional', // a humanist old-style — the manual for the closet
	'press', // the Fell types the Puritans were printed in
	'enlightenment', // Baskerville, the Wesleys' century
	'revival', // a Victorian display face
	'house', // Fraunces, what the rest of the site is set in
	'lettered', // hand-lettered small caps, for a living author whose own covers use them
	'originals', // Ochorus' own imprint, in the house face
	'young' // the site's sans, for books written or retold for children
] as const;

export type CoverStyleId = (typeof COVER_STYLE_IDS)[number];

/**
 * What a century wears when its author has no entry of their own.
 *
 * The buckets are `eras.ts`', unchanged and not re-cut here: era is the one
 * grouping a writer already belongs to on this site (it colours their card in
 * every list they appear in), and inventing a second, nearly-identical set of
 * date boundaries for covers is how two answers to "when is a Puritan" get
 * shipped.
 */
export const ERA_STYLE: Record<EraId, CoverStyleId> = {
	early: 'inscriptional',
	// Split from `early` in 2026-10-06 for the shelf only; the covers kept the
	// face they already wore, so no medieval book was redrawn by the split.
	medieval: 'inscriptional',
	puritans: 'press',
	awakenings: 'enlightenment',
	missionary: 'revival',
	modern: 'house'
};

/**
 * The authors whose books are not set in what their birth year suggests.
 *
 * Only the exceptions: an author who agrees with their era is absent, so this
 * table stays a list of JUDGEMENTS rather than a second copy of `ERA_STYLE`
 * that has to be kept in step with it. Each line says why.
 *
 * Two kinds of exception recur. A writer whose WORK belongs to the century
 * after their birth (`eraOf` reads a birth year, and a man born in 1686 who
 * publishes in 1729 is a Georgian author by every measure but that one); and a
 * writer whose REGISTER is not their century's — the missionary era is half the
 * library, and setting all fifteen of its authors in one Victorian display face
 * would reproduce, one era down, exactly the sameness this file exists to end.
 */
export const AUTHOR_STYLE: Record<string, CoverStyleId> = {
	// Born 1380, but a monk copying manuscripts for novices — the devotional
	// hand, not the Roman monument his era default would give him.
	'thomas-a-kempis': 'devotional',
	// French interior mysticism; nothing to do with the English press.
	'jeanne-guyon': 'devotional',
	// Born 1686, but `A Serious Call` is 1729 — a Georgian book.
	'william-law': 'enlightenment',
	// Born 1792, so `eraOf` files him with the Awakenings; `Lectures on Revivals
	// of Religion` is 1835, and he is the revival century's own subject.
	'charles-finney': 'revival',
	// The devotional writers of the missionary century. Murray, Meyer, Smith and
	// Carmichael wrote manuals for the closet, not addresses for the hall, and
	// they hold more of this library than anyone — Murray alone has seven
	// editions — so this is where one face for the whole era would be felt most.
	// Bounds joins them: born 1835 his era default is `revival`, a display face
	// for the hall, but his whole shelf is prayer manuals for the closet.
	'andrew-murray': 'devotional',
	'frederick-brotherton-meyer': 'devotional',
	'hannah-whitall-smith': 'devotional',
	'amy-carmichael': 'devotional',
	'e-m-bounds': 'devotional',
	// Ochorus' own books. Their author has no birth year, so they fell to the
	// house voice with every other living writer — and a publisher's imprint
	// that looks like everyone else's books is not an imprint.
	'ochorus-originals': 'originals',
	// The founder's own house books (After His Heart, Coram Deo) are Originals
	// too, and wore the generic house voice; one imprint for every Original
	// (cover ideas #53). His Lamplighters novels keep `young` (`BOOK_STYLE`).
	'james-degreef-and-ochorus': 'originals',
	// The Open Word Bible: its books are set in the devotional hand, the
	// Garamond of the printed Bibles, in dark ink on their leaf.
	'open-word-bible': 'devotional',
	// His English editions wear the covers his ministry designed, all set in
	// hand-lettered small caps; without this his translations were the only
	// editions of those books in a different voice.
	'gareth-evans': 'lettered'
};

/**
 * The SCRIPTS a cover's metrics are corrected for — and nothing about the faces.
 *
 * WHICH FACE a script gets is not decided here and cannot be: font fallback is
 * per GLYPH, so `--cover-face-press` simply lists IM Fell, then Amiri, then
 * Tiro Devanagari, and the browser takes each character from the first family
 * that has it. Nothing has to know what language a title is in to pick a face.
 *
 * Nor does a script get six distinct faces. Arabic gets one with two weights
 * and Devanagari two; the six Latin recipes are six CENTURIES of Latin
 * printing, and there was no Fell type for Devanagari to revive. What carries
 * across is the loud-and-quiet of a title page, and that is what these blocks
 * preserve.
 *
 * What DOES need knowing is the METRICS. Every number in a `.style-*` recipe
 * was evened out by eye against a Latin face — `cover-type.css` says as much —
 * and three of those numbers are not merely untuned but WRONG in another
 * script:
 *
 * * `letter-spacing` breaks Arabic. It is cursive: its letters join, and
 *   tracking prises the joins apart into disconnected shapes. `inscriptional`
 *   asks for 0.06em, so Augustine in Arabic was the worst of the six.
 * * `font-style: italic` does not exist in Arabic or Devanagari. The browser
 *   obliges by SLANTING the upright — a synthesis nobody drew.
 * * A weight a face has not got is synthesised into the smeared-stem bold this
 *   module already refuses to ask a Latin face for. Amiri and Tiro ship fewer
 *   weights than the faces they stand beside.
 *
 * Latin is deliberately absent: it is what the recipes are already written in,
 * so a Latin cover needs no correction and carries no class.
 */
export const COVER_SCRIPTS = [
	'arabic',
	'devanagari',
	// Punjabi's script: a headstroke and hanging signs, so Devanagari's
	// corrections (`fonts-pa.css` has its faces).
	'gurmukhi',
	'cyrillic',
	// The three caseless scripts with no italic and no tracking tradition. They
	// were left out on the grounds that they "need no correction", and the live
	// twins said otherwise: every Japanese, Korean and Amharic subtitle was set in
	// a SLANT the browser synthesised (none of the three has an italic), and
	// Hangul and kana wrapped at any character — 식탁에서 누 / 리는 잔치. The ids are
	// the fontsource subset names, as for the three above.
	'japanese',
	'korean',
	'ethiopic',
	// Simplified Chinese takes the same three corrections as Japanese: no
	// italic, no tracking, and a title that wraps between phrases, not mid-word,
	// as Japanese does. Its face is Noto Serif SC (`fonts-zh.css`).
	'chinese'
] as const;

/**
 * The scripts that letter-spacing DAMAGES rather than merely mistunes.
 *
 * Data rather than prose, so that a cursive script added to `COVER_SCRIPTS`
 * fails the tracking gate naming what to do, instead of inheriting a Latin
 * arrangement in silence.
 *
 * Cyrillic is absent and belongs absent: it is not cursive, and tracked
 * capitals are as right for it as for Latin.
 *
 * OTHER LISTS NAME THE SAME SCRIPTS AND ARE NOT THIS ONE. They are
 * deliberately not consolidated, because they are four different properties
 * that merely coincide today: a face that must not LEAD a stack (`coverStyles
 * .test.ts`, where a Cyrillic face may lead and an Arabic one may not); a
 * script with NO ITALIC (Cyrillic has one, so the fake-slant correction skips
 * it); a script `--font-sans` does not cover YET (`fontStacks.test.ts`, which
 * changes the day that token gains them); and this one, a script that tracking
 * damages. Folding them together would make a change to any one of them
 * silently move the other three.
 */
export const CURSIVE_SCRIPTS: readonly CoverScript[] = ['arabic', 'devanagari', 'gurmukhi'];

export type CoverScript = (typeof COVER_SCRIPTS)[number];

/**
 * ISO 15924 script subtag → the recipe corrections that script needs.
 *
 * KEYED ON THE SCRIPT, NOT THE LANGUAGE, and that is the whole point. A table
 * of language codes would have to name `ar`, then `fa`, then `ur`, then `ps` —
 * and an admin can add a language to the registry WITHOUT A DEPLOY ("Add a
 * language" in the admin; see `library/language_seed.py` on who owns which).
 * So the day someone adds Urdu, a language table would still be right about
 * every language it listed and silently wrong about the new one: the FACE would
 * work, because font fallback is per glyph and does not care what language a
 * title is in, while every correction stopped — Urdu's cursive joins prised
 * apart by `inscriptional`'s tracking, its subtitle slanted by a synthesis
 * nobody drew. Those are the three defects this module calls wrong rather than
 * untuned, reappearing at full strength on the next language nobody thought
 * about.
 *
 * A script table cannot go stale that way. It grows only when a script needs
 * CSS that does not exist yet, which is a change to `cover-type.css` anyway.
 *
 * Absent scripts are Latin's case, deliberately: Latn is what the recipes are
 * already written in and needs no entry, and a script with no entry — Hebrew,
 * Thai, Georgian — is set exactly as it is today rather than corrected by numbers
 * measured against a font nobody chose for it. That is the same shape as
 * `coverStyleFor` dressing an author it has never heard of.
 */
const SCRIPT_SUBTAG: Record<string, CoverScript> = {
	Arab: 'arabic',
	Deva: 'devanagari',
	Guru: 'gurmukhi',
	Cyrl: 'cyrillic',
	Jpan: 'japanese',
	Kore: 'korean',
	Ethi: 'ethiopic',
	Hans: 'chinese'
};

/**
 * The script a cover in this language is corrected for; null when it needs none.
 *
 * `Intl.Locale.maximize()` is what turns a bare language code into a script —
 * `ar` and `ur` and `fa` all maximise to `Arab`, `hi` and `mr` to `Deva` — so
 * this module never has to hold a list of the world's languages. It is a
 * global, not an import, which is what keeps this file loadable from bare Node
 * (`nodeLoadable.test.ts`).
 *
 * Anything unparseable comes back null and is set as it is today. That includes
 * a code no browser has heard of, and — on a browser too old for `Intl.Locale`
 * — every code, which degrades to exactly the behaviour before this existed
 * rather than to a broken one.
 */
export function scriptOf(language: string): CoverScript | null {
	try {
		const script = new Intl.Locale(language).maximize().script;
		return (script && SCRIPT_SUBTAG[script]) || null;
	} catch {
		return null;
	}
}

/**
 * The style a book's cover is set in.
 *
 * Takes the era rather than deriving it (see the header on why this module
 * cannot import `eraOf`), so a caller writes
 * `coverStyleFor(eraOf(author.birth_year), author.slug, book.slug)`.
 *
 * The book slug is required rather than optional: were it optional, a
 * renderer that left it off would still compile, and would draw every young
 * reader's cover in their author's century.
 *
 * Total, and never null: an author the tables have never heard of — an admin
 * import, a contributor added this morning — comes back with their century's
 * recipe, and one with no birth year comes back in the house voice, because
 * `eraOf(null)` is `modern`.
 */
export function coverStyleFor(era: EraId, authorSlug: string, bookSlug: string): CoverStyleId {
	return BOOK_STYLE[bookSlug] ?? AUTHOR_STYLE[authorSlug] ?? ERA_STYLE[era];
}

/**
 * Books whose title is set in small capitals, over whatever recipe they wear.
 *
 * A modifier, not a recipe: the book keeps its style's face, size, ornament and
 * subtitle, and only the title's lower case is drawn as small capitals
 * (`.caps-small` in `cover-type.css`). A script with no case — Arabic,
 * Devanagari, Ethiopic — has no small capitals to draw, so its editions are
 * unchanged. Both renderers read this, like the tables above.
 */
export const TITLE_SMALL_CAPS: ReadonlySet<string> = new Set([
	// Empty since 2026-12-06: the five Gareth Evans books, the only members, went
	// back to his hand lettering at full strength (picked by the founder).
]);

/** Is this book's title set in small capitals? */
export function smallCapsFor(bookSlug: string): boolean {
	return TITLE_SMALL_CAPS.has(bookSlug);
}

/**
 * The authors whose covers carry the publisher's address where the Ochorus mark
 * goes, by author slug.
 *
 * The Open Word Bible is its own work with its own home: its books in this
 * library are its text in our reader, and the cover says where the translation
 * lives, not who is showing it. Set as a line of type (`.sitemark` in
 * `cover-type.css`), in the place and the ink of the mark it replaces. Both
 * renderers read this.
 */
export const COVER_SITE_MARK: Readonly<Record<string, string>> = {
	'open-word-bible': 'OpenWordBible.org'
};

/**
 * The series whose positions are an ORDER, not volume numbers. The Bible's
 * books sit in `the-bible` at their place in the canon (Genesis 1, John 43) so
 * the series reads Genesis to Revelation; "Book 43 of 29" on John's page, or a
 * ring saying "43" over its title, would read as a volume count. The book
 * page's series line reads this (`series.seriesLabel`).
 */
export const UNNUMBERED_SERIES: ReadonlySet<string> = new Set(['the-bible']);

/**
 * The same fact for the covers, by author, because a cover is drawn from fields
 * that do not carry the series: every book by these authors is in a series
 * above (`coverStyles.test.ts` holds the fixture to it). Both renderers read it.
 */
export const UNNUMBERED_AUTHORS: ReadonlySet<string> = new Set(['open-word-bible']);

/** The numeral a cover sets over its title: `volumeNumeral`, except for the
 *  authors above. */
export function coverVolume(
	position: number | null | undefined,
	language: string,
	authorSlug: string
): string | null {
	return UNNUMBERED_AUTHORS.has(authorSlug) ? null : volumeNumeral(position, language);
}

/** The address a cover sets in place of the Ochorus mark, or null for the mark. */
export function siteMarkFor(authorSlug: string): string | null {
	return COVER_SITE_MARK[authorSlug] ?? null;
}

/**
 * The books whose AUDIENCE decides their cover, not their author or century.
 *
 * Every other table here asks when a book was written. A book retold for a
 * child answers a different question: Bunyan in words of one syllable is not a
 * Puritan title page, and dressing it in the Fell types — which his era gives
 * it — is how a children's shelf came to look like a row of scholarly editions.
 *
 * Keyed by BOOK because audience is a property of the work, not the writer: the
 * same author can be on both shelves, and `ochorus-originals` is. Consulted
 * before the author table for the same reason — it is the narrower claim.
 *
 * The For Young Readers shelf, as `topic_seed.py` lists it. Not derived from
 * `BookSummary.topics` at runtime, and that is not an oversight: the API drops
 * a shelf that has no title in the edition's language, so an Arabic or French
 * Brave for God would carry no chip and lose its style. The og script cannot
 * read the topic seed either, so both renderers read this.
 * `coverStyles.test.ts` fails when the shelf and this table disagree.
 */
export const BOOK_STYLE: Record<string, CoverStyleId> = {
	'pilgrims-progress-words-of-one-syllable': 'young',
	'divine-songs-for-children': 'young',
	'brave-for-god': 'young',
	'brave-for-god-2': 'young',
	'brave-for-god-3': 'young',
	'brave-for-god-4': 'young',
	'tell-me-the-story-1': 'young',
	'tell-me-the-story-2': 'young',
	'tell-me-the-story-3': 'young',
	'tell-me-the-story-4': 'young',
	'tell-me-the-story-5': 'young',
	'tell-me-the-story-6': 'young',
	'tell-me-the-story-7': 'young',
	'tell-me-the-story-8': 'young',
	'tell-me-the-story-9': 'young',
	'fire-against-the-dark': 'young',
	'the-black-stair': 'young',
	'the-glowstone-bargain': 'young',
	'the-hill-of-cinders': 'young',
	'the-midsummer-flame': 'young',
	'morning-comes': 'young',
	'hurlbuts-life-of-christ': 'young',
	'rooted-1': 'young',
	'rooted-2': 'young',
	'rooted-3': 'young',
	'rooted-4': 'young',
	'rooted-5': 'young',
	'rooted-6': 'young',
	'daughters-of-the-king-1': 'young',
	'daughters-of-the-king-2': 'young',
	'sons-of-the-king-1': 'young',
	'sons-of-the-king-2': 'young',
	'daughters-of-the-king-3': 'young',
	'sons-of-the-king-3': 'young',
	'the-princess-and-the-goblin': 'young',
	'at-the-back-of-the-north-wind': 'young',
	'the-practice-of-the-presence-of-god-children': 'young',
	'talks-to-the-farmer-children': 'young',
	'samuel-ajayi-crowther-a-life-children': 'young',
	'mary-slessor-a-life-children': 'young',
	'pandita-ramabai-a-life-children': 'young',
	'hide-it-post-it-say-it-children': 'young',
	'john-hyde-a-life-children': 'young',
	'corrie-ten-boom-a-life-children': 'young',
	'c-s-lewis-a-life-children': 'young',
	'elisabeth-elliot-a-life-children': 'young',
	'amy-carmichael-a-life-children': 'young',
	'david-livingstone-a-life-children': 'young',
	'c-t-studd-a-life-children': 'young',
	// The four children's editions whose English wore a designed raster: their
	// translations were set in their author's century (Hudson Taylor's in
	// enlightenment Baskerville) like the full text, so nothing on a shelf said
	// "for children". Now that the English wears its painted ground too, all of
	// them take the children's recipe.
	'a-retrospect-children': 'young',
	'amanda-smith-autobiography-children': 'young',
	'pilgrims-progress-children': 'young',
	'the-life-of-trust-children': 'young',
	// A series, not an audience: the Key Teachings are Ochorus' own companions,
	// so every volume wears the imprint's face rather than its writer's century
	// (see coverLayouts.BOOK_LAYOUT for the other half of the series look).
	'key-teachings-of-a-b-simpson': 'originals',
	'key-teachings-of-jonathan-edwards': 'originals',
	'key-teachings-of-richard-baxter': 'originals',
	'key-teachings-of-watchman-nee': 'originals',
	'key-teachings-of-charles-h-spurgeon': 'originals',
	'key-teachings-of-andrew-murray': 'originals',
	'key-teachings-of-hannah-whitall-smith': 'originals',
	'key-teachings-of-catherine-booth': 'originals',
	'key-teachings-of-augustine-of-hippo': 'originals',
	'key-teachings-of-amanda-berry-smith': 'originals',
	'key-teachings-of-hudson-taylor': 'originals',
	'key-teachings-of-athanasius-of-alexandria': 'originals',
	'key-teachings-of-julia-foote': 'originals',
	'key-teachings-of-jeanne-guyon': 'originals',
	'key-teachings-of-r-a-torrey': 'originals',
	'key-teachings-of-dwight-l-moody': 'originals',
	'key-teachings-of-john-bunyan': 'originals',
	'key-teachings-of-john-wesley': 'originals',
	'key-teachings-of-charles-finney': 'originals',
	'key-teachings-of-john-owen': 'originals',
	'key-teachings-of-e-m-bounds': 'originals',
	'key-teachings-of-frederick-brotherton-meyer': 'originals',
	'key-teachings-of-george-whitefield': 'originals',
	'key-teachings-of-ignatius-of-antioch': 'originals',
	'key-teachings-of-john-calvin': 'originals',
	'key-teachings-of-martin-luther': 'originals',
	'key-teachings-of-a-w-tozer': 'originals',
	'key-teachings-of-martyn-lloyd-jones': 'originals',
	'key-teachings-of-corrie-ten-boom': 'originals',
	'key-teachings-of-derek-prince': 'originals',
	'key-teachings-of-dietrich-bonhoeffer': 'originals',
	'key-teachings-of-gareth-evans': 'originals',
	'key-teachings-of-c-s-lewis': 'originals',
	'key-teachings-of-george-macdonald': 'originals',
	'key-teachings-of-g-k-chesterton': 'originals',
	'key-teachings-of-elisabeth-elliot': 'originals',
	// Portraits of Courage is a series too: volume 1 (Nee, born 1903) wore the
	// house face by era, so the later volumes are held to it rather than dressed
	// in the `revival` display face their subjects' 19th-century births would give.
	// Nee's own volume is pinned as well, now that the series is by the imprint
	// (whose `originals` face it would otherwise take).
	'watchman-nee-a-life': 'house',
	'john-hyde-a-life': 'house',
	'corrie-ten-boom-a-life': 'house',
	'mary-slessor-a-life': 'house',
	'amy-carmichael-a-life': 'house',
	'david-livingstone-a-life': 'house',
	'c-t-studd-a-life': 'house',
	'samuel-ajayi-crowther-a-life': 'house',
	'pandita-ramabai-a-life': 'house',
	'c-s-lewis-a-life': 'house',
	'elisabeth-elliot-a-life': 'house',
	// The retold classics for teens sit beside the Portraits teen editions on the
	// shelf and wear the same object ground, so they take the imprint's face
	// rather than their adult author's century.
	'grace-abounding-teens': 'originals',
	'confessions-teens': 'originals',
	'all-of-grace-teens': 'originals',
	'absolute-surrender-teens': 'originals',
	'foxes-book-of-martyrs-teens': 'originals',
	'how-to-succeed-in-the-christian-life-teens': 'originals',
	'life-and-diary-of-david-brainerd-teens': 'originals',
	'life-of-antony-teens': 'originals',
	'mortification-of-sin-teens': 'originals',
	'orthodoxy-teens': 'originals',
	'pensees-teens': 'originals',
	'the-bruised-reed-teens': 'originals',
	'the-imitation-of-christ-teens': 'originals',
	'the-practice-of-the-presence-of-god-teens': 'originals',
	'the-pursuit-of-god-teens': 'originals',
	'the-secret-of-guidance-teens': 'originals',
	'the-way-to-god-teens': 'originals'
};

/**
 * A book's volume numeral in its edition's own digits, or null outside a series.
 *
 * The title often says it already ("Book Two"), and at a size a reader can read
 * a title that is enough. It is not enough on a shelf: a cover is mostly seen at
 * 48-64px, where the title is unreadable and three volumes of one series look
 * like three unrelated books. A numeral in a ring is the one thing that survives
 * there, which is also why it sits outside the container gate.
 *
 * `position` is the book's `series_position` — a field of the Book row, so the
 * component reads it off the API and the share-card script off the fixture, and
 * neither keeps a table. Null for a book in no series, and for a volume of an
 * unordered one (Key Teachings), which has no reading order to number.
 *
 * `Intl.NumberFormat` rather than the ASCII digit, so each language gets its
 * locale's DEFAULT numbering system from CLDR — Persian ۲, Marathi २ — without a
 * table of ours, the same reasoning that keeps `scriptOf` free of one. Arabic
 * and Hindi default to Western digits in current data, and that is CLDR's call
 * to make, not this module's. A global, not an import, like `Intl.Locale`.
 */
export function volumeNumeral(
	position: number | null | undefined,
	language: string
): string | null {
	if (!position) return null;
	try {
		return new Intl.NumberFormat(language).format(position);
	} catch {
		return String(position);
	}
}

/**
 * Japanese editions whose title is set DOWN the cover (tategaki), the way a
 * Japanese book is lettered, rather than across it as a translated one. Opt-in
 * per work because it suits only a short title on a framed painting with a
 * quiet right-hand side; every one here was proofed at 128 and 300px. A layout
 * composes its own page, so `BookCover` draws this on a framed painting only.
 */
export const VERTICAL_TITLES: ReadonlySet<string> = new Set([
	'pilgrims-progress',
	'confessions',
	'pensees',
	'orthodoxy',
	'a-retrospect',
	'divine-healing'
]);

/** Is this edition's title set vertically? Japanese only: Hangul is set across. */
export function verticalTitleFor(bookSlug: string, script: string | null): boolean {
	return script === 'japanese' && VERTICAL_TITLES.has(bookSlug);
}

/**
 * Paintings whose scrim is a deep colour from the picture rather than black,
 * as the "r g b" of `--scrim-rgb` (`cover-type.css`). Gareth Evans' five
 * photographs: a grey wash over a warm photograph reads as mud (founder,
 * 2026-12-06), and since 2026-12-09 the colour is the rich one of his own
 * photograph — the blue of the sky, the red of the hand — which his
 * `PHOTO_FADE` below lays over the top of the picture. `covers.SCRIM_TINT` is
 * the same table for the backend; a fixture test holds the two equal. Both
 * renderers read this.
 */
export const SCRIM_TINT: Record<string, string> = {
	'feasting-at-the-table': '92 52 22',
	'he-holds-my-tomorrows': '16 70 118',
	'soar-like-the-eagle-3': '150 62 8',
	'stepping-stones-2': '22 74 88'
};

/** The colour of a painting's scrim, or null for the shared black. */
export function scrimTintFor(bookSlug: string): string | null {
	return SCRIM_TINT[bookSlug] ?? null;
}

/**
 * Covers mounted in a matte: a white border in place of the hairline frame,
 * like a photograph in a mount (`.cover-plate.matte`; cream until 2026-12-09).
 * Gareth Evans' photographs, picked with the tint above. Both renderers read this.
 */
export const COVER_MATTE: ReadonlySet<string> = new Set([
	'feasting-at-the-table',
	'he-holds-my-tomorrows',
	'soar-like-the-eagle-3',
	'stepping-stones-2',
	'the-key-in-my-hand'
]);

/** Is this book's painting mounted in a paper matte? */
export function matteFor(bookSlug: string): boolean {
	return COVER_MATTE.has(bookSlug);
}

/**
 * Photographs worn bright: in place of the scrim and the band that follows the
 * title, a fade in the scrim's colour (`SCRIM_TINT`) down from the top edge
 * and a lighter one up from the foot, with the rest of the picture left clear;
 * and a crisp offset shadow on the type in place of the wide halo
 * (`.cover-plate.photo-fade` in `cover-type.css`). The number is how deep the
 * fade is at the top edge — deeper over a pale picture.
 *
 * Gareth Evans' five photographs: style 30 of the 2026-12-09 mockups, picked by
 * the founder over a version tuned to pass the contrast gate, which covered
 * more of each photograph. KNOWINGLY EXEMPT from that gate
 * (`covers.PHOTO_FADE`, the same table): white type here is not guaranteed
 * AA on every pixel of every edition, and a longer translated title can run
 * down over the bright part of the picture. Both renderers read this.
 */
export const PHOTO_FADE: Record<string, number> = {
	'feasting-at-the-table': 0.55,
	'he-holds-my-tomorrows': 0.55,
	'soar-like-the-eagle-3': 0.8,
	'stepping-stones-2': 0.55
};

/** How deep a bright photograph's top fade is, or null for the scrim. */
export function photoFadeFor(bookSlug: string): number | null {
	return PHOTO_FADE[bookSlug] ?? null;
}
