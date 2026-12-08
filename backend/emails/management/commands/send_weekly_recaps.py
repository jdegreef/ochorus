"""Send the weekly recap (emails/weekly_recap.py).

``send_email_cron`` runs this each pass. Most passes look at nobody: only readers
whose Sunday evening it is, in their own time zone, and who haven't had this
week's recap are candidates. Safe to run repeatedly: one recap per reader per
week (its idempotency key).
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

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
        profiles = candidates()
        if opts["dry_run"]:
            for profile in profiles:
                self.stdout.write(
                    f"in the window: {profile.pk} ({profile.timezone or 'UTC'})"
                )
            self.stdout.write(
                self.style.SUCCESS(f"dry run: {len(profiles)} in the window")
            )
            return
        sent, skipped, failed = run_sweep(profiles, send_due)
        self.stdout.write(
            self.style.SUCCESS(
                f"weekly recap: sent={sent} skipped={skipped} failed={failed}"
            )
        )
