/**
 * The /for/ index's snapshot in English (#lib/forIndex.ts): the book count for its
 * hero and each group's first covers, written once at build time so the index
 * reads one small file rather than the ~220-book list ([group].json's reason).
 */
import { json } from '@sveltejs/kit';
import { buildForIndex } from '#lib/forShelves.ts';

export const prerender = true;

export async function GET({ fetch }) {
	return json(await buildForIndex('en', fetch));
}
