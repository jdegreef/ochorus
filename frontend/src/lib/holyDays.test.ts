import { describe, expect, it } from 'vitest';
import {
	feastVerse,
	goodFridayVerse,
	holyDay,
	holyDayTitleKey,
	holyDayVerse,
	isQuietDay,
	SEVEN_WORDS
} from './holyDays';

const at = (y: number, m: number, d: number, h = 10) => new Date(y, m - 1, d, h);

describe('holyDay', () => {
	it('walks the Western year 2026–27', () => {
		expect(holyDay(at(2026, 12, 24, 10))).toBeNull();
		expect(holyDay(at(2026, 12, 24, 17))).toBe('christmasEve');
		expect(holyDay(at(2026, 12, 25))).toBe('christmas');
		expect(holyDay(at(2026, 12, 31, 10))).toBeNull();
		expect(holyDay(at(2026, 12, 31, 20))).toBe('newYearsEve');
		expect(holyDay(at(2027, 1, 1))).toBe('newYear');
		expect(holyDay(at(2027, 1, 6))).toBe('epiphany');
		expect(holyDay(at(2027, 3, 26))).toBe('goodFriday');
		expect(holyDay(at(2027, 3, 27))).toBe('holySaturday');
		expect(holyDay(at(2027, 3, 28))).toBe('easter');
		expect(holyDay(at(2027, 4, 3))).toBe('easter');
		expect(holyDay(at(2027, 4, 4))).toBeNull();
		expect(holyDay(at(2027, 5, 16))).toBe('pentecost');
		expect(holyDay(at(2027, 7, 1))).toBeNull();
	});

	it('keeps the Orthodox days', () => {
		expect(holyDay(at(2026, 12, 25), 'orthodox')).toBeNull();
		expect(holyDay(at(2027, 1, 6, 18), 'orthodox')).toBe('christmasEve');
		expect(holyDay(at(2027, 1, 7), 'orthodox')).toBe('christmas');
		expect(holyDay(at(2027, 1, 19), 'orthodox')).toBe('epiphany');
		expect(holyDay(at(2027, 3, 28), 'orthodox')).toBeNull();
		expect(holyDay(at(2027, 4, 30), 'orthodox')).toBe('goodFriday');
		expect(holyDay(at(2027, 5, 2), 'ethiopian')).toBe('easter');
		expect(holyDay(at(2027, 6, 20), 'ukrainian')).toBe('pentecost');
		expect(holyDay(at(2026, 12, 25), 'ukrainian')).toBe('christmas');
	});

	it('greets the Lunar New Year in Korean and Vietnamese only', () => {
		expect(holyDay(at(2027, 2, 6), 'western', 'ko')).toBe('lunarNewYear');
		expect(holyDay(at(2027, 2, 6), 'western', 'vi')).toBe('lunarNewYear');
		expect(holyDay(at(2027, 2, 6), 'western', 'en')).toBeNull();
	});

	it('names Theophany and keeps Good Friday quiet', () => {
		expect(holyDayTitleKey('epiphany')).toBe('holyDay.epiphany');
		expect(holyDayTitleKey('epiphany', 'orthodox')).toBe('holyDay.theophany');
		expect(isQuietDay('goodFriday')).toBe(true);
		expect(isQuietDay('easter')).toBe(false);
	});
});

describe('feastVerse', () => {
	it('reads each locale’s verse, and nothing for an unknown one', async () => {
		expect((await feastVerse('en', 'glory'))?.text).toMatch(/^Glory to God/);
		expect((await feastVerse('en', 'glory'))?.passage).toBe('2:14');
		expect(await feastVerse('xx', 'glory')).toBeNull();
	});

	it('has every verse in every locale', async () => {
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
			for (const key of [
				'birth',
				'glory',
				'mercies',
				'arise',
				'finished',
				'risen',
				'tongues'
			] as const) {
				expect((await feastVerse(lang, key))?.text, `${lang} ${key}`).toBeTruthy();
			}
		}
	});
});

describe('goodFridayVerse', () => {
	const at = (h: number, min = 0) => new Date(2027, 2, 26, h, min);
	it('reads the seven last words through the three hours, in order', () => {
		expect(goodFridayVerse(at(11, 59))).toBe('finished');
		expect(goodFridayVerse(at(12))).toBe('forgive');
		expect(goodFridayVerse(at(12, 30))).toBe('paradise');
		expect(goodFridayVerse(at(13))).toBe('behold');
		expect(goodFridayVerse(at(13, 35))).toBe('forsaken');
		expect(goodFridayVerse(at(14))).toBe('thirst');
		expect(goodFridayVerse(at(14, 20))).toBe('finished');
		expect(goodFridayVerse(at(14, 59))).toBe('commend');
		expect(goodFridayVerse(at(15))).toBe('finished');
	});
	it('reads it on Good Friday only', () => {
		expect(holyDayVerse('goodFriday', at(12))).toBe('forgive');
		expect(holyDayVerse('easter', at(12))).toBe('risen');
	});
	it('has every word in every locale', async () => {
		for (const lang of ['en', 'es', 'ar', 'am', 'ja', 'ru'])
			for (const w of SEVEN_WORDS)
				expect((await feastVerse(lang, w))?.text, `${lang} ${w}`).toBeTruthy();
	});
});
