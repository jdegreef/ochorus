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

import uuid
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Exists, OuterRef, Sum
from django.utils import timezone

from accounts.geo import zone_for
from accounts.models import UserProfile
from library.models import Book, Plan, PlanDay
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
from .auto_emails import closing, language_name, new_works
from .blocks import BlockType, resolve
from .milestones import MILESTONES, finished_book_count
from .models import (
    EmailEvent,
    EmailKind,
    EmailMessage,
    EmailSubscription,
    EventType,
    SendStatus,
    idempotency_key,
    idempotency_key_of_outer_profile,
)
from .recipient import verified_email
from .rendering import email_language, fill_placeholders, render_blocks
from .sending import deliver, language_open
from .series_nudge import next_series_volume

STEP = "weekly_recap"

#: Sunday (``date.weekday()``), from this local time...
SEND_DAY = 6
SEND_FROM = time(18, 0)
#: ...until this one; a recap not sent by then waits for next week.
SEND_BY = time(22, 0)
#: When, in UTC, it can be Sunday evening anywhere: from 18:00 at UTC+14
#: (Sunday 04:00 UTC) to 22:00 at UTC-12 (Monday 10:00 UTC), as hours after
#: Sunday 00:00 UTC. Outside it a pass doesn't query at all.
_ANYWHERE_FROM, _ANYWHERE_BY = 4, 24 + 10
#: The goal the dashboard shows a reader who never set one (readingGoal.svelte.ts).
DEFAULT_GOAL = 4
#: No recap until getting started is this old, so they never share a week.
AFTER_GETTING_STARTED = timedelta(days=5)
#: Signed up this long ago, getting started is behind any reader: its window
#: closed, or it went out at least AFTER_GETTING_STARTED ago.
_SURELY_SETTLED = getting_started.AFTER + getting_started.WINDOW + AFTER_GETTING_STARTED
#: Recaps in a row with no reading and no opens before they stop.
STOP_AFTER = 4
#: Most works "what you read" lists.
READ_LIMIT = 3
#: Books a quiet week suggests, and how many of the library's first books
#: (in its own order) the suggestions rotate through, week to week.
SUGGEST_LIMIT = 3
SUGGEST_POOL = 24


def _zone(name: str) -> ZoneInfo:
    return zone_for(name) or ZoneInfo("UTC")


def _work(kind: str, slug: str, label: str = "") -> dict:
    return {"type": kind, "slug": slug, "label": label}


def _text(text: str) -> dict:
    return {"type": BlockType.TEXT, "text": text}


def _heading(text: str) -> dict:
    return {"type": BlockType.HEADING, "text": text}


def _continue(words: dict) -> dict:
    """The reader's book in progress, as a card (left out when there is none)."""
    return {"type": BlockType.CONTINUE, "heading": "", "label": words["continue_label"]}


# --- When -------------------------------------------------------------------------


def _in_window(local_now: datetime) -> bool:
    return local_now.weekday() == SEND_DAY and SEND_FROM <= local_now.time() < SEND_BY


def _week_key(sunday: date) -> str:
    """The idempotency discriminator of the recap for the week ending ``sunday``."""
    return f"{STEP}:{sunday.isoformat()}"


def candidates(now: datetime | None = None) -> list[UserProfile]:
    """Readers whose Sunday evening it is now, who want the recap and haven't
    had this week's. Cheap when nobody is due: outside the hours when it can be
    Sunday evening anywhere there is no query at all; inside them, the time zones
    in the window are worked out first (one row per zone), and readers are
    queried only for those."""
    now = now or timezone.now()
    utc = now.astimezone(UTC)
    hours = ((utc.weekday() - SEND_DAY) % 7) * 24 + utc.hour
    if not _ANYWHERE_FROM <= hours < _ANYWHERE_BY:
        return []
    zones = [
        name
        for name in UserProfile.objects.values_list("timezone", flat=True).distinct()
        if _in_window(now.astimezone(_zone(name)))
    ]
    if not zones:
        return []
    # Every zone in the window is on the same Sunday: two Sundays are a week apart.
    sunday = now.astimezone(_zone(zones[0])).date()
    # A FAILED send is retried on the next pass (deliver() reuses its row).
    sent = EmailMessage.objects.filter(
        status__in=(SendStatus.SENT, SendStatus.SKIPPED),
        idempotency_key=idempotency_key_of_outer_profile(
            EmailKind.LIFECYCLE, _week_key(sunday)
        ),
    )
    # A reader with no subscription row yet has every default, the recap on.
    unwanted = EmailSubscription.objects.filter(profile=OuterRef("pk")).exclude(
        EmailSubscription.wants_stream_q(STEP)
    )
    return list(
        UserProfile.objects.filter(
            timezone__in=zones,
            # Getting started is settled 9 days after sign-up at the earliest.
            created_at__lte=now - getting_started.AFTER - getting_started.WINDOW,
        )
        .exclude(Exists(sent))
        .exclude(Exists(unwanted))
        .order_by("pk")
    )


