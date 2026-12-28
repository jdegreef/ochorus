<script lang="ts">
	import { onMount } from 'svelte';
	import { ApiError } from '#lib/api.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { lang } from '#lib/lang.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import type { EmailPreferences, EmailPreferencesUpdate } from '#lib/library-public.ts';

	/**
	 * The email preference controls: which emails Ochorus sends, their language,
	 * and the master off switch. One component behind both ways in — the email
	 * footer's token page and Settings → Email — which read and write the same
	 * subscription, so they show the same thing. The caller supplies how to load
	 * and save (by token, or by the signed-in account).
	 */
	let {
		load,
		save: send
	}: {
		load: () => Promise<EmailPreferences>;
		save: (update: EmailPreferencesUpdate) => Promise<EmailPreferences>;
	} = $props();

	const t = i18n.t;

	let loading = $state(true);
	let invalid = $state(false);
	let prefs = $state<EmailPreferences | null>(null);
	let error = $state(false);
	// Shows the transient "Saved" note; cleared after a beat. Only one timer is
	// ever outstanding (each save clears the last), so no tick/guard is needed.
	let saved = $state(false);
	let saveTimer: ReturnType<typeof setTimeout> | undefined;

	onMount(async () => {
		try {
			prefs = await load();
		} catch (e) {
			if (e instanceof ApiError && e.status === 404) invalid = true;
			else error = true;
		} finally {
			loading = false;
		}
	});

	async function save(update: EmailPreferencesUpdate) {
		error = false;
		try {
			// The server returns the full resolved state — adopt it rather than
			// trusting the request (a rejected locale, say, comes back unchanged).
			// The controls render straight off `prefs`, so there is nothing
			// optimistic to roll back: on failure `prefs` is untouched and still
			// shows the last confirmed state.
			prefs = await send(update);
			saved = true;
			clearTimeout(saveTimer);
			saveTimer = setTimeout(() => (saved = false), 2000);
		} catch {
			error = true;
		}
	}

	// Per-stream and language controls are inert while the master switch is off
	// (wants_stream returns false regardless), so disable them to show they're
	// overridden — the master toggle itself stays usable to turn it back on.
	const disabled = $derived(!prefs || prefs.suppressed || prefs.unsubscribed_all);

	/** "07:00" in the reader's own clock style ("7:00 AM", "07:00"…). */
	function clock(hhmm: string): string {
		const [h, m] = hhmm.split(':').map(Number);
		if (Number.isNaN(h) || Number.isNaN(m)) return hhmm;
		return new Date(2000, 0, 1, h, m).toLocaleTimeString(lang.current, {
			hour: 'numeric',
			minute: '2-digit'
		});
	}
</script>

{#if loading}
	<p class="text-body text-muted">{t('email_prefs.loading')}</p>
{:else if invalid}
	<div class="rounded-card border border-border bg-surface p-6">
		<h2 class="text-h3 mb-2">{t('email_prefs.invalid')}</h2>
		<p class="text-body text-muted">{t('email_prefs.invalid_body')}</p>
	</div>
{:else if prefs}
	<p class="mb-6 text-body text-muted">{t('email_prefs.intro')}</p>

	{#if prefs.suppressed}
		<p class="rounded-card mb-6 border border-warning/40 bg-warning/5 p-4 text-small text-warning">
			{t('email_prefs.suppressed')}
		</p>
	{/if}

	<section class="rounded-card border border-border bg-surface p-5">
		<h2 class="text-h3 mb-3">{t('email_prefs.streams_heading')}</h2>
		<ul class="flex flex-col divide-y divide-border">
			{#each prefs.streams as stream (stream.key)}
				<li class="py-3">
					<div class="flex items-start justify-between gap-4">
						<div>
							<p class="text-body font-medium">{stream.label}</p>
							<p class="text-small text-muted">{stream.description}</p>
						</div>
						<button
							type="button"
							role="switch"
							aria-checked={stream.enabled}
							aria-label={stream.label}
							{disabled}
							onclick={() => save({ streams: { [stream.key]: !stream.enabled } })}
							class="switch"
							class:switch-on={stream.enabled}
						>
							<span class="switch-knob"></span>
						</button>
					</div>
					{#if stream.key === 'plan_reminders' && stream.enabled && !disabled && prefs.plans?.length}
						<!-- Which plans send them: each plan's own switch and time live on
						     its page, so these are links there, not switches. -->
						<div class="mt-2 text-small text-muted" data-testid="reminder-plans">
							<p>{t('email_prefs.plans_for')}</p>
							<ul class="mt-1 flex flex-col gap-0.5">
								{#each prefs.plans as plan (plan.slug)}
									<li>
										<a
											class="text-accent hover:underline"
											href={localizeHref(`/plans/${plan.slug}/`)}
										>
											{plan.title}
										</a>
										· {clock(plan.remind_at)}
									</li>
								{/each}
							</ul>
						</div>
					{/if}
				</li>
			{/each}
		</ul>
	</section>

	<section class="rounded-card mt-5 border border-border bg-surface p-5">
		<h2 class="text-h3 mb-1">{t('email_prefs.language_heading')}</h2>
		<p class="mb-3 text-small text-muted">{t('email_prefs.language_help')}</p>
		<select
			{disabled}
			value={prefs.email_locale}
			onchange={(e) => save({ email_locale: e.currentTarget.value })}
			class="field w-full"
		>
			<option value="">{t('email_prefs.language_default')}</option>
			{#each prefs.locales as loc (loc.code)}
				<option value={loc.code}>{loc.name}</option>
			{/each}
		</select>
	</section>

	<section class="rounded-card mt-5 border border-border bg-surface p-5">
		<div class="flex items-start justify-between gap-4">
			<div>
				<h2 class="text-h3 mb-1">{t('email_prefs.unsub_heading')}</h2>
				<p class="text-small text-muted">{t('email_prefs.unsub_help')}</p>
			</div>
			<button
				type="button"
				role="switch"
				aria-checked={prefs.unsubscribed_all}
				aria-label={t('email_prefs.unsub_heading')}
				disabled={prefs.suppressed}
				onclick={() => prefs && save({ unsubscribed_all: !prefs.unsubscribed_all })}
				class="switch"
				class:switch-on={prefs.unsubscribed_all}
			>
				<span class="switch-knob"></span>
			</button>
		</div>
	</section>

	<p class="mt-4 h-5 text-small" aria-live="polite">
		{#if error}
			<span class="text-warning">{t('email_prefs.error')}</span>
		{:else if saved}
			<span class="text-accent">{t('email_prefs.saved')}</span>
		{/if}
	</p>
{:else}
	<p class="text-body text-warning">{t('email_prefs.error')}</p>
{/if}

<style>
	.switch {
		position: relative;
		flex: none;
		width: 2.6rem;
		height: 1.5rem;
		border-radius: var(--radius-pill);
		background: var(--color-border);
		transition: background 0.15s ease;
		cursor: pointer;
	}
	.switch:disabled {
		opacity: 0.5;
		cursor: default;
	}
	.switch-on {
		background: var(--color-accent);
	}
	.switch-knob {
		position: absolute;
		top: 0.15rem;
		inset-inline-start: 0.15rem;
		width: 1.2rem;
		height: 1.2rem;
		border-radius: var(--radius-pill);
		background: #fff; /* hex-ok: the toggle knob is always white, on both the grey and accent tracks */
		transition: transform 0.15s ease;
	}
	.switch-on .switch-knob {
		transform: translateX(1.1rem);
	}
	:global([dir='rtl']) .switch-on .switch-knob {
		transform: translateX(-1.1rem);
	}
</style>
