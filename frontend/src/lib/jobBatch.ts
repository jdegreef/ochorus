/** Batch filing for the translation queue: the settings a "Queue all" press
 *  files with, its batch id, and the POST fields they become. */
import type { JobBatchOptions } from '#lib/library-admin.ts';

/** The settings a batch press files with; `perPr` is remembered per browser. */
export interface BatchSettings {
	perPr: number;
	urgent: boolean;
	note: string;
}

const PER_PR_KEY = 'ochorus.admin.jobs.perPr';
export const DEFAULT_PER_PR = 6;

export function loadPerPr(): number {
	try {
		const n = Number(localStorage.getItem(PER_PR_KEY));
		return Number.isInteger(n) && n >= 1 && n <= 30 ? n : DEFAULT_PER_PR;
	} catch {
		return DEFAULT_PER_PR;
	}
}

export function savePerPr(n: number) {
	try {
		localStorage.setItem(PER_PR_KEY, String(n));
	} catch {
		// Private window or blocked storage: the default comes back next time.
	}
}

/** A batch id: what it's for, plus the minute it was filed, e.g.
 *  `ru-book-202611301742`. Lowercase, digits and hyphens (the API's rule). */
export function batchId(prefix: string, now = new Date()): string {
	const stamp = now.toISOString().slice(0, 16).replace(/\D/g, '');
	const head = prefix
		.toLowerCase()
		.replace(/[^a-z0-9]+/g, '-')
		.replace(/^-+|-+$/g, '')
		.slice(0, 34);
	return `${head || 'batch'}-${stamp}`;
}

/** The POST fields for one job of a batch (`batch` '' = a single job). */
export function jobOptions(s: BatchSettings, batch = ''): JobBatchOptions {
	return {
		priority: s.urgent ? 'urgent' : 'normal',
		...(batch ? { batch, per_pr: s.perPr } : {}),
		...(s.note.trim() ? { note: s.note.trim() } : {})
	};
}
