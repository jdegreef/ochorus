"""
Django settings for Ochorus — a free reader for public-domain Christian classics.

Configuration is driven by environment variables (loaded from a local .env file
in development). See .env.example for the full list. Patterns here mirror the
Take Root backend so the two projects stay operationally consistent.
"""

import os
import sys
import tempfile
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

from common.env import origin_url

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


# --- Core ---------------------------------------------------------------------

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-dev-only-change-me-ochorus-^0iz7_g&x+_b8*q*bcvmr",
)

DEBUG = env_bool("DJANGO_DEBUG", False)

ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]

_external_host = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if _external_host:
    ALLOWED_HOSTS.append(_external_host)


# --- Applications -------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    # Needed for SearchVectorField (library.fts); harmless under SQLite dev.
    "django.contrib.postgres",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "corsheaders",
    # Local apps
    "accounts",
    "emails",
    "feedback",
    "library",
    "reading",
]

MIDDLEWARE = [
    # Outermost, so its measurement covers every other layer (config/memory.py).
    "config.memory.MemoryLogMiddleware",
    # Tags the request, its log lines and its Sentry event with one id
    # (config/request_id.py), and returns it as X-Request-ID.
    "config.request_id.RequestIdMiddleware",
    # Times each /api/admin/ request (Server-Timing header, slow-request log,
    # per-endpoint totals on the System status page; config/timing.py).
    "config.timing.AdminTimingMiddleware",
    "django.middleware.security.SecurityMiddleware",
    # Gzip the API's JSON (not the admin's; config/compression.py says why).
    # Outside every layer that writes the body, so it sees the final bytes;
    # WhiteNoise's files arrive already compressed and are passed through.
    "config.compression.ApiGZipMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",  # must come before CommonMiddleware
    # Counts /api/ callers by client family and caps each address's rate
    # (common/traffic.py). After CORS so a 429 is readable; before the guard so
    # the census counts what the guard refuses too.
    "common.traffic.TrafficMiddleware",
    # After CORS, so a refusal still carries the headers a browser needs to read
    # it. Keeps /api/ for Ochorus's own clients (common/api_guard.py).
    "common.api_guard.ApiGuardMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Database -----------------------------------------------------------------
# Set DATABASE_URL to the Supabase Postgres connection string in production.
# Until then, fall back to local SQLite so the skeleton runs with no services.

DATABASE_URL = os.getenv("DATABASE_URL", "")

if DATABASE_URL:
    DATABASES = {
        # conn_health_checks: a pooled connection the pooler (or a Supabase
        # restart) has dropped is retried once instead of failing the request
        # that drew it — the 500 burst after every database maintenance window.
        "default": dj_database_url.parse(
            DATABASE_URL, conn_max_age=600, conn_health_checks=True
        ),
    }
    # statement_timeout for the web process (config/db_session.py says why
    # only there).
    from config import db_session as _db_session

    _db_session.install()
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# models.W038: "SQLite does not support deferrable unique constraints."
# `Book`'s one-volume-per-language constraint is DEFERRED so a series can be
# renumbered inside one seed transaction (see the model). Postgres — CI and
# prod — builds it and never raises this; SQLite, the local dev fallback, simply
# skips the constraint and warned about it on every manage.py command. The
# fixture gate (tests_fixture.SeriesMembershipTests) holds the same rule there.
SILENCED_SYSTEM_CHECKS = ["models.W038"]


# --- Auth / passwords ---------------------------------------------------------
# Auth is handled by Supabase (see accounts/authentication.py). Django's own
# password validators only apply to local admin/superuser accounts.

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]


