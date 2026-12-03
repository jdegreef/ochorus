// @vitest-environment node
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { AUTHOR_LAYOUT } from './coverLayouts';

/**
 * The composition rule's one number (`docs/covers.md`, "Which composition a
 * book gets"): the author layouts are accents on a framed shelf, so laid-out
 * editions stay under a share of it. Measured on the twins the manifest
 * records, which is every edition that has a cover, as a reader sees it.
 */
const LAYOUT_CAP = 0.3;

const manifest = JSON.parse(
	readFileSync(resolve(__dirname, '../../static/covers/og-manifest.json'), 'utf-8')
) as { twins: Record<string, { layout?: string | null }> };

/** An author layout (`wash/sage`, …) is the accent the cap rations. A series
 *  look (`teenposter`, `woodcut`, … in `BOOK_LAYOUT`) is a series' own cover
 *  in every edition, not an accent on the shelf, so it is not counted. */
const AUTHOR_LAYOUT_IDS = new Set<string>(Object.values(AUTHOR_LAYOUT).map((l) => l.layout));
const isLaidOut = (layout: string | null | undefined) =>
	!!layout && AUTHOR_LAYOUT_IDS.has(layout.split('/')[0]);

describe('cover layout share', () => {
	it(`keeps laid-out editions under ${LAYOUT_CAP * 100}% of the shelf`, () => {
		const twins = Object.values(manifest.twins);
		const laidOut = twins.filter((t) => isLaidOut(t.layout)).length;
		expect(twins.length).toBeGreaterThan(100);
		expect(
			laidOut / twins.length,
			`${laidOut} of ${twins.length} twins wear an author layout — retire one before adding another`
		).toBeLessThan(LAYOUT_CAP);
	});
});
