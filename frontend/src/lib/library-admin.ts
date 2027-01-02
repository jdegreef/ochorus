import { apiFetch, apiFetchRaw } from './api';
import type { AdminScope } from './adminAccess';
import { catalogPath, type CatalogKind, type CatalogPage, type CatalogQuery } from './adminCatalog';
import type { FavoriteKind } from './favorites.svelte';
import type { Language, SearchHit, SearchType, SourceType } from './library-public';
import type { WorkKind } from './reading-schema';

/** Mask an email for display — first char of the local part, then bullets, then
 *  the domain. The single PII-masking rule shared by both admin user pages, so
 *  the list and the detail page can't drift into masking the same address
 *  differently. Reveal is each page's own local state. */
export function maskEmail(email: string): string {
	const at = email.indexOf('@');
	if (at <= 0) return '•••';
	const local = email.slice(0, at);
	return `${local.slice(0, 1)}${'•'.repeat(Math.max(3, local.length - 1))}${email.slice(at)}`;
}

// --- Admin dashboard ---------------------------------------------------------
// Aggregate content stats for the /admin page. Admin-only (see backend
// accounts.permissions); a non-admin request 401s/403s.

export interface AdminSourceTypeCounts {
	public_domain: number;
	ai_translation: number;
}

export interface AdminTotals {
	works: number;
	books: number;
	published_books: number;
	unpublished_books: number;
	chapters: number;
	sermons: number;
	published_sermons: number;
	plans: number;
	published_plans: number;
	authors: number;
	authors_with_bio: number;
	languages: number;
	words: number;
	chapter_words: number;
	sermon_words: number;
}

export interface AdminLanguageStat {
	code: string;
	name: string;
	native_name: string;
	books: number;
	published_books: number;
	chapters: number;
	sermons: number;
	plans: number;
	bios: number;
	articles: number;
	words: number;
	source_types: AdminSourceTypeCounts;
}

export interface AdminAttention {
	unpublished_books: number;
	unpublished_sermons: number;
	authors_without_bio: number;
	empty_chapters: number;
}

export interface AdminRecentBook {
	slug: string;
	title: string;
	language: string;
	author: string;
	source_type: SourceType;
	is_published: boolean;
	created_at: string;
}

export interface AdminStats {
	totals: AdminTotals;
	languages: AdminLanguageStat[];
	source_types: AdminSourceTypeCounts;
	author_translations: { total: number; stale: number };
	attention: AdminAttention;
	recent_books: AdminRecentBook[];
	/** When the server computed these figures — they are memoised until content
	 *  changes (or five minutes pass), so they can be older than the request.
	 *  Absent from an API that predates the memo. */
	computed_at?: string;
}

/** The dashboard figures; `refresh` asks the server to recompute rather than
 *  answer from its memo (the Refresh button). */
export const getAdminStats = (refresh = false) =>
	apiFetch<AdminStats>(`/api/admin/stats/${refresh ? '?refresh=1' : ''}`);

// The dashboard's "how things are moving": the reader pulse, each language's
// progress toward Level 1, and the review backlog (backend admin_views/trends.py).
export interface AdminPulseSeries {
	d7: number;
	d7_prev: number;
	d30: number;
	d30_prev: number;
	/** One per week of `weeks`, oldest first, this (partial) week last. */
	weekly: number[];
}

export interface AdminTrendLanguage {
	code: string;
	name: string;
	is_live: boolean;
	/** Progress on the language's current level (the first it hasn't finished).
	 *  Absent from an API from before levels, which sends `level1` instead. */
	level?: AdminLevelProgress;
	level1?: { done: number; total: number };
	/** Daily health scores, oldest first (the Language health page's snapshots). */
	health: { date: string; health: number }[];
}

export interface AdminTrends {
	pulse: {
		readers: AdminPulseSeries;
		signups: AdminPulseSeries;
		reading_seconds: AdminPulseSeries;
		zero_searches: AdminPulseSeries;
		weeks: string[];
	};
	languages: AdminTrendLanguage[];
	computed_at: string;
}

/** `refresh` recomputes rather than taking the server's five-minute memo. */
export const getAdminTrends = (refresh = false) =>
	apiFetch<AdminTrends>(`/api/admin/trends/${refresh ? '?refresh=1' : ''}`);

// The dashboard's "needs attention" hub: cheap content-health + demand signals
// aggregated across pages. The API returns raw numbers; the page ranks them and
// owns the labels and links (admin is English-only).
export interface AdminAttentionSignals {
	unpublished_books: number;
	unpublished_sermons: number;
	authors_without_bio: number;
	empty_chapters: number;
	empty_books: number;
	languages_missing_books: { code: string; name: string; sermons: number }[];
	searches: { total_30d: number; zero_30d: number; zero_rate: number };
	/** The viewer's language scope for these counts; null = every language. */
	scope: string[] | null;
	/** The three counts above with how long each one's oldest item has waited.
	 *  Absent from an API from before the dashboard showed it (a deploy window). */
	backlog?: Record<'unpublished_books' | 'unpublished_sermons' | 'authors_without_bio', Waiting>;
	/** The work queues the viewer can open, with how long the oldest has waited. */
	queues: AttentionQueue[];
}

/** `fresh` under a week, `aging` from 7 days, `stale` from 14 (or paused sends). */
export interface Waiting {
	count: number;
	oldest_at: string | null;
	oldest_days: number;
	tone: 'fresh' | 'aging' | 'stale';
}
export interface AttentionQueue extends Waiting {
	key: 'feedback' | 'scheduled' | 'paused';
	label: string;
	href: string;
}

// The team / access console — super admin only. Grant/revoke scoped admin
// access; the backend enforces that only super admins can reach these.
export interface TeamMember {
	email: string;
	scopes: AdminScope[];
	roles: string[];
	/** Roles whose rows lag the role's current preset (it gained capabilities
	 *  after this grant). `languages` is null when the rows disagree, so no
	 *  single re-grant is the faithful fix. */
	outdated: { role: string; missing: string[]; languages: string[] | null }[];
	/** The account's last signed-in request; null = invited, never signed in. */
	last_seen_at: string | null;
	/** When their earliest current grant was made, and who last changed them. */
	granted_at: string | null;
	granted_by: string;
	/** Recent grant/revoke events from the audit log, newest first. */
	history: TeamHistoryItem[];
}
export interface TeamHistoryItem {
	id: number;
	at: string;
	kind: 'grant' | 'revoke' | 'restore';
	actor: string;
	role: string;
	capability: string;
	/** As sent with the grant: a codes list, "*" or a comma string. */
	languages: string[] | string;
	removed: string[];
}
export interface AdminTeam {
	members: TeamMember[];
	super_admins: string[];
	roles: string[];
	capabilities: [string, string][];
	verbs: [string, string][];
	languages: string[];
	/** Each role's plain name and one-line summary, in `roles` order. */
	role_info: { code: string; label: string; summary: string }[];
	/** Language code → English name, for the language chips. */
	language_names: Record<string, string>;
}
export const getAdminTeam = () => apiFetch<AdminTeam>('/api/admin/team/');

// The access model as data — every capability with its label, and each role's
// label, summary and grants (backend PRESETS verbatim, plus the super admin).
// Readable by any admin; the Help & roles page renders it so it can't drift from the presets.
export interface AdminRoles {
	capabilities: { code: string; label: string }[];
	roles: { code: string; label: string; summary: string; grants: Record<string, string> }[];
	languages: Record<string, string>;
}
export const getAdminRoles = () => apiFetch<AdminRoles>('/api/admin/roles/');

/**
 * Fetch the Admin Manual PDF (super-admin only) as an object URL. The endpoint is
 * bearer-gated, so a plain `<a href>` can't reach it — we fetch the blob with the
 * token attached and hand back a `blob:` URL the caller opens in a new tab. The
 * caller owns the URL; revoking it would break the opened tab, so it isn't revoked.
 */
const fetchManualUrl = async (path: string): Promise<string> => {
	const res = await apiFetchRaw(path);
	return URL.createObjectURL(await res.blob());
};

/** The Admin Manual PDF (super admins only). */
export const fetchAdminManualUrl = () => fetchManualUrl('/api/admin/manual/');

/**
 * The Language Admin Manual PDF — readable by any admin (super or a scoped grant);
 * the account menu shows the link only to language admins.
 */
export const fetchLanguageAdminManualUrl = () => fetchManualUrl('/api/admin/language-manual/');

/** Grant a role (or a single capability+verb) to an email, scoped to languages. */
export const grantAdminAccess = (payload: {
	email: string;
	role?: string;
	capability?: string;
	verb?: string;
	languages?: string[];
	/** Put back exactly these rows (Undo after a revoke) instead of granting. */
	restore?: AdminScope[];
	/** Email the grantee about a role grant (the grant form's checkbox). */
	notify?: boolean;
}) =>
	apiFetch<{
		email: string;
		scopes: AdminScope[];
		removed: string[];
		/** What happened to the note: '' when none was asked for. */
		notified: '' | 'sent' | 'skipped' | 'failed';
	}>('/api/admin/team/', {
		method: 'POST',
		body: JSON.stringify(payload)
	});

/** Revoke a grantee's access — all of it, or just one capability. */
export const revokeAdminAccess = (email: string, capability?: string) => {
	const q = new URLSearchParams({ email });
	if (capability) q.set('capability', capability);
	return apiFetch<{ email: string; revoked: number; scopes: AdminScope[] }>(
		`/api/admin/team/?${q}`,
		{ method: 'DELETE' }
	);
};

export const getAdminAttention = () =>
	apiFetch<AdminAttentionSignals>('/api/admin/attention/');

// Worklists behind two of the attention counts — enumerated so the dashboard
// chips can link to something actionable. Fetched only when the reader opens
// the worklist, so the dashboard's own attention call stays counts-only.
export interface AdminUnpublishedBook {
	slug: string;
	language: string;
	title: string;
	author: string;
	chapters: number;
	words: number;
}
export interface AdminUnpublishedSermon {
	slug: string;
	language: string;
	title: string;
	author: string;
}
export interface AdminUnpublished {
	books: AdminUnpublishedBook[];
	sermons: AdminUnpublishedSermon[];
}

/** Unpublished books and sermons — the worklist for the "unpublished" chips. */
export const getAdminUnpublished = () => apiFetch<AdminUnpublished>('/api/admin/unpublished/');

// --- Start here (the dashboard's first-steps card) ----------------------------
export interface OnboardingStep {
	key: string;
	title: string;
	why: string;
	href: string;
	/** Ticked from the admin log: the viewer has done this at least once. */
	done: boolean;
}
export const getOnboarding = () =>
	apiFetch<{ steps: OnboardingStep[] }>('/api/admin/onboarding/');

// --- My work (/admin/my-work) -------------------------------------------------
// What is waiting on the signed-in admin, gathered from the existing queues.
export interface MyWorkItem {
	id: string;
	label: string;
	meta: string;
	at: string;
	href: string;
}
export interface MyWorkSection {
	key: 'feedback' | 'confirm' | 'proposed' | 'emails';
	title: string;
	/** What to say when the section has nothing in it. */
	empty: string;
	href: string;
	items: MyWorkItem[];
}
export const getMyWork = () =>
	apiFetch<{ me: string; sections: MyWorkSection[]; total: number }>('/api/admin/my-work/');

// --- Bible versions (/languages/bibles) ---------------------------------------------

/** A work whose translation notes quote Scripture and never name OWB. */
export interface RequoteItem {
	type: 'book' | 'sermon' | 'bio';
	slug: string;
	title: string;
	quotations: number;
	/** The Bible the notes name, or '' when they name none. */
	source: string;
	/** The open re-quote issue, if one is filed. */
	job_url: string;
}

export interface BibleLanguage {
	code: string;
	name: string;
	status: string;
	bible_code: string;
	bible_label: string;
	bible_licence: string;
	/** Quotes the Open Word Bible, by its settings or the founder's decision. */
	owb: boolean;
	/** Decided OWB, but the settings still name another Bible. */
	settings_lag: boolean;
	backlog: number;
	queued: number;
	/** Only for the language asked for with `?language=`. */
	items?: RequoteItem[];
}

export const getBibles = (language = '') =>
	apiFetch<{ languages: BibleLanguage[]; can_queue: boolean; github: boolean }>(
		`/api/admin/bibles/${language ? `?language=${encodeURIComponent(language)}` : ''}`
	);

export const queueRequote = (type: RequoteItem['type'], slug: string, language: string) =>
	apiFetch<{ url: string; created: boolean }>('/api/admin/bibles/requote/', {
		method: 'POST',
		body: JSON.stringify({ type, slug, language })
	});

// --- Jobs board (/languages/jobs) -------------------------------------------------

/** Where one open job is now (backend `admin_views/jobs_board.py`). */
export type JobBoardStatus =
	| 'queued'
	| 'in_progress'
	| 'stalled'
	| 'done'
	| 'unknown';

export interface JobBoardRow {
	kind: 'translation' | 'content_edit';
	/** book / sermon / plan / bio / topic / article, or a content-edit kind. */
	type: string;
	slug: string;
	language: string;
	title: string;
	number: number | null;
	url: string;
	status: JobBoardStatus;
	/** The open PR shipping it, when there is one. */
	pr_url: string | null;
	/** `urgent` jobs are taken before older ones. */
	priority?: 'normal' | 'urgent';
	/** The batch the job was filed in ('' when none). */
	batch?: string;
	created_at: string;
	updated_at: string;
}

export interface JobsBoard {
	configured: boolean;
	/** ok, stale (last good read), partial (content-edit read failed), down, off. */
	github: 'ok' | 'stale' | 'partial' | 'down' | 'off';
	read_at?: string | null;
	stale_after_hours?: number;
	counts?: Partial<Record<JobBoardStatus, number>>;
	jobs: JobBoardRow[];
}

/** Every open job; `refresh` skips the server's ~2-minute cached read. */
export const getJobsBoard = (refresh = false) =>
	apiFetch<JobsBoard>(`/api/admin/jobs/${refresh ? '?refresh=1' : ''}`);

/** Release a worker's claim, or withdraw a job (closed as not planned). */
export const actOnJob = (number: number, action: 'release' | 'withdraw') =>
	apiFetch<{ number: number; action: string; ok: boolean }>('/api/admin/jobs/action/', {
		method: 'POST',
		body: JSON.stringify({ number, action })
	});