# --- DRF ----------------------------------------------------------------------
# The library (book content) is public, so the default permission is AllowAny.
# Endpoints that touch a user's own data (reading progress, later) opt in to
# IsAuthenticated explicitly.

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "accounts.authentication.SupabaseJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    # DRF's three defaults, with JSON through the parser that drops characters
    # Postgres can't store (common/parsers.py).
    "DEFAULT_PARSER_CLASSES": [
        "common.parsers.CleanJSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    # JSON only in production. The browsable API renders an interactive HTML
    # console over every endpoint — enumerating fields and drawing write forms
    # for the admin ones — on an origin whose entire job is to serve JSON to a
    # separate SPA. Nothing consumes the HTML, so in production it is pure
    # attack surface (and an HTML-rendering sink on the API origin). Kept in
    # DEBUG, where clicking through endpoints by hand is genuinely useful.
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        *(["rest_framework.renderers.BrowsableAPIRenderer"] if DEBUG else []),
    ],
    "EXCEPTION_HANDLER": "common.exception_handler.detail_exception_handler",
    # No DEFAULT_PAGINATION_CLASS, deliberately. The shelves are a WHOLE-SET
    # contract, not a convenience: the reader filters, facets and sorts them
    # client-side, and the static build prerenders from them — so a page-1
    # response wouldn't shorten a list, it would silently drop books from the
    # shelf and pages from the sitemap. The sets are also small and bounded by
    # editorial effort (one row per work per language), not by user input.
    # Search, the one endpoint whose result set ISN'T bounded that way, pages
    # explicitly via ?type=&offset= (library.views.SearchView).
    # If a shelf ever does outgrow one response, page it there and update the
    # frontend's helper — don't switch the default on, which would change the
    # shape of every list at once from a bare array to {count, results}.
    #
    # Only the endpoints that opt in are throttled — a global anon rate would
    # cap search-as-you-type, which is a legitimate burst. Generous enough that a
    # reader opening several results per search never notices, low enough that
    # the one unauthenticated WRITE endpoint can't be used to grow a table.
    # Backed by the "throttle" local-memory cache (see CACHES), so the limit is
    # per worker and approximate: a bound, not an access control.
    "DEFAULT_THROTTLE_RATES": {
        "search-click": "60/min",
        # Sign-up prompt seen/started counters (accounts.views.PromptEventView).
        # Signed-out readers are keyed by address, and a church, school or
        # campus can put a room of them behind one; each sends a few per page.
        # So this is sized for a busy shared network, while still bounding a
        # script trying to skew a prompt's numbers.
        "prompt-event": "300/min",
        # Sign in with Apple revoke (accounts.views.AppleRevokeView): needed
        # once per deleted Apple account, and each call reaches Apple twice.
        "apple-revoke": "10/hour",
        # Search is a read that writes: every unscoped query logs a row, and a
        # miss runs the fuzzy-suggestion scan. Sized far above a reader (the
        # page debounces at 250ms, so even continuous typing settles well below
        # this) and far below a script that wants to grow the query log.
        "search": "120/min",
        # Per-account cap on reading-state writes (progress, marks, favorites,
        # activity, plan progress, and the sign-in merge). Generous — a reader
        # highlighting or scrolling fast never approaches it — but finite, so a
        # scripted account can't amplify sync into unbounded writes. A bound, not
        # access control: per-worker local-memory cache, keyed by user id.
        "reading": "240/min",
        # Reads of reading state (one per chapter open, for "continue on your
        # other device"): their own budget, so they never eat into the writes' —
        # and still a ceiling.
        "reading-read": "600/min",
        # Resolves a batch of saved-quote slugs to cards (QuoteResolveView). The
        # batch is capped at 200, but the call is a public POST that joins four
        # tables — so it gets a ceiling for parity with the other public
        # endpoints. Sized well above a reader (the shelf resolves once per load).
        "quote-resolve": "120/min",
        # A quote's source paragraph (QuoteContextView): one chapter parse each,
        # cached per quote. Far above a reader opening cards.
        "quote-context": "60/min",
        # A glossary word's example passages (WordPassagesView): up to a dozen
        # chapter parses for an uncached word, then a day in the cache. The web
        # build asks once per glossary page (~120), so this is the build's
        # ceiling, not a reader's.
        "word-passages": "300/min",
        # A signed-in reader filing feedback (FeedbackView). Occasional by
        # nature — a handful a day at most — so this only catches a script
        # flooding the queue, never a genuine submitter. Per account.
        "feedback": "20/hour",
        # Whole-book downloads (BookEpubView): each builds an entire book.
        "book-download": "30/min",
        # Chapter batches (ChapterBatchView): up to 25 serialized chapters each,
        # fetched by the web build's prerender crawl. See the view.
        "chapter-batch": "600/min",
    },
    # Exactly one proxy (Render's) sits in front of the app, so the client
    # address is the LAST entry in X-Forwarded-For. Without this, DRF keys
    # throttles on the whole header — which the client writes, so anyone could
    # mint an unlimited supply of fresh buckets by varying it.
    "NUM_PROXIES": 1,
}


