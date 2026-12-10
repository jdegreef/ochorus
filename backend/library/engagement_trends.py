"""The weekly lines behind the Engagement page's pulse tiles.

Each series is oldest first and ends on the week in progress, on the same
Monday weeks as the weekly readers chart (``library.weeks``), so a tile's
points line up with the chart's bars.

Two tiles have no line on purpose. "Marked chapters" has none because a
reader's marks keep only a last-updated time, so there is no record of when
each was made. "Readers" has none of its own either; its history is
back-filled from the reading-day log (below), the one table that records
which day someone read.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta

from django.db.models import Count, Min, Q

from .weeks import day_of, start_of, week_start, week_starts, weekly_counts, weekly_sums

#: The rolling windows behind the "Active · 30d" line: six 30-day windows,
#: the last ending now, so its final point is the same window as the tile.
MONTH_WINDOWS = 6


def _running_total(now_total: int, new_per_week: list[int]) -> list[int]:
    """A running total that ends on ``now_total``, stepped back one week at a
    time by what that week added. Anything with no recorded start counts as
    having been there all along."""
    out, total = [], now_total
    for added in reversed(new_per_week):
        out.append(total)
        total -= added
    return out[::-1]


def distinct_readers(windows: dict) -> dict:
    """Readers who read on any day of each window, in one query. ``windows``
    maps a name to ``(first_day, last_day)``, both inclusive.

    From the reading-day log, which keeps every day a reader read; saved
    progress keeps only each work's latest touch, so a reader active in two
    weeks used to count in one. Only readers the Readers tile counts (they
    have saved progress), so an active count can never exceed it. The log
    can gain past days when someone signs up and their on-device reading is
    merged in: that is reading which really happened then, so past windows
    may rise a little after the fact."""
    from reading.models import ReadingDay, ReadingProgress

    if not windows:
        return {}
    lo = min(a for a, _ in windows.values())
    hi = max(b for _, b in windows.values())
    return ReadingDay.objects.filter(
        day__gte=lo, day__lte=hi, profile__in=ReadingProgress.objects.values("profile")
    ).aggregate(
        **{
            name: Count("profile", distinct=True, filter=Q(day__gte=a, day__lte=b))
            for name, (a, b) in windows.items()
        }
    )


def latest_day(now):
    """The last day a window "ending today" runs to. Reading days are each
    reader's local date and the site clock is UTC, so a reader east of UTC
    can already be on tomorrow; the current window takes them in."""
    return day_of(now) + timedelta(days=1)


def window(now, days: int, offset: int = 0) -> tuple:
    """``days`` days ending ``offset`` days ago, as ``(first, last)``. The
    current window (``offset`` 0) also takes in readers already on tomorrow."""
    end = day_of(now) - timedelta(days=offset)
    return (end - timedelta(days=days - 1), latest_day(now) if offset == 0 else end)


def weekly_active(now, weeks: int) -> list[dict]:
    """Readers who read in each charted week (each counts in every week they
    read), in one query. This week runs to ``latest_day``."""
    starts = week_starts(now, weeks)
    ends = [s + timedelta(days=6) for s in starts]
    ends[-1] = max(ends[-1], latest_day(now))
    counts = distinct_readers(
        {s.isoformat(): (s, e) for s, e in zip(starts, ends, strict=True)}
    )
    return [{"week": s.isoformat(), "readers": counts[s.isoformat()]} for s in starts]


def readers_per_work(now) -> tuple[dict, dict]:
    """Distinct readers per work ``(kind, slug)`` in the last 7 days and the 7
    before them, for Rising this week.

    Saved progress alone undercounts the earlier week: it keeps only each
    work's latest touch, so a reader on a book both weeks shows only in the
    later one. Reading sittings keep every sitting, so they bring that reader
    back. Their limits, stated rather than papered over: a sitting names only
    the work it was opened on (a work reached mid-sitting is seen through
    saved progress alone, so it can still read a little high), and older
    clients send no work at all. Each sitting falls in one week, by when the
    server last heard from it (``updated_at``, the server's clock rather than
    the device's)."""
    from reading.models import ReadingProgress, ReadingSession

    split, since = now - timedelta(days=7), now - timedelta(days=14)
    weeks: tuple[dict, dict] = (defaultdict(set), defaultdict(set))  # this, prev
    for profile, kind, slug, at in (
        ReadingSession.objects.filter(updated_at__gte=since, seconds__gt=0)
        .exclude(book_slug="")
        .exclude(kind="")
        .values_list("profile", "kind", "book_slug", "updated_at")
        .distinct()
    ):
        weeks[at < split][(kind, slug)].add(profile)
    for profile, kind, slug, at in ReadingProgress.objects.filter(
        updated_at__gte=since
    ).values_list("profile", "kind", "book_slug", "updated_at"):
        weeks[at < split][(kind, slug)].add(profile)
    this_week, prev_week = ({w: len(p) for w, p in week.items()} for week in weeks)
    return this_week, prev_week


def weekly_signups(starts, profiles=None) -> list[int]:
    """Accounts created in each week beginning ``starts``: the Users page's
    sign-up chart and the Registered users tile's line. ``profiles`` narrows
    the accounts counted (the Users page leaves the team's own out)."""
    from accounts.models import UserProfile

    base = UserProfile.objects.all() if profiles is None else profiles
    return weekly_counts(
        base.filter(created_at__gte=start_of(starts[0])).values_list(
            "created_at", flat=True
        ),
        starts,
    )


def pulse_trends(now, weeks: int, *, readers: int, users: int) -> dict:
    """``readers`` and ``users`` are the tiles' own totals, so each running
    total ends exactly on the number shown above it."""
    from reading.models import Favorite, ReadingDay, ReadingProgress, ReadingSession

    starts = week_starts(now, weeks)
    since = start_of(starts[0])

    hearts = weekly_counts(
        Favorite.objects.filter(created_at__gte=since).values_list(
            "created_at", flat=True
        ),
        starts,
    )
    reading_seconds = weekly_sums(
        ReadingSession.objects.filter(
            last_seen_at__gte=since, seconds__gt=0
        ).values_list("last_seen_at", "seconds"),
        starts,
    )
    new_users = weekly_signups(starts)
    # A reader's first reading day, from the streak log: when they arrived.
    # Only readers the tile counts (they have saved progress), who read in the
    # charted weeks and never before them, so the back-filled total can't
    # fall below zero or count anyone the tile doesn't.
    arrived = Counter(
        week_start(day)
        for day in ReadingDay.objects.filter(
            day__gte=starts[0], profile__in=ReadingProgress.objects.values("profile")
        )
        .exclude(
            profile__in=ReadingDay.objects.filter(day__lt=starts[0]).values("profile")
        )
        .values("profile")
        .annotate(first=Min("day"))
        .values_list("first", flat=True)
    )
    new_readers = [arrived.get(s, 0) for s in starts]

    # Six 30-day windows, the last the same window as the tile.
    offsets = [30 * i for i in range(MONTH_WINDOWS - 1, -1, -1)]
    counts = distinct_readers({str(off): window(now, 30, off) for off in offsets})

    return {
        "hearts": hearts,
        "reading_seconds": reading_seconds,
        "users": _running_total(users, new_users),
        "readers": _running_total(readers, new_readers),
        "active_30d": [
            {
                "end": (day_of(now) - timedelta(days=off)).isoformat(),
                "readers": counts[str(off)],
            }
            for off in offsets
        ],
    }


#: Join weeks the retention grid shows, and the weeks after joining it follows.
COHORT_WEEKS = 10
COHORT_SPAN = 9  # week 0 (the join week) to week 8
#: A join week with fewer people than this shows its size only, never shares:
#: one share of a group of three can point at a person.
COHORT_MIN_SIZE = 5


def retention_cohorts(now) -> dict:
    """Who stays: each of the last ``COHORT_WEEKS`` finished weeks' sign-ups,
    and how many of them read in each week after.

    Returns ``{min_size, rows}``; a row is ``{week, size, active}``.
    ``active[k]`` is how many of the week's sign-ups read in week ``k`` after
    it (0 is the join week itself), and runs only to the last FINISHED week:
    the week in progress would read as a drop. Below ``min_size`` people
    ``active`` is None, so nothing narrower than the floor leaves the server.

    Reading comes from the reading-day log, for readers with saved progress,
    as the weekly chart counts them. A reading day is the reader's own date
    while sign-up is on the site clock, so they can sit a day apart either
    way: a day counts from the day before sign-up on, and one that lands in
    the week before the join week counts as week 0. Reading merged in from
    earlier than that (on-device, before the account) is not retention.
    Two queries."""
    from accounts.models import UserProfile
    from reading.models import ReadingDay, ReadingProgress

    this_week = week_start(day_of(now))
    starts = week_starts(now, COHORT_WEEKS + 1)[:-1]  # finished weeks only
    joiners = UserProfile.objects.filter(
        created_at__gte=start_of(starts[0]), created_at__lt=start_of(this_week)
    )
    joined_on = {pk: day_of(at) for pk, at in joiners.values_list("pk", "created_at")}
    sizes = Counter(week_start(d) for d in joined_on.values())
    read: dict[tuple, set] = defaultdict(set)  # (join week, k) -> profiles
    for pk, day in ReadingDay.objects.filter(
        profile__in=joiners.values("pk"),
        day__gte=starts[0] - timedelta(days=1),
        day__lt=this_week,
    ).filter(profile__in=ReadingProgress.objects.values("profile")).values_list(
        "profile", "day"
    ):
        if day < joined_on[pk] - timedelta(days=1):
            continue
        week = week_start(joined_on[pk])
        k = max(0, (week_start(day) - week).days // 7)
        if k < COHORT_SPAN:
            read[(week, k)].add(pk)
    rows = []
    for week in starts:
        size = sizes.get(week, 0)
        seen = min(COHORT_SPAN, (this_week - week).days // 7)
        rows.append(
            {
                "week": week.isoformat(),
                "size": size,
                "active": [len(read[(week, k)]) for k in range(seen)]
                if size >= COHORT_MIN_SIZE
                else None,
            }
        )
    return {"min_size": COHORT_MIN_SIZE, "rows": rows}


#: How far back the reading-hours grid looks, and the fewest readers an hour
#: needs before it shows: below that, a lone night-owl's habit is visible.
HOURS_DAYS = 90
HOURS_MIN_READERS = 3


def reading_hours(now) -> dict:
    """When people read: minutes read in each weekday x hour over the last
    ``HOURS_DAYS`` days, on each reader's own clock.

    ``minutes[d][h]`` is Monday-first; None where fewer than
    ``HOURS_MIN_READERS`` readers read in that hour, so no cell describes
    one person. A sitting counts whole in the hour it started (sittings are
    short; splitting them across hours would add precision nobody acts on).
    Its start is the device's own time, converted into the reader's saved
    time zone (captured from the browser at sign-in). A reader with no zone
    yet can't be placed, so they're left out and counted in
    ``without_zone``, and the page says so.

    The zone is the reader's CURRENT one: a reader who moved since is placed
    on their new clock for older sittings too. Storing each sitting's offset
    would fix that, at the cost of a client change and a migration. A start
    in the future (a device clock set ahead) is dropped. One query, streamed."""
    from accounts.geo import zone_for
    from reading.models import ReadingSession

    minutes = [[0.0] * 24 for _ in range(7)]
    readers: dict[tuple, set] = defaultdict(set)
    placed, unplaced = set(), set()
    for profile, started, seconds, tz in (
        ReadingSession.objects.filter(
            seconds__gt=0,
            started_at__gte=now - timedelta(days=HOURS_DAYS),
            started_at__lte=now,
        )
        .values_list("profile", "started_at", "seconds", "profile__timezone")
        .iterator()
    ):
        zone = zone_for(tz)
        if zone is None:
            unplaced.add(profile)
            continue
        local = started.astimezone(zone)
        d, h = local.weekday(), local.hour
        minutes[d][h] += seconds / 60
        readers[(d, h)].add(profile)
        placed.add(profile)
    return {
        "days": HOURS_DAYS,
        "min_readers": HOURS_MIN_READERS,
        "readers": len(placed),
        "without_zone": len(unplaced),
        "minutes": [
            [
                # At least 1: an hour that cleared the floor was read in.
                max(1, round(minutes[d][h]))
                if len(readers[(d, h)]) >= HOURS_MIN_READERS
                else None
                for h in range(24)
            ]
            for d in range(7)
        ],
    }
