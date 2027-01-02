/**
 * WHICH layout a painted cover is composed in, and in which colour — and
 * nothing about how either looks.
 *
 * WHY THIS EXISTS
 * Every painting used to be dressed the same way: full bleed, a measured black
 * scrim, white type inside a hairline frame. The scrim is what makes white
 * type legible over a picture nobody has chosen yet, and it is also why a shelf
 * of paintings reads as a shelf of dark rectangles. A layout changes what the
 * type sits ON: paper, a colour band, a panel — so the ink can be dark, the
 * painting can be shown at its own brightness, and neighbouring books stop
 * looking like one another.
 *
 * `framed` is that original composition and stays the default: a book whose
 * author is not in the table below looks exactly as it did. Only a PAINTING takes a layout. A
 * designed cover carries its words in its pixels, and a plate is a flat colour
 * with an emblem that the framed composition was drawn around.
 *
 * THE DRAWING IS NOT HERE, as with `coverStyles.ts`. Each layout is a
 * `.cover-layout-<id>` block and each hue a `.cover-hue-<id>` block in
 * `components/cover-type.css`, the one file both renderers read (the component,
 * and the share-card script). `coverLayouts.test.ts` fails when an id here has
 * no block there, and holds each hue's colours to contrast.
 *
 * DELIBERATELY IMPORT-FREE AT RUNTIME, for the reason `coverStyles.ts` gives:
 * `scripts/generate-cover-og.mjs` loads this under bare Node.
 */

/**
 * The compositions. Each id is a class, `.cover-layout-<id>`. The original — the
 * painting full bleed under a scrim — is not among them: it is the base
 * composition, which the manifest records as `framed`.
 */
export const COVER_LAYOUT_IDS = [
	'band', // a colour band, the title on paper, the painting below
	'box', // the painting at full brightness, the title on a paper panel
	'split', // the painting on the left, paper on the right
	'fade', // the title on paper, the painting rising out of the page below
	'diagonal', // a slanted paper panel over the painting
	'duotone', // the painting reprinted pale, in the book's colour
	'wash', // the painting full bleed, fading to paper behind the title
	'rail', // a paper rail up the left edge, the title running up it
	// The Originals series' own art directions (2026-12, picked by the founder
	// from mockups): each ground is drawn for its type, so the type sits at
	// fixed places on it, in the series' face. Keyed by book in BOOK_LAYOUT.
	'storybook', // Tell Me the Story: a cut-paper window in a cream page
	'riso', // Anchored: a two-ink risograph poster
	'linocut', // They Were Young: a block print, black and one colour
	'fantasy', // The Lamplighters of Gloamhaven: a painted novel cover
	'poster', // Brave for God: a 1930s travel poster
	// The second set (2026-12), the same way.
	'teenposter', // Straight Talk: poster type on the book's own colour
	'notebook', // Real Questions: a ruled notebook page with tape
	'chain', // The Golden Chain: a gold chain down a leather-dark ground
	'spine', // A Cloud of Praying Witnesses: a coloured spine and ribbon (2026-12-07)
	'papercut', // Learning to Pray With: a two-tone paper cut (2026-12-06)
	'interlace' // The Catena Commentaries: a woven border and an emblem (2026-12-28)
] as const;

export type CoverLayoutId = (typeof COVER_LAYOUT_IDS)[number];

/**
 * The colours a layout is drawn in. Each id is a class, `.cover-hue-<id>`, declaring
 * a band colour, a paper and an ink. Nine, so that a shelf of six rarely
 * repeats one.
 */
export const COVER_HUE_IDS = [
	'oxblood',
	'mauve',
	'teal',
	'navy',
	'ochre',
	'sage',
	'indigo',
	'rust',
	'slate'
] as const;

export type CoverHueId = (typeof COVER_HUE_IDS)[number];

export interface CoverLayout {
	layout: CoverLayoutId;
	hue: CoverHueId;
}

