import { describe, expect, it } from 'vitest';
import {
	adventStart,
	defaultTradition,
	easterDay,
	feastDay,
	liturgicalSeason,
	orthodoxEasterDay,
	seasonLabelKey
} from './liturgical';

const day = (y: number, m: number, d: number) => Date.UTC(y, m - 1, d) / 86_400_000;
const on = (y: number, m: number, d: number) => liturgicalSeason(new Date(y, m - 1, d));

describe('easterDay', () => {
	it.each([
		[2024, 3, 31],
		[2025, 4, 20],
		[2026, 4, 5],
		[2027, 3, 28],
		[2038, 4, 25],
		[2285, 3, 22]
	])('Easter %i is %i/%i', (y, m, d) => {
		expect(easterDay(y)).toBe(day(y, m, d));
	});
});

describe('adventStart', () => {
	it.each([
		[2023, 12, 3],
		[2024, 12, 1],
		[2025, 11, 30],
		[2026, 11, 29],
		[2022, 11, 27]
	])('Advent %i begins %i/%i', (y, m, d) => {
		expect(adventStart(y)).toBe(day(y, m, d));
	});
});

describe('liturgicalSeason', () => {
	it('walks the 2026 year across every boundary', () => {
		expect(on(2026, 1, 1)).toBe('christmas');
		expect(on(2026, 1, 5)).toBe('christmas');
		expect(on(2026, 1, 6)).toBe('epiphany');
		expect(on(2026, 1, 7)).toBe('ordinary');
		expect(on(2026, 2, 17)).toBe('ordinary'); // Shrove Tuesday
		expect(on(2026, 2, 18)).toBe('lent'); // Ash Wednesday
		expect(on(2026, 3, 28)).toBe('lent');
		expect(on(2026, 3, 29)).toBe('holyWeek'); // Palm Sunday
		expect(on(2026, 4, 4)).toBe('holyWeek'); // Holy Saturday
		expect(on(2026, 4, 5)).toBe('easter');
		expect(on(2026, 5, 23)).toBe('easter');
		expect(on(2026, 5, 24)).toBe('pentecost');
		expect(on(2026, 5, 25)).toBe('ordinary');
		expect(on(2026, 10, 6)).toBe('ordinary');
		expect(on(2026, 11, 28)).toBe('ordinary');
		expect(on(2026, 11, 29)).toBe('advent');
		expect(on(2026, 12, 24)).toBe('advent');
		expect(on(2026, 12, 25)).toBe('christmas');
		expect(on(2026, 12, 31)).toBe('christmas');
	});

	it('reads the local calendar day, not the UTC one', () => {
		// 23:30 local on Christmas Eve is still Advent wherever the reader is.
		expect(liturgicalSeason(new Date(2026, 11, 24, 23, 30))).toBe('advent');
	});
});

describe('feastDay', () => {
	const feast = (y: number, m: number, d: number) => feastDay(new Date(y, m - 1, d, 23, 30));
	it('marks the three days and nothing either side of them', () => {
		expect(feast(2026, 12, 25)).toBe('christmas');
		expect(feast(2026, 12, 24)).toBeNull();
		expect(feast(2026, 12, 26)).toBeNull();
		expect(feast(2026, 4, 5)).toBe('easter');
		expect(feast(2026, 4, 4)).toBeNull(); // Holy Saturday
		expect(feast(2026, 4, 6)).toBeNull();
		expect(feast(2026, 5, 24)).toBe('pentecost');
		expect(feast(2026, 5, 23)).toBeNull();
		expect(feast(2026, 5, 25)).toBeNull();
		expect(feast(2027, 3, 28)).toBe('easter');
		expect(feast(2027, 5, 16)).toBe('pentecost');
		expect(feast(2026, 11, 3)).toBeNull();
	});
	it("turns over at the reader's own midnight", () => {
		expect(feastDay(new Date(2026, 11, 25, 0, 5))).toBe('christmas');
		expect(feastDay(new Date(2026, 11, 24, 23, 55))).toBeNull();
		expect(feastDay(new Date(2026, 3, 5, 0, 5))).toBe('easter');
	});
});

