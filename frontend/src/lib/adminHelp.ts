/**
 * What the Help & roles page tells a viewer about their own access — pure, so
 * it's unit-tested apart from the page.
 *
 * The abilities are the handful of things people come to the admin to do, each
 * pinned to the (capability, verb) that permits it. `can()` from adminAccess
 * decides each one, the same check the rail and the API's gate make.
 */
import { can, type Scopes } from './adminAccess';

export interface Ability {
	label: string;
	capability: string;
	verb: string;
	/** Where you do it, when one page is the place. */
	href?: string;
	/** Undelegated: no grant opens it, only the super-admin allowlist. */
	superOnly?: boolean;
}

export const ABILITIES: Ability[] = [
	{
		label: 'See reports, coverage and the dashboard',
		capability: 'reporting',
		verb: 'view',
		href: '/admin'
	},
	{
		label: 'See the content audit',
		capability: 'audit',
		verb: 'view',
		href: '/content/audit'
	},
	{
		label: 'File translation jobs',
		capability: 'translate',
		verb: 'suggest',
		href: '/languages/coverage'
	},
	{ label: 'File title-fix jobs', capability: 'content_edit', verb: 'suggest' },
	{
		label: 'Record review decisions',
		capability: 'review',
		verb: 'act',
		href: '/languages/review'
	},
	{
		label: 'Confirm other people’s reviews',
		capability: 'review',
		verb: 'approve',
		href: '/languages/review'
	},
	{
		label: 'Publish or unpublish editions',
		capability: 'publish',
		verb: 'act'
	},
	{
		label: 'Triage reader feedback',
		capability: 'feedback',
		verb: 'act',
		href: '/crm/feedback'
	},
	{
		label: 'See user analytics',
		capability: 'users',
		verb: 'view',
		href: '/crm/users'
	},
	{
		label: 'See readers’ email addresses',
		capability: 'users',
		verb: 'approve',
		href: '/crm/users'
	},
	{
		label: 'Queue translation work',
		capability: 'translate',
		verb: 'approve',
		href: '/languages/coverage'
	},
	{
		label: 'Import books and sermons',
		capability: 'publish',
		verb: 'approve',
		href: '/content/import'
	},
	{
		label: 'Add languages and edit their settings',
		capability: 'language_admin',
		verb: 'act'
	},
	{
		label: 'Write and edit emails',
		capability: 'email',
		verb: 'act',
		href: '/crm/emails'
	},
	{
		label: 'Send emails to readers',
		capability: 'email',
		verb: 'approve',
		href: '/crm/emails'
	},
	{
		label: 'Take a language live',
		capability: 'language_admin',
		verb: 'approve'
	},
	{
		label: 'Grant access to others',
		capability: '',
		verb: '',
		href: '/admin/team',
		superOnly: true
	}
];

/** Does this viewer have `ability`? Super-only abilities need the allowlist flag. */
export const hasAbility = (ability: Ability, scopes: Scopes, isSuper: boolean): boolean =>
	ability.superOnly ? isSuper : can(scopes, ability.capability, ability.verb);

/** "content_edit" → "Content edit"; the fallback when a label hasn't loaded. */
export const humanize = (code: string): string =>
	(code.charAt(0).toUpperCase() + code.slice(1)).replace(/_/g, ' ');

/** The grant's language list as names: `*` → "All languages". */
export const languageNames = (codes: string[], names: Record<string, string>): string[] =>
	codes.includes('*') ? ['All languages'] : codes.map((c) => names[c] ?? c);
