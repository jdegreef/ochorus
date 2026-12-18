import * as staticEnv from '$env/static/public';
import { env } from '$env/dynamic/public';

// Base URL of the Django API. Empty string = same origin (production, where the
// API is served from the same host). In dev, set PUBLIC_API_BASE_URL to the
// local backend (see .env). Read through the namespace, not a named import:
// `$env/static/public` only exports the variables that are set, so a named
// import fails `npm run check` on a fresh clone with no .env.
export const API_BASE_URL =
	(staticEnv as Record<string, string | undefined>).PUBLIC_API_BASE_URL || '';

// Public site origin, used to build absolute canonical / Open Graph / sitemap
// URLs at prerender time. Set PUBLIC_SITE_URL per deployment; falls back to the
// current Render URL (update it when the site moves to ochorus.com).
export const SITE_URL = (env.PUBLIC_SITE_URL || 'https://ochorus-web.onrender.com').replace(
	/\/+$/,
	''
);

// Where readers can reach the ministry. An existing mailbox, not a new one:
// DEPLOYMENT.md §5 warns against touching the MX/TXT records because they carry
// mail for this address. Overridable per deployment so a future forwarding
// address is a config change, not a code change.
// The Google OAuth WEB client ID (public by design): One Tap on the website
// ($lib/oneTap) and the Android app's native Google sign-in ($lib/auth) both
// use it. Empty = no Google sign-in of either kind. render.yaml / app-env/.env
// say where it comes from.
export const GOOGLE_CLIENT_ID = env.PUBLIC_GOOGLE_CLIENT_ID?.trim() || '';

// The iPhone app's own Google OAuth client ID (an "iOS" client for bundle id
// com.ochorus.app, public by design). Google on iOS also needs Sign in with
// Apple on (App Store guideline 4.8; see $lib/auth). Empty = no Google on iOS.
export const GOOGLE_IOS_CLIENT_ID = env.PUBLIC_GOOGLE_IOS_CLIENT_ID?.trim() || '';

// Sign in with Apple in the iPhone app: on only once Supabase's Apple provider
// lists the bundle id (frontend/MOBILE.md, "Sign-in in the app"). Any value but
// "true" keeps it off.
export const APPLE_SIGN_IN = env.PUBLIC_APPLE_SIGN_IN?.trim() === 'true';

export const CONTACT_EMAIL = env.PUBLIC_CONTACT_EMAIL || 'support@ochorus.com';

// The Ochorus WhatsApp channel's public link (https://whatsapp.com/channel/…).
// EMPTY until the founder creates the channel: then set PUBLIC_WHATSAPP_CHANNEL_URL
// on ochorus-web (render.yaml) and redeploy, and a "Follow on WhatsApp" link
// appears on /today and in the footer. Unset, or anything but an https URL,
// shows nothing. The day's post is composed at /crm/whatsapp.
export const WHATSAPP_CHANNEL_URL = /^https:\/\/\S+$/.test(env.PUBLIC_WHATSAPP_CHANNEL_URL ?? '')
	? env.PUBLIC_WHATSAPP_CHANNEL_URL!
	: '';
