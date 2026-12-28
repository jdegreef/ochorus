<script lang="ts">
	// The launch steps that happen outside the app (backend `golive_steps`):
	// each says where to do it, carries any text to copy, and is ticked by hand.
	// They don't gate Go live — some can only happen after it.
	import { getGoLiveSteps, markGoLiveStep, type GoLiveStep } from '#lib/library-admin.ts';

	let { code, canEdit }: { code: string; canEdit: boolean } = $props();

	let steps = $state<GoLiveStep[] | null>(null);
	let error = $state<string | null>(null);
	let busy = $state<string | null>(null);
	let copied = $state<string | null>(null);

	const open = $derived(steps ? steps.filter((s) => !s.done).length : 0);

	async function load(c: string) {
		error = null;
		try {
			steps = (await getGoLiveSteps(c)).steps;
		} catch (e) {
			error = e instanceof Error ? e.message : 'Could not load the launch steps.';
		}
	}

	$effect(() => {
		load(code);
	});

	async function toggle(s: GoLiveStep) {
		busy = s.id;
		error = null;
		try {
			await markGoLiveStep(code, s.id, !s.done);
			await load(code);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Could not save that.';
		} finally {
			busy = null;
		}
	}

	async function copy(s: GoLiveStep) {
		try {
			await navigator.clipboard.writeText(s.copy);
			copied = s.id;
			setTimeout(() => (copied = copied === s.id ? null : copied), 1500);
		} catch {
			error = 'Copy failed. Select the text and copy it by hand.';
		}
	}
</script>

<div class="mt-4 border-t border-border pt-3">
	<h3 class="text-body font-semibold">
		Outside the app
		{#if steps}<span class="text-small font-normal text-muted">
				({open ? `${open} to do` : 'all done'})
			</span>{/if}
	</h3>
	<p class="mb-2 text-small text-muted">
		The launch steps in other dashboards. They don't block Go live.
	</p>
	{#if error}<p class="text-small text-warning">{error}</p>{/if}
	{#if steps}
		<ul class="space-y-3">
			{#each steps as s (s.id)}
				<li class="flex gap-3">
					<input
						type="checkbox"
						class="mt-1"
						checked={s.done}
						disabled={!canEdit || busy === s.id}
						onchange={() => toggle(s)}
						aria-label={s.title}
					/>
					<div class="min-w-0 flex-1">
						<p class="text-body {s.done ? 'text-muted line-through' : ''}">{s.title}</p>
						<p class="text-small text-muted">{s.why}</p>
						<p class="text-small text-muted"><span class="font-semibold">Where:</span> {s.where}</p>
						{#if s.copy}
							<div class="mt-1 flex items-start gap-2">
								<code
									class="block max-h-20 flex-1 overflow-auto rounded bg-bg p-2 text-small break-all"
								>
									{s.copy}
								</code>
								<button
									class="rounded-full border border-border px-3 py-1 text-small font-semibold text-muted hover:text-text"
									onclick={() => copy(s)}
								>
									{copied === s.id ? 'Copied' : 'Copy'}
								</button>
							</div>
						{/if}
						{#if s.done && s.by}
							<p class="text-small text-muted">
								Ticked by {s.by}{s.at ? ` on ${new Date(s.at).toLocaleDateString()}` : ''}
							</p>
						{/if}
					</div>
				</li>
			{/each}
		</ul>
	{:else if !error}
		<p class="text-small text-muted">Loading…</p>
	{/if}
</div>