/**
 * The authors whose painted covers are composed in something other than
 * `framed`, by author slug. KEYED BY AUTHOR, like `coverStyles.AUTHOR_STYLE`:
 * a reader who has met one Andrew Murray cover should recognise the next, so
 * every painted book by an author wears one layout in one colour, and every
 * edition of it too.
 *
 * Deliberately not everyone. The framed composition is a look worth keeping,
 * and a shelf where every author has a layout of their own is as uniform as one
 * where none does. An author not listed here stays framed.
 *
 * `coverLayouts.test.ts` fails when an author here has no painted book in
 * English, and when a railed author has a title too long for the rail.
 */
export const AUTHOR_LAYOUT: Record<string, CoverLayout> = {
	'a-b-simpson': { layout: 'box', hue: 'teal' },
	'andrew-murray': { layout: 'wash', hue: 'sage' },
	'athanasius-of-alexandria': { layout: 'rail', hue: 'indigo' },
	'augustine-of-hippo': { layout: 'rail', hue: 'rust' },
	'charles-h-spurgeon': { layout: 'band', hue: 'oxblood' },
	'dwight-l-moody': { layout: 'wash', hue: 'ochre' },
	'e-m-bounds': { layout: 'split', hue: 'navy' },
	'g-k-chesterton': { layout: 'fade', hue: 'rust' },
	'george-macdonald': { layout: 'wash', hue: 'indigo' },
	'george-muller': { layout: 'split', hue: 'oxblood' },
	'hudson-taylor': { layout: 'rail', hue: 'teal' },
	'john-bunyan': { layout: 'band', hue: 'teal' },
	'john-wesley': { layout: 'split', hue: 'mauve' },
	'jonathan-edwards': { layout: 'fade', hue: 'slate' },
	'r-a-torrey': { layout: 'diagonal', hue: 'ochre' },
	'richard-baxter': { layout: 'box', hue: 'rust' },
	'thomas-watson': { layout: 'fade', hue: 'oxblood' }
};

/**
 * The Open Word Bible's books, every one in the same composition: framed on a
 * pale leaf with its Hebrew or Greek name low on it, the type set from the top
 * in dark ink. One list spread into BOOK_LAYOUT (pinned framed), TYPE_TOP and
 * INK_DARK, mirroring `covers.OPEN_WORD_BIBLE`; the backend's mirror gates read
 * this list where those tables spread it.
 */
export const OPEN_WORD_BIBLE: readonly string[] = [
	'1-chronicles',
	'1-corinthians',
	'1-john',
	'1-kings',
	'1-peter',
	'1-samuel',
	'1-thessalonians',
	'1-timothy',
	'2-chronicles',
	'2-corinthians',
	'2-john',
	'2-kings',
	'2-peter',
	'2-samuel',
	'2-thessalonians',
	'2-timothy',
	'3-john',
	'acts-of-the-apostles',
	'amos',
	'colossians',
	'daniel',
	'deuteronomy',
	'ecclesiastes',
	'ephesians',
	'esther',
	'exodus',
	'ezekiel',
	'ezra',
	'galatians',
	'genesis',
	'gospel-of-john',
	'gospel-of-luke',
	'gospel-of-mark',
	'gospel-of-matthew',
	'habakkuk',
	'haggai',
	'hebrews',
	'hosea',
	'isaiah',
	'james',
	'jeremiah',
	'job',
	'joel',
	'jonah',
	'joshua',
	'jude',
	'judges',
	'lamentations',
	'leviticus',
	'malachi',
	'micah',
	'nahum',
	'nehemiah',
	'numbers',
	'obadiah',
	'philemon',
	'philippians',
	'proverbs',
	'psalms',
	'revelation',
	'romans',
	'ruth',
	'song-of-songs',
	'titus',
	'zechariah',
	'zephaniah',
];

