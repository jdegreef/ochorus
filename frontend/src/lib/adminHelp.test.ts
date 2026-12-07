import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { AdminScope } from './adminAccess';
import { ABILITIES, hasAbility, humanize, languageNames } from './adminHelp';
import { ADMIN_SECTIONS, opensSection, sectionRequirement } from './adminSections';

const reviewer: AdminScope[] = [
	{
		capability: 'reporting',
		verb: 'view',
		languages: ['es'],
		role: 'reviewer'
	},
	{ capability: 'feedback', verb: 'act', languages: ['es'], role: 'reviewer' },
	{
		capability: 'translate',
		verb: 'suggest',
		languages: ['es'],
		role: 'reviewer'
	}
];
const ability = (label: string) => ABILITIES.find((a) => a.label.startsWith(label))!;

describe('hasAbility', () => {
	it('follows the verb ladder', () => {
		expect(hasAbility(ability('Triage reader'), reviewer, false)).toBe(true);
		expect(hasAbility(ability('Queue translation'), reviewer, false)).toBe(false);
		expect(hasAbility(ability('File translation'), reviewer, false)).toBe(true);
	});

	it('keeps super-only abilities to the super admin, whatever the grants', () => {
		const grant = ability('Grant access');
		expect(hasAbility(grant, reviewer, false)).toBe(false);
		expect(hasAbility(grant, 'all', true)).toBe(true);
	});
});

describe('opensSection', () => {
	const viewer = (scopes: AdminScope[]) => ({
		isAdmin: false,
		hasAdminAccess: scopes.length > 0,
		can: (c: string) => scopes.some((s) => s.capability === c)
	});
	const open = (scopes: AdminScope[]) =>
		ADMIN_SECTIONS.filter((s) => opensSection(s, viewer(scopes))).map((s) => s.href);

	it('opens what the grants open and never a super-only section', () => {
		const sections = open(reviewer);
		expect(sections).toContain('/crm/feedback');
		expect(sections).toContain('/admin/help');
		expect(sections).not.toContain('/crm/users');
		expect(sections).not.toContain('/admin/team');
	});
});

describe('sectionRequirement', () => {
	const label = (c: string) => `<${c}>`;

	it('words the same ladder opensSection checks', () => {
		const words = (href: string) =>
			sectionRequirement(ADMIN_SECTIONS.find((s) => s.href === href)!, label);
		expect(words('/admin/team')).toBe('Super admin only');
		expect(words('/crm/users')).toBe('Needs <users>');
		expect(words('/admin/help')).toBe('Needs any admin access');
	});

	it('never names an undefined capability', () => {
		expect(sectionRequirement({ href: '/x', label: 'X', system: 'admin', group: 'Access' }, label)).toBe('Needs any admin access');
	});
});

describe('labels', () => {
	it('humanizes a code and names languages', () => {
		expect(humanize('content_edit')).toBe('Content edit');
		expect(languageNames(['es', 'xx'], { es: 'Spanish' })).toEqual(['Spanish', 'xx']);
		expect(languageNames(['*'], {})).toEqual(['All languages']);
	});
});

describe('mirrors the backend access model', () => {
	// The checklist and the section list name capabilities and verbs by hand.
	// Read the backend's own enums so a typo or a renamed capability fails here
	// instead of quietly showing a wrong tick or a "Needs …" with no meaning.
	const models = readFileSync(
		resolve(import.meta.dirname, '../../../backend/accounts/models.py'),
		'utf8'
	);
	const choices = (cls: string) => {
		const body = models.split(`class ${cls}(models.TextChoices):`)[1]?.split(/\nclass |\n#: /)[0] ?? '';
		return new Set([...body.matchAll(/^\s+[A-Z_]+ = "([a-z_]+)"/gm)].map((m) => m[1]));
	};
	const capabilities = choices('AdminCapability');
	const verbs = choices('AdminVerb');

	it('reads the enums', () => {
		// Guard the guard: an empty parse would pass every check below.
		expect(capabilities.size).toBeGreaterThanOrEqual(10);
		expect([...verbs]).toEqual(['view', 'suggest', 'act', 'approve']);
	});

	it('names only real capabilities and verbs in the checklist', () => {
		for (const a of ABILITIES.filter((a) => !a.superOnly)) {
			expect(capabilities, a.label).toContain(a.capability);
			expect(verbs, a.label).toContain(a.verb);
		}
	});

	it('gates the sidebar sections on real capabilities', () => {
		for (const s of ADMIN_SECTIONS.filter((s) => s.capability)) {
			expect(capabilities, s.href).toContain(s.capability);
		}
	});
});
