"""Run the whole email cron in one process: lifecycle sweep, series nudges,
milestone cards, the auto-built campaigns, then due broadcasts — and, once a day, the nightly content
audit (``audit_scan``).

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
from django.core.management.base import BaseCommand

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
    # for the sweeps before it: past this, a run is crowding the next tick.
    "max_runtime": math.ceil(settings.EMAIL_SEND_BUDGET_SECONDS / 60) + 2,
    # Open an issue on the third bad run in a row, not the first: runs can fail
    # by design while the cron's image is ahead of the API's migrations (see
    # render.yaml), and a deploy train can span two 15-minute ticks. Missed
    # runs count too, so a stopped job is flagged within about 45 minutes.
    "failure_issue_threshold": 3,
    "recovery_threshold": 1,
}


class Command(BaseCommand):
    help = (
        "Run the lifecycle sweep, event sweeps (series, milestones), then broadcasts, "
        "then the nightly content audit if due."
    )

    def handle(self, *args, **options):
        # A step that raises propagates out of this block, so the check-in is
        # "error" and the uncaught exception itself is reported as an issue.
        # A step that catches its own error (audit_scan below) leaves the run
        # "ok": if steps are isolated later, re-raise once after the last one.
        with sentry_sdk.monitor(
            monitor_slug=MONITOR_SLUG, monitor_config=MONITOR_CONFIG
        ):
            self.run_steps()

    def run_steps(self):
        # Order is priority: every lifecycle-kind sweep shares the 20h min-gap, so
        # whichever runs first claims a reader's slot for the day. Onboarding, then
        # the "keep reading" series nudge, then the milestone celebration.
        with beat("send_lifecycle_emails"):
            call_command("send_lifecycle_emails")
        # Plan reminders keep their own time and don't take the shared slot
        # (lifecycle.UNGATED_STEPS), so their place in the order doesn't matter.
        with beat("send_plan_reminders"):
            call_command("send_plan_reminders")
        with beat("send_series_nudges"):
            call_command("send_series_nudges")
        with beat("send_milestone_cards"):
            call_command("send_milestone_cards")
        # Admin-built automations share the 20h gap too, so they come after the
        # built-in emails have had their turn.
        with beat("run_automations"):
            call_command("run_automations")
        # The digest and "new in your language" are built as broadcasts, so they
        # go first: one built without approval is then sent on this same pass.
        with beat("build_auto_emails"):
            call_command("build_auto_emails")
        with beat("send_due_broadcasts"):
            call_command("send_due_broadcasts")
        # The nightly content audit rides this cron rather than a second paid
        # Render cron service: `--if-due` makes it a no-op on all but one tick a
        # day. Isolated so an audit failure can never fail the email sweep (and
        # the next tick simply retries — "due" holds until a scan is recorded).
        try:
            with beat("audit_scan"):
                call_command("audit_scan", "--if-due")
        except Exception:
            logger.exception("audit_scan failed")
