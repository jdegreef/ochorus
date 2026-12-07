"""Lifecycle emails — automated, triggered by reader state.

A small ordered registry of steps, each with a due-predicate over a per-profile
context. The sweep (:func:`candidate_profiles` → :func:`send_due`) sends **one**
lifecycle email per reader per run — the earliest unsent step that is due — so
the drip paces itself and an account that somehow missed earlier steps isn't hit
with all of them at once. Every step is send-once (the unique idempotency key).

Sending is kept out of the sign-in request path: the sweep runs from
``manage.py send_lifecycle_emails`` (Phase 1's Render cron), so nothing adds
latency to authentication and a failed send simply retries next pass.

The sequence (all but the welcome are switched off, see ``emails/retired.py``;
day 7's "getting started" is its own sweep, ``emails/getting_started.py``):

* ``welcome``          — on the reader's first sign-in (:func:`send_welcome_soon`),
  with the sweep as the fallback when that send didn't go out.
* ``pick_plan``        — day 2+, only if the reader hasn't started a reading plan.
* ``finish_first_book`` — day 3+, the reader opened a book but hasn't finished one.
* ``classic``          — day 4+.
* ``comeback``         — the reader has been seen but has gone quiet 7+ days.
* ``winback``          — deeper dormancy: quiet 30+ days.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import connections, transaction
from django.utils import timezone

from accounts.models import UserProfile
from reading.models import PlanProgress, ReadingProgress, WorkKind

from .models import (
    EmailKind,
    EmailMessage,
    EmailSubscription,
    SendStatus,
    idempotency_key,
)
from .recipient import verified_email
from .rendering import render_step
from .retired import is_retired
from .sending import deliver

logger = logging.getLogger(__name__)

#: How long the sign-in welcome waits before it reads the profile and sends —
#: long enough for the site to have saved the new reader's language.
WELCOME_DELAY_SECONDS = 30

WELCOME_STEP = "welcome"
PLAN_STEP = "pick_plan"
FIRST_BOOK_STEP = "finish_first_book"
CLASSIC_STEP = "classic"
COMEBACK_STEP = "comeback"
WINBACK_STEP = "winback"

# Day thresholds for the onboarding steps, and the inactivity windows that
# trigger re-engagement. Module constants for now; easy to move to settings.
_PLAN_AFTER_DAYS = 2
_FIRST_BOOK_AFTER_DAYS = 3
_CLASSIC_AFTER_DAYS = 4
_COMEBACK_AFTER_DAYS = 7
_WINBACK_AFTER_DAYS = 30

# Never send a reader two lifecycle emails closer together than this, whatever
# the cron cadence or their account age. Without it, a back-dated account newly
# in the cohort (e.g. the cutoff moved) would get every due step in consecutive
# 15-minute runs; this keeps the drip to at most one email a day.
#
# Public (with ``last_lifecycle_sent_at``) because the gap is an invariant of the
# LIFECYCLE *kind*, not of this drip: every sender of a LIFECYCLE email shares it,
# so a reader never gets a drip step and a behavioural nudge in the same window
# (see emails/series_nudge.py).
MIN_GAP = timedelta(hours=20)


@dataclass(frozen=True)
class StepContext:
    """The facts a step's due-predicate needs, fetched once per profile."""

    age_days: float
    has_plan: bool
    days_since_seen: float | None
    # Started reading at least one book; finished at least one book. Together they
    # spot the reader who opened their first book but hasn't carried one to the
    # end — the finish-your-first-book nudge.
    has_started_book: bool
    has_finished_book: bool


@dataclass(frozen=True)
class LifecycleStep:
    name: str
    due: Callable[[StepContext], bool]


