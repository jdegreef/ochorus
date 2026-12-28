import { flushSync, mount, tick, unmount } from 'svelte';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { EmailPreferences } from '#lib/library-public.ts';

/**
 * The shared email-preference controls (token page and Settings → Email):
 * loads through whatever it is given, saves through it, and under "Plan
 * reminders" names the plans that send them when the state carries any.
 */
const { default: EmailPreferencesPanel } = await import('./EmailPreferencesPanel.svelte');

const base: EmailPreferences = {
	streams: [{ key: 'plan_reminders', label: 'Plan reminders', description: '', enabled: true }],
	locales: [],
	email_locale: '',
	unsubscribed_all: false,
	suppressed: false
};

let target: HTMLElement;
let component: ReturnType<typeof mount> | null = null;

async function render(state: EmailPreferences, save = vi.fn().mockResolvedValue(state)) {
	component = mount(EmailPreferencesPanel, {
		target,
		props: { load: () => Promise.resolve(state), save }
	});
	await tick();
	await Promise.resolve();
	flushSync();
	return save;
}

beforeEach(() => {
	target = document.body.appendChild(document.createElement('div'));
});
afterEach(() => {
	if (component) unmount(component);
	component = null;
	target.remove();
});

describe('EmailPreferencesPanel', () => {
	it('lists the plans that send reminders, linked to their pages', async () => {
		await render({
			...base,
			plans: [{ slug: 'psalms', title: 'Psalms in a Month', remind_at: '07:00' }]
		});
		const list = target.querySelector('[data-testid=reminder-plans]')!;
		const link = list.querySelector('a')!;
		expect(link.textContent).toBe('Psalms in a Month');
		expect(link.getAttribute('href')).toContain('/plans/psalms/');
	});

	it('hides the plan list while plan reminders are off', async () => {
		await render({
			...base,
			streams: [{ ...base.streams[0], enabled: false }],
			plans: [{ slug: 'psalms', title: 'Psalms in a Month', remind_at: '07:00' }]
		});
		expect(target.querySelector('[data-testid=reminder-plans]')).toBeNull();
	});

	it('shows no plan list without plans (the token page)', async () => {
		await render(base);
		expect(target.querySelector('[data-testid=reminder-plans]')).toBeNull();
	});

	it('a switch saves through the given save', async () => {
		const save = await render(base);
		target.querySelector<HTMLButtonElement>('button[role=switch]')!.click();
		expect(save).toHaveBeenCalledWith({ streams: { plan_reminders: false } });
	});
});
