/**
 * Where the admin lives: four URL roots, one per system (Admin, Content,
 * Languages, CRM — see `$lib/adminSections`). Plain data, no imports, and kept
 * tiny: the feedback button and One Tap read it on every page, inside the
 * bundle budget's entry closure. The source guards' helpers are in
 * `$lib/adminSource`.
 */
export const ADMIN_ROOTS = ['/admin', '/content', '/languages', '/crm'] as const;

/** Whether a path or route id is under one of the admin roots. */
export const isAdminRoute = (path: string): boolean =>
	ADMIN_ROOTS.some((root) => path === root || path.startsWith(root + '/'));
