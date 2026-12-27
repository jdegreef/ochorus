import { existsSync, mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it, vi } from 'vitest';
import { missingIdHandler } from '../../prerender-warnings.js';

const link = {
	path: '/books/x/',
	id: 'notes',
	referrers: ['/a/', '/b/', '/c/', '/d/', '/e/', '/f/'],
	message: 'no element with id="notes" on /books/x/'
};
const scratch = () => join(mkdtempSync(join(tmpdir(), 'ids-')), 'kit', 'missing.ndjson');

describe('a link to a heading that is not there', () => {
	it('fails the build in CI and locally', () => {
		const file = scratch();
		expect(() => missingIdHandler({}, file)(link)).toThrow('id="notes"');
		expect(existsSync(file)).toBe(false);
	});

	it('is recorded, not fatal, in a deploy', () => {
		const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
		const file = scratch();
		const handle = missingIdHandler({ RENDER_GIT_COMMIT: 'c28eecd' }, file);
		handle(link);
		handle({ ...link, id: 'other' });
		const lines = readFileSync(file, 'utf8')
			.trim()
			.split('\n')
			.map((l) => JSON.parse(l));
		expect(lines.map((l) => l.id)).toEqual(['notes', 'other']);
		expect(lines[0].referrers).toHaveLength(5);
		expect(warn).toHaveBeenCalledTimes(2);
		warn.mockRestore();
	});
});
