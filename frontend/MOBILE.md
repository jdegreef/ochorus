# The Ochorus app (iOS + Android)

The phone apps are the same SvelteKit reader as the website, wrapped by
[Capacitor](https://capacitorjs.com) 8. One codebase, two build targets:

| | Website (`npm run build`) | App (`npm run app:build`) |
|---|---|---|
| Output | `build/` — every public page prerendered for SEO, plus a `200.html` shell | `build-app/` — one `index.html` shell, nothing prerendered |
| Content | baked in at build + live API | live API (`https://api.ochorus.com`) |
| Images | served by the site itself | loaded from `https://ochorus.com`, not bundled (see below) |
| Size | everything under `static/` | ~12 MB, capped at 14 MB (`bundle-budget.json` `appBundle`); Chinese, Japanese and Korean fonts download when needed (see "CJK fonts in the app") |
| Offline | service worker + Cache API | downloaded books on the phone's own storage (see "Offline books in the app") |
| Sign-in | Supabase: password, magic link, Google | Supabase: password, emailed one-time codes, and Google on Android (see "Sign-in in the app") |
| Needs the API to build | yes (prerender) | no |

The app bundle is copied into two native projects, which are committed:
`ios/` (Xcode, Swift Package Manager) and `android/` (Gradle). The app's id,
`com.ochorus.app`, is **permanent** once uploaded to either store.

## How the code tells them apart

- `IS_APP` from `$lib/platform` is `true` only in the app bundle. It is a
  build-time constant, so the website ships none of the app-only branches.
- `$lib/platform/` is the one place that talks to Capacitor. ESLint rejects a
  `@capacitor/*` import anywhere else, so new native features (share sheet,
  deep links, offline files, native sign-in) get a function there with a web
  and a native implementation, and the rest of the app calls that function.
- The app bundle keeps the website's paths (`/books/humility/`,
  `/es/books`), so a link to ochorus.com can open the same page in the app
  once Universal Links / App Links are set up.
- `$lib/platform` today: `canShare` / `share` / `shareFile` (the OS share
  sheet — every share action, quote and testimony cards included),
  `setWidgetSnapshot` (the home-screen widgets, see "Home-screen widgets"), `authStorage`
  (where supabase-js keeps the session, see "Sign-in in the app"),
  `googleIdToken` and `APP_PLATFORM` (Google sign-in on Android, same section), `onBack`
  (what Android's Back closes first), `openExternal` (the
  system browser), `setStatusBar` (called by `$lib/theme` beside
  `<meta name="theme-color">`) and `startAppShell` (once, from the root
  layout), plus the offline-files functions behind downloaded books
  (`offlineReadText` / `offlineWriteText` / `offlineSaveFile` /
  `offlineDelete` / `offlineFileBase`, see "Offline books in the app"). Their
  app side is `native.ts`, loaded by a dynamic import behind
  `IS_APP`, so the website's JavaScript has none of it.
- The API allows the app's origins (`capacitor://localhost` on iOS,
  `https://localhost` on Android) in `backend/config/settings.py`, whatever
  production's `CORS_ALLOWED_ORIGINS` says.

## How the app loads images

The app bundle holds the reader's shell and nothing it can fetch instead: JS,
CSS, the woff2 webfonts, icons, and the small marks, emblems and paper
textures the chrome paints before any network (a few hundred KB). Everything
heavy stays on the website:

- `app-assets.js` lists the `static/` folders the app does not bundle
  (`REMOTE_DIRS`: `covers/`, `portraits/`, `illustrations/`, `about/`, `og/`,
  `pdfs/`) and the few files under them it keeps anyway (`KEEP_LOCAL`:
  `covers/art/credits.json`, which is `fetch`ed — a cross-origin fetch would
  need CORS headers the static site does not send; an `<img>` needs none).
- `scripts/build-app.mjs` deletes those folders from `build-app/` (helpers in
  `scripts/app-bundle.mjs`), plus the website's service worker and the legacy
  `.woff` twin of every font that also ships a `.woff2` (every app web view
  takes woff2).
- `$lib/assetUrl` is the one helper that points a path under those folders at
  `PUBLIC_SITE_URL` (`app-env/.env`): `assetUrl` for a `src`, `assetSrcset`
  for a `srcset`, `assetHtml` for a chapter or sermon body's illustrations. On
  the website `IS_APP` is false and each returns its input. Use it wherever an
  `<img>`'s `src`/`srcset` is built — not inside the pure helpers (`coverArt`,
  `portraits`) that also feed scripts, share cards and the offline cache,
  which want the site path. `assetUrl.test.ts` fails the build on a
  data-driven `<img>` that skips it.
