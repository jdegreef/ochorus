"""Reading-plan reminders — "today's reading" from a plan the reader started.

A reader who asked for email reminders on a plan (``PlanSchedule.email_reminder``,
chosen when they start it) gets that day's chapter by email at about their
reminder time (``remind_at``, "HH:MM" in their own wall-clock time). A time set
only for the calendar file's alerts never starts emails.
The ``send_email_cron`` pass runs every 15 minutes, so "about" means within one
pass; a send more than ``SEND_WINDOW`` late is dropped rather than arriving at
an odd hour.

Rules, in the order they're checked:

* only on the plan's reading days (daily / weekdays / Monday–Saturday — the
  same rule the calendar view lays the plan out with, ``lib/planSchedule.ts``);
* not on a day the reader has already read THIS plan (``plan_read_today``) —
  the reminder is for the day they'd otherwise miss, and reading another book
  doesn't stand in for the plan they asked to be reminded of;
* not once the plan is finished;
* after ``IDLE_DAYS`` days with no reading, reminders pause until they read
  again — a reminder nobody acts on turns into noise, and noise is how a reader
  unsubscribes from everything. The pause sends nothing: the gentle "your
  place is saved" email (``plan_paused``) is switched off (emails/retired.py),
  and comes back with it.

At most one plan email a day per PLAN (the idempotency key is the plan and
the local date), each at that plan's own time; when two are due in the same
pass, the plan started most recently goes first and the other follows on the
next pass. It is the reader's own request, so
it does NOT take the shared 20h lifecycle slot (``lifecycle.UNGATED_STEPS``),
and it has its own preference-centre stream, ``plan_reminders``.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import NamedTuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db.models import Q
from django.utils import timezone

from library.chapter_urls import chapter_segment
from library.models import Article, Book, Chapter, Plan, PlanDay
from reading.models import (
    PlanProgress,
    PlanSchedule,
    ReadingDay,
    ReadingProgress,
    WorkKind,
)

from . import links
from .models import (
    EmailKind,
    EmailMessage,
    EmailSubscription,
    SendStatus,
    idempotency_key,
)
from .recipient import verified_email
from .rendering import email_language, render_plan_reminder
from .retired import is_retired
from .sending import deliver

PLAN_REMINDER_STEP = "plan_reminder"
PLAN_PAUSED_STEP = "plan_paused"

#: A reminder later than this after its time is dropped, not sent late.
SEND_WINDOW = timedelta(hours=3)
#: Days without reading after which reminders pause.
IDLE_DAYS = 3


def reads_on(day: date, rule: str) -> bool:
    """Whether ``rule`` has a reading on ``day`` — the Python twin of the
    frontend's ``readsOn`` (lib/planSchedule.ts)."""
    weekday = day.weekday()  # Monday = 0 … Sunday = 6
    if rule == PlanSchedule.ReadingDays.WEEKDAYS:
        return weekday < 5
    if rule == PlanSchedule.ReadingDays.MONSAT:
        return weekday != 6
    return True