// --- System status (/admin/status) -------------------------------------------
// When each scheduled job last ran (JobHeartbeat) and whether email goes out.
export type JobState = 'ok' | 'late' | 'failing' | 'paused' | 'never';
export interface StatusJob {
	name: string;
	label: string;
	group: 'email_cron' | 'deploy';
	state: JobState;
	late_after_minutes: number | null;
	last_started_at: string | null;
	last_ok_at: string | null;
	last_error: string;
	runs: number;
}
export interface AdminStatus {
	now: string;
	sending: {
		enabled: boolean;
		switch_on: boolean;
		provider_key_set: boolean;
		base_urls_set: boolean;
		allowlist_size: number;
		/** EMAIL_LANGUAGES: the email languages that get email; empty = every language ("*"). */
		languages: string[];
	};
	jobs: StatusJob[];
	content: {
		unbuilt_changes: number;
		deploy_fired_at: string | null;
		last_audit_scan_at: string | null;
		last_health_snapshot: string | null;
	};
	worst: 'ok' | 'late' | 'failing' | 'never';
	/** The slowest admin endpoints since this release went live (config/timing.py). */
	timings?: AdminTiming[];
}
export interface AdminTiming {
	/** Method and URL pattern, e.g. `GET /api/admin/coverage/`. */
	endpoint: string;
	calls: number;
	avg_ms: number;
	max_ms: number;
	/** Calls that took a second or more. */
	slow: number;
	avg_queries: number;
	last_at: string | null;
}
export const getAdminStatus = () => apiFetch<AdminStatus>('/api/admin/status/');

/** What is merged on main but not live yet, and when the deploy train leaves. */
export interface PendingDeploy {
	live_commit: string;
	main_commit: string;
	/** null when GitHub couldn't be asked (`github` says why). */
	ahead_by: number | null;
	commits: { sha: string; title: string; at: string; url: string }[];
	next_train_at: string;
	deploy_train: boolean;
	/** A super admin with a deploy token set: the Deploy now button works. */
	can_deploy: boolean;
	github: 'ok' | 'stale' | 'down' | 'off';
	read_at?: string;
}
export const getPendingDeploy = (refresh = false) =>
	apiFetch<PendingDeploy>(`/api/admin/status/deploys/${refresh ? '?refresh=1' : ''}`);
export const deployNow = (force = false) =>
	apiFetch<{ started: boolean; detail: string }>('/api/admin/status/deploy-now/', {
		method: 'POST',
		body: JSON.stringify({ force })
	});

export type PrCheck = 'passing' | 'failing' | 'running' | 'none' | null;
export interface OpenPr {
	number: number;
	title: string;
	url: string;
	author: string;
	draft: boolean;
	auto_merge: boolean;
	created_at: string;
	/** The required check on the head commit; null when it wasn't looked up. */
	check: PrCheck;
	/** How many queue jobs it ships. */
	jobs: number;
}
export interface OpenPrs {
	configured: boolean;
	prs: OpenPr[];
	read_at?: string;
	stale?: boolean;
	required_check?: string;
}
export const getOpenPrs = (refresh = false) =>
	apiFetch<OpenPrs>(`/api/admin/status/prs/${refresh ? '?refresh=1' : ''}`);

/** A setup step outside the code: `auto` ones are read from settings. */
export interface Chore {
	id: string;
	title: string;
	why: string;
	where: string;
	done: boolean;
	how: 'auto' | 'manual';
	by: string;
	at: string | null;
}
export const getChores = () => apiFetch<{ chores: Chore[] }>('/api/admin/status/chores/');
export const markChore = (id: string, done: boolean) =>
	apiFetch<{ id: string; done: boolean }>('/api/admin/status/chores/', {
		method: 'POST',
		body: JSON.stringify({ id, done })
	});

// --- Inventory lists (/content/books, /content/authors, …) ------------------------
// One page of one kind, filtered and sorted server-side; the per-kind columns
// and links live in `#lib/adminCatalog`.
export const getAdminCatalog = (kind: CatalogKind, query: CatalogQuery = {}) =>
	apiFetch<CatalogPage>(catalogPath(kind, query));

export interface AdminAuthorWithoutBio {
	slug: string;
	name: string;
	books: number;
	sermons: number;
}

/** Non-imprint authors with an empty bio, most-carrying first. */
export const getAdminAuthorsWithoutBio = () =>
	apiFetch<AdminAuthorWithoutBio[]>('/api/admin/authors-without-bio/');

// The cover wall: every published edition's cover, what kind of picture it is,
// and — for a museum painting — the painter. Read-only; see the backend view.
export type CoverTier = 'painting' | 'original' | 'derived' | 'designed' | 'plate' | 'none' | 'other';
export interface AdminCoverArtwork {
	artist: string;
	title: string;
	year: string;
	source: string;
	institution: string;
	object_id: number;
}
export interface AdminCover {
	slug: string;
	language: string;
	title: string;
	author: { slug: string; name: string };
	cover_url: string;
	tier: CoverTier;
	artwork: AdminCoverArtwork | null;
}
export const getAdminCovers = () => apiFetch<AdminCover[]>('/api/admin/covers/');

// Per-language health: one composite score (readiness + coverage + engagement)
// per language, ranked, so the dashboard can lead with where the
// next hour of work should go. Read-only and derived — see the backend view.
export type HealthScoreKey = 'readiness' | 'coverage' | 'engagement';
/** What each component weighs in the composite (sums to 1). */
export type HealthWeights = Record<HealthScoreKey, number>;
/** The kinds of content coverage blends. */
export type ShelfKind = 'books' | 'sermons' | 'bios' | 'plans';
export interface AdminLanguageHealth {
	code: string;
	name: string;
	native_name: string;
	rtl: boolean;
	is_source: boolean;
	is_live: boolean;
	/** 0–100 composite. */
	health: number;
	/** Each component in 0–1; the composite's ingredients. */
	scores: Record<HealthScoreKey, number>;
	content: {
		published_books: number;
		sermons: number;
		bios: number;
		plans: number;
		chapters: number;
		words: number;
	};
	readiness: { ready: boolean; blocking: { key: string; label: string }[] };
	readers: number;
	/** Daily scores for the last eight weeks, oldest first, scored by the
	 *  current formula only. Absent from an API without snapshots. */
	trend?: { date: string; health: number }[];
	/** Today's score minus the latest point at least a week old; null when
	 *  there is no such point yet. */
	week_change?: number | null;
	/** Readers whose site language this is, reading a work it has no edition
	 *  of (admin_views/demand.py). Shown beside the score, not part of it. */
	reading_elsewhere: number;
	/** Progress on the language's current level of the named content targets
	 *  (library/content_targets.py): the first level it hasn't finished. Null for
	 *  the source language; absent from an API before targets existed. */
	level?: AdminLevelProgress | null;
}

export const getAdminLanguageHealth = () =>
	apiFetch<{
		source_published_books: number;
		weights: HealthWeights;
		/** Readers that earn full engagement credit. Absent from an API deployed
		 *  before the fixed target, which scored against the busiest language. */
		engagement_target?: number;
		/** Readers are those active in this many days. Absent from an API that
		 *  counted all-time readers. */
		reader_window_days?: number;
		/** How coverage weighs each kind (sums to 1), and the source language's
		 *  count of each. Absent from an API that scored coverage on books alone. */
		coverage_mix?: Record<ShelfKind, number>;
		source_shelf?: Record<ShelfKind, number>;
		languages: AdminLanguageHealth[];
	}>('/api/admin/language-health/');

// Per-language drill-down: what's translated into a language + the next items
// to work on.

export interface AdminLangBook {
	slug: string;
	title: string;
	author: string;
	chapters: number;
	source_type: SourceType;
	is_published: boolean;
}

export interface AdminLangSermon {
	slug: string;
	title: string;
	author: string;
	word_count: number;
	is_published: boolean;
}

export interface AdminLangPlan {
	slug: string;
	title: string;
	days: number;
	is_published: boolean;
}

export interface AdminLangBio {
	slug: string;
	name: string;
}

/** Like a sermon, but authorless; carries source_type (original or AI translation). */
export interface AdminLangArticle {
	slug: string;
	title: string;
	word_count: number;
	source_type: SourceType;
	is_published: boolean;
}

export interface AdminLangTodo {
	books: { slug: string; title: string; author: string }[];
	sermons: { slug: string; title: string; author: string }[];
	plans: { slug: string; title: string }[];
	/** Ranked by how much of the library the author carries — see _bios_todo. */
	bios: { slug: string; name: string; book_count: number; sermon_count: number }[];
	/**
	 * Shelves with no title in this language. NOT truncated like the others: an
	 * untranslated shelf is hidden from the language entirely (topic prose has no
	 * English fallback), so this is a completeness checklist, not a ranked queue.
	 */
	topics: { slug: string; title: string }[];
	/** English articles not yet in this language, highest sort_order first. */
	articles: { slug: string; title: string }[];
}

export interface AdminLanguageDetail {
	language: Language;
	/** Null for a code that has content but no registry row (e.g. en-modern). */
	settings: LanguageSettings | null;
	is_source: boolean;
	english_counts: { books: number; sermons: number; plans: number; bios: number; articles: number };
	books: AdminLangBook[];
	sermons: AdminLangSermon[];
	plans: AdminLangPlan[];
	bios: AdminLangBio[];
	/** Shelves that exist in this language — i.e. that have a title here. */
	topics: { slug: string; title: string }[];
	articles: AdminLangArticle[];
	todo: AdminLangTodo;
}

// Readiness: is a language ready to go live, and what's still missing? A
// separate request from the detail payload because the Bible check makes a live
// call to the Take Root API — it shouldn't ride along on every page load.
//
// `status` values: 'pass' | 'fail' | 'unknown' | 'skipped'.
//   - `unknown` means the question couldn't be answered here (no network for the
//     Bible check; the API container can't see the frontend's message
//     catalogues). It does NOT block: interface completeness is enforced at
//     build time, where a live locale with a missing key fails the build.
//   - `skipped` means the threshold is 0, or the check doesn't apply (English).
export interface ReadinessCheck {
	key: string;
	label: string;
	status: 'pass' | 'fail' | 'unknown' | 'skipped';
	detail: string;
	current: number | null;
	required: number | null;
}

export interface LanguageThresholds {
	min_books: number;
	min_sermons: number;
	min_bios: number;
	min_plans: number;
	require_all_topics: boolean;
	require_complete_ui: boolean;
}

export interface AdminLanguageReadiness {
	code: string;
	/** True when no check is failing — `unknown` doesn't count against it. */
	ready: boolean;
	/** Keys of the failing checks, for a one-line summary. */
	blocking: string[];
	/** Subset of `blocking` that `force` can't override — a launch past these
	 *  guarantees a failed reader build (today: a missing/incomplete UI
	 *  catalogue), so "launch anyway" is refused for them. */
	unforceable: string[];
	status: string;
	checks: ReadinessCheck[];
	thresholds: LanguageThresholds;
}

export const getAdminLanguageReadiness = (code: string) =>
	apiFetch<AdminLanguageReadiness>(
		`/api/admin/languages/${encodeURIComponent(code)}/readiness/`
	);

/** Edit the bar. Partial: send only what changed. 0 disables a count check. */
export const updateAdminLanguageThresholds = (
	code: string,
	patch: Partial<LanguageThresholds>
) =>
	apiFetch<{ code: string; updated: string[]; thresholds: LanguageThresholds }>(
		`/api/admin/languages/${encodeURIComponent(code)}/thresholds/`,
		{ method: 'PATCH', body: JSON.stringify(patch) }
	);

// Going live. Deliberately NOT a status write: the reader is a prerendered
// static site, so the server re-runs the readiness checks, records the launch,
// and triggers the reader's rebuild. `deploy.status` and `launched` are separate
// facts — a language can be recorded live while the rebuild failed — and the UI
// must not merge them into one green tick.
export interface GoLiveResult {
	launched: boolean;
	/** Only on refusal: 'not_ready' (force overrides it) or 'unbuildable' (a hard
	 *  blocker force can't override — see `readiness.unforceable`). `readiness`
	 *  explains why in both cases. */
	reason?: string;
	already_live?: boolean;
	/** True when launched despite failing checks. */
	forced?: boolean;
	went_live_at?: string | null;
	deploy?: { status: 'triggered' | 'not_configured' | 'failed'; detail: string };
	readiness?: AdminLanguageReadiness;
}

/** `force` launches despite failing checks; the result records that it was forced. */
export const goLiveAdminLanguage = (code: string, force = false) =>
	apiFetch<GoLiveResult>(`/api/admin/languages/${encodeURIComponent(code)}/go-live/`, {
		method: 'POST',
		body: JSON.stringify({ force })
	});

/** What actually SHIPPED, as opposed to what was decided — reads the live sitemap. */
export const checkAdminLanguageDeploy = (code: string) =>
	apiFetch<{ status: 'deployed' | 'pending' | 'unknown' | 'n/a'; detail: string }>(
		`/api/admin/languages/${encodeURIComponent(code)}/deploy-check/`
	);

/** A launch step outside the app (edge rule, Search Console, …), ticked by hand. */
export interface GoLiveStep {
	id: string;
	title: string;
	why: string;
	where: string;
	/** Text to copy, already filled in for this language; may be empty. */
	copy: string;
	done: boolean;
	by: string;
	at: string | null;
}

export const getGoLiveSteps = (code: string) =>
	apiFetch<{ code: string; steps: GoLiveStep[] }>(
		`/api/admin/languages/${encodeURIComponent(code)}/golive-steps/`
	);

export const markGoLiveStep = (code: string, step: string, done: boolean) =>
	apiFetch<{ code: string; step: string; done: boolean }>(
		`/api/admin/languages/${encodeURIComponent(code)}/golive-steps/`,
		{ method: 'POST', body: JSON.stringify({ step, done }) }
	);

export const getAdminLanguageDetail = (code: string) =>
	apiFetch<AdminLanguageDetail>(`/api/admin/languages/${encodeURIComponent(code)}/`);

/** A work this language's readers are reaching for in another language, with
 *  its evidence: readers reading it elsewhere, and failed searches here that
 *  find it in English. */
export interface AdminWantedWork {
	type: 'book' | 'sermon' | 'article';
	slug: string;
	title: string;
	author: string;
	readers: number;
	searches: number;
	/** Under copyright: no translation job can be filed. */
	blocked: boolean;
}

export const getAdminLanguageWanted = (code: string) =>
	apiFetch<{ language: string; days: number; works: AdminWantedWork[] }>(
		`/api/admin/languages/${encodeURIComponent(code)}/wanted/`
	);

