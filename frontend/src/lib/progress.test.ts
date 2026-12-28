import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
	isNewGround,
	saveProgress,
	bookProgressReader,
	saveScrollAnchor,
	getProgressRecord,
	markFinished,
	unmarkFinished,
	isFinished,
	offerFinishUnopened,
	removeWork,
	restoreWork,
	getScrollAnchor,
	saveProgressPercent,
	markReached,
	restartWork,
	startsAgain,
	offerRemoveFromContinue,
	resumableProgress
} from './progress';
import { PROGRESS_KEY, furthestOf, isFinishedNow, resumeOrderOf } from './reading-schema';
import { pendingAt } from './removals';
import { undo } from './undo.svelte';

// The account mirror is a no-op in these unit tests — we only assert the local
// cache the reader resumes from.
vi.mock('./readingSync', () => ({
	readingSync: {
		pushProgress: () => {},
		pushActivity: () => {},
		setFinished: () => {},
		removeProgress: () => {}
	}
}));

beforeEach(() => localStorage.clear());

describe('bookmark deep-link resume point (review bug #16)', () => {
	it('records the jumped-to paragraph when the anchor is seeded first', () => {
		// The reader effect now seeds the anchor for ?p=N before saveProgress.
		saveScrollAnchor('humility', 3, 42);
		saveProgress('humility', 3, 'en');
		expect(getProgressRecord('humility')).toMatchObject({ order: 3, paragraph_index: 42 });
	});

	it('reproduces the old loss when no anchor is seeded (paragraph 0)', () => {
		// Arriving on a fresh chapter with no anchor — the pre-fix behaviour.
		saveProgress('humility', 3, 'en');
		expect(getProgressRecord('humility')?.paragraph_index).toBe(0);
	});

	it('keeps the anchor position for the current chapter across a re-save', () => {
		saveScrollAnchor('humility', 3, 42);
		saveProgress('humility', 3, 'en'); // records 42
		saveProgress('humility', 3, 'en'); // a second open must not clobber it
		expect(getProgressRecord('humility')?.paragraph_index).toBe(42);
	});
});

describe('`at` means when the position last changed', () => {
	beforeEach(() => {
		localStorage.clear();
		vi.useFakeTimers();
	});
	afterEach(() => vi.useRealTimers());

	it('a bare re-open of the same spot leaves the record untouched', () => {
		vi.setSystemTime(1_000_000);
		saveProgress('humility', 3, 'en');
		saveScrollAnchor('humility', 3, 12);
		const before = getProgressRecord('humility');
		expect(before).toMatchObject({ order: 3, paragraph_index: 12, at: 1_000_000 });

		vi.setSystemTime(2_000_000);
		saveProgress('humility', 3, 'en'); // opened again, not moved
		saveScrollAnchor('humility', 3, 12); // the restore lands where it was
		expect(getProgressRecord('humility')).toEqual(before);
	});

	it('moving on re-stamps it', () => {
		vi.setSystemTime(1_000_000);
		saveProgress('humility', 3, 'en');
		vi.setSystemTime(2_000_000);
		saveScrollAnchor('humility', 3, 14);
		expect(getProgressRecord('humility')?.at).toBe(2_000_000);
		vi.setSystemTime(3_000_000);
		saveProgress('humility', 4, 'en');
		expect(getProgressRecord('humility')).toMatchObject({ order: 4, at: 3_000_000 });
	});
});

