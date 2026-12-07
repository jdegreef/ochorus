"""The automated emails that are switched off.

The email set was cut to four kinds (welcome, getting started, plan reminders,
the weekly recap) plus admin announcements. The emails below are **switched
off, not deleted**: their code, copy, admin-edited words and readers' stream
choices all stay, so bringing one back is deleting its line here (and, for a
sweep with its own cron command, putting that command back in
``send_email_cron.STEPS``).

Each sender asks :func:`is_retired` before it sends, so a manual run of an old
command sends nothing either.
"""

from __future__ import annotations

RETIRED: frozenset[str] = frozenset(
    {
        # The onboarding drip's day 2-4 steps (emails/lifecycle.py). Their words
        # live on: "getting started" sends the pick_plan and finish_first_book
        # copy on day 7 (emails/getting_started.py).
        "pick_plan",
        "finish_first_book",
        "classic",
        # Re-engagement (emails/lifecycle.py).
        "comeback",
        "winback",
        # "Your place is saved": plan reminders still pause after quiet days,
        # without this email (emails/plan_reminders.py).
        "plan_paused",
        # Event sweeps (emails/series_nudge.py, emails/milestones.py).
        "finish_series",
        "milestone",
        # System-built campaigns (emails/auto_emails.py).
        "digest",
        "new_in_language",
    }
)


def is_retired(email: str) -> bool:
    """Whether the automated email ``email`` (a lifecycle step or an
    ``AutoEmail`` key) is switched off."""
    return email in RETIRED
