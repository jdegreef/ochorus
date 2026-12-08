"""Getting started — one email on day 7 after sign-up.

It replaces the old day 2 and day 3 drip steps with a single nudge whose words
depend on where the reader is:

* hasn't started a book or a plan → "pick one" (the ``pick_plan`` copy);
* started a book but finished none → "finish it" (the ``finish_first_book``
  copy).

Anyone else gets nothing: a reader with a plan but no book has plan reminders,
and one who already finished a book is on their way. The words are the existing
copy of those two steps, already in every email language; the message records
which one went (``lifecycle_step``), and one idempotency key covers both, so a
reader gets at most one getting-started email ever.

Who is due is decided in one query (:func:`candidates`): signed up between
:data:`AFTER` and ``AFTER + WINDOW`` ago (an indexed range; the two days let a
missed day of runs still catch everyone), welcomed (so a confirmed address was
found — no Supabase lookup repeated every run for a reader without one), not
sent it yet, and one version fits. It is a LIFECYCLE email: onboarding stream,
the shared 20h gap.

:func:`settled` is for the weekly recap: no recap until a reader's getting
started has gone out, or their window has passed without one.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from django.db.models import CharField, Exists, OuterRef, Q, QuerySet, Value
from django.db.models.functions import Cast, Concat
from django.utils import timezone

from accounts.models import UserProfile
from reading.models import PlanProgress, ReadingProgress, WorkKind

from .lifecycle import WELCOME_STEP, send_step
from .models import EmailKind, EmailMessage, SendStatus, idempotency_key
from .sweeps import eligible_subscription

#: The idempotency discriminator: one getting-started email per reader, ever.
GETTING_STARTED = "getting_started"
#: The two versions, by the copy they send (emails/copy.py LIFECYCLE keys).
PICK_ONE = "pick_plan"
FINISH_IT = "finish_first_book"

#: Sent this long after sign-up...
AFTER = timedelta(days=7)
#: ...by a run within this long after that.
WINDOW = timedelta(days=2)


def _sent(step: str) -> Exists:
    """Whether the reader (the outer row) has a SENT ``step`` email, matched on
    the idempotency key exactly as :func:`idempotency_key` writes it."""
    key = Concat(
        Value(f"{EmailKind.LIFECYCLE}:{step}:"), Cast(OuterRef("pk"), CharField())
    )
    return Exists(
        EmailMessage.objects.filter(idempotency_key=key, status=SendStatus.SENT)
    )


def _due(profiles: QuerySet) -> QuerySet:
    """``profiles`` narrowed to those a version fits and who haven't had it,
    with ``gs_has_book`` saying which version."""
    books = ReadingProgress.objects.filter(profile=OuterRef("pk"), kind=WorkKind.BOOK)
    return (
        profiles.annotate(
            gs_has_book=Exists(books),
            gs_has_finished=Exists(books.filter(finished_at__isnull=False)),
            gs_has_plan=Exists(PlanProgress.objects.filter(profile=OuterRef("pk"))),
        )
        # Not to a reader who got these words already, from the old day 2/3 drip.
        .filter(
            _sent(WELCOME_STEP),
            ~_sent(GETTING_STARTED),
            ~_sent(PICK_ONE),
            ~_sent(FINISH_IT),
        )
        .filter(
            Q(gs_has_book=False, gs_has_plan=False)
            | Q(gs_has_book=True, gs_has_finished=False)
        )
    )


def candidates(now: datetime | None = None) -> QuerySet:
    """Readers due getting started now, oldest sign-up first."""
    now = now or timezone.now()
    window = UserProfile.objects.filter(
        created_at__lte=now - AFTER, created_at__gt=now - AFTER - WINDOW
    )
    return _due(window).order_by("created_at")


def variant(profile) -> str | None:
    """Which version ``profile`` is due, or ``None`` (neither fits, already
    sent, or not welcomed). Reads :func:`candidates`' annotations when there."""
    if not hasattr(profile, "gs_has_book"):
        profile = _due(UserProfile.objects.filter(pk=profile.pk)).first()
        if profile is None:
            return None
    return FINISH_IT if profile.gs_has_book else PICK_ONE


def send_due(profile) -> EmailMessage | None:
    """Send this reader's getting-started email, if it is due.

    ``None`` when no version is due, the reader opted out of onboarding (or is
    suppressed), had a lifecycle email in the last 20h, or has no deliverable
    address. The caller picks who is in the window (:func:`candidates`)."""
    step = variant(profile)
    if step is None:
        return None
    subscription = eligible_subscription(profile, step)
    if subscription is None:
        return None
    key = idempotency_key(EmailKind.LIFECYCLE, GETTING_STARTED, profile)
    return send_step(profile, subscription, step, key=key)


def settled(profile, now: datetime | None = None) -> bool:
    """Whether getting started is behind this reader: sent, or their window has
    passed. The weekly recap waits for this, so a reader never gets the recap
    before, or in the same week as, getting started."""
    now = now or timezone.now()
    if now - profile.created_at > AFTER + WINDOW:
        return True
    key = idempotency_key(EmailKind.LIFECYCLE, GETTING_STARTED, profile)
    return EmailMessage.objects.filter(
        idempotency_key=key, status=SendStatus.SENT
    ).exists()
