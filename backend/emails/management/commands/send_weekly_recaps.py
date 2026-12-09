"""Send the weekly recap (emails/weekly_recap.py).

``send_email_cron`` runs this each pass. Most passes look at nobody: only readers
whose Sunday evening it is, in their own time zone, and who haven't had this
week's recap are candidates. Safe to run repeatedly: one recap per reader per
week (its idempotency key).

``--test-to <email>`` sends that account its recap of the week so far, right
away, as a test (``weekly_recap.send_test``): to check the email on a weekday,
without waiting for Sunday or using up anyone's real recap.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import UserProfile
from emails.blocks import prefetch_progress
from emails.models import SendStatus
from emails.sweeps import run_sweep
from emails.weekly_recap import candidates, send_due, send_test


class Command(BaseCommand):
    help = "Send the weekly recap to readers whose Sunday evening it is."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List whose Sunday evening it is, without sending.",
        )
        parser.add_argument(
            "--test-to",
            metavar="EMAIL",
            help="Send this account its recap of the week so far, now, as a test.",
        )

    def handle(self, *args, **opts):
        if opts["test_to"]:
            if opts["dry_run"]:
                raise CommandError("--test-to sends an email: leave out --dry-run")
            return self._test(opts["test_to"])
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

    def _test(self, email: str) -> None:
        profiles = list(UserProfile.objects.filter(email__iexact=email.strip())[:2])
        if not profiles:
            raise CommandError(f"no account with the email {email}")
        if len(profiles) > 1:
            raise CommandError(f"more than one account has the email {email}")
        (profile,) = profiles
        message = send_test(profile)
        if message is None:
            raise CommandError(
                "not sent: no confirmed address, or no recap words in the account's email language"
            )
        if message.status != SendStatus.SENT:
            # Sending switched off, the allowlist, or the provider's refusal.
            raise CommandError(f"not sent ({message.status}): {message.error}")
        self.stdout.write(self.style.SUCCESS(f"test recap sent to {message.to_email}"))
