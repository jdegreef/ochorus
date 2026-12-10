/**
 * The admin's sections — one list, read by the rail
 * (`$lib/components/admin/AdminFrame.svelte`), the command palette and the Help page's
 * "Where things live" map, so the three can't disagree about what a grant opens.
 *
 * The admin is split into four systems (Admin, Content, Languages, CRM), each
 * with its own menu and its own URL root (`/admin`, `/content`, `/languages`,
 * `/crm`); a switch at the top of the rail moves between them. The pages that
 * lived under `/admin/…` before the split redirect (`legacyAdminPath`).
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

/** The four systems, in the switch's order. `root` is the URL subtree each
 *  one owns; `home` lists the system's sections for the viewer. */
export const ADMIN_SYSTEMS = [
	{ key: 'admin', root: '/admin', label: 'Admin', blurb: 'Running the site' },
	{ key: 'content', root: '/content', label: 'Content', blurb: 'The library, and whether it is complete' },
	{ key: 'languages', root: '/languages', label: 'Languages', blurb: 'Every work, in every language' },
	{ key: 'crm', root: '/crm', label: 'CRM', blurb: 'Readers, and everything sent to them' }
] as const;
export type AdminSystemKey = (typeof ADMIN_SYSTEMS)[number]['key'];

// A single book, sermon or language is a drill-down (reached from these lists,
// the dashboard or the palette), so it isn't a top-level item itself.
export const ADMIN_SECTIONS: AdminSection[] = [
	// ── Admin: running the site ──
	{ href: '/admin', label: 'Dashboard', system: 'admin', group: 'Overview', exact: true, capability: 'reporting' },
	// What is waiting on the viewer (assigned feedback, unsent emails). Anyone with admin access; it shows only what they can open.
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
	{ href: '/content/books', label: 'Books', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/content/sermons', label: 'Sermons', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/content/authors', label: 'Authors', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/content/series', label: 'Series', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/content/plans', label: 'Plans', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/content/topics', label: 'Topics', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/content/articles', label: 'Articles', system: 'content', group: 'Library', capability: 'reporting' },
	{ href: '/content/quotes', label: 'Quotes', system: 'content', group: 'Library', capability: 'reporting' },
	// The dashboard's attention worklists (reporting-gated in the API too).
	{ href: '/content/unpublished', label: 'Unpublished', system: 'content', group: 'To fix', capability: 'reporting' },
	{ href: '/content/authors-without-bio', label: 'Authors without a bio', system: 'content', group: 'To fix', capability: 'reporting' },
	{ href: '/content/audit', label: 'Content audit', system: 'content', group: 'To fix', capability: 'audit' },
	{ href: '/content/covers', label: 'Cover wall', system: 'content', group: 'To fix', capability: 'audit' },
	// Document import and the Emails section are above a language admin (a
	// founder decision, 2026-09-21): they do content QA in their languages, not
	// raw ingestion or outbound email. Import takes publish:approve and email the
	// email capability — held by super admins and the Content admin role.
	{ href: '/content/import', label: 'Import document', system: 'content', group: 'Add', capability: 'publish', verb: 'approve' },

	// ── Languages: getting each work into each language ──
	{ href: '/languages/health', label: 'Language health', system: 'languages', group: 'Overview', capability: 'reporting' },
	{ href: '/languages/coverage', label: 'Coverage matrix', system: 'languages', group: 'Overview', capability: 'reporting' },
	// Every open translation and content-edit job, and where it is now.
	{ href: '/languages/jobs', label: 'Jobs', system: 'languages', group: 'Work', capability: 'translate' },
	// Each language's Bible, and the works still quoting the old one.
	{ href: '/languages/bibles', label: 'Bible versions', system: 'languages', group: 'Work', capability: 'translate' },

	// ── CRM: readers and outreach ──
	{ href: '/crm/users', label: 'Users', system: 'crm', group: 'Readers', capability: 'users' },
	// The sign-up prompts: where accounts come from, and each prompt's rate.
	{ href: '/crm/signups', label: 'Sign-ups', system: 'crm', group: 'Readers', capability: 'users' },
	{ href: '/crm/engagement', label: 'Engagement', system: 'crm', group: 'Readers', capability: 'reporting' },
	{ href: '/crm/search', label: 'Search', system: 'crm', group: 'Readers', capability: 'reporting' },
	{ href: '/crm/feedback', label: 'Feedback', system: 'crm', group: 'Readers', capability: 'feedback' },
	{ href: '/crm/emails', label: 'Emails', system: 'crm', group: 'Outreach', capability: 'email', exact: true },
	{ href: '/crm/emails/compose', label: 'Compose email', system: 'crm', group: 'Outreach', capability: 'email', verb: 'act' },
	{ href: '/crm/emails/automations', label: 'Automated emails', system: 'crm', group: 'Outreach', capability: 'email' },
	// The day's post for the WhatsApp channel: outbound, like the emails.
	{ href: '/crm/whatsapp', label: 'WhatsApp post', system: 'crm', group: 'Outreach', capability: 'email' }
];

const under = (path: string, root: string) => path === root || path.startsWith(`${root}/`);

/** Whether a (de-localized) path is an admin page, in any of the four systems. */
export const isAdminPath = (path: string): boolean => ADMIN_SYSTEMS.some((sys) => under(path, sys.root));

/** Which system a path belongs to: the one whose root it is under, else Admin. */
export const systemOfPath = (path: string): AdminSystemKey =>
	ADMIN_SYSTEMS.find((sys) => under(path, sys.root))?.key ?? 'admin';

/**
 * Where a page that lived under `/admin/…` before the split lives now, or null
 * when the old path names nothing that moved (the pages that stayed in Admin
 * are still at their old address). Read by `routes/admin/[...rest]`, so old
 * bookmarks, emails and links keep working.
 */
const MOVED: [from: string, to: string][] = [
	['/admin/language-health', '/languages/health'],
	['/admin/languages', '/languages'],
	['/admin/coverage', '/languages/coverage'],
	// The translation review queue is gone (2026-12-07); its old links land on coverage.
	['/admin/review', '/languages/coverage'],
	['/languages/review', '/languages/coverage'],
	['/admin/jobs', '/languages/jobs'],
	['/admin/bibles', '/languages/bibles'],
	...['books', 'sermons', 'authors', 'series', 'plans', 'topics', 'articles', 'quotes', 'unpublished', 'authors-without-bio', 'audit', 'covers', 'import'].map(
		(d): [string, string] => [`/admin/${d}`, `/content/${d}`]
	),
	...['users', 'engagement', 'search', 'feedback', 'emails', 'whatsapp'].map((d): [string, string] => [`/admin/${d}`, `/crm/${d}`])
];
export const legacyAdminPath = (path: string): string | null => {
	for (const [from, to] of MOVED) if (under(path, from)) return to + path.slice(from.length);
	return null;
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