// The Language Content Targets: one language against the named Level 1 set
// (library/content_targets.py). Done = a published edition in this language.
export interface AdminTargetItem {
	slug: string;
	title: string;
	author: string;
	done: boolean;
	/** An edition exists but is unpublished. */
	drafted: boolean;
	/** Under copyright: no translation job can be filed. */
	blocked: boolean;
	/** Plans only: source books/articles this language still lacks. */
	waiting_on?: string[];
}

export interface AdminTargetKind {
	key: 'bios' | 'books' | 'sermons' | 'plans' | 'articles';
	job_type: TranslationJobType;
	label: string;
	target: number;
	done: number;
	groups: { label: string; items: AdminTargetItem[] }[];
}

export interface AdminLanguageTargets {
	language: string;
	/** The level shown: the one asked for, else the language's current level. */
	level: { number: number; name: string };
	/** Every level, lowest first, for the switcher. */
	levels: { number: number; name: string }[];
	kinds: AdminTargetKind[];
	topics: { target: number; done: number } | null;
	/** The language's Open Word Bible books on the shelf; null below Level 2.
	 *  Built from the OWB, never translated, so nothing here is queueable. */
	bible: { target: number; done: number } | null;
}

/** One language against one level, as the health page and dashboard show it. */
export interface AdminLevelProgress {
	number: number;
	name: string;
	done: number;
	total: number;
}

/** `level` omitted: the language's current level (the first it hasn't finished). */
export const getAdminLanguageTargets = (code: string, level?: number) =>
	apiFetch<AdminLanguageTargets>(
		`/api/admin/languages/${encodeURIComponent(code)}/targets/${level ? `?level=${level}` : ''}`
	);

// Adding a language. The row IS the language: the translate_* commands read
// their Bible and glossary from it, so creating one here is what makes the
// work queueable. Created as a draft — creating and launching are separate
// decisions, and launching runs its own checks.

export interface LanguageSettings {
	code: string;
	name: string;
	native_name: string;
	bible_code: string;
	bible_label: string;
	/** Blank for a public-domain Bible, which is most of them. Non-blank means
	 *  the language cannot go live until `bible_attribution` is filled in — see
	 *  the attribution check in backend/library/readiness.py. */
	bible_licence: string;
	/** The credit line readers see in the footer of that locale. */
	bible_attribution: string;
	rtl: boolean;
	glossary: Record<string, string>;
	/** The terms a glossary must cover, in the order the form should show them. */
	glossary_terms: string[];
	missing_glossary_terms: string[];
	/** Defined in backend/library/language_seed.py — the deploy re-asserts it,
	 *  so the admin refuses to edit it rather than let a change be reverted. */
	repo_managed: boolean;
}

export interface NewLanguage {
	code: string;
	name: string;
	native_name: string;
	bible_code: string;
	bible_label: string;
	/** Carried from the suggestion's licence so the obligation is recorded at
	 *  the moment the Bible is chosen, not remembered later. Optional because
	 *  the usual answer is "public domain, nothing owed". */
	bible_licence?: string;
	/** Not collected at create time — the credit line is written on the
	 *  language's settings page, which is also where the readiness failure
	 *  points. Present here because settings PATCHes share this shape. */
	bible_attribution?: string;
	rtl: boolean;
	glossary: Record<string, string>;
}

export interface CreateLanguageResult {
	language: Language;
	/** False when the Bible API couldn't be reached — not a rejection. */
	bible_verified: boolean;
	bible_note: string;
	next_steps: string[];
}

/** What the add-language form needs: the glossary contract and taken codes. */
/** A language worth adding next: everything the form needs, pre-filled. */
export interface LanguageSuggestion {
	code: string;
	name: string;
	native_name: string;
	rtl: boolean;
	bible: string;
	bible_label: string;
	public_domain: boolean;
	licence: string;
	attribution_required: boolean;
	speakers_millions: number;
}

export const getAdminLanguageForm = () =>
	apiFetch<{
		glossary_terms: string[];
		existing: string[];
		/** Best-effort — empty if Take Root's catalogue is unreachable. */
		suggestions: LanguageSuggestion[];
	}>('/api/admin/languages/');

export const createAdminLanguage = (payload: NewLanguage) =>
	apiFetch<CreateLanguageResult>('/api/admin/languages/', {
		method: 'POST',
		body: JSON.stringify(payload)
	});

/** Edit identity. 409 for a repo-defined language; partial, send what changed. */
export const updateAdminLanguageSettings = (
	code: string,
	patch: Partial<Omit<NewLanguage, 'code'>>
) =>
	apiFetch<{
		code: string;
		updated: string[];
		bible_verified: boolean;
		bible_note: string;
		settings: LanguageSettings;
	}>(`/api/admin/languages/${encodeURIComponent(code)}/settings/`, {
		method: 'PATCH',
		body: JSON.stringify(patch)
	});

// Translation job queue: the "Translate" buttons on the language page file
// GitHub issues that a Claude Code worker session processes one at a time.
// State is derived — queued = open issue, in_progress = claimed by a worker;
// a finished job's item simply leaves the todo list once its translation ships.

export type TranslationJobType = 'book' | 'sermon' | 'plan' | 'bio' | 'topic' | 'article';

export interface AdminTranslationJob {
	type: TranslationJobType;
	slug: string;
	language: string;
	url: string;
	number: number;
	state: 'queued' | 'in_progress';
	priority?: 'normal' | 'urgent';
	batch?: string;
	per_pr?: number | null;
	created_at: string;
}

export interface AdminTranslationJobs {
	configured: boolean;
	jobs: AdminTranslationJob[];
	/** When the queue was read from GitHub (the server reuses a read for ~2 min). */
	read_at?: string;
	/** True when GitHub failed and this is the last queue it answered with. */
	stale?: boolean;
}

/** The open queue; `refresh` skips the server's ~2-minute cached read. */
export const getAdminTranslationJobs = (refresh = false) =>
	apiFetch<AdminTranslationJobs>(`/api/admin/translation-jobs/${refresh ? '?refresh=1' : ''}`);

/**
 * Group open translation jobs into per-language, per-type counts — what the
 * dashboard's "+N queued" overlay reads as `counts[language][type]`. Both
 * `queued` and `in_progress` count (neither is live yet). A type with no
 * column on the caller's table (e.g. `topic`) is still tallied but simply
 * never looked up. English never appears — the queue rejects it as a target.
 */
export const countJobsByLanguageType = (
	jobs: readonly Pick<AdminTranslationJob, 'language' | 'type'>[]
): Record<string, Partial<Record<TranslationJobType, number>>> => {
	const counts: Record<string, Partial<Record<TranslationJobType, number>>> = {};
	for (const j of jobs) {
		const lang = (counts[j.language] ??= {});
		lang[j.type] = (lang[j.type] ?? 0) + 1;
	}
	return counts;
};

/** How a set of jobs filed together ships: ahead of older jobs or not, as one
 *  batch of `per_pr` items per PR, with a note for the worker. */
export interface JobBatchOptions {
	priority?: 'normal' | 'urgent';
	batch?: string;
	per_pr?: number;
	note?: string;
}

export const createAdminTranslationJob = (
	body: {
		type: TranslationJobType;
		slug: string;
		language: string;
	} & JobBatchOptions
) =>
	apiFetch<{ job: AdminTranslationJob; created: boolean }>('/api/admin/translation-jobs/', {
		method: 'POST',
		body: JSON.stringify(body)
	});

// Translation-coverage matrix: works (rows) × languages (columns). A book cell
// carries its source_type; sermon/plan cells are "present". Missing = absent.
// (Articles: see AdminCoverage.articles.)

export interface AdminCoverageRow {
	slug: string;
	title: string;
	author?: string;
	/** Books only: the series this work belongs to, and its volume. */
	series?: string;
	series_position?: number | null;
	cells: Record<string, SourceType | 'present'>;
	/** Distinct signed-in readers of the work in any language — the priority
	 * sort's demand signal. Absent on articles (no reading-layer rows) and
	 * across the deploy window. */
	readers?: number;
	/** Languages whose translation was made from English that has since changed
	 * — the wording may describe text that no longer exists. Books, sermons and
	 * articles compare deploy-time fingerprints (library/translation_staleness);
	 * bios use AuthorTranslation.source_stale. Absent when none. */
	stale?: string[];
	/** Books only: under copyright (corrections.COPYRIGHT_BLOCKED_SLUGS) — every
	 * edition stays unpublished and no translation may be filed, so its missing
	 * cells are locked, not gaps. Absent otherwise. */
	blocked?: boolean;
	/** The title would show a reader nothing (blank, or only zero-width /
	 * bidi characters) — text.is_blank_title. Absent otherwise. */
	untitled?: boolean;
	/** Books, sermons and articles: language → readers whose site language it
	 *  is, reading this work elsewhere for want of their own edition
	 *  (library/demand.py, reading signal only). Only languages with any;
	 *  absent when none. A missing cell, not always an open gap (see isGap). */
	asking?: Record<string, number>;
}

// A matrix column. `queueable` is true only for languages the translation-jobs
// queue accepts (a registered non-English target) — a column can exist for a
// stray content language the registry never adopted, which can't be queued.
export interface AdminCoverageLanguage extends Language {
	queueable: boolean;
	/** Zero-result searches by this language's readers in the last 30 days —
	 * demand its content isn't answering. Optional across the deploy window. */
	unmet_searches?: number;
}

export interface AdminCoverage {
	/** When the server built the matrix: it memoises it until content changes,
	 *  and for at most five minutes (AdminCoverageView). */
	computed_at?: string;
	languages: AdminCoverageLanguage[];
	books: AdminCoverageRow[];
	sermons: AdminCoverageRow[];
	plans: AdminCoverageRow[];
	// Row = author; the English cell is the original Author.bio_html, translated
	// cells carry ai_translation.
	bios: AdminCoverageRow[];
	// Row = article slug, titled by its h1; no author. The English original is
	// "present", translated cells carry ai_translation. Optional
	// across the deploy window (an SPA ahead of the API).
	articles?: AdminCoverageRow[];
	// The series the Books matrix can be narrowed to. Optional across the
	// deploy window, like `articles`.
	series?: { slug: string; title: string }[];
}

export const getAdminCoverage = (refresh = false) =>
	apiFetch<AdminCoverage>(`/api/admin/coverage/${refresh ? '?refresh=1' : ''}`);

/** A stale translation still matches its (changed) English — e.g. the English
 * fix was a typo — so re-baseline it and clear its ↻. A translate act in that language. */
export const markTranslationCurrent = (body: {
	kind: 'book' | 'sermon' | 'article';
	slug: string;
	language: string;
}) =>
	apiFetch<{ ok: boolean }>('/api/admin/coverage/mark-current/', {
		method: 'POST',
		body: JSON.stringify(body)
	});

// Content audit: quality (book-qa heuristics) + integrity findings. Each check
// is a capped list with a total.

export interface Capped<T> {
	total: number;
	items: T[];
	/** Findings a reviewer has accepted as known and removed from `total` — set
	 *  only on the dismissible quality checks. Shown so an emptied check still
	 *  reads as examined, not overlooked. */
	dismissed?: number;
}

export interface AuditChapterFinding {
	book: string;
	language: string;
	order: number;
	title: string;
	word_count?: number;
	avg_words?: number;
	paragraphs?: number;
	starts?: string;
	/** mid_sentence_splits: about the last line of the chapter. */
	ends?: string;
	/** mid_sentence_splits: about the first line of the NEXT chapter ('' if it
	 *  is empty). Optional: a payload restored from sessionStorage may predate it. */
	next_starts?: string;
	/** loose_text: how many runs sit outside any block, and the first, cut short. */
	loose_runs?: number;
	loose?: string;
}

export interface AdminAudit {
	quality: {
		generic_titles: Capped<AuditChapterFinding>;
		tiny_chapters: Capped<AuditChapterFinding>;
		giant_chapters: Capped<AuditChapterFinding>;
		fragmented: Capped<AuditChapterFinding>;
		missing_dropcap: Capped<AuditChapterFinding>;
		mid_sentence_splits: Capped<AuditChapterFinding>;
		loose_text: Capped<AuditChapterFinding>;
		duplicate_titles: Capped<{ book: string; language: string; title: string; count: number }>;
	};
	integrity: {
		empty_books: Capped<{ book: string; language: string; title: string; author: string }>;
		empty_chapters: Capped<AuditChapterFinding>;
		order_gaps: Capped<{ book: string; language: string; missing: number[]; count: number }>;
		broken_plan_days: Capped<{
			plan: string;
			language: string;
			day: number;
			book: string;
			order: number | null;
			/** Set on an article day (then `book` is empty and `order` null). */
			article?: string;
		}>;
	};
	/** Content languages that have any finding or any non-empty chapter (so a
	 *  clean edition's length chart is reachable) — computed over the unfiltered
	 *  result, so the picker is stable whatever `language` is selected. */
	languages: string[];
	/** Registry-sourced display names for `languages`, so an edition an admin
	 *  added without a frontend deploy still reads as itself, not a bare code. */
	language_names: Record<string, string>;
	/** The edition this response is filtered to, or '' for all. */
	language: string;
	/** ISO timestamp of the (possibly cached) scan this result was built from —
	 *  the "last run" the page shows. */
	scanned_at: string;
	/** What the scan behind this result covered and why it ran: `manual` is a
	 *  Re-run (recorded in the scan history), `view` a cache miss on open. */
	scan: AuditScanScope;
	/** The nightly, recorded scan (`manage.py audit_scan` from the email cron). */
	schedule: AuditSchedule;
	/** Chapter-length histogram for the edition in view. Optional: a payload
	 *  restored from sessionStorage may predate it. */
	chapter_lengths?: ChapterLengths;
	/** Editions ranked by open quality flags ("worst books first"), grouped on
	 *  the server over the uncapped scan — the item lists above stop at the cap,
	 *  so the browser can't group them accurately. Accepted findings excluded;
	 *  follows `language`. `total` is how many editions have any open flag.
	 *  Optional: a payload restored from sessionStorage may predate it. */
	worst_books?: Capped<AuditWorstBook>;
}

export interface AuditWorstBook {
	book: string;
	language: string;
	/** The edition's title, or '' if its row is gone since the scan. */
	title: string;
	total: number;
	/** Open flags per quality check key, biggest first. */
	by_check: Record<string, number>;
}

export interface AuditScanScope {
	editions: number;
	chapters: number;
	duration_ms: number;
	trigger: 'manual' | 'view';
}

