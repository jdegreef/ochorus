#!/usr/bin/env node
/**
 * Write build/build-info.json: the commit this build came from, and the links
 * to missing headings it let through (prerender-warnings.js). The Prerender
 * audit reads it off the live site, to check the site against the content of the
 * commit it is RUNNING rather than main's newest, and to report those links.
 *
 *   node scripts/build-info.mjs [buildDir]
 */
import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { MISSING_IDS_FILE } from '../prerender-warnings.js';

const buildDir = process.argv[2] ?? 'build';
const missingIds = existsSync(MISSING_IDS_FILE)
	? readFileSync(MISSING_IDS_FILE, 'utf8')
			.split('\n')
			.filter(Boolean)
			.map((line) => JSON.parse(line))
	: [];
// Read once: a later build in the same checkout starts clean.
rmSync(MISSING_IDS_FILE, { force: true });

const info = { commit: (process.env.RENDER_GIT_COMMIT ?? '').trim(), missingIds };
writeFileSync(join(buildDir, 'build-info.json'), JSON.stringify(info, null, '\t') + '\n');
console.log(`build-info: ${missingIds.length} link(s) to a missing heading`);