# --- Who ----------------------------------------------------------------------------


def _getting_started_behind(profile, now: datetime) -> bool:
    """Getting started is settled (sent, or its window passed) and, if it went
    out, at least :data:`AFTER_GETTING_STARTED` ago."""
    if now - profile.created_at >= _SURELY_SETTLED:
        return True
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
    if sent_at is None:
        return getting_started.settled(profile, now)
    return now - sent_at >= AFTER_GETTING_STARTED


def _recent_recaps(profile) -> list[datetime]:
    """When the reader's last :data:`STOP_AFTER` recaps went out, newest first."""
    return list(
        EmailMessage.objects.filter(
            recipient=profile,
            lifecycle_step=STEP,
            status=SendStatus.SENT,
            is_test=False,
        )
        .order_by("-sent_at")
        .values_list("sent_at", flat=True)[:STOP_AFTER]
    )


def stopped(profile) -> bool:
    """Whether the recap has stopped for this reader: the last
    :data:`STOP_AFTER` recaps went out, and
    in the weeks they covered and since, the reader neither read nor opened (or
    clicked) any email — four quiet weeks in a row. Weeks are the reader's own,
    Monday to Sunday in their time zone, as the recap draws them."""
    recent = _recent_recaps(profile)
    if len(recent) < STOP_AFTER:
        return False
    first = recent[-1]
    first_monday = first.astimezone(_zone(profile.timezone)).date() - timedelta(days=6)
    read = ReadingDay.objects.filter(profile=profile, day__gte=first_monday).exists()
    engaged = EmailEvent.objects.filter(
        message__recipient=profile,
        message__is_test=False,
        type__in=(EventType.OPENED, EventType.CLICKED),
        occurred_at__gte=first,
    ).exists()
    return not (read or engaged)


# --- What ---------------------------------------------------------------------------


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
    blocks = [_work(row["kind"], row["book_slug"]) for row in rows]
    if blocks:
        return blocks
    # Readers whose device sends no sessions still move their place in a book.
    slugs = (
        # The reader's own clock: a sync from another device moves updated_at.
        ReadingProgress.objects.filter(
            profile=profile, kind=WorkKind.BOOK, client_updated_at__gte=since
        )
        .order_by("-client_updated_at")
        .values_list("book_slug", flat=True)[:READ_LIMIT]
    )
    return [_work(BlockType.BOOK, slug) for slug in slugs]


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
    total = finished_book_count(profile)
    crossed = [m for m in MILESTONES if total - finished_this_week < m <= total]
    return max(crossed) if crossed else None


def _plan_in_progress(profile, lang: str) -> str | None:
    """The slug of the plan the reader started most recently and hasn't
    finished, when it is published in ``lang``."""
    progress = list(
        PlanProgress.objects.filter(profile=profile).order_by("-started_at")
    )
    if not progress:
        return None
    plans = dict(
        Plan.objects.filter(
            slug__in=[p.plan_slug for p in progress], language=lang, is_published=True
        ).values_list("slug", "pk")
    )
    days: dict[int, set[int]] = {}
    for plan_id, day in PlanDay.objects.filter(plan_id__in=plans.values()).values_list(
        "plan_id", "day"
    ):
        days.setdefault(plan_id, set()).add(day)
    for p in progress:
        plan_id = plans.get(p.plan_slug)
        if plan_id is not None and days.get(plan_id, set()) - set(p.done or []):
            return p.plan_slug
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
    count = min(SUGGEST_LIMIT, len(pool))
    return [
        _work(BlockType.BOOK, pool[(turn * SUGGEST_LIMIT + i) % len(pool)])
        for i in range(count)
    ]


