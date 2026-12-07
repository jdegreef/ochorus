"""Send the day-7 "getting started" email (emails/getting_started.py).

``send_email_cron`` runs this each pass, after the lifecycle emails. Safe to run
repeatedly: one email per reader ever (its idempotency key), and only readers
due it — signed up 7-9 days ago, welcomed, not sent it — are looked at.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from emails.getting_started import candidates, send_due, variant
from emails.sweeps import run_sweep


class Command(BaseCommand):
    help = "Send the getting-started email to readers who signed up about 7 days ago."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List who would be emailed (and which version) without sending.",
        )

    def handle(self, *args, **opts):
        profiles = candidates()
        if opts["dry_run"]:
            for profile in profiles:
                self.stdout.write(
                    f"would send {variant(profile)}: {profile.pk} ({profile.locale})"
                )
            self.stdout.write(self.style.SUCCESS(f"dry run: {len(profiles)} due"))
            return
        sent, skipped, failed = run_sweep(profiles, send_due)
        self.stdout.write(
            self.style.SUCCESS(
                f"getting started: sent={sent} skipped={skipped} failed={failed}"
            )
        )
