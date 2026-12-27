/**
 * What the build does about a link to a heading that isn't there
 * (`/books/x/#notes` when the page has no `id="notes"`).
 *
 * SvelteKit's default is to fail the build. In CI and locally that is right:
 * the author sees it at once. On Render the content comes from the live
 * database, so one mistyped anchor in one book stopped EVERY deploy of the site
 * for about a day (Dec 22-23, 2026), over a link that merely opens at the top of
 * the page. So a deploy records it and carries on. `scripts/build-info.mjs`
 * publishes the record as /build-info.json, and the scheduled Prerender audit
 * goes red on it, so it is still fixed, just not with the site frozen.
 *
 * Links to PAGES that don't exist still fail everywhere (`handleHttpError`).
 */
import { appendFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

/** One JSON object a line. Prerendering runs in its own process, hence a file. */
export const MISSING_IDS_FILE = join(
	dirname(fileURLToPath(import.meta.url)),
	'.svelte-kit',
	'missing-ids.ndjson'
);

/**
 * @param {Record<string, string | undefined>} env
 * @param {string} [file]
 * @returns {(details: { path: string, id: string, referrers: string[], message: string }) => void}
 */
export function missingIdHandler(env, file = MISSING_IDS_FILE) {
	const deploying = Boolean((env.RENDER_GIT_COMMIT || '').trim());
	return ({ path, id, referrers, message }) => {
		if (!deploying) throw new Error(message);
		console.warn(`WARNING, not failing the deploy: ${message}`);
		mkdirSync(dirname(file), { recursive: true });
		appendFileSync(file, JSON.stringify({ path, id, referrers: referrers.slice(0, 5) }) + '\n');
	};
}