def _next_step(
    profile, words: dict, lang: str, turn: int, finished: list[str], renders
) -> list[dict]:
    """The one thing to read next, as blocks under the "next step" heading: the
    first of these that has an edition in the email's language (``renders``)."""

    def options():
        series = next_series_volume(profile) if finished else None
        if series is not None and series[0].slug in finished:
            yield _work(BlockType.BOOK, series[1].slug, words["series_label"])
        yield _continue(words)
        if plan := _plan_in_progress(profile, lang):
            yield _work(BlockType.PLAN, plan, words["plan_label"])
        for pick in _suggestions(profile, lang, turn):
            yield {**pick, "label": words["suggest_label"]}

    step = next((b for b in options() if renders(b)), None)
    return [] if step is None else [_heading(words["next_heading"]), step]


def _active(
    profile, words, lang, *, today, week, read_days, since, turn, renders
) -> list[dict]:
    """The blocks of a week with reading, after the greeting."""
    count = len(read_days)
    goal = profile.weekly_goal or DEFAULT_GOAL
    caption = (
        words["goal_met"]
        if count >= goal
        else fill_placeholders(
            words["goal_line"], {"{count}": str(count), "{goal}": str(goal)}
        )
    )
    blocks = [
        *[_text(p) for p in words["paragraphs"]],
        {
            "type": BlockType.LAMPS,
            "days": "".join("1" if day in read_days else "0" for day in week),
            "labels": words["weekdays"],
            "caption": caption,
        },
    ]
    # The streak needs the days before this week too.
    history = ReadingDay.objects.filter(profile=profile, day__lte=today).values_list(
        "day", flat=True
    )
    streak, _ = reading_streaks(history, today=today)
    if streak >= 2:
        blocks.append(
            _text(fill_placeholders(words["streak_line"], {"{streak}": str(streak)}))
        )
    if read := [b for b in _read_this_week(profile, since) if renders(b)]:
        blocks += [_heading(words["read_heading"]), *read]
    finished = _finished_this_week(profile, since)
    titles = dict(
        Book.objects.filter(slug__in=finished, language=lang).values_list(
            "slug", "title"
        )
    )
    lines = [
        fill_placeholders(words["finished_line"], {"{title}": titles[s]})
        for s in finished
        if s in titles
    ]
    if milestone := _milestone(profile, len(finished)):
        lines.append(
            fill_placeholders(words["milestone_line"], {"{count}": str(milestone)})
        )
    if lines:
        blocks.append(_text("\n\n".join(lines)))
    return blocks + _next_step(profile, words, lang, turn, finished, renders)


def _quiet(
    profile, subscription, words, lang, *, since, now, turn, renders
) -> list[dict]:
    """The blocks of a week without reading, after the greeting."""
    blocks = [_text(words["quiet_text"])]
    if renders(book := _continue(words)):
        blocks.append(book)
    # What's new this week, unless they turned "new in your language" off.
    if subscription.wants_stream("new_in_language"):
        new = [b for b in new_works(lang, since, now, SUGGEST_LIMIT) if renders(b)]
        if new:
            heading = fill_placeholders(
                words["new_heading"], {"{language}": language_name(lang)}
            )
            return blocks + [_heading(heading), *new]
    if picks := [b for b in _suggestions(profile, lang, turn) if renders(b)]:
        blocks += [_heading(words["suggest_heading"]), *picks]
    return blocks


