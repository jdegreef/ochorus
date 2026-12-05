import { readJSON } from './persisted';

/**
 * Where a signed-out reader's plan-email choice waits for an account
 * ($lib/planEmail). Its own small module so the root layout can ask "is one
 * held?" on every page without importing $lib/planEmail, which brings the plan
 * schedules ($lib/planSchedules and the schedule rules) into the bundle every
 * page loads (frontend/bundle-budget.json). The layout imports $lib/planEmail
 * only when a choice is actually held.
 */
export const PLAN_EMAIL_HELD_KEY = 'ochorus:plan-email-held';

/** A choice is waiting (fresh or stale: applyHeldPlanEmail decides and clears it). */
export function hasHeldPlanEmail(): boolean {
	return readJSON<unknown>(PLAN_EMAIL_HELD_KEY, null) !== null;
}