describe('finishing a work', () => {
	it('marks finished, is idempotent, and reports the flip', () => {
		saveProgress('humility', 3, 'en');
		expect(isFinished('humility')).toBe(false);
		expect(markFinished('humility')).toBe(true); // flipped
		expect(isFinished('humility')).toBe(true);
		expect(getProgressRecord('humility')?.finished_at).toBeTypeOf('number');
		expect(markFinished('humility')).toBe(false); // already finished — no-op
	});

	it('does nothing for a work with no progress record', () => {
		expect(markFinished('never-opened')).toBe(false);
		expect(getProgressRecord('never-opened')).toBeNull();
	});

	it('reopening one chapter of a finished work (a peek) does NOT un-finish it', () => {
		saveProgress('humility', 34, 'en');
		markFinished('humility');
		// Reopen at another chapter and move — position advances, finish stays.
		saveProgress('humility', 2, 'en');
		saveScrollAnchor('humility', 2, 5);
		expect(getProgressRecord('humility')).toMatchObject({ order: 2, paragraph_index: 5 });
		expect(isFinished('humility')).toBe(true);
	});

	it('× takes a work out of Continue reading without finishing it, until it is read again', () => {
		vi.useFakeTimers();
		vi.setSystemTime(1_000_000);
		saveProgress('humility', 3, 'en');
		saveProgress('grace', 2, 'en');
		offerRemoveFromContinue('humility');
		expect(isFinished('humility')).toBe(false);
		expect(getProgressRecord('humility')).toMatchObject({ order: 3 });
		expect(resumableProgress().map((p) => p.slug)).toEqual(['grace']);
		// Undo puts it back.
		undo.act();
		const slugs = resumableProgress().map((p) => p.slug);
		expect(slugs.sort()).toEqual(['grace', 'humility']);
		// Removed again, then opened again later: back in the list.
		offerRemoveFromContinue('humility');
		vi.setSystemTime(Date.now() + 60_000);
		saveProgress('humility', 4, 'en');
		expect(resumableProgress().map((p) => p.slug)).toContain('humility');
		vi.useRealTimers();
	});

	it('un-finishing clears the stamp', () => {
		saveProgress('humility', 3, 'en');
		markFinished('humility');
		unmarkFinished('humility');
		expect(isFinished('humility')).toBe(false);
		expect(getProgressRecord('humility')?.finished_at).toBeNull();
	});

	it('namespaces by kind — finishing a sermon leaves a same-slug book alone', () => {
		saveProgress('humility', 3, 'en', 'book');
		saveProgress('humility', 1, 'en', 'sermon');
		markFinished('humility', 'sermon');
		expect(isFinished('humility', 'sermon')).toBe(true);
		expect(isFinished('humility', 'book')).toBe(false);
	});
});

describe('starting a finished book again (a reread)', () => {
	beforeEach(() => {
		localStorage.clear();
		vi.useFakeTimers();
	});
	afterEach(() => vi.useRealTimers());

	/** Mark: read to chapter 16 and finished at t=1000. */
	function finishMark() {
		vi.setSystemTime(500);
		saveProgress('mark', 16, 'en');
		vi.setSystemTime(1_000);
		markFinished('mark');
	}

	it('reading on from a chapter opened after the finish restarts it', () => {
		finishMark();
		vi.setSystemTime(2_000);
		saveProgress('mark', 1, 'en'); // a peek so far
		expect(isFinished('mark')).toBe(true);
		vi.setSystemTime(3_000);
		saveProgress('mark', 2, 'en'); // reading on: a reread
		const rec = getProgressRecord('mark')!;
		expect(isFinished('mark')).toBe(false);
		expect(rec).toMatchObject({ order: 2, finished_at: 1_000, restarted_at: 3_000 });
		// A new read-through: its furthest is where it is, not chapter 16.
		expect(furthestOf(rec)).toBe(2);
		expect(resumeOrderOf(rec)).toBe(2);
		expect(bookProgressReader()('mark')).toEqual({ started: true, finished: false });
	});

	it('a look-up of any one chapter, or jumping about, leaves it finished', () => {
		finishMark();
		vi.setSystemTime(2_000);
		saveProgress('mark', 9, 'en');
		vi.setSystemTime(3_000);
		saveProgress('mark', 4, 'en');
		vi.setSystemTime(4_000);
		saveProgress('mark', 12, 'en');
		expect(isFinished('mark')).toBe(true);
		expect(getProgressRecord('mark')?.restarted_at).toBeUndefined();
	});

	it('the chapter after one opened BEFORE the finish is not a restart', () => {
		vi.setSystemTime(500);
		saveProgress('mark', 3, 'en');
		vi.setSystemTime(1_000);
		markFinished('mark'); // marked done at chapter 3
		expect(startsAgain(getProgressRecord('mark')!, 4)).toBe(false);
	});

	it('finishing the reread records it beside the first completion', () => {
		finishMark();
		vi.setSystemTime(2_000);
		saveProgress('mark', 1, 'en');
		vi.setSystemTime(3_000);
		saveProgress('mark', 2, 'en');
		vi.setSystemTime(9_000);
		expect(markFinished('mark')).toBe(true);
		expect(getProgressRecord('mark')).toMatchObject({ finished_at: 1_000, last_finished_at: 9_000 });
		expect(isFinished('mark')).toBe(true);
		// Undo goes back to rereading; the first completion stands.
		unmarkFinished('mark');
		expect(isFinished('mark')).toBe(false);
		expect(getProgressRecord('mark')).toMatchObject({ finished_at: 1_000, last_finished_at: null });
	});

	it('"Read again" restarts at once, from the chapter it opens', () => {
		finishMark();
		vi.setSystemTime(2_000);
		restartWork('mark', 1);
		const rec = getProgressRecord('mark')!;
		expect(rec).toMatchObject({ order: 1, paragraph_index: 0, furthest: 1, restarted_at: 2_000, finished_at: 1_000 });
		expect(isFinishedNow(rec)).toBe(false);
		// Opening that chapter is then not news.
		saveProgress('mark', 1, 'en');
		expect(getProgressRecord('mark')?.at).toBe(2_000);
	});

	it('a reread restarted on a device whose clock runs ahead can still be finished here', () => {
		finishMark();
		vi.setSystemTime(50_000); // the fast device's "Read again"…
		restartWork('mark', 1);
		vi.setSystemTime(10_000); // …synced to this one, whose clock is behind it
		expect(markFinished('mark')).toBe(true);
		const rec = getProgressRecord('mark')!;
		// The finish lands just after the restart, not before it at "now".
		expect(rec.last_finished_at).toBe(50_001);
		expect(isFinishedNow(rec)).toBe(true);
	});

	it('a finish from a device whose clock runs ahead can still be restarted here', () => {
		vi.setSystemTime(500);
		saveProgress('mark', 16, 'en');
		vi.setSystemTime(50_000); // finished where the clock is ahead…
		markFinished('mark');
		vi.setSystemTime(10_000); // …and read again here
		restartWork('mark', 1);
		const rec = getProgressRecord('mark')!;
		expect(rec.restarted_at).toBe(50_001);
		expect(isFinishedNow(rec)).toBe(false);
	});

	it('a first finish after a fast-clock restart lands after it too', () => {
		vi.setSystemTime(500);
		saveProgress('mark', 16, 'en');
		const map = JSON.parse(localStorage.getItem(PROGRESS_KEY) ?? '{}');
		const key = Object.keys(map)[0];
		map[key].restarted_at = 50_000; // restarted, never finished (another device)
		localStorage.setItem(PROGRESS_KEY, JSON.stringify(map));
		vi.setSystemTime(10_000);
		expect(markFinished('mark')).toBe(true);
		const rec = getProgressRecord('mark')!;
		expect(rec.finished_at).toBe(50_001);
		expect(isFinishedNow(rec)).toBe(true);
	});

	it('"Read again" is a no-op for a book not finished now', () => {
		vi.setSystemTime(500);
		saveProgress('mark', 5, 'en');
		restartWork('mark', 1);
		expect(getProgressRecord('mark')).toMatchObject({ order: 5 });
		expect(getProgressRecord('mark')?.restarted_at).toBeUndefined();
	});
});