export interface AuditSchedule {
	/** The UTC hour the nightly scan becomes due. */
	hour_utc: number;
	/** ISO start of the last scheduled scan, or null if none is recorded. */
	last_at: string | null;
	/** What its integrity alert did: '' not evaluated, none, sent, skipped, failed. */
	last_alert: '' | 'none' | 'sent' | 'skipped' | 'failed' | null;
	/** When the next is expected (may be in the past while it is due). */
	next_at: string;
	/** Well past its mark with no scan — usually the cron isn't running. */
	overdue: boolean;
}

/** Non-empty chapters bucketed by word count (backend `qa.length_bucket`).
 *  `counts` has one more entry than `edges`: bucket i spans edges[i-1]..edges[i],
 *  the first is open below and the last open above. Both thresholds are always
 *  among the edges — they come from qa.py, never from this file. */
export interface ChapterLengths {
	edges: number[];
	counts: number[];
	/** Under this many words a chapter is flagged tiny. */
	tiny_max: number;
	/** Over this many words a chapter is flagged giant. */
	giant_min: number;
}

/**
 * @param language a content-language code to filter to, or '' for all editions.
 * @param refresh  force a fresh server scan instead of the cached one (Re-run).
 */
export const getAdminAudit = (language = '', refresh = false) => {
	const q = new URLSearchParams();
	if (language) q.set('language', language);
	if (refresh) q.set('refresh', '1');
	const qs = q.toString();
	return apiFetch<AdminAudit>(`/api/admin/audit/${qs ? `?${qs}` : ''}`);
};

/** Identifies one dismissible quality finding: the check plus the finding's
 *  natural key. `ref` is the chapter order (chapter-shaped checks) or the
 *  duplicated title (duplicate_titles) — the same tail the API keys on. */
export interface AuditDismissTarget {
	check: string;
	book: string;
	language: string;
	ref: string;
}

/** Accept one advisory quality finding as known — it drops out of the audit. */
export const dismissAuditFinding = (t: AuditDismissTarget & { note?: string }) =>
	apiFetch<{ ok: boolean; created: boolean }>('/api/admin/audit/dismiss/', {
		method: 'POST',
		body: JSON.stringify(t)
	});

/** Undo an acceptance, returning the finding to the audit. */
export const undoAuditDismissal = (t: AuditDismissTarget) => {
	const q = new URLSearchParams({
		check: t.check,
		book: t.book,
		language: t.language,
		ref: t.ref
	});
	return apiFetch<{ ok: boolean }>(`/api/admin/audit/dismiss/?${q}`, { method: 'DELETE' });
};

// A period-over-period change for a dashboard stat, or null when there's no
// prior baseline to divide by — a brand-new metric reads "new" rather than a
// fake +100%. Shared by the admin stat pages so their trend chips stay
// identical (render one with <TrendChip>).
//
// `bad` marks a change that is a regression whatever its direction (a rising
// zero-result rate); left unset, the chip reads up as good and down as bad.
export type Trend = { dir: 'up' | 'down' | 'flat'; text: string; bad?: boolean } | null;

// Below this baseline a percentage is noise: 1 → 30 sign-ups is "+2900%",
// true and useless. Small bases report the absolute change ("+29 vs 1") instead.
const SMALL_BASE = 20;

const signed = (n: number) => `${n > 0 ? '+' : ''}${n}`;
const dirOf = (n: number): 'up' | 'down' | 'flat' => (n > 0 ? 'up' : n < 0 ? 'down' : 'flat');

/** The change between two periods: the count, and the percentage once the
 *  base is big enough to mean something (null below it). Shared by the trend
 *  chips and the Engagement page's summary sentence, so both follow one rule. */
export const periodChange = (cur: number, prev: number) => ({
	delta: cur - prev,
	pct: prev >= SMALL_BASE ? Math.round(((cur - prev) / prev) * 100) : null
});

export const periodTrend = (cur: number, prev: number): Trend => {
	if (prev <= 0) return cur > 0 ? { dir: 'up', text: 'new' } : null;
	const { delta, pct } = periodChange(cur, prev);
	// The baseline rides along, because "+29" means nothing without it.
	if (pct === null) return { dir: dirOf(delta), text: `${signed(delta)} vs ${prev}` };
	return { dir: dirOf(pct), text: `${signed(pct)}%` };
};

/** The change between two RATES (0–1), in percentage points — a rate moving
 *  from 40% to 44% is "+4 pts", not "+10%". Null without a prior period to
 *  compare against. `lowerIsBetter` flips which direction reads as bad. */
export const pointsTrend = (
	cur: number,
	prev: number | null,
	{ lowerIsBetter = false }: { lowerIsBetter?: boolean } = {}
): Trend => {
	if (prev === null) return null;
	const d = Math.round((cur - prev) * 100);
	const dir = dirOf(d);
	return { dir, text: `${signed(d)} pts`, bad: lowerIsBetter ? d > 0 : d < 0 };
};

// Reading-engagement analytics (aggregate-only).

export interface EngagementOverview {
	readers: number;
	progress_rows: number;
	active_1d: number;
	active_7d: number;
	/** Distinct readers active in the 7 days BEFORE the last 7 — the denominator
	 *  for an honest week-over-week delta, not a bare count. */
	active_7d_prev: number;
	active_30d: number;
	/** The 30 days before the last 30, for the same reason. */
	active_30d_prev: number;
	readers_with_marks: number;
	marked_chapters: number;
	/** Total hearts (Favorites) saved, with a rows-created week-over-week window. */
	hearts: number;
	hearts_7d: number;
	hearts_7d_prev: number;
	total_users: number;
}

/** What a reading row's slug names — see WorkKind on the server. */
export type EngagementKind = 'book' | 'sermon' | 'bio' | 'article';

/** One row of the reach-vs-depth "Top content" leaderboard: a work with the
 *  four figures that read across a book, sermon or biography at once — how many
 *  reached it, finished it, hearted it, and marked it up. */
export interface EngagementTopRow {
	kind: EngagementKind;
	slug: string;
	title: string;
	author: string;
	readers: number;
	/** Distinct readers who finished (the synced `finished_at` stamp). */
	finishers: number;
	hearts: number;
	/** Distinct readers who highlighted the work. */
	highlighters: number;
	/** Books only (absent on other kinds): where readers stop in the work's
	 *  most-read edition (library/dropoff.py `work_curves`); null for a book
	 *  with no chapters. */
	reach?: EngagementReach | null;
}

export interface EngagementReach {
	language: string;
	/** The edition's chapter orders, and the readers reaching each. */
	chapters: number[];
	reached: number[];
	steepest: AdminSteepestDrop | null;
}

/** The leaderboard split by kind so each tab holds its own top works. */
export interface EngagementTopContent {
	book: EngagementTopRow[];
	sermon: EngagementTopRow[];
	bio: EngagementTopRow[];
	/** Optional: an API from before articles joined the reading layer omits it. */
	article?: EngagementTopRow[];
}

export interface EngagementLang extends Language {
	readers: number;
}

/** Time-on-site rollup from reading sittings. `seconds` values are ACTIVE
 *  reading time (foreground, non-idle), so these are real reading totals, not
 *  tab-open time. All zero until the instrumentation has data. The totals,
 *  median and lengths cover the page's date range; the `_7d` / `_30d`
 *  figures are fixed windows. */
export interface EngagementTime {
	total_seconds: number;
	sessions: number;
	readers: number;
	avg_session_seconds: number;
	/** The middle sitting's length: what a typical sitting is, which the
	 *  average isn't when a few long reads sit on many short looks. */
	median_session_seconds: number;
	/** Sittings and their reading time per length bucket, shortest first. */
	lengths: SittingBucket[];
	seconds_7d: number;
	readers_7d: number;
	/** Any sitting at all, whatever the range: the card shows on this. */
	has_sittings: boolean;
}

/** One sitting-length bucket: [min, max) seconds, `max` null on the last. */
export interface SittingBucket {
	min_seconds: number;
	max_seconds: number | null;
	sittings: number;
	seconds: number;
}

/** Sittings this long or longer are the deep reads, the group worth watching
 *  on its own. A bucket boundary on the API side. */
export const DEEP_SITTING_SECONDS = 15 * 60;

/** "Under 1m", "1–5m", "30m+", from a bucket's bounds. */
export function sittingBucketLabel(b: Pick<SittingBucket, 'min_seconds' | 'max_seconds'>): string {
	const m = (s: number) => Math.round(s / 60);
	if (!b.min_seconds && b.max_seconds) return `Under ${m(b.max_seconds)}m`;
	return b.max_seconds ? `${m(b.min_seconds)}–${m(b.max_seconds)}m` : `${m(b.min_seconds)}m+`;
}

/** A most-hearted work, keyed on hearts and without a reader/finisher count
 *  (a Favorite is a save, independent of reading). */
export interface EngagementLoved {
	kind: EngagementKind;
	slug: string;
	title: string;
	author: string;
	hearts: number;
}

/** Hearts (Favorites) for one favoritable kind — books, authors, plans,
 *  topics, sermons, articles, quotes. `kind` is the raw FavoriteKind value. */
export interface EngagementHeartKind {
	kind: string;
	count: number;
}

/** One plan's engagement. `returned` = readers who used it past its first day
 *  (ticked ≥ 2 days); `completed` = readers who finished all `length` days. */
export interface EngagementPlanRow {
	slug: string;
	title: string;
	length: number | null;
	started: number;
	returned: number;
	completed: number;
}

/** The reading-plan funnel: overall started → returned → completed, plus a
 *  per-plan breakdown. */
export interface EngagementPlanFunnel {
	started: number;
	returned: number;
	completed: number;
	by_plan: EngagementPlanRow[];
}

/** One young-reader hub's reading, all time (`_young_readers`): its books'
 *  readers and finishers, its most-read books and its plans' funnel. */
export interface EngagementYoungHub {
	audience: 'young_readers' | 'teens';
	readers: number;
	finishers: number;
	books: { slug: string; title: string; readers: number; finishers: number }[];
	plans: EngagementPlanFunnel;
}

/** One chapter's highlight density — distinct readers who marked it up. */
export interface EngagementHeatChapter {
	chapter: number;
	readers: number;
}

/** Per-chapter highlight density for the most-marked book, or null when nothing
 *  has been highlighted yet. Every chapter is present (0 included) so the strip
 *  draws whole; `peak_chapter` is the most-marked one. */
export interface EngagementHeatmap {
	slug: string;
	title: string;
	author: string;
	chapters: EngagementHeatChapter[];
	peak_chapter: number | null;
	peak_readers: number;
}

/** A work whose weekly reach grew — `delta` distinct readers more this week
 *  than the week before. Momentum, not brand-new readers. */
export interface EngagementRisingRow {
	kind: EngagementKind;
	slug: string;
	title: string;
	author: string;
	this_week: number;
	prev_week: number;
	delta: number;
}

export interface AdminEngagement {
	overview: EngagementOverview;
	time: EngagementTime;
	top_content: EngagementTopContent;
	rising: EngagementRisingRow[];
	highlight_heatmap: EngagementHeatmap | null;
	plan_funnel: EngagementPlanFunnel;
	/** The /young-readers/ and /teens/ hubs. Absent from an older API. */
	young_readers?: EngagementYoungHub[];
	most_loved: EngagementLoved[];
	hearts_by_kind: EngagementHeartKind[];
	by_language: EngagementLang[];
	weekly_active: { week: string; readers: number }[];
	/** What the team did in the charted weeks, oldest first: the markers under
	 *  the weekly chart. Absent from an API that predates them. */
	events?: EngagementEvent[];
	/** The weekly lines behind the pulse tiles (library/engagement_trends.py),
	 *  on the same weeks as `weekly_active`. Absent from an older API. */
	trends?: EngagementTrends | null;
	/** Who stays: the last finished weeks' sign-ups, oldest first, and how
	 *  many read in each week after (library/engagement_trends.py). Absent
	 *  from an older API. */
	cohorts?: { min_size: number; rows: EngagementCohort[] };
	/** When people read, on their own clocks. Absent from an older API. */
	hours?: EngagementHours;
	/** The figures that follow the page's date range, each with the period
	 *  before it (`prev` null for all time). Absent from an older API. */
	period?: EngagementPeriod;
	/** When the server computed these figures: it reuses them for up to five
	 *  minutes per range (AdminEngagementView); Refresh recomputes. */
	computed_at?: string;
}

export interface EngagementPeriod {
	range: EngagementRange;
	days: number | null;
	active: PeriodFigure;
	hearts: PeriodFigure;
	signups: PeriodFigure;
	seconds: PeriodFigure;
}
export type PeriodFigure = { value: number; prev: number | null };

/** Minutes read per weekday × hour over the last `days`, in each reader's
 *  own time zone. `minutes[d][h]` is Monday-first; null where fewer than
 *  `min_readers` readers read in that hour. `without_zone` readers have no
 *  time zone yet and are left out. */
export interface EngagementHours {
	/** The window, or null for all time. */
	days: number | null;
	min_readers: number;
	readers: number;
	without_zone: number;
	minutes: (number | null)[][];
}

/** One join week. `active[k]` is how many of its `size` sign-ups read in
 *  week `k` after joining (0 is the join week), up to the last finished week.
 *  Null when the week is under the privacy floor: its size only. */
export interface EngagementCohort {
	week: string;
	size: number;
	active: number[] | null;
}

export interface EngagementTrends {
	hearts: number[];
	reading_seconds: number[];
	/** Running totals ending on the tile's number. */
	readers: number[];
	users: number[];
	/** Readers in each of six rolling 30-day windows, the last ending today. */
	active_30d: { end: string; readers: number }[];
}

/** One thing done to readers in a charted week: an email sent, a language taken
 *  live, or works added (one event per week, however many). `week` is the
 *  Monday the weekly chart keys that week by; `date` the day it happened;
 *  `recent` whether it falls in the same last 7 days as `active_7d`. */
export interface EngagementEvent {
	/** Unique and stable, for keyed lists. */
	id: string;
	week: string;
	date: string;
	kind: EngagementEventKind;
	title: string;
	detail: string;
	recent: boolean;
}

export type EngagementEventKind = 'email' | 'language' | 'works';

/** Each event kind's marker glyph and legend label. */
export const EVENT_KINDS: Record<EngagementEventKind, { glyph: string; label: string }> = {
	email: { glyph: '✉', label: 'email to readers' },
	language: { glyph: '◎', label: 'language went live' },
	works: { glyph: '+', label: 'works added' }
};


export const getAdminEngagement = (range?: EngagementRange, refresh = false) => {
	const q = new URLSearchParams();
	if (range) q.set('range', range);
	if (refresh) q.set('refresh', '1');
	const qs = q.toString();
	return apiFetch<AdminEngagement>(`/api/admin/engagement/${qs ? `?${qs}` : ''}`);
};

