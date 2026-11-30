import { describe, expect, it } from 'vitest';
import { candleOf, lentDay, wreathCandles } from './seasonMarks';

const on = (y: number, m: number, d: number) => new Date(y, m - 1, d);

describe('wreathCandles', () => {
	it('lights one more candle each Sunday of Advent 2026', () => {
		expect(wreathCandles(on(2026, 11, 28))).toBe(0);
		expect(wreathCandles(on(2026, 11, 29))).toBe(1);
		expect(wreathCandles(on(2026, 12, 5))).toBe(1);
		expect(wreathCandles(on(2026, 12, 6))).toBe(2);
		expect(wreathCandles(on(2026, 12, 13))).toBe(3); // Gaudete: the rose candle
		expect(wreathCandles(on(2026, 12, 20))).toBe(4);
		expect(wreathCandles(on(2026, 12, 24))).toBe(4);
		expect(wreathCandles(on(2026, 12, 25))).toBe(5);
		expect(wreathCandles(on(2027, 1, 5))).toBe(5);
		expect(wreathCandles(on(2027, 1, 6))).toBe(0);
	});

	it('stays unlit outside the Western calendar', () => {
		expect(wreathCandles(on(2026, 12, 6), 'orthodox')).toBe(0);
		expect(wreathCandles(on(2026, 12, 6), 'ukrainian')).toBe(0);
	});

	it('names the newest candle', () => {
		expect(candleOf(0)).toBeNull();
		expect(candleOf(1)).toBe('hope');
		expect(candleOf(3)).toBe('joy');
		expect(candleOf(5)).toBe('christ');
	});
});

describe('lentDay', () => {
	it('counts the forty days of Lent 2027, without the Sundays', () => {
		expect(lentDay(on(2027, 2, 9))).toBeNull();
		expect(lentDay(on(2027, 2, 10))).toBe(1); // Ash Wednesday
		expect(lentDay(on(2027, 2, 13))).toBe(4);
		expect(lentDay(on(2027, 2, 14))).toBe(4); // a Sunday keeps Saturday's count
		expect(lentDay(on(2027, 3, 26))).toBe(39); // Good Friday
		expect(lentDay(on(2027, 3, 27))).toBe(40); // Holy Saturday
		expect(lentDay(on(2027, 3, 28))).toBeNull();
	});

	it('follows the Orthodox Easter', () => {
		expect(lentDay(on(2027, 3, 27), 'orthodox')).toBe(10);
		expect(lentDay(on(2027, 5, 1), 'orthodox')).toBe(40);
	});
});
