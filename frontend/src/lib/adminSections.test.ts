import { describe, expect, it } from 'vitest';

import { can, type Scopes } from './adminAccess';
import { ADMIN_SECTIONS, ADMIN_SYSTEMS, legacyAdminPath, opensSection, sectionRequirement, systemOfPath } from './adminSections';

const scope = (capability: string, verb: string) => ({
	capability,
	verb,
	languages: ['*'],
	role: ''
});
const viewer = (scopes: Scopes, isAdmin = false) => ({
	isAdmin,
	hasAdminAccess: isAdmin || (scopes !== 'all' && scopes.length > 0),
	can: (c: string, v?: string) => can(scopes, c, v)
});
const section = (href: string) => ADMIN_SECTIONS.find((s) => s.href === href)!;

describe('opensSection with a verb', () => {
	const contentAdmin = viewer([scope('publish', 'approve'), scope('email', 'approve')]);
	const languageAdmin = viewer([scope('publish', 'act'), scope('reporting', 'view')]);

	it('opens import and email to a content admin', () => {
		expect(opensSection(section('/content/import'), contentAdmin)).toBe(true);
		expect(opensSection(section('/crm/emails/compose'), contentAdmin)).toBe(true);
	});

	it('keeps import and email from a language admin one rung below', () => {
		expect(opensSection(section('/content/import'), languageAdmin)).toBe(false);
		expect(opensSection(section('/crm/emails'), languageAdmin)).toBe(false);
	});

	it('keeps Team & access super-admin only', () => {
		expect(opensSection(section('/admin/team'), contentAdmin)).toBe(false);
		expect(opensSection(section('/admin/team'), viewer('all', true))).toBe(true);
	});

	it('names the verb a section needs', () => {
		expect(sectionRequirement(section('/content/import'), (c) => c)).toBe('Needs publish · Approve');
		expect(sectionRequirement(section('/crm/emails'), (c) => c)).toBe('Needs email');
	});
});

describe('admin systems', () => {
	it('puts every section in a known system', () => {
		const keys = ADMIN_SYSTEMS.map((s) => s.key) as string[];
		for (const s of ADMIN_SECTIONS) expect(keys).toContain(s.system);
	});

	it('gives every system at least one section', () => {
		for (const sys of ADMIN_SYSTEMS) expect(ADMIN_SECTIONS.some((s) => s.system === sys.key)).toBe(true);
	});

	it('finds the system of a section and of its drill-downs', () => {
		expect(systemOfPath('/admin')).toBe('admin');
		expect(systemOfPath('/admin/team')).toBe('admin');
		expect(systemOfPath('/content/books')).toBe('content');
		expect(systemOfPath('/content/books/humility')).toBe('content');
		expect(systemOfPath('/content/sermons/the-blood')).toBe('content');
		expect(systemOfPath('/content/authors-without-bio')).toBe('content');
		expect(systemOfPath('/languages/review')).toBe('languages');
		expect(systemOfPath('/languages/sw')).toBe('languages');
		expect(systemOfPath('/crm/users/abc')).toBe('crm');
		expect(systemOfPath('/crm/emails/flows/3')).toBe('crm');
		expect(systemOfPath('/crm/emails/automations/welcome')).toBe('crm');
	});

	it('falls back to Admin for a page no system claims', () => {
		expect(systemOfPath('/admin/something-new')).toBe('admin');
	});
});

describe('admin roots', () => {
	it('match the systems', async () => {
		const { ADMIN_ROOTS } = await import('./adminRoutes');
		expect([...ADMIN_ROOTS]).toEqual(ADMIN_SYSTEMS.map((s) => s.root));
	});

	it('puts every section under its own system root', () => {
		for (const s of ADMIN_SECTIONS) expect(systemOfPath(s.href), s.href).toBe(s.system);
	});
});

describe('old /admin links', () => {
	it('send moved pages to their new address, keeping the rest of the path', () => {
		expect(legacyAdminPath('/admin/books')).toBe('/content/books');
		expect(legacyAdminPath('/admin/books/humility')).toBe('/content/books/humility');
		expect(legacyAdminPath('/admin/authors')).toBe('/content/authors');
		expect(legacyAdminPath('/admin/authors-without-bio')).toBe('/content/authors-without-bio');
		expect(legacyAdminPath('/admin/language-health')).toBe('/languages/health');
		expect(legacyAdminPath('/admin/languages/sw')).toBe('/languages/sw');
		expect(legacyAdminPath('/admin/review')).toBe('/languages/coverage');
		expect(legacyAdminPath('/admin/users/abc')).toBe('/crm/users/abc');
		expect(legacyAdminPath('/admin/emails/flows/3')).toBe('/crm/emails/flows/3');
	});

	it('leave pages that stayed in Admin, and unknown paths, alone', () => {
		expect(legacyAdminPath('/admin/team')).toBeNull();
		expect(legacyAdminPath('/admin/help')).toBeNull();
		expect(legacyAdminPath('/admin/nope')).toBeNull();
		expect(legacyAdminPath('/admin/bookshelf')).toBeNull();
	});
});