/** The Engagement page's date range, and how each reads in a sentence. */
export const ENGAGEMENT_RANGES = { '7d': '7 days', '30d': '30 days', '90d': '90 days', all: 'all time' } as const;
export type EngagementRange = keyof typeof ENGAGEMENT_RANGES;
export const DEFAULT_ENGAGEMENT_RANGE: EngagementRange = '30d';
export const isEngagementRange = (v: string | null): v is EngagementRange => !!v && Object.hasOwn(ENGAGEMENT_RANGES, v);

// --- Email campaign metrics --------------------------------------------------

export interface EmailMetricRow {
	sent: number;
	delivered: number;
	opens: number;
	clicks?: number;
	bounces: number;
	complaints: number;
	open_rate: number;
	click_rate: number;
	bounce_rate: number;
	complaint_rate: number;
}

export interface EmailStepRow extends EmailMetricRow {
	step: string;
}

export interface EmailBroadcastRow extends EmailMetricRow {
	id: number;
	name: string;
}

export interface AdminEmailMetrics {
	overview: EmailMetricRow & { failed: number };
	by_step: EmailStepRow[];
	by_broadcast: EmailBroadcastRow[];
	subscribers: {
		total: number;
		announcements: number;
		unsubscribed: number;
		suppressed: number;
	};
}

export const getAdminEmailMetrics = () =>
	apiFetch<AdminEmailMetrics>('/api/admin/email-metrics/');

// --- Broadcasts (compose / schedule / send) ---------------------------------

export type BroadcastStatus = 'draft' | 'scheduled' | 'sending' | 'paused' | 'sent' | 'canceled';

/** One pre-send check (backend `emails/preflight.py`). An `error` blocks send and schedule. */
export interface BroadcastCheck {
	code: string;
	level: 'error' | 'warning' | 'ok';
	message: string;
}

/** One block of campaign content (backend `emails/blocks.py`): structured
 *  data, never HTML. Library blocks name a work by slug and render as the
 *  edition in the email's language, or are left out where there is none. */
export type EmailBlock =
	| { type: 'heading'; text: string }
	| { type: 'text'; text: string }
	| { type: 'button'; label: string; path: string }
	| { type: 'divider' }
	| { type: 'quote'; text: string; attribution: string }
	| { type: 'book' | 'sermon' | 'plan' | 'article' | 'author' | 'topic'; slug: string; label: string }
	/** The reader's own book in progress, filled per recipient; `{chapter}` in
	 *  the label becomes the chapter they reached. Left out for a reader with
	 *  nothing in progress (heading included). */
	| { type: 'continue_reading'; heading: string; label: string }
	/** `url` is an https address or a site path; `path` optionally links it. */
	| { type: 'image'; url: string; alt: string; path: string; caption: string }
	| {
			type: 'hero';
			eyebrow: string;
			title: string;
			text: string;
			image: string;
			color: HeroColor;
			label: string;
			path: string;
	  }
	/** Up to three books side by side; `slugs` is comma-separated. */
	| { type: 'book_row'; slugs: string; label: string }
	| { type: 'spacer'; size: 'small' | 'medium' | 'large' }
	| { type: 'scripture'; text: string; reference: string };

/** A hero banner's background (backend `blocks.HERO_COLORS`). */
export type HeroColor = 'navy' | 'cypress' | 'indigo' | 'plum' | 'oxblood' | 'ochre' | '';
export const HERO_COLORS: Record<Exclude<HeroColor, ''>, string> = {
	navy: '#1f3a6e', // hex-ok: an email's fixed colours (backend blocks.HERO_COLORS)
	cypress: '#2c594d', // hex-ok: an email's fixed colours (backend blocks.HERO_COLORS)
	indigo: '#3b438f', // hex-ok: an email's fixed colours (backend blocks.HERO_COLORS)
	plum: '#613f64', // hex-ok: an email's fixed colours (backend blocks.HERO_COLORS)
	oxblood: '#833731', // hex-ok: an email's fixed colours (backend blocks.HERO_COLORS)
	ochre: '#795725' // hex-ok: an email's fixed colours (backend blocks.HERO_COLORS)
};

export type EmailBlockType = EmailBlock['type'];
export type LibraryBlockType = Extract<EmailBlock, { slug: string }>['type'];

/** One language's content for a broadcast or template. The server always
 *  sends it as blocks (an older broadcast's fixed fields are converted there). */
export interface BroadcastBlock {
	preheader: string;
	blocks: EmailBlock[];
}

export interface BroadcastAudience {
	locale?: string;
	/** Readers whose email goes out in this language (or any of these). */
	email_language?: string | string[];
	signup_variant?: string;
	activity?: 'active_7d' | 'active_30d' | 'lapsed_30d' | 'never_seen';
	has_plan?: boolean;
}

export interface AdminBroadcast {
	id: number;
	name: string;
	status: BroadcastStatus;
	subject: Record<string, string>;
	audience: BroadcastAudience;
	from_address: string;
	scheduled_at: string | null;
	created_at: string;
	updated_at: string;
	locales: string[];
	audience_count: number;
	/** The batched send so far: readers processed, by outcome. */
	progress: { sent: number; skipped: number; failed: number };
	/** Why it's in this state: a pause, a guardrail stop, a schedule that didn't start. */
	status_reason: string;
	send_started_at: string | null;
	/** Copy and audience are frozen: it has (or may have) mailed someone. */
	locked: boolean;
	/** The preference-center stream whose consent it obeys. */
	stream: string;
	/** Set when the system built it (`digest:2026-11`, `new_in_language:fr:…`). */
	auto_key: string;
	/** A reader whose email language it isn't written in is skipped, not sent another language. */
	strict_locale: boolean;
	// detail only:
	/** AI-drafted translations per language — admin-only review state. */
	translations?: Record<string, EmailTranslation>;
	content?: Record<string, BroadcastBlock>;
	languages?: LanguagesOverview;
	stats?: EmailMetricRow;
	/** A finished send's failed emails that "Retry failed" can send again. */
	retryable?: number;
	checks?: BroadcastCheck[];
}

export interface BroadcastPayload {
	strict_locale?: boolean;
	name?: string;
	subject?: Record<string, string>;
	content?: Record<string, BroadcastBlock>;
	audience?: BroadcastAudience;
	from_address?: string;
}

export const listBroadcasts = () =>
	apiFetch<{ broadcasts: AdminBroadcast[] }>('/api/admin/broadcasts/');

export const getBroadcast = (id: number) =>
	apiFetch<AdminBroadcast>(`/api/admin/broadcasts/${id}/`);

export const createBroadcast = (payload: BroadcastPayload) =>
	apiFetch<AdminBroadcast>('/api/admin/broadcasts/', {
		method: 'POST',
		body: JSON.stringify(payload)
	});

export const updateBroadcast = (id: number, payload: BroadcastPayload) =>
	apiFetch<AdminBroadcast>(`/api/admin/broadcasts/${id}/`, {
		method: 'PATCH',
		body: JSON.stringify(payload)
	});

export const deleteBroadcast = (id: number) =>
	apiFetch<null>(`/api/admin/broadcasts/${id}/`, { method: 'DELETE' });

/** One language's AI draft (backend `emails/translation_jobs.py`). A `draft`
 *  blocks sending until an admin approves it; `stale` means the source text
 *  changed after the draft was asked for. */
export interface EmailTranslation {
	state: 'requested' | 'draft' | 'approved';
	issue: number;
	url: string;
	source_locale: string;
	stale: boolean;
	approved_by?: string;
}

/** Where one language of a broadcast stands (backend `emails/languages.py`). */
export type LanguageStatus = 'source' | 'approved' | 'draft' | 'requested' | 'written' | 'incomplete' | 'missing';

export interface LanguageRow {
	code: string;
	name: string;
	native_name: string;
	status: LanguageStatus;
	/** The source changed after this translation was made. */
	stale: boolean;
	issue_url: string;
	approved_by: string;
	/** Readers in the audience whose email goes out in this language. */
	readers: number;
	/** Library items in the email with no edition in this language (left out). */
	gaps: { type: string; slug: string }[];
	/** Ready to go out (source, approved, or written by hand). */
	sendable: boolean;
	/** For an AI translation: the language it was made from. */
	source_locale: string;
}

export interface LanguagesOverview {
	/** The fields that carry words (backend `blocks.WORD_FIELDS`). */
	word_fields: string[];
	source: string | null;
	strict_locale: boolean;
	rows: LanguageRow[];
	missing: string[];
}

/** Ask for an AI draft (`request`), pull it in once it's back (`fetch`), or
 *  mark a reviewed draft approved (`approve`) — or ask for every missing
 *  language / check every request at once (`request_all` / `fetch_all`). */
export const broadcastTranslation = (
	id: number,
	action: 'request' | 'fetch' | 'approve' | 'request_all' | 'fetch_all',
	language = '',
	source?: string
) =>
	apiFetch<AdminBroadcast & { outcome?: Record<string, string> }>(`/api/admin/broadcasts/${id}/translations/`, {
		method: 'POST',
		body: JSON.stringify({ action, language, source })
	});

export type BroadcastActionName =
	| 'send'
	| 'schedule'
	| 'cancel'
	| 'test'
	| 'pause'
	| 'resume'
	| 'retry_failed';

export const broadcastAction = (
	id: number,
	action: BroadcastActionName,
	extra: { scheduled_at?: string; override_guardrail?: boolean } = {}
) =>
	apiFetch<AdminBroadcast & { ok?: boolean; sent_to?: string }>(
		`/api/admin/broadcasts/${id}/action/`,
		{ method: 'POST', body: JSON.stringify({ action, ...extra }) }
	);

// --- One reader's email (history + direct email) ------------------------------

export interface ReaderEmailRow {
	id: number;
	kind: 'lifecycle' | 'broadcast' | 'direct';
	label: string;
	subject: string;
	status: 'queued' | 'sent' | 'failed' | 'skipped';
	error: string;
	/** Provider events seen for it: delivered, opened, clicked, bounced, … */
	events: string[];
	sent_by: string;
	body_text: string;
	created_at: string;
	sent_at: string | null;
}

export interface ReaderEmails {
	/** Why this reader can't be written to (suppressed / unsubscribed), else null. */
	blocked_reason: string | null;
	/** The language this reader gets email in — the default "written in". */
	email_lang: { code: string; name: string };
	messages: ReaderEmailRow[];
}

export interface DirectEmailPayload {
	subject: string;
	/** The language the admin wrote in (sets the email's lang/dir). */
	lang?: string;
	heading?: string;
	greeting?: string;
	paragraphs: string[];
	cta_label?: string;
	cta_path?: string;
	signoff?: string;
	signature?: string;
}

export const getReaderEmails = (uid: string) =>
	apiFetch<ReaderEmails>(`/api/admin/users/${uid}/emails/`);

export const sendDirectEmail = (uid: string, payload: DirectEmailPayload) =>
	apiFetch<ReaderEmails & { ok: true }>(`/api/admin/users/${uid}/emails/`, {
		method: 'POST',
		body: JSON.stringify(payload)
	});

// --- Campaign design: preview, library picker, templates -----------------------

/** Whose details fill the merge tags in a preview: the admin's own, a made-up
 *  reader with everything, or a new reader with nothing yet (fallbacks show
 *  and sentences with nothing to say drop out). */
export type PreviewReader = 'me' | 'sample' | 'new';

export const previewEmail = (
	locale: string,
	subject: string,
	content: BroadcastBlock,
	signal?: AbortSignal,
	reader: PreviewReader = 'me'
) =>
	apiFetch<{ subject: string; html: string }>('/api/admin/emails/preview/', {
		method: 'POST',
		body: JSON.stringify({ locale, subject, content, as: reader }),
		signal
	});

/** A merge tag the designer offers (backend `emails/merge_tags.py`). */
export interface MergeTag {
	key: string;
	label: string;
	sample: string;
	description: string;
}

export const getMergeTags = () =>
	apiFetch<{ tags: MergeTag[]; friend: Record<string, string> }>('/api/admin/emails/merge-tags/');

export interface EmailLibraryItem {
	slug: string;
	title: string;
	author: string;
	/** Every language this work is published in. */
	languages: string[];
}

/** Search by title, or (with `slugs`) look up exactly those works. */
export const searchEmailLibrary = (
	type: LibraryBlockType,
	q: string,
	init?: { slugs?: string[]; signal?: AbortSignal }
) =>
	apiFetch<{ results: EmailLibraryItem[] }>(
		`/api/admin/emails/library/?${new URLSearchParams({ type, q, slugs: (init?.slugs ?? []).join(',') })}`,
		{ signal: init?.signal }
	);

/** Most blocks one language's email keeps (backend `blocks.MAX_BLOCKS`). */
export const MAX_EMAIL_BLOCKS = 60;

export type LibrarySearchKind = 'author' | 'book' | 'sermon' | 'plan' | 'article' | 'topic' | 'quote';

/** One "Insert from the library" result, with the block that inserts it. */
export interface LibrarySearchResult {
	kind: LibrarySearchKind;
	key: string;
	title: string;
	subtitle: string;
	/** A cover or photo: a site path or https URL, or ''. */
	image: string;
	/** The languages it reaches — an email in another one leaves it out. */
	languages: string[];
	block: EmailBlock;
}

export const searchLibraryForEmail = (q: string, signal?: AbortSignal) =>
	apiFetch<{ results: LibrarySearchResult[]; counts: Record<LibrarySearchKind, number> }>(
		`/api/admin/emails/library/search/?${new URLSearchParams({ q })}`,
		{ signal }
	);

/** Upload a picture for an email; returns its public URL. */
export async function uploadEmailImage(file: File): Promise<string> {
	const body = new FormData();
	body.append('file', file);
	const res = await apiFetchRaw('/api/admin/emails/images/', { method: 'POST', body });
	return ((await res.json()) as { url: string }).url;
}

export type TemplateCategory = 'newsletter' | 'announcement' | 'automation' | 'seasonal' | 'other';

/** A design to start a broadcast from: a starter shipped with the site
 *  (`key`), or one the team saved (`id`). Copied, never linked. */
export interface EmailTemplateBase {
	name: string;
	category: TemplateCategory;
	description: string;
	subject: Record<string, string>;
	content: Record<string, BroadcastBlock>;
	locales: string[];
}

export interface EmailTemplate extends EmailTemplateBase {
	id: number;
	created_by: string;
}

