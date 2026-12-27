import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { BIBLE_PLANS } from './bible';
import { inTheme, THEMED_SLUGS } from './planThemes';

describe('plan themes', () => {
	it('names only plans the seed makes', () => {
		const seeds = ['plan_seed.py', 'content_targets.py']
			.map((f) => readFileSync(join(process.cwd(), '../backend/library', f), 'utf-8'))
			.join('\n');
		expect(THEMED_SLUGS.filter((slug) => !seeds.includes(slug))).toEqual([]);
	});

	it('puts a plan in every theme it belongs to', () => {
		expect(BIBLE_PLANS.every((slug) => inTheme(slug, 'bible'))).toBe(true);
		expect(inTheme('tell-me-the-easter-story', 'family')).toBe(true);
		expect(inTheme('tell-me-the-easter-story', 'season')).toBe(true);
		expect(inTheme('tell-me-the-easter-story', 'bible')).toBe(false);
		expect(inTheme('a-plan-nobody-named', 'family')).toBe(false);
	});
});
