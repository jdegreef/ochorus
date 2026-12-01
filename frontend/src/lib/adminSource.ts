import { ADMIN_ROOTS } from './adminRoutes';

/**
 * For the source guards (type scale, colour tokens, RTL…), which exempt the
 * admin, an internal, English-only surface. Test-side only: kept out of
 * `$lib/adminRoutes` so reader pages don't ship it.
 */

/** The route folders the admin roots are served from (`src/routes/<dir>`). */
export const ADMIN_ROUTE_DIRS: readonly string[] = ADMIN_ROOTS.map((r) => r.slice(1));

const ROUTE_SOURCE = new RegExp(`(^|/)routes/(${ADMIN_ROUTE_DIRS.join('|')})(/|$)`);

/** Whether a source file is a page under one of the admin route folders
 *  (`routes/admin/…`, `routes/content/…`, …), not counting shared components. */
export const isAdminRouteSource = (rel: string): boolean => ROUTE_SOURCE.test(rel);

/** Whether a source file (`src/…`) is admin UI: a page under an admin route
 *  folder, or an admin-only component in `lib/components/admin/`. */
export const isAdminSource = (rel: string): boolean =>
	rel.includes('/admin/') || isAdminRouteSource(rel);
