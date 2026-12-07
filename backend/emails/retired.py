"""The automated emails that are switched off.

The email set was cut to four kinds (welcome, getting started, plan reminders,
the weekly recap) plus admin announcements. The emails below are **switched
off, not deleted**: their code, copy, admin-edited words and readers' stream
choices all stay. Each sender asks :func:`is_retired` before it sends, so a
manual run of an old command sends nothing either.

To bring one back: delete its line here; if it was the last email of a stream
in :data:`RETIRED_STREAMS`, delete that line too (``tests_retired`` checks the
two lists agree); and for a sweep with its own command, put the command back in
``send_email_cron.STEPS``.

(The old day 2 and day 3 steps aren't here: day 7's getting started sends their
words now, emails/getting_started.py.)
"""

from __future__ import annotations

RETIRED: frozenset[str] = frozenset(
    {
        # The onboarding drip's day 4 step and re-engagement (emails/lifecycle.py).
        "classic",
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

#: Preference-center streams with no switched-on email left (emails/streams.py):
#: hidden from readers, but still valid keys, and their choices are kept.
RETIRED_STREAMS: frozenset[str] = frozenset(
    {"digest", "series", "milestones", "new_in_language"}
)


def is_retired(email: str) -> bool:
    """Whether the automated email ``email`` (a lifecycle step or an
    ``AutoEmail`` key) is switched off."""
    return email in RETIRED
