"""Send the weekly recap (emails/weekly_recap.py).

``send_email_cron`` runs this each pass. Most passes look at nobody: only readers
whose Sunday evening it is, in their own time zone, and who haven't had this
week's recap are candidates. Safe to run repeatedly: one recap per reader per
week (its idempotency key).
"""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.utils import timezone

from emails.blocks import prefetch_progress
from emails.sweeps import run_sweep
from emails.weekly_recap import candidates, send_due


class Command(BaseCommand):
    help = "Send the weekly recap to readers whose Sunday evening it is."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List whose Sunday evening it is, without sending.",
        )

    def handle(self, *args, **opts):
        # One moment for the whole sweep: a slow one that runs past 22:00 must
        # not drop the readers it reaches late for the week.
        now = timezone.now()
        profiles = candidates(now)
        if opts["dry_run"]:
            for profile in profiles:
                self.stdout.write(
                    f"in the window: {profile.pk} ({profile.timezone or 'UTC'})"
                )
            self.stdout.write(
                self.style.SUCCESS(f"dry run: {len(profiles)} in the window")
            )
            return
        # One card cache for the sweep: a book many readers are shown, and
        # everyone's book in progress, is looked up once, not per reader.
        cards: dict = {}
        prefetch_progress([p.pk for p in profiles], cards)
        sent, skipped, failed = run_sweep(
            profiles, lambda p: send_due(p, now, cards=cards)
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"weekly recap: sent={sent} skipped={skipped} failed={failed}"
            )
        )