describe('finishing a book never opened here (the Bookshelf "already read")', () => {
	it('shelves it as finished at its last chapter, and Undo removes every trace', () => {
		offerFinishUnopened('humility', 12, 'en');
		expect(getProgressRecord('humility')).toMatchObject({ order: 12, paragraph_index: 0 });
		expect(isFinished('humility')).toBe(true);
		undo.act();
		expect(getProgressRecord('humility')).toBeNull();
	});

	it('defers to the ordinary finish for a book that has a position', () => {
		saveProgress('humility', 3, 'en');
		offerFinishUnopened('humility', 12, 'en');
		expect(getProgressRecord('humility')).toMatchObject({ order: 3 });
		expect(isFinished('humility')).toBe(true);
	});
});

describe('removing a work from the shelf', () => {
	it('drops the position, remembers the removal, and Undo restores it newer', () => {
		saveProgress('humility', 3, 'en');
		markFinished('humility');
		const before = getProgressRecord('humility')!;
		const rec = removeWork('humility');
		expect(getProgressRecord('humility')).toBeNull();
		expect(pendingAt('progress', 'book', 'humility')).toBeTypeOf('number');

		restoreWork('humility', rec!);
		const back = getProgressRecord('humility')!;
		expect(back).toMatchObject({ order: 3, finished_at: before.finished_at });
		expect(back.at).toBeGreaterThanOrEqual(before.at);
		expect(pendingAt('progress', 'book', 'humility')).toBeNull();
	});

	it('is a no-op for a work with no position', () => {
		expect(removeWork('never-opened')).toBeNull();
		expect(pendingAt('progress', 'book', 'never-opened')).toBeNull();
	});
});

describe('bookProgressReader', () => {
	it('answers started / finished for many books from one read', () => {
		saveProgress('a', 3);
		saveProgress('b', 1);
		markFinished('b');
		const of = bookProgressReader();
		expect(of('a')).toEqual({ started: true, finished: false });
		expect(of('b')).toEqual({ started: true, finished: true });
		expect(of('c')).toEqual({ started: false, finished: false });
	});
});

