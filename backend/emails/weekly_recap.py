"""The weekly recap — Sunday evening, the reader's week of reading.

One email a week, from 18:00 on Sunday in the reader's own time zone
(``UserProfile.timezone``; UTC when unknown). The cron runs every 15 minutes, so
it goes out on the first run in that window; a recap that can't go out before
:data:`SEND_BY` local time is dropped rather than arriving in the night. The week
is Monday to that Sunday for everyone, whatever day the reader's calendar starts
on (founder decision): it is the week that has just ended.

Two versions, by whether the reader read on any day of the week:

* **active** — the week's seven reading lamps and the weekly goal
  (``UserProfile.weekly_goal``), the streak, what they read, any book finished
  (and a milestone, at the counts in ``milestones.MILESTONES``), and one next
  step: the next volume of a series they finished this week, else the book they
  are reading, else the plan they are on, else a book to try;
* **quiet** — a kind line, the book they are reading if there is one, and either
  what is new in their language since their last recap or a few books to try.
  A reader who switched off "new in your language" never gets the first.

Who gets it: readers with the ``weekly_recap`` stream on (a reader who had
switched off the digest or milestones starts with it off, migration 0012) whose
getting started is behind them (:func:`getting_started.settled`) and at least
:data:`AFTER_GETTING_STARTED` old, so the two never land in the same week.
After :data:`STOP_AFTER` recaps with no reading and no opened or clicked email
since the first of them, it stops; reading again, or opening any email, starts
it again.

It is a LIFECYCLE email on its own clock, so it neither waits for nor takes the
shared 20h slot (``lifecycle.UNGATED_STEPS``). The words are app copy, in every
email language (``emails/copy.py`` ``weekly_recap``).
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import CharField, Exists, OuterRef, Sum, Value
from django.db.models.functions import Cast, Concat
from django.utils import timezone

from accounts.models import UserProfile
from library.models import Book, Plan
from reading.models import (
    PlanProgress,
    ReadingDay,
    ReadingProgress,
    ReadingSession,
    WorkKind,
)
from reading.streaks import reading_streaks

from . import copy as copy_mod
from . import getting_started
from .auto_emails import language_name, published_after
from .blocks import BlockType, prefetch_progress
from .milestones import MILESTONES
from .models import (
    EmailEvent,
    EmailKind,
    EmailMessage,
    EmailSubscription,
    EventType,
    SendStatus,
    idempotency_key,
)
from .plan_reminders import _zone
from .recipient import verified_email
from .rendering import email_language, render_blocks
from .sending import deliver
from .series_nudge import next_series_volume

STEP = "weekly_recap"

#: Sunday (``date.weekday()``), from this local time...
SEND_DAY = 6
SEND_FROM = time(18, 0)
#: ...until this one; a recap not sent by then waits for next week.
SEND_BY = time(22, 0)
#: The goal the dashboard shows a reader who never set one (readingGoal.svelte.ts).
DEFAULT_GOAL = 4
#: No recap until getting started is this old, so they never share a week.
AFTER_GETTING_STARTED = timedelta(days=5)
#: Recaps in a row with no reading and no opens before they stop.
STOP_AFTER = 4
#: Most works "what you read" lists.
READ_LIMIT = 3
#: Books a quiet week suggests, and how many of the library's first books
#: (in its own order) the suggestions rotate through, week to week.
SUGGEST_LIMIT = 3
SUGGEST_POOL = 24


# --- When -------------------------------------------------------------------------


def _in_window(local_now: datetime) -> bool:
    return local_now.weekday() == SEND_DAY and SEND_FROM <= local_now.time() < SEND_BY


def _sent_key(sunday: date) -> Concat:
    """The idempotency key of the reader's (the outer row's) recap for the week
    ending ``sunday``, exactly as :func:`idempotency_key` writes it."""
    return Concat(
        Value(f"{EmailKind.LIFECYCLE}:{STEP}:{sunday.isoformat()}:"),
        Cast(OuterRef("pk"), CharField()),
    )


def candidates(now: datetime | None = None) -> list[UserProfile]:
    """Readers whose Sunday evening it is now and who haven't had this week's
    recap. Cheap when nobody is due: the time zones in the window are worked out
    first (one row per zone), and readers are queried only for those."""
    now = now or timezone.now()
    zones = [
        name
        for name in UserProfile.objects.values_list("timezone", flat=True).distinct()
        if _in_window(now.astimezone(_zone(name)))
    ]
    if not zones:
        return []
    # Every zone in the window is on the same Sunday: two Sundays are a week apart.
    sunday = now.astimezone(_zone(zones[0])).date()
    sent = EmailMessage.objects.filter(idempotency_key=_sent_key(sunday))
    return list(
        UserProfile.objects.filter(
            timezone__in=zones,
            # Getting started is settled 9 days after sign-up at the earliest.
            created_at__lte=now - getting_started.AFTER - getting_started.WINDOW,
        )
        .exclude(Exists(sent))
        .order_by("pk")
    )


# --- Who ----------------------------------------------------------------------------


def _getting_started_behind(profile, now: datetime) -> bool:
    """Getting started settled, and if it went out, at least
    :data:`AFTER_GETTING_STARTED` ago."""
    if not getting_started.settled(profile, now):
        return False
    sent_at = (
        EmailMessage.objects.filter(
            idempotency_key=idempotency_key(
                EmailKind.LIFECYCLE, getting_started.GETTING_STARTED, profile
            ),
            status=SendStatus.SENT,
        )
        .values_list("sent_at", flat=True)
        .first()
    )
    return sent_at is None or now - sent_at >= AFTER_GETTING_STARTED


def stopped(profile) -> bool:
    """Whether the recap has stopped for this reader: the last
    :data:`STOP_AFTER` recaps went out and, since the first of them, they
    neither read nor opened (or clicked) any email."""
    recent = list(
        EmailMessage.objects.filter(
            recipient=profile,
            lifecycle_step=STEP,
            status=SendStatus.SENT,
            is_test=False,
        )
        .order_by("-sent_at")
        .values_list("sent_at", flat=True)[:STOP_AFTER]
    )
    if len(recent) < STOP_AFTER:
        return False
    since = recent[-1]
    read = ReadingDay.objects.filter(profile=profile, day__gte=since.date()).exists()
    engaged = EmailEvent.objects.filter(
        message__recipient=profile,
        type__in=(EventType.OPENED, EventType.CLICKED),
        occurred_at__gte=since,
    ).exists()
    return not (read or engaged)


# --- What ---------------------------------------------------------------------------


def _week(local_now: datetime) -> tuple[date, date]:
    """The week ending on the local date of ``local_now``: its Monday and Sunday."""
    sunday = local_now.date()
    return sunday - timedelta(days=6), sunday


def _start(day: date, zone: ZoneInfo) -> datetime:
    return datetime.combine(day, time.min, tzinfo=zone)


def _read_this_week(profile, since: datetime) -> list[dict]:
    """The books and sermons the reader spent the most time in this week, as
    library blocks (in the email's language; one with no edition there is left
    out when it renders)."""
    rows = (
        ReadingSession.objects.filter(
            profile=profile,
            last_seen_at__gte=since,
            kind__in=(WorkKind.BOOK, WorkKind.SERMON),
        )
        .exclude(book_slug="")
        .values("kind", "book_slug")
        .annotate(total=Sum("seconds"))
        .order_by("-total", "book_slug")[:READ_LIMIT]
    )
    blocks = [
        {"type": row["kind"], "slug": row["book_slug"], "label": ""} for row in rows
    ]
    if blocks:
        return blocks
    # Readers whose device sends no sessions still move their place in a book.
    slugs = (
        ReadingProgress.objects.filter(
            profile=profile, kind=WorkKind.BOOK, updated_at__gte=since
        )
        .order_by("-updated_at")
        .values_list("book_slug", flat=True)[:READ_LIMIT]
    )
    return [{"type": BlockType.BOOK, "slug": slug, "label": ""} for slug in slugs]


def _finished_this_week(profile, since: datetime) -> list[str]:
    return list(
        ReadingProgress.objects.filter(
            profile=profile, kind=WorkKind.BOOK, finished_at__gte=since
        )
        .order_by("finished_at")
        .values_list("book_slug", flat=True)
    )


def _milestone(profile, finished_this_week: int) -> int | None:
    """The milestone (3, 5, 10…) the reader's count of finished books crossed
    this week, if any: the highest, as the milestone email chose."""
    if not finished_this_week:
        return None
    total = ReadingProgress.objects.filter(
        profile=profile, kind=WorkKind.BOOK, finished_at__isnull=False
    ).count()
    crossed = [m for m in MILESTONES if total - finished_this_week < m <= total]
    return max(crossed) if crossed else None


def _plan_in_progress(profile, lang: str) -> str | None:
    """The slug of the plan the reader started most recently and hasn't
    finished, when it is published in ``lang``."""
    for progress in PlanProgress.objects.filter(profile=profile).order_by(
        "-started_at"
    ):
        plan = Plan.objects.filter(
            slug=progress.plan_slug, language=lang, is_published=True
        ).first()
        if plan is not None and plan.days.exclude(day__in=progress.done or []).exists():
            return plan.slug
    return None


def _suggestions(profile, lang: str, turn: int) -> list[dict]:
    """A few published books in ``lang`` the reader hasn't opened, rotating
    through the head of the library's own order week to week."""
    started = ReadingProgress.objects.filter(profile=profile).values_list(
        "book_slug", flat=True
    )
    pool = list(
        Book.objects.filter(language=lang, is_published=True)
        .exclude(slug__in=started)
        .order_by("sort_order", "slug")
        .values_list("slug", flat=True)[:SUGGEST_POOL]
    )
    if not pool:
        return []
    picks = [
        pool[(turn * SUGGEST_LIMIT + i) % len(pool)]
        for i in range(min(SUGGEST_LIMIT, len(pool)))
    ]
    return [
        {"type": BlockType.BOOK, "slug": slug, "label": ""}
        for slug in dict.fromkeys(picks)
    ]