# --- Supabase -----------------------------------------------------------------

# Normalized to the project origin: the auth layer appends the JWKS path to
# this, so a pasted REST/auth path (…/rest/v1) would otherwise break token
# validation. See common.env.origin_url.
SUPABASE_URL = origin_url(os.getenv("SUPABASE_URL", ""))
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET", "")
SUPABASE_JWT_AUDIENCE = os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated")
# The `iss` every token must carry. Left empty, the auth layer derives it from
# SUPABASE_URL as "<origin>/auth/v1", which is what Supabase stamps. Set this
# only for a self-hosted GoTrue whose issuer is not the project origin — it is
# the escape hatch for a derived value being wrong, which would otherwise
# resolve every authenticated request to anonymous.
SUPABASE_JWT_ISSUER = os.getenv("SUPABASE_JWT_ISSUER", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

# Sign in with Apple (the iPhone app): only for revoking the app's access when
# a reader deletes their account (accounts.apple). From Apple Developer: the
# Team ID, a Sign in with Apple key's ID and its .p8 contents (a secret), and
# the app's bundle id. Any empty = no revoke; deletion still works.
APPLE_TEAM_ID = os.getenv("APPLE_TEAM_ID", "")
APPLE_KEY_ID = os.getenv("APPLE_KEY_ID", "")
APPLE_PRIVATE_KEY = os.getenv("APPLE_PRIVATE_KEY", "")
APPLE_CLIENT_ID = os.getenv("APPLE_CLIENT_ID", "com.ochorus.app")


# --- Admin dashboard ----------------------------------------------------------
# Emails allowed to view the /admin content dashboard and call /api/admin/*.
# There is no is_staff concept (auth is Supabase-only), so admin access is an
# email allowlist. Comma-separated; defaults to the project owner so the
# dashboard works out of the box on deploy. Under DEBUG the check is bypassed
# (see accounts.permissions.is_admin_user).
ADMIN_EMAILS = {
    e.strip().lower()
    for e in os.getenv("ADMIN_EMAILS", "james.degreef@gmail.com").split(",")
    if e.strip()
}

# The nightly content audit (library/content_audit.py) runs once per UTC day at
# or after this hour, from the existing 15-minute email cron. An integrity check
# that rose since the previous nightly scan emails ADMIN_EMAILS.
AUDIT_SCAN_HOUR_UTC = min(23, max(0, int(os.getenv("AUDIT_SCAN_HOUR_UTC", "3") or 3)))

# Translation job queue (admin "Translate" buttons → GitHub issues; see
# library/admin_views/jobs.py). A repo-scoped token that can read/create issues.
# Deliberately NOT an Anthropic credential — prod never holds one; the queued
# jobs are processed by Claude Code worker sessions off-server.
GITHUB_TRANSLATION_TOKEN = os.getenv("GITHUB_TRANSLATION_TOKEN", "")

# Render deploy hook for the WEB service (Render dashboard → ochorus-web →
# Settings → Deploy Hook). Taking a language live has to trigger a rebuild: the
# reader is a prerendered static site, so a status change in the database alone
# changes nothing a reader can see.
#
# Opt-in, like SENTRY_DSN: unset means the go-live action still records the
# launch and tells you plainly that no deploy was fired, rather than pretending
# it shipped. A secret, so it lives in the environment and never in the repo.
RENDER_WEB_DEPLOY_HOOK = os.getenv("RENDER_WEB_DEPLOY_HOOK", "").strip()

# The commit this API instance is serving, surfaced on /api/health/.
#
# The reader is a STATIC site prerendered against this API, and a content commit
# deploys both services at once — so the web build can start while the API is
# still serving the previous release and bake the old content into pages whose
# whole purpose was to show the new content. Publishing the commit here is what
# lets the web build wait for the API to catch up before it prerenders
# (frontend/scripts/await-api-release.mjs).
#
# Render sets RENDER_GIT_COMMIT in every service; unset (local, CI) simply means
# the check has nothing to compare and skips, which is the right default for
# environments where the two aren't deploying together.
RELEASE_COMMIT = os.getenv("RENDER_GIT_COMMIT", "").strip()

# True once deploys go out through the deploy train (render.yaml), which keeps
# every service on one commit. library/golive.py pins its web rebuild to
# RELEASE_COMMIT only then.
DEPLOY_TRAIN = os.getenv("DEPLOY_TRAIN", "").strip().lower() == "true"

# Under the train, golive pins that rebuild by dispatching the "Rebuild reader"
# workflow (.github/workflows/rebuild-reader.yml), because Render 500s on a
# deploy hook carrying `ref=<sha>`. The token needs only `actions: write` on
# this repo. Unset falls back to the translation-queue token, so granting that
# token `actions: write` is enough. A token that can't dispatch falls back to
# the unpinned hook, and golive says so in its report.
GITHUB_DEPLOY_TOKEN = os.getenv("GITHUB_DEPLOY_TOKEN", "").strip() or GITHUB_TRANSLATION_TOKEN

# Public origin of the READER (e.g. https://ochorus.com), used to confirm after a
# deploy that a newly live locale actually appears in the built sitemap. Optional:
# without it the post-deploy check reports "unknown" instead of guessing.
PUBLIC_SITE_URL = os.getenv("PUBLIC_SITE_URL", "").strip().rstrip("/")
GITHUB_TRANSLATION_REPO = os.getenv("GITHUB_TRANSLATION_REPO", "jdegreef/ochorus")


# --- Email programme (Resend) -------------------------------------------------
# Ochorus sends welcome/onboarding, showcase, and update emails through Resend
# and mirrors every open/click/bounce into its own tables (the `emails` app).
#
# EMAIL_ENABLED is the master switch: OFF by default so nothing leaves a dev box
# or CI. Turn it on in production once the sending domain is verified — with it
# off, the pipeline runs and records sends as "skipped" without contacting
# Resend. RESEND_API_KEY and RESEND_WEBHOOK_SECRET are secrets (env only).
EMAIL_ENABLED = env_bool("EMAIL_ENABLED", False)
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
RESEND_WEBHOOK_SECRET = os.getenv("RESEND_WEBHOOK_SECRET", "").strip()
# The From line on outgoing mail, e.g. "Ochorus <hello@news.ochorus.com>". Send
# from a subdomain with DKIM/SPF/DMARC so the root domain's reputation is safe.
EMAIL_FROM = os.getenv("EMAIL_FROM", "Ochorus <hello@news.ochorus.com>").strip()
# This API's own public origin — where unsubscribe/webhook links point. Derived
# from the Render external hostname when unset (production sets that for free).
API_PUBLIC_URL = os.getenv("API_PUBLIC_URL", "").strip().rstrip("/") or (
    f"https://{_external_host}" if _external_host else ""
)
# Optional cutoff (ISO datetime): the welcome sweep only mails accounts created
# on/after it, so a first run never blasts the back catalogue. Unset ⇒ a short
# recent window (see emails/management/commands/send_welcome_emails.py).
EMAIL_WELCOME_START = os.getenv("EMAIL_WELCOME_START", "").strip()
# Finish-the-series nudges consider readers who finished a book within this many
# days (the scan window; idempotency decides who's actually new). Keeps a first
# run from nudging the whole back catalogue. A malformed value falls back rather
# than crashing boot — this is on the API process, not just the cron.
try:
    EMAIL_SERIES_LOOKBACK_DAYS = int(os.getenv("EMAIL_SERIES_LOOKBACK_DAYS", "30"))
except ValueError:
    EMAIL_SERIES_LOOKBACK_DAYS = 30
# Same idea for milestone cards: only readers who finished a book within this
# window are scanned (idempotency decides who's actually crossed a new milestone).
try:
    EMAIL_MILESTONE_LOOKBACK_DAYS = int(os.getenv("EMAIL_MILESTONE_LOOKBACK_DAYS", "30"))
except ValueError:
    EMAIL_MILESTONE_LOOKBACK_DAYS = 30
# Review-mode safety net: when NON-EMPTY, the ONLY addresses that receive mail
# are the ones listed here — every other recipient is recorded as "skipped",
# whatever the send path (welcome drip, broadcast, or a test). Lets you turn
# sending on and review real emails to yourself with zero risk of a reader
# getting one, even by a mis-click. Comma-separated; an entry beginning with "@"
# matches a whole domain (e.g. "@ochorus.com"). Clear it to truly go live.
EMAIL_ALLOWLIST = {
    e.strip().lower()
    for e in os.getenv("EMAIL_ALLOWLIST", "").split(",")
    if e.strip()
}
# The email languages that get the automated emails, comma-separated (e.g.
# "en,es"), or "*" for every language. Unset or empty = English only, so a
# forgotten setting can't open every language. See emails/sending.py
# ``open_languages``.
EMAIL_LANGUAGES = {
    code.strip().lower()
    for code in os.getenv("EMAIL_LANGUAGES", "").split(",")
    if code.strip()
}
# Broadcast send pacing (emails/broadcasts.py). A broadcast is sent by the email
# cron in batches, at most EMAIL_SEND_RATE emails per second (Resend's default
# account limit is 2/s; raise it with the plan), and for at most
# EMAIL_SEND_BUDGET_SECONDS per cron run, so a run always finishes before the
# next one (every 15 minutes) starts. A big send simply continues next run.
EMAIL_SEND_RATE = float(os.getenv("EMAIL_SEND_RATE", "2") or 2)
EMAIL_SEND_BUDGET_SECONDS = int(os.getenv("EMAIL_SEND_BUDGET_SECONDS", "720") or 720)
# The deliverability guardrail: a broadcast pauses itself when its bounce or
# spam-complaint rate crosses these (once at least EMAIL_GUARDRAIL_MIN_SENT have
# gone out, so three early bounces can't trip it). Gmail and Yahoo throttle
# senders whose complaint rate passes 0.3%; a bounce rate over ~5% points at a
# bad list. An admin can resume past it deliberately.
EMAIL_GUARDRAIL_BOUNCE_RATE = float(os.getenv("EMAIL_GUARDRAIL_BOUNCE_RATE", "0.05") or 0.05)
EMAIL_GUARDRAIL_COMPLAINT_RATE = float(
    os.getenv("EMAIL_GUARDRAIL_COMPLAINT_RATE", "0.003") or 0.003
)
EMAIL_GUARDRAIL_MIN_SENT = int(os.getenv("EMAIL_GUARDRAIL_MIN_SENT", "100") or 100)


# --- CORS ---------------------------------------------------------------------

CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        # Local dev: Vite's dev default (5173), the launch.json port (5180), and
        # Vite's PREVIEW default (4173) — the port `npm run preview` and the
        # Playwright smoke suite serve the built site on. Without 4173 a locally
        # previewed build silently can't reach the API (every fetch is blocked by
        # CORS, so shelves and search come up empty). Production overrides this
        # whole list via the env var, so these are dev/CI only.
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5180,http://127.0.0.1:5180,"
        "http://localhost:4173,http://127.0.0.1:4173",
    ).split(",")
    if o.strip()
]

