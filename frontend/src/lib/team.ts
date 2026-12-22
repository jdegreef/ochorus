/**
 * The people who run Ochorus, as the founder named them (2026-12-22).
 *
 * Shown on About ("The people behind Ochorus") and carried in the
 * Organization JSON-LD as its founder and staff. A named, accountable team is
 * one of the plainest trust signals a publisher can give a reader, and a
 * search engine's quality raters look for it (Google recovery plan, phase 2).
 *
 * Real people only: never add a name here that the founder did not give.
 * First names, as given. `role` keys into `about.role*` for the label.
 */
export const TEAM = [
	{ name: 'James', role: 'founder', jobTitle: 'Founder' },
	{ name: 'Hannah', role: 'editor', jobTitle: 'Editor' },
	{ name: 'Maika', role: 'tech', jobTitle: 'Tech lead' },
	{ name: 'Josie', role: 'support', jobTitle: 'Support' },
	{ name: 'Isaac', role: 'support', jobTitle: 'Support' }
] as const;

export type TeamRole = (typeof TEAM)[number]['role'];

/** The i18n key of a role's label. */
export const roleKey = (role: TeamRole) =>
	({
		founder: 'about.roleFounder',
		editor: 'about.roleEditor',
		tech: 'about.roleTech',
		support: 'about.roleSupport'
	})[role];
