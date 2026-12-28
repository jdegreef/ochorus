<script lang="ts">
	/**
	 * The footer's picture: evening hills under every page (footer ideas #1,
	 * 2026-12-28), the layered hills of the Learning to Pray With covers. The sky
	 * starts in the footer's own ground (`--surface-2`), so it grows out of the
	 * page in every theme and palette; the nearest hill is the night ground the
	 * links sit on. The sun is a moon in the dark theme. Decorative, so hidden
	 * from assistive tech, and drawn inline: about 1 KB, with no request.
	 *
	 * hex-ok-file: a painting, like cover art. Its colours belong to the scene;
	 * the theme picks between two scenes rather than tinting one.
	 */
</script>

<div class="hills" aria-hidden="true">
	<svg viewBox="0 0 1440 420" preserveAspectRatio="xMidYMax slice" focusable="false">
		<g class="stars">
			<circle cx="120" cy="190" r="1.5" />
			<circle cx="270" cy="150" r="1.1" />
			<circle cx="420" cy="205" r="1.4" />
			<circle cx="545" cy="165" r="1.6" />
			<circle cx="668" cy="200" r="1.2" />
			<circle cx="770" cy="145" r="1.3" />
			<circle cx="1040" cy="170" r="1.5" />
			<circle cx="1180" cy="205" r="1.1" />
			<circle cx="1330" cy="160" r="1.4" />
		</g>
		<circle class="glow" cx="900" cy="215" r="120" />
		<circle class="glow" cx="900" cy="215" r="82" />
		<circle class="sun" cx="900" cy="215" r="50" />
		<path class="far" d="M0 270c160-70 300-60 460-20s300 30 470-20 330-40 510 20v170H0z" />
		<path class="mid" d="M0 320c200-60 380-20 560 0s330-70 520-60 240 50 360 40v120H0z" />
		<path class="near" d="M0 340c140 30 330 40 540 0s420-20 560 10 230 0 340-30v100H0z" />
		<g class="ground">
			<path d="M0 392c240-50 480-30 740-10s460 10 700-20v60H0z" />
			<!-- A house with one window lit, and two trees. -->
			<path d="M600 385v-36l26-20 26 20v36z" />
			<path
				d="M732 390v-28h5v28zM734.5 326c14 14 14 38 0 40-14-2-14-26 0-40zM764 390v-24h4v24zM766 338c11 11 11 30 0 32-11-2-11-21 0-32z"
			/>
		</g>
		<rect class="window" x="619" y="352" width="14" height="17" rx="7" />
	</svg>
</div>

<style>
	.hills {
		--sky-1: #f7e2bf;
		--sky-2: #f1bd84;
		--sky-3: #dd8f78;
		--light: #f8c65c;
		--far: #8d7fae;
		--mid: #57559a;
		--near: #33347a;
		block-size: clamp(12rem, 19vw, 28rem);
		background: linear-gradient(
			to bottom,
			var(--surface-2) 0%,
			var(--sky-1) 30%,
			var(--sky-2) 60%,
			var(--sky-3) 85%
		);
	}
	:global(:root[data-theme='dark']) .hills {
		--sky-1: #221f33;
		--sky-2: #2b2d63;
		--sky-3: #4a4580;
		--light: #f3ead6;
		--far: #34366f;
		--mid: #292b5c;
		--near: #232656;
	}
	svg {
		display: block;
		inline-size: 100%;
		block-size: 100%;
	}
	.stars {
		display: none;
		fill: #ffffff;
		opacity: 0.8;
	}
	:global(:root[data-theme='dark']) .stars {
		display: block;
	}
	.sun,
	.glow {
		fill: var(--light);
	}
	.glow {
		opacity: 0.16;
	}
	.far {
		fill: var(--far);
	}
	.mid {
		fill: var(--mid);
	}
	.near {
		fill: var(--near);
	}
	/* The --bg of SiteFooter's .footer-ground, so the hill runs into the links' ground with no seam
	   (footerChrome.test.ts holds the two together). */
	.ground {
		fill: #1c1f4a;
	}
	.window {
		fill: #ffd873;
	}
</style>
