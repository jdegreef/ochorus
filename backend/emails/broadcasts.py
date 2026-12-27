"""Send an admin-composed broadcast to its audience — in batches, resumably.

Reuses the same delivery choke point as lifecycle mail, so consent, suppression,
idempotency, and the unsubscribe headers all apply identically. A broadcast is
send-once per recipient (``broadcast:<id>:<profile>``), so re-running a send
never doubles it; a test send uses a throwaway key so it can be repeated.

Sending is a queue, not a request. "Send now" (or a schedule coming due) only
marks the broadcast SENDING; the email cron then walks the audience in profile-pk
order, a batch at a time, paced to ``EMAIL_SEND_RATE`` and bounded by a time
budget per run. Between batches it re-reads the broadcast, so a pause or cancel
from the admin takes effect within one batch, and it checks the bounce/complaint
guardrail (emails/health.py), pausing itself if the send is going badly.
``send_cursor`` keeps its place, so an interrupted send resumes where it
stopped — and a recipient it reaches twice is still mailed once, by the key.
"""

from __future__ import annotations

import logging
import time
import uuid
from datetime import timedelta

from django.conf import settings
from django.db.models import F, Q, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from accounts.models import UserProfile

from . import blocks as blocks_mod
from . import health, merge_tags, preflight
from .audience import resolve
from .models import (
    Broadcast,
    BroadcastStatus,
    EmailKind,
    EmailMessage,
    EmailSubscription,
    SendStatus,
    idempotency_key,
)
from .recipient import verified_email
from .rendering import render_broadcast
from .sending import deliver

logger = logging.getLogger(__name__)

#: Readers fetched and sent per batch. The pause/cancel/guardrail checks run
#: between batches, so this is also the most a pause can overshoot by.
BATCH_SIZE = 50
#: How long a worker's claim on a broadcast lasts without renewal. Renewed every
#: batch; long enough that a slow batch can't lose it, short enough that a
#: crashed worker's send is picked up by the next cron run.
LEASE = timedelta(minutes=5)
#: Run the bounce/complaint guardrail every this many batches.
GUARDRAIL_EVERY = 5

def _texts(broadcast) -> list[str]:
    """Every piece of a broadcast's words, in all its languages."""
    out = [str(s) for s in (broadcast.subject or {}).values()]
    for content in (broadcast.content or {}).values():
        if isinstance(content, dict):
            out.append(str(content.get("preheader", "")))
            out += [b.get(f, "") for b in blocks_mod.blocks_for(content) for f in blocks_mod.WORD_FIELDS]
    return out


def broadcast_key(broadcast, profile) -> str:
    return idempotency_key(EmailKind.BROADCAST, str(broadcast.id), profile)


class _Pacer:
    """Space calls at least ``1/rate`` seconds apart (no-op for rate <= 0)."""

    def __init__(self, rate: float):
        self.interval = 1.0 / rate if rate > 0 else 0.0
        self.next_at = 0.0

    def wait(self) -> None:
        if not self.interval:
            return
        now = time.monotonic()
        if now < self.next_at:
            time.sleep(self.next_at - now)
            now = self.next_at
        self.next_at = now + self.interval


def _send_one(
    broadcast, profile, subscription, pacer: _Pacer | None = None, cards: dict | None = None
) -> str:
    """Send the broadcast to one recipient. Returns a tally bucket name."""
    if not subscription.wants_stream(broadcast.stream):
        return "skipped"
    to_email = verified_email(profile)
    if not to_email:
        return "skipped"
    rendered = render_broadcast(broadcast, profile, subscription, cards=cards)
    if rendered is None:  # no content in the reader's language (nor a fallback)
        return "skipped"
    if pacer is not None:
        pacer.wait()
    message = deliver(
        profile=profile,
        subscription=subscription,
        kind=EmailKind.BROADCAST,
        rendered=rendered,
        idempotency_key=broadcast_key(broadcast, profile),
        to_email=to_email,
        locale=(profile.locale or "en"),
        broadcast=broadcast,
        from_email=broadcast.from_address or None,
    )
    if message.status == SendStatus.SENT:
        return "sent"
    if message.status == SendStatus.SKIPPED:
        return "skipped"
    return "failed"


