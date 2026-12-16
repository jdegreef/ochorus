"""The weekly recap — Sunday evening, the reader's week of reading.

One email a week, from 18:00 on Sunday in the reader's own time zone
(``UserProfile.timezone``; UTC when unknown). The cron runs every 15 minutes, so
it goes out on the first run in that window; a recap that can't go out before
:data:`SEND_BY` local time is dropped rather than arriving in the night. The week
is Monday to that Sunday for everyone, whatever day the reader's calendar starts
on (founder decision): it is the week that has just ended.

Two versions, by whether the reader read on any day of the week. Both are
warm and cheerful: a reader who read should feel they did something, one who
didn't should feel welcome back — never a broken streak, unlit lamps on a
quiet week, or "you missed…".

* **active** — a cheerful line, the week in figures (days read, the minutes
  when the sessions give some, the streak from 2 days), the seven reading
  lamps and the goal (``UserProfile.weekly_goal``, when the reader set one);
  a highlighted card for each book finished this week, the last carrying a
  milestone (``milestones.MILESTONES``) when one was crossed; then "Pick up
  where you left off": the book in progress they read most this week (else
  the one they last had in progress) as a progress card (its bar, chapter,
  what's next and Continue reading), and compact rows for up to two more works
  read this week. Only when nothing is left in progress, one next step: the
  next volume of a series finished this week, else the plan they are on, else
  a book to try. Then a small link to the library;
* **quiet** — a kind line, the book they are reading as a progress card (or,
  with nothing in progress, one book to try), and what is new in their
  language this week. A reader who switched off "new in your language" never
  gets that.

Who gets it: readers with the ``weekly_recap`` stream on (a reader who had
switched off the digest or milestones starts with it off, migration 0012) whose
getting started is behind them (:func:`getting_started.settled`) and at least
:data:`AFTER_GETTING_STARTED` old, so the two never land in the same week.
After :data:`STOP_AFTER` recaps with no reading and no opened or clicked email
since the first of them, it stops; reading again, or opening any email, starts
it again. A reader who was already four weeks quiet (no visit, reading or
opened email) before any recap went out, a long-dormant account when email was
switched on, gets none until they come back.

It is a LIFECYCLE email on its own clock, so it neither waits for nor takes the
shared 20h slot (``lifecycle.UNGATED_STEPS``). The words are app copy, in every
email language (``emails/copy.py`` ``weekly_recap``).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Exists, Max, OuterRef, Sum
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
from .auto_emails import language_name, new_works, signoff
from .blocks import (
    BlockType,
    book_place,
    latest_progress,
    prefetch_cards,
    resolve,
)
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
from .sending import deliver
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
#: No recap until getting started is this old, so they never share a week.
AFTER_GETTING_STARTED = timedelta(days=5)
#: Signed up this long ago, getting started is behind any reader: its window
#: closed, or it went out at least AFTER_GETTING_STARTED ago.
_SURELY_SETTLED = getting_started.AFTER + getting_started.WINDOW + AFTER_GETTING_STARTED
#: Recaps in a row with no reading and no opens before they stop.
STOP_AFTER = 4
#: Most compact rows under the main card.
ROW_LIMIT = 2
#: Most rows looked at to find those with a published edition.
_CANDIDATES = 10
#: The books to try a next step or a quiet week picks from (it shows the first
#: with an edition in the email's language), and how many of the library's
#: first books (in its own order) they rotate through, week to week.
SUGGEST_LIMIT = 3
SUGGEST_POOL = 24
#: Most new works a quiet week shows.
NEW_LIMIT = 3


def _zone(name: str) -> ZoneInfo:
    return zone_for(name) or ZoneInfo("UTC")


def _work(kind: str, slug: str, label: str = "") -> dict:
    return {"type": kind, "slug": slug, "label": label}


def _text(text: str) -> dict:
    return {"type": BlockType.TEXT, "text": text}


def _heading(text: str) -> dict:
    return {"type": BlockType.HEADING, "text": text}


def _fill(text: str, **values) -> str:
    return fill_placeholders(text, {f"{{{k}}}": str(v) for k, v in values.items()})


def _plural(words: dict, key: str, count: int, **values) -> str:
    """``key_one`` for 1, else ``key_other``. Two forms only: a language with
    more (Russian, Ukrainian, Arabic) words its ``_other`` so the number never
    changes the noun ("Дней чтения: {days}")."""
    return _fill(words[f"{key}_{'one' if count == 1 else 'other'}"], **values)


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


def _engaged_since(profile, *, read_from: date, opened_from: datetime) -> bool:
    """Whether the reader read on ``read_from`` (a day of their own) or later,
    or opened or clicked a real email at or after ``opened_from``."""
    read = ReadingDay.objects.filter(profile=profile, day__gte=read_from).exists()
    engaged = EmailEvent.objects.filter(
        message__recipient=profile,
        message__is_test=False,
        type__in=(EventType.OPENED, EventType.CLICKED),
        occurred_at__gte=opened_from,
    ).exists()
    return read or engaged


def stopped(profile, now: datetime | None = None) -> bool:
    """Whether the recap has stopped for this reader. Two ways:

    * the last :data:`STOP_AFTER` recaps went out, and in the weeks they
      covered and since, the reader neither read nor opened (or clicked) any
      email — four quiet weeks in a row. Weeks are the reader's own, Monday to
      Sunday in their time zone, as the recap draws them;
    * no recap has gone out yet, and the reader has already been quiet for
      :data:`STOP_AFTER` weeks: no visit while signed in, no reading and no
      opened email in that time. That is a long-dormant account the day email
      is switched on, which would otherwise get four recaps before the first
      rule could stop them. The quiet weeks start no earlier than the day the
      recap could first reach the reader (:data:`_SURELY_SETTLED` after
      sign-up), so a new reader who hasn't read yet still gets their four; a
      reader who has had a recap goes on to four under the first rule."""
    recent = _recent_recaps(profile)
    if len(recent) >= STOP_AFTER:
        first = recent[-1]
        first_monday = first.astimezone(_zone(profile.timezone)).date() - timedelta(
            days=6
        )
        return not _engaged_since(profile, read_from=first_monday, opened_from=first)
    if recent:
        return False
    now = now or timezone.now()
    since = now - timedelta(weeks=STOP_AFTER)
    if profile.created_at + _SURELY_SETTLED > since:
        return False
    if profile.last_seen_at and profile.last_seen_at >= since:
        return False
    local_since = since.astimezone(_zone(profile.timezone)).date()
    return not _engaged_since(profile, read_from=local_since, opened_from=since)


# --- What ---------------------------------------------------------------------------


#: The progress-row columns a work carries (``blocks.book_place`` reads them).
_PROGRESS_FIELDS = (
    "kind",
    "book_slug",
    "language",
    "chapter_order",
    "furthest_order",
    "pct",
    "finished_at",
    "last_finished_at",
    "restarted_at",
)


@dataclass
class _Work:
    """A book or sermon, in the edition the reader reads it in (which may not
    be the email's language), with their progress row (``None`` for none) and,
    once :func:`_published` has looked it up, its card."""

    kind: str
    slug: str
    edition: str
    progress: dict | None = None
    card: dict | None = None

    @classmethod
    def of(cls, progress: dict) -> _Work:
        return cls(
            progress["kind"], progress["book_slug"], progress["language"], progress
        )

    @property
    def title(self) -> str:
        return self.card["title"]

    @property
    def in_progress(self) -> bool:
        """A book with a place saved that isn't finished now (a reread is in
        progress again: ``ReadingProgress.is_finished_now``)."""
        if self.kind != WorkKind.BOOK or self.progress is None:
            return False
        p = self.progress
        return not ReadingProgress(
            finished_at=p.get("finished_at"),
            last_finished_at=p.get("last_finished_at"),
            restarted_at=p.get("restarted_at"),
        ).is_finished_now


def _published(works: list[_Work], cards: dict) -> list[_Work]:
    """The works with a published edition, their cards looked up together."""
    prefetch_cards([(w.kind, w.edition, w.slug) for w in works], cards)
    for work in works:
        work.card = cards.get((work.kind, work.edition, work.slug))
    return [w for w in works if w.card is not None]


def _minutes_this_week(profile, since: datetime) -> int:
    """The week's reading time in whole minutes (0 under half a minute, or
    when the reader's devices send no sessions)."""
    seconds = ReadingSession.objects.filter(
        profile=profile, last_seen_at__gte=since
    ).aggregate(total=Sum("seconds"))["total"]
    return round((seconds or 0) / 60)


