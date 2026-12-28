"""The founder's owed chores — setup steps outside the code, in one list.

Each was handed over in a thread ("James owes: ...") and then lived only in
that thread's replies. Listed here, System status shows what is still open.

A chore with ``detect`` is ticked by the site itself: it reads a setting and
answers True (done) or False (not yet). Its state can't be set by hand, so it
can't be ticked early or forgotten once done. One without ``detect`` (a
Cloudflare rule, a Render dashboard click) is ticked by hand, and the tick is an
``AdminAction`` row (``chore.mark``): the latest row for the chore wins, and the
log says who ticked it and when.

Adding a chore is one entry below. Retire one by deleting it once it is done
everywhere it matters; its audit rows stay.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass

from django.conf import settings

from accounts import supabase_admin


@dataclass(frozen=True)
class Chore:
    id: str
    title: str
    why: str
    #: Where it's done or explained (a dashboard, a doc in the repo).
    where: str = ""
    #: True when done, False when not; None means "can't be read here".
    detect: Callable[[], bool] | None = None


def _env(name: str) -> bool:
    return bool(os.getenv(name, "").strip())


CHORES: tuple[Chore, ...] = (
    Chore(
        "cloudflare-ru-rule",
        "Add /ru to the Cloudflare edge rule",
        "Russian can't go live until its pages get the same edge rule as the other languages.",
        "docs/seo-edge-rules.md",
    ),
    Chore(
        "api-guard-enforce",
        "Set the API keys, then switch API_GUARD_MODE to enforce",
        "The API guard has only reported since 23 Nov; until it enforces, anyone can scrape /api/.",
        "docs/api-access.md",
        detect=lambda: settings.API_GUARD_MODE == "enforce",
    ),
    Chore(
        "supabase-confirm-email",
        "Turn on Confirm email in Supabase",
        "Admin access goes by email address: with this off, anyone can sign up as an "
        "address they don't own.",
        "Supabase › Authentication › Sign In / Providers › Email",
        detect=lambda: bool(supabase_admin.confirms_emails()),
    ),
    Chore(
        "build-facts-token",
        "Add BUILD_FACTS_TOKEN on Render (both services)",
        "Without it the build-facts route stays off.",
        "Render › ochorus-api and ochorus-web › Environment",
        detect=lambda: bool(settings.BUILD_FACTS_TOKEN),
    ),
    Chore(
        "deploy-token",
        "Add GITHUB_DEPLOY_TOKEN on Render (actions: write)",
        "Lets Go live pin its rebuild and lets Deploy now start the train.",
        "Render › ochorus-api › Environment",
        detect=lambda: _env("GITHUB_DEPLOY_TOKEN"),
    ),
    Chore(
        "sentry-dsn",
        "Add SENTRY_DSN and PUBLIC_SENTRY_DSN on Render",
        "Errors are not reported anywhere until it is set.",
        "Render › Environment",
        detect=lambda: bool(settings.SENTRY_DSN),
    ),
    Chore(
        "resend",
        "Set up Resend: API key, DNS for news.ochorus.com, Render variables",
        "Email stays off until the key and the public addresses are set.",
        "Resend dashboard, DNS, Render › Environment",
        detect=lambda: bool(
            settings.RESEND_API_KEY
            and settings.API_PUBLIC_URL
            and settings.PUBLIC_SITE_URL
        ),
    ),
    Chore(
        "backup-secrets",
        "Add BACKUP_DATABASE_URL and BACKUP_PASSPHRASE as GitHub secrets",
        "The nightly reader-data backup skips itself until both are set.",
        "GitHub › Settings › Secrets › Actions",
    ),
    Chore(
        "render-blueprint-sync",
        "Run Blueprint Sync on Render",
        "Applies the merged render.yaml changes (HSTS, the cost cuts).",
        "Render › Blueprints",
    ),
    Chore(
        "cloudflare-cache-frame",
        "Add the Cloudflare cache rule and the embed frame rule",
        "From the top-50 bugs list (#11, #29).",
        "Cloudflare › Rules",
    ),
    Chore(
        "one-tap-client-id",
        "Add the Google One Tap client ID",
        "One Tap sign-in stays hidden until it is set.",
        "Render › ochorus-web › Environment",
    ),
    Chore(
        "private-reader-backups",
        "Give the nightly reader backup a private bucket",
        "Until then the encrypted copy is a download anyone can take from GitHub.",
        "DEPLOYMENT.md, Monitoring and backups",
    ),
    Chore(
        "github-security",
        "Turn on GitHub secret scanning, push protection and Dependabot alerts",
        "They are free for a public repository, and catch a leaked key before it is used.",
        "GitHub › Settings › Code security",
    ),
    Chore(
        "render-spend-limit",
        "Check the Render spend limit",
        "From the November bill review.",
        "Render › Billing",
    ),
)

_BY_ID = {c.id: c for c in CHORES}


def by_id(chore_id: str) -> Chore | None:
    return _BY_ID.get(chore_id)


def manual_state() -> dict[str, dict]:
    """The latest hand tick per chore: {id: {"done", "by", "at"}}."""
    from .models import AdminAction

    out: dict[str, dict] = {}
    rows = AdminAction.objects.filter(
        action=AdminAction.Action.CHORE_MARK, target__startswith="chore:"
    ).order_by("-at", "-id")
    for row in rows.values("target", "detail", "actor", "at"):
        cid = row["target"].removeprefix("chore:")
        if cid not in out:
            out[cid] = {
                "done": bool((row["detail"] or {}).get("done")),
                "by": row["actor"],
                "at": row["at"],
            }
    return out


def report() -> list[dict]:
    """Every chore with its state, open ones first."""
    ticks = manual_state()
    out = []
    for c in CHORES:
        if c.detect is not None:
            try:
                done = bool(c.detect())
            except Exception:  # a setting that can't be read is "not yet", never a 500
                done = False
            item = {"done": done, "how": "auto", "by": "", "at": None}
        else:
            tick = ticks.get(c.id) or {"done": False, "by": "", "at": None}
            item = {**tick, "how": "manual"}
        out.append(
            {"id": c.id, "title": c.title, "why": c.why, "where": c.where, **item}
        )
    out.sort(key=lambda r: r["done"])
    return out