- The origin is read once, at build time, by `appAssetOrigin()`
  (`app-target.js`): vite.config.ts bakes it into the bundle
  (`APP_ASSET_ORIGIN` in `$lib/platform`) and svelte.config.js adds exactly
  that origin to the app's CSP `img-src`, so the two cannot disagree. An app
  build without a valid `PUBLIC_SITE_URL` fails. The website's `img-src` stays
  `self`.
- `bundle-budget.json`'s `appBundle` caps the whole `build-app/` folder, and
  the app build fails above it. A new heavy folder under `static/` belongs in
  `REMOTE_DIRS`, not in a bigger budget.

## CJK fonts in the app

The Chinese, Japanese and Korean faces (Noto Serif + Sans, 400 + 700, per
language) are ~37 MB of woff2, three times the rest of the app, and a reader
of any other language never draws a glyph of them. So the app does not bundle
them; it downloads a language's pack (~12–14 MB) the first time that reader
needs it:

- **What decides.** `neededCjk` (`$lib/cjkFonts`): the app's locale, the
  phone's own first language (skipped when the phone asks to save data), and
  the language of every downloaded book. The root layout asks at launch, when
  the app's language changes, when the connection comes back and when the app
  returns to the foreground (`startCjkFonts`); a download of a book in one of
  the three languages asks too (`$lib/offlineBooks`), alongside its chapters.
  At launch, and when a downloaded book is removed, a pack nothing needs any
  more is deleted (`pruneCjkFonts`; a book still downloading keeps its own).
  Chinese, Japanese or Korean text outside the reader's own languages (a
  bookplate name, `/for`'s languages band) fetches nothing: it draws in the
  phone's own CJK font.