# --- State transitions --------------------------------------------------------


def transition(broadcast, from_statuses, to_status, **fields) -> bool:
    """Move ``broadcast`` to ``to_status`` only if it is still in one of
    ``from_statuses`` — a compare-and-set, so an admin's pause or cancel and the
    worker's finish can't overwrite each other. Refreshes ``broadcast`` and
    returns whether it moved."""
    n = Broadcast.objects.filter(pk=broadcast.pk, status__in=from_statuses).update(
        status=to_status, updated_at=timezone.now(), **fields
    )
    broadcast.refresh_from_db()
    return n == 1


#: The statuses a send may (re)start from: never started, or paused.
STARTABLE = (
    BroadcastStatus.DRAFT,
    BroadcastStatus.SCHEDULED,
    BroadcastStatus.CANCELED,
    BroadcastStatus.PAUSED,
)


def start_send(broadcast, from_statuses=STARTABLE, *, override_guardrail: bool = False) -> bool:
    """Queue ``broadcast`` for the batched sender (the cron picks it up), if it
    is still in one of ``from_statuses`` — a compare-and-set, so a cancel that
    lands meanwhile wins. ``override_guardrail`` resumes it past a guardrail
    pause for good. Returns whether it was queued."""
    fields = {
        "status_reason": "",
        "send_started_at": Coalesce(F("send_started_at"), Value(timezone.now())),
    }
    if override_guardrail:
        fields["guardrail_override"] = True
    return transition(broadcast, from_statuses, BroadcastStatus.SENDING, **fields)


def failed_messages(broadcast):
    """Attempts the provider refused, which "Retry failed" can send again. (A
    reader whose email couldn't be built at all counts as failed but has no row
    here: that needs a fix, not another try.)"""
    return EmailMessage.objects.filter(
        broadcast=broadcast, status=SendStatus.FAILED, is_test=False
    )


def retry_failed(broadcast) -> bool:
    """Queue a finished broadcast again for only the readers it failed to reach.

    Whoever got it can't get it twice: they aren't walked, and the idempotency
    key would stop it. Consent is checked again, as on any send. Returns whether
    it was queued."""
    if not failed_messages(broadcast).exists():
        return False
    return transition(
        broadcast,
        [BroadcastStatus.SENT],
        BroadcastStatus.SENDING,
        retrying_failed=True,
        send_cursor=0,
        status_reason="",
    )


def _recipients(broadcast):
    """The readers this run still has to walk, from the cursor on."""
    if broadcast.retrying_failed:
        readers = UserProfile.objects.filter(
            pk__in=failed_messages(broadcast).values("recipient_id")
        )
    else:
        readers = resolve(broadcast.audience)
    return readers.filter(pk__gt=broadcast.send_cursor).order_by("pk")


def pause(broadcast, reason: str) -> bool:
    """Stop a SENDING broadcast where it is. Returns whether it was sending."""
    return transition(
        broadcast, [BroadcastStatus.SENDING], BroadcastStatus.PAUSED, status_reason=reason[:200]
    )


def promote_due() -> int:
    """Move scheduled broadcasts whose time has come into the send queue.

    The content checks run again first: a scheduled broadcast can still be
    edited, so the version that passed when it was scheduled may not be the one
    about to go out. One that now fails goes back to DRAFT (editable, and
    reschedulable once fixed) with the reason, instead of being sent.
    """
    due = list(
        Broadcast.objects.filter(
            status=BroadcastStatus.SCHEDULED, scheduled_at__lte=timezone.now()
        ).order_by("scheduled_at")
    )
    for broadcast in due:
        errors = preflight.content_errors(broadcast)
        if errors:
            transition(
                broadcast,
                [BroadcastStatus.SCHEDULED],
                BroadcastStatus.DRAFT,
                status_reason=f"The schedule didn't start: {errors[0]['message']}"[:200],
            )
        else:
            start_send(broadcast, [BroadcastStatus.SCHEDULED])
    return len(due)