# The native app (iOS + Android, Capacitor — frontend/MOBILE.md) serves the
# reader from inside the app, so its requests come from these fixed origins on
# every phone: iOS's custom scheme and Android's local https host. Always
# allowed, NOT left to the env var above — every installed copy of the app
# depends on them, and production's override would otherwise drop them. Safe to
# allow: the API authenticates by Bearer token, never by cookie, so an origin
# here grants a page nothing it couldn't already do with a token it holds.
NATIVE_APP_ORIGINS = ["capacitor://localhost", "https://localhost"]
CORS_ALLOWED_ORIGINS += [o for o in NATIVE_APP_ORIGINS if o not in CORS_ALLOWED_ORIGINS]

CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")
    if o.strip()
]


# --- API guard (common/api_guard.py) ------------------------------------------
# Keeps /api/ for Ochorus's own clients: a browser page from one of the CORS
# origins above, the phone apps, or a server sending X-Ochorus-Key (the web
# build). "off" | "report" (log what would be refused) | "enforce" (403).
# Production defaults to "report": the build sends its key only once
# OCHORUS_API_KEY is set on ochorus-web, so enforcing first would fail its
# prerender. docs/api-access.md has the switch-over steps.
_API_GUARD_DEFAULT = (
    "off" if DEBUG or (len(sys.argv) > 1 and sys.argv[1] == "test") else "report"
)
API_GUARD_MODE = os.getenv("API_GUARD_MODE", _API_GUARD_DEFAULT).strip().lower()
if API_GUARD_MODE not in {"off", "report", "enforce"}:
    raise ImproperlyConfigured(
        f"API_GUARD_MODE must be off, report or enforce, not {API_GUARD_MODE!r}"
    )
