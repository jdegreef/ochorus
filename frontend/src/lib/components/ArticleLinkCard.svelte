<script lang="ts">
	import Arrow from '#lib/components/Arrow.svelte';
	import type { ArticleLink } from '#lib/library-public.ts';
	import { localizeHref } from '#lib/href.ts';

	let { article, cta }: { article: ArticleLink; cta: string } = $props();
</script>

<!-- An article surfaced on a page that is NOT the articles index: an
     author's articles on their own page. (The book page's reader's guide is
     an inline link in About since design review #9.)

     Deliberately not ArticleCard. That one owns an <h2>, which here would sit
     inside a section that already has one and break the heading hierarchy
     (page-design D1) — and it needs `word_count` for its reading time, which
     the three-field ArticleLink payload does not carry. So the title is a
     `text-h3` span, and the card rides the shared `.card-tint` hover recipe
     (border→accent, ground→surface-2, no lift) so it warms exactly like every
     other row card (page-design D3/H1). -->
<a
	href={localizeHref(`/articles/${article.slug}/`)}
	class="card-tint block rounded-card border border-border bg-surface p-4"
>
	<span class="text-h3">{article.h1}</span>
	{#if article.description}
		<span class="mt-1 block text-body text-muted">{article.description}</span>
	{/if}
	<span class="mt-2 block text-body text-accent">{cta}&nbsp;<Arrow /></span>
</a>