/**
 * Books whose layout is set by their SERIES, not their author — `null` holds a
 * book to the framed composition.
 *
 * Checked before `AUTHOR_LAYOUT`. The author table exists so one writer's
 * covers look alike; a series needs its volumes to look alike across writers,
 * and the two can disagree. The Key Teachings did: four companions sharing one
 * motif (first a gilt tree, since 2026-09-29 each author's desk in lamplight)
 * came out in three layouts, and the paper box Simpson's and Baxter's authors
 * wear covered their picture entirely. Framed is the composition that shows the
 * whole ground, so it is the series look.
 *
 * `coverLayouts.test.ts` fails when a Key Teachings book is missing here, so a
 * new volume cannot slip back into its author's layout.
 */
export const BOOK_LAYOUT: Record<string, CoverLayout | null> = {
	// Augustine's rail holds two sideways lines; this title runs to three, so it
	// wears the framed composition instead.
	'homilies-on-the-first-epistle-of-john': null,
	// Chesterton's `fade` and MacDonald's `wash` pale the upper half for a drawn
	// Original; these six now wear museum paintings, shown whole (Batch 32).
	orthodoxy: null,
	heretics: null,
	'the-everlasting-man': null,
	phantastes: null,
	'unspoken-sermons': null,
	'diary-of-an-old-soul': null,
	'key-teachings-of-a-b-simpson': null,
	'key-teachings-of-jonathan-edwards': null,
	'key-teachings-of-richard-baxter': null,
	'key-teachings-of-watchman-nee': null,
	'key-teachings-of-charles-h-spurgeon': null,
	'key-teachings-of-andrew-murray': null,
	'key-teachings-of-hannah-whitall-smith': null,
	'key-teachings-of-catherine-booth': null,
	'key-teachings-of-augustine-of-hippo': null,
	'key-teachings-of-amanda-berry-smith': null,
	'key-teachings-of-hudson-taylor': null,
	'key-teachings-of-athanasius-of-alexandria': null,
	'key-teachings-of-julia-foote': null,
	'key-teachings-of-jeanne-guyon': null,
	'key-teachings-of-r-a-torrey': null,
	'key-teachings-of-dwight-l-moody': null,
	'key-teachings-of-john-bunyan': null,
	'key-teachings-of-john-wesley': null,
	'key-teachings-of-charles-finney': null,
	'key-teachings-of-john-owen': null,
	'key-teachings-of-e-m-bounds': null,
	'key-teachings-of-frederick-brotherton-meyer': null,
	'key-teachings-of-george-whitefield': null,
	'key-teachings-of-ignatius-of-antioch': null,
	'key-teachings-of-john-calvin': null,
	'key-teachings-of-martin-luther': null,
	'key-teachings-of-a-w-tozer': null,
	'key-teachings-of-martyn-lloyd-jones': null,
	'key-teachings-of-corrie-ten-boom': null,
	'key-teachings-of-derek-prince': null,
	'key-teachings-of-dietrich-bonhoeffer': null,
	'key-teachings-of-gareth-evans': null,
	'key-teachings-of-c-s-lewis': null,
	'key-teachings-of-george-macdonald': null,
	'key-teachings-of-g-k-chesterton': null,
	'key-teachings-of-elisabeth-elliot': null,
	// Young-reader editions whose TRANSLATIONS wear a ground cropped from the
	// English designed cover (designed_covers.DERIVED_GROUND): framed with their
	// edition line like the English, not the adult author's band, panel or rail
	// (es « El progreso del peregrino (para jóvenes) » on Bunyan's band, am
	// « ወደ ኋላ መለስ ብሎ ማየት (ለወጣቶች) » up Hudson Taylor's rail, 2026-11-01).
	'a-retrospect-children': null,
	'pilgrims-progress-children': null,
	'the-life-of-trust-children': null,
	// TYPE_TOP paintings (2026-10-29): held framed, so their type is set from
	// the top, whatever layout their author may wear later.
	'christ-the-healer': null,
	'evangelization-of-the-world': null,
	'ever-increasing-faith': null,
	'first-principles-of-the-reformation': null,
	'holiness': null,
	'interior-castle': null,
	'large-catechism': null,
	'old-paths': null,
	'practical-religion': null,
	'religious-experience-and-journal': null,
	'the-normal-christian-life': null,
	'the-pursuit-of-god': null,
	'things-as-they-are': null,
	// The Open Word Bible books, framed on their leaf with the type from the top.
	...Object.fromEntries(OPEN_WORD_BIBLE.map((slug) => [slug, null])),
	// Photographs from designed covers, worn in English since 2026-10-29
	// (designed_covers.ENGLISH_ON_GROUND): framed like the designed covers they
	// came from — the author's wash, band or diagonal fades or crops a photograph.
	'humility-2': null,
	'jesus-himself-2': null,
	'lord-teach-us-to-pray-2': null,
	'talks-to-the-farmer': null,
	'the-masters-indwelling': null,
	'the-person-and-work-of-the-holy-spirit': null,
	// Gareth Evans, his photographs with the type from the top (TYPE_TOP).
	'feasting-at-the-table': null,
	'he-holds-my-tomorrows': null,
	'soar-like-the-eagle-3': null,
	'stepping-stones-2': null,
	'the-key-in-my-hand': null,
	// Drawn storybook ground (2026-10-30, curated_art.ORIGINAL_GROUND): framed,
	// not Spurgeon's band.
	'talks-to-the-farmer-children': null,
	// The Originals series looks (see COVER_LAYOUT_IDS). The hue is a SLOT, not
	// a colour here: each layout gives its volumes their own inks per hue in
	// cover-type.css, so a series can tell its books apart by colour.
	'tell-me-the-story-1': { layout: 'storybook', hue: 'oxblood' },
	'tell-me-the-story-2': { layout: 'storybook', hue: 'navy' },
	'tell-me-the-story-3': { layout: 'storybook', hue: 'mauve' },
	'tell-me-the-story-4': { layout: 'storybook', hue: 'indigo' },
	'tell-me-the-story-5': { layout: 'storybook', hue: 'teal' },
	'tell-me-the-story-6': { layout: 'storybook', hue: 'slate' },
	'tell-me-the-story-7': { layout: 'storybook', hue: 'rust' },
	'tell-me-the-story-8': { layout: 'storybook', hue: 'ochre' },
	'tell-me-the-story-9': { layout: 'storybook', hue: 'sage' },
	'anchored-1': { layout: 'riso', hue: 'teal' },
	'anchored-2': { layout: 'riso', hue: 'navy' },
	'they-were-young-1': { layout: 'linocut', hue: 'rust' },
	'they-were-young-2': { layout: 'linocut', hue: 'navy' },
	'they-were-young-3': { layout: 'linocut', hue: 'indigo' },
	'they-were-young-4': { layout: 'linocut', hue: 'ochre' },
	// Morning Comes is the one daylit book: its slot sets dark ink.
	'fire-against-the-dark': { layout: 'fantasy', hue: 'ochre' },
	'the-black-stair': { layout: 'fantasy', hue: 'mauve' },
	'the-glowstone-bargain': { layout: 'fantasy', hue: 'teal' },
	'the-hill-of-cinders': { layout: 'fantasy', hue: 'rust' },
	'the-midsummer-flame': { layout: 'fantasy', hue: 'sage' },
	'morning-comes': { layout: 'fantasy', hue: 'slate' },
	'brave-for-god': { layout: 'poster', hue: 'teal' },
	'brave-for-god-2': { layout: 'poster', hue: 'sage' },
	'brave-for-god-3': { layout: 'poster', hue: 'indigo' },
	'brave-for-god-4': { layout: 'poster', hue: 'slate' },
	// A Lamp For The Road (2026-12-28): a standalone Original drawn as a travel
	// poster in the Brave for God manner, the founder's pick of thirty mockups.
	'a-lamp-for-the-road': { layout: 'poster', hue: 'teal' },
	// The second set (2026-12). Each series' colour is in its ground and its
	// inks are fixed in cover-type.css, so the hue slot only keeps neighbours
	// apart for the fallback plate.
	'pilgrims-progress-teens': { layout: 'teenposter', hue: 'oxblood' },
	'confessions-teens': { layout: 'teenposter', hue: 'mauve' },
	'c-s-lewis-a-life-teens': { layout: 'teenposter', hue: 'teal' },
	'all-of-grace-teens': { layout: 'teenposter', hue: 'navy' },
	'corrie-ten-boom-a-life-teens': { layout: 'teenposter', hue: 'ochre' },
	'the-practice-of-the-presence-of-god-teens': { layout: 'teenposter', hue: 'sage' },
	'a-retrospect-teens': { layout: 'teenposter', hue: 'indigo' },
	'absolute-surrender-teens': { layout: 'teenposter', hue: 'rust' },
	'amanda-smith-autobiography-teens': { layout: 'teenposter', hue: 'slate' },
	'amy-carmichael-a-life-teens': { layout: 'teenposter', hue: 'oxblood' },
	'c-t-studd-a-life-teens': { layout: 'teenposter', hue: 'mauve' },
	'david-livingstone-a-life-teens': { layout: 'teenposter', hue: 'teal' },
	'elisabeth-elliot-a-life-teens': { layout: 'teenposter', hue: 'navy' },
	'foxes-book-of-martyrs-teens': { layout: 'teenposter', hue: 'ochre' },
	'grace-abounding-teens': { layout: 'teenposter', hue: 'sage' },
	'hide-it-post-it-say-it-teens': { layout: 'teenposter', hue: 'navy' },
	'how-to-succeed-in-the-christian-life-teens': { layout: 'teenposter', hue: 'indigo' },
	'john-hyde-a-life-teens': { layout: 'teenposter', hue: 'rust' },
	'life-and-diary-of-david-brainerd-teens': { layout: 'teenposter', hue: 'slate' },
	'life-of-antony-teens': { layout: 'teenposter', hue: 'oxblood' },
	'mary-slessor-a-life-teens': { layout: 'teenposter', hue: 'mauve' },
	'mortification-of-sin-teens': { layout: 'teenposter', hue: 'teal' },
	'orthodoxy-teens': { layout: 'teenposter', hue: 'navy' },
	'pandita-ramabai-a-life-teens': { layout: 'teenposter', hue: 'ochre' },
	'pensees-teens': { layout: 'teenposter', hue: 'sage' },
	'samuel-ajayi-crowther-a-life-teens': { layout: 'teenposter', hue: 'indigo' },
	'talks-to-the-farmer-teens': { layout: 'teenposter', hue: 'rust' },
	'the-bruised-reed-teens': { layout: 'teenposter', hue: 'slate' },
	'the-imitation-of-christ-teens': { layout: 'teenposter', hue: 'oxblood' },
	'the-life-of-trust-teens': { layout: 'teenposter', hue: 'mauve' },
	'the-pursuit-of-god-teens': { layout: 'teenposter', hue: 'teal' },
	'the-secret-of-guidance-teens': { layout: 'teenposter', hue: 'navy' },
	'the-way-to-god-teens': { layout: 'teenposter', hue: 'ochre' },
	'watchman-nee-a-life-teens': { layout: 'teenposter', hue: 'sage' },
	'real-questions-1': { layout: 'notebook', hue: 'ochre' },
	'real-questions-2': { layout: 'notebook', hue: 'mauve' },
	'real-questions-3': { layout: 'notebook', hue: 'teal' },
	'catena-aurea-matthew': { layout: 'chain', hue: 'oxblood' },
	'catena-aurea-mark': { layout: 'chain', hue: 'sage' },
	'catena-aurea-luke': { layout: 'chain', hue: 'rust' },
	'catena-aurea-john': { layout: 'chain', hue: 'navy' },
	'the-prayers-jesus-learned': { layout: 'spine', hue: 'oxblood' },
	'jesus-teacher-of-prayer': { layout: 'spine', hue: 'mauve' },
	'devoted-to-prayer': { layout: 'spine', hue: 'teal' },
	'faithful-unto-death': { layout: 'spine', hue: 'navy' },
	'seven-times-a-day': { layout: 'spine', hue: 'ochre' },
	'a-mighty-fortress': { layout: 'spine', hue: 'sage' },
	'the-fire-on-the-altar': { layout: 'spine', hue: 'indigo' },
	'open-your-mouth-wide': { layout: 'spine', hue: 'rust' },
	'revival-fires': { layout: 'spine', hue: 'slate' },
	'every-tribe-and-tongue': { layout: 'spine', hue: 'oxblood' },
	'golden-bowls': { layout: 'spine', hue: 'mauve' },
	// Learning to Pray With (2026-12-06): each volume's colour is in its ground;
	// its slot picks the matching ink in cover-type.css.
	'learning-to-pray-with-george-muller': { layout: 'papercut', hue: 'navy' },
	'learning-to-pray-with-hudson-taylor': { layout: 'papercut', hue: 'rust' },
	'learning-to-pray-with-andrew-murray': { layout: 'papercut', hue: 'sage' },
	'learning-to-pray-with-susanna-wesley': { layout: 'papercut', hue: 'mauve' },
	'learning-to-pray-with-e-m-bounds': { layout: 'papercut', hue: 'teal' },
	'learning-to-pray-with-praying-hyde': { layout: 'papercut', hue: 'ochre' },
	'learning-to-pray-with-mary-slessor': { layout: 'papercut', hue: 'slate' },
	// The Catena Commentaries (2026-12-28): each volume's colour is in its
	// ground; its slot picks the matching ink in cover-type.css.
	'catena-on-the-psalms': { layout: 'interlace', hue: 'mauve' },
	'catena-on-matthew': { layout: 'interlace', hue: 'sage' },
	'catena-on-john': { layout: 'interlace', hue: 'navy' },
	'catena-on-romans': { layout: 'interlace', hue: 'oxblood' }
};