# Comma-separated, so a key can be rotated: add the new one, move the callers,
# drop the old one. Each should be long and random (`openssl rand -hex 32`).
# The shared secret for GET /api/build-facts/ (library/build_facts_view.py), the
# same value as OCHORUS_BUILD_FACTS_TOKEN on ochorus-web. Unset → that route 404s.
BUILD_FACTS_TOKEN = os.getenv("BUILD_FACTS_TOKEN", "").strip()

API_SERVICE_KEYS = [
    k.strip() for k in os.getenv("API_SERVICE_KEYS", "").split(",") if k.strip()
]

# Per-address cap on /api/ (common/traffic.py): requests per minute, 0 = off.
# Follows API_GUARD_MODE (report logs, enforce answers 429). Sized well above a
# church or school Wi-Fi with a room of readers behind one address; a mobile
# carrier's NAT can put far more behind one, so check the "rate cap would
# refuse" lines during the report phase before enforcing (docs/bot-traffic.md).
API_RATE_LIMIT = int(os.getenv("API_RATE_LIMIT", "600") or 0)
if API_RATE_LIMIT < 0:
    raise ImproperlyConfigured(
        f"API_RATE_LIMIT must be 0 (off) or a positive number, not {API_RATE_LIMIT}"
    )

# The crawler lane (common/traffic.py): at most this many requests from
# unverified bots, scripts and unknown clients run at once; one more answers
# 503 + Retry-After at once instead of taking a worker thread from readers and
# from verified Googlebot/Bingbot. gunicorn runs 4 threads, so 2 keeps at least
# half of them for the requests that matter. 0 = off. Not tied to
# API_GUARD_MODE: it never touches a browser, a verified crawler or a keyed
# caller, so there is nothing to watch for first.
CRAWLER_LANE_BULK_SLOTS = int(os.getenv("CRAWLER_LANE_BULK_SLOTS", "2") or 0)
if CRAWLER_LANE_BULK_SLOTS < 0:
    raise ImproperlyConfigured("CRAWLER_LANE_BULK_SLOTS must be 0 (off) or more")