def _works_this_week(profile, since: datetime, lang: str, cards: dict) -> list[_Work]:
    """The books and sermons the reader read this week that have a published
    edition: those they spent the most time in first (a sitting is counted for the work it was opened on),
    then any other whose place moved this week, most recent first. A place
    can move with no time counted (a device that sends no sessions, a book
    just opened), and it was still read."""
    by_time = (
        ReadingSession.objects.filter(
            profile=profile,
            last_seen_at__gte=since,
            kind__in=(WorkKind.BOOK, WorkKind.SERMON),
        )
        .exclude(book_slug="")
        .values("kind", "book_slug")
        .annotate(total=Sum("seconds"), language=Max("language"))
        .order_by("-total", "book_slug")
    )
    # The reader's own clock: a sync from another device moves updated_at.
    by_place = (
        ReadingProgress.objects.filter(
            profile=profile,
            kind__in=(WorkKind.BOOK, WorkKind.SERMON),
            client_updated_at__gte=since,
        )
        .order_by("-client_updated_at")
        .values("kind", "book_slug", "language")
    )
    rows = {}
    for row in [*by_time[:_CANDIDATES], *by_place[:_CANDIDATES]]:
        rows.setdefault((row["kind"], row["book_slug"]), row)
    progress = {
        (p["kind"], p["book_slug"]): p
        for p in ReadingProgress.objects.filter(
            profile=profile, book_slug__in=[slug for _, slug in rows]
        ).values(*_PROGRESS_FIELDS)
    }
    works = []
    for key, row in rows.items():
        p = progress.get(key)
        # The edition they read: their place in it, else the sitting's.
        edition = p["language"] if p else row["language"] or lang
        works.append(_Work(row["kind"], row["book_slug"], edition, p))
    return _published(works, cards)


