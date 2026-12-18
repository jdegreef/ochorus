import type { CapacitorConfig } from '@capacitor/cli';

/**
 * The native app shell (iOS + Android). It bundles build-app/ — the reader built
 * by scripts/build-app.mjs — and serves it from inside the app; content comes
 * from the live API like any client-side navigation. See MOBILE.md.
 *
 * appId is permanent: it is the app's identity in both stores and in every
 * signing certificate and deep-link file. Never change it after the first
 * store upload.
 */
const config: CapacitorConfig = {
	appId: 'com.ochorus.app',
	appName: 'Ochorus',
	webDir: 'build-app',
	// The reader's cream paper, so the frame behind the web view never flashes
	// white on launch or overscroll (manifest.json's background_color).
	backgroundColor: '#faf6ef',
	plugins: {
		SplashScreen: {
			// $lib/platform's startAppShell hides the splash on the reader's first
			// frame, so it never gives way to a blank web view. This is only the
			// safety net: if the bundle fails to start, the splash still lifts.
			launchAutoHide: true,
			launchShowDuration: 3000,
			backgroundColor: '#faf6ef',
			showSpinner: false
		},
		// @capgo/capacitor-social-login: Google sign-in (Android; iOS with Apple)
		// and Sign in with Apple (iOS only) — MOBILE.md, "Sign-in in the app".
		// Its sync hook leaves the other providers' SDKs out of the build —
		// Facebook's would add the AD_ID permission.
		SocialLogin: {
			providers: { google: true, apple: true, facebook: false, twitter: false }
		}
	}
};

export default config;
