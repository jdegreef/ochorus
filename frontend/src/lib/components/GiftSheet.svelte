<script lang="ts">
	import ModalShell from '#lib/components/ModalShell.svelte';
	import ShareButton from '#lib/components/ShareButton.svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { localizeHref } from '#lib/href.ts';
	import { SITE_URL } from '#lib/config.ts';
	import { track } from '#lib/analytics.ts';
	import { messageShareLinks } from '#lib/share.ts';
	import {
		GIFT_CREATED_EVENT,
		GIFT_NAME_MAX,
		GIFT_NOTE_MAX,
		cleanGiftName,
		cleanGiftNote,
		giftCap,
		giftHash,
		giftLength
	} from '#lib/gift.ts';

	/**
	 * The "give a book" sheet (#lib/gift): the giver's first name and a short
	 * note, turned into a gift link and sent through the share control (the OS
	 * share sheet in the app and on phones, else copy / WhatsApp / email).
	 * Nothing is stored anywhere: the link carries the gift in its fragment.
	 *
	 * The book page's GiftBookButton gives one book; New to the Faith's sender
	 * passes `choices` so the giver picks which first book to send.
	 */
	type Choice = { slug: string; title: string };
	interface Props {
		/** The books on offer, the first preselected; one hides the picker. */
		choices: Choice[];
		language: string;
		onClose: () => void;
		heading?: string;
		intro?: string;
		/** The picker's label, when there is more than one book. */
		chooseLabel?: string;
		/** Extra analytics props on "Gift created" (a label, never the note). */
		source?: string;
	}
	let { choices, language, onClose, heading, intro, chooseLabel = '', source }: Props = $props();
	const t = i18n.t;
	const headingId = $props.id();

	let picked = $state(0);
	let name = $state('');
	let note = $state('');

	const choice = $derived(choices[picked] ?? choices[0]);
	const cleanName = $derived(cleanGiftName(name));
	const cleanNote = $derived(cleanGiftNote(note));
	const left = $derived(GIFT_NOTE_MAX - giftLength(note));
	// SITE_URL, not location.origin: in the app the origin is capacitor://.
	const link = $derived.by(() => {
		if (!cleanName.text || !choice) return '';
		try {
			const hash = giftHash({
				slug: choice.slug,
				lang: language,
				name: cleanName.text,
				note: cleanNote.text
			});
			return `${SITE_URL}${localizeHref('/gift')}${hash}`;
		} catch {
			return ''; // Past the link's length limit (only long emoji runs get there).
		}
	});
	const shareTitle = $derived(t('gift.shareTitle').replace('%t%', () => choice?.title ?? ''));
	// A message, not a page: WhatsApp and email only — never Facebook's
	// public composer, which would also put the note in its query string.
	const targets = $derived(
		messageShareLinks(shareTitle, `${shareTitle}\n${link}`, t('login.email'))
	);

	// Typing past a cap keeps what fits (graphemes, so an emoji isn't halved).
	const capName = () => (name = giftCap(name, GIFT_NAME_MAX));
	const capNote = () => (note = giftCap(note, GIFT_NOTE_MAX));
</script>

<ModalShell {onClose} ariaLabelledby={headingId} width="28rem">
	<h2 id={headingId} class="mb-1 text-h3">{heading ?? t('gift.give')}</h2>
	<p class="mb-4 text-small text-muted">{intro ?? t('gift.intro')}</p>

	{#if choices.length > 1}
		<label class="mb-3 block">
			<span class="mb-1 block text-small text-muted">{chooseLabel}</span>
			<select class="field w-full" bind:value={picked} lang={language}>
				{#each choices as c, i (c.slug)}
					<option value={i}>{c.title}</option>
				{/each}
			</select>
		</label>
	{/if}

	<label class="mb-3 block">
		<span class="mb-1 block text-small text-muted">{t('gift.nameLabel')}</span>
		<input
			class="field w-full"
			type="text"
			dir="auto"
			autocomplete="given-name"
			bind:value={name}
			oninput={capName}
		/>
	</label>

	<label class="block">
		<span class="mb-1 block text-small text-muted">{t('gift.noteLabel')}</span>
		<textarea
			class="field w-full"
			rows="4"
			dir="auto"
			placeholder={t('gift.notePlaceholder')}
			bind:value={note}
			oninput={capNote}></textarea>
	</label>
	<p class="mt-1 text-small text-muted" aria-live="polite">
		{t('gift.charsLeft').replace('%n%', String(Math.max(0, left)))}
		{#if cleanNote.removedLinks || cleanName.removedLinks}
			<span class="block">{t('gift.linksRemoved')}</span>
		{/if}
	</p>

	<div class="mt-4 flex flex-wrap items-center gap-3">
		{#if link}
			<ShareButton
				url={link}
				title={shareTitle}
				label={t('gift.send')}
				showLabel
				size="md"
				{targets}
				onshare={() => track(GIFT_CREATED_EVENT, source ? { language, source } : { language })}
			/>
		{:else}
			<p class="text-small text-muted">{t('gift.nameNeeded')}</p>
		{/if}
		<button type="button" class="btn btn-ghost ms-auto" onclick={onClose}>
			{t('a11y.close')}
		</button>
	</div>
</ModalShell>