def _new_in_language(profile, lang: str, since: datetime, now: datetime) -> list[dict]:
    """The works published in ``lang`` since the reader's last recap (or this
    week), unless they switched off "new in your language"."""
    last = (
        EmailMessage.objects.filter(
            recipient=profile, lifecycle_step=STEP, status=SendStatus.SENT
        )
        .order_by("-sent_at")
        .values_list("sent_at", flat=True)
        .first()
    )
    rows = published_after(lang, last or since, now, SUGGEST_LIMIT)
    return [{"type": kind, "slug": slug, "label": ""} for _, kind, slug in rows]


def _fill(text: str, **values) -> str:
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def _text(text: str) -> dict:
    return {"type": BlockType.TEXT, "text": text}


def _heading(text: str) -> dict:
    return {"type": BlockType.HEADING, "text": text}


def _next_step(
    profile, words: dict, lang: str, cards: dict, turn: int, finished: list[str]
) -> list[dict]:
    """The one thing to read next, as blocks under the "next step" heading."""
    series = next_series_volume(profile) if finished else None
    if series is not None and series[0].slug in finished:
        step = {
            "type": BlockType.BOOK,
            "slug": series[1].slug,
            "label": words["series_label"],
        }
    elif cards.get(("progress", profile.pk)):
        step = {
            "type": BlockType.CONTINUE,
            "heading": "",
            "label": words["continue_label"],
        }
    elif plan := _plan_in_progress(profile, lang):
        step = {"type": BlockType.PLAN, "slug": plan, "label": words["plan_label"]}
    else:
        picks = _suggestions(profile, lang, turn)
        if not picks:
            return []
        step = {**picks[0], "label": words["suggest_label"]}
    return [_heading(words["next_heading"]), step]