def content(
    profile, subscription, now: datetime | None = None, *, cards: dict | None = None
) -> dict | None:
    """The reader's recap for this Monday-to-Sunday week, so far — ``{"subject", "content",
    "lang", "sunday"}``, ``content`` in the designer's block format — or
    ``None`` when the email language has no words for it.

    ``cards`` is the sweep's library-card cache (see ``blocks.resolve``), so a
    book many readers are shown is looked up once. A heading is only added
    over cards that will render: a work with no edition in the email's language
    is left out when the email renders, and must not leave its heading bare."""
    now = now or timezone.now()
    lang = email_language(profile, subscription)
    words = copy_mod.LIFECYCLE[STEP].get(lang)
    if words is None:
        return None
    zone = _zone(profile.timezone)
    today = now.astimezone(zone).date()
    # The Sunday this Monday-to-Sunday week ends on: today, on a real send.
    # Earlier in the week it is the week so far, the days to come unlit.
    sunday = today + timedelta(days=6 - today.weekday())
    week = [sunday - timedelta(days=6 - i) for i in range(7)]
    since = datetime.combine(week[0], time.min, tzinfo=zone)
    turn = sunday.toordinal() // 7
    cards = {} if cards is None else cards

    def renders(block: dict) -> bool:
        return bool(resolve([block], lang, name="", cards=cards, profile=profile))

    read_days = set(
        ReadingDay.objects.filter(
            profile=profile, day__range=(week[0], today)
        ).values_list("day", flat=True)
    )
    if read_days:
        body = _active(
            profile,
            words,
            lang,
            today=today,
            week=week,
            read_days=read_days,
            since=since,
            turn=turn,
            renders=renders,
        )
        heading, subject, preheader = (
            words["heading"],
            words["subject"],
            words["preheader"],
        )
    else:
        body = _quiet(
            profile,
            subscription,
            words,
            lang,
            since=since,
            now=now,
            turn=turn,
            renders=renders,
        )
        heading, subject, preheader = (
            words["quiet_heading"],
            words["quiet_subject"],
            words["quiet_preheader"],
        )
    # {name} in the greeting is the merge tag for the reader's name (merge_tags.ALIASES).
    blocks = [_heading(heading), _text(words["greeting"]), *body, *closing(words)]
    return {
        "subject": subject,
        "content": {"preheader": preheader, "blocks": blocks},
        "lang": lang,
        "sunday": sunday,
    }


# --- Sending ------------------------------------------------------------------------


def send_due(
    profile, now: datetime | None = None, *, cards: dict | None = None
) -> EmailMessage | None:
    """Send this reader's recap for the week, if it is due.

    ``None`` when it isn't their Sunday evening, they switched the recap off (or
    are suppressed), getting started isn't behind them, the recap has stopped,
    there are no words in their email language, or they have no deliverable
    address. ``cards`` is the sweep's shared card cache (:func:`content`)."""
    now = now or timezone.now()
    if not _in_window(now.astimezone(_zone(profile.timezone))):
        return None
    subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
    if not subscription.wants(EmailKind.LIFECYCLE, STEP):
        return None
    if not language_open(profile, subscription):
        return None
    if not _getting_started_behind(profile, now):
        return None
    if stopped(profile):
        return None
    if email_language(profile, subscription) not in copy_mod.LIFECYCLE[STEP]:
        return None
    to_email = verified_email(profile)
    if not to_email:
        return None
    return _send(profile, subscription, to_email, now, cards=cards)


def _send(
    profile,
    subscription,
    to_email: str,
    now: datetime | None = None,
    *,
    cards: dict | None = None,
    test: bool = False,
) -> EmailMessage:
    """Build, render and deliver the recap: the week's, or a ``test`` one,
    which gets a fresh key so it can be repeated and never takes the week's."""
    cards = {} if cards is None else cards
    built = content(profile, subscription, now, cards=cards)
    rendered = render_blocks(
        subject=built["subject"],
        content=built["content"],
        profile=profile,
        subscription=subscription,
        lang=built["lang"],
        cards=cards,
    )
    week = _week_key(built["sunday"])
    return deliver(
        profile=profile,
        subscription=subscription,
        kind=EmailKind.LIFECYCLE,
        rendered=rendered,
        idempotency_key=idempotency_key(
            EmailKind.LIFECYCLE,
            f"{week}:test-{uuid.uuid4().hex}" if test else week,
            profile,
        ),
        to_email=to_email,
        locale=built["lang"],
        lifecycle_step=STEP,
        is_test=test,
    )


def send_test(profile) -> EmailMessage | None:
    """Send ``profile`` their recap now, as a test (``send_weekly_recaps --test-to``).

    The recap of the week so far, whatever the day, with none of the rules for
    the real send: not the Sunday-evening window, the recap preference, the
    wait after getting started, or the stop. A test (``is_test``) under a fresh
    key, so it can be repeated and never takes the week's real recap, counts
    towards the stop, or joins the metrics. Sending itself is unchanged: off
    when sending is off, and the allowlist applies. ``None`` when there are no
    words in the email language or no confirmed address."""
    subscription, _ = EmailSubscription.objects.get_or_create(profile=profile)
    if email_language(profile, subscription) not in copy_mod.LIFECYCLE[STEP]:
        return None
    to_email = verified_email(profile)
    if not to_email:
        return None
    return _send(profile, subscription, to_email, test=True)
