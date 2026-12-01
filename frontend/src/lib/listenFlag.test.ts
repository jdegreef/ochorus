import { describe, it, expect } from 'vitest';
import { LISTEN_ENABLED } from './listenFlag';
import { listen } from './listen.svelte';

/**
 * Listen is hidden site-wide until there's a great long-term solution
 * (founder, 2026-11-29). With the switch off nothing may draw a Listen control
 * (`offered`) or start the speech engine (`supported`, `start`) — every button,
 * `?listen` link and Settings row keys on these.
 */
describe.skipIf(LISTEN_ENABLED)('Listen switched off', () => {
	it('draws no Listen controls and never speaks', () => {
		expect(listen.offered).toBe(false);
		expect(listen.supported).toBe(false);
		listen.start(['One.', 'Two.']);
		expect(listen.status).toBe('idle');
		expect(listen.noVoice).toBe(false);
	});
});
