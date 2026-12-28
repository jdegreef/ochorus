import { beforeEach, describe, expect, it, vi } from 'vitest';

function plausibleScripts(): HTMLScriptElement[] {
	return [...document.querySelectorAll('script[data-domain]')] as HTMLScriptElement[];
}

/**
 * Load a fresh analytics module with the given public env applied. analytics.ts
 * reads env at module-eval, so the modules are reset and `$app/env/public`
 * mocked before it is imported again.
 */
async function loadAnalytics(publicEnv: Record<string, string> = {}) {
	vi.resetModules();
	vi.doMock('$app/env/public', async (original) => ({
		...(await original<object>()),
		...publicEnv
	}));
	return import('./analytics');
}

describe('analytics (Plausible)', () => {
	beforeEach(() => {
		for (const s of plausibleScripts()) s.remove();
	});

	it('is disabled and injects nothing when no domain is configured', async () => {
		const { ANALYTICS_ENABLED, initAnalytics } = await loadAnalytics();
		expect(ANALYTICS_ENABLED).toBe(false);
		initAnalytics();
		expect(plausibleScripts()).toHaveLength(0);
	});

	it('injects the Cloud script with the configured data-domain', async () => {
		const { ANALYTICS_ENABLED, initAnalytics } = await loadAnalytics({
			PUBLIC_PLAUSIBLE_DOMAIN: 'ochorus.com'
		});
		expect(ANALYTICS_ENABLED).toBe(true);
		initAnalytics();
		const scripts = plausibleScripts();
		expect(scripts).toHaveLength(1);
		expect(scripts[0].getAttribute('data-domain')).toBe('ochorus.com');
		expect(scripts[0].src).toBe('https://plausible.io/js/script.js');
		expect(scripts[0].defer).toBe(true);
	});

	it('honours a self-hosted script override', async () => {
		const { initAnalytics } = await loadAnalytics({
			PUBLIC_PLAUSIBLE_DOMAIN: 'ochorus.com',
			PUBLIC_PLAUSIBLE_SRC: 'https://stats.ochorus.com/js/script.js'
		});
		initAnalytics();
		expect(plausibleScripts()[0].src).toBe('https://stats.ochorus.com/js/script.js');
	});

	it('injects at most once across repeated calls', async () => {
		const { initAnalytics } = await loadAnalytics({ PUBLIC_PLAUSIBLE_DOMAIN: 'ochorus.com' });
		initAnalytics();
		initAnalytics();
		initAnalytics();
		expect(plausibleScripts()).toHaveLength(1);
	});

	it('sends at once from a hidden page, which may never paint again', async () => {
		const { track } = await loadAnalytics({ PUBLIC_PLAUSIBLE_DOMAIN: 'ochorus.com' });
		const plausible = vi.fn();
		(window as unknown as { plausible: unknown }).plausible = plausible;
		const visibility = vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden');
		try {
			track('Slow tap', { route: '/books' });
			expect(plausible).toHaveBeenCalledWith('Slow tap', { props: { route: '/books' } });
		} finally {
			visibility.mockRestore();
			delete (window as unknown as { plausible?: unknown }).plausible;
		}
	});
});
