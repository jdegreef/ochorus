<script lang="ts">
	import AdminFrame from '$lib/components/admin/AdminFrame.svelte';
	import type { Snippet } from 'svelte';

	let { children }: { children: Snippet } = $props();
</script>

<AdminFrame>{@render children()}</AdminFrame>
