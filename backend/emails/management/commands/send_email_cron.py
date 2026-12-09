"""Run the whole email cron in one process: plan reminders, then announcements
(scheduled broadcasts), the weekly recap, then the lifecycle emails and getting
started — and, once a day, the nightly content audit (``audit_scan``). :data:`STEPS` is the order.

A single command exists so the cron's ``dockerCommand`` needs **no shell** —
Render runs a cron command argv-style (it does not wrap it in a shell), and it
keeps literal quotes, so chaining two commands with ``&&`` (unrecognized-args
crash) or wrapping in ``sh -c '…'`` (status 127, the quoted string treated as one
command name) both fail. Chaining here in Python sidesteps all of that: the cron
runs ``uv run python manage.py send_email_cron`` with no operators or quotes.

Each run reports to a Sentry cron monitor (:data:`MONITOR_SLUG`): an
"in progress" check-in at the start, "ok" or "error" at the end. Sentry then
alerts on what a log line can't show — a run that never started (missed), one
that raised (failed), or one still going after ``max_runtime`` (slow). Without
``SENTRY_DSN`` the check-ins are no-ops, so local dev and CI are unaffected.
"""

from __future__ import annotations

import logging
import math

import sentry_sdk
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, close_old_connections

from emails.sending import tally_sends
from library.heartbeat import beat

logger = logging.getLogger(__name__)

# Named after the Render service. Sentry creates the monitor from MONITOR_CONFIG
# on the first check-in, so nothing has to be set up by hand in Sentry first.
MONITOR_SLUG = "ochorus-lifecycle-email"
# render.yaml's `schedule` for ochorus-lifecycle-email; a test keeps them equal.
SCHEDULE = "*/15 * * * *"
MONITOR_CONFIG = {
    "schedule": {"type": "crontab", "value": SCHEDULE},
    "timezone": "UTC",  # Render cron schedules are UTC
    # Minutes after the scheduled time before a run counts as MISSED. Render
    # boots a fresh container each tick, so a run starts a little late.
    "checkin_margin": 5,
    # Minutes before a run still in progress counts as SLOW (a timeout). A run
    # with a large broadcast queued sends for the whole EMAIL_SEND_BUDGET_SECONDS
    # (12 minutes by default) by design, so allow that plus a couple of minutes
    # for the steps around it: past this, a run is crowding the next tick.
    "max_runtime": math.ceil(settings.EMAIL_SEND_BUDGET_SECONDS / 60) + 2,
    # Open an issue on the third bad run in a row, not the first: runs can fail
    # by design while the cron's image is ahead of the API's migrations (see
    # render.yaml), and a deploy train can span two 15-minute ticks. Missed
    # runs count too, so a stopped job is flagged within about 45 minutes.
    "failure_issue_threshold": 3,
    "recovery_threshold": 1,
}


# Each step is one management command, run in this order. Order is priority:
# a step's sends are not delayed by anything after it.
#
# The old emails' commands are left out — build_auto_emails (monthly digest,
# "new in your language"), send_series_nudges, send_milestone_cards — and their
# emails are switched off in emails/retired.py. To bring one back, delete its
# line there and put its command back here.
STEPS = [
    # First, so nothing delays them: a reminder is due at the reader's chosen
    # time. They don't take the lifecycle emails' shared 20h slot
    # (lifecycle.UNGATED_STEPS), so going first costs the others nothing.
    "send_plan_reminders",
    # Announcements: broadcasts an admin scheduled. They take no lifecycle slot.
    "send_due_broadcasts",
    # The weekly recap, Sunday evening in each reader's time zone. On its own
    # clock like the reminders (lifecycle.UNGATED_STEPS), and a no-op on every
    # pass where it is nobody's Sunday evening.
    "send_weekly_recaps",
    # The lifecycle emails. These share the 20h min-gap, so whichever runs first
    # claims a reader's slot for the day: the welcome fallback, then day 7's
    # getting started (a week after sign-up, so the two never compete), then
    # admin-built automations, which wait until the built-in emails have had
    # their turn.
    "send_lifecycle_emails",
    "send_getting_started",
    "run_automations",
]


class Command(BaseCommand):
    help = "Run every email step (see STEPS), then the nightly content audit if due."

    def handle(self, *args, **options):
        # Ends "error" when a step failed (run_steps raises CommandError after
        # the last one), so Sentry's cron monitor sees it; each failure's own
        # traceback was already reported when the step logged it.
        with sentry_sdk.monitor(
            monitor_slug=MONITOR_SLUG, monitor_config=MONITOR_CONFIG
        ):
            self.run_steps()

    def run_steps(self):
        failed = []
        with tally_sends() as tally:
            for name in STEPS:
                # One step's crash must not cost readers the others' emails.
                try:
                    with beat(name):
                        call_command(name)
                except Exception as exc:
                    logger.exception("%s failed", name)
                    failed.append(name)
                    # A dropped connection would fail every later step too: a
                    # management command never closes it, so open a fresh one.
                    if isinstance(exc, DatabaseError):
                        close_old_connections()
        # deliver() logs each failed send as a WARNING, which Sentry ignores; an
        # outage is reported here instead, as one ERROR for the run.
        if tally.many_failed:
            logger.error(
                "%d of %d email sends failed this run (first errors: %s)",
                tally.failed,
                tally.attempted,
                "; ".join(tally.errors),
            )
        # The nightly content audit rides this cron rather than a second paid
        # Render cron service: `--if-due` makes it a no-op on all but one tick a
        # day. Its failure is logged (and so reported) but doesn't mark the email
        # run failed, and the next tick simply retries ("due" holds until a scan
        # is recorded).
        try:
            with beat("audit_scan"):
                call_command("audit_scan", "--if-due")
        except Exception:
            logger.exception("audit_scan failed")
        if failed:
            raise CommandError(f"email steps failed: {', '.join(failed)}")