/**
 * Framed books whose type is set from the TOP, under the byline, rather than
 * centred on the cover.
 *
 * The framed composition centres its title block between the byline and the
 * mark, which suits a painting whose subject is the whole canvas. The Key
 * Teachings' pictures stand in the lower part of the ground, so a centred block
 * lands on them — and the longer the title, the lower its subtitle falls
 * (Edwards' four-line title reaches y432). Set from the top, the words keep the
 * wall and the picture keeps the desk, on every volume alike. Only meaningful
 * framed: a layout places its own type. `covers.TYPE_TOP` mirrors this set so
 * the scrim is measured in these rows.
 */
export const TYPE_TOP: ReadonlySet<string> = new Set([
	'key-teachings-of-a-b-simpson',
	'key-teachings-of-jonathan-edwards',
	'key-teachings-of-richard-baxter',
	'key-teachings-of-watchman-nee',
	'key-teachings-of-charles-h-spurgeon',
	'key-teachings-of-andrew-murray',
	'key-teachings-of-hannah-whitall-smith',
	'key-teachings-of-catherine-booth',
	'key-teachings-of-augustine-of-hippo',
	'key-teachings-of-amanda-berry-smith',
	'key-teachings-of-hudson-taylor',
	'key-teachings-of-athanasius-of-alexandria',
	'key-teachings-of-julia-foote',
	'key-teachings-of-jeanne-guyon',
	'key-teachings-of-r-a-torrey',
	'key-teachings-of-dwight-l-moody',
	'key-teachings-of-john-bunyan',
	'key-teachings-of-john-wesley',
	'key-teachings-of-charles-finney',
	'key-teachings-of-john-owen',
	'key-teachings-of-e-m-bounds',
	'key-teachings-of-frederick-brotherton-meyer',
	'key-teachings-of-george-whitefield',
	'key-teachings-of-ignatius-of-antioch',
	'key-teachings-of-john-calvin',
	'key-teachings-of-martin-luther',
	'key-teachings-of-a-w-tozer',
	'key-teachings-of-martyn-lloyd-jones',
	'key-teachings-of-corrie-ten-boom',
	'key-teachings-of-derek-prince',
	'key-teachings-of-dietrich-bonhoeffer',
	'key-teachings-of-gareth-evans',
	'key-teachings-of-c-s-lewis',
	'key-teachings-of-george-macdonald',
	'key-teachings-of-g-k-chesterton',
	'key-teachings-of-elisabeth-elliot',
	// Paintings whose subject stands in the middle of the cover and whose sky
	// above it is calm: set from the top, the title leaves the subject clear
	// (measured, then judged on the composed cover, 2026-10-29).
	'christ-the-healer',
	'evangelization-of-the-world',
	'ever-increasing-faith',
	'first-principles-of-the-reformation',
	'holiness',
	'interior-castle',
	'large-catechism',
	'old-paths',
	'practical-religion',
	'religious-experience-and-journal',
	'the-normal-christian-life',
	'the-pursuit-of-god',
	'things-as-they-are',
	// The covers of Gareth Evans: his photograph at full strength, no glow, and
	// his hand lettering in white from the top over the sky (the founder picked it from
	// ten mockups, 2026-12-06; it replaced the dark ink of 2026-11-02).
	'soar-like-the-eagle-3',
	'feasting-at-the-table',
	'he-holds-my-tomorrows',
	'stepping-stones-2',
	'the-key-in-my-hand',
	// The Open Word Bible books: the type above the name on their leaf.
	...OPEN_WORD_BIBLE
]);

