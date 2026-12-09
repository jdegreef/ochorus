# Ochorus frontend — SvelteKit conventions

Static-adapter SPA (`adapter-static`, `fallback: 200.html`) against the Django
API. Public content routes are prerendered for SEO (`prerender = true` + an
`entries()` generator); private/admin routes are client-only
(`prerender = false; ssr = false`).

## The phone apps

- The iOS + Android apps are a second build of this reader (`npm run
  app:build` → `build-app/`, Capacitor). `IS_APP` (`$lib/platform`) is the only
  switch; `@capacitor/*` is imported only under `src/lib/platform/` (ESLint
  enforces it). Anything that assumes a web origin — `window.location.origin`,
  a service worker, a prerendered page — needs an app path too.
  See `MOBILE.md`.
- The app does not bundle `static/covers`, `portraits`, `illustrations`, …
  (`app-assets.js`): an `<img>` `src`/`srcset` built from one of those paths
  goes through `$lib/assetUrl`, which loads it from the website in the app.

## Data & API

- Every call to the Django API goes through `$lib/api.ts`: `apiFetch` (attaches
  the Supabase Bearer token, forces a JSON content-type) and `apiFetchRaw`
  (multipart / blob — e.g. uploads, CSV). Don't hand-roll `fetch` to the
  backend; auth and error normalisation live in one place.
- Typed domain helpers live in `library-public.ts` / `library-admin.ts` — add
  a helper there rather than an inline endpoint string.

## Svelte 5 runes

- `$derived` for anything computable from existing state; reserve `$effect` for
  genuine side-effects (DOM measurement, subscriptions, storage). An `$effect`
  that writes state is usually a `$derived` in disguise.
- Type `$props()` explicitly; data flows down (callbacks up), never child→parent
  mutation.

## i18n

- Paraglide, URL-prefixed locales (`/es /sw /lg`). The generated `$lib/paraglide`
  is gitignored and produced by Vite — **compile it before `svelte-check`**
  (`npm run check` does this). Chrome i18n (message catalogs) is separate from
  *content* localization (per-language DB rows / translation side-tables).

## Safety & style

- `{@html}` only for server-sanitized content (chapter / sermon body), with a
  comment saying so. Never for untrusted input.
- `backend/library/data/ui_catalogues.json` records each locale's *missing* and
  *pending* (English-placeholder) message keys — how the admin's readiness report
  knows whether a locale's interface is complete and translated (the API image is
  built from `backend/` alone and cannot see `messages/`). It holds no counts, so
  adding a fully translated key to every catalogue leaves it unchanged. Adding or
  translating a placeholder, or adding a locale, changes it —
  `messageCatalogues.test.ts` then fails and asks for `npm run sync:catalogues`.
- Arabic is a routed locale, so reader-facing markup uses **logical** inline
  spacing (`ms/me`, `ps/pe`, `text-start/end`, `border-s/e`, `start-/end-`),
  never `ml-/mr-/pl-/pr-/text-left/right`. In LTR they render identically, so a
  physical class is invisible until someone opens the site in Arabic —
  `rtl.test.ts` fails the build instead. Admin is exempt (English-only, LTR).
- Component styles stay scoped; colours, spacing and type live in the shared
  tokens (`app.css` / STYLE_GUIDE.md) — so a rebrand or a legibility fix is one
  edit, not a hunt.

- **Listen (read-aloud) is switched off** (`$lib/listenFlag`, founder
  2026-11-29) until there's a great long-term solution. The engine, bar and
  buttons stay in the tree and every surface keys on `listen.offered` (or the
  flag itself, for copy); a new Listen entry point must too. Don't advertise
  read-aloud in copy while it's off.

## Formatting

- **Keep clean files clean; never reformat a file you didn't change.**
  ~680 source files predate prettier, and a repo-wide sweep would conflict with
  every parallel session — so CI checks only the files a PR changes, and they
  converge as they're touched. Run `scripts/format-changed.sh frontend` (or
  `npm run format:changed`); never `prettier --write .` or a directory.
  CI's check is ADVISORY for now (it flags, doesn't fail): if a file you edit
  is already formatted, keep it that way; if it isn't, don't reformat a whole
  shared file inside a feature PR. Do it as its own small PR, or leave it.
- Config is `.prettierrc` (tabs, single quotes, no trailing commas, width 100,
  `prettier-plugin-svelte`) with prettier pinned in devDependencies — so use
  the local `npx prettier` after `npm ci`. A bare `npx prettier` outside this
  folder, or before `npm ci`, falls back to prettier's defaults and rewrites
  every line. Generated files are in `.prettierignore`.
- If a file you touch wasn't formatted yet, commit its reformat **on its own**
  first ("Format X"), then your change, so the real diff stays readable.

## Gates & verification

- `npm run check` must be 0 errors, and `npm run test` (vitest, jsdom) must be
  green — it runs locally and gates every PR in CI. Keep pure reader logic and
  the localStorage stores covered by a `*.test.ts` beside them.
- Bundle budget (`npm run check:budget`, CI after the web build): the entry +
  root-layout static-import closure, biggest chunk, biggest locale catalogue
  and global CSS vs `bundle-budget.json` — a 1.4 MB i18n chunk on every page
  once made all 578 URLs "poor" mobile INP. Raising a budget needs a reason in
  the PR. Field INP lands in Plausible as `Slow tap` (`$lib/webVitals`).
- Verify user-visible changes in the browser (`verify-local` skill). Beware the
  localized-page trap: a persistent session's stored `en` preference
  de-localizes `/lg` URLs — wipe storage or use `curl` for ground truth.
- Never add a "prerender refresh" / "rebuild marker" comment to a route file.
  Content PRs rebuild the reader on their own. When a rebuild really is owed,
  add one new file under `prerender-refresh/` (see its README).