- **Where from.** The website's build copies every slice to
  `/fonts/cjk/<file>` (`scripts/build-cjk-fonts.mjs`, a `postbuild` step),
  under @fontsource's own unhashed names. The app fetches them natively
  (`offlineSaveFile`, like a downloaded book's images: no CORS needed) into
  `fonts/` in its offline folder, six at a time, and records what arrived in
  localStorage (`ochorus:cjk-fonts`) as it goes. A pack that came in short is
  completed on the next ask. The
  shared save makes each folder once before the downloads land in it, so six
  at a time cannot trip over each other creating it.
- **How they draw.** Each slice is registered with the CSS Font Loading API
  (`new FontFace(…, { unicodeRange })`, `document.fonts.add`) under the family
  names app.css's stacks already list, from the app's own origin (CSP
  `font-src 'self'`). As on the website, the web view then loads only the
  slices a page draws. Until a pack has arrived, that script draws in the
  phone's own CJK font: never blank, only a different face.
- **What builds it.** `cjk-font-packs.js` is the one list, read by the build
  and the app alike: which @fontsource packages and weights make each pack,
  and what each file is called. `cjk-fonts.js` (build only) parses their
  sheets. Its Vite plugin (`cjkFontsPlugin`) serves each pack's slice list to
  the app as `virtual:cjk-fonts/<lang>` (~60–80 KB, its own chunk) and, in the
  app build only, loads `$lib/cjkFontSheets` (the links to `fonts-ja.css` /
  `fonts-ko.css` / `fonts-zh.css`) as an empty map, so their woff2 never enter
  `build-app/` and `SCRIPT_FONTS` links no sheet for those locales. The
  website is unchanged. `cjkFontPacks.test.ts` holds the list to those sheets
  and the files on disk.
- **Keep `/fonts/cjk/`.** An installed app asks for those names, with those
  ranges, for as long as it is kept (the rule below), so
  `cjkFontPacks.test.ts` fingerprints them: a @fontsource bump that renames or
  re-cuts a slice fails the build. Ship one only with the old files still
  published beside the new. A new CJK language is a new entry in
  `cjk-font-packs.js`, not a bigger bundle.

**Never rename or delete a public asset path that a shipped app might still
ask for.** An installed app keeps asking for the paths it was built with — the
season paintings (`heroArt.ts`), the home quote's paintings, the About photos,
the `-320`/`-640` cover and `-96`/`-224` portrait variant names — for as long
as people keep that version, which can be years. Add the new file and keep the
old one.

So covers and portraits need the network in the app (the web view's HTTP
cache keeps the ones already seen) — except a downloaded book's cover and
illustrations, which are saved with its text (next section).

## Offline books in the app

"Download for offline" works in the app as on the website — the book page's
Download menu, the shelf menus, Settings → Activity's list — but the app runs
no service worker (iOS's app web view has none), so a download cannot live in
the Cache API. It goes to the phone's own storage instead:

- **Where.** `offline/` in the app's Library/NoCloud on iOS (persistent, not a
  cache the OS clears, and excluded from iCloud backups, as Apple asks of
  content that can be downloaded again); the app's private files directory on
  Android. `$lib/platform` (`native.ts`) is the only code that touches it.
- **What.** `$lib/offlineBooks` fetches the edition's book response and every
  chapter's (`bookApiPath` / `chapterApiPath` from `library-public.ts` — the
  very paths `getBook` / `getChapterWithLang` request) and writes each as text
  under `api/<encodeURIComponent(path)>.json`. Then the cover, its `-320` /
  `-640` variants and the chapters' illustrations are downloaded natively
  (`Filesystem.downloadFile`, so the website's images need no CORS headers)
  into `img/<site path>`. The metadata entry in localStorage
  (`ochorus:offline-books`) records the stored API paths (`apiKeys`) and image
  paths (`images`) — relative keys only: the folder's absolute location changes
  across iOS app updates, so it is resolved at each launch, never stored
  (`$lib/platform/offlineFiles.ts` has the naming rule).
- **Reading.** `$lib/api`'s `requestJSON` asks `$lib/appOffline` first for a
  public library GET (no `Authorization`): a path in the downloaded set (a Set
  indexed synchronously from the metadata) is answered from its stored text,
  which is refreshed in the background when online — the service worker's
  offlineThenSWR. Anything else goes to the network as before — except,
  offline, a request in a language whose English twin was downloaded (an
  edition saved through the English fallback, because the page's language has
  no row): that is answered with the 404 the API gave, so the loaders' own
  fallback finds the stored English and labels it English.
- **Images.** `$lib/assetUrl` in the app returns a saved image's local URL
  (`Capacitor.convertFileSrc` of the folder: `capacitor://localhost/_capacitor_file_/…`
  on iOS, `https://localhost/_capacitor_file_/…` on Android — same origin, so
  the CSP's `img-src 'self'` admits it), else the website's. The map is
  reactive `$state`, filled by the root layout's load before the first render
  (`appOfflineReady`, capped at 1.5 s) and updated on every download and
  removal.
- **Removal** deletes the edition's files, except images another kept edition
  also recorded (a wordless `/covers/art/` ground every language wears, a
  work's illustrations). Downloading an edition again drops what the book no
  longer has, and keeps the earlier copy of any piece that fails this time.
  Requests go through `$lib/api` (`apiFetchText`: its retries and 15 s
  timeout), and the native image download has its own timeouts, so one silent
  server cannot leave a download "in progress" for good.
- **Getting there offline.** Home's shelves need the network, so offline it
  lists the downloaded books first (Settings' "Downloaded for offline" list
  does too); both link to each download's own edition (`editionHref`). The
  book and chapter pages load only their book / chapter, so a downloaded
  edition opens with no connection.

The website bundle carries none of this: every entry point checks `IS_APP`,
a build-time constant, and the Capacitor calls stay behind `native.ts`'s
dynamic import.

## Sign-in in the app

The app signs in with the website's Supabase project, by **email + password**
or by a **one-time code** from an email. A link in an email cannot come back
to the app (its pages live at `capacitor://localhost` / `https://localhost`,
and there are no Universal Links / App Links yet), so the app never waits for
one:

- **On when configured.** `authEnabled` (`$lib/supabase`) needs
  `PUBLIC_SUPABASE_URL` and `PUBLIC_SUPABASE_ANON_KEY` in `app-env/.env`;
  with either empty the app shows no sign-in and reads signed-out.
  `detectSessionInUrl` is off in the app — nothing ever lands back on it.
- **Session storage.** supabase-js keeps the session in the phone's own
  key-value store (`@capacitor/preferences`: UserDefaults / SharedPreferences),
  not in the web view's localStorage, which iOS may purge.
  `$lib/platform/authStorage.ts` writes a copy to localStorage too, only for
  the two synchronous first-paint readers (app.html's boot flag, `$lib/auth`'s
  `storedSessionUser`); the store is the truth. Token refresh, sign-out and the
  API's Bearer token all go through supabase-js, so they use it unchanged.
- **Codes instead of links** (`auth.emailCodes`). "Email me a sign-in code"
  (the website's magic-link button) and a sign-up that needs confirming both
  show `EmailCodeForm`, which calls `verifyOtp` (`email` / `signup`). The
  same emails still carry their link; in the app's emails it points at the same
  page on **ochorus.com** (`SITE_URL`), never at the app's origin.
- **Password reset** sends the website's link (`https://ochorus.com/reset-password`):
  the new password is chosen there and the reader signs in back in the app.
- **Google, on Android only.** Google refuses its OAuth page in an embedded
  web view and One Tap's script does not run there (`ONE_TAP_ENABLED` stays
  off), so the app signs in with the phone's own Google account:
  `googleIdToken` in `$lib/platform` opens Android's Credential Manager
  sheet through `@capgo/capacitor-social-login` (8.x, the Capacitor 8 line)
  and returns Google's ID token, which `auth.signInWithGoogle` trades with
  `signInWithIdToken` and a nonce (`$lib/nonce`), exactly as One Tap does on
  the website. A new account is credited to the prompt the reader followed
  by the auth listener, as for Google on the website; a closed sheet
  returns null and shows nothing. `auth.googleEnabled` is true in the app
  only when `APP_PLATFORM` is `android` and `app-env/.env` has
  `PUBLIC_GOOGLE_CLIENT_ID` (`GOOGLE_CLIENT_ID` in `$lib/config`), the OAuth **web** client ID (the website's, which
  Supabase's Google provider already lists, and the audience of the token
  Android returns). `capacitor.config.ts` keeps the plugin's other providers
  out of the build (Facebook's SDK would add the AD_ID permission).
- **Apple and Google on iOS.** Offering Google there obliges an equivalent
  login (App Store guideline 4.8), so iOS gets **Sign in with Apple** first
  and Google beside it, never Google alone: `auth.appleEnabled` needs
  `PUBLIC_APPLE_SIGN_IN=true` in `app-env/.env` (iOS only; not on Android or
  the website, founder decision 2026-12-16), and `auth.googleEnabled` on iOS
  needs `PUBLIC_GOOGLE_IOS_CLIENT_ID` (an **iOS** OAuth client) *and* Apple on.
  `appleSignIn` in `$lib/platform` opens Apple's sheet through the same
  plugin; `auth.signInWithApple` trades its ID token with `signInWithIdToken`
  and a nonce, as for Google. Apple shares the reader's name on the first
  sign-in only: it becomes the display name if the profile has none.
  `SocialButtons` draws the buttons (Apple first, in Apple's style) and a
  line steering website readers to the way they signed up there.
- **Hide My Email.** Supabase links a sign-in to an existing account by email
  only, so a website reader who hides their email from Apple gets a new,
  empty account. Right after such a sign-up (a `privaterelay.appleid.com`
  address on a new account) `AppleRelayPrompt` asks once; "I already have an
  account" deletes the new account and returns to sign-in.
- **Account deletion** (App Store 5.1.1(v)) is Settings → Account → Delete my
  account, the same API call and sign-out as on the website; it removes the
  Supabase sign-in too. For an Apple account in the iPhone app, Apple asks the
  reader to confirm first, and its fresh authorization code goes to
  `POST /api/auth/apple/revoke/` (`accounts.apple`), which revokes the app's
  access (Apple's TN3194); a closed sheet keeps the account, a failed revoke
  still deletes it.

Founder setup (Supabase email templates must carry `{{ .Token }}`, the
redirect allow-list, the anon key in `app-env/.env`):
`docs/launch-checklist.md` §2.6. Google on Android additionally needs, in the
same Google Cloud project as the web client, an **Android** OAuth client for
package `com.ochorus.app` with the SHA-1 of every key that signs a build you
test: your own debug key (`cd android && ./gradlew signingReport`), the upload
key, and Play's app-signing
key (Play Console → Test and release → App integrity). Without it the sheet
fails with `[28444] Developer console is not set up correctly`. Then set
`PUBLIC_GOOGLE_CLIENT_ID` in `app-env/.env`. The Android APK workflow's
builds cannot sign in with Google yet: each run signs with a fresh debug key,
so no SHA-1 registered in advance matches it.

Apple and Google on iOS need, before `PUBLIC_APPLE_SIGN_IN` /
`PUBLIC_GOOGLE_IOS_CLIENT_ID` are set, the setup in
`docs/launch-checklist.md` §2.6 step 6 (Apple Developer, Supabase, Google
Cloud, Render) and two changes in Xcode on a Mac (`npm run app:ios`), with the
**App** target selected:

1. **Signing & Capabilities → + Capability → Sign in with Apple.** Xcode adds
   `App.entitlements`; commit it.
2. **Info → URL Types → +**: URL Schemes = the iOS Google client's
   **reversed** client ID (`com.googleusercontent.apps.…`, shown on that
   client in Google Cloud). Without it Google's sheet cannot return to the
   app.

## Home-screen widgets

Two widgets (design #46): **Today** — the day's verse, turning over at local
midnight, tap → `/today` — and **Continue** — the current book's cover, title,
chapter and a progress bar, tap → that chapter, where the reader restores the
paragraph from its own saved anchor.

- **The data.** The web view builds a small JSON snapshot
  (`$lib/widgetSnapshot`: `WidgetSnapshot`, version 1) and hands it to the phone
  through `setWidgetSnapshot` in `$lib/platform` — the app's own plugin,
  `OchorusWidgets`, with no npm package. It holds words already in the
  reader's UI language (the labels come from the message catalogues; the verse
  and book in their own language), `rtl`, absolute `https://ochorus.com/…`
  links, the next three local days' verses (each dated `YYYY-MM-DD`) and the
  current book. No token, no account, nothing about other books.
  `$lib/widgetSync` (app only, loaded lazily by the root layout) sends it on
  launch, on a new day, after each navigation, after an account sync, and as
  the app goes to the background — and only when it changed (or an hour has
  passed, so a cover download that failed offline is retried). The verse is
  chosen exactly as the home Today card chooses it (`loadDayVerse` in
  `$lib/todayPicks`); the book is the home hero's (`currentBookSlug` against
  the device's resume cache, else the shared `libraryBooks` list for a place
  synced from another device). Fetched verses are kept in
  localStorage (`ochorus:widget-verses`), so a day costs one shelf request (and
  in English its OWB lookups).
- **Midnight.** The snapshot carries three days of verses, so the widget turns
  over on its own for two midnights after the app was last opened. Past the
  last one it keeps showing the last verse **without** the "Verse for today"
  eyebrow — an old verse, never one under the wrong date (`pickVerseDay`, the
  rule both platforms copy). Android redraws on an inexact alarm just after
  midnight (non-waking, a 10-minute window, no exact-alarm permission), on a
  clock or time-zone change, and on a 3-hour periodic update that also re-arms
  the alarm after a reboot. iOS gets a WidgetKit timeline entry at each
  midnight the snapshot covers.
- **Taps.** A tap opens the app on the snapshot's `https://ochorus.com/…` URL
  (Android: an explicit `ACTION_VIEW` intent to `MainActivity`, so no browser
  can take it; iOS: `widgetURL`). `startAppShell` follows it — `getLaunchUrl`
  once per launch, `appUrlOpen` while running — through `linkTarget`, so only
  the reader's own pages are opened. No App Links / Universal Links needed.
- **Looks.** Paper by day, lamplight by night (the phone's dark mode, not the
  app's theme), serif verse, eyebrow in the accent. Arabic lays out right to
  left whatever the phone's language (`setLayoutDirection` from `rtl`). A
  screen reader hears one sentence per widget (the snapshot's `description`
  for Continue). The picker's names and the "Open Ochorus to begin"
  placeholder (before the app has ever run) are Android string resources in
  every live locale (`res/values-*/widget_strings.xml`).

### Android

`android/app/src/main/java/com/ochorus/app/widgets/` — `OchorusWidgetsPlugin`
(registered in `MainActivity`; stores the snapshot in private
SharedPreferences and downloads the cover's 320px webp, scaled to a small PNG
in the app's files), `TodayWidgetProvider` / `ContinueWidgetProvider`
(`AppWidgetProvider` + `RemoteViews`, no new dependency), `WidgetRenderer`,
`VersePicker` (unit-tested: `./gradlew testDebugUnitTest`). Layouts
`res/layout/widget_*.xml`, provider info `res/xml/widget_*_info.xml` (the
layouts double as the Android 12+ picker preview), colours
`res/values{,-night}/widget_colors.xml`. To try it: install, long-press the home
screen → Widgets → Ochorus.

### iOS setup (to finish in Xcode — not done yet)

The Swift is written but **not in the Xcode project and never compiled**:
a widget extension needs a new target, an App Group and signing, which only
Xcode can set up safely. Until then the app's `setWidgetSnapshot` call is
answered "not implemented" and ignored. On the Mac:

1. `npm run app:ios`, then in Xcode **File → New → Target… → Widget
   Extension**, product name `OchorusWidgets`, untick "Include Live Activity"
   and "Include Configuration App Intent". Activate the scheme if asked. Set
   its deployment target to iOS 15 or later (`containerBackground` is used only
   where available).
2. Delete the Swift files Xcode generated in the new `OchorusWidgets` group and
   add `ios/widgets/OchorusWidgets/OchorusWidgets.swift` to the
   **OchorusWidgets** target only.
3. Add `ios/widgets/App/OchorusWidgetsPlugin.swift` and
   `ios/widgets/App/OchorusBridgeViewController.swift` to the **App** target
   only. Add `WidgetKit.framework` to the App target if Xcode asks.
4. In `ios/App/App/SceneDelegate.swift` change
   `CAPBridgeViewController()` to `OchorusBridgeViewController()` (this
   registers the plugin).
5. **Signing & Capabilities → + Capability → App Groups** on BOTH targets,
   the same group: `group.com.ochorus.app` (the name is in both Swift files).
   With a free Apple ID, App Groups may not be available; the paid Developer
   Program has them.
6. Build and run on a device or simulator, open the app once (it sends the
   first snapshot), then add the widgets from the home screen. Check: the
   verse and the book show; a tap opens `/today` and the chapter; dark mode;
   an Arabic UI lays out right to left; set the clock past midnight and the
   verse changes; past three days it drops the eyebrow.
7. Localise the picker strings (`widget.today.name`,
   `widget.today.description`, `widget.continue.name`,
   `widget.continue.description`, `widget.placeholder` — the English is each
   call's default; Android's `res/values-*/widget_strings.xml` has every
   language's words) in a String Catalog on the extension, and add the
   extension to the `PrivacyInfo.xcprivacy` work (it reads UserDefaults:
   reason `1C8F.1`, App Group).

## One-time setup on the Mac

1. **Xcode** from the App Store (the current release), opened once to install
   its components. Then `xcode-select --install` for the command-line tools.
2. **Android Studio** (it bundles JDK 21, which Capacitor 8 needs). In its SDK
   Manager install the Android SDK Platform 36.
3. **Node 22** (`frontend/.nvmrc`), then `cd frontend && npm ci`.

The app's settings live in `app-env/.env` (committed, all public) and nowhere
else — the build never reads the website's `frontend/.env`. Put local
overrides in `app-env/.env.local` (git-ignored).

## Run it on your iPhone

```sh
cd frontend
npm run app:ios        # builds build-app/, syncs it into ios/, opens Xcode
```

In Xcode:

1. Select the **App** target → **Signing & Capabilities** → choose your
   **Team**. A free Apple ID works for running on your own phone (it re-signs
   every 7 days). TestFlight and the App Store need the paid Apple Developer
   Program.
2. Plug in the iPhone, trust the Mac, and turn on **Settings → Privacy &
   Security → Developer Mode** on the phone (it restarts).
3. Pick the iPhone as the run destination and press **Run** (⌘R). Or pick an
   iOS Simulator.

## Run it on Android

```sh
cd frontend
npm run app:android    # builds build-app/, syncs it into android/, opens Android Studio
```

Press **Run** with an emulator or a USB-debugging phone selected.

## Try a branch without building

No Android Studio or emulator needed: GitHub builds a debug APK of any branch
on request (`.github/workflows/android-apk.yml`). In the repo's **Actions**
tab pick **Android APK** → **Run workflow**, choose the branch, and about
three minutes later download the artifact under the run's **Artifacts**, unzip
it, and either install the `.apk` on an Android phone (allow "install unknown
apps") or upload it to a browser-based emulator such as Appetize.io, which
streams a real Android device into a browser tab. A debug build is for
testing only — never upload it to the Play Store.

## Day to day

- After changing frontend code: `npm run app:build` (rebuilds and runs
  `cap sync`), then Run again from Xcode / Android Studio.
- `npm run app:build -- --no-sync` builds only `build-app/` (what CI does).
- To try the app against a local API, in the **iOS Simulator** only:
  `PUBLIC_API_BASE_URL=http://localhost:8000 npm run app:build` (a real
  environment variable beats `app-env/`). The API already allows the app's
  origins (`NATIVE_APP_ORIGINS`). A physical phone can't reach the Mac's
  `localhost`, and Android's `https://localhost` page refuses an `http://` API.
- Upgrading Capacitor: bump every `@capacitor/*` package to the same version
  together, then `npx cap sync`.
- App icon / splash: `node scripts/generate-icons.mjs`, then the
  `@capacitor/assets` command in that file's header.
- Version numbers: iOS `MARKETING_VERSION` / `CURRENT_PROJECT_VERSION` in Xcode;
  Android `versionName` / `versionCode` in `android/app/build.gradle`. Each
  store upload needs a higher build number than the last.

## CI

`ci.yml`'s frontend checks build the app bundle on every frontend PR (and fail
it over the `appBundle` size budget), and
the Android debug build when `android/`, `ios/`, `resources/`, the Capacitor
config or the npm lockfile change (and always on `main`). iOS builds need macOS
and happen on the Mac for now.

## The native shell

What `startAppShell` and the plugins (`@capacitor/app`, `browser`,
`filesystem`, `preferences` (the sign-in session), `share`, `splash-screen`,
`status-bar` — exact-pinned; plugin
versions are their own, the core packages stay on one version) do:

- **Safe areas.** Capacitor 8 runs the web view edge to edge, so the status
  bar sits over the page. `startAppShell` sets `<html data-app>`, and app.css's
  `:root[data-app]` block keeps the page clear of it: the nav takes the top
  inset (`--safe-top`: Android's injected `--safe-area-inset-top`, else
  `env(safe-area-inset-top)`) as top padding, so `--appnav-h` already includes
  it; a strip in the nav's colour (the page ground on the reading routes) stays
  over the inset as the page scrolls under it, below any sheet's scrim; dialogs
  and the search palette pad their own tops; and what pins to the very top (the reader's bars, the progress
  line, side drawers) pins below it. The sides and the home bar were already
  handled by the website's own `env(safe-area-inset-*)` rules (`viewport-fit=cover`
  is in `app.html` for both builds).
- **Status bar** icons follow the theme (light text on lamplight/dark, dark
  on light/sepia); on an Android that still draws an opaque bar it takes the
  nav's colour too.
- **Android Back** first closes the topmost open overlay, else goes back in
  history, and leaves the app from the home page or when there is nothing to
  go back to. Overlays register a close callback with `onBack` while open
  (`$lib/platform/back.ts`): `focusTrap` (sheets, dialogs, the palette,
  scripture/define popovers) and `dismissable` (menus, the hamburger nav,
  the Aa panel) do it for every user, and the selection bar does its own. A
  new kind of overlay built on neither should call `onBack` too.
- **Finding your way without browser chrome** (`$lib/appNav.svelte.ts`, on in
  the app and in the website added to a home screen): the top bar grows a Back
  button named for where it goes (history first, else the page's breadcrumb
  parent, else Home, so it never exits) and a "•••" page menu (Forward,
  Reload, Copy link with the website's address, Share); the section links
  return to the page each section was left on. iOS swipes back/forward from
  the screen edges (`OchorusBridgeViewController` in `SceneDelegate.swift`);
  the home-screen web app gets the same from `EdgeSwipe.svelte`.
- **Links.** A tap on another origin opens the system's in-app browser
  (Safari View Controller / Chrome Custom Tab). A link to a file the website
  serves (`feed.xml`, sitemaps, `robots.txt`, a PDF) or any `download` link —
  PDF and EPUB — opens the same path on `ochorus.com` there, which views or
  saves it; the app's web view can do neither. An absolute ochorus.com link to
  a reader page stays in the app, and so does an app page linked with
  `target="_blank"` (a `data-sveltekit-reload` link gets a full load).
  `mailto:` / `tel:` are left to the system.
  The rule is `$lib/platform/links.ts` (`linkTarget`), unit-tested.
- **Share.** Every share action opens the native share sheet. Image cards are
  written to the app's cache (`@capacitor/filesystem`) and shared as files;
  if the image cannot go, the card's words go through the sheet instead.
- **Splash** lifts on the reader's first frame; `capacitor.config.ts` keeps a
  3-second auto-hide as the safety net.

## Listen outside the page (lock screen, notification, Control Centre)

Listen reads aloud with the browser's `speechSynthesis` — no audio files, no
native TTS plugin. `$lib/listenMedia` publishes each reading to the
**Media Session API** while it plays: title (chapter / sermon), artist
(author), album (book), artwork (the book's cover raster and webp variants, a
sermon's share card, then the house icon), play state, an **estimated** clock
(`setPositionState`, from the text's length at ~14 characters a second × the
speed), and handlers — play/pause, stop, previous/next track and seek
back/forward (each one paragraph), and scrub (`seekto`, to the paragraph that
holds that time). The handlers call the Listen bar's own methods, so a pause on
the lock screen leaves the bar, the sleep timer and the resume point in step;
`stop()` (the bar's ×, navigation, the sleep timer, the end of the text) clears
the metadata and handlers. Everything is feature-detected.

What a reader actually SEES depends on the platform, and today it is little
(from the browsers' documented behaviour; not yet tested on devices):

| Where | Media Session API | What shows |
|---|---|---|
| Chrome / Edge desktop, Chrome Android | yes | Nothing for speech alone: Chromium surfaces a session only for a page playing a media element. Hardware media keys likewise. |
| Safari macOS / iOS (and the iOS app's WKWebView) | yes (15+) | Same — Now Playing / Control Centre are claimed by `<audio>`/`<video>`, not by `speechSynthesis`. |
| Firefox | yes | Same. |
| Android app (WebView) | **no** `navigator.mediaSession` | Nothing; the calls are skipped. |

So this is the plumbing — correct metadata and handlers, ready the moment a
platform shows a session for the page — not yet visible lock-screen controls.
Making them visible needs one of (follow-ups, each needing device testing):

1. **A silent media anchor** on the web: a looping silent `<audio>` played
   from the Listen tap, paused/resumed with Listen and removed on stop, which
   claims the media session in Chrome Android / desktop. Unverified effects on
   iOS's audio session (could duck or stop the speech), and a battery cost.
2. **Native, in the app** (`$lib/platform`): Android needs a
   `MediaSessionCompat` + a foreground media service with a notification
   (and a background-safe speech engine — the WebView's `speechSynthesis` is
   unreliable there and stops with the activity); iOS needs
   `MPNowPlayingInfoCenter` + `MPRemoteCommandCenter` with an
   `AVAudioSession` of category `.playback`, and a Live Activity for "time
   left in the chapter". Either is a local plugin under `local-plugins/` and
   a new `$lib/platform` function feeding it the same `ListenMedia`.

## What the app does not do yet (the roadmap)

1. ~~**Native shell polish**~~ — done; see **The native shell** above.
2. ~~**Offline books on the phone's own storage**~~ — done (Oct 2026); see
   "Offline books in the app".
3. **Sign-in:** ~~email + password and emailed codes~~ — done (Oct 2026);
   see "Sign-in in the app". Still to do:
   - ~~**Google on Android**~~ — done (Dec 2026); see "Sign-in in the app".
   - **Google and Apple on iOS.** An iOS OAuth client (its reversed ID as a
     URL scheme in `Info.plist`, `iOSClientId` in the plugin's `initialize`),
     and **Sign in with Apple** alongside it (guideline 4.8), which needs the
     paid Apple Developer account, the capability, Supabase's Apple provider,
     and `apple: true` in `capacitor.config.ts`. The same plugin does both;
     `auth.googleEnabled` gates on `APP_PLATFORM`.
   - **Universal Links / App Links**, so an email's link opens the app:
     `/.well-known/apple-app-site-association` (needs the Apple Team ID) and
     `assetlinks.json` (needs the Play signing key's SHA-256) on ochorus.com,
     plus the app's associated-domains entitlement. Then the magic link and
     the password reset can finish in the app.
4. ~~**Lighter bundle**~~ — done (Oct 2026): `build-app/` went from 245 MB
   to ~20 MB, and to ~12 MB once the CJK fonts became a download (Dec 2026).
   Covers, portraits and illustrations load from ochorus.com; see
   "How the app loads images".
5. **Store release:** TestFlight and Play internal testing uploads from CI
   (fastlane), privacy labels, store listings, screenshots, and the iOS
   privacy manifest (`PrivacyInfo.xcprivacy`: UserDefaults `CA92.1` for
   `preferences`, file timestamps `C617.1` for `filesystem` —
   docs/launch-checklist.md §2.3).