def _zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name) if name else ZoneInfo("UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def _remind_time(value: str) -> time | None:
    try:
        hours, minutes = (int(p) for p in value.split(":"))
        return time(hours, minutes)
    except (ValueError, TypeError):
        return None


class Due(NamedTuple):
    """The plan email due for a reader now: which step, plan, day, and date."""

    step: str
    plan: Plan
    day: PlanDay
    local_date: date
    #: The paused email's once-only anchor: the last day they read (or started).
    anchor: date | None = None


class Reminding(NamedTuple):
    """A plan that emails this reader: its schedule, progress, edition, next day."""

    schedule: PlanSchedule
    progress: PlanProgress
    plan: Plan
    day: PlanDay


def reminding_plans(profile, keep=lambda schedule: True):
    """The plans that send ``profile`` reminders, newest start first.

    A plan counts when its email switch is on with a time, it has been started,
    it has a published edition in the reader's READING language (an email
    language override doesn't change which edition they read; no English
    fallback: content in another language isn't what they started, CLAUDE.md
    content model), and it isn't finished. ``keep`` filters on the schedule
    before any plan is looked up, so the send pass skips plans outside their
    window cheaply. Shared by the send pass and Settings → Email's list, so the
    page names the plans that are set to mail. (The send pass's per-day rules
    still apply on top: reading days, already read today, the idle pause.)"""
    schedules = {
        s.plan_slug: s
        for s in PlanSchedule.objects.filter(profile=profile, email_reminder=True).exclude(remind_at="")
        if keep(s)
    }
    if not schedules:
        return
    progress = list(
        PlanProgress.objects.filter(profile=profile, plan_slug__in=schedules).order_by("-started_at")
    )
    lang = (profile.locale or "en").split("-")[0]
    plans = {
        plan.slug: plan
        for plan in Plan.objects.filter(
            slug__in=[pr.plan_slug for pr in progress], language=lang, is_published=True
        )
    }
    for pr in progress:
        plan = plans.get(pr.plan_slug)
        if plan is None:
            continue
        day = plan.days.exclude(day__in=set(pr.done or [])).order_by("day").first()
        if day is None:
            continue  # finished
        yield Reminding(schedules[pr.plan_slug], pr, plan, day)


def due_plan_email(profile, subscription, now: datetime) -> Due | None:
    """The plan email ``profile`` is due right now, or ``None``."""
    zone = _zone(profile.timezone)
    local_now = now.astimezone(zone)
    local_date = local_now.date()

    reminding = list(
        reminding_plans(
            profile,
            keep=lambda s: in_window(s.remind_at, local_now) and reads_on(local_date, s.reading_days),
        )
    )
    if not reminding:
        return None

    last_read = (
        ReadingDay.objects.filter(profile=profile).order_by("-day").values_list("day", flat=True).first()
    )

    for _schedule, p, plan, day in reminding:
        if plan_read_today(profile, p, plan, local_now, read_today=last_read == local_date):
            continue
        started = timezone.localtime(p.started_at, zone).date()
        anchor = max(d for d in (last_read, started) if d is not None)
        if (local_date - anchor).days >= IDLE_DAYS:
            # Paused: silent, unless the "paused" email is switched back on.
            # The pause still follows ANY reading: a reader who reads at all
            # is not a reader the reminders have lost.
            if is_retired(PLAN_PAUSED_STEP):
                continue
            due = Due(PLAN_PAUSED_STEP, plan, day, local_date, anchor)
        else:
            due = Due(PLAN_REMINDER_STEP, plan, day, local_date)
        # Sent earlier in this plan's window: let the next plan have its turn.
        if not _already_sent(profile, due):
            return due
    return None


def plan_read_today(profile, progress, plan: Plan, local_now: datetime, *, read_today: bool) -> bool:
    """Whether the reader has already read THIS plan today, in their own time.

    Reading is recorded per work, not per plan, so this asks the traces a plan
    day leaves: a day marked done (or the plan started) today moves the plan's
    own row; opening one of its chapters or articles moves that work's reading
    place (``ReadingProgress.client_updated_at``, the reader's clock). A
    devotional's dated day page (an "entry" day) leaves neither, only the day's
    lamp, so a plan with entry days still counts any reading today
    (``read_today``) as its own."""
    start = datetime.combine(local_now.date(), time(), tzinfo=local_now.tzinfo)
    end = start + timedelta(days=1)
    if start <= progress.updated_at < end:
        return True
    rows = list(plan.days.values_list("book_slug", "article_slug", "entry_date"))
    if read_today and any(entry for _, _, entry in rows):
        return True
    books = {book for book, article, entry in rows if book and not article and not entry}
    articles = {article for _, article, _ in rows if article}
    return (
        ReadingProgress.objects.filter(
            profile=profile, client_updated_at__gte=start, client_updated_at__lt=end
        )
        .filter(Q(kind=WorkKind.BOOK, book_slug__in=books) | Q(kind=WorkKind.ARTICLE, book_slug__in=articles))
        .exists()
    )


def in_window(remind_at: str, local_now: datetime) -> bool:
    """Whether ``local_now`` is within ``SEND_WINDOW`` after ``remind_at``."""
    at = _remind_time(remind_at)
    if at is None:
        return False
    due_at = datetime.combine(local_now.date(), at, tzinfo=local_now.tzinfo)
    return due_at <= local_now < due_at + SEND_WINDOW


def _reading_title(day: PlanDay, language: str) -> str:
    if day.kind == "entry":
        return _entry_title(day, language)
    if day.kind == "article":
        article = Article.objects.filter(slug=day.article_slug, language=language).only("h1").first()
        return article.h1 if article else ""
    from library.serializers import plan_day_label

    titles = list(
        Chapter.objects.filter(
            book__slug=day.book_slug, book__language=language, order__in=day.chapter_orders
        )
        .order_by("order")
        .values_list("title", flat=True)
    )
    # A run with a chapter missing is unresolved, as the plan page treats it.
    if len(titles) != len(day.chapter_orders):
        return ""
    return plan_day_label(titles)


def _entry_title(day: PlanDay, language: str) -> str:
    """A year-long devotional day's title (``Entry.title``), found exactly as
    the plan page finds it."""
    from library import daily_readings

    book = Book.objects.filter(slug=day.book_slug, language=language).first()
    entry = book and daily_readings.entry_on(book, day.entry_date, daily_readings.content_version())
    return entry.title if entry else ""


def day_path(plan: Plan, day: PlanDay) -> str:
    """The reader-site path for a plan day — the email twin of the frontend's
    ``planDayPath``: the chapter (or article, or a devotional's day page) with
    ``?plan=&day=`` so the page shows the plan's day bar and "mark day done"."""
    query = f"?plan={plan.slug}&day={day.day}"
    if day.kind == "entry":
        # One dated entry, on the book's day page — not its whole month.
        return links.localized(f"today/{day.book_slug}/?d={day.entry_date}&{query[1:]}", plan.language)
    if day.kind == "article":
        return links.localized(f"articles/{day.article_slug}/{query}", plan.language)
    segment = chapter_segment(day.book_slug, day.chapter_order or 1)
    return links.localized(f"books/{day.book_slug}/{segment}/{query}", plan.language)


def _key(profile, due: Due) -> str:
    discriminator = (
        # Once per idle stretch per reader, whichever plan noticed it.
        f"{PLAN_PAUSED_STEP}:{due.anchor.isoformat()}"
        if due.step == PLAN_PAUSED_STEP
        # Once a day per plan: each plan the reader asked about has its own.
        else f"{PLAN_REMINDER_STEP}:{due.plan.slug}:{due.local_date.isoformat()}"
    )
    return idempotency_key(EmailKind.LIFECYCLE, discriminator, profile)


def _already_sent(profile, due: Due) -> bool:
    return EmailMessage.objects.filter(idempotency_key=_key(profile, due), status=SendStatus.SENT).exists()


def _send(profile, subscription, due: Due) -> EmailMessage | None:
    key = _key(profile, due)
    # Already sent this one: skip before rendering, so the passes in the rest
    # of the window cost nothing and aren't counted as sends.
    if _already_sent(profile, due):
        return None
    to_email = verified_email(profile)
    if not to_email:
        return None
    total = due.plan.days.count()
    rendered = render_plan_reminder(
        profile,
        subscription,
        step=due.step,
        plan_title=due.plan.title,
        day=due.day.day,
        total=total,
        reading_title=_reading_title(due.day, due.plan.language),
        cta_path=day_path(due.plan, due.day),
    )
    return deliver(
        profile=profile,
        subscription=subscription,
        kind=EmailKind.LIFECYCLE,
        rendered=rendered,
        idempotency_key=key,
        to_email=to_email,
        locale=email_language(profile, subscription),
        lifecycle_step=due.step,
    )


def send_due(profile, now: datetime | None = None) -> EmailMessage | None:
    """Send the plan email this reader is due now, if any."""
    subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
    if not subscription.wants(EmailKind.LIFECYCLE, PLAN_REMINDER_STEP):
        return None
    due = due_plan_email(profile, subscription, now or timezone.now())
    if due is None:
        return None
    return _send(profile, subscription, due)


def candidates(now: datetime | None = None):
    """Profiles with an email-reminder plan whose time falls in the send window
    now, in their own time zone. The window test is cheap and done here, so a
    pass only does the real work for the few readers actually due — and never
    stops at an arbitrary cap with later readers starved."""
    now = now or timezone.now()
    seen: set[int] = set()
    out = []
    schedules = (
        PlanSchedule.objects.filter(email_reminder=True)
        .exclude(remind_at="")
        .select_related("profile")
        .order_by("profile_id")
    )
    for s in schedules.iterator():
        if s.profile_id in seen:
            continue
        if in_window(s.remind_at, now.astimezone(_zone(s.profile.timezone))):
            seen.add(s.profile_id)
            out.append(s.profile)
    return out