describe('the other church calendars', () => {
	const t = (tr: Parameters<typeof liturgicalSeason>[1], y: number, m: number, d: number) =>
		liturgicalSeason(new Date(y, m - 1, d), tr);

	it.each([
		[2024, 5, 5],
		[2025, 4, 20],
		[2026, 4, 12],
		[2027, 5, 2],
		[2028, 4, 16],
		[2029, 4, 8]
	])('Orthodox Easter %i is %i/%i', (y, m, d) => {
		expect(orthodoxEasterDay(y)).toBe(day(y, m, d));
	});

	it('keeps the Russian (Julian) year through 2026–27', () => {
		expect(t('orthodox', 2026, 11, 27)).toBe('ordinary');
		expect(t('orthodox', 2026, 11, 28)).toBe('advent'); // the Nativity Fast
		expect(t('orthodox', 2026, 12, 25)).toBe('advent');
		expect(t('orthodox', 2027, 1, 6)).toBe('advent');
		expect(t('orthodox', 2027, 1, 7)).toBe('christmas');
		expect(t('orthodox', 2027, 1, 18)).toBe('christmas');
		expect(t('orthodox', 2027, 1, 19)).toBe('epiphany'); // Theophany
		expect(t('orthodox', 2027, 3, 14)).toBe('ordinary');
		expect(t('orthodox', 2027, 3, 15)).toBe('lent'); // Clean Monday
		expect(t('orthodox', 2027, 3, 28)).toBe('lent'); // the West's Easter
		expect(t('orthodox', 2027, 4, 25)).toBe('holyWeek');
		expect(t('orthodox', 2027, 5, 2)).toBe('easter');
		expect(t('orthodox', 2027, 6, 20)).toBe('pentecost');
	});

	it('keeps Ukraine’s 25 December with the Orthodox Easter', () => {
		expect(t('ukrainian', 2026, 11, 15)).toBe('advent');
		expect(t('ukrainian', 2026, 12, 25)).toBe('christmas');
		expect(t('ukrainian', 2027, 1, 6)).toBe('epiphany');
		expect(t('ukrainian', 2027, 3, 28)).toBe('lent');
		expect(t('ukrainian', 2027, 5, 2)).toBe('easter');
	});

	it('keeps the Ethiopian fasts and feasts', () => {
		expect(t('ethiopian', 2026, 11, 25)).toBe('advent'); // Fast of the Prophets
		expect(t('ethiopian', 2027, 1, 7)).toBe('christmas'); // Genna
		expect(t('ethiopian', 2027, 1, 19)).toBe('epiphany'); // Timkat
		expect(t('ethiopian', 2028, 1, 20)).toBe('epiphany'); // a leap year
		expect(t('ethiopian', 2027, 3, 8)).toBe('lent'); // Abiy Tsom, 55 days
		expect(t('ethiopian', 2027, 5, 2)).toBe('easter'); // Fasika
	});

	it('moves the feast days with the calendar', () => {
		expect(feastDay(new Date(2026, 11, 25), 'orthodox')).toBeNull();
		expect(feastDay(new Date(2027, 0, 7), 'orthodox')).toBe('christmas');
		expect(feastDay(new Date(2027, 2, 28), 'orthodox')).toBeNull();
		expect(feastDay(new Date(2027, 4, 2), 'ethiopian')).toBe('easter');
		expect(feastDay(new Date(2027, 5, 20), 'ukrainian')).toBe('pentecost');
	});

	it('names the fast before Christmas for each calendar', () => {
		expect(seasonLabelKey('advent')).toBe('liturgical.advent');
		expect(seasonLabelKey('advent', 'orthodox')).toBe('liturgical.nativityFast');
		expect(seasonLabelKey('lent', 'orthodox')).toBe('liturgical.lent');
		expect(defaultTradition('ru')).toBe('orthodox');
		expect(defaultTradition('uk')).toBe('ukrainian');
		expect(defaultTradition('am')).toBe('ethiopian');
		expect(defaultTradition('ar')).toBe('western');
	});
});
