import { localToday } from './streak';
import { describe, expect, it, vi } from 'vitest';
import { monthGrid, parseIsoDay, readsOn, schedulePlan, WEEK_START_FALLBACK, weekStart, planDates, planRule } from './planSchedule';
import { localToday as isoDay } from './streak';
import { buildScheduleICS } from './reminder';

// Mon 5 Oct 2026.
const MON = new Date(2026, 9, 5);

describe('schedulePlan', () => {
	it('puts one day on each reading day from the start', () => {
		const s = schedulePlan([1, 2, 3], MON, 'daily');
		expect(s.map((x) => [x.item, isoDay(x.date)])).toEqual([
			[1, '2026-10-05'],
			[2, '2026-10-06'],
			[3, '2026-10-07']
		]);
	});

	it('skips the days a reader does not read on', () => {
		const fri = new Date(2026, 9, 9);
		expect(schedulePlan([7, 8], fri, 'weekdays').map((x) => isoDay(x.date))).toEqual([
			'2026-10-09',
			'2026-10-12'
		]);
		expect(schedulePlan([7, 8], fri, 'monsat').map((x) => isoDay(x.date))).toEqual([
			'2026-10-09',
			'2026-10-10'
		]);
		// A Sunday start on weekdays begins on Monday.
		expect(isoDay(schedulePlan([1], new Date(2026, 9, 4), 'weekdays')[0].date)).toBe('2026-10-05');
	});

	it('finishes a 96-day plan read daily from 5 Oct on 8 Jan', () => {
		const s = schedulePlan(Array.from({ length: 96 }, (_, i) => i + 1), MON, 'daily');
		expect(isoDay(s[95].date)).toBe('2027-01-08');
	});
});

describe('readsOn / parseIsoDay', () => {
	it('knows the weekday rules', () => {
		const sun = new Date(2026, 9, 4);
		expect([readsOn(sun, 'daily'), readsOn(sun, 'weekdays'), readsOn(sun, 'monsat')]).toEqual([true, false, false]);
	});

	it('round-trips a date and rejects anything else', () => {
		expect(isoDay(parseIsoDay('2026-10-05')!)).toBe('2026-10-05');
		expect(parseIsoDay('2026-02-30')).toBeNull();
		expect(parseIsoDay('')).toBeNull();
	});
});

describe('monthGrid', () => {
	it('lays October 2026 out Monday-first in whole weeks', () => {
		const g = monthGrid(2026, 9);
		expect(g.every((w) => w.length === 7)).toBe(true);
		expect(g[0][0].iso).toBe('2026-09-28'); // Oct 1 is a Thursday
		expect(g.at(-1)!.at(-1)!.iso).toBe('2026-11-01');
	});

	it('starts its weeks on the day it is given (Sunday for en-US)', () => {
		const g = monthGrid(2026, 9, 0);
		expect(g[0][0].iso).toBe('2026-09-27');
		expect(g[0].map((d) => d.date.getDay())).toEqual([0, 1, 2, 3, 4, 5, 6]);
	});
});

describe('weekStart', () => {
	it('is a weekday number, Monday when the locale cannot say', () => {
		expect(weekStart('not a tag!!')).toBe(1);
		expect([0, 1, 6]).toContain(weekStart('en-US'));
	});

	// The site's languages (project.inlang). Where an engine has no Intl week
	// info, the fallback must give what Intl gives where it does.
	const SITE = ['en', 'es', 'sw', 'lg', 'fr', 'pt', 'am', 'ar', 'hi', 'ko', 'uk', 'vi', 'ja', 'ru', 'zh'];

	it('falls back, without Intl week info, to the day Intl would have given', () => {
		const withIntl = Object.fromEntries(SITE.map((l) => [l, weekStart(l)]));
		const RealLocale = Intl.Locale;
		// An engine without week info (Firefox, older WebKit).
		vi.stubGlobal('Intl', { ...Intl, Locale: class { language: string; constructor(tag: string) { this.language = new RealLocale(tag).language; } } });
		try {
			expect(Object.fromEntries(SITE.map((l) => [l, weekStart(l)]))).toEqual(withIntl);
		} finally {
			vi.unstubAllGlobals();
		}
		expect(Object.keys(WEEK_START_FALLBACK).every((l) => SITE.includes(l))).toBe(true);
	});
});