export interface StarterTemplate extends EmailTemplateBase {
	key: string;
}

export interface EmailTemplates {
	templates: EmailTemplate[];
	starters: StarterTemplate[];
	categories: { key: TemplateCategory; label: string }[];
}

export const listEmailTemplates = () => apiFetch<EmailTemplates>('/api/admin/emails/templates/');

/** Save a broadcast's design (as last saved) as a template. */
export const saveEmailTemplate = (payload: {
	name: string;
	from_broadcast: number;
	category?: TemplateCategory;
	description?: string;
}) =>
	apiFetch<EmailTemplate>('/api/admin/emails/templates/', {
		method: 'POST',
		body: JSON.stringify(payload)
	});

export const updateEmailTemplate = (
	id: number,
	payload: Partial<Pick<EmailTemplate, 'name' | 'category' | 'description'>>
) =>
	apiFetch<EmailTemplate>(`/api/admin/emails/templates/${id}/`, {
		method: 'PATCH',
		body: JSON.stringify(payload)
	});

export const deleteEmailTemplate = (id: number) =>
	apiFetch<null>(`/api/admin/emails/templates/${id}/`, { method: 'DELETE' });

// --- Automatic campaigns (backend `emails/auto_emails.py`) -----------------

export type AutoEmailKey = 'digest' | 'new_in_language';
export type DigestSection = 'letter' | 'continue' | 'new' | 'quote' | 'plan';

export interface AutoEmailConfig {
	key: AutoEmailKey;
	label: string;
	/** Switched off in code (backend `emails/retired.py`): it builds nothing and can't be turned on. */
	retired: boolean;
	enabled: boolean;
	enabled_at: string | null;
	require_approval: boolean;
	updated_by: string;
	/** Digest only: which sections it includes. */
	sections?: Record<DigestSection, boolean>;
}

export interface AutoEmails {
	configs: AutoEmailConfig[];
	digest_next_send: string;
	digest_builds_at: string;
	recent: AdminBroadcast[];
}

// --- Automated emails' words (backend `emails/lifecycle_copy.py`) ----------

export type LifecycleStatus = 'original' | 'edited' | 'published' | 'requested' | 'draft';

export interface LifecycleStep {
	key: string;
	label: string;
	/** When it goes out, in words. */
	when: string;
	stream: string;
	/** Switched off (backend `emails/retired.py`): editable, but nothing sends it. */
	retired: boolean;
	/** The step's own per-reader words, e.g. {next: 'the next volume'}. */
	placeholders: Record<string, string>;
	/** Where its per-reader button goes ('' when its button is fixed). */
	link: string;
}

export interface LifecycleStepRow extends LifecycleStep {
	subject: string;
	languages: number;
	counts: Partial<Record<LifecycleStatus, number>>;
	/** Languages left behind by an English change. */
	stale: number;
}

export interface LifecycleLanguageStatus {
	status: LifecycleStatus;
	stale: boolean;
	published_at: string | null;
	published_by: string;
}

export interface LifecycleDetail extends LifecycleStep {
	subject: Record<string, string>;
	content: Record<string, BroadcastBlock>;
	statuses: Record<string, LifecycleLanguageStatus>;
	names: Record<string, string>;
	translations: Record<string, EmailTranslation>;
	updated_by: string;
	versions: { id: number; published_at: string; published_by: string; languages: string[] }[];
	outcome?: Record<string, string>;
}

export type LifecycleAction = 'publish' | 'reset' | 'restore' | 'request' | 'fetch' | 'approve' | 'request_stale';

export const listLifecycleEmails = () =>
	apiFetch<{ steps: LifecycleStepRow[] }>('/api/admin/emails/lifecycle/');

export const getLifecycleEmail = (step: string) =>
	apiFetch<LifecycleDetail>(`/api/admin/emails/lifecycle/${step}/`);

export const saveLifecycleEmail = (
	step: string,
	payload: { subject: Record<string, string>; content: Record<string, BroadcastBlock> }
) =>
	apiFetch<LifecycleDetail>(`/api/admin/emails/lifecycle/${step}/`, {
		method: 'PATCH',
		body: JSON.stringify(payload)
	});

export const lifecycleEmailAction = (
	step: string,
	action: LifecycleAction,
	extra: { language?: string; languages?: string[]; version?: number } = {}
) =>
	apiFetch<LifecycleDetail>(`/api/admin/emails/lifecycle/${step}/action/`, {
		method: 'POST',
		body: JSON.stringify({ action, ...extra })
	});

// --- Automations (backend `emails/automations.py`) --------------------------

export interface AutomationParam {
	key: string;
	label: string;
	/** 'book' | 'author' | 'plan' (a library slug) or 'number'. */
	kind: 'book' | 'author' | 'plan' | 'number';
	required: boolean;
	default: number | null;
}

export interface AutomationKind {
	key: string;
	label: string;
	params: AutomationParam[];
}

export interface AutomationVocabulary {
	triggers: AutomationKind[];
	checks: AutomationKind[];
	streams: { key: string; label: string }[];
}

/** A condition: one of the vocabulary's checks (or its opposite), with params. */
export type AutomationCondition = { check: string; negate: boolean } & Record<string, string | number | boolean>;

export type AutomationStep =
	| { id: string; type: 'wait'; days: number; hours: number }
	| ({ id: string; type: 'condition' } & AutomationCondition)
	| { id: string; type: 'email'; email: number | null };

export interface AutomationEmailRow {
	id: number;
	subject: Record<string, string>;
	content: Record<string, BroadcastBlock>;
	locales: string[];
	/** Languages it can go out in (written, not an AI draft waiting). */
	ready: string[];
	translations: Record<string, EmailTranslation>;
}

export interface AutomationRow {
	id: number;
	name: string;
	trigger: { type?: string } & Record<string, string | number>;
	stream: string;
	enabled: boolean;
	enabled_at: string | null;
	steps: number;
	emails: number;
	runs: Partial<Record<'active' | 'done' | 'exited', number>>;
	stats: EmailMetricRow;
}

export interface AutomationDetail extends Omit<AutomationRow, 'steps'> {
	steps: AutomationStep[];
	exit: AutomationCondition[];
	email_list: AutomationEmailRow[];
	/** What stops it being switched on. */
	problems: string[];
	updated_by: string;
	sent?: number;
}

export const listAutomations = () =>
	apiFetch<{ automations: AutomationRow[]; vocabulary: AutomationVocabulary }>('/api/admin/automations/');

export const createAutomation = (name: string) =>
	apiFetch<AutomationDetail>('/api/admin/automations/', { method: 'POST', body: JSON.stringify({ name }) });

export const getAutomation = (id: number) => apiFetch<AutomationDetail>(`/api/admin/automations/${id}/`);

export const getAutomationVocabulary = () => apiFetch<AutomationVocabulary>('/api/admin/automations/vocabulary/');

export const saveAutomation = (
	id: number,
	payload: Partial<Pick<AutomationDetail, 'name' | 'trigger' | 'steps' | 'exit' | 'stream'>> & {
		/** Confirm that changing the steps ends the runs of readers part-way through. */
		end_runs?: boolean;
	}
) =>
	apiFetch<AutomationDetail>(`/api/admin/automations/${id}/`, { method: 'PATCH', body: JSON.stringify(payload) });

export const deleteAutomation = (id: number) =>
	apiFetch<null>(`/api/admin/automations/${id}/`, { method: 'DELETE' });

export const automationAction = (id: number, action: 'enable' | 'disable' | 'test') =>
	apiFetch<AutomationDetail & { sent_to?: string }>(`/api/admin/automations/${id}/action/`, {
		method: 'POST',
		body: JSON.stringify({ action })
	});

export const addAutomationEmail = (id: number, template?: string | number) =>
	apiFetch<AutomationEmailRow>(`/api/admin/automations/${id}/emails/`, {
		method: 'POST',
		body: JSON.stringify({ template })
	});

export const saveAutomationEmail = (
	id: number,
	payload: { subject: Record<string, string>; content: Record<string, BroadcastBlock> }
) =>
	apiFetch<AutomationEmailRow>(`/api/admin/automation-emails/${id}/`, {
		method: 'PATCH',
		body: JSON.stringify(payload)
	});

export const automationEmailTranslation = (
	id: number,
	action: 'request' | 'fetch' | 'approve',
	language: string,
	source = 'en'
) =>
	apiFetch<AutomationEmailRow>(`/api/admin/automation-emails/${id}/translations/`, {
		method: 'POST',
		body: JSON.stringify({ action, language, source })
	});

export const getAutoEmails = () => apiFetch<AutoEmails>('/api/admin/emails/auto/');

export const updateAutoEmail = (
	payload: { key: AutoEmailKey } & Partial<Pick<AutoEmailConfig, 'enabled' | 'require_approval' | 'sections'>>
) =>
	apiFetch<AutoEmails>('/api/admin/emails/auto/', {
		method: 'PATCH',
		body: JSON.stringify(payload)
	});

export const buildDigestNow = () =>
	apiFetch<AutoEmails & { built: number }>('/api/admin/emails/auto/build/', {
		method: 'POST',
		body: JSON.stringify({ key: 'digest' })
	});

export const previewAudience = (audience: BroadcastAudience) =>
	apiFetch<{ count: number }>('/api/admin/broadcasts/audience-preview/', {
		method: 'POST',
		body: JSON.stringify({ audience })
	});

/** An admin timestamp: "Oct 2, 2026, 9:42 AM", or "—" for none. */
export function formatDateTime(iso: string | null): string {
	return iso
		? new Date(iso).toLocaleString('en', {
				year: 'numeric',
				month: 'short',
				day: 'numeric',
				hour: 'numeric',
				minute: '2-digit'
			})
		: '—';
}

/** Human duration from seconds: "1h 12m", "8m", "45s", "—" for nothing. Shared
 *  by the admin engagement and per-user pages so time reads the same everywhere. */
export function formatDuration(seconds: number, { precise = false } = {}): string {
	if (!seconds || seconds < 1) return '—';
	const h = Math.floor(seconds / 3600);
	const m = Math.floor((seconds % 3600) / 60);
	if (h) return m ? `${h}h ${m}m` : `${h}h`;
	// `precise` keeps the seconds under 10 minutes, where they matter: a sitting
	// is "1m 40s", not "1m".
	const s = Math.round(seconds % 60);
	if (m) return precise && m < 10 && s ? `${m}m ${s}s` : `${m}m`;
	return `${Math.round(seconds)}s`;
}

// Account analytics: sign-up growth, locale/theme split, activation.

/** One sign-in provider and how many accounts use it. Counts overlap: an
 *  account with both email and Google is in both rows. `method` "unknown"
 *  collects accounts with no provider recorded yet. */
export interface AdminSignInMethod {
	method: string;
	label: string;
	count: number;
}

/** One logged-out sign-up-band arm and how many accounts it drove — the home
 *  page's A/B test. Each account counts once. `targeted` marks the
 *  progress-targeted variant, shown only to readers with local reading, so its
 *  count is NOT comparable head-to-head with the random arms. `variant`
 *  "unknown" collects accounts with none recorded (created before the test, or a
 *  sign-up that carried no variant, e.g. Google). */
export interface AdminSignupVariant {
	variant: string;
	label: string;
	count: number;
	/** Of `count`, the accounts created in the last 30 days. */
	count_30d: number;
	targeted: boolean;
}

/**
 * One sign-up prompt over the last 7 and 30 days (AdminUsersView._prompt_funnel):
 * readers who saw it and started signing up from it (anonymous daily
 * counters), and the accounts credited to it.
 */
export interface AdminPromptFunnel {
	variant: string;
	label: string;
	targeted: boolean;
	/** "Seen" is counted on arrival at the sign-up form (Bookshelf/Notebook pitch pages). */
	seen_on_form: boolean;
	/** No views to count (One Tap: Google never says when it shows). */
	views_unknown: boolean;
	seen_7d: number;
	started_7d: number;
	accounts_7d: number;
	seen_30d: number;
	started_30d: number;
	accounts_30d: number;
}

/** A single recent sign-up. Admin-only — this is the one place account
 *  analytics names individuals (see the backend AdminUsersView docstring).
 *  `providers` carry their display label from the server, so the client never
 *  keeps its own copy of the provider→label map. */
export interface AdminRecentSignup {
	/** The Supabase UUID — the stable handle the per-user detail page is keyed by. */
	uid: string;
	display_name: string;
	email: string;
	providers: { code: string; label: string }[];
	locale: string;
	joined_at: string;
	last_seen_at: string | null;
}

/** Accounts in one country, derived (approximately) from the browser timezone.
 *  `code` is an ISO alpha-2, or the string "unknown" for the bucket of unmapped
 *  or unreported timezones (same sentinel convention as AdminSignInMethod). */
export interface AdminCountry {
	code: string;
	name: string;
	count: number;
}

/** Accounts reporting one raw IANA timezone. `timezone` "Other" is the folded
 *  tail below the top slots. */
export interface AdminTimezone {
	timezone: string;
	count: number;
}

export interface AdminUsers {
	total: number;
	with_activity: number;
	dormant: number;
	/** Signed in within the last 7 / 30 days (last_seen_at). */
	active_7d?: number;
	active_30d?: number;
	/** Whether the team's own accounts are counted (`?team=1`), and, when they
	 *  aren't, how many were left out. */
	include_team?: boolean;
	team_accounts?: number;
	/** Sign-up to habit, each step a subset of the one before; the first two
	 *  are `total` and `with_activity`. See analytics._activation_counts. */
	activation: { step: 'signed_up' | 'started' | 'returned' | 'finished'; count: number }[];
	signups_7d: number;
	signups_30d: number;
	/** The immediately preceding window, for a trend delta on the cards. */
	signups_prev_7d: number;
	signups_prev_30d: number;
	weekly_signups: { week: string; count: number }[];
	by_method: AdminSignInMethod[];
	by_signup_variant: AdminSignupVariant[];
	/** Optional: an API from before the funnel shipped doesn't send it. */
	prompt_funnel?: AdminPromptFunnel[];
	recent: AdminRecentSignup[];
	by_locale: (Language & { count: number })[];
	by_country: AdminCountry[];
	by_timezone: AdminTimezone[];
	by_theme: { theme: string; label: string; count: number }[];
}

export const getAdminUsers = (params: { team?: boolean } = {}) =>
	apiFetch<AdminUsers>(`/api/admin/users/${params.team ? '?team=1' : ''}`);

// The searchable user directory — every account, paginated, each row linking to
// its per-user detail page. The companion to AdminUsers (which only names the 25
// most recent). Admin-only.

