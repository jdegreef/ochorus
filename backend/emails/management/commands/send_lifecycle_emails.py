"""Send due lifecycle emails to the reader cohort.

Phase 1's Render cron runs this on a timer; safe to run repeatedly — every step
is send-once (the idempotency key), and the sweep sends at most one email per
reader per run.

The ``cutoff`` gate is a guard against a first run mailing the whole back
catalogue: only accounts created on/after it are in scope. It defaults to
``EMAIL_WELCOME_START`` (a setting) — no more than a week back while
re-engagement is switched off — or, unset, to a short recent window. Reach further back deliberately with ``--since`` or
``--days``.
"""

from __future__ import annotations

import logging
from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from emails.lifecycle import (
    COMEBACK_STEP,
    WINBACK_STEP,
    candidate_profiles,
    due_step,
    send_due,
)
from emails.models import SendStatus
from emails.retired import is_retired

logger = logging.getLogger(__name__)

_DEFAULT_WINDOW_DAYS = 2
#: While re-engagement is switched off, the scheduled run looks back at most
#: this far: the welcome fallback only retries a send that failed at sign-in,
#: until getting started's window closes (it needs a sent welcome).
_WELCOME_ONLY_WINDOW_DAYS = 9


def _parse_cutoff(value: str):
    """Parse an ISO datetime OR date (midnight) into an aware datetime.

    Accepting a bare date matters: a cutoff is naturally written '2026-09-17',
    which ``parse_datetime`` alone returns ``None`` for — silently dropping the
    value. Returns ``None`` only when the string is neither.
    """
    parsed = parse_datetime(value)
    if parsed is None:
        day = parse_date(value)
        if day is not None:
            parsed = datetime.combine(day, time.min)
    if parsed is None:
        return None
    return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed)


class Command(BaseCommand):
    help = "Send due lifecycle emails (the welcome; the other steps are switched off)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--since",
            help="ISO date/datetime; only include accounts created on/after it.",
        )
        parser.add_argument(
            "--days",
            type=int,
            help="Include accounts created within the last N days.",
        )
        parser.add_argument(
            "--limit", type=int, default=1000, help="Max readers per run."
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List who would be emailed (and which step) without sending.",
        )

    def handle(self, *args, **opts):
        cutoff = self._cutoff(opts)
        candidates = candidate_profiles(cutoff)[: opts["limit"]]

        if opts["dry_run"]:
            self._dry_run(candidates, cutoff)
            return

        sent = skipped = failed = 0
        for profile in candidates:
            message = send_due(profile)
            if message is None:
                skipped += 1
            elif message.status == SendStatus.SENT:
                sent += 1
            elif message.status == SendStatus.SKIPPED:
                skipped += 1
            else:
                failed += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"lifecycle sweep: sent={sent} skipped={skipped} failed={failed}"
            )
        )

    def _dry_run(self, candidates, cutoff):
        now = timezone.now()
        due = 0
        for profile in candidates:
            step = due_step(profile, now)
            if step is not None:
                due += 1
                self.stdout.write(f"would send {step.name}: {profile.pk} ({profile.locale})")
        self.stdout.write(
            self.style.SUCCESS(f"dry run: {due} due since {cutoff:%Y-%m-%d}")
        )

    def _cutoff(self, opts):
        if opts.get("since"):
            parsed = _parse_cutoff(opts["since"])
            if parsed is None:
                raise CommandError(f"could not parse --since: {opts['since']!r}")
            return parsed
        if opts.get("days") is not None:
            return timezone.now() - timedelta(days=opts["days"])
        configured = getattr(settings, "EMAIL_WELCOME_START", "")
        if configured:
            parsed = _parse_cutoff(configured)
            if parsed is not None:
                if is_retired(COMEBACK_STEP) and is_retired(WINBACK_STEP):
                    return max(parsed, timezone.now() - timedelta(days=_WELCOME_ONLY_WINDOW_DAYS))
                return parsed
            logger.warning(
                "EMAIL_WELCOME_START=%r is not a valid date/datetime; "
                "using the default %d-day window.",
                configured,
                _DEFAULT_WINDOW_DAYS,
            )
        return timezone.now() - timedelta(days=_DEFAULT_WINDOW_DAYS)