def content(profile, subscription, now: datetime | None = None) -> dict | None:
    """The reader's recap for the week ending now — ``{"subject", "content",
    "lang"}`` with ``content`` in the designer's block format — or ``None`` when
    the email language has no words for it."""
    now = now or timezone.now()
    lang = email_language(profile, subscription)
    words = copy_mod.LIFECYCLE[STEP].get(lang)
    if words is None:
        return None
    zone = _zone(profile.timezone)
    local_now = now.astimezone(zone)
    monday, sunday = _week(local_now)
    since = _start(monday, zone)
    turn = sunday.toordinal() // 7

    read_days = set(
        ReadingDay.objects.filter(profile=profile, day__lte=sunday).values_list(
            "day", flat=True
        )
    )
    week = [monday + timedelta(days=i) for i in range(7)]
    lit = [day in read_days for day in week]
    count = sum(lit)

    cards: dict = {}
    prefetch_progress([profile.pk], cards)
    greeting = _text(str(words["greeting"]).replace("{name}", "{first_name}"))
    blocks: list[dict]
    if count:
        goal = profile.weekly_goal or DEFAULT_GOAL
        caption = (
            words["goal_met"]
            if count >= goal
            else _fill(words["goal_line"], count=count, goal=goal)
        )
        blocks = [
            _heading(words["heading"]),
            greeting,
            *[_text(p) for p in words["paragraphs"]],
            {
                "type": BlockType.LAMPS,
                "days": "".join("1" if x else "0" for x in lit),
                "labels": words["weekdays"],
                "caption": caption,
            },
        ]
        streak, _ = reading_streaks(read_days, today=sunday)
        if streak >= 2:
            blocks.append(_text(_fill(words["streak_line"], streak=streak)))
        read = _read_this_week(profile, since)
        if read:
            blocks += [_heading(words["read_heading"]), *read]
        finished = _finished_this_week(profile, since)
        titles = dict(
            Book.objects.filter(slug__in=finished, language=lang).values_list(
                "slug", "title"
            )
        )
        lines = [
            _fill(words["finished_line"], title=titles[s])
            for s in finished
            if s in titles
        ]
        if milestone := _milestone(profile, len(finished)):
            lines.append(_fill(words["milestone_line"], count=milestone))
        if lines:
            blocks.append(_text("\n\n".join(lines)))
        blocks += _next_step(profile, words, lang, cards, turn, finished)
        subject, preheader = words["subject"], words["preheader"]
    else:
        blocks = [
            _heading(words["quiet_heading"]),
            greeting,
            _text(words["quiet_text"]),
        ]
        if cards.get(("progress", profile.pk)):
            blocks.append(
                {
                    "type": BlockType.CONTINUE,
                    "heading": "",
                    "label": words["continue_label"],
                }
            )
        new = []
        if subscription.wants_stream("new_in_language"):
            new = _new_in_language(profile, lang, since, now)
        if new:
            blocks += [
                _heading(_fill(words["new_heading"], language=language_name(lang))),
                *new,
            ]
        elif picks := _suggestions(profile, lang, turn):
            blocks += [_heading(words["suggest_heading"]), *picks]
        subject, preheader = words["quiet_subject"], words["quiet_preheader"]

    blocks += [
        {
            "type": BlockType.BUTTON,
            "label": words["cta_label"],
            "path": words["cta_path"],
        },
        _text(f"{words['signoff']}\n{words['signature']}"),
    ]
    return {
        "subject": subject,
        "content": {"preheader": preheader, "blocks": blocks},
        "lang": lang,
        "cards": cards,
        "sunday": sunday,
    }