def sending_queue():
    """Broadcasts the cron should be working on, oldest first."""
    return Broadcast.objects.filter(status=BroadcastStatus.SENDING).order_by(
        "send_started_at", "pk"
    )


# --- The worker -----------------------------------------------------------------


def _subscriptions_for(profiles) -> dict:
    """``{profile_pk: EmailSubscription}`` for a batch, creating the missing
    ones — two queries a batch instead of one per reader."""
    pks = [p.pk for p in profiles]
    # The profile rides along: wants_stream reads its language (EMAIL_LANGUAGES).
    rows = EmailSubscription.objects.select_related("profile")
    found = rows.in_bulk(pks, field_name="profile_id")
    missing = [EmailSubscription(profile=p) for p in profiles if p.pk not in found]
    if missing:
        EmailSubscription.objects.bulk_create(missing, ignore_conflicts=True)
        found = rows.in_bulk(pks, field_name="profile_id")
    return found


def _claim(broadcast):
    """Take the broadcast's lease; returns the lease value (this worker's token)
    or ``None`` when it isn't SENDING or another worker holds it."""
    now = timezone.now()
    lease = now + LEASE
    n = (
        Broadcast.objects.filter(pk=broadcast.pk, status=BroadcastStatus.SENDING)
        .filter(Q(send_lease_until__isnull=True) | Q(send_lease_until__lt=now))
        .update(send_lease_until=lease)
    )
    return lease if n == 1 else None


def _checkpoint(broadcast, lease):
    """Persist progress and renew the lease — never touching ``status``, which
    an admin may have changed (pause/cancel) while this batch was sending.
    Returns the renewed lease, or ``None`` if this worker no longer holds it (it
    expired and another worker took over), in which case nothing is written."""
    renewed = timezone.now() + LEASE
    n = Broadcast.objects.filter(pk=broadcast.pk, send_lease_until=lease).update(
        send_cursor=broadcast.send_cursor,
        send_tally=broadcast.send_tally,
        send_lease_until=renewed,
    )
    return renewed if n == 1 else None


