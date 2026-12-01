import { BIBLE_PATH } from './bible';

/** Where the hub's "Where to start" paths ($lib/bibleHub) each have a page of
 *  their own. A module of its own so a page can link one without pulling every
 *  path's text into its chunk, and without adding to $lib/bible, which every
 *  page loads. */
export const BIBLE_START_PATH = `${BIBLE_PATH}/start`;

/** A path's own page (unlocalized, slashed: it prerenders to …/index.html). */
export const bibleStartPath = (slug: string): string => `${BIBLE_START_PATH}/${slug}/`;
