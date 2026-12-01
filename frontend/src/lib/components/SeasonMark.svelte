<script lang="ts">
	/**
	 * The Today card's mark of the season ($lib/seasonMarks): in Advent the
	 * wreath, three violet candles and the rose one in a ring of green with the
	 * white Christ candle in the middle, `lit` of them burning; in Lent a thin
	 * ring filling through the forty days. Decorative: the line beside it says
	 * the same in words.
	 */
	let { lit = 0, lentDay = null }: { lit?: number; lentDay?: number | null } = $props();

	// The four Sunday candles round the ring, front pair lower (nearer).
	const SPOTS = [
		{ x: 10, y: 27, c: 'violet' },
		{ x: 20, y: 31, c: 'violet' },
		{ x: 32, y: 31, c: 'rose' },
		{ x: 42, y: 27, c: 'violet' }
	];
	const LEAVES = Array.from({ length: 16 }, (_, i) => {
		const a = (i / 16) * Math.PI * 2;
		return {
			x: 26 + Math.cos(a) * 20,
			y: 30 + Math.sin(a) * 5,
			r: (a * 180) / Math.PI + 90,
			light: i % 3 === 0
		};
	});
	const R = 15;
	const C = 2 * Math.PI * R;
</script>

{#if lit > 0}
	<svg class="mark" viewBox="0 0 52 40" width="62" height="48" aria-hidden="true">
		<ellipse cx="26" cy="31" rx="23" ry="6" class="ring" />
		{#each LEAVES as l, i (i)}
			<ellipse
				cx={l.x}
				cy={l.y}
				rx="4"
				ry="2.2"
				transform="rotate({l.r} {l.x} {l.y})"
				class={l.light ? 'leaf-light' : 'leaf'}
			/>
		{/each}
		<rect x="23.5" y="12" width="5" height="18" rx="1" class="christ" />
		{#if lit > 4}<path
				class="flame"
				d="M26 4 C28.4 7.5 28.4 9.8 26 11.4 C23.6 9.8 23.6 7.5 26 4Z"
			/>{/if}
		{#each SPOTS as s, i (i)}
			<rect x={s.x - 2.25} y={s.y - 15} width="4.5" height="15" rx="1" class={s.c} />
			{#if i < lit}
				<path
					class="flame"
					d="M{s.x} {s.y - 22} C{s.x + 2} {s.y - 19} {s.x + 2} {s.y - 17} {s.x} {s.y - 15.6} C{s.x -
						2} {s.y - 17} {s.x - 2} {s.y - 19} {s.x} {s.y - 22}Z"
				/>
			{/if}
		{/each}
	</svg>
{:else if lentDay}
	<svg class="mark" viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">
		<circle cx="20" cy="20" r={R} class="track" />
		<circle
			cx="20"
			cy="20"
			r={R}
			class="fill"
			stroke-dasharray="{(C * lentDay) / 40} {C}"
			transform="rotate(-90 20 20)"
		/>
		<text x="20" y="24.5" text-anchor="middle" font-size="12" class="lent-day">{lentDay}</text>
	</svg>
{/if}

<style>
	.mark {
		flex: none;
		overflow: visible;
	}
	.ring {
		/* hex-ok: the wreath's evergreen, painted the same in both themes */
		fill: color-mix(in srgb, var(--season-green) 45%, #2f4a25);
	}
	.leaf {
		fill: #4f7a3a; /* hex-ok: evergreen leaf */
	}
	.leaf-light {
		fill: #6b9a4c; /* hex-ok: evergreen leaf, lit side */
	}
	.violet {
		fill: #6b4fa8; /* hex-ok: Advent violet candle, a liturgical colour not a theme one */
	}
	.rose {
		fill: #c9789a; /* hex-ok: Gaudete rose candle, a liturgical colour */
	}
	.christ {
		fill: #fbf3dc; /* hex-ok: Christ candle wax */
		stroke: #d9c48c; /* hex-ok: Christ candle wax edge */
		stroke-width: 0.6;
	}
	.flame {
		fill: #f6b73c; /* hex-ok: candle flame */
		filter: drop-shadow(0 0 2px rgba(246, 183, 60, 0.6));
	}
	.track {
		fill: none;
		stroke: var(--border);
		stroke-width: 3;
	}
	.fill {
		fill: none;
		stroke: var(--season-violet);
		stroke-width: 3;
		stroke-linecap: round;
	}
	/* Sized in the ring's own 40-unit grid (the attribute), not the type scale. */
	.lent-day {
		font-family: var(--font-display);
		fill: var(--color-text);
	}
	@media (prefers-reduced-motion: no-preference) {
		.flame {
			transform-box: fill-box;
			transform-origin: 50% 100%;
			animation: flicker 2.6s ease-in-out 3;
		}
	}
	@keyframes flicker {
		50% {
			transform: scale(1.08, 0.9);
		}
	}
</style>
