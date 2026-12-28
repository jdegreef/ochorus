<script lang="ts">
	import Icon from '#lib/components/Icon.svelte';
	import { favorites, type FavoriteKind } from '#lib/favorites.svelte.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { auth } from '#lib/auth.svelte.ts';
	import { accountHref } from '#lib/accountNav.ts';
	import { withSource } from '#lib/signupSource.ts';
	import { signupNudge } from '#lib/signupNudge.svelte.ts';

	/**
	 * The one save control for an author / book / plan / sermon, so "saved"
	 * reads the same everywhere. Works signed-out (device-local) and syncs to
	 * the account when signed in, like highlights.
	 *
	 * `showLabel` picks the shape: a labelled `.btn-sm` for a leaf-page action
	 * row, else an icon-only `.btn-icon` for a reader toolbar. Saved styling
	 * (filled heart, tinted `--accent`) follows STYLE_GUIDE §5.
	 */
	interface Props {
		kind: FavoriteKind;
		slug: string;
		showLabel?: boolean;
	}
	let { kind, slug, showLabel = false }: Props = $props();
	const t = i18n.t;

	const active = $derived(favorites.has(kind, slug));
	// A topic (a shelf) and a person are followed, not saved; everything else
	// is saved. Each has its own "following" key: the words agree with
	// different nouns in some languages.
	const label = $derived(
		kind === 'topic'
			? t(active ? 'fav.followingTopic' : 'fav.followTopic')
			: kind === 'author'
				? t(active ? 'fav.following' : 'fav.follow')
				: t(active ? 'fav.saved' : 'fav.save')
	);

	function toggle() {
		favorites.toggle(kind, slug);
		const saved = favorites.has(kind, slug);
		// Un-saved straight away (a mis-tap): don't leave "Saved" on screen.
		if (!saved && signupNudge.current?.id === 'save') signupNudge.dismiss();
		// Signed out, the shelf this lands on needs an account to open — say so,
		// once a session, the first time something is saved. Not for a topic:
		// that is followed, not saved, and the wording would be wrong.
		if (saved && kind !== 'topic' && auth.enabled && auth.initialized && !auth.user) {
			signupNudge.offer({
				id: 'save',
				textKey: kind === 'author' ? 'nudge.followedToShelf' : 'nudge.savedToShelf',
				linkKey: 'nudge.openShelf',
				href: withSource(accountHref('/favorites', false, true), 'save_toast'),
				source: 'save_toast'
			});
		}
	}
</script>

<button
	type="button"
	class="btn btn-ghost {showLabel ? 'btn-sm' : 'btn-icon'}"
	class:text-accent={active}
	onclick={toggle}
	aria-pressed={active}
	aria-label={label}
	title={label}
>
	<Icon name="favorite" filled={active} />
	{#if showLabel}<span>{label}</span>{/if}
</button>
