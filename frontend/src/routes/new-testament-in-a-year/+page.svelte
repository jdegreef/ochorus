<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { localizeHref } from '#lib/href.ts';
	import { PRINTED_PLAN_LINK } from '#lib/planTogether.ts';

	/**
	 * A short link printed on paper (Canvas Church Oak Bay's 2027 booklet): the
	 * New Testament with the Gospels woven through, read together Monday to
	 * Friday from 4 January 2027. The plan page's group banner then says which
	 * day it is, so the one code means "today" all year. A refresh in the
	 * prerendered HTML moves a scan at once; the client goto covers an in-app
	 * navigation, which a meta refresh does not see.
	 */
	const to = localizeHref(PRINTED_PLAN_LINK);
	onMount(() => goto(to, { replace: true }));
</script>

<svelte:head>
	<title>The New Testament in a Year — Ochorus</title>
	<meta name="robots" content="noindex" />
	<meta http-equiv="refresh" content={`0; url=${to}`} />
</svelte:head>

<!-- rel=external keeps the prerender crawl off the plan page: the build's API
     may not hold the plan yet on the deploy that brings it. -->
<div class="page-col px-5 py-10">
	<p class="text-body">
		<a class="text-accent" href={to} rel="external">The New Testament in a Year</a>
	</p>
</div>
