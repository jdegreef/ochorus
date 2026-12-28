<script lang="ts">
	import { auth } from '#lib/auth.svelte.ts';
	import PlanEmailBlockedNote from '#lib/components/PlanEmailBlockedNote.svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { planCalendarHref } from '#lib/planView.ts';
	import { planSchedules } from '#lib/planSchedules.svelte.ts';
	import { askForPlanEmail, planRemindTime, turnOffPlanEmail, turnOnPlanEmail } from '#lib/planEmail.ts';
	import { seenOnView } from '#lib/signupSource.ts';

	/**
	 * The daily reminder, offered at the moment of starting (design review #24):
	 * one quiet line under the plan page's Start button, never a sheet between
	 * the tap and day 1 (the 2026-10 UX audit took that out). Only what works
	 * today, on the web and in the app alike:
	 *   - signed in: the plan's own email switch and its time (planEmail — the
	 *     same opt-in the calendar view and PlanDayRemind set);
	 *   - signed out: the free-account ask that holds the choice until an
	 *     account exists (askForPlanEmail, counted as `plan_start`);
	 *   - either way, until the email is on: the calendar view, which makes the
	 *     Google / .ics reminders with no account at all.
	 * The end of each plan day still offers the email (PlanDayRemind) to a
	 * reader who passed it by here. Once the plan is started the plan page
	 * keeps this line for a signed-in reader, as where they see and change
	 * the reminder time.
	 */
	let { slug }: { slug: string } = $props();

	const t = i18n.t;
	const prefs = $derived(planSchedules.get(slug));
	// Once the email is on, the plan's saved time is the truth: it can also
	// change in the calendar view on this same page. Before that, a time picked
	// here is held for the switch, else the plan's own (or Settings') time.
	let picked = $state<string | null>(null);
	const time = $derived(prefs.email ? planRemindTime(slug) : (picked ?? planRemindTime(slug)));

	function setTime(value: string) {
		// A cleared input isn't a time; keep the last one.
		if (!value) return;
		picked = value;
		if (prefs.email) planSchedules.set(slug, { time: value });
	}
</script>

<div class="remind text-small" data-nosnippet>
	{#if auth.user}
		<label class="remind-switch">
			<input
				type="checkbox"
				checked={!!prefs.email}
				onchange={(e) => (e.currentTarget.checked ? turnOnPlanEmail(slug, time) : turnOffPlanEmail(slug))}
			/>
			<span class="font-medium text-text">{t('plans.remindEmail')}</span>
		</label>
		<input
			type="time"
			class="field remind-time"
			value={time}
			aria-label={t('plans.remindAt')}
			onchange={(e) => setTime(e.currentTarget.value)}
		/>
		{#if prefs.email && auth.initialized}
			<!-- Mounts when the switch turns on, so it asks the API afresh. -->
			<PlanEmailBlockedNote />
		{/if}
	{:else if auth.enabled && auth.initialized}
		<!-- Only once the session is known: before that a signed-in reader
		     would be shown (and counted as seeing) the sign-up ask. -->
		<button
			type="button"
			class="tap remind-link font-medium text-accent hover:underline"
			use:seenOnView={'plan_start'}
			onclick={() => askForPlanEmail(slug, 'plan_start', time)}>{t('plans.emailSignin')}</button
		>
	{/if}
	{#if !prefs.email}
		<a class="text-muted hover:text-text hover:underline" href={planCalendarHref(slug)}>{t('plans.remindCalendar')}</a>
	{/if}
</div>

<style>
	.remind {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.375rem 1rem;
	}
	.remind-switch {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		cursor: pointer;
	}
	.remind-switch input {
		accent-color: var(--accent);
	}
	.remind-time {
		width: auto;
		padding-block: 0.25rem;
	}
	.remind-link {
		text-align: start;
	}
</style>