/**
 * Framed books whose ground is PALE, so their type is set in dark ink with no
 * scrim rather than white over one.
 *
 * The framed composition darkens the painting under its white type, which
 * suits a picture with depth and turns a light one muddy. A book listed here
 * keeps the framed layout — the frame, the ring, the subtitle, the mark — with
 * the ink inverted (`.ink-dark` in `cover-type.css`). Its ground must be light
 * where the words land: `covers.INK_DARK` mirrors this set so the backend
 * gate measures dark ink there. Only meaningful framed: a layout sets its own
 * ink on its own paper.
 */
export const INK_DARK: ReadonlySet<string> = new Set([
	'daughters-of-the-king-1',
	'daughters-of-the-king-2',
	'daughters-of-the-king-3',
	'sons-of-the-king-1',
	'sons-of-the-king-2',
	'sons-of-the-king-3',
	// Picked by the founder from ten warm proofs (2026-11-01): Van Gogh, a wheat field
	// lit behind the title (`curated_art.Artwork.glow`) so the type reads dark.
	'faithful-with-little',
	// Gareth Evans: the photograph bright under a cream mist at the top, like
	// the Amazon edition (founder, 2026-12-28; `designed_covers.Ground.mist`).
	'the-key-in-my-hand',
	// The Open Word Bible books: a pale leaf with each book named low on it in
	// Hebrew or Greek (scripts/original_grounds/scripture.py).
	...OPEN_WORD_BIBLE
]);

