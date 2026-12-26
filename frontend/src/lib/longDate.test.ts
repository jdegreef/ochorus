import { describe, expect, it } from 'vitest';
import { dayAndMonth, longDate } from './longDate';

const day = new Date(2026, 11, 26);

describe('longDate', () => {
	it('writes Luganda itself, which browsers have no date names for', () => {
		expect(longDate(day, 'lg')).toBe('Lwamukaaga, Desemba 26');
		expect(longDate(new Date(2026, 0, 4), 'lg')).toBe('Ssande, Janwali 4');
		expect(dayAndMonth(day, 'lg')).toBe('Desemba 26');
	});

	it('leaves every other language to the browser', () => {
		expect(longDate(day, 'en')).toBe('Saturday, December 26');
		expect(dayAndMonth(day, 'fr')).toBe('26 décembre');
	});
});