def _finished_this_week(profile, since: datetime) -> dict[str, dict]:
    """The books the reader finished for the first time this week, by slug."""
    return {
        p["book_slug"]: p
        for p in ReadingProgress.objects.filter(
            profile=profile, kind=WorkKind.BOOK, finished_at__gte=since
        )
        .order_by("finished_at")
        .values(*_PROGRESS_FIELDS)
    }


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


def _progress_card(
    words: dict,
    work: _Work,
    cards: dict,
    *,
    finished: bool = False,
    quiet: bool = False,
    started: bool = False,
    row: bool = False,
) -> dict:
    """A work as a progress card. A book in progress gets its bar, "Chapter X
    of Y · N%", the chapter its button opens, and Continue reading, or Start
    reading when no place was ever saved and they didn't read it this week
    (``started``); on a ``quiet`` week, a cheer for how far they are. A book
    ``finished`` this week is celebrated in place of the progress lines. A
    sermon, or a book finished before, is the work alone; a book with no place
    saved opens its own page. A ``row`` is the compact form: its chapter and
    bar (a sermon: the word "Sermon"), and Open."""
    block = {
        "type": BlockType.PROGRESS,
        "kind": work.kind,
        "slug": work.slug,
        "edition": work.edition,
    }
    if finished:
        return {
            **block,
            "variant": "finished",
            "eyebrow": words["finished_eyebrow"],
            "note": words["finished_cheer"],
        }
    if row:
        card = _progress_card(words, work, cards, started=True)
        card.pop("next", None)
        if work.kind == WorkKind.SERMON:
            card["status"] = words["sermon_label"]
        return {**card, "variant": "row", "label": words["open_label"]}
    if not work.in_progress:
        if work.kind == WorkKind.BOOK and work.progress is None:
            return {**block, "label": words["continue_label"]}
        return block
    place = book_place(work.slug, work.edition, work.progress, cards)
    pct = place["pct"]
    if place["number"] and place["chapters"]:
        key = "chapter_pct_line" if pct else "chapter_line"
        block["status"] = _fill(
            words[key], chapter=place["number"], chapters=place["chapters"], pct=pct
        )
    if place["title"]:
        block["next"] = _fill(words["next_chapter"], title=place["title"])
    if quiet and pct:
        block["note"] = _fill(words["quiet_pct_line"], pct=pct)
    return {
        **block,
        "pct": str(pct) if pct else "",
        "label": words[
            "continue_label" if started or place["started"] else "start_label"
        ],
        "path": place["path"],
    }