#: Ordered — the sweep sends the first unsent step whose predicate is true.
STEPS: list[LifecycleStep] = [
    # Not at once: the site saves a new reader's language a moment after the
    # profile is created (see send_welcome_soon), so the sweep waits as long.
    LifecycleStep(WELCOME_STEP, lambda c: c.age_days * 86400 >= WELCOME_DELAY_SECONDS),
    LifecycleStep(
        PLAN_STEP, lambda c: c.age_days >= _PLAN_AFTER_DAYS and not c.has_plan
    ),
    # Opened a book but hasn't finished one yet — nudge them back to it before the
    # generic classic recommendation, so the reader with a book already in hand is
    # pointed at *that*, not a new one.
    LifecycleStep(
        FIRST_BOOK_STEP,
        lambda c: c.age_days >= _FIRST_BOOK_AFTER_DAYS
        and c.has_started_book
        and not c.has_finished_book,
    ),
    LifecycleStep(CLASSIC_STEP, lambda c: c.age_days >= _CLASSIC_AFTER_DAYS),
    LifecycleStep(
        COMEBACK_STEP,
        lambda c: c.days_since_seen is not None
        and c.days_since_seen >= _COMEBACK_AFTER_DAYS,
    ),
    # Deep dormancy: a warmer "we've kept your place" a month out. It escalates
    # from comeback (both send once ever), so a reader who drifts all the way to a
    # month gets the gentle 7-day nudge and then this; the 20h gap paces them.
    LifecycleStep(
        WINBACK_STEP,
        lambda c: c.days_since_seen is not None
        and c.days_since_seen >= _WINBACK_AFTER_DAYS,
    ),
]


def welcome_key(profile) -> str:
    return idempotency_key(EmailKind.LIFECYCLE, WELCOME_STEP, profile)


def _build_context(profile, now: datetime) -> StepContext:
    age_days = (now - profile.created_at).total_seconds() / 86400
    last_seen = profile.last_seen_at
    days_since_seen = (
        (now - last_seen).total_seconds() / 86400 if last_seen is not None else None
    )
    # One query answers both: any book row means started; any with a finished_at
    # means finished (and finished implies started, so they're not independent).
    book_finishes = ReadingProgress.objects.filter(
        profile=profile, kind=WorkKind.BOOK
    ).values_list("finished_at", flat=True)
    return StepContext(
        age_days=age_days,
        has_plan=PlanProgress.objects.filter(profile=profile).exists(),
        days_since_seen=days_since_seen,
        has_started_book=bool(book_finishes),
        has_finished_book=any(f is not None for f in book_finishes),
    )


def _sent_steps(profile) -> set[str]:
    return set(
        EmailMessage.objects.filter(
            recipient=profile, kind=EmailKind.LIFECYCLE, status=SendStatus.SENT
        ).values_list("lifecycle_step", flat=True)
    )


#: LIFECYCLE steps the reader asked for at a time of their choosing (a plan's
#: daily reminder). They neither wait for nor take the shared 20h slot: a
#: reminder is due when the reader said, and a daily one would otherwise starve
#: every other lifecycle email.
UNGATED_STEPS = frozenset({"plan_reminder", "plan_paused"})


def last_lifecycle_sent_at(profile):
    return (
        EmailMessage.objects.filter(
            recipient=profile, kind=EmailKind.LIFECYCLE, status=SendStatus.SENT, is_test=False
        )
        .exclude(lifecycle_step__in=UNGATED_STEPS)
        .order_by("-sent_at")
        .values_list("sent_at", flat=True)
        .first()
    )


def due_step(profile, now: datetime) -> LifecycleStep | None:
    """The earliest unsent, switched-on step whose predicate is true for
    ``profile``. Only the welcome is on now (emails/retired.py)."""
    ctx = _build_context(profile, now)
    sent = _sent_steps(profile)
    for step in STEPS:
        if step.name in sent or is_retired(step.name):
            continue
        if step.due(ctx):
            return step
    return None


