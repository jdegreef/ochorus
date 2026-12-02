/**
 * A plan's MOVEMENTS: the larger stretches a long many-book plan is built of,
 * each opened by a lead book. The New Testament year is 27 books, which is 27
 * things to hold in mind; it is also four stretches — Matthew's, Mark's,
 * Luke's and John's — which is its whole idea ("the Gospels woven through").
 * The plan page draws the year by them (PlanRibbon), groups its book chips
 * under them, and marks the lead books' days in the plan's own hue.
 *
 * Declared here by book slug, beside the plan seed's order
 * (`plan_seed.NEW_TESTAMENT_GOSPELS_WOVEN`); a plan with no entry has none.
 * Pure, so the cut is tested apart from the page.
 */
import type { PlanGroup } from './planGroups';

/** The books that each open a movement, by plan slug. */
export const PLAN_LEADS: Readonly<Record<string, readonly string[]>> = {
	'new-testament-gospels-woven': ['gospel-of-matthew', 'gospel-of-mark', 'gospel-of-luke', 'gospel-of-john']
};

export interface PlanMovement {
	/** 1-based. */
	number: number;
	/** The book that opens it. */
	lead: PlanGroup;
	/** Every run in it, the lead first. */
	groups: PlanGroup[];
	first: number;
	last: number;
}

/**
 * The plan's runs cut at each lead book. Empty unless the plan declares leads
 * and its first run is one (a plan that opened on anything else would leave
 * days in no movement).
 */
export function planMovements(slug: string, groups: PlanGroup[]): PlanMovement[] {
	const leads = new Set(PLAN_LEADS[slug] ?? []);
	if (!leads.size || !groups.length || !leads.has(groups[0].bookSlug)) return [];
	const out: PlanMovement[] = [];
	for (const g of groups) {
		if (leads.has(g.bookSlug)) out.push({ number: out.length + 1, lead: g, groups: [g], first: g.first, last: g.last });
		else {
			const cur = out[out.length - 1];
			cur.groups.push(g);
			cur.last = g.last;
		}
	}
	return out;
}

/** The lead runs' keys, for "is this section a lead book's?". */
export const leadKeys = (movements: PlanMovement[]): ReadonlySet<string> => new Set(movements.map((m) => m.lead.key));
