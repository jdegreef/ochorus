import { flushSync, mount, tick, unmount } from 'svelte';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { EmailPreferences } from '$lib/library-public';

/**
 * The note under a plan's "Email me" switch when the reader's email settings
 * will stop the reminder: address blocked, all email off, or plan reminders
 * off (with a one-tap fix). Silent when nothing blocks it, or when the
 * settings can't be read.
 */
const api = vi.hoisted(() => ({
	getMyEmailPreferences: vi.fn(),
	saveMyEmailPreferences: vi.fn()
}));
vi.mock('$lib/library-public', () => api);

const { default: PlanEmailBlockedNote } = await import('./PlanEmailBlockedNote.svelte');

function prefs(over: Partial<EmailPreferences> = {}, planReminders = true): EmailPreferences {
	return {
		streams: [
			{ key: 'onboarding', label: 'Onboarding', description: '', enabled: true },
			{ key: 'plan_reminders', label: 'Plan reminders', description: '', enabled: planReminders }
		],
		locales: [],
		email_locale: '',
		unsubscribed_all: false,
		suppressed: false,
		...over
	};
}

let target: HTMLElement;
let component: ReturnType<typeof mount> | null = null;

async function render() {
	component = mount(PlanEmailBlockedNote, { target });
	// onMount's fetch, then the state it sets.
	await tick();
	await Promise.resolve();
	flushSync();
}
const note = () => target.querySelector('[data-testid=plan-email-blocked]');

beforeEach(() => {
	api.getMyEmailPreferences.mockReset();
	api.saveMyEmailPreferences.mockReset();
	target = document.body.appendChild(document.createElement('div'));
});
afterEach(() => {
	if (component) unmount(component);
	component = null;
	target.remove();
});

describe('PlanEmailBlockedNote', () => {
	it('says nothing when reminders can arrive', async () => {
		api.getMyEmailPreferences.mockResolvedValue(prefs());
		await render();
		expect(note()).toBeNull();
	});

	it('says nothing when the settings cannot be read', async () => {
		api.getMyEmailPreferences.mockRejectedValue(new Error('offline'));
		await render();
		expect(note()).toBeNull();
	});

	it('plan reminders off: offers to turn them back on, and hides once on', async () => {
		api.getMyEmailPreferences.mockResolvedValue(prefs({}, false));
		api.saveMyEmailPreferences.mockResolvedValue(prefs());
		await render();
		const button = note()!.querySelector('button')!;
		expect(button).not.toBeNull();
		button.click();
		await tick();
		await Promise.resolve();
		flushSync();
		expect(api.saveMyEmailPreferences).toHaveBeenCalledWith({ streams: { plan_reminders: true } });
		expect(note()).toBeNull();
	});

	it('all email off: links to Settings → Email, with no button', async () => {
		api.getMyEmailPreferences.mockResolvedValue(prefs({ unsubscribed_all: true }));
		await render();
		expect(note()!.querySelector('a')!.getAttribute('href')).toContain('section=email');
		expect(note()!.querySelector('button')).toBeNull();
	});

	it('address blocked: explains, and offers nothing to press', async () => {
		api.getMyEmailPreferences.mockResolvedValue(
			prefs({ suppressed: true, unsubscribed_all: true })
		);
		await render();
		expect(note()).not.toBeNull();
		expect(note()!.querySelector('a, button')).toBeNull();
	});
});
