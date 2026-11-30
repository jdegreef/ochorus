import { describe, expect, it } from 'vitest';
import { countsLedger, heroTitleLines } from './homeHero';

describe('heroTitleLines', () => {
	it('breaks at the first comma', () => {
		expect(heroTitleLines('Classic Christian books, free to read in your language')).toEqual([
			'Classic Christian books,',
			'free to read in your language'
		]);
	});
	it('breaks at an Arabic comma and an ideographic one', () => {
		expect(heroTitleLines('كتب مسيحية كلاسيكية، مجانية للقراءة بلغتك')).toEqual([
			'كتب مسيحية كلاسيكية،',
			'مجانية للقراءة بلغتك'
		]);
		expect(heroTitleLines('キリスト教の古典を、あなたの言語で、無料で')).toEqual([
			'キリスト教の古典を、',
			'あなたの言語で、無料で'
		]);
	});
	it('breaks before a spaced dash, keeping the dash on the second line', () => {
		expect(heroTitleLines('Классические христианские книги — бесплатно и на вашем языке')).toEqual([
			'Классические христианские книги',
			'— бесплатно и на вашем языке'
		]);
	});
	it('keeps a title with no break, or a very short head, whole', () => {
		expect(heroTitleLines('Free classics')).toEqual(['Free classics']);
		expect(heroTitleLines('Yes, read')).toEqual(['Yes, read']);
	});
});

describe('countsLedger', () => {
	const v = { books: '465', sermons: '428', languages: '14' };
	it('cuts the English line into number + word rows', () => {
		expect(countsLedger('{books} books · {sermons} sermons · {languages} languages', v)).toEqual([
			{ n: '465', label: 'books' },
			{ n: '428', label: 'sermons' },
			{ n: '14', label: 'languages' }
		]);
	});
	it('drops the colon of a label that comes first', () => {
		expect(
			countsLedger('Книг: {books} · проповедей: {sermons} · языков: {languages}', v)?.[0]
		).toEqual({
			n: '465',
			label: 'Книг'
		});
	});
	it('gives up where the words wrap the number', () => {
		expect(countsLedger('本{books}冊 · 説教{sermons}編 · {languages}言語', v)).toBeNull();
		expect(countsLedger('책 {books}권 · 설교 {sermons}편 · {languages}개 언어', v)).toBeNull();
	});
});
