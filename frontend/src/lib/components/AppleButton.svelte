<script lang="ts">
	import { i18n } from '#lib/i18n.svelte.ts';

	/**
	 * "Continue with Apple" — the iPhone app's Sign in with Apple button, beside
	 * GoogleButton (SocialButtons). Apple's own style, as its design guidelines
	 * ask of the button: the Apple mark and the words in one colour on a solid
	 * ground, white on the dark themes and black on the light ones, the same
	 * size as the other sign-in buttons.
	 */
	let { onclick, disabled = false }: { onclick: () => void; disabled?: boolean } = $props();
	const t = i18n.t;
</script>

<button class="btn apple w-full" data-apple-signin type="button" {onclick} {disabled}>
	<svg viewBox="0 0 814 1000" width="16" height="18" aria-hidden="true" focusable="false">
		<path
			fill="currentColor"
			d="M788 341c-6 4-108 62-108 190 0 149 131 201 135 202-1 3-21 72-69 142-43 62-88 123-156 123s-86-39-164-39c-76 0-103 41-165 41s-106-57-156-127C47 790 0 663 0 543c0-194 126-297 250-297 66 0 121 43 162 43 40 0 102-46 177-46 29 0 132 3 199 98zM554 159c31-37 53-88 53-139 0-7-1-14-2-20-51 2-111 34-147 76-28 32-55 83-55 135 0 8 1 16 2 18 3 1 9 2 14 2 46 0 103-31 135-72z"
		/>
	</svg>
	{t('login.apple')}
</button>

<style>
	/* hex-ok-file: Apple's own button colours (HIG: black, white) — a vendor brand mark, not a theme surface. */
	.apple {
		background: #fff;
		color: #000;
		border-color: #fff;
	}
	:global(:root[data-theme='light']) .apple,
	:global(:root[data-theme='sepia']) .apple {
		background: #000;
		color: #fff;
		border-color: #000;
	}
</style>
