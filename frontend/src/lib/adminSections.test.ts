import { describe, expect, it } from 'vitest';

import { can, type Scopes } from './adminAccess';
import { ADMIN_SECTIONS, ADMIN_SYSTEMS, opensSection, sectionRequirement, systemOfPath } from './adminSections';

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
		expect(opensSection(section('/admin/import'), contentAdmin)).toBe(true);
		expect(opensSection(section('/admin/emails/compose'), contentAdmin)).toBe(true);
	});

	it('keeps import and email from a language admin one rung below', () => {
		expect(opensSection(section('/admin/import'), languageAdmin)).toBe(false);
		expect(opensSection(section('/admin/emails'), languageAdmin)).toBe(false);
	});

	it('keeps Team & access super-admin only', () => {
		expect(opensSection(section('/admin/team'), contentAdmin)).toBe(false);
		expect(opensSection(section('/admin/team'), viewer('all', true))).toBe(true);
	});

	it('names the verb a section needs', () => {
		expect(sectionRequirement(section('/admin/import'), (c) => c)).toBe('Needs publish · Approve');
		expect(sectionRequirement(section('/admin/emails'), (c) => c)).toBe('Needs email');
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
		expect(systemOfPath('/admin/books')).toBe('content');
		expect(systemOfPath('/admin/books/humility')).toBe('content');
		expect(systemOfPath('/admin/sermons/the-blood')).toBe('content');
		expect(systemOfPath('/admin/authors-without-bio')).toBe('content');
		expect(systemOfPath('/admin/review')).toBe('languages');
		expect(systemOfPath('/admin/languages/sw')).toBe('languages');
		expect(systemOfPath('/admin/users/abc')).toBe('crm');
		expect(systemOfPath('/admin/emails/flows/3')).toBe('crm');
		expect(systemOfPath('/admin/emails/automations/welcome')).toBe('crm');
	});

	it('falls back to Admin for a page no system claims', () => {
		expect(systemOfPath('/admin/something-new')).toBe('admin');
	});
});
