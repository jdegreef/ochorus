"""Getting started — one email on day 7 after sign-up.

It replaces the old day 2-4 drip (emails/retired.py) with a single nudge whose
words depend on where the reader is:

* hasn't started a book or a plan → "pick one" (the ``pick_plan`` copy);
* started a book but finished none → "finish it" (the ``finish_first_book``
  copy).

Anyone else gets nothing: a reader with a plan but no book has plan reminders,
and one who already finished a book is on their way. The words are the existing
copy of those two steps, already in every email language; the message records
which one went (``lifecycle_step``), and one idempotency key covers both, so a
reader gets at most one getting-started email ever.

The scheduled run looks only at readers who signed up between :data:`AFTER` and
``AFTER + WINDOW`` ago — an indexed range on ``created_at``, so a run with
nobody due costs one small query. The two-day window lets a missed day of runs
still catch everyone. It is a LIFECYCLE email: onboarding stream, the shared
20h gap.

:func:`settled` is for the weekly recap (step 3b): no recap until a reader's
getting-started email has gone out, or their window has passed without one.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from django.utils import timezone

from accounts.models import UserProfile
from reading.models import PlanProgress, ReadingProgress, WorkKind

from .models import EmailKind, EmailMessage, SendStatus, idempotency_key
from .recipient import verified_email
from .rendering import email_language, render_step
from .sending import deliver
from .sweeps import eligible_subscription

#: The idempotency discriminator: one getting-started email per reader, ever.
GETTING_STARTED = "getting_started"
#: The two versions, by the copy they send (emails/copy.py LIFECYCLE keys).
PICK_ONE = "pick_plan"
FINISH_IT = "finish_first_book"
VARIANTS = (PICK_ONE, FINISH_IT)

#: Sent this long after sign-up...
AFTER = timedelta(days=7)
#: ...by a run within this long after that.
WINDOW = timedelta(days=2)


def candidates(now: datetime | None = None):
    """Readers who signed up between AFTER and AFTER + WINDOW ago."""
    now = now or timezone.now()
    return UserProfile.objects.filter(
        created_at__lte=now - AFTER, created_at__gt=now - AFTER - WINDOW
    ).order_by("created_at")


def variant(profile) -> str | None:
    """Which version ``profile`` gets, or ``None`` if neither fits."""
    book_finishes = list(
        ReadingProgress.objects.filter(profile=profile, kind=WorkKind.BOOK).values_list(
            "finished_at", flat=True
        )
    )
    if not book_finishes:
        has_plan = PlanProgress.objects.filter(profile=profile).exists()
        return None if has_plan else PICK_ONE
    if all(f is None for f in book_finishes):
        return FINISH_IT
    return None


def _key(profile) -> str:
    return idempotency_key(EmailKind.LIFECYCLE, GETTING_STARTED, profile)


def was_sent(profile) -> bool:
    return EmailMessage.objects.filter(
        idempotency_key=_key(profile), status=SendStatus.SENT
    ).exists()


def send_due(profile) -> EmailMessage | None:
    """Send this reader's getting-started email, if it is due.

    ``None`` when it was already sent, neither version fits, the reader opted
    out of onboarding (or is suppressed), had a lifecycle email in the last
    20h, or has no deliverable address. The caller picks who is in the window
    (:func:`candidates`)."""
    if was_sent(profile):
        return None
    step = variant(profile)
    if step is None:
        return None
    subscription = eligible_subscription(profile, step)
    if subscription is None:
        return None
    to_email = verified_email(profile)
    if not to_email:
        return None
    return deliver(
        profile=profile,
        subscription=subscription,
        kind=EmailKind.LIFECYCLE,
        rendered=render_step(step, profile, subscription),
        idempotency_key=_key(profile),
        to_email=to_email,
        locale=email_language(profile, subscription),
        lifecycle_step=step,
    )


def settled(profile, now: datetime | None = None) -> bool:
    """Whether getting started is behind this reader: sent, or their window has
    passed. The weekly recap (step 3b) waits for this, so a reader never gets
    the recap before, or in the same week as, getting started."""
    now = now or timezone.now()
    return now - profile.created_at > AFTER + WINDOW or was_sent(profile)
