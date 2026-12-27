<script lang="ts">
	import { untrack } from 'svelte';
	import { page } from '$app/state';
	import { adminResource } from '#lib/adminResource.svelte.ts';
	import AdminGate from '#lib/components/AdminGate.svelte';
	import EmailBlocksEditor from '#lib/components/EmailBlocksEditor.svelte';
	import EmailPreview from '#lib/components/EmailPreview.svelte';
	import EmailTemplateGallery from '#lib/components/EmailTemplateGallery.svelte';
	import EmailLibraryPanel from '#lib/components/EmailLibraryPanel.svelte';
	import MergeTagMenu from '#lib/components/MergeTagMenu.svelte';
	import EmailLanguagesPanel from '#lib/components/EmailLanguagesPanel.svelte';
	import EmailTranslationReview from '#lib/components/EmailTranslationReview.svelte';
	import { ApiError, apiErrorDetail } from '#lib/api.ts';
	import { localeName } from '#lib/lang.svelte.ts';
	import { locales } from '#lib/paraglide/runtime.js';
	import {
		listBroadcasts,
		getBroadcast,
		createBroadcast,
		updateBroadcast,
		deleteBroadcast,
		broadcastAction,
		previewAudience,
		listEmailTemplates,
		saveEmailTemplate,
		broadcastTranslation,
		deleteEmailTemplate,
		updateEmailTemplate,
		type EmailTemplate,
		type EmailTemplateBase,
		type TemplateCategory,
		type AdminBroadcast,
		type BroadcastActionName,
		type BroadcastAudience,
		type BroadcastCheck,
		type BroadcastBlock,
		type EmailBlock,
		MAX_EMAIL_BLOCKS,
		type BroadcastStatus
	} from '#lib/library-admin.ts';

	// The languages a broadcast can be composed in: every UI locale, named as the
	// language picker names it. Derived, so a new locale reaches the composer
	// without an edit here — this was a hand-kept third copy of the list.
	const LOCALES: { code: string; label: string }[] = locales.map((code) => ({
		code,
		label: localeName(code)
	}));
	const localeLabel = (code: string) =>
		LOCALES.find((l) => l.code === code)?.label ?? code;

	type Draft = {
		id: number;
		name: string;
		status: BroadcastStatus;
		from_address: string;
		audience: BroadcastAudience;
		subject: Record<string, string>;
		content: Record<string, BroadcastBlock>;
		scheduled_at: string | null;
		auto_key: string;
		// Server-computed, read-only here: the pre-send checklist and send progress.
		checks: BroadcastCheck[];
		progress: AdminBroadcast['progress'];
		status_reason: string;
		retryable: number;
		audience_count: number;
		locked: boolean;
		translations: NonNullable<AdminBroadcast['translations']>;
		languages: AdminBroadcast['languages'];
		strict_locale: boolean;
	};

	const list = adminResource(listBroadcasts, 'Something went wrong loading broadcasts.');

	let mode = $state<'list' | 'gallery' | 'edit'>('list');
	let draft = $state<Draft | null>(null);
	let editLocale = $state('en');
	let audienceCount = $state<number | null>(null);
	let busy = $state(false);
	let notice = $state('');
	let error = $state('');
	let scheduleAt = $state('');

	// Once a send has started (even paused), the copy and audience are frozen;
	// the server says so (`locked`) rather than this page re-deriving the rules.
	const readOnly = $derived(!!draft?.locked);
	const inFlight = $derived(draft?.status === 'sending' || draft?.status === 'paused');
	const processed = $derived(
		draft ? draft.progress.sent + draft.progress.skipped + draft.progress.failed : 0
	);
	const showProgress = $derived(
		inFlight || processed > 0
	);
	const draftLocales = $derived(draft ? Object.keys(draft.content) : []);

	function toDraft(b: AdminBroadcast): Draft {
		return {
			id: b.id,
			name: b.name,
			status: b.status,
			from_address: b.from_address ?? '',
			audience: { ...b.audience },
			subject: { ...b.subject },
			content: structuredClone(b.content ?? {}),
			scheduled_at: b.scheduled_at,
			auto_key: b.auto_key,
			checks: b.checks ?? [],
			progress: b.progress,
			status_reason: b.status_reason,
			retryable: b.retryable ?? 0,
			audience_count: b.audience_count,
			locked: b.locked,
			translations: b.translations ?? {},
			languages: b.languages,
			strict_locale: b.strict_locale
		};
	}

	async function openEditor(id: number) {
		reviewing = null;
		error = '';
		notice = '';
		try {
			const b = await getBroadcast(id);
			draft = toDraft(b);
			const locales = Object.keys(draft.content);
			editLocale = locales.includes(editLocale) ? editLocale : (locales[0] ?? 'en');
			await refreshCount();
			mode = 'edit';
		} catch (e) {
			error = apiErrorDetail(e);
		}
	}

	async function newBroadcast(template?: EmailTemplateBase) {
		if (busy) return; // a double click must not make two drafts
		busy = true;
		error = '';
		try {
			const b = await createBroadcast({
				name: template ? template.name : 'Untitled broadcast',
				subject: template?.subject ?? { en: '' },
				content: template?.content ?? { en: { preheader: '', blocks: [] } },
				audience: {}
			});
			await list.load();
			await openEditor(b.id);
		} catch (e) {
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	// --- Templates ------------------------------------------------------------
	const templates = adminResource(listEmailTemplates, "Couldn't load templates.");

	// The save / edit-template form: one small dialog for both.
	type TemplateForm = {
		id?: number;
		name: string;
		category: TemplateCategory;
		description: string;
	};
	let templateForm = $state<TemplateForm | null>(null);

	function saveAsTemplate() {
		if (!draft) return;
		templateForm = { name: draft.name, category: 'other', description: '' };
	}

	function editTemplate(t: EmailTemplate) {
		templateForm = { id: t.id, name: t.name, category: t.category, description: t.description };
	}

	async function submitTemplateForm() {
		const form = templateForm;
		if (!form || !form.name.trim()) return;
		busy = true;
		error = '';
		try {
			const fields = { name: form.name.trim(), category: form.category, description: form.description };
			if (form.id) {
				await updateEmailTemplate(form.id, fields);
				notice = `Template “${fields.name}” saved.`;
			} else if (draft) {
				if (!readOnly) await persist();
				await saveEmailTemplate({ ...fields, from_broadcast: draft.id });
				notice = `Saved as the template “${fields.name}”.`;
			}
			templateForm = null;
			await templates.load();
		} catch (e) {
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	async function removeTemplate(t: EmailTemplate) {
		if (!confirm(`Delete the template “${t.name}”? Broadcasts made from it are unaffected.`)) return;
		try {
			await deleteEmailTemplate(t.id);
			await templates.load();
		} catch (e) {
			error = apiErrorDetail(e);
		}
	}

	async function persist() {
		if (!draft) return;
		const b = await updateBroadcast(draft.id, {
			name: draft.name,
			subject: draft.subject,
			content: draft.content,
			audience: draft.audience,
			from_address: draft.from_address,
			strict_locale: draft.strict_locale
		});
		draft = toDraft(b);
	}

	async function save() {
		busy = true;
		error = '';
		notice = '';
		try {
			await persist();
			await list.load();
			notice = 'Saved.';
		} catch (e) {
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	async function refreshCount() {
		if (!draft) return;
		try {
			const r = await previewAudience(draft.audience);
			audienceCount = r.count;
		} catch {
			audienceCount = null;
		}
	}

	const CONFIRM: Partial<Record<BroadcastActionName, string>> = {
		cancel: 'Cancel this broadcast? Anyone already emailed stays emailed; nobody else will get it.'
	};

	/** At or above this many readers, sending takes typing the number back. */
	const TYPE_TO_SEND = 500;

	/**
	 * The last step before an email leaves: say exactly who it goes to (the
	 * audience count and the languages it's written in), and for a big send ask
	 * for the number to be typed back, so a mis-set audience can't go out on a
	 * reflex click. Returns false to stop.
	 */
	function confirmSend(action: 'send' | 'schedule'): boolean {
		if (!draft) return false;
		const n = audienceCount ?? draft.audience_count;
		const count = n.toLocaleString('en');
		const langs = draftLocales.map(localeLabel).join(', ') || 'no language yet';
		const when =
			action === 'send'
				? 'now (in batches, starting on the next email run)'
				: `at ${scheduleAt ? new Date(scheduleAt).toLocaleString() : 'the chosen time'}`;
		const summary = `“${draft.name || 'Untitled'}” will go to about ${count} reader${n === 1 ? '' : 's'}, written in ${langs}, ${when}.`;
		if (n < TYPE_TO_SEND) return confirm(`${summary}\n\n${action === 'send' ? 'Send it?' : 'Schedule it?'}`);
		const typed = prompt(`${summary}\n\nType ${count} to confirm.`);
		if (typed === null) return false;
		if (typed.replace(/[,\s]/g, '') !== String(n)) {
			error = `Not sent: you typed “${typed}”, not ${count}.`;
			return false;
		}
		return true;
	}

	async function act(action: BroadcastActionName, extra: { override_guardrail?: boolean } = {}) {
		if (!draft) return;
		if ((action === 'send' || action === 'schedule') && !confirmSend(action)) return;
		if (CONFIRM[action] && !confirm(CONFIRM[action])) return;
		busy = true;
		error = '';
		notice = '';
		try {
			if (!readOnly) await persist(); // persist edits first (a started send is frozen)
			const body =
				action === 'schedule' && scheduleAt
					? { scheduled_at: new Date(scheduleAt).toISOString() }
					: extra;
			const res = await broadcastAction(draft.id, action, body);
			draft = toDraft(res);
			notice =
				action === 'test'
					? `Test sent to ${res.sent_to ?? 'your address'}.`
					: {
							send: 'Queued. It sends in batches, starting on the next email run (every 15 minutes); progress shows below.',
					schedule: 'Scheduled.',
					cancel: 'Canceled.',
					pause: 'Paused. Nobody else is emailed until you resume.',
							resume: 'Resumed. Sending continues on the next email run.',
							retry_failed: 'Queued. The failed emails are sent again on the next email run.'
						}[action];
			await list.load();
		} catch (e) {
			const body = e instanceof ApiError ? (e.body as { checks?: BroadcastCheck[]; needs_override?: boolean }) : undefined;
			if (body?.checks && draft) draft.checks = body.checks;
			if (action === 'resume' && body?.needs_override) {
				busy = false; // not left spinning behind the native dialog
				if (confirm(`${apiErrorDetail(e)}\n\nResume anyway?`)) await act('resume', { override_guardrail: true });
				return;
			}
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	// While a send is running, refresh its progress (and catch a guardrail pause).
	// Progress only moves at batch checkpoints, so every 30 s is plenty, and a
	// hidden tab doesn't poll.
	$effect(() => {
		if (mode !== 'edit' || draft?.status !== 'sending') return;
		const id = draft.id;
		const timer = setInterval(async () => {
			if (document.hidden) return;
			try {
				const b = await getBroadcast(id);
				if (draft?.id === id) draft = toDraft(b);
			} catch {
				/* keep the last known state; the next tick retries */
			}
		}, 30000);
		return () => clearInterval(timer);
	});

	// `?id=` opens that broadcast straight away — how the Automated emails page
	// links to a campaign it built.
	let openedFromLink = false;
	$effect(() => {
		const id = Number(page.url.searchParams.get('id'));
		if (!id || openedFromLink || !list.data) return;
		openedFromLink = true;
		untrack(() => openEditor(id));
	});

	/** Approve a campaign the system built: schedule it for the time it was
	 *  built for (or now, if that has passed). */
	async function approveBuilt() {
		if (!draft) return;
		const meant = draft.scheduled_at ? new Date(draft.scheduled_at) : new Date();
		const at = meant.getTime() > Date.now() ? meant : new Date(Date.now() + 60_000);
		if (!confirm(`Approve and send it ${at.toLocaleString()}?`)) return;
		busy = true;
		error = '';
		notice = '';
		try {
			if (!readOnly) await persist();
			draft = toDraft(await broadcastAction(draft.id, 'schedule', { scheduled_at: at.toISOString() }));
			notice = 'Approved. It goes out at the scheduled time.';
			await list.load();
		} catch (e) {
			const body = e instanceof ApiError ? (e.body as { checks?: BroadcastCheck[] }) : undefined;
			if (body?.checks && draft) draft.checks = body.checks;
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	async function removeBroadcast() {
		if (!draft) return;
		const prompt = draft.auto_key
			? 'Skip this one? It is kept as canceled, so it isn’t built again.'
			: 'Delete this draft? This cannot be undone.';
		if (!confirm(prompt)) return;
		busy = true;
		try {
			await deleteBroadcast(draft.id);
			await list.load();
			mode = 'list';
			draft = null;
		} catch (e) {
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	/** Add a language, starting from a copy of the one on screen: the layout and
	 *  library blocks carry over (each renders that language's own edition), and
	 *  only the words need translating. */
	function addLocale(code: string) {
		if (!draft || draft.content[code]) return;
		draft.subject[code] = '';
		draft.content[code] = $state.snapshot(draft.content[editLocale]) ?? { preheader: '', blocks: [] };
		editLocale = code;
	}

	// --- AI-drafted translations (a job for a worker session; see the backend's
	// emails/translation_jobs.py). A draft blocks sending until approved here.
	const translationOf = (code: string) => draft?.translations[code];
	const pendingLocales = $derived(
		Object.entries(draft?.translations ?? {})
			.filter(([, t]) => t.state === 'requested')
			.map(([code]) => code)
	);

	async function translation(action: 'request' | 'fetch' | 'approve', code: string, from?: string) {
		if (!draft) return;
		if (action === 'request' && !confirm(`Ask for ${translationOf(code)?.state === 'requested' ? 'a new' : 'an'} AI draft in ${localeLabel(code)}? It goes to the translation queue (replacing any open request); check back once a worker has run.`)) return;
		busy = true;
		error = '';
		notice = '';
		try {
			// Save first: a request is made from what is saved, and the reply
			// replaces this page's copy (unsaved edits would be lost).
			if (!readOnly) await persist();
			const source = from ?? (editLocale in draft.content && !translationOf(editLocale) ? editLocale : 'en');
			const b = await broadcastTranslation(draft.id, action, code, action === 'request' ? source : undefined);
			draft = toDraft(b);
			const state = draft.translations[code]?.state;
			notice = {
				request: `${localeLabel(code)} draft requested — it's in the translation queue.`,
				fetch: state === 'draft' ? `${localeLabel(code)} draft is in. Read it, edit it if you like, then approve it.` : `${localeLabel(code)} isn't back yet.`,
				approve: `${localeLabel(code)} approved.`
			}[action];
			if (action === 'fetch' && state === 'draft') editLocale = code;
		} catch (e) {
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	// --- Every language at once (emails/languages.py) -------------------------
	let reviewing = $state<string | null>(null);

	async function allLanguages(action: 'request_all' | 'fetch_all') {
		if (!draft) return;
		if (action === 'request_all' && !confirm(`Ask for AI drafts of the ${draft.languages?.missing.length ?? 0} missing languages? Each goes to the translation queue; check back once a worker has run.`)) return;
		busy = true;
		error = '';
		notice = '';
		try {
			if (!readOnly) await persist(); // drafts are made from what is saved
			const res = await broadcastTranslation(draft.id, action);
			draft = toDraft(res);
			const outcome = Object.entries(res.outcome ?? {});
			const problems = outcome.filter(([, v]) => !['requested', 'draft'].includes(v));
			const done = outcome.filter(([, v]) => v === (action === 'request_all' ? 'requested' : 'draft')).map(([c]) => localeLabel(c));
			notice =
				action === 'request_all'
					? `Asked for ${done.length} AI draft${done.length === 1 ? '' : 's'}.`
					: done.length
						? `Back and waiting for your review: ${done.join(', ')}.`
						: 'No drafts are back yet.';
			if (problems.length) error = problems.map(([c, why]) => `${localeLabel(c)}: ${why}`).join(' · ');
		} catch (e) {
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	async function setStrict(strict: boolean) {
		if (!draft || readOnly) return;
		const was = draft.strict_locale;
		draft.strict_locale = strict;
		busy = true;
		error = '';
		notice = '';
		try {
			await persist(); // saves the rest of the email too, like Save
			notice = strict ? 'Readers whose language isn’t ready won’t get it.' : 'Readers whose language isn’t ready get the English version.';
		} catch (e) {
			if (draft) draft.strict_locale = was;
			error = apiErrorDetail(e);
		} finally {
			busy = false;
		}
	}

	/** The language a reviewed draft was translated from (its left column). */
	const reviewSource = $derived(
		reviewing ? (draft?.translations[reviewing]?.source_locale ?? draft?.languages?.source ?? null) : null
	);

	async function approveReviewed() {
		if (!reviewing) return;
		const code = reviewing;
		await translation('approve', code);
		if (draft?.translations[code]?.state === 'approved') {
			reviewing = null;
			editLocale = code;
		}
	}

	// --- Merge tags: "Insert tag" fills the text field focused last ----------
	let tagTarget: HTMLInputElement | HTMLTextAreaElement | null = null;
	function trackTagTarget(e: FocusEvent) {
		const el = e.target;
		// Only fields whose words are filled per reader (marked data-tags) — never
		// a link path or a picture address.
		if ((el instanceof HTMLTextAreaElement || el instanceof HTMLInputElement) && el.dataset.tags !== undefined) {
			tagTarget = el;
		}
	}

	// --- "Insert from the library" (a drawer beside the designer) ------------
	let libraryOpen = $state(false);

	function insertBlock(block: EmailBlock): boolean {
		const content = draft?.content[editLocale];
		if (!content || readOnly) return false;
		if (content.blocks.length >= MAX_EMAIL_BLOCKS) {
			error = `An email holds at most ${MAX_EMAIL_BLOCKS} blocks; remove one first.`;
			return false;
		}
		content.blocks = [...content.blocks, block];
		return true;
	}

	function switchLocale(code: string) {
		editLocale = code;
	}

	// How each pre-send check level reads in the checklist.
	const LEVEL: Record<BroadcastCheck['level'], { cls: string; label: string; glyph: string }> = {
		error: { cls: 'bg-danger/15 text-danger', label: 'Must fix', glyph: '!' },
		warning: { cls: 'bg-warning/15 text-warning', label: 'Warning', glyph: '?' },
		ok: { cls: 'bg-accent-soft text-accent', label: 'OK', glyph: '✓' }
	};

	// A language waiting on an AI draft is added by its draft, not by hand.
	const availableToAdd = $derived(LOCALES.filter((l) => !draft?.content[l.code] && !pendingLocales.includes(l.code)));
	const statusTone: Record<BroadcastStatus, string> = {
		draft: 'bg-surface-2 text-muted',
		scheduled: 'bg-accent-soft text-accent',
		sending: 'bg-accent-soft text-accent',
		paused: 'bg-warning/15 text-warning',
		sent: 'bg-surface-2 text-text',
		canceled: 'bg-surface-2 text-muted'
	};
</script>

<svelte:head><title>Admin · Compose email — Ochorus</title><meta name="robots" content="noindex" /></svelte:head>

<div class="mx-auto max-w-6xl px-5 py-10">
	<header class="mb-6">
		<p class="eyebrow mb-2 text-accent">Admin</p>
		<h1 class="text-h1">Compose email</h1>
		<p class="mt-2 max-w-prose text-body text-muted">
			Write and send a broadcast to a segment of readers. Opted-out and suppressed readers are always excluded automatically.
		</p>
	</header>

	{#if error}
		<div class="mb-4 rounded-card border border-danger/40 bg-danger/10 p-3 text-small text-danger">{error}</div>
	{/if}
	{#if notice}
		<div class="mb-4 rounded-card border border-border bg-surface-2 p-3 text-small text-text">{notice}</div>
	{/if}

	{#if mode === 'list'}
		<AdminGate resource={list} errorTitle="Couldn't load broadcasts">
			{#snippet children(d)}
				<div class="mb-4 flex justify-end">
					<button class="btn btn-primary btn-sm" onclick={() => (mode = 'gallery')}>New broadcast</button>
				</div>
				{#if d.broadcasts.length === 0}
					<div class="rounded-card border border-border bg-surface p-8 text-center">
						<p class="text-h3">No broadcasts yet</p>
						<p class="mt-1 text-body text-muted">Create one to send an update or showcase to readers.</p>
					</div>
				{:else}
					<div class="overflow-x-auto rounded-card border border-border bg-surface">
						<table class="w-full text-small">
							<thead>
								<tr class="border-b border-border text-left text-muted">
									<th class="p-3 font-semibold">Name</th>
									<th class="p-3 font-semibold">Status</th>
									<th class="p-3 font-semibold">Languages</th>
									<th class="p-3 text-right font-semibold">Audience</th>
									<th class="p-3"></th>
								</tr>
							</thead>
							<tbody>
								{#each d.broadcasts as b (b.id)}
									<tr class="border-b border-border/50">
										<td class="p-3 font-medium text-text">{b.name}</td>
										<td class="p-3"><span class="rounded-full px-2 py-0.5 text-micro {statusTone[b.status]}">{b.status}</span></td>
										<td class="p-3 text-muted">{b.locales.join(', ') || '—'}</td>
										<td class="p-3 text-right tabular-nums">{b.audience_count}</td>
										<td class="p-3 text-right"><button class="btn btn-ghost btn-sm" onclick={() => openEditor(b.id)}>Open</button></td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
			{/snippet}
		</AdminGate>
	{:else if mode === 'gallery'}
		<div class="mb-4">
			<button class="btn btn-ghost btn-sm" onclick={() => (mode = 'list')}>← All broadcasts</button>
		</div>
		<AdminGate resource={templates} errorTitle="Couldn't load templates">
			{#snippet children(t)}
				<EmailTemplateGallery
					data={t}
					{busy}
					onUse={(tpl) => newBroadcast(tpl)}
					onBlank={() => newBroadcast()}
					onEdit={editTemplate}
					onDelete={removeTemplate}
				/>
			{/snippet}
		</AdminGate>
	{:else if draft}
		<div class="mb-4 flex items-center justify-between">
			<button class="btn btn-ghost btn-sm" onclick={() => { mode = 'list'; draft = null; }}>← All broadcasts</button>
			<span class="rounded-full px-2 py-0.5 text-micro {statusTone[draft.status]}">{draft.status}</span>
		</div>

		{#if readOnly}
			<p class="mb-4 text-small text-muted">
				{inFlight
					? 'Sending has started, so the email and its audience are locked.'
					: 'This broadcast has been sent and is read-only.'}
			</p>
		{:else if draft.auto_key && draft.status === 'draft'}
			<div class="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-md bg-warning/10 p-3 text-small">
				<span class="text-warning">
					Built automatically{draft.scheduled_at ? ` for ${new Date(draft.scheduled_at).toLocaleString()}` : ''}. Read it, edit
					anything you like, then approve it — nothing is sent until you do.
					{#if draft.status_reason && !draft.status_reason.startsWith('Built automatically')}
						<span class="mt-1 block font-semibold">{draft.status_reason}</span>
					{/if}
				</span>
				<button class="btn btn-primary btn-sm" onclick={approveBuilt} disabled={busy}>Approve</button>
			</div>
		{:else if draft.status_reason}
			<p class="mb-4 rounded-md bg-warning/10 p-2 text-small text-warning">{draft.status_reason}</p>
		{/if}

		<!-- Name -->
		<label class="mb-4 block">
			<span class="mb-1 block text-small font-semibold text-text">Name (internal)</span>
			<input class="w-full rounded-md border border-border bg-surface p-2 text-body" bind:value={draft.name} disabled={readOnly} />
		</label>

		<!-- Audience -->
		<section class="mb-5 rounded-card border border-border bg-surface p-4">
			<div class="mb-3 flex items-baseline justify-between">
				<h2 class="text-h3">Audience</h2>
				<span class="text-small text-muted">{audienceCount === null ? '—' : `${audienceCount} readers`}</span>
			</div>
			<div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
				<label class="block">
					<span class="mb-1 block text-micro text-muted">Language</span>
					<select class="w-full rounded-md border border-border bg-surface p-2 text-small" bind:value={draft.audience.locale} onchange={refreshCount} disabled={readOnly}>
						<option value={undefined}>Any</option>
						{#each LOCALES as l (l.code)}<option value={l.code}>{l.label}</option>{/each}
					</select>
				</label>
				<label class="block">
					<span class="mb-1 block text-micro text-muted">Activity</span>
					<select class="w-full rounded-md border border-border bg-surface p-2 text-small" bind:value={draft.audience.activity} onchange={refreshCount} disabled={readOnly}>
						<option value={undefined}>Any</option>
						<option value="active_7d">Active last 7 days</option>
						<option value="active_30d">Active last 30 days</option>
						<option value="lapsed_30d">Lapsed 30+ days</option>
						<option value="never_seen">Never seen</option>
					</select>
				</label>
				<label class="block">
					<span class="mb-1 block text-micro text-muted">Reading plan</span>
					<select class="w-full rounded-md border border-border bg-surface p-2 text-small" value={draft.audience.has_plan === undefined ? '' : String(draft.audience.has_plan)} onchange={(e) => { const v = (e.currentTarget as HTMLSelectElement).value; draft!.audience.has_plan = v === '' ? undefined : v === 'true'; refreshCount(); }} disabled={readOnly}>
						<option value="">Any</option>
						<option value="true">Has a plan</option>
						<option value="false">No plan</option>
					</select>
				</label>
				<label class="block">
					<span class="mb-1 block text-micro text-muted">Sign-up prompt</span>
					<input class="w-full rounded-md border border-border bg-surface p-2 text-small" bind:value={draft.audience.signup_variant} onblur={refreshCount} placeholder="any" disabled={readOnly} />
				</label>
			</div>
		</section>

		{#if draft.languages}
			<EmailLanguagesPanel
				overview={draft.languages}
				{busy}
				{readOnly}
				onRequestAll={() => allLanguages('request_all')}
				onFetchAll={() => allLanguages('fetch_all')}
				onRequest={(code) => translation('request', code, draft?.languages?.source ?? undefined)}
				onReview={(code) => (reviewing = code)}
				onOpen={(code) => { reviewing = null; editLocale = code; }}
				onStrict={setStrict}
			/>
		{/if}

		{#if reviewing && reviewSource && draft.content[reviewing] && draft.content[reviewSource]}
			{@const code = reviewing}
			<EmailTranslationReview
				sourceName={localeLabel(reviewSource)}
				targetName={localeLabel(code)}
				sourceSubject={draft.subject[reviewSource] ?? ''}
				source={draft.content[reviewSource]}
				subject={draft.subject[code] ?? ''}
				target={draft.content[code]}
				wordFields={draft.languages?.word_fields ?? []}
				onSubject={(v) => (draft!.subject[code] = v)}
				onPreheader={(v) => (draft!.content[code].preheader = v)}
				onWord={(i, f, v) => (draft!.content[code].blocks[i] = { ...draft!.content[code].blocks[i], [f]: v } as EmailBlock)}
				{busy}
				onApprove={approveReviewed}
				onClose={() => { editLocale = reviewing!; reviewing = null; }}
			/>
		{/if}

		<!-- Content per language -->
		<section class="mb-5 rounded-card border border-border bg-surface p-4" onfocusin={trackTagTarget}>
			<div class="mb-3 flex flex-wrap items-center gap-2">
				<h2 class="mr-2 text-h3">Content</h2>
				{#if !readOnly && draft.content[editLocale]}
					<button class="btn btn-ghost btn-sm" onclick={() => (libraryOpen = !libraryOpen)} aria-expanded={libraryOpen}>Insert from the library</button>
					<MergeTagMenu getTarget={() => tagTarget} />
				{/if}
				{#each draftLocales as code (code)}
					<button class="rounded-full border px-2.5 py-0.5 text-micro {code === editLocale ? 'border-accent bg-accent-soft text-accent' : 'border-border text-muted'}" onclick={() => switchLocale(code)}>{localeLabel(code)}</button>
				{/each}
				{#if !readOnly && availableToAdd.length}
					<select class="rounded-md border border-border bg-surface p-1 text-micro" onchange={(e) => { addLocale((e.currentTarget as HTMLSelectElement).value); (e.currentTarget as HTMLSelectElement).value = ''; }}>
						<option value="">+ Add language</option>
						{#each availableToAdd as l (l.code)}<option value={l.code}>{l.label}</option>{/each}
					</select>
					<select class="rounded-md border border-border bg-surface p-1 text-micro" aria-label="Draft a language with AI" disabled={busy} onchange={(e) => { const v = (e.currentTarget as HTMLSelectElement).value; (e.currentTarget as HTMLSelectElement).value = ''; if (v) translation('request', v); }}>
						<option value="">✦ Draft with AI</option>
						{#each availableToAdd.filter((l) => l.code !== 'en' && !translationOf(l.code)) as l (l.code)}<option value={l.code}>{l.label}</option>{/each}
					</select>
				{/if}
			</div>

			{#each pendingLocales as code (code)}
				<div class="mb-2 flex flex-wrap items-center gap-2 rounded-md bg-surface-2 p-2 text-small">
					<span class="text-text">{localeLabel(code)}: AI draft requested</span>
					<a class="text-micro text-accent hover:underline" href={translationOf(code)?.url} target="_blank" rel="noopener">issue #{translationOf(code)?.issue}</a>
					<button class="btn btn-ghost btn-sm" onclick={() => translation('fetch', code)} disabled={busy}>Check for the draft</button>
					<button class="btn btn-ghost btn-sm" onclick={() => translation('request', code)} disabled={busy || readOnly}>Ask again</button>
				</div>
			{/each}

			{#if translationOf(editLocale)?.state === 'draft'}
				<div class="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-md bg-warning/10 p-3 text-small">
					<span class="text-warning">AI draft — read it, edit anything that's off, then approve it. It can't be sent until you do.</span>
					<button class="btn btn-primary btn-sm" onclick={() => translation('approve', editLocale)} disabled={busy}>Approve {localeLabel(editLocale)}</button>
				</div>
			{:else if translationOf(editLocale)?.state === 'approved'}
				<p class="mb-3 text-micro text-muted">AI draft, approved{translationOf(editLocale)?.approved_by ? ` by ${translationOf(editLocale)?.approved_by}` : ''}.</p>
			{/if}
			{#if translationOf(editLocale)?.stale}
				<p class="mb-3 rounded-md bg-warning/10 p-2 text-small text-warning">The {localeLabel(translationOf(editLocale)?.source_locale ?? 'en')} text changed after this translation was drafted.</p>
			{/if}

			{#if draft.content[editLocale]}
				<div class="mb-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
					<label class="block">
						<span class="mb-1 block text-micro text-muted">Subject line</span>
						<input class="w-full rounded-md border border-border bg-surface p-2 text-body" bind:value={draft.subject[editLocale]} disabled={readOnly} data-tags />
					</label>
					<label class="block">
						<span class="mb-1 block text-micro text-muted">Inbox preview text (optional)</span>
						<input class="w-full rounded-md border border-border bg-surface p-2 text-body" bind:value={draft.content[editLocale].preheader} disabled={readOnly} data-tags placeholder="Shown after the subject in most inboxes" />
					</label>
				</div>
				<div class="grid grid-cols-1 gap-5 lg:grid-cols-2">
					<EmailBlocksEditor bind:blocks={draft.content[editLocale].blocks} locale={editLocale} localeName={localeLabel(editLocale)} disabled={readOnly} />
					<EmailPreview locale={editLocale} subject={draft.subject[editLocale] ?? ''} content={draft.content[editLocale]} />
				</div>
			{/if}
		</section>

		{#if showProgress}
			<!-- Send progress -->
			<section class="mb-5 rounded-card border border-border bg-surface p-4" aria-live="polite">
				<div class="mb-2 flex flex-wrap items-baseline justify-between gap-2">
					<h2 class="text-h3">Sending</h2>
					<span class="text-small text-muted tabular-nums">{processed} of about {draft.audience_count} readers processed</span>
				</div>
				<div class="h-2 overflow-hidden rounded-full bg-surface-2">
					<div class="h-full rounded-full bg-accent" style="width: {Math.min(100, draft.audience_count ? (processed / draft.audience_count) * 100 : 100)}%"></div>
				</div>
				<p class="mt-2 text-small text-muted tabular-nums">
					{draft.progress.sent} sent · {draft.progress.skipped} skipped (opted out or no address) · {draft.progress.failed} failed
				</p>
				{#if draft.status === 'paused' && draft.status_reason}
					<p class="mt-2 rounded-md bg-warning/10 p-2 text-small text-warning">{draft.status_reason}</p>
				{/if}
				{#if inFlight}
					<div class="mt-3 flex flex-wrap gap-2">
						{#if draft.status === 'sending'}
							<button class="btn btn-ghost btn-sm" onclick={() => act('pause')} disabled={busy}>Pause</button>
						{:else}
							<button class="btn btn-primary btn-sm" onclick={() => act('resume')} disabled={busy}>Resume</button>
						{/if}
						<button class="btn btn-ghost btn-sm text-danger" onclick={() => act('cancel')} disabled={busy}>Cancel sending</button>
					</div>
				{:else if draft.retryable > 0}
					<!-- Only the readers it failed to reach; nobody gets it twice. -->
					<button class="btn btn-ghost btn-sm mt-3" onclick={() => act('retry_failed')} disabled={busy}>
						Retry {draft.retryable} failed
					</button>
				{/if}
			</section>
		{/if}

		{#if !readOnly && draft.checks.length}
			<!-- Pre-send checks -->
			<section class="mb-5 rounded-card border border-border bg-surface p-4">
				<div class="mb-2 flex items-baseline justify-between gap-2">
					<h2 class="text-h3">Before you send</h2>
					<span class="text-small text-muted">Saved version · save to re-check</span>
				</div>
				<ul class="space-y-1.5">
					{#each draft.checks as c (c.code)}
						<li class="flex gap-2 text-small">
							<span
								class="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-micro font-bold {LEVEL[c.level].cls}"
								aria-label={LEVEL[c.level].label}
							>{LEVEL[c.level].glyph}</span>
							<span class={c.level === 'ok' ? 'text-muted' : 'text-text'}>{c.message}</span>
						</li>
					{/each}
				</ul>
			</section>
		{/if}

		<!-- From + actions -->
		<section class="mb-5 rounded-card border border-border bg-surface p-4">
			<label class="mb-4 block">
				<span class="mb-1 block text-micro text-muted">From address (optional — defaults to the site's)</span>
				<input class="w-full rounded-md border border-border bg-surface p-2 text-small" bind:value={draft.from_address} placeholder="Ochorus <hello@news.ochorus.com>" disabled={readOnly} />
			</label>

			{#if !readOnly}
				<div class="flex flex-wrap items-center gap-2">
					<button class="btn btn-primary btn-sm" onclick={save} disabled={busy}>Save</button>
					<button class="btn btn-ghost btn-sm" onclick={() => act('test')} disabled={busy}>Send test to me</button>
					<button class="btn btn-ghost btn-sm" onclick={saveAsTemplate} disabled={busy}>Save as template</button>
					<span class="mx-1 h-5 w-px bg-border"></span>
					<input type="datetime-local" class="rounded-md border border-border bg-surface p-1.5 text-small" bind:value={scheduleAt} />
					<!-- Not disabled on the checks: they describe the last SAVED version, and
					     act() saves first, then the server re-checks and refuses with the list. -->
					<button class="btn btn-ghost btn-sm" onclick={() => act('schedule')} disabled={busy || !scheduleAt}>Schedule</button>
					<button class="btn btn-primary btn-sm" onclick={() => act('send')} disabled={busy}>Send now</button>
					<span class="mx-1 h-5 w-px bg-border"></span>
					{#if draft.status === 'scheduled'}
						<button class="btn btn-ghost btn-sm" onclick={() => act('cancel')} disabled={busy}>Cancel schedule</button>
					{/if}
					<button class="btn btn-ghost btn-sm text-danger" onclick={removeBroadcast} disabled={busy}>Delete</button>
				</div>
			{/if}
		</section>
	{/if}
</div>

{#if templateForm}
	<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" role="presentation">
		<div class="w-full max-w-md rounded-card bg-surface p-5" role="dialog" aria-modal="true" aria-labelledby="template-form-title">
		<form
			onsubmit={(e) => {
				e.preventDefault();
				submitTemplateForm();
			}}
		>
			<h2 id="template-form-title" class="mb-3 text-h3">{templateForm.id ? 'Edit template' : 'Save as a template'}</h2>
			<label class="mb-3 block">
				<span class="mb-1 block text-small font-semibold text-text">Name</span>
				<input class="w-full rounded-md border border-border bg-surface p-2 text-body" bind:value={templateForm.name} required />
			</label>
			<label class="mb-3 block">
				<span class="mb-1 block text-small font-semibold text-text">Kind</span>
				<select class="w-full rounded-md border border-border bg-surface p-2 text-small" bind:value={templateForm.category}>
					{#each templates.data?.categories ?? [] as c (c.key)}<option value={c.key}>{c.label}</option>{/each}
				</select>
			</label>
			<label class="mb-4 block">
				<span class="mb-1 block text-small font-semibold text-text">What it’s for (optional)</span>
				<input class="w-full rounded-md border border-border bg-surface p-2 text-small" bind:value={templateForm.description} maxlength="300" placeholder="e.g. Our launch email for a new translation" />
			</label>
			<div class="flex justify-end gap-2">
				<button type="button" class="btn btn-ghost btn-sm" onclick={() => (templateForm = null)}>Cancel</button>
				<button type="submit" class="btn btn-primary btn-sm" disabled={busy || !templateForm.name.trim()}>Save</button>
			</div>
		</form>
		</div>
	</div>
{/if}

{#if libraryOpen && draft && !readOnly && draft.content[editLocale]}
	<div class="fixed inset-y-0 right-0 z-40 w-full max-w-md border-l border-border bg-surface p-4 shadow-xl">
		<EmailLibraryPanel locale={editLocale} localeName={localeLabel(editLocale)} onInsert={insertBlock} onClose={() => (libraryOpen = false)} />
	</div>
{/if}
