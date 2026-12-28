import { m } from '#lib/paraglide/messages.js';
import type { OfflineBook } from './offlineList';

/** Chapters this device holds of an incomplete download. */
export const savedChapters = (b: OfflineBook): number =>
	Math.max(0, b.chapterCount - (b.missing ?? 0));

/** "12 of 20 chapters saved" — an incomplete download, said as one. */
export const partialLabel = (b: OfflineBook): string =>
	m.offline_partial({ done: savedChapters(b), total: b.chapterCount });
