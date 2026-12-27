import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';

/**
 * The app's Back button reads SvelteKit's private numbering of history entries.
 * Kit 3 moved it, and a wrong key fails silently (every index reads 0), so an
 * upgrade that moves it again has to fail here.
 */
it('reads the history key the installed SvelteKit writes', () => {
	const kit = 'node_modules/@sveltejs/kit/src/runtime/client';
	const constants = readFileSync(`${kit}/constants.js`, 'utf8');
	const key = /HISTORY_METADATA_KEY = '([^']+)'/.exec(constants)?.[1];
	const ours = readFileSync('src/lib/appNavHistory.svelte.ts', 'utf8');
	expect(key).toBeTruthy();
	expect(ours).toContain(`const HISTORY_METADATA = '${key}'`);
	expect(readFileSync(`${kit}/client.js`, 'utf8')).toMatch(/\bhistoryIndex: /);
});