/** Is this painted book set in dark ink? Never under a layout. */
export function inkDarkFor(bookSlug: string, layout: CoverLayout | null): boolean {
	return !layout && INK_DARK.has(bookSlug);
}

/** Is this painted book's type set from the top? Never under a layout. */
export function typeTopFor(bookSlug: string, layout: CoverLayout | null): boolean {
	return !layout && TYPE_TOP.has(bookSlug);
}

/** The scripts a title cannot be turned sideways in. Japanese and Korean
 *  stay on the rail, set upright down it (`cover-type.css`). */
const SIDEWAYS_UNSAFE = new Set(['arabic', 'devanagari', 'gurmukhi', 'ethiopic']);

/**
 * An elided article or particle — French « d’Antoine », « l’incarnation »,
 * Italian « dell’ », « qu’ ». The rail tracks its capitals wide, so the
 * apostrophe floats free of the letter it belongs to, and the elided word is
 * one long unbreakable run that wraps the title onto a third line over the
 * byline (fr « Sur l’incarnation du Verbe », « Vie d’Antoine », 2026-10-13).
 * Such an edition takes the title box instead, as an unsafe script does.
 */
const ELISION = /(^|[\s(«“])(?:[cdjlmnst]|qu|dell|nell|sull|all)[’']/i;

/**
 * The layout a painted cover is drawn in, or null for `framed`.
 *
 * `script` is `coverStyles.scriptOf`'s answer for the edition. The rail sets
 * its title sideways, which suits a Latin or Cyrillic title and mangles an
 * Arabic or Devanagari one — a cursive or hanging script turned on its side —
 * so those editions of a railed author's books take the title box instead,
 * in the same colour. So does an edition whose `title` carries an elision
 * (`ELISION`).
 *
 * `bookSlug` first consults `BOOK_LAYOUT`, where a series overrides the author.
 */
export function coverLayoutFor(
	authorSlug: string,
	script: string | null,
	bookSlug: string,
	title = ''
): CoverLayout | null {
	const found = bookSlug in BOOK_LAYOUT ? BOOK_LAYOUT[bookSlug] : AUTHOR_LAYOUT[authorSlug];
	if (!found) return null;
	if (found.layout === 'rail' && (SIDEWAYS_UNSAFE.has(script ?? '') || ELISION.test(title))) {
		return { layout: 'box', hue: found.hue };
	}
	return found;
}

/** How the share-card manifest records a layout: `framed` (`framed-top` when
 *  its type is set from the top, `framed-light` when it is set in dark ink), or
 *  `<layout>/<hue>`. */
export function layoutKey(layout: CoverLayout | null, top = false, dark = false): string {
	if (layout) return `${layout.layout}/${layout.hue}`;
	// Dark ink first: a dark-ink ground has no scrim wherever its type sits
	// (the Open Word Bible books are dark AND set from the top).
	return dark ? 'framed-light' : top ? 'framed-top' : 'framed';
}

/**
 * The layouts whose ground is DRAWN for its type — the Originals series looks,
 * where the type sits at fixed places on a picture made for it — as against
 * the painting layouts above them in COVER_LAYOUT_IDS, which set type over a
 * painting nobody drew for it.
 */
export const DRAWN_GROUND_LAYOUTS: ReadonlySet<CoverLayoutId> = new Set<CoverLayoutId>([
	'storybook',
	'riso',
	'linocut',
	'fantasy',
	'poster',
	'teenposter',
	'notebook',
	'chain',
	'spine',
	'papercut',
	'interlace'
]);

/**
 * The query a drawn ground is requested with, so a ground and the type set
 * over it can never come from two different designs; '' for any other cover.
 *
 * WHY: the type is CSS in a hashed bundle, live for every reader on the next
 * page load, while the ground keeps its slug-named URL and is cached for up to
 * an hour by the browser and the service worker, and served stale past that
 * (render.yaml's `stale-while-revalidate`; in the app a web view can hold it
 * for days). A painting redrawn under the same URL only shows old art for a
 * while. A drawn ground cannot: when A Cloud of Praying Witnesses moved from
 * the woodcut to the spine (#11017), readers got the spine's title set across
 * the woodcut's sunburst, unreadable, a day after the deploy. Keyed by layout
 * and hue (the hue is drawn into these grounds too), a new design asks for a
 * URL no cache holds. `render.yaml` rejected `?v=` for `immutable`; this one
 * changes only the cache key, so a fetch without it is still served fresh.
 *
 * Redrawing a series' grounds in the SAME layout and hue, with its type moved,
 * needs a new key: rename the layout, or give it a revision here.
 */
export function groundQuery(layout: CoverLayout | null): string {
	return layout && DRAWN_GROUND_LAYOUTS.has(layout.layout)
		? `?v=${layout.layout}-${layout.hue}`
		: '';
}
