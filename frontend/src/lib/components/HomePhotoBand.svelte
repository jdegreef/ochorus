<script lang="ts">
	import { assetSrcset, assetUrl } from '$lib/assetUrl';
	import { hydrateSrc } from '$lib/hydrateSrc';
	import { localizeHref } from '$lib/href';
	import { i18n } from '$lib/i18n.svelte';
	import Arrow from '$lib/components/Arrow.svelte';

	/**
	 * The home page's one photograph of living readers (homepage beauty #7):
	 * believers holding up their new Ochorus books at a church gathering in
	 * Uganda — the About page's own hero, with its words. The page had
	 * paintings and old portraits and no one reading today; this says the
	 * library reaches real hands. Lazy, far below the first screen, so it costs
	 * the first paint nothing. Every string is the About page's, already in
	 * every catalogue.
	 */
	const t = i18n.t;
	const photo = {
		src: assetUrl('/about/hero-wide-1000.jpg'),
		srcset: assetSrcset('/about/hero-wide-1000.jpg 1000w, /about/hero-wide.jpg 1600w')
	};
</script>

<section class="photo-band mt-14" aria-labelledby="home-photo-title">
	<img
		src={photo.src}
		srcset={photo.srcset}
		use:hydrateSrc={photo}
		sizes="100vw"
		alt={t('about.heroAlt')}
		loading="lazy"
		width="1600"
		height="710"
		class="photo"
	/>
	<!-- The caption on a scrim at the photo's foot; theme-fixed light ink, as
	     the About hero's is, because the ground is the photograph. -->
	<div class="caption page-col px-5">
		<h2 id="home-photo-title" class="text-h2 max-w-[22ch] text-white">{t('about.heading')}</h2>
		<a href={localizeHref('/about')} class="mt-2 inline-block text-body font-semibold text-white"
			>{t('about.storyEyebrow')} <Arrow /></a
		>
	</div>
</section>

<style>
	.photo-band {
		position: relative;
		isolation: isolate;
		display: flex;
		align-items: flex-end;
		min-height: clamp(18rem, 42vw, 30rem);
		overflow: hidden;
		/* hex-ok: the photograph's own dark, shown while it loads — the same in both themes */
		background: #1a140d;
	}
	.photo {
		position: absolute;
		inset: 0;
		z-index: -2;
		width: 100%;
		height: 100%;
		object-fit: cover;
		object-position: center 30%;
	}
	.photo-band::after {
		content: '';
		position: absolute;
		inset: 0;
		z-index: -1;
		background: linear-gradient(to top, rgb(18 14 9 / 0.85), rgb(18 14 9 / 0.15) 55%, transparent);
	}
	.caption {
		width: 100%;
		padding-block: 2.5rem 2rem;
	}
	.caption a {
		text-decoration: none;
	}
	.caption a:hover {
		text-decoration: underline;
	}
</style>
