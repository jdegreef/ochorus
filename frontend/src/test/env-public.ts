/**
 * Test stand-in for SvelteKit's `$app/env/public`: every public variable
 * src/env.ts declares, all unset (an empty API base is same-origin, and no test
 * makes a real network round trip). Mock the module to set one.
 */
export const PUBLIC_API_BASE_URL: string | undefined = '';
export const PUBLIC_APPLE_SIGN_IN: string | undefined = undefined;
export const PUBLIC_CONTACT_EMAIL: string | undefined = undefined;
export const PUBLIC_GOOGLE_CLIENT_ID: string | undefined = undefined;
export const PUBLIC_GOOGLE_IOS_CLIENT_ID: string | undefined = undefined;
export const PUBLIC_PLAUSIBLE_DOMAIN: string | undefined = undefined;
export const PUBLIC_PLAUSIBLE_SRC: string | undefined = undefined;
export const PUBLIC_SENTRY_DSN: string | undefined = undefined;
export const PUBLIC_SENTRY_ENVIRONMENT: string | undefined = undefined;
export const PUBLIC_SITE_URL: string | undefined = undefined;
export const PUBLIC_SUPABASE_ANON_KEY: string | undefined = undefined;
export const PUBLIC_SUPABASE_URL: string | undefined = undefined;
export const PUBLIC_WHATSAPP_CHANNEL_URL: string | undefined = undefined;
