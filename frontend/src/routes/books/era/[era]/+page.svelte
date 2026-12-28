<script lang="ts">
	import BookHubPage from '#lib/components/BookHubPage.svelte';
	import { bookEraPath, bookTraditionPath } from '#lib/bookHubs.ts';
	import { eraById } from '#lib/eras.ts';
	import { i18n } from '#lib/i18n.svelte.ts';

	let { data } = $props();
	const t = i18n.t;
</script>

<BookHubPage
	label={t(data.era.k)}
	path={bookEraPath(data.era.id)}
	canonicalPath={data.twin ? bookTraditionPath(data.twin) : undefined}
	books={data.books}
	biosHref={`/biographies/era/${data.era.id}/`}
	others={data.others.map((id) => ({ href: bookEraPath(id), label: t(eraById(id)!.k) }))}
	othersHeading={t('books.hubOtherEras')}
/>