describe('buildScheduleICS', () => {
	it('writes one all-day event per reading with a morning alert', () => {
		const ics = buildScheduleICS(
			[
				{ date: MON, summary: 'Day 1 · Called by Name', url: 'https://ochorus.com/x' },
				{ date: new Date(2026, 9, 6), summary: 'Day 2, Made; to Reflect', url: 'https://ochorus.com/y' }
			],
			'07:30',
			{ now: MON, uidPrefix: 'plan-dotk' }
		);
		expect(ics.match(/BEGIN:VEVENT/g)).toHaveLength(2);
		expect(ics).toContain('DTSTART;VALUE=DATE:20261005');
		expect(ics).not.toContain('DTEND');
		expect(ics).toContain('TRIGGER:PT7H30M');
		expect(ics).toContain(String.raw`SUMMARY:Day 2\, Made\; to Reflect`);
		expect(ics).toContain('UID:plan-dotk-2');
		expect(ics.endsWith('END:VCALENDAR\r\n')).toBe(true);
	});
});

describe('foldLine', () => {
	it('folds past 75 octets without splitting a character', async () => {
		const { foldLine } = await import('./reminder');
		const long = 'SUMMARY:' + 'Día 14 · Where You Go, I’ll Go — Daughters of the King: Three Months with God';
		const folded = foldLine(long);
		const parts = folded.split('\r\n');
		expect(parts.length).toBeGreaterThan(1);
		expect(parts.slice(1).every((p) => p.startsWith(' '))).toBe(true);
		expect(parts.every((p) => new TextEncoder().encode(p).length <= 75)).toBe(true);
		expect(parts.map((p, i) => (i ? p.slice(1) : p)).join('')).toBe(long);
		expect(foldLine('BEGIN:VEVENT')).toBe('BEGIN:VEVENT');
	});
});

describe('googleCalendarUrl', () => {
	it('opens one repeating event at the reminder time for the readings left', async () => {
		const { googleCalendarUrl } = await import('./reminder');
		const url = new URL(
			googleCalendarUrl({
				title: 'Daughters of the King — Ochorus',
				details: 'https://ochorus.com/plans/dotk/',
				start: new Date(2026, 9, 5),
				hhmm: '07:30',
				rule: 'weekdays',
				count: 93,
				ctz: 'America/Vancouver'
			})
		);
		expect(url.origin + url.pathname).toBe('https://calendar.google.com/calendar/render');
		const q = url.searchParams;
		expect(q.get('action')).toBe('TEMPLATE');
		expect(q.get('dates')).toBe('20261005T073000/20261005T074500');
		expect(q.get('recur')).toBe('RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;COUNT=93');
		expect(q.get('ctz')).toBe('America/Vancouver');
		expect(q.get('text')).toBe('Daughters of the King — Ochorus');
	});

	it('repeats daily for an every-day plan', async () => {
		const { googleCalendarUrl } = await import('./reminder');
		const q = new URL(
			googleCalendarUrl({ title: 't', details: 'd', start: new Date(2026, 9, 5), hhmm: '06:00', rule: 'daily', count: 3 })
		).searchParams;
		expect(q.get('recur')).toBe('RRULE:FREQ=DAILY;COUNT=3');
		expect(q.has('ctz')).toBe(false);
	});
});

describe('a plan on its dates', () => {
	const days = Array.from({ length: 10 }, (_, i) => ({ day: i + 1 }));
	const wed = new Date(2026, 11, 2); // Wednesday 2 December 2026
	const iso = (s: { date: Date }[]) => s.map((x) => localToday(x.date));
	it('reads on the pace the plan was written for until the reader chooses', () => {
		expect(planRule('new-testament-gospels-woven')).toBe('weekdays');
		expect(planRule('new-testament-gospels-woven', 'daily')).toBe('daily');
		expect(planRule('new-testament-gospels-woven', 'daily', { rule: 'monsat' })).toBe('monsat');
		expect(planRule('school-of-prayer')).toBe('daily');
	});
	it('runs the unread days from today, skipping the weekend on weekdays', () => {
		const s = planDates(days, { today: wed, started: true, done: new Set([1, 2]), rule: 'weekdays' });
		expect(s[0].item.day).toBe(3);
		expect(iso(s).slice(0, 4)).toEqual(['2026-12-02', '2026-12-03', '2026-12-04', '2026-12-07']);
	});
	it('starts a new plan on the chosen day, and a past choice gives way to today', () => {
		const o = { today: wed, started: false, done: new Set<number>(), rule: 'daily' as const };
		expect(iso(planDates(days, { ...o, start: '2026-12-10' }))[0]).toBe('2026-12-10');
		expect(iso(planDates(days, { ...o, start: '2026-11-01' }))[0]).toBe('2026-12-02');
	});
	it("keeps a group's dates whatever has been read, listing only what is ahead", () => {
		const s = planDates(days, {
			today: wed,
			started: true,
			done: new Set([1, 2, 3, 4, 5, 6]),
			rule: 'daily',
			group: { start: '2026-11-30', rule: 'weekdays' }
		});
		expect(s[0].item.day).toBe(3);
		expect(iso(s)[0]).toBe('2026-12-02');
	});
});