def _stats(words: dict, *, days: int, minutes: int, streak: int, works: int) -> dict:
    """The week in figures: the days read, the minutes when there are some,
    and the streak only from 2 days (a broken one is never mentioned). When
    either is missing, the books and sermons read this week take its place,
    so a thin week still has a figure to be glad of rather than a gap."""
    figures = [(days, _plural(words, "stat_days", days))]
    if minutes:
        figures.append((minutes, _plural(words, "stat_minutes", minutes)))
    if streak >= 2:
        figures.append((streak, words["stat_streak"]))
    if len(figures) < 3 and works:
        figures.append((works, _plural(words, "stat_works", works)))
    return {
        "type": BlockType.STATS,
        "values": "|".join(str(value) for value, _ in figures),
        "labels": "|".join(label for _, label in figures),
    }


def _caption(words: dict, goal: int | None, count: int) -> str:
    """The line under the lamps: the reader's own goal, met or on its way; a
    reader who never set one has no "planned days" to count against."""
    if goal is None:
        return words["lamps_caption"]
    if count >= goal:
        return _plural(words, "goal_met", goal, goal=goal)
    return _fill(words["goal_line"], count=count, goal=goal)


def _next_step(profile, words, lang, turn, finished, renders) -> list[dict]:
    """Ready for your next one? One card for a reader with nothing left in
    progress, so the email never dead-ends: the next volume of a series
    finished this week, else the plan they are on, else a book to try; the
    first with an edition in the email's language (``renders``)."""

    def options():
        series = next_series_volume(profile) if finished else None
        if series is not None and series[0].slug in finished:
            yield _work(BlockType.BOOK, series[1].slug, words["series_label"])
        if plan := _plan_in_progress(profile, lang):
            yield _work(BlockType.PLAN, plan, words["plan_label"])
        for pick in _suggestions(profile, lang, turn):
            yield {**pick, "label": words["start_label"]}

    step = next((b for b in options() if renders(b)), None)
    return [] if step is None else [_heading(words["next_heading"]), step]


