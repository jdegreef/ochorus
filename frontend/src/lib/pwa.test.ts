import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('$app/environment', () => ({
	browser: true,
	dev: false,
	building: false,
	version: 'test'
}));
vi.mock('$app/stores', async () => {
	const { readable } = await import('svelte/store');
	return { page: readable({ route: { id: '/books' } }) };
});

/**
 * The service worker claims its clients when it activates, so a page no worker
 * controlled (a first-ever visit) gets a `controllerchange` once the install
 * finishes. That must not reload the page: it already runs this build. Only a
 * worker that REPLACES one (an update) reloads, so the fresh assets are used.
 */
class FakeContainer extends EventTarget {
	controller: object | null;
	constructor(controller: object | null) {
		super();
		this.controller = controller;
	}
	register = vi.fn(() => new Promise(() => {}));
}

let reload: ReturnType<typeof vi.fn>;

async function start(controlled: boolean) {
	vi.resetModules();
	const sw = new FakeContainer(controlled ? {} : null);
	Object.defineProperty(navigator, 'serviceWorker', { configurable: true, value: sw });
	const { pwa } = await import('./pwa.svelte');
	pwa.init();
	return { pwa, sw };
}

describe('pwa controllerchange', () => {
	beforeEach(() => {
		reload = vi.fn();
		Object.defineProperty(window, 'location', {
			configurable: true,
			value: { ...window.location, reload }
		});
	});
	afterEach(() => sessionStorage.clear());

	it('leaves a first visit alone when the new worker claims it', async () => {
		const { sw } = await start(false);
		sw.dispatchEvent(new Event('controllerchange'));
		expect(reload).not.toHaveBeenCalled();
	});

	it('reloads a first visit on a LATER change: an update replacing the claimed worker', async () => {
		const { sw } = await start(false);
		sw.dispatchEvent(new Event('controllerchange'));
		expect(reload).not.toHaveBeenCalled();
		sw.dispatchEvent(new Event('controllerchange'));
		expect(reload).toHaveBeenCalledTimes(1);
	});

	it('reloads once when an update replaces the running worker', async () => {
		const { sw } = await start(true);
		sw.dispatchEvent(new Event('controllerchange'));
		sw.dispatchEvent(new Event('controllerchange'));
		expect(reload).toHaveBeenCalledTimes(1);
	});

	it('reloads an uncontrolled page that asked for the update itself', async () => {
		const { pwa, sw } = await start(false);
		pwa.applyUpdate();
		reload.mockClear(); // no waiting worker: applyUpdate reloads directly
		sw.dispatchEvent(new Event('controllerchange'));
		expect(reload).toHaveBeenCalledTimes(1);
	});
});
