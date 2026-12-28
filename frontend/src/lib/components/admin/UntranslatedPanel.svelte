<!--
	A work's "Not yet translated" section: every target language with no edition,
	where its translation job stands, a Translate button where one can be filed,
	and — for someone who may queue translations — the batch controls and a
	"Translate into all" press. Shared by the book and sermon admin pages
	(backend `detail._untranslated`).
-->
<script lang="ts">
	import { JOB_TONE_CLASS, jobStatusMeta } from '#lib/adminActivity.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import JobBatchControls from '#lib/components/admin/JobBatchControls.svelte';
	import { batchId, jobOptions, type BatchSettings } from '#lib/jobBatch.ts';
	import { createAdminTranslationJob, type AdminUntranslated } from '#lib/library-admin.ts';

	let {
		kind,
		slug,
		untranslated
	}: { kind: 'book' | 'sermon'; slug: string; untranslated: AdminUntranslated } = $props();

	type Missing = AdminUntranslated['languages'][number];
	// A job filed from this page, by language: the stage it now holds, or the
	// error the POST answered. The list itself is the load's; this overlays it.
	let filed = $state<Record<string, { stage?: 'queued'; error?: string }>>({});
	let filing = $state<Record<string, boolean>>({});
	const stageOf = (m: Missing) => filed[m.code]?.stage ?? m.job_status;
	// A job can be filed when nothing is in flight: never filed, or one that
	// closed without shipping. The backend's duplicate guard is the real check.
	const canFile = (m: Missing) => {
		const st = stageOf(m);
		return (
			(st === 'none' || st === 'closed' || st === 'unknown') &&
			auth.can('translate', 'suggest', m.code)
		);
	};
	const fileable = $derived(untranslated.languages.filter(canFile));
	// How the next press ships. Into many languages, one PR per language is the
	// usual shape, so this starts at 1 rather than the remembered size.
	let batch = $state<BatchSettings>({ perPr: 1, urgent: false, note: '' });
	let fillingAll = $state(false);

	async function translate(m: Missing, batchOf = '') {
		filing[m.code] = true;
		try {
			await createAdminTranslationJob({
				type: kind,
				slug,
				language: m.code,
				...jobOptions(batch, batchOf)
			});
			filed[m.code] = { stage: 'queued' };
		} catch (e) {
			filed[m.code] = { error: e instanceof Error ? e.message : 'Could not file the job.' };
		} finally {
			filing[m.code] = false;
		}
	}

	/** File the work into every language still missing it, as one batch. */
	async function translateAll() {
		const todo = fileable;
		if (!todo.length) return;
		if (
			!confirm(
				`Queue ${slug} into ${todo.length} language${todo.length === 1 ? '' : 's'}` +
					`${batch.urgent ? ', urgent' : ''}? This opens ${todo.length} GitHub issue` +
					`${todo.length === 1 ? '' : 's'}.`
			)
		)
			return;
		fillingAll = true;
		const id = batchId(`${slug}-all`);
		try {
			// Sequential, like the language page's "Queue all": gentle on GitHub,
			// and each row shows its own result as it lands.
			for (const m of todo) await translate(m, id);
		} finally {
			fillingAll = false;
		}
	}
</script>

{#if untranslated.languages.length}
	<section
		id="untranslated"
		class="mt-8 scroll-mt-[calc(var(--appnav-h,0px)+1rem)] rounded-card border border-border bg-surface p-5"
	>
		<h2 class="text-h3">Not yet translated</h2>
		{#if untranslated.blocked}
			<p class="mt-1 text-small text-muted">
				This {kind} is under copyright, so no translation may be made of it.
			</p>
		{:else}
			<p class="mt-1 text-small text-muted">
				Where each language's translation job stands. Filing one opens a GitHub issue a worker picks
				up.
			</p>
			{#if auth.canQueueTranslations && fileable.length > 1}
				<div class="mt-3 flex flex-col gap-3">
					<JobBatchControls bind:settings={batch} />
					<div>
						<button
							class="btn btn-sm btn-primary"
							disabled={fillingAll}
							aria-busy={fillingAll ? 'true' : undefined}
							onclick={translateAll}
						>
							{#if fillingAll}<span class="btn-spinner" aria-hidden="true"></span>{/if}
							Translate into all {fileable.length} missing languages
						</button>
					</div>
				</div>
			{/if}
		{/if}
		<ul class="mt-3 divide-y divide-border rounded-card border border-border">
			{#each untranslated.languages as m (m.code)}
				{@const st = stageOf(m)}
				<li class="flex flex-wrap items-center justify-between gap-3 px-3 py-2">
					<span class="text-body text-text">
						{m.native_name} <span class="text-small text-muted">· {m.name} ({m.code})</span>
					</span>
					<span class="flex flex-wrap items-center gap-2 text-small">
						{#if st === 'none'}
							<span class="text-muted">Not filed</span>
						{:else}
							{@const js = jobStatusMeta(st, `${kind}:${slug}:${m.code}`)}
							<span
								class="rounded-full border px-2 py-0.5 text-micro font-semibold {JOB_TONE_CLASS[
									js.tone
								]}"
								title={js.hint}
							>
								{js.label}
							</span>
						{/if}
						{#if m.pr_url}
							<a href={m.pr_url} class="text-muted hover:text-accent" target="_blank" rel="noopener"
								>PR ↗</a
							>
						{/if}
						{#if m.issue_url}
							<a href={m.issue_url} class="text-muted hover:text-accent" target="_blank" rel="noopener"
								>issue ↗</a
							>
						{/if}
						{#if filed[m.code]?.error}<span class="text-danger">{filed[m.code].error}</span>{/if}
						{#if !untranslated.blocked && canFile(m)}
							<button
								class="btn btn-sm btn-ghost"
								onclick={() => translate(m)}
								disabled={filing[m.code]}
								aria-busy={filing[m.code] ? 'true' : undefined}
							>
								{#if filing[m.code]}<span class="btn-spinner" aria-hidden="true"></span>{/if}Translate
							</button>
						{/if}
					</span>
				</li>
			{/each}
		</ul>
	</section>
{/if}