# Refresh Google's and Bing's published crawler ranges once a day
# (common/crawlers.py). Off in tests and DEBUG, which use the bundled snapshot.
CRAWLER_RANGES_REFRESH = not (DEBUG or (len(sys.argv) > 1 and sys.argv[1] == "test"))


# --- Internationalization -----------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# --- Static files -------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Throttle counters live in their own cache, separate from anything else that
# caches. Two reasons, and the second is why it is not just tidiness:
#
#  * A throttle bucket is not application data — flushing one must never mean
#    flushing the other, in either direction.
#  * Under `manage.py test` this alias is a DUMMY cache, so throttle state
#    cannot leak between tests. It otherwise does: the anonymous search throttle
#    keys on the client address, every test request comes from 127.0.0.1, and
#    DRF's history is process-global — so the suite's ~90 search requests all
#    land in ONE 60-second bucket and unrelated tests start 429ing as soon as
#    someone adds a few more. The two tests that assert enforcement patch a real
#    cache back in, so the behaviour is still proven, just not ambient.
_TESTING = len(sys.argv) > 1 and sys.argv[1] == "test"

# The merged search runs its list and its per-type counts at once, each on its
# own database connection (library.views._side_by_side): about half the wait
# on a cold query. Off under test, where a second connection can't see the
# rows a TestCase wrote inside its open transaction.
SEARCH_PARALLEL = not _TESTING

