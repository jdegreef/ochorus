/**
 * The admin's sections — one list, read by the rail
 * (`routes/admin/+layout.svelte`), the command palette and the Help page's
 * "Where things live" map, so the three can't disagree about what a grant opens.
 *
 * The admin is split into four systems (Admin, Content, Languages, CRM), each
 * with its own menu; a switch at the top of the rail moves between them. Every
 * URL stays under `/admin/…`, so the split is navigation only.
 *
 * `capability` is the grant that opens the section (mirrors the backend gate);
 * `superOnly` marks an undelegated super-admin lever; `anyAccess` is shown to
 * anyone with any admin access. UX only — the API still authorises every
 * request.
 */
export interface AdminSection {
	href: string;
	label: string;
	/** The system whose menu it sits in (`ADMIN_SYSTEMS`). */
	system: AdminSystemKey;
	/** The heading it sits under inside that menu. */
	group: string;
	exact?: boolean;
	capability?: string;
	/** How far up the verb ladder `capability` must go (default `view`). */
	verb?: string;
	superOnly?: boolean;
	anyAccess?: boolean;
}

/** The four systems, in the switch's order. `also` claims drill-down paths
 *  that no section's href is a prefix of, so the right system stays open. */
export const ADMIN_SYSTEMS = [
	{ key: 'admin', label: 'Admin', blurb: 'Running the site', also: [] as string[] },
	{ key: 'content', label: 'Content', blurb: 'The library and whether it is complete', also: [] as string[] },
	{ key: 'languages', label: 'Languages', blurb: 'Every work, in every language', also: ['/admin/languages'] },
	{ key: 'crm', label: 'CRM', blurb: 'Readers, and everything sent to them', also: [] as string[] }
] as const;
export type AdminSystemKey = (typeof ADMIN_SYSTEMS)[number]['key'];

