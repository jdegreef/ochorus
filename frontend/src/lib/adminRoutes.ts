/**
 * Where the admin lives: four URL roots, one per system (Admin, Content,
 * Languages, CRM — see `$lib/adminSections`). Plain data, no imports, so the
 * reader's always-loaded components and the source guards can read it without
 * pulling in the admin's section list.
 */
export const ADMIN_ROOTS = ['/admin', '/content', '/languages', '/crm'] as const;

/** The route folders those roots are served from (`src/routes/<dir>`). */
export const ADMIN_ROUTE_DIRS: readonly string[] = ADMIN_ROOTS.map((r) => r.slice(1));

/** Whether a path or route id is under one of the admin roots. */
export const isAdminRoute = (path: string): boolean =>
	ADMIN_ROOTS.some((root) => path === root || path.startsWith(`${root}/`));

/**
 * Whether a source file (a path relative to the frontend, `src/…`) is admin UI:
 * a page under one of the admin route folders, or an admin-only component in
 * `lib/components/admin/`. The source guards (type scale, colour tokens, RTL…)
 * exempt the admin, an internal, English-only surface.
 */
export const isAdminSource = (rel: string): boolean =>
	rel.includes('/admin/') || isAdminRouteSource(rel);

/** Whether a source file is a page under one of the admin route folders
 *  (`routes/admin/…`, `routes/content/…`, …), not counting shared components. */
export const isAdminRouteSource = (rel: string): boolean =>
	new RegExp(`(^|/)routes/(${ADMIN_ROUTE_DIRS.join('|')})(/|$)`).test(rel);
