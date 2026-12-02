<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import Arrow from '$lib/components/Arrow.svelte';
	import { i18n } from '$lib/i18n.svelte';
	import { getLang } from '$lib/lang.svelte';
	import { localizeHref } from '$lib/href';
	import { SITE_URL } from '$lib/config';
	import { getPlan, type PlanDetail, type PlanDay } from '$lib/library-public';
	import { groupPlanDays } from '$lib/planGroups';
	import { planMovements } from '$lib/planMovements';
	import {
		READING_DAYS,
		READING_DAY_LABELS,
		parseIsoDay,
		type ReadingDays
	} from '$lib/planSchedule';
	import { nextMonday, togetherFromQuery, togetherQuery } from '$lib/planTogether';
	import {
		bookletCss,
		bookletPages,
		bookletWeeks,
		bookmarkWeeks,
		imposeBooklet,
		introBlocks,
		weekLine,
		type BookletPage,
		type BookletWeek,
		type WeekGrid
	} from '$lib/planBooklet';
	import QrCode from '$lib/components/QrCode.svelte';
	import { assetUrl } from '$lib/assetUrl';
	import { hydrateSrc } from '$lib/hydrateSrc';
	import { readJSON, writeJSON } from '$lib/persisted';
	import { IS_APP } from '$lib/platform';

	/**
	 * A plan as a folded paper booklet for a church or group ($lib/planBooklet):
	 * the cover with their logo, title and words, the weeks on their dates with
	 * a box to tick for each reading, and a back page with where they meet and
	 * a QR code that opens the plan on Ochorus on the group's dates. Printed as
	 * letter sheets ready to fold, or page by page. The screen shows the
	 * choices and the sheets; only the sheets print.
	 *
	 * Nothing typed or added here leaves the device: the logo is read in the
	 * browser, and the church's details are kept in this browser for next time.
	 */
	const t = i18n.t;
	const lang = getLang();

	interface Church {
		name: string;
		back: string;
	}
	const CHURCH_KEY = 'ochorus:booklet-church';
	/** The logo apart from the words, so typing never rewrites a big image. */
	const LOGO_KEY = 'ochorus:booklet-logo';

	let plan = $state<PlanDetail | null>(null);
	/** No plan named in the link, or the named one would not load. */
	let failed = $state<'missing' | 'load' | null>(null);
	let church = $state<Church>({ name: '', back: '' });
	let logo = $state('');
	let heading = $state('');
	let words = $state('');
	let start = $state('');
	let rule = $state<ReadingDays>('weekdays');
	/** The group's totals code, when the booklet was made from a group link. */
	let groupCode = $state<string | undefined>(undefined);
	/** The church's own link for the code, once they type one. */
	let qrOverride = $state<string | null>(null);
	let layout = $state<keyof typeof LAYOUTS>('sheets');

	const slug = $derived(page.url.searchParams.get('plan') ?? '');

	onMount(() => {
		const saved = readJSON<Partial<Church>>(CHURCH_KEY, {});
		church = { name: saved.name ?? '', back: saved.back ?? '' };
		logo = readJSON<string>(LOGO_KEY, '');
		const group = togetherFromQuery(page.url.searchParams);
		start = group?.start ?? nextMonday(new Date());
		rule = group?.rule ?? 'weekdays';
		groupCode = group?.group;
		if (!slug) {
			failed = 'missing';
			return;
		}
		getPlan(slug, lang).then(
			(p) => {
				plan = p;
				heading = p.title;
				words = p.description;
			},
			() => (failed = 'load')
		);
	});

	// The church's details follow it to the next booklet (a per-browser
	// convenience; a full storage just forgets the logo).
	$effect(() => {
		writeJSON(CHURCH_KEY, { name: church.name, back: church.back });
	});
	/** A logo bigger than this is used for this booklet but not kept: it would
	 *  crowd the reader's own saved state out of the browser's storage. */
	const LOGO_KEEP_MAX = 1_000_000;
	function setLogo(url: string) {
		logo = url;
		writeJSON(LOGO_KEY, url.length <= LOGO_KEEP_MAX ? url : '');
	}
	const logoSrc = $derived(assetUrl(logo));

	const planUrl = $derived(plan ? `${SITE_URL}${localizeHref(`/plans/${plan.slug}/`)}` : '');
	const startDate = $derived(parseIsoDay(start));
	/** The group's own link, unless the church gave a shorter one of its own. */
	const autoLink = $derived(
		planUrl && startDate ? `${planUrl}${togetherQuery({ start, rule, group: groupCode })}` : ''
	);
	/** An emptied field gives the group's link back. */
	const own = $derived(qrOverride?.trim() || '');
	const link = $derived(own || autoLink);
	/** The link as printed under the code: the church's own as typed; the
	 *  group link without its query, which only the scan needs. */
	const shownLink = $derived((own || planUrl).replace(/^https?:\/\//, '').replace(/\/$/, ''));

	/** A chapter title without its number: "Matthew" of "Matthew 5". */
	const stem = (title: string) => /^(.*\S)\s+\d+$/.exec(title)?.[1] ?? null;
	/** Stems more than one book shares ("Chapter" of "Chapter 5"): those titles
	 *  name no book, so their book goes beside them. A Bible chapter's stem is
	 *  its own book's ("1 Corinthians"), so it stands alone. */
	const sharedStems = $derived.by(() => {
		const books = new Map<string, Set<string>>();
		for (const d of plan?.days ?? []) {
			const s = stem(d.chapter_title);
			if (s) books.set(s, (books.get(s) ?? new Set()).add(d.book_title));
		}
		return new Set([...books].filter(([, b]) => b.size > 1).map(([s]) => s));
	});
	function label(d: PlanDay): string {
		if (!d.chapter_title) return d.book_title;
		const s = stem(d.chapter_title);
		return s && sharedStems.has(s) ? `${d.book_title} · ${d.chapter_title}` : d.chapter_title;
	}
	const weeks = $derived<BookletWeek[]>(
		plan && startDate
			? bookletWeeks(
					plan.days.map((d) => ({ day: d.day, label: label(d) })),
					startDate,
					rule
				)
			: []
	);
	const pages = $derived<BookletPage[]>(weeks.length ? bookletPages(weeks) : []);
	const sides = $derived(imposeBooklet(pages.length));

	const intro = $derived(introBlocks(words));

	const dayFmt = $derived(new Intl.DateTimeFormat(lang, { month: 'short', day: 'numeric' }));
	const range = (a: Date, b: Date) =>
		a.getTime() === b.getTime() ? dayFmt.format(a) : dayFmt.formatRange(a, b);

	/** The plan at a glance: its runs of books on their dates, when there are
	 *  a few (a one-book plan needs none; a long list would crowd the cover). */
	const glance = $derived.by(() => {
		if (!plan || !startDate) return [];
		const groups = groupPlanDays(plan.days);
		if (groups.length < 2 || groups.length > 10) return [];
		const on = new Map(weeks.flatMap((w) => w.items).map((it) => [it.day, it]));
		return groups.map((g) => {
			const first = on.get(g.first)!;
			// "The Gospel of Matthew" reads as Matthew on a narrow line: its
			// chapters' own stem, when that names this book alone.
			const s = stem(plan!.days.find((d) => d.day === g.first)?.chapter_title ?? '');
			const title = s && !sharedStems.has(s) ? s : g.bookTitle;
			return { title, from: first.date, to: on.get(g.last)!.date };
		});
	});

	function readLogo(e: Event) {
		const file = (e.currentTarget as HTMLInputElement).files?.[0];
		if (!file) return;
		const r = new FileReader();
		r.onload = () => {
			const url = typeof r.result === 'string' ? r.result : '';
			if (file.type === 'image/svg+xml' || !url) setLogo(url);
			else shrink(url).then(setLogo);
		};
		r.readAsDataURL(file);
	}
	/** A photo-sized logo drawn down to what the page prints: 600 px on its
	 *  long side is sharp at the cover's two inches, and a fraction of the size. */
	function shrink(url: string): Promise<string> {
		return new Promise((done) => {
			const img = new Image();
			img.onload = () => {
				const k = Math.min(1, 600 / Math.max(img.naturalWidth, img.naturalHeight));
				if (k === 1) return done(url);
				const c = document.createElement('canvas');
				c.width = Math.round(img.naturalWidth * k);
				c.height = Math.round(img.naturalHeight * k);
				c.getContext('2d')?.drawImage(img, 0, 0, c.width, c.height);
				done(c.toDataURL('image/png'));
			};
			img.onerror = () => done(url);
			img.src = url;
		});
	}

	// The cover's words take the largest size, in quarter points, that fits
	// their page, never below one that still reads; past that the screen says
	// to shorten them. A binary search: a handful of layouts, not one a step.
	let coverBody = $state<HTMLElement>();
	let tooLong = $state(false);
	/** Bumped when the webfonts arrive, so the pages are measured in them. */
	let fontsLoaded = $state(0);
	onMount(() => {
		document.fonts?.ready.then(() => fontsLoaded++);
	});
	$effect(() => {
		void fontsLoaded;
		void intro;
		void heading;
		void logo;
		void church.name;
		void glance;
		const el = coverBody;
		if (!el) return;
		const fits = (q: number) => {
			el.style.fontSize = `${q / 4}pt`;
			return el.scrollHeight <= el.clientHeight + 1;
		};
		let lo = 27; // 6.75pt
		let hi = 42; // 10.5pt
		if (fits(hi)) lo = hi;
		else
			while (hi - lo > 1) {
				const mid = (lo + hi) >> 1;
				if (fits(mid)) lo = mid;
				else hi = mid;
			}
		tooLong = !fits(lo);
	});

	// The back page's details have no smaller size to fall back on, so a page
	// they overflow only says so.
	let backBlock = $state<HTMLElement>();
	let backTooLong = $state(false);
	$effect(() => {
		void fontsLoaded;
		void church.back;
		void church.name;
		void logo;
		void shownLink;
		void pages;
		const pg = backBlock?.parentElement;
		backTooLong = !!pg && pg.scrollHeight > pg.clientHeight + 1;
	});

	/** The whole plan on one letter page for a fridge or a Bible's back cover:
	 *  every week in four columns, the type sized to what the page holds. */
	const ONE_PAGE = { columns: 4, height: 664, heading: 10 };
	const onePage = $derived.by(() => {
		const rows = Math.max(1, Math.ceil(weeks.length / ONE_PAGE.columns));
		const lines = Math.max(1, ...weeks.map((w) => w.items.length));
		const rowHeight = Math.min(96, ONE_PAGE.height / rows);
		const line = Math.min(11, (rowHeight - ONE_PAGE.heading - 4) / lines);
		return { rows, rowHeight, line };
	});
	/** Four bookmarks, cut at the plan's stretches when it has four. */
	const bookmarks = $derived.by(() => {
		if (!plan) return [];
		const groups = groupPlanDays(plan.days);
		const moves = planMovements(plan.slug, groups);
		return bookmarkWeeks(
			weeks,
			moves.map((m) => m.first)
		).map((ws, i) => ({
			weeks: ws,
			// A stretch's bookmark is named for the book that opens it.
			name: moves.length === 4 ? label(plan!.days[moves[i].first - 1]).replace(/\s+\d+$/, '') : '',
			lineHeight: Math.min(26, 500 / Math.max(1, ws.length))
		}));
	});

	const PAGE_SIZE = {
		sheets: '11in 8.5in',
		pages: '5.5in 8.5in',
		one: '8.5in 11in',
		bookmarks: '11in 8.5in'
	} as const;
	const pageStyle = $derived(`@page { size: ${PAGE_SIZE[layout]}; margin: 0; }`);
	const LAYOUTS = {
		sheets: 'plans.printReady',
		pages: 'plans.printPages',
		one: 'plans.printOnePage',
		bookmarks: 'plans.printBookmarks'
	} as const;
</script>

<svelte:head>
	<title>{t('plans.printTitle')} — Ochorus</title>
	<meta name="robots" content="noindex" />
	<!-- The sheet size for the chosen layout: a fixed string of this file's own,
	     never anything typed on the page. -->
	<!-- eslint-disable-next-line svelte/no-at-html-tags -->
	{@html `<style>@media print { ${pageStyle} }</style>`}
</svelte:head>

{#snippet weekGrid(g: WeekGrid)}
	<p class="run">{heading}</p>
	<div
		class="weeks"
		style:grid-template-columns={`repeat(${g.columns}, minmax(0, 1fr))`}
		style:grid-template-rows={`repeat(${g.rows}, ${g.rowHeight}pt)`}
	>
		{#each g.weeks as w (w.n)}
			<div class="wk">
				<div class="wh">
					<span>{t('plans.printWeek').replace('%n%', String(w.n))}</span>
					<span class="dates">{range(w.from, w.to)}</span>
				</div>
				{#each w.items as it (it.day)}
					<div class="it"><span class="box" aria-hidden="true"></span>{it.label}</div>
				{/each}
			</div>
		{/each}
	</div>
{/snippet}

{#snippet pageView(n: number)}
	{@const p = pages[n - 1]}
	<div class="bk-page" style={bookletCss}>
		{#if !p}
			<!-- A blank side. -->
		{:else if p.kind === 'cover'}
			<div class="cover">
				{#if logo}
					<img class="logo" src={logoSrc} alt={church.name} use:hydrateSrc={{ src: logoSrc }} />
				{:else if church.name}
					<p class="church">{church.name}</p>
				{/if}
				<hr class="rule" />
				<h2 class="title">{heading}</h2>
				<div class="body" bind:this={coverBody}>
					{#each intro as b, i (i)}
						{#if b.kind === 'h'}<p class="h">{b.text}</p>
						{:else if b.kind === 'ul'}<ul>
								{#each b.items as li, j (j)}<li>{li}</li>{/each}
							</ul>
						{:else}<p>{b.text}</p>{/if}
					{/each}
				</div>
				{#if glance.length}
					<div class="glance">
						<p class="h">{t('plans.printGlance')}</p>
						{#each glance as g, i (i)}
							<div class="gl">
								<span>{g.title}</span><span class="dots"></span><span class="dates">
									{range(g.from, g.to)}
								</span>
							</div>
						{/each}
					</div>
				{/if}
			</div>
		{:else if p.kind === 'weeks'}
			{@render weekGrid(p)}
		{:else if p.kind === 'notes'}
			<p class="run">{t('plans.printNotes')}</p>
			<div class="notes">
				{#each Array(22) as _, i (i)}<div></div>{/each}
			</div>
		{:else}
			{#if p.weeks.length}{@render weekGrid(p)}{/if}
			<div class="back" bind:this={backBlock}>
				{#if logo}<img class="badge" src={logoSrc} alt="" use:hydrateSrc={{ src: logoSrc }} />{/if}
				<div class="who">
					<div>
						{#if church.name}<p class="name">{church.name}</p>{/if}
						{#each church.back.split('\n').filter((l) => l.trim()) as l, i (i)}<p class="ln">
								{l}
							</p>{/each}
					</div>
					{#if link}
						<div class="qr">
							<QrCode value={link} label={t('plans.printScan')} class="bk-qr" />
							<div>
								<p class="name small">{t('plans.printOnline')}</p>
								<p class="ln">{t('plans.printScan')}</p>
								<p class="ln link">{shownLink}</p>
							</div>
						</div>
					{/if}
				</div>
			</div>
		{/if}
	</div>
{/snippet}

<div class="page-col px-5 py-10">
	<div class="controls">
		{#if plan}
			<a class="text-small" href={localizeHref(`/plans/${plan.slug}/`)}>
				<Arrow back />
				{plan.title}
			</a>
		{/if}
		<h1 class="text-h1 mt-2">{t('plans.printTitle')}</h1>
		<p class="mt-1 text-body text-muted">{t('plans.printIntro')}</p>

		{#if failed}
			<p class="mt-6 text-body">
				{t(failed === 'missing' ? 'plans.printNoPlan' : 'plans.printLoadFailed')}
				<a class="text-accent" href={localizeHref('/plans/')}>{t('plans.printChoose')} <Arrow /></a>
			</p>
		{:else if plan}
			<div class="form mt-6">
				<label>
					<span>{t('plans.printName')}</span>
					<input
						id="bk-name"
						class="field"
						type="text"
						bind:value={church.name}
						autocomplete="organization"
					/>
				</label>
				<div class="fld">
					<span>{t('plans.printLogo')}</span>
					<div class="flex flex-wrap items-center gap-3">
						<input id="bk-logo" type="file" accept="image/*" onchange={readLogo} />
						{#if logo}
							<img class="thumb" src={logoSrc} alt="" use:hydrateSrc={{ src: logoSrc }} />
							<button class="btn btn-sm" onclick={() => setLogo('')}>
								{t('plans.printLogoRemove')}
							</button>
						{/if}
					</div>
				</div>
				<label>
					<span>{t('plans.printHeading')}</span>
					<input id="bk-heading" class="field" type="text" bind:value={heading} />
				</label>
				<label class="wide">
					<span>{t('plans.printWords')}</span>
					<textarea id="bk-words" class="field" rows="9" bind:value={words}></textarea>
					<small class="text-muted">{t('plans.printWordsHint')}</small>
					{#if tooLong}<small class="warn">{t('plans.printTooLong')}</small>{/if}
				</label>
				<label>
					<span>{t('plans.printStart')}</span>
					<input id="bk-start" class="field" type="date" bind:value={start} />
				</label>
				<div class="fld">
					<span>{t('plans.readOn')}</span>
					<div class="seg self-start" role="group">
						{#each READING_DAYS as r (r)}
							<button
								type="button"
								class:active={rule === r}
								aria-pressed={rule === r}
								onclick={() => (rule = r)}
							>
								{t(READING_DAY_LABELS[r])}
							</button>
						{/each}
					</div>
				</div>
				<label class="wide">
					<span>{t('plans.printBack')}</span>
					<textarea id="bk-back" class="field" rows="3" bind:value={church.back}></textarea>
					<small class="text-muted">{t('plans.printBackHint')}</small>
					{#if backTooLong}<small class="warn">{t('plans.printBackTooLong')}</small>{/if}
				</label>
				<label class="wide">
					<span>{t('plans.printQr')}</span>
					<input
						id="bk-qr"
						class="field"
						type="url"
						value={link}
						oninput={(e) => (qrOverride = e.currentTarget.value)}
					/>
					<small class="text-muted">{t('plans.printQrHint')}</small>
				</label>
			</div>

			<div class="mt-6 flex flex-wrap items-center gap-3">
				<div class="seg" role="group">
					{#each Object.entries(LAYOUTS) as [l, key] (l)}
						<button
							type="button"
							class:active={layout === l}
							aria-pressed={layout === l}
							onclick={() => (layout = l as keyof typeof LAYOUTS)}
						>
							{t(key)}
						</button>
					{/each}
				</div>
				<!-- The phone apps' web view cannot print (see PrintFlyer). -->
				{#if !IS_APP}
					<button class="btn btn-primary" onclick={() => window.print()}>
						{t('plans.printButton')}
					</button>
				{/if}
			</div>
			{#if layout === 'sheets'}<p class="mt-2 text-small text-muted">{t('plans.printHow')}</p>{/if}
		{/if}
	</div>

	{#if plan && pages.length}
		<div class="preview mt-8">
			{#if layout === 'sheets'}
				{#each sides as [l, r], i (i)}
					<p class="side text-small text-muted">
						{t(i % 2 ? 'plans.printReverse' : 'plans.printFront').replace(
							'%n%',
							String(Math.floor(i / 2) + 1)
						)}
					</p>
					<div class="sheet">
						{@render pageView(l)}
						{@render pageView(r)}
						<span class="fold top" aria-hidden="true"></span><span
							class="fold bottom"
							aria-hidden="true"
						></span>
					</div>
				{/each}
			{:else if layout === 'pages'}
				<div class="pages">
					{#each pages as _, i (i)}{@render pageView(i + 1)}{/each}
				</div>
			{:else if layout === 'one'}
				<div class="sheet one bk-ink" style:--one-line={`${onePage.line}pt`}>
					<div class="one-head">
						<h2>{heading}</h2>
						{#if church.name}<p>{church.name}</p>{/if}
					</div>
					<div
						class="one-weeks"
						style:grid-template-columns={`repeat(${ONE_PAGE.columns}, minmax(0, 1fr))`}
						style:grid-auto-rows={`${onePage.rowHeight}pt`}
					>
						{#each weeks as w (w.n)}
							<div class="one-wk">
								<div class="one-wh">
									<span>{t('plans.printWeek').replace('%n%', String(w.n))}</span>
									<span class="dates">{range(w.from, w.to)}</span>
								</div>
								{#each w.items as it (it.day)}
									<div class="one-it"><span class="box" aria-hidden="true"></span>{it.label}</div>
								{/each}
							</div>
						{/each}
					</div>
					<p class="one-foot">{shownLink}</p>
				</div>
			{:else}
				<div class="sheet marks bk-ink">
					{#each bookmarks as b, i (i)}
						<div class="mark">
							<p class="mk-plan">{heading}</p>
							{#if b.name}<p class="mk-name">{b.name}</p>{/if}
							<div class="mk-weeks" style:--mk-line={`${b.lineHeight}pt`}>
								{#each b.weeks as w (w.n)}
									<div class="mk-wk">
										<span class="box" aria-hidden="true"></span>
										<span class="mk-date">{range(w.from, w.to)}</span>
										<span class="mk-read">{weekLine(w.items.map((it) => it.label))}</span>
									</div>
								{/each}
							</div>
							<p class="mk-foot">{church.name || shownLink}</p>
						</div>
					{/each}
				</div>
			{/if}
		</div>
	{/if}
</div>

<style>
	.form {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
		gap: 1rem 1.5rem;
	}
	.form label,
	.form .fld {
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
	}
	.form .wide {
		grid-column: 1 / -1;
	}
	.form span {
		font-weight: 600;
		font-size: var(--text-small, 0.9rem);
	}
	.form textarea {
		font: inherit;
		font-size: var(--fs-small);
	}
	.thumb {
		height: 2.5rem;
		width: auto;
		background: white; /* hex-ok: a logo is shown on the paper it prints on */
		border-radius: 0.25rem;
	}
	.warn {
		color: var(--danger);
	}
	/* The preview: the real sheets at a reduced size, scrolled sideways on a
	   phone rather than squeezed. Paper is paper in either theme. */
	.preview {
		overflow-x: auto;
	}
	.side {
		margin: 1rem 0 0.4rem;
	}
	.sheet,
	.pages {
		zoom: 0.62;
	}
	.sheet {
		position: relative;
		display: flex;
		width: 11in;
		height: 8.5in;
		box-shadow: 0 1px 3px rgb(0 0 0 / 0.2);
	}
	.pages {
		display: flex;
		flex-wrap: wrap;
		gap: 0.4in;
	}
	.pages .bk-page {
		box-shadow: 0 1px 3px rgb(0 0 0 / 0.2);
	}
	/* The one-page checklist and the bookmarks: the booklet's ink on a whole
	   letter sheet. In points, like the booklet's pages. */
	.bk-ink {
		--paper: #fff; /* hex-ok: paper */
		--ink: #222831; /* hex-ok: ink */
		--grey: #6b7178; /* hex-ok: ink, grey */
		--rule: #b9bdc2; /* hex-ok: ink, rules */
		background: var(--paper);
		color: var(--ink);
		font-family: var(--font-sans);
	}
	.sheet.one {
		display: block;
		width: 8.5in;
		height: 11in;
		padding: 36pt 34pt 24pt;
		overflow: hidden;
	}
	.one-head {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: 12pt;
		padding-bottom: 6pt;
		margin-bottom: 8pt;
		border-bottom: 0.6pt solid var(--ink);
	}
	.one-head h2 {
		font-family: var(--font-display);
		font-size: 15pt;
		font-weight: 600;
		line-height: 1.15;
	}
	.one-head p,
	.one-foot {
		font-size: 7.5pt;
		color: var(--grey);
		white-space: nowrap;
	}
	.one-foot {
		margin-top: 4pt;
		text-align: end;
	}
	.one-weeks {
		display: grid;
		column-gap: 12pt;
	}
	.one-wk {
		overflow: hidden;
	}
	.one-wh {
		display: flex;
		justify-content: space-between;
		height: 10pt;
		font-size: 6.4pt;
		font-weight: 700;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		border-bottom: 0.3pt solid var(--rule);
	}
	.one-wh .dates {
		font-weight: 400;
		color: var(--grey);
		text-transform: none;
		letter-spacing: 0;
	}
	.one-it,
	.mk-wk {
		display: flex;
		align-items: center;
		gap: 3pt;
	}
	.one-it {
		height: var(--one-line);
		font-size: min(7.6pt, calc(var(--one-line) * 0.78));
		white-space: nowrap;
		overflow: hidden;
	}
	.bk-ink .box {
		flex: none;
		width: 5pt;
		height: 5pt;
		border: 0.5pt solid var(--ink);
	}
	.sheet.marks {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
	}
	.mark {
		display: flex;
		flex-direction: column;
		min-width: 0;
		padding: 26pt 14pt 18pt;
		border-inline-end: 0.3pt dashed var(--rule);
	}
	.mark:last-child {
		border-inline-end: 0;
	}
	.mk-plan {
		font-size: 6.4pt;
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--grey);
	}
	.mk-name {
		font-family: var(--font-display);
		font-size: 17pt;
		font-weight: 600;
		line-height: 1.1;
		margin-top: 2pt;
	}
	.mk-weeks {
		flex: 1;
		margin-top: 10pt;
		padding-top: 6pt;
		border-top: 0.6pt solid var(--ink);
	}
	.mk-wk {
		min-height: var(--mk-line);
		font-size: 7.4pt;
		line-height: 1.15;
		border-bottom: 0.3pt solid var(--rule);
	}
	.mk-date {
		flex: none;
		width: 46pt;
		font-size: 6.4pt;
		color: var(--grey);
	}
	.mk-foot {
		font-size: 6.4pt;
		color: var(--grey);
		overflow-wrap: anywhere;
	}
	.fold {
		--rule: #ccc; /* hex-ok: a fold mark, faint on paper */
		position: absolute;
		inset-inline-start: 50%;
		height: 9pt;
		border-inline-start: 0.3pt dashed var(--rule);
	}
	.fold.top {
		top: 0;
	}
	.fold.bottom {
		bottom: 0;
	}

	/* One half-letter page, in points so the figures in $lib/planBooklet hold. */
	.bk-page {
		/* hex-ok: printed paper, the same in a dark theme: one ink and its greys */
		--paper: #fff; /* hex-ok: paper */
		--ink: #222831; /* hex-ok: ink */
		--grey: #6b7178; /* hex-ok: ink, grey */
		--rule: #b9bdc2; /* hex-ok: ink, rules */
		--sea: #2f5d7c; /* hex-ok: ink, headings */
		position: relative;
		flex: none;
		width: 5.5in;
		height: 8.5in;
		padding: var(--bk-pad);
		background: var(--paper);
		color: var(--ink);
		font-family: var(--font-display);
		overflow: hidden;
		display: flex;
		flex-direction: column;
	}
	.run {
		font: 500 var(--bk-run) / 1 var(--font-sans);
		color: var(--grey);
		text-align: center;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		margin: 0 0 var(--bk-run-gap);
	}
	.weeks {
		display: grid;
		grid-auto-flow: column;
		column-gap: 0;
	}
	.wk {
		padding-inline-end: 9pt;
	}
	.wh {
		display: flex;
		justify-content: space-between;
		gap: 4pt;
		font: 500 6.4pt/1 var(--font-sans);
		color: var(--ink);
		text-transform: uppercase;
		border-bottom: 0.4pt solid var(--rule);
		padding-bottom: 2.4pt;
		margin-bottom: 1.5pt;
		white-space: nowrap;
	}
	.dates {
		color: var(--grey);
		font: 500 5.9pt/1 var(--font-sans);
		white-space: nowrap;
	}
	.it {
		font-size: 8.8pt;
		line-height: var(--bk-line);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.box {
		display: inline-block;
		width: 6pt;
		height: 6pt;
		border: 0.55pt solid var(--ink);
		margin-inline-end: 4pt;
		vertical-align: -0.5pt;
	}

	.cover {
		display: flex;
		flex-direction: column;
		height: 100%;
	}
	.logo {
		display: block;
		max-width: 90%;
		max-height: 64pt;
		margin: 6pt auto 0;
		object-fit: contain;
	}
	.church {
		text-align: center;
		font-size: 15pt;
		margin: 8pt 0 0;
	}
	.rule {
		border: 0;
		border-top: 0.7pt solid var(--ink);
		margin: 14pt 0 16pt;
	}
	.title {
		font-size: 19pt;
		line-height: 1.15;
		font-weight: 400;
		text-align: center;
		margin: 0 0 12pt;
	}
	.body {
		flex: 1;
		min-height: 0;
		overflow: hidden;
		line-height: 1.34;
	}
	.body p {
		margin: 0 0 0.55em;
	}
	.body .h,
	.glance .h {
		font: 500 0.8em/1.2 var(--font-sans);
		color: var(--sea);
		text-transform: uppercase;
		letter-spacing: 0.03em;
		margin: 0.7em 0 0.3em;
	}
	.body ul {
		margin: 0 0 0.55em;
		padding-inline-start: 1.1em;
		list-style: disc;
	}
	.glance {
		border-top: 0.4pt solid var(--rule);
		padding: 8pt 36pt 0;
		font-size: 7.4pt;
		line-height: 10.6pt;
	}
	.glance .h {
		font-size: 6.6pt;
		margin-top: 0;
	}
	.gl {
		display: flex;
		align-items: baseline;
		gap: 4pt;
	}
	.gl .dots {
		flex: 1;
		border-bottom: 0.5pt dotted var(--rule);
	}

	.back {
		margin-top: auto;
		border-top: 0.4pt solid var(--rule);
		padding-top: 16pt;
	}
	/* A round badge or a wide wordmark: either sits centred above. */
	.badge {
		display: block;
		max-width: 62%;
		max-height: 92pt;
		margin: 0 auto 14pt;
		object-fit: contain;
	}
	.who {
		display: flex;
		justify-content: space-between;
		gap: 16pt;
		align-items: flex-start;
	}
	.who > div:first-child {
		flex: 1;
		min-width: 0;
	}
	.who .name {
		font-size: 13pt;
		margin: 0 0 4pt;
	}
	.who .name.small {
		font-size: 8.4pt;
		margin-bottom: 2pt;
	}
	.who .ln {
		font-size: 7.6pt;
		line-height: 1.4;
		color: var(--grey);
		margin: 0;
	}
	.who .link {
		overflow-wrap: anywhere;
	}
	.qr {
		display: flex;
		gap: 9pt;
		align-items: flex-start;
		flex: none;
		width: 50%;
	}
	.qr :global(.bk-qr) {
		width: 60pt;
		flex: none;
		border-radius: 0;
	}
	.notes div {
		border-bottom: 0.4pt solid var(--rule);
		height: 23pt;
	}

	@media (max-width: 640px) {
		.sheet,
		.pages {
			zoom: 0.36;
		}
	}
	@media print {
		.controls,
		.side {
			display: none;
		}
		.page-col {
			padding: 0 !important;
			margin: 0 !important;
			max-width: none !important;
		}
		.preview {
			margin: 0;
			overflow: visible;
		}
		.sheet,
		.pages {
			zoom: 1;
			box-shadow: none;
		}
		.pages {
			display: block;
		}
		.sheet,
		.pages .bk-page {
			break-after: page;
		}
		.preview > .sheet:last-child,
		.pages .bk-page:last-child {
			break-after: auto;
		}
	}
</style>
