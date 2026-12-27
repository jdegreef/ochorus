<script lang="ts">
	import { authorPath } from '#lib/originals.ts';
	import type { Anniversary } from '#lib/authorDays.ts';
	import { localizeHref } from '#lib/href.ts';
	import { anniversaryYear } from '#lib/anniversaryFormat.ts';
	import { getLang } from '#lib/lang.svelte.ts';
	import { watchToday } from '#lib/today.ts';
	import * as m from '#lib/paraglide/messages.js';
	import Candle from '#lib/components/Candle.svelte';
	import { i18n } from '#lib/i18n.svelte.ts';
	import { churchCalendar } from '#lib/churchCalendar.svelte.ts';
	import { churchDaysOn, type ChurchDay } from '#lib/churchDays.ts';

	/**
	 * The home dashboard's birthday candles: a writer of the library born, or
	 * gone home, on this day — "Augustine of Hippo was born on this day in
	 * 354" — each a way to their page. Nothing at all on the many days that
	 * are nobody's (`#lib/authorDays` keeps the days).
	 *
	 * The church's own days lead the line (#lib/churchDays): a day in church
	 * history one of the writers made, All Saints, Reformation Day, the
	 * reader's Thanksgiving, the Ethiopian feasts and the smaller feasts.
	 *
	 * The reader's own day, re-read as it turns (#lib/today). The table of
	 * days loads after the dashboard's first paint, not in its bundle.
	 */
	const table = import('#lib/authorDays.ts').catch(() => null);
	let days = $state<Anniversary[]>([]);
	let church = $state<ChurchDay[]>([]);
	$effect(() => {
		let live = true;
		const stop = watchToday((now) => {
			church = churchDaysOn(now, churchCalendar.tradition, getLang());
			table.then((t) => {
				if (live) days = t?.anniversariesOn(now) ?? [];
			});
		});
		return () => {
			live = false;
			stop();
		};
	});
	const said = ({ name, year, kind }: Anniversary) => {
		const y = anniversaryYear(year, getLang());
		return kind === 'born' ? m.home_born_today({ name, year: y }) : m.home_died_today({ name, year: y });
	};
	const churchLine = ({ key, year }: ChurchDay) => {
		const line = i18n.t(`churchDay.${key}`);
		return year ? line.replace('{year}', anniversaryYear(year, getLang())) : line;
	};
</script>

{#if days.length || church.length}
	<section class="page-col px-5 pt-6" aria-label={m.home_on_this_day()}>
		<ul class="on-this-day">
			{#each church as c (c.key)}
				<li>
					<Candle />
					{#if c.href}<a href={localizeHref(c.href)}>{churchLine(c)}</a>{:else}<span>{churchLine(c)}</span>{/if}
				</li>
			{/each}
			{#each days as a (a.slug + a.kind)}
				<li>
					<Candle />
					<a href={localizeHref(authorPath(a.slug))}>{said(a)}</a>
				</li>
			{/each}
		</ul>
	</section>
{/if}

<style>
	.on-this-day {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem 1.5rem;
		font-size: var(--fs-small);
	}
	li {
		display: inline-flex;
		align-items: center;
		gap: 0.5em;
	}
	a {
		color: var(--text);
	}
	a:hover {
		color: var(--accent);
	}
</style>
