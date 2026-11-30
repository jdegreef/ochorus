import { describe, expect, it } from 'vitest';
import { batchId, jobOptions } from './jobBatch';

describe('batchId', () => {
	it('is the prefix plus the minute, in the API’s alphabet', () => {
		const id = batchId('ru-Level1', new Date('2026-11-30T17:42:09Z'));
		expect(id).toBe('ru-level1-202611301742');
		expect(id).toMatch(/^[a-z0-9][a-z0-9-]{0,47}$/);
	});
	it('keeps a long slug inside 48 characters', () => {
		const id = batchId('a-very-long-book-slug-that-goes-on-and-on-all', new Date());
		expect(id.length).toBeLessThanOrEqual(48);
		expect(id).not.toMatch(/--/);
	});
});

describe('jobOptions', () => {
	const s = { perPr: 6, urgent: false, note: '' };
	it('files a single job with no batch', () => {
		expect(jobOptions(s)).toEqual({ priority: 'normal' });
	});
	it('carries the batch, its size, urgency and a trimmed note', () => {
		expect(jobOptions({ perPr: 4, urgent: true, note: '  Quote OWB. ' }, 'b1')).toEqual({
			priority: 'urgent',
			batch: 'b1',
			per_pr: 4,
			note: 'Quote OWB.'
		});
	});
});
