import type { ClientInit, HandleClientError } from '@sveltejs/kit/hooks';
import { dev, version } from '$app/env';
import * as env from '$app/env/public';
import { canonicalRedirect } from '#lib/canonicalRedirect.ts';
import { armCspReports } from '#lib/cspReport.ts';
import { SITE_URL } from '#lib/config.ts';
import { loadUiCatalog } from '#lib/i18n.svelte.ts';
import { armSentryOnError } from '#lib/sentryOnError.ts';
import {
	armStaleBuildCheck,
	failedFile,
	isHeldForStaleCheck,
	probeBuild,
	probeFile
} from '#lib/staleBuild.ts';
import { updated } from '$app/state';
// Static, tiny (a regex list): lets the first-error listener ignore extension
// errors without loading the SDK. The rest of sentryScrub stays lazy.
import { ALLOW_URLS as ALLOW_URLS_FOR_ARM } from '#lib/sentryScrub.ts';
import { getLocale } from '#lib/paraglide/runtime.js';

// A duplicate URL (no trailing slash, or the Render host) moves to the real one
// before anything renders — see #lib/canonicalRedirect. The pending promise
// holds hydration so the wrong page never flashes while the browser leaves.
// Otherwise this document's UI strings load first: `t()` reads them while the
// first page renders (#lib/i18n).
//
// Old phones (Safari / iOS before 15.4, Chrome before 93-97) lack a few
// built-ins the reader calls; #lib/polyfills adds them. It loads only on those
// browsers, so every other reader's first page carries none of it. Nothing
// calls these while modules load, only once the page runs, which waits on this.
// findLast is the newest of them in every engine, so its absence is the test.
export const init: ClientInit = async () => {
	if (![].findLast) await import('#lib/polyfills.ts');
	const to = canonicalRedirect(location, SITE_URL);
	if (!to) return loadUiCatalog(getLocale());
	location.replace(to);
	return new Promise<void>(() => {});
};

/**
 * Opt-in error monitoring: does nothing until PUBLIC_SENTRY_DSN is set, so local
 * dev and unconfigured deploys are unaffected. Errors-only by default.
 *
 * Loaded dynamically. `init` and `handleErrorWithSentry` were imported at the
 * top of this file, and this file is part of the client ENTRY — so the whole
 * Sentry browser SDK shipped to every reader on every page even when no DSN was
 * configured and it could do nothing at all. The `if (env.PUBLIC_SENTRY_DSN)`
 * guard was a runtime guard on a static import; it never gated the download.
 */

type SentryModule = typeof import('@sentry/sveltekit');

let sentry: Promise<SentryModule> | null = null;

function loadSentry(): Promise<SentryModule> {
	if (!sentry) {
		sentry = Promise.all([import('@sentry/sveltekit'), import('#lib/sentryScrub.ts')]).then(
			([module, { ALLOW_URLS, IGNORE_ERRORS, isOffline, scrubBreadcrumb, scrubEvent }]) => {
				module.init({
					dsn: env.PUBLIC_SENTRY_DSN,
					environment: env.PUBLIC_SENTRY_ENVIRONMENT || 'production',
					// WHICH build an error came from. Without it every browser report
					// is attributed to one undifferentiated "production", so a
					// regression cannot be traced to the deploy that introduced it.
					// Baked in at build time (see vite.config.ts); empty outside a
					// Render build, and an empty release is worse than none — Sentry
					// would group every local and CI error under "".
					release: __RELEASE__ || undefined,
					tracesSampleRate: 0,
					// v11 collects user info, cookies, headers and HTTP BODIES by
					// default. Bodies here are a reader's notes, highlights and
					// progress as they sync, so all of it is off. URLs stay, scrubbed
					// of sign-in tokens and search text below.
					dataCollection: { userInfo: false, cookies: false, httpHeaders: false, httpBodies: [] },
					// No extension noise, and nothing from a reader who is simply
					// offline (see #lib/sentryScrub).
					ignoreErrors: IGNORE_ERRORS,
					// Dev serves modules from /src/, which this would drop wholesale.
					allowUrls: dev ? undefined : ALLOW_URLS,
					// A failed lazy import is #lib/staleBuild's to report: it releases
					// it once the build is known to be current.
					beforeSend: (event, hint) =>
						isOffline() || isHeldForStaleCheck(hint.originalException) ? null : scrubEvent(event),
					beforeBreadcrumb: (crumb) => scrubBreadcrumb(crumb)
				});
				return module;
			}
		);
	}
	return sentry;
}

// A tab opened before a deploy asks for files the deploy removed. Notice it,
// so the next navigation loads the new build, and keep the old tab's errors
// out of Sentry (#lib/staleBuild). Armed whether or not monitoring is on: the
// fresh load is for the reader.
if (!dev) {
	armStaleBuildCheck({
		// probeBuild tells "couldn't reach the server" from "current"; a newer
		// build is then confirmed through SvelteKit, which sets updated.current
		// for the root layout's next-navigation reload.
		check: async () => {
			const found = await probeBuild('/_app/version.json', version);
			if (found) await updated.check(); // stale either way: the probe saw it
			return found;
		},
		// On a current build, fetch the named file again before reporting: a
		// reader's dropped request is not a missing file. Safari names none, so
		// its failure is reported as before.
		refetch: async (error) => {
			const url = failedFile(error, location.origin);
			return url ? probeFile(url) : false;
		},
		report: (error) => {
			console.error('[ochorus] failed to load part of the page', error);
			if (env.PUBLIC_SENTRY_DSN) {
				loadSentry()
					.then((sdk) => sdk.captureException(error))
					.catch(() => {});
			}
		}
	});
}

// When monitoring is on, load the SDK on the first error, not on every visit
// (#lib/sentryOnError). It is ~430 KB of JavaScript (~145 KB gzipped), the
// largest file in the build; loading it on idle kept it off the first tap but
// still had every new visitor download and parse it for code that runs on
// almost no visits. An error in a load or render still reaches Sentry the same
// way: handleError below loads the SDK on demand.
if (env.PUBLIC_SENTRY_DSN) {
	armSentryOnError({
		load: loadSentry,
		allowUrls: dev ? undefined : ALLOW_URLS_FOR_ARM,
		ignore: isHeldForStaleCheck
	});
	// The <meta> CSP cannot name a report endpoint, so refusals were silent.
	// This sends the ones that look like ours (#lib/cspReport).
	armCspReports({ load: loadSentry, origin: location.origin });
}

// Report any uncaught load/render error (to Sentry when configured) and always
// leave a console trace for local debugging. The returned shape is what the
// root +error.svelte renders.
// The hook hears every error now, our own `error(404, …)` and SvelteKit's 404s
// included; those are answers, not faults, and keep their status and message.
const report: HandleClientError = ({ error, event, kind }) => {
	if (kind !== 'unknown') return;
	console.error('[ochorus] client error at', event.url.pathname, error);
	return { message: 'Something went wrong loading this page.' };
};

export const handleError: HandleClientError = async (input) => {
	// Without a DSN there is nothing to send and nothing to load: report and
	// return, exactly as before, without ever touching the SDK.
	if (!env.PUBLIC_SENTRY_DSN || input.kind !== 'unknown') return report(input);
	try {
		const { handleErrorWithSentry } = await loadSentry();
		return handleErrorWithSentry(report)(input);
	} catch {
		// The SDK failed to load. An error handler that throws while handling an
		// error is the one thing it must never do, so fall back to reporting.
		return report(input);
	}
};
