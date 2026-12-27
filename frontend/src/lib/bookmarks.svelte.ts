import { browser } from '$app/environment';
import {
	BOOKMARKS_KEY,
	parseWorkSlugKey,
	workSlugKey,
	type Bookmark,
	type BookmarksStore,
	type WorkKind
} from './reading-schema';
import { readJSON, writeJSON } from './persisted';
import { readingSync } from './readingSync';
import { undo } from './undo.svelte';
import { addPending, bookmarkTarget, clearPending } from './removals';
import { cutText } from './strings';

/**
 * Explicit bookmarks — places the reader saved on purpose (a paragraph within a
 * work), distinct from the single auto-saved resume point (`progress.ts`) and
 * from text-range highlights (`marks.svelte.ts`). localStorage is the offline
 * source of truth; each change mirrors to the account via `readingSync` (a live
 * PUT to save, DELETE to remove), the same add/remove sync Favorites use.
 *
 * Keyed by `workSlugKey`, so all three long-form kinds can be bookmarked. Books
 * stay under their bare slug, which is what keeps every bookmark saved before
 * this change exactly where it was — the same compatibility rule marks and
 * progress already follow. A sermon and a book may legitimately share a slug,
 * and before the prefix they would have shared a bookmark list.
 *
 * A sermon or biography is a single document: its `order` is always 1
 * (SERMON_CHAPTER_ORDER / BIO_CHAPTER_ORDER), so `p` alone locates the spot.
 */

const readAll = (): BookmarksStore => readJSON<BookmarksStore>(BOOKMARKS_KEY, {});
const writeAll = (store: BookmarksStore) => writeJSON(BOOKMARKS_KEY, store);

/** Reading order within a work. Exported: the notebook sorts its own copies. */
export const byPosition = (a: Bookmark, b: Bookmark) => a.order - b.order || a.p - b.p;

/** A bookmark's display snippet: the opening of its paragraph's visible text. */
export function snippetOf(el: HTMLElement | undefined): string {
	return cutText((el?.innerText ?? '').trim().replace(/\s+/g, ' '), 90);
}

class Bookmarks {
	/** Reactive bookmarks of the currently open work, in reading order. */
	list = $state<Bookmark[]>([]);
	#key = '';
	#kind: WorkKind = 'book';
	#slug = '';

	constructor() {
		// After a sign-in merge / cross-tab write overwrites the cache, re-read so
		// the open work reflects the synced set (same signal marks/favorites use).
		if (browser) window.addEventListener('ochorus:sync', () => this.refresh());
	}

	load(kind: WorkKind, slug: string) {
		// Another work (not a re-load of this one — the contents drawer re-loads
		// on every open) makes a pending Undo meaningless.
		const key = workSlugKey(kind, slug);
		if (key !== this.#key) undo.dismiss();
		this.#kind = kind;
		this.#slug = slug;
		this.#key = key;
		this.#hydrate();
	}

	#hydrate() {
		this.list = [...(readAll()[this.#key] ?? [])].sort(byPosition);
	}

	/** Re-read after the cache was replaced underneath us (e.g. sign-in sync). */
	refresh() {
		if (this.#key) this.#hydrate();
	}

	/** Identity of the work currently loaded — lets a deferred action (an Undo)
	 *  check the store hasn't moved on before writing into it. */
	get key(): string {
		return this.#key;
	}

	#persist() {
		const store = readAll();
		if (this.list.length === 0) delete store[this.#key];
		else store[this.#key] = this.list;
		writeAll(store);
	}

	find(order: number, p: number): Bookmark | undefined {
		return this.list.find((b) => b.order === order && b.p === p);
	}

	has(order: number, p: number): boolean {
		return this.find(order, p) !== undefined;
	}

	/**
	 * The bookmark for "this spot" when the reader is at paragraph `p`: one on
	 * it, else the nearest within `reach` paragraphs. The top-of-screen paragraph
	 * moves as the reader nudges the page, so an exact match lit the toggle only
	 * on the very paragraph saved — a line's scroll later it read as unset, and a
	 * tap added a second bookmark beside the first instead of removing it.
	 */
	near(order: number, p: number, reach = 2): Bookmark | undefined {
		let best: Bookmark | undefined;
		for (const b of this.list) {
			if (b.order !== order || Math.abs(b.p - p) > reach) continue;
			if (!best || Math.abs(b.p - p) < Math.abs(best.p - p)) best = b;
		}
		return best;
	}

	/**
	 * The reader's Bookmark button: remove the bookmark for "this spot" (see
	 * `near`) if there is one, else save paragraph `p`. `el` is that paragraph,
	 * for the snippet. Returns true if a bookmark now exists here.
	 */
	toggleNear(order: number, p: number, el: HTMLElement | undefined, title: string): boolean {
		const nearby = this.near(order, p);
		if (nearby) {
			this.remove(nearby.id);
			return false;
		}
		return this.toggle(order, p, snippetOf(el), title);
	}

	/** Add or remove a bookmark at (order, p). Returns true if it now exists. */
	toggle(order: number, p: number, snippet: string, title: string): boolean {
		const existing = this.find(order, p);
		if (existing) {
			this.remove(existing.id);
			return false;
		}
		const bm: Bookmark = {
			id: `${Date.now().toString(36)}:${order}:${p}`,
			order,
			p,
			snippet,
			title,
			at: Date.now()
		};
		this.list = [...this.list, bm].sort(byPosition);
		this.#persist();
		// Re-saving a spot lifts any removal of it still waiting for the account.
		clearPending('bookmark', this.#kind, bookmarkTarget(this.#slug, order, p));
		readingSync.pushBookmark(this.#kind, this.#slug, bm);
		return true;
	}

	remove(id: string) {
		const bm = this.list.find((b) => b.id === id);
		this.list = this.list.filter((b) => b.id !== id);
		this.#persist();
		if (!bm) return;
		// Remembered until the account confirms it, so another device's copy
		// can't merge it back (removals.ts) — the same as un-hearting.
		addPending('bookmark', this.#kind, bookmarkTarget(this.#slug, bm.order, bm.p));
		readingSync.removeBookmark(this.#kind, this.#slug, bm.order, bm.p);
	}

	/** Every bookmark across every work, for the notebook. */
	all(): (Bookmark & { kind: WorkKind; slug: string })[] {
		const store = readAll();
		return Object.entries(store).flatMap(([key, list]) => {
			const { kind, slug } = parseWorkSlugKey(key);
			return list.map((b) => ({ ...b, kind, slug }));
		});
	}
}

export const bookmarks = new Bookmarks();
