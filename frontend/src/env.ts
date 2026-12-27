import { defineEnvVars } from '@sveltejs/kit/env';

/**
 * Every environment variable the code reads (`$app/env/public`,
 * `$app/env/private`); a name missing here cannot be imported. What each is
 * for is said in .env.example and app-env/.env.
 *
 * All are optional, so a fresh clone with no .env builds and checks. The public
 * ones are `static`: the site is built once per deploy and served from a CDN,
 * so the build's value is the value.
 */
const optional = (value: string | undefined) => value;
const publicVar = { public: true, static: true, schema: optional } as const;
const buildVar = { schema: optional } as const;

export const variables = defineEnvVars({
	PUBLIC_API_BASE_URL: publicVar,
	PUBLIC_APPLE_SIGN_IN: publicVar,
	PUBLIC_CONTACT_EMAIL: publicVar,
	PUBLIC_GOOGLE_CLIENT_ID: publicVar,
	PUBLIC_GOOGLE_IOS_CLIENT_ID: publicVar,
	PUBLIC_PLAUSIBLE_DOMAIN: publicVar,
	PUBLIC_PLAUSIBLE_SRC: publicVar,
	PUBLIC_SENTRY_DSN: publicVar,
	PUBLIC_SENTRY_ENVIRONMENT: publicVar,
	PUBLIC_SITE_URL: publicVar,
	PUBLIC_SUPABASE_ANON_KEY: publicVar,
	PUBLIC_SUPABASE_URL: publicVar,
	PUBLIC_WHATSAPP_CHANNEL_URL: publicVar,
	// Private, read by the build alone (src/hooks.server.ts).
	OCHORUS_API_KEY: buildVar,
	OCHORUS_BUILD_API: buildVar,
	OCHORUS_BUILD_API_PORT: buildVar
});
