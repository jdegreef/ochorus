import { describe, expect, it } from 'vitest';
import { chapterEndDevice, logoDevice } from './seasonDevice';

const on = (y: number, m: number, d: number) => new Date(y, m - 1, d, 12);

describe('chapterEndDevice', () => {
	it('follows the Western year', () => {
		expect(chapterEndDevice(on(2026, 11, 28))).toBeNull();
		expect(chapterEndDevice(on(2026, 11, 29))).toBe('advent');
		expect(chapterEndDevice(on(2026, 12, 25))).toBe('star');
		expect(chapterEndDevice(on(2027, 1, 6))).toBe('star');
		expect(chapterEndDevice(on(2027, 1, 7))).toBeNull();
		expect(chapterEndDevice(on(2027, 2, 10))).toBe('cross'); // Ash Wednesday
		expect(chapterEndDevice(on(2027, 3, 26))).toBe('cross'); // Good Friday
		expect(chapterEndDevice(on(2027, 3, 28))).toBe('lily'); // Easter
		expect(chapterEndDevice(on(2027, 5, 16))).toBe('flame'); // Pentecost
		expect(chapterEndDevice(on(2027, 7, 1))).toBeNull();
	});
	it('keeps Easter by the Orthodox Paschalion', () => {
		expect(chapterEndDevice(on(2027, 3, 28), 'orthodox')).toBe('cross');
		expect(chapterEndDevice(on(2027, 5, 2), 'orthodox')).toBe('lily');
	});
});

describe('logoDevice', () => {
	it('wears a star through Christmastide and a lily in Easter week only', () => {
		expect(logoDevice(on(2026, 12, 24))).toBeNull();
		expect(logoDevice(on(2026, 12, 25))).toBe('star');
		expect(logoDevice(on(2027, 1, 6))).toBe('star');
		expect(logoDevice(on(2027, 1, 7))).toBeNull();
		expect(logoDevice(on(2027, 3, 27))).toBeNull();
		expect(logoDevice(on(2027, 3, 28))).toBe('lily');
		expect(logoDevice(on(2027, 4, 3))).toBe('lily');
		expect(logoDevice(on(2027, 4, 4))).toBeNull();
	});
	it('keeps an Orthodox star until Theophany', () => {
		expect(logoDevice(on(2027, 1, 10), 'orthodox')).toBe('star');
		expect(logoDevice(on(2027, 5, 2), 'orthodox')).toBe('lily');
	});
});