/** One row in the directory. `works` = distinct works opened; `reading_seconds`
 *  = active reading time (see EngagementTime). */
export interface AdminUserRow {
	uid: string;
	display_name: string;
	email: string;
	providers: { code: string; label: string }[];
	locale: string;
	locale_name: string;
	joined_at: string;
	last_seen_at: string | null;
	works: number;
	reading_seconds: number;
	/** The reader's furthest step: no reading yet, read once, or read on 2+ days. */
	status?: 'dormant' | 'activated' | 'returning';
	/** The sign-up prompt the account came through ('' when unknown). */
	signup_source?: string;
	signup_source_label?: string;
	/** Browser IANA timezone ('' if never reported) — no IP is stored. */
	timezone: string;
	/** Country derived from the timezone, null when unmapped/blank. */
	country: { code: string; name: string } | null;
	/** The zone's own city ("Africa/Kampala" → "Kampala"), not the reader's town. */
	zone_city: string;
}

/** The directory's filters (AdminUserDirectoryView / user_segments). Each
 *  status mirrors a tile or funnel step on the Users page. */
export type AdminUserStatus =
	| 'dormant'
	| 'activated'
	| 'returning'
	| 'finished'
	| 'active_7d'
	| 'new_7d'
	| 'new_30d';
export interface AdminUserFilters {
	status?: AdminUserStatus;
	lang?: string;
	method?: string;
	source?: string;
	country?: string;
	/** Count the team's own accounts too. */
	team?: boolean;
}

export type AdminUserSort = 'recent' | 'seen' | 'active' | 'name';

export interface AdminUserDirectory {
	results: AdminUserRow[];
	total: number;
	page: number;
	pages: number;
	page_size: number;
	sort: AdminUserSort;
	q: string;
	/** The filters the server applied (unknown values are dropped). */
	filters?: Partial<Record<keyof AdminUserFilters, string>>;
}

type DirectoryParams = { q?: string; page?: number; sort?: AdminUserSort } & AdminUserFilters;

/** The directory's query string: search, page, sort and every filter set. */
const directoryQuery = (params: DirectoryParams, qs = new URLSearchParams()) => {
	if (params.q) qs.set('q', params.q);
	if (params.page && params.page > 1) qs.set('page', String(params.page));
	if (params.sort && params.sort !== 'recent') qs.set('sort', params.sort);
	for (const k of ['status', 'lang', 'method', 'source', 'country'] as const) {
		if (params[k]) qs.set(k, params[k]);
	}
	if (params.team) qs.set('team', '1');
	return qs;
};

export const getAdminUserDirectory = (params: DirectoryParams = {}) => {
	const s = directoryQuery(params).toString();
	return apiFetch<AdminUserDirectory>(`/api/admin/users/directory/${s ? `?${s}` : ''}`);
};

/** The CSV-export URL for the directory at the given search, sort and filters
 *  (all matching rows). Fetch it with `apiFetchRaw` for the blob — the endpoint
 *  + param rules live here, not inline in the page. */
export const adminUserDirectoryCsvUrl = (params: Omit<DirectoryParams, 'page'> = {}) =>
	`/api/admin/users/directory/?${directoryQuery(params, new URLSearchParams({ fmt: 'csv' }))}`;

// Per-user detail: one reader's profile and activity, keyed by Supabase UUID.
// Admin-only; the companion to the aggregate AdminUsersView. Everything is
// derived on request from the reading tables — see the backend AdminUserDetailView.
//
// The kinds reuse the canonical `WorkKind` / `FavoriteKind` unions (their
// source of truth is the sync schema) rather than re-declaring them, so a new
// kind added there can't silently drift out of step here.

/** A work the reader has open or has finished. `finished_at` is the latest
 *  finish (a finished reread's), null if never finished — a book being reread
 *  is in progress yet carries its earlier finish. */
export interface UserProgress {
	kind: WorkKind;
	slug: string;
	language: string;
	title: string;
	author: string;
	chapter_order: number;
	paragraph_index: number;
	updated_at: string | null;
	finished_at: string | null;
}

export interface UserFavorite {
	kind: FavoriteKind;
	slug: string;
	/** Resolved display label, or the slug itself when it can't be resolved (quotes). */
	label: string;
	created_at: string | null;
}

export interface UserPlan {
	slug: string;
	title: string;
	started_at: string | null;
	updated_at: string | null;
	done: number;
	/** Days in the plan, or null if the plan row is gone. */
	total_days: number | null;
	pct: number | null;
}

export interface UserHighlight {
	kind: WorkKind;
	slug: string;
	language: string;
	title: string;
	chapter_order: number;
	count: number;
	marks: { text: string; note: string }[];
	updated_at: string | null;
}

export interface UserBookmark {
	kind: WorkKind;
	slug: string;
	title: string;
	chapter_order: number;
	paragraph_index: number;
	snippet: string;
	label: string;
	created_at: string | null;
}

/** One event in the merged, reverse-chron activity timeline. `type` selects the
 *  copy the UI renders; the other fields identify what it points at. */
export interface UserTimelineEvent {
	type: 'read' | 'finished' | 'favorite' | 'bookmark' | 'highlight' | 'plan_started';
	at: string;
	kind: string;
	slug: string;
	language?: string;
	title: string;
	chapter_order?: number;
	snippet?: string;
	count?: number;
}

/** One reading sitting on the per-user page. `seconds` is active reading time. */
export interface UserSession {
	started_at: string | null;
	last_seen_at: string | null;
	seconds: number;
	kind: string;
	slug: string;
	title: string;
}

export interface AdminUserDetail {
	profile: {
		uid: string;
		display_name: string;
		email: string;
		providers: { code: string; label: string }[];
		locale: string;
		locale_name: string;
		theme: string;
		theme_label: string;
		font_scale: number;
		joined_at: string | null;
		last_seen_at: string | null;
		timezone: string;
		/** Approximate, from the browser timezone; null when unmappable. */
		country: { code: string; name: string } | null;
	};
	stats: {
		works_started: number;
		works_finished: number;
		books: number;
		sermons: number;
		bios: number;
		/** Optional: an API from before articles joined the reading layer omits it. */
		articles?: number;
		favorites: number;
		highlights: number;
		bookmarks: number;
		plans: number;
		days_read: number;
		streak_current: number;
		streak_longest: number;
		/** Active reading time (see EngagementTime). Zero until instrumented. */
		reading_seconds: number;
		sessions: number;
		avg_session_seconds: number;
	};
	reading: {
		in_progress: UserProgress[];
		finished: UserProgress[];
		last_read: UserProgress | null;
	};
	favorites: UserFavorite[];
	plans: UserPlan[];
	/** Reading sittings, newest first. `title` is blank when the sitting had no
	 *  work context (an older client). */
	sessions: UserSession[];
	highlights: UserHighlight[];
	bookmarks: UserBookmark[];
	/** `today` is the reader's own local date, so the heatmap aligns to the same
	 *  day the streak was judged against (not the admin viewer's timezone). */
	activity: { days: string[]; first: string | null; last: string | null; today: string };
	timeline: UserTimelineEvent[];
}

export const getAdminUser = (uid: string) =>
	apiFetch<AdminUserDetail>(`/api/admin/users/${encodeURIComponent(uid)}/`);

/** Delete a reader outright: their Supabase sign-in (freeing the email for a
 *  new sign-up), all their Ochorus data and any admin grants on the address.
 *  Super-admin only; irreversible.
 *  `auth_deleted` is false only where Supabase isn't configured (local dev). */
export const deleteAdminUser = (uid: string) =>
	apiFetch<{ email: string; auth_deleted: boolean; grants_revoked: number }>(
		`/api/admin/users/${encodeURIComponent(uid)}/account/`,
		{ method: 'DELETE' }
	);

// Per-book detail: a canonical work across all its languages.

/** Readable names for the content checks' chapter flags (library/qa.py). */
const CHAPTER_FLAG_LABEL: Record<string, string> = {
	'generic-title': 'generic title',
	'no-dropcap': 'no drop cap',
	'mid-split': 'mid-sentence',
	'loose-text': 'text outside ¶'
};
export const chapterFlagLabel = (flag: string) => CHAPTER_FLAG_LABEL[flag] ?? flag;

/** A drop-off rate (0–1) as a whole percentage: "40%". */
export const formatRate = (rate: number) => `${Math.round(rate * 100)}%`;

/** A chapter row's anchor on its admin book page, and the link to it: what
 *  "Open chapter" lands on (the row with the fix buttons). */
export const adminChapterId = (language: string, order: number) => `ch-${language}-${order}`;
export const adminBookHref = (slug: string) => `/content/books/${encodeURIComponent(slug)}`;
/** An edition's section on its admin book page, and the link to it. */
export const adminEditionId = (language: string) => `ed-${language}`;
export const adminEditionHref = (slug: string, language: string) =>
	`${adminBookHref(slug)}#${adminEditionId(language)}`;
export const adminChapterHref = (slug: string, language: string, order: number) =>
	`${adminBookHref(slug)}#${adminChapterId(language, order)}`;

export interface AdminBookChapter {
	order: number;
	title: string;
	word_count: number;
	flags: string[];
}

export interface AdminBookLang extends Language {
	title: string;
	subtitle: string;
	description: string;
	hook: string;
	source_type: SourceType;
	is_published: boolean;
	sort_order: number;
	cover_url: string;
	cover_color: string;
	source_url: string;
	pdf_url: string;
	word_count: number;
	chapters: AdminBookChapter[];
	/** Where readers stop (library/dropoff.py): per chapter, readers whose
	 *  furthest chapter is this one or later, and of those at exactly this one
	 *  who stopped (no progress for `stall_days`) or are still reading. */
	reach: AdminReachPoint[];
	/** The chapter losing the largest share of its readers, or null. */
	steepest: AdminSteepestDrop | null;
}

/** One book's steepest drop on the content audit's "Readers stop here" list. */
export interface AdminDropOff extends AdminSteepestDrop {
	slug: string;
	language: string;
	book_title: string;
	chapter_title: string;
	word_count: number;
	/** The chapter's content flags (library/qa.py); flagged drops sort first. */
	flags: string[];
}

/** Each book's steepest drop where at least `min_readers` reached the chapter;
 *  every language with book readers when `language` is ''. */
export const getAdminDropOff = (language: string) =>
	apiFetch<{ language: string; min_readers: number; stall_days: number; drops: AdminDropOff[] }>(
		`/api/admin/drop-off/${language ? `?language=${encodeURIComponent(language)}` : ''}`
	);

export interface AdminReachPoint {
	chapter: number;
	reached: number;
	stopped: number;
	still: number;
}

export interface AdminSteepestDrop {
	chapter: number;
	reached: number;
	stopped: number;
	/** stopped / reached, 0–1. */
	rate: number;
}

export interface AdminBookDetail {
	slug: string;
	title: string;
	author: { name: string; slug: string; id: number };
	languages: AdminBookLang[];
	/** Target languages with no edition, and where each one's job stands. */
	untranslated?: AdminUntranslated;
	/** No progress for this many days and a reader counts as stopped. */
	stall_days: number;
}

/**
 * A work's missing languages (backend `detail._untranslated`). `blocked` is the
 * copyright rule: no job may be filed. `none` = never filed and not queued.
 */
export interface AdminUntranslated {
	blocked: boolean;
	languages: {
		code: string;
		name: string;
		native_name: string;
		job_status: JobStatus | 'none';
		issue_url: string | null;
		pr_url: string | null;
	}[];
}

export const getAdminBook = (slug: string) =>
	apiFetch<AdminBookDetail>(`/api/admin/books/${encodeURIComponent(slug)}/`);

// Content-edit queue: a fix files a GitHub issue a worker turns into a fixture
// PR (a title, a chapter body and an author bio are all fixture-owned prose, not
// live DB writes). Four kinds share the one endpoint — a chapter title/body
// carries an `order`; an author bio does not; an audit fix carries a `check`.
export type ContentEditKind = 'title' | 'body' | 'bio' | 'audit_fix' | 'field';
export interface ContentEditJob {
	kind: ContentEditKind;
	entity: 'book' | 'author' | 'sermon';
	slug: string;
	language: string;
	order: number | null;
	/** The audit check an `audit_fix` job repairs; null for every other kind. */
	check: string | null;
	/** The field a `field` job changes; null for every other kind. */
	field: string | null;
	url: string;
	number: number | null;
	state: 'queued' | 'in_progress';
	created_at: string;
}

type FiledJob = { job: ContentEditJob | null; created: boolean };

/** The open content-edit queue (`configured: false` when GitHub isn't set up). */
export const getContentEditJobs = () =>
	apiFetch<{ configured: boolean; jobs: ContentEditJob[] }>('/api/admin/content-edit-jobs/');
const fileContentEdit = (body: Record<string, unknown>) =>
	apiFetch<FiledJob>('/api/admin/content-edit-jobs/', {
		method: 'POST',
		body: JSON.stringify(body)
	});

/** File a "retitle this chapter" job; `created` is false if one was already open. */
export const fileRetitleJob = (slug: string, language: string, order: number, title: string) =>
	fileContentEdit({ kind: 'title', slug, language, order, title });

/** File a "revise this chapter's text" job — `note` describes what's wrong. */
export const fileBodyFixJob = (slug: string, language: string, order: number, note: string) =>
	fileContentEdit({ kind: 'body', slug, language, order, note });

/** File a "write / expand this author's bio" job; `note` (optional) says what to
 *  emphasise. Defaults to the English source bio. */
export const fileBioJob = (slug: string, note: string, language = 'en') =>
	fileContentEdit({ kind: 'bio', slug, language, note });

/** File an "audit fix" job: one edition's open findings for one audit check. The
 *  server builds the chapter list from its uncapped scan (minus accepted
 *  findings) — the client only names the target. `created` is false if a job
 *  for the same book, language and check was already open. */
export const fileAuditFixJob = (slug: string, language: string, check: string) =>
	fileContentEdit({ kind: 'audit_fix', slug, language, check });

/** The plain-text work fields a "Suggest edit" may change — the backend's
 *  `content_jobs.FIELD_EDITS`, which a test holds to the fields the seeds
 *  re-sync (so the fix is one fixture edit). `multiline` picks the editor;
 *  only a title may not be emptied. */