describe('a place belongs to the language it was read in (review bug #18)', () => {
	it('does not apply an English paragraph to the Spanish edition', () => {
		saveScrollAnchor('humility', 3, 42, 'book', 'en');
		saveProgress('humility', 3, 'en');
		expect(getProgressRecord('humility')?.paragraph_index).toBe(42);
		// The reader switches the site to Spanish and opens the same chapter.
		saveProgress('humility', 3, 'es');
		expect(getProgressRecord('humility')).toMatchObject({ language: 'es', paragraph_index: 0 });
		expect(getScrollAnchor('humility', 3, 'book', 'es')).toBeNull();
		expect(getScrollAnchor('humility', 3, 'book', 'en')).toBe(42);
	});

	it('carries a place across the Original / Modern English switch', () => {
		saveScrollAnchor('humility', 3, 42, 'book', 'en-modern');
		expect(getScrollAnchor('humility', 3, 'book', 'en')).toBe(42);
	});

	it('still restores an anchor saved before anchors were tagged', () => {
		localStorage.setItem('ochorus:anchors', JSON.stringify({ 'humility:3': 17 }));
		expect(getScrollAnchor('humility', 3, 'book', 'es')).toBe(17);
	});
});

describe('the stored book percent (review bug #15)', () => {
	it('is kept on the record while it names the same chapter', () => {
		saveProgress('humility', 3, 'en');
		saveProgressPercent('humility', 3, 41.6);
		expect(getProgressRecord('humility')?.pct).toBe(42);
		// A figure for another chapter describes nothing here.
		saveProgressPercent('humility', 4, 60);
		expect(getProgressRecord('humility')?.pct).toBe(42);
	});

	it('is dropped when the place moves to another chapter', () => {
		saveProgress('humility', 3, 'en');
		saveProgressPercent('humility', 3, 42);
		saveProgress('humility', 4, 'en');
		expect(getProgressRecord('humility')?.pct).toBeUndefined();
	});
});

describe('the furthest chapter reached (review bug #14)', () => {
	it('moves on when the reader opens the next chapter', () => {
		saveProgress('humility', 1, 'en');
		saveProgress('humility', 2, 'en');
		saveProgress('humility', 3, 'en');
		expect(getProgressRecord('humility')).toMatchObject({ order: 3, furthest: 3 });
	});

	it('does not count a peek ahead, and Continue comes back from it', () => {
		saveProgress('humility', 3, 'en');
		saveProgress('humility', 20, 'en'); // from the contents, or a search hit
		const rec = getProgressRecord('humility')!;
		expect(rec).toMatchObject({ order: 20, furthest: 3 });
		expect(resumeOrderOf(rec)).toBe(3);
	});

	it('counts a jumped-to chapter once it is read to its end', () => {
		saveProgress('humility', 3, 'en');
		saveProgress('humility', 20, 'en');
		markReached('humility', 20);
		const rec = getProgressRecord('humility')!;
		expect(rec.furthest).toBe(20);
		expect(resumeOrderOf(rec)).toBe(20);
	});

	it('going back to reread keeps the furthest', () => {
		saveProgress('humility', 5, 'en');
		saveProgress('humility', 2, 'en');
		expect(getProgressRecord('humility')).toMatchObject({ order: 2, furthest: 5 });
		expect(resumeOrderOf(getProgressRecord('humility')!)).toBe(2);
	});

	it('reads a record from before the field as reached where it stands', () => {
		localStorage.setItem(
			'ochorus:progress',
			JSON.stringify({ humility: { order: 7, paragraph_index: 0, language: 'en', at: 1 } })
		);
		saveProgress('humility', 8, 'en'); // the next chapter: reading on
		expect(getProgressRecord('humility')?.furthest).toBe(8);
	});

	it('stores no percent while peeking past the furthest', () => {
		saveProgress('humility', 3, 'en');
		saveProgress('humility', 20, 'en');
		saveProgressPercent('humility', 20, 90);
		expect(getProgressRecord('humility')?.pct).toBeUndefined();
	});
});

describe('new ground: a chapter past the furthest reached', () => {
	it('is any chapter of a work with no place yet', () => {
		expect(isNewGround(null, 1)).toBe(true);
		expect(isNewGround(null, 7)).toBe(true);
	});

	it('is a chapter past the furthest, never the furthest or one behind it', () => {
		const rec = { order: 3, furthest: 5 };
		expect(isNewGround(rec, 6)).toBe(true);
		expect(isNewGround(rec, 5)).toBe(false);
		expect(isNewGround(rec, 2)).toBe(false);
		// A record from before `furthest` existed reads its order as the furthest.
		expect(isNewGround({ order: 4 }, 4)).toBe(false);
		expect(isNewGround({ order: 4 }, 5)).toBe(true);
	});

	it('is not the chapter the reader’s place is in, even one peeked ahead to', () => {
		// Opened chapter 9 from the contents and read on: the place is there,
		// `furthest` is still 5. Continuing there is a return.
		expect(isNewGround({ order: 9, furthest: 5 }, 9)).toBe(false);
		expect(isNewGround({ order: 9, furthest: 5 }, 10)).toBe(true);
	});
});
