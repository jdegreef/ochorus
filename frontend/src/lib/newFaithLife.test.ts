import { beforeEach, describe, expect, it } from 'vitest';
import { NEW_FAITH_LIFE_KEY, READING_DATA_KEYS } from './reading-schema';
import {
	NAME_MAX,
	NOTE_MAX,
	dayOfLife,
	dueMilestone,
	newLife,
	senderFrom,
	senderLink
} from './newFaithLife.svelte';

describe('dayOfLife', () => {
	it('counts the day they believed as Day 1', () => {
		expect(dayOfLife('2026-11-19', new Date(2026, 10, 19, 23, 0))).toBe(1);
		expect(dayOfLife('2026-11-19', new Date(2026, 10, 30, 8, 0))).toBe(12);
		expect(dayOfLife('2025-12-01', new Date(2026, 11, 1))).toBe(366);
	});
	it('is 0 for the future or not a date', () => {
		expect(dayOfLife('2026-12-25', new Date(2026, 11, 1))).toBe(0);
		expect(dayOfLife('soon', new Date(2026, 11, 1))).toBe(0);
	});
});

describe('dueMilestone', () => {
	it('offers the latest milestone reached, once', () => {
		expect(dueMilestone(6, [])).toBeNull();
		expect(dueMilestone(7, [])).toBe(7);
		expect(dueMilestone(40, [])).toBe(30);
		expect(dueMilestone(40, [30])).toBeNull();
		expect(dueMilestone(400, [7, 30, 100])).toBe(365);
	});
});

describe('sender links', () => {
	it('round-trip a name and a note', () => {
		const link = senderLink('https://ochorus.com/new/', { name: 'Sarah', note: 'So glad!' });
		expect(link).toBe('https://ochorus.com/new/?from=Sarah&note=So+glad%21');
		expect(senderFrom(new URL(link).search)).toEqual({ name: 'Sarah', note: 'So glad!' });
	});
	it('need a name, and keep words plain and short', () => {
		expect(senderFrom('?note=hi')).toBeNull();
		expect(senderFrom('?from=%20%20')).toBeNull();
		const s = senderFrom(`?from=${'a'.repeat(99)}&note=one%0Atwo%E2%80%AEthree${'b'.repeat(400)}`)!;
		expect(s.name).toHaveLength(NAME_MAX);
		expect(s.note.length).toBeLessThanOrEqual(NOTE_MAX);
		expect(s.note.startsWith('one two three')).toBe(true);
	});
	it('show markup as text, never as markup', () => {
		expect(senderFrom('?from=%3Cb%3EX%3C/b%3E')!.name).toBe('<b>X</b>');
	});
});

describe('newLife', () => {
	beforeEach(() => localStorage.clear());
	it('keeps the day, the milestones seen and the sender on this device', () => {
		newLife.load();
		newLife.setBorn('2026-11-19');
		newLife.markSeen(7);
		newLife.markSeen(7);
		newLife.setSender({ name: 'Sarah', note: '' });
		newLife.load();
		expect(newLife.state).toEqual({
			born: '2026-11-19',
			seen: [7],
			sender: { name: 'Sarah', note: '' }
		});
		newLife.setBorn(null);
		expect(newLife.state.born).toBeUndefined();
	});
	it('survives a corrupt value', () => {
		localStorage.setItem(NEW_FAITH_LIFE_KEY, '{"born":"yesterday","seen":"x","sender":{"name":3}}');
		newLife.load();
		expect(newLife.state).toEqual({});
	});
	it('is wiped on sign-out with the rest of the reader’s data', () => {
		expect(READING_DATA_KEYS).toContain(NEW_FAITH_LIFE_KEY);
	});
});