def _send(profile, subscription, step_name: str) -> EmailMessage | None:
    to_email = verified_email(profile)
    if not to_email:
        return None
    rendered = render_step(step_name, profile, subscription)
    return deliver(
        profile=profile,
        subscription=subscription,
        kind=EmailKind.LIFECYCLE,
        rendered=rendered,
        idempotency_key=idempotency_key(EmailKind.LIFECYCLE, step_name, profile),
        to_email=to_email,
        locale=(profile.locale or "en"),
        lifecycle_step=step_name,
    )


def send_due(profile) -> EmailMessage | None:
    """Send the one lifecycle email this reader is due, if any.

    Returns the message, or ``None`` when the reader is opted out / suppressed,
    has no due step, or has no deliverable address.
    """
    subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
    if not subscription.wants(EmailKind.LIFECYCLE):
        return None
    now = timezone.now()
    last_sent = last_lifecycle_sent_at(profile)
    if last_sent is not None and now - last_sent < MIN_GAP:
        return None
    step = due_step(profile, now)
    if step is None:
        return None
    return _send(profile, subscription, step.name)


def send_welcome(profile) -> EmailMessage | None:
    """Send the welcome step specifically, once. The sign-in path's entry point
    (:func:`send_welcome_soon`); the sweep reaches it via :func:`send_due`."""
    subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
    existing = EmailMessage.objects.filter(idempotency_key=welcome_key(profile)).first()
    if existing and existing.status == SendStatus.SENT:
        return existing
    if not subscription.wants(EmailKind.LIFECYCLE):
        return None
    return _send(profile, subscription, WELCOME_STEP)


def candidate_profiles(cutoff):
    """Profiles in scope for the sweep: accounts created on/after ``cutoff``.

    The cutoff is the rollout cohort gate — it stops a first run from mailing
    the entire back catalogue (onboarding *and* re-engagement). Fully-processed
    profiles stay in the set but cost only a due-step evaluation (which finds
    nothing) — a high-water mark is a fair Phase 2 optimization if the cohort
    grows large.
    """
    return UserProfile.objects.filter(created_at__gte=cutoff).order_by("created_at")


def _send_welcome_by_id(profile_id) -> None:
    """The background half of :func:`send_welcome_soon`. Never raises: a failure
    is logged and the sweep's welcome step sends it on a later pass instead."""
    try:
        profile = UserProfile.objects.filter(pk=profile_id).first()
        if profile is not None:
            send_welcome(profile)
    except Exception:
        logger.exception("welcome email on sign-in failed for profile %s", profile_id)


def _in_background(fn, *args, delay: float = 0) -> None:
    """Run ``fn(*args)`` after ``delay`` seconds on a daemon thread that closes
    its own DB connection.

    The seam tests replace to run inline. Daemon, so a worker restart never
    waits on a send — a send cut off that way is the sweep's to finish.
    """

    def run():
        try:
            fn(*args)
        finally:
            connections.close_all()

    timer = threading.Timer(delay, run)
    timer.name = "welcome-email"
    timer.daemon = True
    timer.start()


def send_welcome_soon(profile) -> None:
    """Send the welcome shortly after a new profile is committed, off the request.

    Called by sign-in when it creates the profile. ``on_commit`` so the thread
    (a different DB connection) can see the row; a thread so the Supabase
    address lookup and the Resend call add no latency to sign-in and can never
    fail it. ``deliver()``'s idempotency key keeps this and the sweep from both
    sending.

    It waits :data:`WELCOME_DELAY_SECONDS` and reads the profile afresh: a new
    profile is created with the default ``locale`` ("en"), and the site saves
    the reader's real language in a follow-up request a moment later
    (``auth.svelte.ts`` pushes a fresh account's prefs), so sending at once
    would greet a Spanish reader in English.
    """
    profile_id = profile.pk
    # robust: inside an atomic block the callback runs at commit, outside the
    # caller's try/except — a thread that can't start must not fail sign-in.
    transaction.on_commit(
        lambda: _in_background(
            _send_welcome_by_id, profile_id, delay=WELCOME_DELAY_SECONDS
        ),
        robust=True,
    )