export const EDITABLE_FIELDS = {
	book: [
		{ field: 'title', label: 'Edit title', multiline: false },
		{ field: 'subtitle', label: 'Edit subtitle', multiline: false },
		{ field: 'description', label: 'Edit description', multiline: true },
		{ field: 'hook', label: 'Edit hook', multiline: false }
	],
	sermon: [
		{ field: 'title', label: 'Edit title', multiline: false },
		{ field: 'scripture_ref', label: 'Edit Scripture', multiline: false },
		{ field: 'summary', label: 'Edit summary', multiline: true }
	]
} as const;
type FieldsOf<E extends keyof typeof EDITABLE_FIELDS> = (typeof EDITABLE_FIELDS)[E][number]['field'];
export type EditableField =
	| { entity: 'book'; field: FieldsOf<'book'> }
	| { entity: 'sermon'; field: FieldsOf<'sermon'> };

/** File a "change this field" job for one book or sermon edition, proposing
 *  `value`. `null` when the proposal is what it already says (nothing to file). */
export const fileFieldEditJob = (
	target: EditableField & { slug: string; language: string },
	current: string,
	value: string
) =>
	value.trim() === current.trim()
		? Promise.resolve(null)
		: fileContentEdit({ kind: 'field', ...target, value });

/**
 * Publish or unpublish one language edition of a book. `is_published` is the
 * reader-visibility switch (the public API filters on it), so unpublishing
 * removes the edition from the site immediately. Scoped to one `(slug, language)`
 * row — the caller toggles one edition at a time.
 */
export const setBookPublished = (slug: string, language: string, published: boolean) =>
	apiFetch<{ slug: string; language: string; is_published: boolean }>(
		`/api/admin/books/${encodeURIComponent(slug)}/publish/`,
		{ method: 'POST', body: JSON.stringify({ language, published }) }
	);

// The sermon counterpart to the book detail — one canonical sermon across its
// languages, minus chapters (a sermon is a single body).
export interface AdminSermonLang extends Language {
	title: string;
	scripture_ref: string;
	preached_on: string | null;
	source_type: SourceType;
	is_published: boolean;
	word_count: number;
	source_url: string;
	attribution: string;
	summary: string;
	main_points: string[];
	study_questions: { question: string; answer: string }[];
	/** The body's opening, as plain text. */
	excerpt: string;
	/** Quotes taken from this edition. */
	quotes: number;
	created_at: string;
	updated_at: string | null;
}
export interface AdminSermonDetail {
	slug: string;
	title: string;
	author: { name: string; slug: string };
	languages: AdminSermonLang[];
	topics: { slug: string; title: string }[];
	untranslated: AdminUntranslated;
}

export const getAdminSermon = (slug: string) =>
	apiFetch<AdminSermonDetail>(`/api/admin/sermons/${encodeURIComponent(slug)}/`);

/** What a bulk publish did: `changed` were flipped, `unchanged` already were,
 *  `skipped` were refused (out of the caller's languages, copyright, retired,
 *  missing) — each with its reason. */
export interface BulkPublishResult {
	kind: 'book' | 'sermon';
	published: boolean;
	changed: { slug: string; language: string }[];
	unchanged: { slug: string; language: string }[];
	skipped: { slug: string; language: string; reason: string }[];
}

/** Publish or unpublish many editions at once (the admin lists' bulk bar). */
export const setBulkPublished = (
	kind: 'book' | 'sermon',
	items: { slug: string; language: string }[],
	published: boolean
) =>
	apiFetch<BulkPublishResult>('/api/admin/publish/bulk/', {
		method: 'POST',
		body: JSON.stringify({ kind, items, published })
	});

/** Publish/unpublish one sermon edition — the sibling of setBookPublished. */
export const setSermonPublished = (slug: string, language: string, published: boolean) =>
	apiFetch<{ slug: string; language: string; is_published: boolean }>(
		`/api/admin/sermons/${encodeURIComponent(slug)}/publish/`,
		{ method: 'POST', body: JSON.stringify({ language, published }) }
	);

// Search analytics: what readers look for, and what they don't find.

export interface SearchStatsWindow {
	searches: number;
	distinct_queries: number;
	zero_results: number;
	zero_rate: number;
	/** Results opened in the same span. Rows, not readers — one search can lead
	 *  to several opens — so a rate built on it is a trend, not "x% of people". */
	clicks: number;
}

export interface SearchTopQuery {
	query: string;
	count: number;
}

/** Zero-result queries for one language — a translation/acquisition worklist.
 *  Triaged queries are left out unless their decision stopped working, in which
 *  case the row carries it as `reopened`. */
export type SearchUnanswered = Language & {
	total: number;
	queries: (SearchTopQuery & { reopened?: SearchDecisionRow })[];
};

/** What an admin decided about an unanswered search (see SearchDecision). */
export type SearchOutcome = 'translate' | 'wanted' | 'out_of_scope' | 'synonym' | 'pinned';

export interface SearchDecisionRow {
	query: string;
	language: string;
	outcome: SearchOutcome;
	outcome_label: string;
	/** The work a translation was queued for or the pinned page
	 *  ("book:waiting-on-god"), or a synonym's word. */
	target: string;
	note: string;
	decided_by: string;
	decided_at: string;
	/** Searches for this query (in this language) since the decision… */
	searches_since: number;
	/** …and how many of them still found nothing. */
	misses_since: number;
	/** Results opened for this query since — the measure of a pin. */
	opens_since: number;
	/** A queued translation that kept missing past its grace period. */
	reopened: boolean;
}

export const getAdminSearchDecisions = () =>
	apiFetch<{ decisions: SearchDecisionRow[] }>('/api/admin/search-decisions/');

/** Triage one unanswered search. Deciding again replaces the outcome. */
export const decideSearch = (d: {
	query: string;
	language: string;
	outcome: SearchOutcome;
	target?: string;
	note?: string;
}) =>
	apiFetch<{ ok: boolean }>('/api/admin/search-decisions/decide/', {
		method: 'POST',
		body: JSON.stringify(d)
	});

/** What a search returns in one language, unlogged and without synonyms or
 *  pins — the preview behind the synonym and pin dialogs. `suggestion` is the
 *  library's nearest word when the query finds nothing. */
export const getAdminSearchPreview = (q: string, language: string) =>
	apiFetch<{ query: string; results: SearchHit[]; suggestion?: string }>(
		`/api/admin/search-preview/?${new URLSearchParams({ q, language })}`
	);

/** Undo a triage decision — the query goes back to the Open list. */
export const undoSearchDecision = (query: string, language: string) =>
	apiFetch<{ ok: boolean }>(
		`/api/admin/search-decisions/decide/?${new URLSearchParams({ query, language })}`,
		{ method: 'DELETE' }
	);

export interface AdminSearchStats {
	overview: {
		'7d': SearchStatsWindow;
		'30d': SearchStatsWindow;
		/** The window before each — the baseline for the period-over-period deltas. */
		'7d_prev'?: SearchStatsWindow;
		'30d_prev'?: SearchStatsWindow;
	};
	/**
	 * Queries that found plenty and were never opened — the silent failure the
	 * zero-result list can't see, and often the better content signal.
	 */
	/** Per language, so a pin knows which language it answers (absent from older APIs). */
	unopened_queries?: (SearchTopQuery & { language?: string })[];
	top_queries: SearchTopQuery[];
	unanswered_by_language: SearchUnanswered[];
	daily: { day: string; searches: number; zero: number }[];
	/** What the team did in those 14 days, keyed by `day` (Engagement's markers). Absent from an older API. */
	events?: (Omit<EngagementEvent, 'week' | 'date' | 'recent'> & { day: string })[];
	by_language: (Language & { searches: number; zero: number })[];
}

export const getAdminSearchStats = () => apiFetch<AdminSearchStats>('/api/admin/search-stats/');

/**
 * Where an unanswered query DOES have matches — i.e. what there is to translate.
 * Admin planning only; see `AdminSearchGapView` for why it is a separate call.
 */
export interface AdminSearchGapWork {
	type: TranslationJobType;
	slug: string;
	title: string;
	/** The languages this work was found in — where a translation can come from. */
	languages: string[];
}

export interface AdminSearchGap {
	query: string;
	language: string;
	elsewhere: (Language & { matches: number; by_type: Partial<Record<SearchType, number>> })[];
	/** The specific works behind the matches, deduped — each queueable into `language`. */
	works: AdminSearchGapWork[];
}

export const getAdminSearchGap = (q: string, language: string) =>
	apiFetch<AdminSearchGap>(
		`/api/admin/search-gap/?q=${encodeURIComponent(q)}&language=${encodeURIComponent(language)}`
	);

/**
 * The record of what has been done in the admin — who created a language, moved
 * a readiness bar, took one live, published a document, decided a review.
 *
 * Append-only and read as a window: the endpoint caps what it returns, so
 * `total` can exceed `actions.length` and the page says so rather than implying
 * it is showing everything.
 */
export interface AdminActionRow {
	action: string;
	/** Human phrasing, from the model's own choices so the two can't drift. */
	label: string;
	/** Email; blank only for a DEBUG loopback request with no token. */
	actor: string;
	target: string;
	/** The work's real name (book/sermon/article/plan/author), "" when unknown. */
	title?: string;
	/** Where a translation job is now — `translation.job` rows only. */
	job_status?: JobStatus;
	/** The job's open PR — `pr_open` rows only, when GitHub named one. */
	job_pr?: string | null;
	detail: Record<string, unknown>;
	at: string;
}

/**
 * A translation job's stage (backend `library/job_status.py`): GitHub's open
 * queue before it ships, this database's editions after.
 */
export type JobStatus =
	| 'queued'
	| 'in_progress'
	| 'stalled'
	| 'pr_open'
	| 'closed'
	| 'done'
	| 'unknown';

/** The header cards and chip counts — counted over the whole log, first page only. */
export interface AdminActivitySummary {
	/** Every row in scope (the whole log, or one `target`), unfiltered. */
	all: number;
	/** Per category, over the current search + admin filter (not the category). */
	by_category: Record<string, number>;
	today: number;
	today_reader_facing: number;
	/** The last seven days, today included. */
	week: number;
	/** Admins in scope, busiest first — masked for a non-super caller. */
	actors: { actor: string; count: number }[];
	last_go_live: AdminActionRow | null;
	last_publish: AdminActionRow | null;
	/**
	 * Translation-job rows by stage. `github`: "ok"; "down" when it didn't
	 * answer; "off" when no queue token is configured (not an outage).
	 */
	jobs?: { by_status: Record<JobStatus, number>; github: 'ok' | 'stale' | 'down' | 'off' };
}

export interface AdminActivity {
	/** Rows matching the filters — a first-page figure; null on a `before` page. */
	total: number | null;
	/** First-page only, like `total`. */
	summary: AdminActivitySummary | null;
	limit: number;
	/** The id to pass as `before` for the next older page, or null when at the end. */
	next_cursor: number | null;
	actions: AdminActionRow[];
}

/** The filters the log runs server-side, over every row rather than a page. */
export interface AdminActivityFilters {
	target?: string;
	q?: string;
	category?: string;
	actor?: string;
	/** A JobStatus, or 'needs_me' (pr_open + closed: what waits on a person). */
	job_status?: string;
}

function activityParams(f: AdminActivityFilters): URLSearchParams {
	const params = new URLSearchParams();
	for (const k of ['target', 'q', 'category', 'actor', 'job_status'] as const) {
		const v = f[k]?.trim();
		if (v) params.set(k, v);
	}
	return params;
}

/**
 * A page of admin actions, newest first, filtered over the whole log. `before`
 * is a `next_cursor` from a prior page, to load older rows; `dayStart` is the
 * caller's local midnight, so the summary's "today" is their day.
 */
export const getAdminActivity = (
	opts: AdminActivityFilters & { before?: number | null; dayStart?: Date } = {}
) => {
	const params = activityParams(opts);
	if (opts.before != null) params.set('before', String(opts.before));
	if (opts.dayStart) params.set('day_start', opts.dayStart.toISOString());
	const qs = params.toString();
	return apiFetch<AdminActivity>(`/api/admin/activity/${qs ? `?${qs}` : ''}`);
};

/** Every row matching the filters, unpaged — for the CSV export. */
export const exportAdminActivity = (filters: AdminActivityFilters) => {
	const params = activityParams(filters);
	params.set('export', '1');
	return apiFetch<{ truncated: boolean; actions: AdminActionRow[] }>(
		`/api/admin/activity/?${params}`
	);
};

// --- Reader feedback queue ---------------------------------------------------

/** One item in the feedback queue — the backend `Feedback`, serialized. */
export interface FeedbackItem {
	id: number;
	category: string;
	body: string;
	/** Which surface it came from: 'menu' | 'fab' | 'highlight'. */
	source: string;
	status: string;
	submitter_email: string;
	/** '' for an ordinary reader, else e.g. 'language_admin' / 'super_admin'. */
	submitter_role: string;
	page_url: string;
	content_kind: string;
	content_slug: string;
	content_language: string;
	chapter_ref: string;
	ui_locale: string;
	/** Highlight-to-feedback: the quoted selection, an optional proposed
	 *  correction, and the block index for a deep-link back to the spot. */
	selected_text: string;
	suggested_text: string;
	anchor_block: number | null;
	/** How many other shown items flag the same passage (a dedup nudge). */
	similar?: number;
	assignee_email: string;
	admin_note: string;
	duplicate_of: number | null;
	created_at: string;
	updated_at: string;
}

export interface FeedbackQueue {
	items: FeedbackItem[];
	/** Per-status totals, for the filter chips. */
	counts: Record<string, number>;
	total: number;
}

/** The statuses an item can be moved to (NEW is the birth state, never a
 *  target) — mirrors the backend `TRIAGE_STATUSES`. */
export const FEEDBACK_TRIAGE_STATUSES = [
	'triaging',
	'planned',
	'in_progress',
	'done',
	'declined',
	'duplicate'
] as const;

/** GET the feedback queue, optionally filtered by status and category. */
export const getFeedbackQueue = (
	p: { status?: string; category?: string; source?: string } = {}
) => {
	const q = new URLSearchParams();
	if (p.status) q.set('status', p.status);
	if (p.category) q.set('category', p.category);
	if (p.source) q.set('source', p.source);
	const qs = q.toString();
	return apiFetch<FeedbackQueue>(`/api/admin/feedback/${qs ? `?${qs}` : ''}`);
};

/** POST a triage change for one item — only the fields present are applied. */
export const triageFeedback = (
	id: number,
	body: { status?: string; assignee_email?: string; admin_note?: string; duplicate_of?: number | null }
) =>
	apiFetch<FeedbackItem>(`/api/admin/feedback/${encodeURIComponent(String(id))}/`, {
		method: 'POST',
		body: JSON.stringify(body)
	});