// A single book, sermon or language is a drill-down (reached from these lists,
// the dashboard or the palette), so it isn't a top-level item itself.
export const ADMIN_SECTIONS: AdminSection[] = [
	// ── Admin: running the site ──
	{ href: '/admin', label: 'Dashboard', system: 'admin', group: 'Overview', exact: true, capability: 'reporting' },
	// What is waiting on the viewer (assigned feedback, reviews to confirm,
	// unsent emails). Anyone with admin access; it shows only what they can open.
	{ href: '/admin/my-work', label: 'My work', system: 'admin', group: 'Overview', anyAccess: true },
	{ href: '/admin/activity', label: 'Activity', system: 'admin', group: 'Overview', capability: 'reporting' },
	// Whether the jobs that run on their own (the email cron, the nightly
	// audit, the deploy chain) are running. A reporting view.
	{ href: '/admin/status', label: 'System status', system: 'admin', group: 'Overview', capability: 'reporting' },
	// Managing access is undelegated — super admins only (auth.isAdmin is the
	// super-admin flag; a scoped grantee is not is_admin).
	{ href: '/admin/team', label: 'Team & access', system: 'admin', group: 'Access', superOnly: true },
	// Help explains the admin system itself — shown to anyone with any admin
	// access, whatever their capabilities.
	{ href: '/admin/help', label: 'Help & roles', system: 'admin', group: 'Access', anyAccess: true },

	// ── Content: the catalogue ──
	// The inventory lists ($lib/adminCatalog): reporting views, like the book
	// and sermon admin pages they open.
	{ href: '/admin/books', label: 'Books', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/admin/sermons', label: 'Sermons', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/admin/authors', label: 'Authors', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/admin/series', label: 'Series', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/admin/plans', label: 'Plans', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/admin/topics', label: 'Topics', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/admin/articles', label: 'Articles', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/admin/quotes', label: 'Quotes', system: 'content', group: 'Library', capability: 'reporting' },
	// The dashboard's attention worklists (reporting-gated in the API too).
	{ href: '/admin/unpublished', label: 'Unpublished', system: 'content', group: 'To fix', capability: 'reporting' },
	{ href: '/admin/authors-without-bio', label: 'Authors without a bio', system: 'content', group: 'To fix', capability: 'reporting' },
	{ href: '/admin/audit', label: 'Content audit', system: 'content', group: 'To fix', capability: 'audit' },
	{ href: '/admin/covers', label: 'Cover wall', system: 'content', group: 'To fix', capability: 'audit' },
	// Document import and the Emails section are above a language admin (a
	// founder decision, 2026-09-21): they do content QA in their languages, not
	// raw ingestion or outbound email. Import takes publish:approve and email the
	// email capability — held by super admins and the Content admin role.
	{ href: '/admin/import', label: 'Import document', system: 'content', group: 'Add', capability: 'publish', verb: 'approve' },

	// ── Languages: getting each work into each language ──
	{ href: '/admin/language-health', label: 'Language health', system: 'languages', group: 'Overview', capability: 'reporting' },
	{ href: '/admin/coverage', label: 'Coverage matrix', system: 'languages', group: 'Overview', capability: 'reporting' },
	{ href: '/admin/review', label: 'Review queue', system: 'languages', group: 'Work', capability: 'review' },
	// Every open translation and content-edit job, and where it is now.
	{ href: '/admin/jobs', label: 'Jobs', system: 'languages', group: 'Work', capability: 'translate' },
	// Each language's Bible, and the works still quoting the old one.
	{ href: '/admin/bibles', label: 'Bible versions', system: 'languages', group: 'Work', capability: 'translate' },

	// ── CRM: readers and outreach ──
	{ href: '/admin/users', label: 'Users', system: 'crm', group: 'Readers', capability: 'users' },
	{ href: '/admin/engagement', label: 'Engagement', system: 'crm', group: 'Readers', capability: 'reporting' },
	{ href: '/admin/search', label: 'Search', system: 'crm', group: 'Readers', capability: 'reporting' },
	{ href: '/admin/feedback', label: 'Feedback', system: 'crm', group: 'Readers', capability: 'feedback' },
	{ href: '/admin/emails', label: 'Emails', system: 'crm', group: 'Outreach', capability: 'email', exact: true },
	{ href: '/admin/emails/compose', label: 'Compose email', system: 'crm', group: 'Outreach', capability: 'email', verb: 'act' },
	{ href: '/admin/emails/automations', label: 'Automated emails', system: 'crm', group: 'Outreach', capability: 'email' },
	// The day's post for the WhatsApp channel: outbound, like the emails.
	{ href: '/admin/whatsapp', label: 'WhatsApp post', system: 'crm', group: 'Outreach', capability: 'email' }
];

const under = (path: string, href: string) => path === href || path.startsWith(`${href}/`);

/**
 * Which system a path belongs to: the section whose href is the longest
 * prefix of it (so `/admin/books/<slug>` is Content and `/admin/emails/flows/…`
 * is CRM), else a system's `also` drill-down paths, else Admin. `/admin`
 * itself only matches exactly, or every page would be Admin's.
 */
export const systemOfPath = (path: string): AdminSystemKey => {
	let best: AdminSection | undefined;
	for (const s of ADMIN_SECTIONS) {
		const hit = s.href === '/admin' ? path === '/admin' : under(path, s.href);
		if (hit && (!best || s.href.length > best.href.length)) best = s;
	}
	if (best) return best.system;
	return ADMIN_SYSTEMS.find((sys) => sys.also.some((href) => under(path, href)))?.key ?? 'admin';
};

/** The slice of the auth store the section check reads. */
export interface SectionViewer {
	isAdmin: boolean;
	hasAdminAccess: boolean;
	can(capability: string, verb?: string): boolean;
}

/**
 * Can this viewer open `section`? Help needs any admin access, a super-only
 * section needs the super-admin flag, the rest need the capability their grant
 * opens.
 */
export const opensSection = (section: AdminSection, viewer: SectionViewer): boolean =>
	section.anyAccess
		? viewer.hasAdminAccess
		: section.superOnly
			? viewer.isAdmin
			: viewer.can(section.capability!, section.verb);

/** What opening `section` needs, in words — the same ladder as `opensSection`. */
export const sectionRequirement = (
	section: AdminSection,
	capabilityLabel: (code: string) => string
): string =>
	section.superOnly
		? 'Super admin only'
		: section.capability && !section.anyAccess
			? `Needs ${capabilityLabel(section.capability)}${
					section.verb && section.verb !== 'view'
						? ` · ${section.verb[0].toUpperCase()}${section.verb.slice(1)}`
						: ''
				}`
			: 'Needs any admin access';
