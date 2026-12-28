<script lang="ts">
	import { assetUrl } from '#lib/assetUrl.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import ModalShell from '#lib/components/ModalShell.svelte';

	/**
	 * The painting under a book's cover, whole and without the type, with its
	 * credit (cover ideas #34). Opened by tapping the cover on the book page.
	 * Most covers wear a museum painting chosen for the book; this is where a
	 * reader sees it as a picture, and who painted it.
	 */
	let {
		src,
		credit,
		onClose
	}: {
		/** The wordless ground (`/covers/art/…`). */
		src: string;
		/** `artwork_credit`: painter, title, year, collection. Not translated. */
		credit: string;
		onClose: () => void;
	} = $props();
	const t = i18n.t;
</script>

<ModalShell {onClose} ariaLabel={t('book.seePainting')} width="34rem">
	<figure class="flex flex-col gap-3">
		<img
			src={assetUrl(src)}
			use:hydrateSrc={{ src: assetUrl(src) }}
			alt=""
			class="max-h-[70vh] w-full rounded-md object-contain"
			decoding="async"
		/>
		<figcaption class="text-small text-muted">{credit}</figcaption>
	</figure>
	<div class="mt-4 flex justify-end">
		<button type="button" class="btn btn-sm" onclick={onClose}>{t('about.close')}</button>
	</div>
</ModalShell>
