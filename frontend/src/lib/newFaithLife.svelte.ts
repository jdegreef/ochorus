import { browser } from '$app/environment';
import { readJSON, writeJSON } from './persisted';
import { NEW_FAITH_LIFE_KEY } from './reading-schema';

/**
 * New to the Faith's personal touches (/new/), kept on this device only and
 * wiped on sign-out with the reader's other data:
 *
 *  - the day they believed, if they choose to say it, which turns the page's
 *    welcome into "Day 12 of your new life";
 *  - the milestones (Day 7, 30, 100, a year) already celebrated, so each
 *    card is offered once;
 *  - who sent them the page, from a link a friend made (`?from=…&note=…`),
 *    so the page can greet them with that friend's note and a milestone card
 *    can be sent back to them.
 *
 * Like the first-week steps it never counts a missed day: a date and a
 * number, never a streak.
 */

export const MILESTONES = [7, 30, 100, 365] as const;
export type Milestone = (typeof MILESTONES)[number];

/** The longest name and note a sender link carries (and the page shows). */
export const NAME_MAX = 40;
export const NOTE_MAX = 200;

export interface Sender {
	name: string;
	note: string;
}

export interface LifeState {
	/** The day they believed, `YYYY-MM-DD`, in their own calendar. */
	born?: string;
	/** Milestones already celebrated. */
	seen?: number[];
	sender?: Sender;
}

const DATE = /^\d{4}-\d{2}-\d{2}$/;

/** A local date as `YYYY-MM-DD`. */
export const isoDay = (d: Date): string =>
	`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

/** Which day of their new life `today` is: the day they believed is Day 1.
 *  0 for a date in the future or one that isn't a date. */
export function dayOfLife(born: string, today: Date): number {
	if (!DATE.test(born)) return 0;
	const [y, m, d] = born.split('-').map(Number);
	// Whole calendar days, by UTC midnights, so a clock change can't make one.
	const from = Date.UTC(y, m - 1, d);
	const to = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
	const days = Math.round((to - from) / 86_400_000);
	return days >= 0 ? days + 1 : 0;
}

/** The milestone to celebrate now: the latest one reached and not yet seen
 *  (a reader who first sets a date a month in sees Day 30, not Day 7 too). */
export function dueMilestone(day: number, seen: readonly number[]): Milestone | null {
	const reached = MILESTONES.filter((m) => day >= m);
	const latest = reached.at(-1);
	return latest && !seen.includes(latest) ? latest : null;
}

/** A sender's words, made safe to keep and show as plain text: no control
 *  characters, spaces collapsed, cut to length. */
const clean = (s: string, max: number) =>
	s
		.replace(/[\u0000-\u001f\u007f-\u009f​-‏‪-‮⁦-⁩]/g, ' ')
		.replace(/\s+/g, ' ')
		.trim()
		.slice(0, max)
		.trim();

/** The sender in a link's query (`?from=Sarah&note=…`), or null. */
export function senderFrom(search: string): Sender | null {
	const q = new URLSearchParams(search);
	const name = clean(q.get('from') ?? '', NAME_MAX);
	if (!name) return null;
	return { name, note: clean(q.get('note') ?? '', NOTE_MAX) };
}

/** The page's address carrying a sender's name and note. */
export function senderLink(pageUrl: string, sender: Sender): string {
	const url = new URL(pageUrl);
	url.searchParams.set('from', clean(sender.name, NAME_MAX));
	const note = clean(sender.note, NOTE_MAX);
	if (note) url.searchParams.set('note', note);
	return url.toString();
}

function read(): LifeState {
	const v = readJSON<unknown>(NEW_FAITH_LIFE_KEY, {});
	if (!v || typeof v !== 'object') return {};
	const o = v as Record<string, unknown>;
	const out: LifeState = {};
	if (typeof o.born === 'string' && DATE.test(o.born)) out.born = o.born;
	if (Array.isArray(o.seen)) out.seen = o.seen.filter((n): n is number => typeof n === 'number');
	const s = o.sender as Record<string, unknown> | undefined;
	if (s && typeof s.name === 'string' && s.name.trim())
		out.sender = {
			name: clean(s.name, NAME_MAX),
			note: typeof s.note === 'string' ? clean(s.note, NOTE_MAX) : ''
		};
	return out;
}

class NewLife {
	state = $state<LifeState>({});

	constructor() {
		if (browser) window.addEventListener('ochorus:sync', () => (this.state = read()));
	}

	/** Read the device's copy; call in `onMount`. */
	load() {
		this.state = read();
	}

	#write(next: LifeState) {
		this.state = next;
		writeJSON(NEW_FAITH_LIFE_KEY, next);
	}

	setBorn(day: string | null) {
		const { born: _old, ...rest } = read();
		this.#write(day && DATE.test(day) ? { ...rest, born: day } : rest);
	}

	markSeen(m: number) {
		const now = read();
		this.#write({ ...now, seen: [...new Set([...(now.seen ?? []), m])] });
	}

	/** Keep who sent the page; a later link from someone else replaces it. */
	setSender(sender: Sender) {
		this.#write({ ...read(), sender });
	}
}

export const newLife = new NewLife();
