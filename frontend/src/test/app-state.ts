/**
 * `$app/state` for unit tests (vitest.config.ts aliases it here): a `page`
 * at the site root. A test that needs another URL mocks the module with its
 * own `page`; this only has to exist so the import resolves.
 */
export const page = {
	url: new URL('https://ochorus.test/'),
	params: {} as Record<string, string>,
	route: { id: null as string | null },
	data: {} as Record<string, unknown>
};
export const navigating = null;
export const updated = { current: false, check: async () => false };
