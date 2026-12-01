import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { seasonSearchKey, seasonTerms } from './seasonSearch';

const on = (y: number, m: number, d: number) => new Date(y, m - 1, d, 12);
const snake = (k: string) => k.replace('.', '_').replace(/[A-Z]/g, (c) => `_${c.toLowerCase()}`);

describe('seasonSearchKey', () => {
	it('follows the church year, and offers nothing in Ordinary Time', () => {
		expect(seasonSearchKey(on(2026, 12, 1))).toBe('search.seasonAdvent');
		expect(seasonSearchKey(on(2026, 12, 26))).toBe('search.seasonChristmas');
		expect(seasonSearchKey(on(2027, 3, 24))).toBe('search.seasonHolyWeek');
		expect(seasonSearchKey(on(2027, 3, 24), 'orthodox')).toBe('search.seasonLent');
		expect(seasonSearchKey(on(2027, 7, 1))).toBeNull();
	});

	it('has two searches for every season in every language', () => {
		const dir = join(__dirname, '../../messages');
		const keys = ['Advent', 'Christmas', 'Epiphany', 'Lent', 'HolyWeek', 'Easter', 'Pentecost'];
		for (const lang of [
			'en',
			'es',
			'sw',
			'lg',
			'pt',
			'ar',
			'hi',
			'uk',
			'fr',
			'am',
			'vi',
			'ko',
			'ja',
			'ru'
		]) {
			const messages = JSON.parse(readFileSync(join(dir, `${lang}.json`), 'utf-8'));
			for (const k of keys)
				expect(
					seasonTerms(messages[snake(`search.season${k}`)] ?? ''),
					`${lang} ${k}`
				).toHaveLength(2);
		}
	});
});