def run_send(broadcast, *, deadline: float | None = None, rate: float | None = None) -> dict:
    """Work through a SENDING broadcast's audience until it is done, paused,
    canceled, or ``deadline`` (a ``time.monotonic()`` value) passes.

    Returns this run's tally. Does nothing (an empty tally) if the broadcast
    isn't SENDING or another worker holds it.
    """
    run = {"sent": 0, "skipped": 0, "failed": 0}
    lease = _claim(broadcast)
    if lease is None:
        return run
    # The caller's copy may be stale (the cron loads the queue up front, and
    # another worker may have advanced it since): resume from the stored cursor.
    broadcast.refresh_from_db()
    pacer = _Pacer(settings.EMAIL_SEND_RATE if rate is None else rate)
    # Library cards per language, looked up once for the whole run, not per reader.
    cards: dict = {}
    has_continue = any(
        b["type"] == blocks_mod.BlockType.CONTINUE
        for content in broadcast.content.values()
        if isinstance(content, dict)
        for b in blocks_mod.blocks_for(content)
    )
    needs_facts = bool(merge_tags.tags_in(*_texts(broadcast)) & merge_tags.READER_FACT_TAGS)
    batches = 0
    try:
        while True:
            current = (
                Broadcast.objects.filter(pk=broadcast.pk)
                .values("status", "guardrail_override")
                .first()
            )
            if current is None or current["status"] != BroadcastStatus.SENDING:
                break
            broadcast.guardrail_override = current["guardrail_override"]
            # The guardrail re-counts the whole send, so it runs every few
            # batches rather than every one (a pause overshoots by at most that).
            reason = (
                health.broadcast_breach(broadcast) if batches % GUARDRAIL_EVERY == 0 else None
            )
            if reason:
                logger.warning("broadcast %s paused by guardrail: %s", broadcast.pk, reason)
                pause(broadcast, f"Paused automatically: {reason}.")
                break
            if deadline is not None and time.monotonic() >= deadline:
                break

            batch = list(_recipients(broadcast)[:BATCH_SIZE])
            if not batch:
                transition(
                    broadcast,
                    [BroadcastStatus.SENDING],
                    BroadcastStatus.SENT,
                    send_finished_at=timezone.now(),
                    retrying_failed=False,
                )
                break

            tally = broadcast.progress
            subscriptions = _subscriptions_for(batch)
            if has_continue:
                blocks_mod.prefetch_progress([p.pk for p in batch], cards)
            if needs_facts:
                merge_tags.prefetch([p.pk for p in batch], cards)
            for profile in batch:
                if deadline is not None and time.monotonic() >= deadline:
                    break
                subscription = subscriptions[profile.pk]
                try:
                    bucket = _send_one(broadcast, profile, subscription, pacer, cards)
                except Exception:
                    # One recipient's failure (a render error, a provider hiccup)
                    # is a "failed" tally, not an abort that strands the rest.
                    logger.exception(
                        "broadcast %s: send to profile %s failed", broadcast.pk, profile.pk
                    )
                    bucket = "failed"
                run[bucket] += 1
                if broadcast.retrying_failed:  # already counted, as failed
                    tally["failed"] = max(0, tally["failed"] - 1)
                    if bucket == "skipped":  # opted out since: not a failure to retry
                        failed_messages(broadcast).filter(recipient=profile).update(
                            status=SendStatus.SKIPPED, error="skipped on retry"
                        )
                tally[bucket] += 1
                broadcast.send_cursor = profile.pk
            broadcast.send_tally = tally
            batches += 1
            lease = _checkpoint(broadcast, lease)
            if lease is None:
                logger.warning("broadcast %s: lease lost mid-send; stopping", broadcast.pk)
                break
    finally:
        if lease is not None:
            Broadcast.objects.filter(pk=broadcast.pk, send_lease_until=lease).update(
                send_lease_until=None
            )
    return run


def send_broadcast(broadcast) -> dict:
    """Send ``broadcast`` through to the end in this process, ignoring the time
    budget — queuing it first unless it is already in the queue. For the
    ``send_due_broadcasts --id`` command and tests; the admin queues instead
    (:func:`start_send`) and lets the cron do the work."""
    if broadcast.status != BroadcastStatus.SENDING:
        start_send(broadcast, [*STARTABLE, BroadcastStatus.SENT])
    return run_send(broadcast)


def send_test(broadcast, profile) -> bool:
    """Send a one-off preview of ``broadcast`` to ``profile`` (an admin),
    ignoring audience and opt-in. Repeatable — each test is its own row."""
    subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
    to_email = verified_email(profile)
    if not to_email:
        return False
    rendered = render_broadcast(broadcast, profile, subscription, any_locale=True)
    if rendered is None:
        return False
    message = deliver(
        profile=profile,
        subscription=subscription,
        kind=EmailKind.BROADCAST,
        rendered=rendered,
        # A fresh key per test, so a test can be repeated.
        idempotency_key=idempotency_key(
            EmailKind.BROADCAST, f"{broadcast.id}-test-{uuid.uuid4().hex}", profile
        ),
        to_email=to_email,
        locale=(profile.locale or "en"),
        broadcast=broadcast,
        from_email=broadcast.from_address or None,
        is_test=True,
    )
    if message.status != SendStatus.SENT:
        return False
    # Remember what was tested, so the pre-send checks can say whether the copy
    # has changed since. A queryset update: ``updated_at`` means "edited".
    broadcast.tested_digest = broadcast.content_digest()
    Broadcast.objects.filter(pk=broadcast.pk).update(tested_digest=broadcast.tested_digest)
    return True
