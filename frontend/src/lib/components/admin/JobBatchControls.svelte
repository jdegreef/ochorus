<script lang="ts">
	import { savePerPr, type BatchSettings } from '#lib/jobBatch.ts';

	// How the next queue press ships: items per PR (for "Queue all"), urgent
	// (taken before older jobs) and a note the worker reads. Folded by default so
	// it doesn't crowd the page; the summary says what is set.
	let { settings = $bindable() }: { settings: BatchSettings } = $props();

	const summary = $derived(
		[
			`${settings.perPr} per PR`,
			settings.urgent ? 'urgent' : '',
			settings.note.trim() ? 'with a note' : ''
		]
			.filter(Boolean)
			.join(' · ')
	);
</script>

<details class="rounded-card border border-border bg-surface px-4 py-2 text-small">
	<summary class="cursor-pointer font-semibold text-text">
		Queue settings <span class="font-normal text-muted">· {summary}</span>
	</summary>
	<div class="flex flex-wrap items-end gap-4 py-3">
		<label class="flex flex-col gap-1">
			<span class="font-semibold text-muted">Items per PR</span>
			<input
				type="number"
				min="1"
				max="30"
				class="w-20 rounded-md border border-border bg-surface px-2 py-1"
				bind:value={settings.perPr}
				onchange={() => savePerPr(settings.perPr)}
			/>
		</label>
		<label class="flex items-center gap-2 pb-1">
			<input type="checkbox" bind:checked={settings.urgent} />
			<span>Urgent: ahead of older jobs</span>
		</label>
		<label class="flex min-w-[16rem] flex-1 flex-col gap-1">
			<span class="font-semibold text-muted">Note for the worker</span>
			<input
				type="text"
				maxlength="500"
				placeholder="e.g. keep the Synodal wording where the author argues from it"
				class="rounded-md border border-border bg-surface px-2 py-1"
				bind:value={settings.note}
			/>
		</label>
	</div>
	<p class="pb-2 text-muted">
		"Queue all" files its jobs as one batch, shipped {settings.perPr} to a PR. A single Translate press
		files one job, with the urgent flag and note.
	</p>
</details>
