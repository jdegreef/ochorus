<script lang="ts">
	import { assetSrcset, assetUrl } from '#lib/assetUrl.ts';
	import { hydrateSrc } from '#lib/hydrateSrc.ts';
	import { localizeHref } from '#lib/href.ts';
	import { i18n } from '#lib/i18n.svelte.ts';
	import Arrow from '#lib/components/Arrow.svelte';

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
	// The About hero's two crops: the tall one on a phone keeps the faces in
	// frame where the wide one would be cut to its middle.
	const wide = assetSrcset('/about/hero-wide-1000.jpg 1000w, /about/hero-wide.jpg 1600w');
	const photo = {
		src: assetUrl('/about/hero-tall-800.jpg'),
		srcset: assetSrcset('/about/hero-tall-800.jpg 800w, /about/hero-tall.jpg 1600w')
	};
</script>

<section class="photo-band mt-14" aria-labelledby="home-photo-title">
	<picture>
		<source media="(min-width: 768px)" srcset={wide} sizes="100vw" />
		<img
			src={photo.src}
			srcset={photo.srcset}
			use:hydrateSrc={photo}
			sizes="100vw"
			alt={t('about.heroAlt')}
			loading="lazy"
			width="1600"
			height="1105"
			class="photo"
		/>
	</picture>
	<!-- The caption on a scrim at the photo's foot; theme-fixed light ink, as
	     the About hero's is, because the ground is the photograph. -->
	<div class="caption page-col px-5">
		<h2 id="home-photo-title" class="text-h2 max-w-[22ch] text-white">{t('about.heading')}</h2>
		<a href={localizeHref('/about')} class="mt-2 inline-block text-body font-semibold text-white">
			{t('about.storyEyebrow')}
			<Arrow />
		</a>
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
