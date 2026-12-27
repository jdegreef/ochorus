// Rebuild marker 2026-09-30: the first four Key Teachings volumes reshaped (migration 0171)
// and the Four Teachers plan moved to 86 days; prerendered contents and plan days follow.
import { getPlan, listPlans } from '#lib/library-public.ts';
import { orNotFound } from '#lib/loadHelpers.ts';
import { getLang } from '#lib/lang.svelte.ts';
import { planRoutes, relatedPlans } from '#lib/relatedPlans.ts';
import type { EntryGenerator, PageLoad } from './$types';

// Trailing-slash canonical -> prerenders to plans/<slug>/index.html, which the
// static host serves as a directory index (see books/[slug] for the full note).
// (Touched to force a web rebuild so the new "Growing in Wisdom in 18 Days" plan
// and the sw/lg book pages prerender — their content shipped in backend-only
// commits that skip the frontend build; see the deploy skill's content-race note.)
export const trailingSlash = 'always';

// Prerender one page per plan — the slug list comes from the API at build
// time. The plans endpoint may lag on a fresh deploy (api + web build
// together), so degrade to no plan pages rather than fail the whole build;
// a later rebuild picks them up once the API is serving them. Note: a plan
// added by a backend-only change (plan_seed.py) skips the web build entirely
// (Render only builds web when a frontend/ file changed), so its page needs
// one forced web rebuild to prerender — see the deploy skill.
export const entries: EntryGenerator = async () => {
	try {
		const plans = await listPlans('en');
		return plans.map((p) => ({ slug: p.slug }));
	} catch {
		return [];
	}
};

export const load: PageLoad = async ({ params, fetch }) => {
	const lang = getLang();
	// The plans list feeds "More like this". Fetched beside the plan (not after
	// it) and in the load, so the block is in the prerendered HTML. It is
	// decoration: a failed list drops the block, never the page — so it keeps
	// its own catch rather than going through orNotFound/loadShelf. The current
	// language's list only: a suggestion must open here (no English fallback).
	const [plan, all] = await Promise.all([
		orNotFound(() => getPlan(params.slug, lang, fetch)),
		listPlans(lang, fetch).catch(() => [])
	]);
	// The same books at another pace are a choice of route, shown as one; they
	// are not also "more like this".
	const routes = planRoutes(plan.slug, all);
	const others = all.filter((p) => !routes.includes(p));
	return { plan, routes, related: relatedPlans(plan, others) };
};