def _active(
    profile, words, lang, *, today, week, read_days, since, turn, cards, renders
) -> list[dict]:
    """The blocks of a week with reading, after the greeting."""
    # The streak needs the days before this week too.
    history = ReadingDay.objects.filter(profile=profile, day__lte=today).values_list(
        "day", flat=True
    )
    streak, _ = reading_streaks(history, today=today)
    read = _works_this_week(profile, since, lang, cards)
    blocks = [
        _text(words["active_text"]),
        _stats(
            words,
            days=len(read_days),
            minutes=_minutes_this_week(profile, since),
            streak=streak,
            works=len(read),
        ),
        {
            "type": BlockType.LAMPS,
            "days": "".join("1" if day in read_days else "0" for day in week),
            "labels": words["weekdays"],
            "caption": _caption(words, profile.weekly_goal, len(read_days)),
        },
    ]
    finished = _finished_this_week(profile, since)
    # Each book finished this week gets its card; the cheer is said once, on
    # the first, and the last carries a milestone (a single card: the
    # milestone in place of the cheer).
    done = _published([_Work.of(p) for p in finished.values()], cards)
    cheers = [_progress_card(words, work, cards, finished=True) for work in done]
    for card in cheers[1:]:
        del card["note"]
    if milestone := _milestone(profile, len(finished)):
        line = _fill(words["milestone_line"], count=milestone)
        if cheers:
            cheers[-1]["note"] = line
        else:
            cheers.append(_text(line))
    blocks += cheers

    works = [w for w in read if w.slug not in finished]
    # The main card: the book in progress they read most this week, else the
    # one they last had in progress, so it never drops out of sight.
    main = next((w for w in works if w.in_progress), None)
    if main is None and (latest := latest_progress(profile, cards)) is not None:
        waiting = _published([_Work.of({"kind": WorkKind.BOOK, **latest})], cards)
        main = waiting[0] if waiting and waiting[0].slug not in finished else None
    if main is not None:
        card = _progress_card(words, main, cards, started=main in works)
        blocks.append({**card, "heading": words["read_heading"]})
    rows = [w for w in works if w is not main and w.slug != getattr(main, "slug", None)]
    for i, work in enumerate(rows[:ROW_LIMIT]):
        card = _progress_card(words, work, cards, row=True)
        blocks.append({**card, "heading": words["also_heading"]} if i == 0 else card)
    if main is None:
        blocks += _next_step(profile, words, lang, turn, list(finished), renders)
    return blocks + [
        {
            "type": BlockType.LINK,
            # ``paragraphs`` is the one line before the link (tests_copy keeps
            # that key for every flat email).
            "text": words["paragraphs"][0],
            "label": words["cta_label"],
            "path": words["cta_path"],
        }
    ]


def _quiet(
    profile, subscription, words, lang, *, since, now, turn, cards, renders
) -> list[dict]:
    """The blocks of a week without reading, after the greeting: no lamps and
    no numbers about the week, only the book waiting for them (or one to
    try) and what is new."""
    progress = latest_progress(profile, cards)
    reading = (
        _published([_Work.of({"kind": WorkKind.BOOK, **progress})], cards)
        if progress
        else []
    )
    if reading:
        blocks = [
            _text(words["quiet_text"]),
            _progress_card(words, reading[0], cards, quiet=True),
        ]
    else:
        blocks = [_text(words["quiet_text_none"])]
        pick = next((b for b in _suggestions(profile, lang, turn) if renders(b)), None)
        if pick is not None:
            blocks += [
                _heading(words["try_heading"]),
                {**pick, "label": words["start_label"]},
            ]
    # What's new this week, unless they turned "new in your language" off.
    if subscription.wants_stream("new_in_language"):
        new = [b for b in new_works(lang, since, now, NEW_LIMIT) if renders(b)]
        if new:
            heading = _fill(words["new_heading"], language=language_name(lang))
            blocks += [_heading(heading), *new]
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
            cards=cards,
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
            cards=cards,
            renders=renders,
        )
        heading, subject, preheader = (
            words["quiet_heading"],
            words["quiet_subject"],
            words["quiet_preheader"],
        )
    # {name} in the greeting is the merge tag for the reader's name (merge_tags.ALIASES).
    blocks = [_heading(heading), _text(words["greeting"]), *body, signoff(words)]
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
    if not _getting_started_behind(profile, now):
        return None
    if stopped(profile, now):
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
