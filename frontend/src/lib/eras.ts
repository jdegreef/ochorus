// Named church-history buckets derived purely from an author's birth year (no
// per-author data). Shared by the biographies index and the per-era landing
// pages (/biographies/era/<id>) so both agree on where a writer falls. The
// label characterises the era; the year range beside it keeps the
// generalisation honest. Undated writers (Ochorus' contemporary contributors)
// fall to "The Modern Era" too: a separate "Contemporary" bucket held only two
// writers and split one timeframe in two, so it was folded in (2026-10-04).
// Its old URL, /biographies/era/contemporary/, redirects here (see the era
// page's load and render.yaml).

// hex-ok-file: illustration hues, one per era, used as `--row-hue` on the
// sermon rails and biography rails. They are the palette OF a drawing — the
// same kind of colour a book cover carries — not chrome that follows the theme.
export type EraId = 'early' | 'medieval' | 'puritans' | 'awakenings' | 'missionary' | 'modern';

export type Era = { id: EraId; k: string; until: number; range: string };

// `until` is the exclusive upper bound on birth year and is the single source
// of truth; `range` is only its display form, kept on the same row so the two
// can't drift. Both ends are years, never an open dash: "–599" read as minus
// 599. The first is the Church's own beginning, and the last is this year.
//
// The first cut is 1480, not 1500: the Reformers had to land under "Puritans &
// Reformers", and Luther (b. 1483), Zwingli (1484), Cranmer (1489) and Tyndale
// (1494) are all plausible additions here. A 1500 cut would have filed them
// under "The Middle Ages" — relocating the very mislabel this bucket was added
// to fix (Augustine, b. 354, reading as a Puritan).
//
// The Early Church and the Middle Ages were one bucket until 2026-10-06; split
// at 600 so the Fathers (Ignatius to Gregory the Great, b. 540 — the
// conventional last of the Western Fathers) stand apart from Anselm, Bernard,
// Julian and à Kempis. `early` keeps its id, so /biographies/era/early/ still
// resolves — it now lists only the Fathers.
export const ERAS: Era[] = [
	{ id: 'early', k: 'bios.eraEarly', until: 600, range: '30–599' },
	{ id: 'medieval', k: 'bios.eraMedieval', until: 1480, range: '600–1479' },
	{ id: 'puritans', k: 'bios.eraPuritans', until: 1700, range: '1480–1699' },
	{ id: 'awakenings', k: 'bios.eraAwakenings', until: 1800, range: '1700–1799' },
	{ id: 'missionary', k: 'bios.eraMissionary', until: 1900, range: '1800–1899' },
	{ id: 'modern', k: 'bios.eraModern', until: Infinity, range: `1900–${new Date().getFullYear()}` }
];

/**
 * A hue per era, for the shelf cards (see .shelf-card in app.css).
 *
 * Era is the one visual grouping a writer already belongs to, so colouring by
 * it means an author carries the same colour across every LIST they appear in,
 * rather than a hue invented per surface.
 *
 * Not across every surface, though — see STYLE_GUIDE §Cards. A shelf tints by
 * what the shelf is sorted by; an item standing on its own wears the hue of its
 * own art (a sermon's page and its Sermon-of-the-day panel tint from its
 * emblem, via `emblemHue`). So one sermon really does show two tints a click
 * apart, and that is the rule rather than a slip.
 *
 * Values sit in the same register as the topic
 * palette in $lib/emblems — used only through color-mix() for tints and icon
 * colour, never as body text, so contrast holds in both themes.
 */
export const ERA_HUE: Record<EraId, string> = {
	early: '#8a6bbf', // ancient — deep violet
	medieval: '#a8475a', // cathedral glass — deep crimson
	puritans: '#3f6fb5', // sober blue
	awakenings: '#d98324', // revival fire
	missionary: '#149e93', // teal, for the voyages
	modern: '#5257c9' // the brand indigo
};

/** Shelf-card hue for a writer, from their birth year. */
export const hueForBirthYear = (birth: number | null): string => ERA_HUE[eraOf(birth)];

export const eraOf = (birth: number | null): EraId =>
	birth == null ? 'modern' : ERAS.find((e) => birth < e.until)!.id;

/** Era ids that were folded into another; the old URL redirects to the new. */
export const RETIRED_ERAS: Record<string, EraId> = { contemporary: 'modern' };

export const eraById = (id: string): Era | undefined => ERAS.find((e) => e.id === id);
