import { describe, expect, it } from 'vitest';
import { scheduleToServer } from './planScheduleRows';

describe('scheduleToServer', () => {
	it("tells the account the plan's own pace when the reader chose none", () => {
		expect(scheduleToServer({ updatedAt: 1 }, 'new-testament-gospels-woven').reading_days).toBe('weekdays');
		expect(scheduleToServer({ updatedAt: 1, rule: 'daily' }, 'new-testament-gospels-woven').reading_days).toBe('daily');
		expect(scheduleToServer({ updatedAt: 1 }, 'some-other-plan').reading_days).toBe('daily');
	});
});