# --- Sending ------------------------------------------------------------------------


def send_due(profile, now: datetime | None = None) -> EmailMessage | None:
    """Send this reader's recap for the week, if it is due.

    ``None`` when it isn't their Sunday evening, they switched the recap off (or
    are suppressed), getting started isn't behind them, the recap has stopped,
    there are no words in their email language, or they have no deliverable
    address."""
    now = now or timezone.now()
    if not _in_window(now.astimezone(_zone(profile.timezone))):
        return None
    subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
    if not subscription.wants(EmailKind.LIFECYCLE, STEP):
        return None
    if not _getting_started_behind(profile, now) or stopped(profile):
        return None
    to_email = verified_email(profile)
    if not to_email:
        return None
    built = content(profile, subscription, now)
    if built is None:
        return None
    rendered = render_blocks(
        subject=built["subject"],
        content=built["content"],
        profile=profile,
        subscription=subscription,
        lang=built["lang"],
        cards=built["cards"],
    )
    return deliver(
        profile=profile,
        subscription=subscription,
        kind=EmailKind.LIFECYCLE,
        rendered=rendered,
        idempotency_key=idempotency_key(
            EmailKind.LIFECYCLE, f"{STEP}:{built['sunday'].isoformat()}", profile
        ),
        to_email=to_email,
        locale=built["lang"],
        lifecycle_step=STEP,
    )
