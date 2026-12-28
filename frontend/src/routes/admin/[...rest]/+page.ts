import { error, redirect } from '@sveltejs/kit';
import { legacyAdminPath } from '#lib/adminSections.ts';
import { localizeHref } from '#lib/paraglide/runtime.js';
import type { PageLoad } from './$types';

// Pages that lived under /admin/… before the admin split into Admin, Content,
// Languages and CRM: send old bookmarks, emails and links to the new address.
export const prerender = false;
export const ssr = false;

export const load: PageLoad = ({ params, url }) => {
	const to = legacyAdminPath(`/admin/${params.rest}`);
	if (!to) error(404, 'Not found');
	redirect(308, localizeHref(to + url.search));
};
