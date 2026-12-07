"""Work the broadcast send queue: start due schedules, then send in batches.

The email cron runs this right after plan reminders (``send_email_cron.STEPS``). A scheduled broadcast whose
time has come is moved into the queue (SENDING); every queued broadcast is then
sent in batches (emails/broadcasts.py) until it finishes or this run's time
budget (``EMAIL_SEND_BUDGET_SECONDS``) is spent — a large send simply continues
on the next run. Safe to run repeatedly and concurrently: each recipient's send
is idempotent and a lease keeps one worker per broadcast.
"""

from __future__ import annotations

import time

from django.conf import settings
from django.core.management.base import BaseCommand

# Through the module, not ``from … import run_send``: a name bound at import
# time keeps whatever ``emails.broadcasts.run_send`` was then — in tests, a
# mock left over from whichever test first imported this command.
from emails import broadcasts


class Command(BaseCommand):
    help = "Start due scheduled broadcasts and send queued ones in batches."

    def add_arguments(self, parser):
        parser.add_argument(
            "--id",
            type=int,
            help="Queue this broadcast now (if it isn't already) and send it to the end, "
            "ignoring the time budget.",
        )

    def handle(self, *args, **opts):
        if opts.get("id"):
            from emails.models import Broadcast, BroadcastStatus

            broadcast = Broadcast.objects.filter(pk=opts["id"]).first()
            if broadcast is None:
                self.stderr.write(f"no broadcast #{opts['id']}")
                return
            if not (broadcast.can_send or broadcast.status == BroadcastStatus.SENDING):
                self.stderr.write(f"broadcast #{broadcast.pk} is {broadcast.status}; not sending")
                return
            tally = broadcasts.send_broadcast(broadcast)
            broadcast.refresh_from_db()
            self.stdout.write(
                self.style.SUCCESS(f"broadcast #{broadcast.pk} ({broadcast.status}): {tally}")
            )
            return

        started = broadcasts.promote_due()
        deadline = time.monotonic() + settings.EMAIL_SEND_BUDGET_SECONDS
        worked = 0
        for broadcast in broadcasts.sending_queue():
            if time.monotonic() >= deadline:
                break
            tally = broadcasts.run_send(broadcast, deadline=deadline)
            broadcast.refresh_from_db()
            worked += 1
            self.stdout.write(
                self.style.SUCCESS(
                    f"broadcast #{broadcast.pk} ({broadcast.name}): {tally} → {broadcast.status}"
                )
            )
        self.stdout.write(
            self.style.SUCCESS(f"broadcasts started: {started}; worked on: {worked}")
        )