# With more than one worker process, counters in process memory would let a
# caller through once per worker, so the workers share them on disk.
_SHARED_THROTTLE = int(os.getenv("WEB_CONCURRENCY", "1") or 1) > 1

CACHES = {
    # Dummy under test, for the same reason as "throttle" below: LocMemCache
    # lives for the whole process, so one test's memoised value is served to the
    # next one and the failure looks like the endpoint returning nothing. Two
    # existing tests broke exactly that way the moment anything started using
    # this cache. A test that wants to exercise caching should opt in with
    # override_settings rather than every other test having to remember to
    # clear it.
    "default": {
        "BACKEND": (
            "django.core.cache.backends.dummy.DummyCache"
            if _TESTING
            else "django.core.cache.backends.locmem.LocMemCache"
        )
    },
    "throttle": {
        "BACKEND": (
            "django.core.cache.backends.dummy.DummyCache"
            if _TESTING
            else "django.core.cache.backends.filebased.FileBasedCache"
            if _SHARED_THROTTLE
            else "django.core.cache.backends.locmem.LocMemCache"
        ),
        "LOCATION": (
            os.path.join(tempfile.gettempdir(), "ochorus-throttle")
            if _SHARED_THROTTLE
            else "throttle"
        ),
    },
    # Rendered bodies of the big public lists (library.http_cache
    # ``response_cache`` views), keyed on the content version. File-based so
    # they outlive a worker recycle: the worker restarts every ~500 requests,
    # and each fresh one used to rebuild the lists from rows. On the
    # instance's own disk, so a deploy starts empty; entries are bytes, never
    # loaded into memory until served. Stale keys simply stop being asked for.
    "responses": {
        "BACKEND": (
            "django.core.cache.backends.dummy.DummyCache"
            if _TESTING
            else "django.core.cache.backends.filebased.FileBasedCache"
        ),
        "LOCATION": os.getenv(
            "RESPONSE_CACHE_DIR",
            os.path.join(tempfile.gettempdir(), "ochorus-response-cache"),
        ),
        "TIMEOUT": 7 * 24 * 3600,
        "OPTIONS": {"MAX_ENTRIES": 3000},
    },
    # Per-item bodies (``response_cache_alias = DETAIL_RESPONSE_CACHE``): one
    # book detail per edition, ~17 KB each, so ~10,000 entries and ~200 MB at
    # most. Apart from "responses" so a crawl over every edition culls only
    # other details, never the lists.
    "responses_detail": {
        "BACKEND": (
            "django.core.cache.backends.dummy.DummyCache"
            if _TESTING
            else "django.core.cache.backends.filebased.FileBasedCache"
        ),
        "LOCATION": os.getenv(
            "DETAIL_RESPONSE_CACHE_DIR",
            os.path.join(tempfile.gettempdir(), "ochorus-detail-cache"),
        ),
        "TIMEOUT": 7 * 24 * 3600,
        "OPTIONS": {"MAX_ENTRIES": 15000},
    },
    # The admin's own memo (library.admin_cache): the dashboard stats, the
    # content audit's full-library scan and the GitHub job-queue reads. On disk
    # rather than in "default" because the one gunicorn worker recycles every
    # ~500 requests (Dockerfile), and each fresh worker used to start the admin
    # cold: a ~10-query stats rebuild, a full chapter scan, a paginated GitHub
    # read with a 15 s timeout per page. Disk outlives the recycle (a deploy
    # still starts it empty), and an entry costs no resident memory between
    # reads. Every entry carries its own timeout; this is only the fallback.
    "admin": {
        "BACKEND": (
            "django.core.cache.backends.dummy.DummyCache"
            if _TESTING
            else "django.core.cache.backends.filebased.FileBasedCache"
        ),
        "LOCATION": os.getenv(
            "ADMIN_CACHE_DIR",
            os.path.join(tempfile.gettempdir(), "ochorus-admin-cache"),
        ),
        "TIMEOUT": 3600,
        "OPTIONS": {"MAX_ENTRIES": 300},
    },
    # Memoised search responses (library.search.memoized). Their own alias so a
    # burst of distinct queries evicts other searches, not the shelves and
    # rosters sharing "default" (LocMemCache culls at MAX_ENTRIES). An entry is
    # one response, ~20 KB at most, so this bounds it near 10 MB per worker.
    "search": {
        "BACKEND": (
            "django.core.cache.backends.dummy.DummyCache"
            if _TESTING
            else "django.core.cache.backends.locmem.LocMemCache"
        ),
        "LOCATION": "search",
        "OPTIONS": {"MAX_ENTRIES": 500},
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Required-config fail-fast + production hardening -------------------------
# Applied only in real deployments (DEBUG off). Skipped for commands that
# legitimately run without the production runtime config.

# content_version is here for the same reason collectstatic is: the image build
# runs it (Dockerfile) to bake the content digest, long before DATABASE_URL or
# SUPABASE_URL exist. It reads files and touches neither. build_bible_store is
# the same: the Dockerfile bakes the on-disk Bible store from bundled files.
_NO_CONFIG_COMMANDS = {
    "test",
    "collectstatic",
    "makemigrations",
    "content_version",
    "build_bible_store",
}
_skip_config_checks = len(sys.argv) > 1 and sys.argv[1] in _NO_CONFIG_COMMANDS

if not DEBUG and not _skip_config_checks:
    from django.core.exceptions import ImproperlyConfigured

    from common.settings_check import missing_required_config

    _missing = missing_required_config(
        secret_key=SECRET_KEY,
        database_url=DATABASE_URL,
        supabase_url=SUPABASE_URL,
    )
    if _missing:
        raise ImproperlyConfigured(
            "Refusing to start without required configuration: "
            + "; ".join(_missing)
            + ". (Set DJANGO_DEBUG=true for local development.)"
        )

    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30  # 30 days
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True


# --- Error monitoring (Sentry) ------------------------------------------------
# Opt-in: does nothing until SENTRY_DSN is set, so local dev and unconfigured
# deploys are unaffected. Set SENTRY_DSN in the Render dashboard to turn it on.
SENTRY_DSN = os.getenv("SENTRY_DSN", "").strip()
if SENTRY_DSN:
    import sentry_sdk

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=os.getenv("SENTRY_ENVIRONMENT", "production" if not DEBUG else "development"),
        # WHICH deploy an error came from. Without it every report is attributed
        # to one undifferentiated "production", so a regression cannot be traced
        # to the release that introduced it — the first question anyone asks.
        # RELEASE_COMMIT is already read above for the API/web release-sync
        # check; this is the same value, doing a second job. Empty (local, CI)
        # sends no release rather than a wrong one.
        release=RELEASE_COMMIT or None,
        # 2% of requests traced by default: enough to see which endpoints are
        # slow, well inside Sentry's free quota at Ochorus's traffic. "0" in the
        # environment turns tracing off.
        traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.02")),
        send_default_pii=False,
    )


# --- Logging --------------------------------------------------------------------
# One line per record on stdout (Render keeps stdout), each carrying the
# request id (config/request_id.py) so a 500 in the log can be matched to its
# Sentry event and to the X-Request-ID the client saw.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_id": {"()": "config.request_id.RequestIdFilter"}},
    "formatters": {
        "line": {"format": "%(levelname)s [%(request_id)s] %(name)s: %(message)s"},
    },
    "handlers": {
        "stdout": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "filters": ["request_id"],
            "formatter": "line",
        },
    },
    # WARNING by default, as before this block (Python's last-resort handler
    # printed WARNING and up); LOG_LEVEL=INFO in the environment widens it.
    "root": {"handlers": ["stdout"], "level": os.getenv("LOG_LEVEL", "WARNING")},
    "loggers": {
        # 4xx/5xx are recorded; per-query DEBUG chatter stays off unless asked.
        "django.request": {"level": "WARNING"},
        "django.db.backends": {"level": os.getenv("DB_LOG_LEVEL", "WARNING")},
        # The API's traffic census (common/traffic.py): one INFO line per few
        # hundred requests, the only record of who calls the API.
        "ochorus.traffic": {"level": "WARNING" if _TESTING else "INFO"},
    },
}
