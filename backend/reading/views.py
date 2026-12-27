"""Authenticated API for a reader's own progress, highlights and notes.

Every endpoint requires a signed-in user and operates only on that user's rows
(scoped by their :class:`accounts.UserProfile`). The frontend mirrors the same
data in localStorage; these views are the synced source of truth. On first
sign-in the client POSTs its local state to :class:`MergeView`, which unions it
with anything already on the server (so nothing a reader did offline is lost) and
returns the merged whole.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, timedelta

from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import UserProfile
from common.params import clamp_int
from common.throttling import ScopedCacheThrottle
from library.models import Plan

from . import groups
from .marks import (
    clean_mark_list,
    clean_tombstones,
    from_legacy,
    reconcile_marks,
)
from .models import (
    Bookmark,
    ChapterMarks,
    CustomShelf,
    Favorite,
    FavoriteKind,
    JournalEntry,
    JournalKind,
    PlanProgress,
    PlanSchedule,
    PrayerGroup,
    ReadingDay,
    ReadingGroup,
    ReadingGroupMember,
    ReadingProgress,
    ReadingSession,
    Removal,
    WorkKind,
)
from .serializers import (
    BookmarkSerializer,
    ChapterMarksSerializer,
    CustomShelfSerializer,
    FavoriteSerializer,
    JournalEntrySerializer,
    PlanProgressSerializer,
    PlanScheduleSerializer,
    ReadingGroupSerializer,
    ReadingProgressSerializer,
)


def _profile(request) -> UserProfile:
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"supabase_uid": request.user.username, "email": request.user.email},
    )
    return profile


# Upper bound on days accepted in one activity merge — generous (well over a
# decade of daily reading) but finite, so an oversized bundle can't fan out.
MAX_ACTIVITY_MERGE = 6000

# Per-list cap on any other merge section (progress, marks, favorites, sermon
# marks, plan progress). Generous — no honest reader has 2,000 books, favorites,
# or annotated chapters — but finite, so even after the per-row guards a single
# oversized bundle can't fan the merge out into an unbounded number of writes.
MAX_MERGE_ROWS = 2000

# Slugs come from the URL (<slug:…>, unbounded) and from JSON payloads; the DB
# columns are SlugField(max_length=160). An over-long slug is a Postgres
# DataError (a 500) on write — reject/skip it. Chapter orders are 1-based; the
# ceiling stops an out-of-range int from becoming a PositiveInteger DataError.
SLUG_MAX = 160
MAX_CHAPTER_ORDER = 100_000


class _ReadingWriteThrottle(ScopedCacheThrottle):
    """Bounds how fast one signed-in account can mutate its reading state.

    These endpoints are ``IsAuthenticated``, so this caps a single account
    (keyed by user id); combined with the per-list merge caps it stops a scripted
    or compromised account from amplifying sync into unbounded DB writes.
    Generous enough that real highlight/scroll bursts never hit it — a bound, not
    access control (per-worker local-memory cache, like the search-click one)."""

    scope = "reading"


class _ReadingReadThrottle(ScopedCacheThrottle):
    """The same bound for READS of reading state (one per chapter open), on its
    own budget so they never eat into the write one — but still a ceiling:
    `_profile()` is a get_or_create, and an unbounded read path is a free loop."""

    scope = "reading-read"


def _valid_slug(slug) -> bool:
    """A non-empty slug that fits the SlugField columns (varchar(160))."""
    return isinstance(slug, str) and 0 < len(slug) <= SLUG_MAX


def _valid_order(value) -> int | None:
    """A parsed 1-based chapter order within bounds, or None. Chapters are
    1-based, so 0/negative is junk, and the ceiling keeps an out-of-range int
    from reaching the DB as a DataError."""
    try:
        order = int(value)
    except (TypeError, ValueError):
        return None
    return order if 1 <= order <= MAX_CHAPTER_ORDER else None


def _parse_day(value) -> date | None:
    """A 'YYYY-MM-DD' string → a date, or None if malformed."""
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _lang(value) -> str:
    """A language code coerced to a short string. A truthy non-string value (a
    number or list from a buggy client) would crash ``(x or "en")[:10]`` with a
    TypeError → 500, so anything but a non-empty string falls back to ``"en"``."""
    return value[:10] if isinstance(value, str) and value else "en"


def _as_dict(data) -> dict:
    """A request body coerced to a dict — a JSON array/scalar body (a stale or
    buggy client shape) becomes ``{}`` instead of 500ing on ``.get``. Only safe
    where an empty body is a harmless no-op (the merge, whose sections then
    default to ``[]``); see ``_dict_body`` for the mutating single-resource PUTs.
    """
    return data if isinstance(data, dict) else {}


def _dict_body(request) -> dict:
    """The PUT body as a dict, or a 400. A malformed (array/scalar) body must be
    *rejected*, not coerced to ``{}``: for marks an empty body means "delete this
    chapter's marks" and for progress it means "write default position", so
    coercing would turn a garbage request into silent data loss (a wiped
    highlight, a reset reading position) instead of a clean error."""
    if isinstance(request.data, dict):
        return request.data
    raise ValidationError("Expected a JSON object.")


# Generous upper bound on a plan's day number — well beyond any real plan
# (the longest today is ~36 days), so it never drops a legitimate completion,
# while still bounding the accepted set so a malformed payload can't store an
# unbounded list.
MAX_PLAN_DAYS = 1000


def _clean_done(value) -> set[int]:
    """A client 'done days' payload → a set of valid 1-based day numbers."""
    if not isinstance(value, list):
        return set()
    days = set()
    for v in value:
        try:
            n = int(v)
        except (TypeError, ValueError):
            continue
        if 1 <= n <= MAX_PLAN_DAYS:
            days.add(n)
    return days


def _upsert_plan_progress(profile, slug, done, started):
    """Merge one plan's progress into the reader's row and return it.

    ``done`` UNIONS with whatever the row already has and ``started`` takes the
    EARLIEST — the same lossless reconciliation whether the write comes from a
    live PUT or the sign-in merge, so a completion earned on any device is never
    lost. (The tradeoff: un-marking a day is therefore device-local and may not
    propagate — deliberately, since silently losing a day a reader completed is
    far worse than an un-check that doesn't sync.)

    The read-union-write runs inside a transaction with the row locked
    (``select_for_update``): without it, two devices PUTting at once can both read
    the same old ``done`` and the second write clobbers the first's union — losing
    a completed day, the exact thing this function promises never happens. On
    SQLite the lock is a no-op (single-writer already); on Postgres it serializes
    the two writers. Nested inside MergeView's atomic block it's just a savepoint.

    The row is CREATED first, unlocked, and only then locked and merged. Locking
    before creating was the bug: ``SELECT … FOR UPDATE`` on a row that does not
    exist yet locks nothing — there is no tuple to lock, and a plain
    ``FOR UPDATE`` takes no gap lock in Postgres. So for a plan's FIRST write
    both devices saw ``existing = None``, both skipped the union, and both tried
    to create; the loser caught the ``IntegrityError`` inside
    ``update_or_create``, re-fetched, and then applied its own ``defaults``
    verbatim — overwriting the winner's day instead of unioning it. The guarantee
    held only from the second write onward, which is precisely when nobody is
    racing.
    """
    with transaction.atomic():
        # get_or_create so there is always a tuple to lock. Its defaults are the
        # incoming values, which is correct for a genuine first write and
        # harmless for the loser of a race — the merge below runs either way.
        obj, created = PlanProgress.objects.get_or_create(
            profile=profile,
            plan_slug=slug,
            defaults={"started_at": started, "done": sorted(set(done))},
        )
        # Re-read under the lock even when we just created the row: between the
        # create and here, the device that lost the race may already have merged
        # into it.
        locked = PlanProgress.objects.select_for_update().get(pk=obj.pk)
        merged_done = set(done) | set(locked.done)
        merged_started = min(started, locked.started_at)
        if merged_done == set(locked.done) and merged_started == locked.started_at:
            # Nothing to add — the create already said it, or the write repeats
            # what the row holds (every sign-in merge resends each plan). No
            # save, so ``updated_at`` stays the time of the last real change:
            # the plan reminders read it as "this plan was read today".
            return locked
        locked.done = sorted(merged_done)
        locked.started_at = merged_started
        locked.save(update_fields=["done", "started_at", "updated_at"])
    return locked


# A wall-clock time, "HH:MM" — a plan schedule's reminder, a journal reminder's.
_TIME = r"(?:[01]\d|2[0-3]):[0-5]\d"
_HHMM = re.compile(rf"^{_TIME}$")
# How far ahead of the server a client clock may stamp a write. A device a
# little fast keeps its own stamp; one far ahead can't win every comparison
# for good (a future stamp would beat every honest write after it).
CLIENT_CLOCK_SKEW = timedelta(days=1)


def _client_dt(ms, now: datetime) -> datetime | None:
    """A client write's stamp (epoch ms) as a datetime, or None when it has none.

    One further ahead of the server than ``CLIENT_CLOCK_SKEW`` is a wrong clock,
    so the write counts as made now: held to the skew's edge instead, it would
    still beat every honest write for a day."""
    dt = _ms_to_dt(ms)
    return now if dt is not None and dt > now + CLIENT_CLOCK_SKEW else dt


def _clean_schedule(data: dict) -> dict:
    """A client schedule payload → valid model fields. Junk falls back to the
    defaults rather than failing the write: a bad start date is "none chosen",
    an unknown rule is daily, a malformed time is "none chosen"."""
    rule = data.get("reading_days")
    remind = data.get("remind_at")
    return {
        "start_on": _parse_day(data.get("start_on")),
        "reading_days": rule if rule in PlanSchedule.ReadingDays.values else PlanSchedule.ReadingDays.DAILY,
        "remind_at": remind if isinstance(remind, str) and _HHMM.match(remind) else "",
        # Only an explicit true: an older client that doesn't send it turns
        # email off, never on.
        "email_reminder": data.get("email_reminder") is True,
    }


# More plans than anyone schedules; the merge reads at most this many rows.
MAX_PLAN_SCHEDULES = 200


def _upsert_plan_schedule(profile, slug, data: dict, *, keep_server_when_unknown: bool):
    """Store one plan's schedule choices unless the server's are newer.

    Last write wins by the client clock that made each choice
    (``updated_at``, epoch ms) — choices replace each other, they don't merge.
    An equal stamp is the same choice arriving twice. ``keep_server_when_unknown``
    differs by caller, as for reading positions: a live PUT with no stamp is an
    older client acting now, but a MERGE row with none is a device's choices
    from before they synced — stale, so it never overwrites the account's."""
    now = datetime.now(UTC)
    client_dt = _client_dt(data.get("updated_at"), now)
    existing = PlanSchedule.objects.filter(profile=profile, plan_slug=slug).order_by().first()
    if existing:
        if client_dt is None and keep_server_when_unknown:
            return existing
        if client_dt is not None and existing.client_updated_at >= client_dt:
            return existing
    fields = {**_clean_schedule(data), "client_updated_at": client_dt or now}
    if existing:
        for k, v in fields.items():
            setattr(existing, k, v)
        existing.save()
        return existing
    # update_or_create, not create: two devices' first writes can race.
    obj, _ = PlanSchedule.objects.update_or_create(profile=profile, plan_slug=slug, defaults=fields)
    return obj


def _ms_to_dt(ms) -> datetime | None:
    """Interpret a client `updated_at` (epoch milliseconds) as an aware datetime."""
    try:
        return datetime.fromtimestamp(float(ms) / 1000.0, tz=UTC)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _passage(kind, slug, order, p) -> tuple[str, int, int] | None:
    """A place in a text — (kind, order, p) — validated, or None.

    `p` is bounded like the other integer columns (see MAX_CHAPTER_ORDER): an
    arbitrarily long run of digits would reach the DB as an integer-overflow
    DataError (a 500), and a paragraph index far beyond any real chapter is
    junk regardless. Shared by bookmarks and a journal entry's source.
    """
    k = _kind_or_none(kind)
    o = _valid_order(order)
    if k is None or not _valid_slug(slug) or o is None:
        return None
    if not isinstance(p, int) or isinstance(p, bool) or not 0 <= p <= MAX_CHAPTER_ORDER:
        return None
    return k, o, p


def _kind_or_none(value) -> str | None:
    """A valid WorkKind, defaulting to book when absent; None when invalid.

    Absent means an older client that predates sermons in the reading layer —
    its rows are book rows. An *unknown* value is a newer client than this
    server; misfiling that data under "book" would corrupt it, so callers
    reject (PUT) or skip (merge) instead.
    """
    if value in (None, ""):
        return WorkKind.BOOK
    return value if value in WorkKind.values else None


def _marks_from_payload(data) -> list[dict]:
    """Marks from a client payload — range shape, or converted legacy h/n."""
    if isinstance(data.get("marks"), list):
        return clean_mark_list(data["marks"])
    return from_legacy(data.get("highlights"), data.get("notes"))


def _now_ms() -> int:
    return int(datetime.now(UTC).timestamp() * 1000)


def _is_stale_against(tomb: Removal | None, client_dt: datetime | None) -> bool:
    """Is an incoming position / heart NOT newer than the reader's removal of it?

    An untimestamped write is stale by definition: it can't show it came after
    the removal, and the stale device re-uploading what it still holds — the
    case the tombstone exists for — is exactly the write that carries no newer
    clock.
    """
    return tomb is not None and (client_dt is None or client_dt <= tomb.removed_at)


def _tombstone(profile, domain, kind, slug, order=0, p=0) -> Removal | None:
    return Removal.objects.filter(
        profile=profile,
        domain=domain,
        kind=kind,
        slug=slug,
        chapter_order=order,
        paragraph_index=p,
    ).first()


def _record_removal(
    profile, domain, kind, slug, removed_at: datetime, *, live: bool, order=0, p=0
) -> bool:
    """Take a position, heart or bookmark off the reader's account, and leave a
    tombstone so a device that still holds it can't merge it back (see
    ``Removal``). ``order`` / ``p`` locate a bookmark; 0 for the others.

    A LIVE removal (the DELETE, made now by the reader's own tap) always
    applies. Its tombstone is stamped no earlier than the row's own client
    clock, so every stale copy of that row is covered even when the removing
    device's clock lags the one that last wrote it — otherwise a slow clock
    would leave the tombstone older than the very position it removed.

    A removal carried up LATE by the merge (made offline) is itself stale if
    the thing it removes is newer — a position read after it, or a heart saved
    after it — and is then not applied (False). A heart or a bookmark has no
    client clock of its own on the server, so its ``created_at`` stands in.

    The tombstone keeps the LATEST removal time, so an older removal arriving
    late can't narrow what a newer one covers.
    """
    with transaction.atomic():
        if domain == Removal.Domain.PROGRESS:
            rows = ReadingProgress.objects.filter(profile=profile, kind=kind, book_slug=slug)
            row = rows.first()
            row_at = row.client_updated_at if row else None
        elif domain == Removal.Domain.BOOKMARK:
            rows = Bookmark.objects.filter(
                profile=profile, kind=kind, book_slug=slug, chapter_order=order, paragraph_index=p
            )
            row = rows.first()
            row_at = row.created_at if row else None
        else:
            rows = Favorite.objects.filter(profile=profile, kind=kind, slug=slug)
            row = rows.first()
            row_at = row.created_at if row else None
        if row_at is not None and row_at > removed_at:
            if not live:
                return False
            removed_at = row_at
        rows.delete()
        tomb, created = Removal.objects.get_or_create(
            profile=profile,
            domain=domain,
            kind=kind,
            slug=slug,
            chapter_order=order,
            paragraph_index=p,
            defaults={"removed_at": removed_at},
        )
        if not created and tomb.removed_at < removed_at:
            tomb.removed_at = removed_at
            tomb.save(update_fields=["removed_at"])
    return True


def _removed_at(value) -> datetime:
    """The removing device's clock (epoch ms) for a live DELETE, else now."""
    now = datetime.now(UTC)
    return _client_dt(value, now) or now


def _progress_extras(data: dict) -> dict:
    """The optional progress fields a newer client sends — `furthest_order`,
    `pct` and the reread stamps `restarted_at` / `last_finished_at` (epoch ms)
    — validated; absent (an older client) stays None, which the upsert reads as
    "not reported"."""
    out = {}
    # These keep the LATEST any device reports, so a far-future one (a clock
    # set days ahead) would outrank every honest stamp — a restart no device
    # could finish. One beyond the skew a write's own stamp may have
    # (`CLIENT_CLOCK_SKEW`) is dropped as unreported, not clamped: the device
    # re-sends its stamp on every push, and a clamp to the moving "now" would
    # land a later value each time — a restart that creeps past every finish.
    # A stamp within the skew is kept as sent, for the same reason.
    latest_ok = datetime.now(UTC) + CLIENT_CLOCK_SKEW
    for field in ("restarted_at", "last_finished_at"):
        dt = _ms_to_dt(data.get(field))
        if dt is not None and dt <= latest_ok:
            out[field] = dt
    if data.get("furthest_order") is not None:
        out["furthest_order"] = clamp_int(
            data.get("furthest_order"), default=0, low=0, high=MAX_CHAPTER_ORDER
        )
    if data.get("pct") is not None:
        out["pct"] = clamp_int(data.get("pct"), default=0, low=0, high=100)
    return out


def _latest(a, b):
    """The later of two optional datetimes (None = not reported)."""
    if a is None:
        return b
    return a if b is None else max(a, b)


def _is_later(a, b) -> bool:
    """Is optional datetime ``a`` strictly later than ``b`` (None = never)?"""
    return a is not None and (b is None or a > b)


def _upsert_progress(profile, kind, slug, *, client_dt, **incoming):
    """Upsert one reading-position row, keeping the server's when it is newer.

    The recency rule is SHARED by the live PUT and the sign-in merge so both
    resolve a conflict identically: a stale device — a backgrounded tab flushing
    a debounced push, an old localStorage bundle — can't rewind a position a
    newer device already recorded. It compares the incoming ``client_dt`` against
    the row's stored ``client_updated_at`` (both client-clock) rather than the
    server's ``updated_at`` (auto_now); comparing to the server clock would freeze
    any device whose clock lags the server, since after each save the server time
    is ~now and the lagging device's next timestamp is behind it.

    Progress is last-write-wins, not a union, so no row lock is needed: a race
    just picks a momentary winner and self-heals on the next read (contrast marks
    / plan progress, which union and so must lock — see ``_upsert_marks_locked``).

    ``keep_server_when_unknown`` differs by caller. The live PUT passes False: a
    PUT is an ACTIVE write, and an old client that sends no timestamp must still
    be able to save. The merge passes True: an untimestamped bundle is stale local
    state, so it must not overwrite a newer server position it can't out-date.

    ``finished_at`` is resolved SEPARATELY from the position, and it UNIONS: the
    earliest non-null wins and a write that omits it never clears it, so a
    completion earned on any device survives (the same lossless rule as plan days
    and favorites). Keeping it independent of the recency rule matters — a device
    that reaches the end has, by definition, the furthest position, but a stale
    late push finishing an already-advanced work must still land its finish
    without rewinding the position, and an explicit un-finish must clear even
    when its position is stale. ``clear_finished`` (an explicit un-finish) is the
    one thing that clears it; like un-favoriting it is a live-only signal the
    merge never carries.

    ``finished_at`` is therefore the FIRST completion — history, which a reread
    never takes away. Starting a finished work again is ``restarted_at`` and
    finishing that reread is ``last_finished_at``; each keeps the LATEST any
    device reports and an omitted one never clears, so the work's status is
    whichever came last (the client's ``isFinishedNow``). A device still
    holding only the old finish can't re-mark a reread finished: its
    ``finished_at`` is older than the restart. An un-finish on a work that was
    restarted clears only the reread's finish (back to rereading); on one never
    restarted it clears the finish outright, as before.

    ``furthest_order`` (the furthest chapter reached) is resolved apart from
    the position too, and only GROWS: the highest any device reports wins, and
    a write that omits it (an older client) leaves it alone. A peek ahead is
    not "reaching", so a stale device still holding a later ``chapter_order``
    can't advance it — only what the device itself calls furthest can. ``pct``
    (percent through the work) describes the position, so it is kept or
    replaced with it.

    A position the reader REMOVED from their shelf (a ``Removal`` tombstone) is
    only re-created by a write newer than the removal — they read it again.
    Anything older is a stale device re-uploading what it still holds: it is
    dropped and None comes back. A newer write clears the tombstone.
    """
    tomb = _tombstone(profile, Removal.Domain.PROGRESS, kind, slug)
    if tomb is not None:
        if _is_stale_against(tomb, client_dt):
            return None
        tomb.delete()

    existing = ReadingProgress.objects.filter(profile=profile, kind=kind, book_slug=slug).first()
    values = _resolve_progress(existing, client_dt=client_dt, **incoming)
    if existing is not None and not values.keys() >= _POSITION_FIELDS:
        # Only what is apart from the position changed, if anything.
        if values:
            for field, value in values.items():
                setattr(existing, field, value)
            existing.save(update_fields=list(values))
        return existing
    obj, _ = ReadingProgress.objects.update_or_create(
        profile=profile, kind=kind, book_slug=slug, defaults=values
    )
    return obj


#: What a write that wins the position always carries (see _resolve_progress).
_POSITION_FIELDS = {"chapter_order", "paragraph_index"}


def _resolve_progress(
    existing: ReadingProgress | None,
    *,
    language,
    chapter_order,
    paragraph_index,
    client_dt,
    keep_server_when_unknown,
    finished_at=None,
    clear_finished=False,
    furthest_order=None,
    pct=None,
    restarted_at=None,
    last_finished_at=None,
) -> dict:
    """The column values a write should store, by the rules ``_upsert_progress``
    documents: every column when its position wins (or there is no row yet), only
    the changed ones apart from the position when it is stale, ``{}`` for nothing.
    Touches no database, so the sign-in merge can decide a whole shelf at once."""
    # Resolve the finished state first, independently of the position below.
    server_finished = existing.finished_at if existing else None
    server_restarted = existing.restarted_at if existing else None
    server_last_finished = existing.last_finished_at if existing else None
    resolved_restarted = _latest(server_restarted, restarted_at)
    resolved_last_finished = _latest(server_last_finished, last_finished_at)
    if server_finished and finished_at:
        resolved_finished = min(server_finished, finished_at)
    else:
        resolved_finished = server_finished or finished_at
    if clear_finished:
        # Undo a reread's finish, or — never restarted — the finish itself.
        resolved_last_finished = None
        if resolved_restarted is None:
            resolved_finished = None

    # Does this write START the current read-through — a restart newer than the
    # server's, and newer than every finish (a stale restart that a later finish
    # already closed starts nothing)?
    starts_read = _is_later(restarted_at, server_restarted) and _is_later(
        restarted_at, _latest(resolved_finished, resolved_last_finished)
    )

    # The furthest chapter reached: the higher of the two, never lowered —
    # within one read-through. A write starting a new one replaces the
    # server's; a write from an EARLIER read-through (a device that never saw
    # the restart) can't raise it.
    server_furthest = existing.furthest_order if existing else 0
    if starts_read:
        resolved_furthest = furthest_order if furthest_order is not None else server_furthest
    elif _is_later(server_restarted, restarted_at):
        resolved_furthest = server_furthest
    else:
        resolved_furthest = max(server_furthest, furthest_order or 0)

    # Is the incoming POSITION stale (the stored one is at least as new)? Either
    # the stored client-clock is at or ahead of the incoming one, or the incoming
    # carries no clock and the caller keeps the server's in that case (the merge).
    position_stale = False
    if existing:
        stored = existing.client_updated_at
        position_stale = (stored is not None and client_dt is not None and stored >= client_dt) or (
            client_dt is None and keep_server_when_unknown
        )
        # A write that STARTS a new read-through carries its position, however
        # its clock compares: the furthest above restarts with it, and keeping
        # the old read-through's place beside the new furthest would mix the two.
        if starts_read:
            position_stale = False

    if position_stale:
        # Keep the server's newer position, but still apply a finished change —
        # finishing/un-finishing is resolved apart from the position for exactly
        # this case (a stale position must not rewind, yet the finish must land).
        # `position_stale` is only ever set inside `if existing:`, so it's here.
        # The furthest chapter unions the same way.
        values = {
            field: resolved
            for field, server_value, resolved in (
                ("finished_at", server_finished, resolved_finished),
                ("restarted_at", server_restarted, resolved_restarted),
                ("last_finished_at", server_last_finished, resolved_last_finished),
                ("furthest_order", server_furthest, resolved_furthest),
            )
            if resolved != server_value
        }
        # The SAME position (same client clock), now measured: its percent is
        # news, not staleness.
        if (
            pct is not None
            and client_dt is not None
            and existing.client_updated_at == client_dt
            and pct != existing.pct
        ):
            values["pct"] = pct
        return values

    return {
        "language": language,
        "chapter_order": chapter_order,
        "paragraph_index": paragraph_index,
        # A restart on an older clock (it lands anyway, above) doesn't move
        # the clock back: else a stale retry from the old read-through
        # would win on its clock.
        "client_updated_at": _latest(existing.client_updated_at, client_dt)
        if existing and starts_read
        else client_dt,
        "finished_at": resolved_finished,
        "restarted_at": resolved_restarted,
        "last_finished_at": resolved_last_finished,
        "furthest_order": resolved_furthest,
        "pct": pct,
    }


def _upsert_marks_locked(profile, kind, slug, order, *, language, marks, tombs, now_ms):
    """Reconcile one chapter's marks into the reader's row under a row lock.

    Same create-then-lock-then-reconcile shape (and reasoning) as
    ``_upsert_plan_progress``: without the lock two devices merging at once both
    read the same server marks and the second write clobbers the first's union,
    dropping a highlight the merge promises never to drop. The row is created
    first (so there is a tuple to lock — ``SELECT … FOR UPDATE`` on a not-yet-
    existing row locks nothing), then locked and reconciled. Returns the row, or
    None when nothing remains to store.

    An empty incoming (no marks, no tombstones) is a no-op — it neither adds nor
    deletes — so the existing row is returned untouched without taking the lock.
    """
    if not marks and not tombs:
        return ChapterMarks.objects.filter(
            profile=profile, kind=kind, book_slug=slug, chapter_order=order
        ).first()
    with transaction.atomic():
        obj, _ = ChapterMarks.objects.get_or_create(
            profile=profile,
            kind=kind,
            book_slug=slug,
            chapter_order=order,
            defaults={"language": language, "marks": [], "deleted": {}},
        )
        locked = ChapterMarks.objects.select_for_update().get(pk=obj.pk)
        server_marks = locked.marks or from_legacy(locked.highlights, locked.notes)
        merged, merged_tombs = reconcile_marks(
            server_marks, locked.deleted or {}, marks, tombs, now_ms
        )
        # Keep an empty row alive while it still carries tombstones — dropping it
        # would let a stale device re-push the deleted marks and win.
        if not merged and not merged_tombs:
            locked.delete()
            return None
        locked.language = language
        locked.marks = merged
        locked.deleted = merged_tombs
        locked.highlights = []
        locked.notes = {}
        locked.save(
            update_fields=["language", "marks", "deleted", "highlights", "notes", "updated_at"]
        )
    return locked


class StateView(APIView):
    """The reader's entire synced state — every progress row and chapter's marks.

    Used to hydrate the client on sign-in and to power the "Continue reading"
    lists. Small by construction (a handful of books per reader).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = _profile(request)
        return Response(_serialize_state(profile))


class ProgressView(APIView):
    """Read or upsert the reader's position in one book."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def get_throttles(self):
        # A read happens on every chapter open: its own budget, not the writes'.
        if self.request.method == "GET":
            return [_ReadingReadThrottle()]
        return super().get_throttles()

    def get(self, request, slug):
        """The account's synced position in one work — what another device last
        pushed. The reader asks on chapter open to offer "continue where you
        left off"; before this the only pull was the whole-state merge at
        sign-in, so a second device never learned the first had moved on."""
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        kind = _kind_or_none(request.query_params.get("kind"))
        if kind is None:
            return Response({"detail": "Unknown kind."}, status=400)
        profile = _profile(request)
        obj = ReadingProgress.objects.filter(profile=profile, kind=kind, book_slug=slug).first()
        if obj is None:
            return Response({"detail": "No position."}, status=404)
        return Response(ReadingProgressSerializer(obj).data)

    def put(self, request, slug):
        profile = _profile(request)
        data = _dict_body(request)
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        kind = _kind_or_none(request.query_params.get("kind") or data.get("kind"))
        if kind is None:
            return Response({"detail": "Unknown kind."}, status=400)
        now = datetime.now(UTC)
        obj = _upsert_progress(
            profile,
            kind,
            slug,
            language=_lang(data.get("language")),
            chapter_order=clamp_int(data.get("chapter_order"), default=1, low=1, high=MAX_CHAPTER_ORDER),
            paragraph_index=clamp_int(data.get("paragraph_index"), default=0, high=MAX_CHAPTER_ORDER),
            client_dt=_client_dt(data.get("updated_at"), now),
            # An active write: an old client without a timestamp must still save.
            keep_server_when_unknown=False,
            # `finished_at` (epoch ms) marks the work finished; `unfinish` clears
            # it. A plain position save carries neither and leaves it untouched.
            finished_at=_client_dt(data.get("finished_at"), now),
            clear_finished=bool(data.get("unfinish")),
            **_progress_extras(data),
        )
        if obj is None:
            # Removed from the shelf after this position was taken: a stale
            # push. Not an error — the client's next merge drops it locally.
            return Response({"removed": True})
        return Response(ReadingProgressSerializer(obj).data)

    def delete(self, request, slug):
        """Remove this work from the reader's shelf (the Bookshelf's "Remove"):
        drop the position and leave a tombstone so it stays removed across
        devices. ``?at=`` is the removing device's clock (epoch ms). 204 either
        way."""
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        kind = _kind_or_none(request.query_params.get("kind"))
        if kind is None:
            return Response({"detail": "Unknown kind."}, status=400)
        _record_removal(
            _profile(request),
            Removal.Domain.PROGRESS,
            kind,
            slug,
            _removed_at(request.query_params.get("at")),
            live=True,
        )
        return Response(status=204)


class MarksView(APIView):
    """Sync the reader's marks for one chapter.

    A client that speaks the tombstone protocol (it sends a ``deleted`` list, even
    an empty one) is UNIONED with the server row, so a highlight another device
    added since this one last synced is never clobbered by a full-list push; that
    client's own deletions ride in ``deleted``. A client that sends no ``deleted``
    key is an older bundle that relies on replace-for-delete — it keeps the
    previous blind-replace behaviour so its deletions still land. The compat
    branch ages out with those bundles.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, slug, order):
        profile = _profile(request)
        data = _dict_body(request)
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        if _valid_order(order) is None:
            return Response({"detail": "Invalid chapter order."}, status=400)
        kind = _kind_or_none(request.query_params.get("kind") or data.get("kind"))
        if kind is None:
            return Response({"detail": "Unknown kind."}, status=400)
        marks = _marks_from_payload(data)

        # Legacy client (no `deleted` key): blind replace, exactly as before — an
        # empty list still means "delete this chapter's marks".
        if not isinstance(data.get("deleted"), (list, dict)):
            if not marks:
                ChapterMarks.objects.filter(
                    profile=profile, kind=kind, book_slug=slug, chapter_order=order
                ).delete()
                return Response({"marks": []})
            obj, _ = ChapterMarks.objects.update_or_create(
                profile=profile,
                kind=kind,
                book_slug=slug,
                chapter_order=order,
                defaults={
                    "language": _lang(data.get("language")),
                    "marks": marks,
                    "highlights": [],
                    "notes": {},
                },
            )
            return Response(ChapterMarksSerializer(obj).data)

        # Tombstone protocol: reconcile under a row lock (the shared helper) so two
        # devices' concurrent merges can't lose one another's marks. None back means
        # the chapter has neither marks nor tombstones left.
        row = _upsert_marks_locked(
            profile,
            kind,
            slug,
            order,
            language=_lang(data.get("language")),
            marks=marks,
            tombs=clean_tombstones(data.get("deleted")),
            now_ms=_now_ms(),
        )
        if row is None:
            return Response({"marks": []})
        return Response(ChapterMarksSerializer(row).data)


class SermonMarksView(APIView):
    """COMPAT SHIM for pre-unification clients (PR #293's deployed bundle).

    Sermon marks now live in ChapterMarks(kind="sermon", chapter_order=1);
    this keeps the old URL and payload shape working for stale PWA bundles so
    their pushes keep syncing until they pick up the new build. Retire once
    old bundles have aged out.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, slug):
        profile = _profile(request)
        data = _dict_body(request)
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        marks = _marks_from_payload(data)

        if not marks:
            ChapterMarks.objects.filter(
                profile=profile, kind=WorkKind.SERMON, book_slug=slug, chapter_order=1
            ).delete()
            return Response({"marks": []})

        obj, _ = ChapterMarks.objects.update_or_create(
            profile=profile,
            kind=WorkKind.SERMON,
            book_slug=slug,
            chapter_order=1,
            defaults={
                "language": _lang(data.get("language")),
                "marks": marks,
                "highlights": [],
                "notes": {},
            },
        )
        return Response(_legacy_sermon_shape(obj))


class FavoriteView(APIView):
    """Save / unsave one favorite (an author, book, plan, sermon, topic,
    article or quote — see FavoriteKind)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, kind, slug):
        if kind not in FavoriteKind.values:
            return Response({"detail": "Unknown kind."}, status=400)
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        profile = _profile(request)
        # A live heart is always a new act: it lifts any earlier removal.
        Removal.objects.filter(
            profile=profile, domain=Removal.Domain.FAVORITE, kind=kind, slug=slug
        ).delete()
        obj, _ = Favorite.objects.get_or_create(
            profile=profile, kind=kind, slug=slug
        )
        return Response(FavoriteSerializer(obj).data)

    def delete(self, request, kind, slug):
        if kind not in FavoriteKind.values:
            return Response({"detail": "Unknown kind."}, status=400)
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        # Delete AND tombstone, so another device still holding the heart can't
        # merge it back (see Removal). `?at=` is the device's clock (epoch ms).
        _record_removal(
            _profile(request),
            Removal.Domain.FAVORITE,
            kind,
            slug,
            _removed_at(request.query_params.get("at")),
            live=True,
        )
        return Response(status=204)


def _bookmark_fields(data) -> dict:
    """The cached display fields from a bookmark payload, bounded to the columns."""
    return {
        "bm_id": str(data.get("bm_id") or "")[:80],
        "snippet": str(data.get("snippet") or "")[:300],
        "title": str(data.get("title") or "")[:300],
    }


class BookmarksView(APIView):
    """Save / unsave one bookmark — a paragraph the reader saved on purpose.

    Add/remove like :class:`FavoriteView`: PUT the position to save it (with its
    cached snippet/title), DELETE to remove it — which, like un-hearting, leaves
    a tombstone so the removal sticks across devices. Identity is the position,
    so saving the same paragraph twice keeps one row (its display text
    refreshed).
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, kind, slug, order, p):
        loc = _passage(kind, slug, order, p)
        if loc is None:
            return Response({"detail": "Invalid bookmark."}, status=400)
        k, o, pi = loc
        profile = _profile(request)
        # A live save is always a new act: it lifts any earlier removal.
        Removal.objects.filter(
            profile=profile,
            domain=Removal.Domain.BOOKMARK,
            kind=k,
            slug=slug,
            chapter_order=o,
            paragraph_index=pi,
        ).delete()
        obj, _ = Bookmark.objects.update_or_create(
            profile=profile,
            kind=k,
            book_slug=slug,
            chapter_order=o,
            paragraph_index=pi,
            defaults=_bookmark_fields(_dict_body(request)),
        )
        return Response(BookmarkSerializer(obj).data)

    def delete(self, request, kind, slug, order, p):
        loc = _passage(kind, slug, order, p)
        if loc is None:
            return Response({"detail": "Invalid bookmark."}, status=400)
        k, o, pi = loc
        # Delete AND tombstone the spot, so another device still holding the
        # bookmark can't merge it back (see Removal). `?at=` is the device's clock.
        _record_removal(
            _profile(request),
            Removal.Domain.BOOKMARK,
            k,
            slug,
            _removed_at(request.query_params.get("at")),
            live=True,
            order=o,
            p=pi,
        )
        return Response(status=204)


# --- Journal (the Notebook's own notes and prayers) ---------------------------

# A client id: the frontend mints `<base36 time>-<random>`; anything URL-safe
# up to the column width is accepted, anything else is junk.
_JOURNAL_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
# Column / anti-abuse bounds. Generous for real writing (a long prayer journal
# entry is a few thousand characters), finite so one account can't store MBs.
JOURNAL_BODY_MAX = 20_000
JOURNAL_ANSWER_MAX = 10_000
MAX_JOURNAL_ENTRIES = 5_000
_JOURNAL_REMIND = re.compile(rf"^(daily|weekly-[0-6])@{_TIME}$")
MAX_JOURNAL_UPDATES = 50
JOURNAL_UPDATE_MAX = 2_000


def _journal_updates(value) -> list:
    """A prayer's follow-ups → a bounded list of {at, text}; junk dropped."""
    if not isinstance(value, list):
        return []
    out = []
    for u in value[:MAX_JOURNAL_UPDATES]:
        if not isinstance(u, dict) or not isinstance(u.get("text"), str) or not u["text"].strip():
            continue
        at = _ms_to_dt(u.get("at"))
        if at is None:
            continue
        out.append({"at": int(at.timestamp() * 1000), "text": u["text"][:JOURNAL_UPDATE_MAX]})
    return out


def _journal_source(value) -> dict | None:
    """The passage an entry was written from, validated field by field, or None.

    Only positions and display text are kept — never a URL — so nothing a
    client sends can become a link the Notebook renders."""
    # The kind is required here: _kind_or_none's absent-means-book default is
    # for old progress clients, and would file a sermon's passage as a book's.
    if not isinstance(value, dict) or value.get("kind") not in WorkKind.values:
        return None
    slug = value.get("slug")
    place = _passage(value.get("kind"), slug, value.get("order"), value.get("p"))
    edition = value.get("edition")
    if place is None or not isinstance(edition, str) or not 0 < len(edition) <= 16:
        return None
    kind, order, p = place
    return {
        "kind": kind,
        "slug": slug,
        "order": order,
        "p": p,
        "edition": edition,
        "title": str(value.get("title") or "")[:200],
        "quote": str(value.get("quote") or "")[:600],
    }


_JOURNAL_BLANK = {
    "collection": "",
    "pinned_at": None,
    "title": "",
    "body": "",
    "answer": "",
    "answered_at": None,
    "ref": "",
    "person": "",
    "group": "",
    "remind": "",
    "updates": [],
    "source": None,
}


# Every column a later write may change — all but identity and first-write time.
_JOURNAL_WRITABLE = [*_JOURNAL_BLANK, "kind", "deleted", "client_updated_at", "updated_at"]


def _journal_fields(data) -> dict | None:
    """A journal payload → cleaned column values, or None when it is unusable.

    Text is bounded to the columns rather than rejected, like a bookmark's
    snippet. An unknown kind is None (a newer client than this server —
    misfiling a prayer as a note would lose what makes it one). Only a prayer
    can be answered.
    """
    if not isinstance(data, dict):
        return None
    kind = data.get("kind") or JournalKind.NOTE
    if kind not in JournalKind.values:
        return None
    now = datetime.now(UTC)
    updated = _client_dt(data.get("client_updated_at"), now) or now
    created = min(_ms_to_dt(data.get("client_created_at")) or updated, updated)

    def text(key, n):
        return str(data.get(key) or "")[:n]

    deleted = data.get("deleted") is True
    if deleted:
        # A tombstone keeps its identity and clock, never the reader's words —
        # the one place that rule lives.
        return {
            **_JOURNAL_BLANK,
            "kind": kind,
            "deleted": True,
            "client_created_at": created,
            "client_updated_at": updated,
        }
    prayer = kind == JournalKind.PRAYER
    answered = _ms_to_dt(data.get("answered_at")) if prayer else None
    group = data.get("group")
    remind = data.get("remind")
    return {
        "kind": kind,
        "title": text("title", 200),
        "body": text("body", JOURNAL_BODY_MAX),
        "answer": text("answer", JOURNAL_ANSWER_MAX) if answered else "",
        "answered_at": answered,
        "ref": text("ref", 200),
        # Whitespace-trimmed, so "Romans " and "Romans" are one collection.
        "collection": text("collection", 200).strip()[:80],
        "pinned_at": _ms_to_dt(data.get("pinned_at")),
        # Who a prayer is for, its group, reminder and follow-ups are prayer
        # things; a note carries none of them.
        "person": text("person", 80) if prayer else "",
        "group": group if prayer and group in PrayerGroup.values else "",
        "remind": remind if prayer and isinstance(remind, str) and _JOURNAL_REMIND.match(remind) else "",
        "updates": _journal_updates(data.get("updates")) if prayer else [],
        "source": _journal_source(data.get("source")),
        "deleted": False,
        "client_created_at": created,
        "client_updated_at": updated,
    }


def _live_journal_count(profile) -> int:
    """Entries toward the cap — tombstones are never pruned, and counting them
    would one day lock a reader who deletes a lot out of writing anything."""
    return profile.journal_entries.filter(deleted=False).count()


def _journal_wins(obj: JournalEntry, fields: dict) -> bool:
    """Whether an incoming write replaces the stored entry.

    Last-write-wins on the writing device's clock; an equal clock is the same
    write arriving again (every sign-in merge re-sends the whole journal), so
    it is skipped rather than rewritten. A delete is STICKY once stored — an
    offline device's stale edit of a prayer the reader deleted must not bring
    it back — and always lands, whatever the clocks say, so a device whose
    clock runs fast can't make its entry undeletable.
    """
    if obj.deleted:
        return False
    return fields["deleted"] or fields["client_updated_at"] > obj.client_updated_at


def _apply_journal(obj: JournalEntry, fields: dict) -> None:
    for k, v in fields.items():
        if k != "client_created_at":
            setattr(obj, k, v)


def _upsert_journal(profile, entry_id: str, fields: dict) -> JournalEntry | None:
    """One entry, under a row lock (see ``_journal_wins``). Returns None only
    when a NEW entry would pass the per-account cap."""
    for _ in range(2):
        with transaction.atomic():
            obj = (
                JournalEntry.objects.select_for_update()
                .filter(profile=profile, entry_id=entry_id)
                .first()
            )
            if obj is not None:
                if _journal_wins(obj, fields):
                    _apply_journal(obj, fields)
                    obj.save()
                return obj
            if not fields["deleted"] and _live_journal_count(profile) >= MAX_JOURNAL_ENTRIES:
                return None
            try:
                with transaction.atomic():
                    return JournalEntry.objects.create(
                        profile=profile, entry_id=entry_id, **fields
                    )
            except IntegrityError:
                # A concurrent first write of the same entry won the insert;
                # loop once to take the locked update path against its row.
                continue
    return JournalEntry.objects.get(profile=profile, entry_id=entry_id)



# --- Custom shelves --------------------------------------------------------------

_SHELF_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
# Book slugs arrive in a JSON body here, not a URL path, so nothing upstream has
# held them to the slug shape (`_valid_slug` only checks the length).
_BOOK_SLUG = re.compile(r"^[-a-zA-Z0-9_]+$")
MAX_SHELVES = 100
MAX_SHELF_BOOKS = 500
MAX_SHELF_NAME = 80


def _clean_shelf_books(value) -> list[dict] | None:
    """``[{"slug", "at", "removed"}]`` with valid slugs and epoch-ms ``at``; one
    entry per slug (the latest ``at`` if a payload repeats one). None for a
    non-list, so a malformed body is rejected rather than read as "no books"."""
    if not isinstance(value, list):
        return None
    out: dict[str, dict] = {}
    now_ms = _now_ms()
    latest_ok = now_ms + CLIENT_CLOCK_SKEW // timedelta(milliseconds=1)
    for b in value[: MAX_SHELF_BOOKS * 2]:
        if not isinstance(b, dict):
            continue
        slug, at = b.get("slug"), b.get("at")
        if (
            not _valid_slug(slug)
            or not _BOOK_SLUG.match(slug)
            or not isinstance(at, int)
            or isinstance(at, bool)
            or at <= 0
        ):
            continue
        if at > latest_ok:
            at = now_ms  # a wrong clock (see _client_dt)
        entry = {"slug": slug, "at": at, "removed": bool(b.get("removed"))}
        if slug not in out or out[slug]["at"] < at:
            out[slug] = entry
    return list(out.values())


def _merge_shelf_books(server: list, incoming: list) -> list[dict]:
    """Per book, the entry with the later ``at`` wins; a tie keeps the server's.
    Over the cap, the oldest removals go first (they only guard against a stale
    re-add), then the oldest books."""
    merged = {b["slug"]: b for b in (server or []) if isinstance(b, dict) and "slug" in b}
    for b in incoming:
        cur = merged.get(b["slug"])
        if cur is None or b["at"] > cur.get("at", 0):
            merged[b["slug"]] = b
    books = sorted(merged.values(), key=lambda b: b["at"])
    while len(books) > MAX_SHELF_BOOKS:
        removed = [b for b in books if b.get("removed")]
        books.remove(removed[0] if removed else books[0])
    return books


def _shelf_fields(data) -> dict | None:
    """Validate a shelf body → model fields, or None when unusable."""
    now = datetime.now(UTC)
    created = _client_dt(data.get("created_at"), now)
    updated = _client_dt(data.get("updated_at"), now)
    books = _clean_shelf_books(data.get("books", []))
    name = data.get("name", "")
    if created is None or updated is None or books is None or not isinstance(name, str):
        return None
    return {
        "name": name.strip()[:MAX_SHELF_NAME],
        "deleted": bool(data.get("deleted")),
        "client_created_at": created,
        "client_updated_at": updated,
        "books": books,
    }


def _apply_shelf(obj: CustomShelf, fields: dict) -> None:
    """Merge a shelf write into the row: books per book, and the name and
    deleted state only when the write is newer (last-write-wins)."""
    obj.books = _merge_shelf_books(obj.books, fields["books"])
    if fields["client_updated_at"] > obj.client_updated_at:
        obj.name = fields["name"]
        obj.deleted = fields["deleted"]
        obj.client_updated_at = fields["client_updated_at"]


def _upsert_shelf(profile, shelf_id: str, fields: dict) -> CustomShelf | None:
    """One shelf, under a row lock (two devices' merges must not drop each
    other's books). None only when a NEW live shelf would pass the cap."""
    for _ in range(2):
        with transaction.atomic():
            obj = (
                CustomShelf.objects.select_for_update()
                .filter(profile=profile, shelf_id=shelf_id)
                .first()
            )
            if obj is not None:
                _apply_shelf(obj, fields)
                obj.save()
                return obj
            live = CustomShelf.objects.filter(profile=profile, deleted=False).count()
            if not fields["deleted"] and live >= MAX_SHELVES:
                return None
            try:
                with transaction.atomic():
                    return CustomShelf.objects.create(
                        profile=profile,
                        shelf_id=shelf_id,
                        **{**fields, "books": _merge_shelf_books([], fields["books"])},
                    )
            except IntegrityError:
                continue  # a concurrent first write won; take the locked path
    return CustomShelf.objects.get(profile=profile, shelf_id=shelf_id)


class ShelfView(APIView):
    """Save one custom shelf, or tombstone it (PUT with ``deleted: true``).

    The body is the whole shelf — ``{name, deleted, created_at, updated_at,
    books: [{slug, at, removed}]}`` with epoch-ms times — merged as described
    on :class:`CustomShelf`; the merged shelf comes back.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, shelf_id):
        if not _SHELF_ID.match(shelf_id):
            return Response({"detail": "Invalid shelf id."}, status=400)
        fields = _shelf_fields(_dict_body(request))
        if fields is None:
            return Response({"detail": "Invalid shelf."}, status=400)
        obj = _upsert_shelf(_profile(request), shelf_id, fields)
        if obj is None:
            return Response({"detail": "Too many shelves."}, status=400)
        return Response(CustomShelfSerializer(obj).data)


class JournalView(APIView):
    """Save one Notebook entry (a note or a prayer), or tombstone it.

    PUT carries the whole entry — edits are last-write-wins by the client's
    `client_updated_at` — and a delete is a PUT with `deleted: true`, so it
    propagates to every device instead of being resurrected by one that was
    offline. See :class:`JournalEntry`.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, entry_id):
        if not _JOURNAL_ID.match(entry_id):
            return Response({"detail": "Invalid entry id."}, status=400)
        fields = _journal_fields(_dict_body(request))
        if fields is None:
            return Response({"detail": "Invalid entry."}, status=400)
        obj = _upsert_journal(_profile(request), entry_id, fields)
        if obj is None:
            return Response({"detail": "Notebook is full."}, status=400)
        return Response(JournalEntrySerializer(obj).data)


class PlanProgressView(APIView):
    """Upsert the reader's progress in one reading plan.

    Completed days UNION with the server's set and the earliest start wins (see
    ``_upsert_plan_progress``), so a day finished on any device is never lost —
    even when two devices are signed in at once and neither has re-synced. The
    cost is that un-marking a day is device-local; that's the right tradeoff for
    a progress log.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, slug):
        profile = _profile(request)
        data = _dict_body(request)
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        started = _ms_to_dt(data.get("started_at")) or datetime.now(UTC)
        obj = _upsert_plan_progress(
            profile, slug, _clean_done(data.get("done")), started
        )
        return Response(PlanProgressSerializer(obj).data)


class PlanScheduleView(APIView):
    """Store the reader's schedule choices for one plan (start date, reading
    days, reminder time) — the newest choice wins (see ``_upsert_plan_schedule``)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, slug):
        if not _valid_slug(slug):
            return Response({"detail": "Invalid slug."}, status=400)
        obj = _upsert_plan_schedule(
            _profile(request), slug, _dict_body(request), keep_server_when_unknown=False
        )
        return Response(PlanScheduleSerializer(obj).data)


class ActivityView(APIView):
    """Record one day the reader read (the streak's activity log)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, day):
        parsed = _parse_day(day)
        if parsed is None:
            return Response({"detail": "Bad date."}, status=400)
        profile = _profile(request)
        ReadingDay.objects.get_or_create(profile=profile, day=parsed)
        return Response({"day": parsed.isoformat()})


# A single sitting can't sanely exceed a day of ACTIVE reading; clamp so a buggy
# or hostile client can't store a wild total that would skew every average.
MAX_SESSION_SECONDS = 24 * 60 * 60


def _session_kind(value) -> str:
    """A WorkKind for the session's context, or "" — blank is allowed here
    (unlike progress, which must file a row under *some* kind). An unknown value
    is dropped to blank rather than stored."""
    return value if value in WorkKind.values else ""


def _sessions_from_body(request) -> list[dict]:
    """The session dicts from the PUT body's ``sessions`` list — same envelope
    convention as MergeView's sections (``_as_dict(...).get(...)``)."""
    rows = _as_dict(request.data).get("sessions", [])
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


class SessionsView(APIView):
    """Sync reading sittings — the signal behind "time on site".

    The client owns each sitting's id and accumulates its ACTIVE reading time
    (see :class:`reading.models.ReadingSession`); this upserts by
    (profile, client_id) with the same union rule as the rest of the layer —
    seconds only grow, the earliest start and latest last-seen win — so a retry
    or a second device never double-counts or loses time. Context
    (kind/slug/language) is filled once, from the first sync that carries it.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request):
        profile = _profile(request)
        rows = _sessions_from_body(request)[:MAX_MERGE_ROWS]
        saved = 0
        with transaction.atomic():
            for r in rows:
                cid = r.get("client_id")
                if not isinstance(cid, str) or not cid:
                    continue
                start = _ms_to_dt(r.get("started_at"))
                seen = _ms_to_dt(r.get("last_seen_at"))
                if start is None or seen is None:
                    continue
                if seen < start:
                    seen = start
                secs = clamp_int(r.get("seconds"), 0, 0, MAX_SESSION_SECONDS)
                slug = r.get("book_slug")
                book_slug = slug if _valid_slug(slug) else ""
                obj, created = ReadingSession.objects.get_or_create(
                    profile=profile,
                    client_id=cid[:80],
                    defaults={
                        "started_at": start,
                        "last_seen_at": seen,
                        "seconds": secs,
                        "kind": _session_kind(r.get("kind")),
                        "book_slug": book_slug,
                        "language": _lang(r.get("language")) if r.get("language") else "",
                    },
                )
                if not created:
                    # Re-read under a row lock before the union, exactly as
                    # _upsert_plan_progress does: without it two concurrent PUTs
                    # for the same (profile, client_id) — two tabs share the
                    # localStorage client id — can both read the old row and the
                    # later write wins with a *smaller* max. SQLite no-ops the
                    # lock; Postgres serializes the two writers.
                    obj = ReadingSession.objects.select_for_update().get(pk=obj.pk)
                    obj.started_at = min(obj.started_at, start)
                    obj.last_seen_at = max(obj.last_seen_at, seen)
                    obj.seconds = max(obj.seconds, secs)
                    # Context is write-once: fill it only if a prior sync hadn't.
                    if not obj.kind:
                        obj.kind = _session_kind(r.get("kind"))
                    if not obj.book_slug and book_slug:
                        obj.book_slug = book_slug
                    if not obj.language and r.get("language"):
                        obj.language = _lang(r.get("language"))
                    obj.save()
                saved += 1
        return Response({"ok": True, "count": saved})


#: Rows per UPDATE in the merge's bulk writes.
MERGE_BATCH = 200
_PROGRESS_WRITABLE = [
    "language",
    "chapter_order",
    "paragraph_index",
    "client_updated_at",
    "finished_at",
    "restarted_at",
    "last_finished_at",
    "furthest_order",
    "pct",
    "updated_at",
]
_MARKS_WRITABLE = ["language", "marks", "deleted", "highlights", "notes", "updated_at"]


class MergeView(APIView):
    """First-sign-in reconciliation of local (offline) state with the server.

    Progress conflicts resolve by recency (the client sends `updated_at` in epoch
    ms); marks are *unioned* — on a note collision the longer text wins — so no
    highlight or note a real reader made is dropped (the union is bounded only by
    a large per-chapter anti-abuse cap; see marks.MAX_MARKS_PER_CHAPTER). Returns
    the merged whole for the client to write back over its localStorage cache.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def post(self, request):
        profile = _profile(request)
        # A JSON array/scalar body (a stale client shape) must not 500 the whole
        # sign-in reconciliation; each helper also guards its own section.
        data = _as_dict(request.data)
        # All the phases are one transaction: a failure in a later phase (or a
        # DB error mid-write) must not leave the account half-reconciled — the
        # client writes the returned state back over localStorage, so a partial
        # merge would silently diverge local and server.
        with transaction.atomic():
            # Removals first: they may be this device's own offline removals,
            # and the unions below must see their tombstones.
            self._merge_removals(profile, data.get("removed") or [])
            self._merge_progress(profile, data.get("progress") or [])
            self._merge_marks(profile, data.get("marks") or [])
            self._merge_sermon_marks(profile, data.get("sermon_marks") or [])
            self._merge_favorites(profile, data.get("favorites") or [])
            self._merge_bookmarks(profile, data.get("bookmarks") or [])
            self._merge_activity(profile, data.get("activity") or [])
            self._merge_plan_progress(profile, data.get("plan_progress") or [])
            self._merge_plan_schedules(profile, data.get("plan_schedules") or [])
            self._merge_journal(profile, data.get("journal") or [])
            self._merge_shelves(profile, data.get("shelves") or [])
        # `removed_applied` tells the client this API honours `removed`, so it
        # may drop its pending list. An API from before tombstones ignores the
        # field — without this, the client would clear removals nobody applied.
        return Response({**_serialize_state(profile), "removed_applied": True})

    def _merge_removals(self, profile, incoming):
        """Apply removals the device made while its live DELETE couldn't land
        (offline, or the request failed) — ``[{domain, kind, slug, at}]``, plus
        ``chapter_order`` / ``paragraph_index`` for a bookmark. Each
        goes through the same rule as a live DELETE, so one outdated by newer
        activity elsewhere is not applied. Malformed rows are skipped; a row
        with no ``at`` is skipped too (a removal must say when it happened)."""
        if not isinstance(incoming, list):
            return
        for row in incoming[:MAX_MERGE_ROWS]:
            if not isinstance(row, dict):
                continue
            domain, kind, slug = row.get("domain"), row.get("kind"), row.get("slug")
            removed_at = _client_dt(row.get("at"), datetime.now(UTC))
            if removed_at is None or not _valid_slug(slug):
                continue
            if domain == Removal.Domain.PROGRESS:
                kind = _kind_or_none(kind)
                if kind is None:
                    continue
            elif domain == Removal.Domain.FAVORITE:
                if kind not in FavoriteKind.values:
                    continue
            elif domain == Removal.Domain.BOOKMARK:
                kind = _kind_or_none(kind)
                order = _valid_order(row.get("chapter_order"))
                p = row.get("paragraph_index")
                if (
                    kind is None
                    or order is None
                    or not isinstance(p, int)
                    or not 0 <= p <= MAX_CHAPTER_ORDER
                ):
                    continue
                _record_removal(profile, domain, kind, slug, removed_at, live=False, order=order, p=p)
                continue
            else:
                continue
            _record_removal(profile, domain, kind, slug, removed_at, live=False)

    def _merge_plan_progress(self, profile, incoming):
        """Union done days + earliest start (same rule as a live PUT — see
        ``_upsert_plan_progress``). A non-list is ignored, matching the activity
        merge, so a malformed bundle can't 500 the whole sign-in reconciliation."""
        if not isinstance(incoming, list):
            return
        for row in incoming[:MAX_MERGE_ROWS]:
            if not isinstance(row, dict):
                continue
            slug = row.get("plan_slug")
            if not _valid_slug(slug):
                continue
            started = _ms_to_dt(row.get("started_at")) or datetime.now(UTC)
            _upsert_plan_progress(profile, slug, _clean_done(row.get("done")), started)

    def _merge_plan_schedules(self, profile, incoming):
        """Each plan's schedule choices, newest wins (same rule as a live PUT —
        see ``_upsert_plan_schedule``). A non-list is ignored and malformed rows
        skipped, so a bad bundle can't 500 the reconciliation."""
        if not isinstance(incoming, list):
            return
        # A reader schedules a handful of plans: a far tighter cap than the
        # merge's own, so a bloated bundle can't hold the transaction open.
        for row in incoming[:MAX_PLAN_SCHEDULES]:
            if isinstance(row, dict) and _valid_slug(row.get("plan_slug")):
                _upsert_plan_schedule(profile, row["plan_slug"], row, keep_server_when_unknown=True)

    def _merge_shelves(self, profile, incoming):
        """The same merge as a live PUT, per shelf (a reader has a handful, so
        no batching). A non-list is ignored and malformed rows skipped."""
        if not isinstance(incoming, list):
            return
        for row in incoming[:MAX_SHELVES * 2]:
            if not isinstance(row, dict):
                continue
            shelf_id = row.get("shelf_id")
            fields = _shelf_fields(row)
            if isinstance(shelf_id, str) and _SHELF_ID.match(shelf_id) and fields is not None:
                _upsert_shelf(profile, shelf_id, fields)

    def _merge_journal(self, profile, incoming):
        """The same last-write-wins rule as a live PUT (``_journal_wins``),
        batched: this runs on every sign-in and session restore with the whole
        journal, so it is one locked read, one bulk update of the entries that
        changed, and one bulk insert of the new ones — not a round-trip per
        entry. A non-list is ignored and malformed rows skipped, like every
        other section; new entries stop at the per-account cap."""
        if not isinstance(incoming, list):
            return
        rows = {}
        for row in incoming[:MAX_MERGE_ROWS]:
            if not isinstance(row, dict):
                continue
            entry_id = row.get("entry_id")
            fields = _journal_fields(row)
            if isinstance(entry_id, str) and _JOURNAL_ID.match(entry_id) and fields is not None:
                rows[entry_id] = fields
        if not rows:
            return
        existing = {
            e.entry_id: e
            for e in JournalEntry.objects.select_for_update().filter(
                profile=profile, entry_id__in=list(rows)
            )
        }
        changed = []
        for entry_id, fields in rows.items():
            obj = existing.get(entry_id)
            if obj is not None and _journal_wins(obj, fields):
                _apply_journal(obj, fields)
                changed.append(obj)
        if changed:
            # bulk_update skips auto_now, so the server-side stamp is set here.
            now = datetime.now(UTC)
            for obj in changed:
                obj.updated_at = now
            JournalEntry.objects.bulk_update(changed, _JOURNAL_WRITABLE)
        room = MAX_JOURNAL_ENTRIES - _live_journal_count(profile)
        new = []
        for entry_id, fields in rows.items():
            if entry_id in existing:
                continue
            # A tombstone is always accepted (it holds no words, and a delete
            # must sync); only live entries spend the cap.
            if not fields["deleted"]:
                if room <= 0:
                    continue
                room -= 1
            new.append(JournalEntry(profile=profile, entry_id=entry_id, **fields))
        # ON CONFLICT DO NOTHING: an entry a concurrent write created since the
        # read above keeps that write, like the other merge sections' unions.
        JournalEntry.objects.bulk_create(new, ignore_conflicts=True)

    def _merge_activity(self, profile, incoming):
        """Union: a day read on either side counts (a streak is the union of
        active days across all the reader's devices). Malformed dates skipped;
        a non-list is ignored, and the batch is capped so a malformed or
        oversized bundle can't fan out into an unbounded number of writes
        (MAX_ACTIVITY_MERGE ≈ years of daily reading — no honest client hits it)."""
        if not isinstance(incoming, list):
            return
        days = {
            parsed
            for value in incoming[:MAX_ACTIVITY_MERGE]
            if (parsed := _parse_day(value)) is not None
        }
        # One INSERT ... ON CONFLICT DO NOTHING instead of a get_or_create per
        # day: the unique (profile, day) constraint skips days already recorded.
        ReadingDay.objects.bulk_create(
            [ReadingDay(profile=profile, day=d) for d in days],
            ignore_conflicts=True,
        )

    def _merge_favorites(self, profile, incoming):
        """Union: a heart set on either side survives (like marks, nothing a
        reader saved offline is ever dropped). Unknown kinds are skipped; a
        non-list is ignored and non-dict rows skipped, so a malformed bundle
        can't 500 the sign-in reconciliation.

        Except a heart the reader REMOVED elsewhere: one not saved after the
        removal (``saved_at``, epoch ms; absent on older clients, so stale) is a
        device re-uploading what it still holds, and is dropped. One saved after
        it is a real re-heart made offline: it lands and lifts the tombstone."""
        if not isinstance(incoming, list):
            return
        tombs = {
            (t.kind, t.slug): t
            for t in Removal.objects.filter(profile=profile, domain=Removal.Domain.FAVORITE)
        }
        favorites = {}
        for row in incoming[:MAX_MERGE_ROWS]:
            if not isinstance(row, dict):
                continue
            kind = row.get("kind")
            slug = row.get("slug")
            if not _valid_slug(slug) or kind not in FavoriteKind.values:
                continue
            tomb = tombs.get((kind, slug))
            if tomb is not None:
                if _is_stale_against(tomb, _client_dt(row.get("saved_at"), datetime.now(UTC))):
                    continue
                tomb.delete()
                del tombs[(kind, slug)]
            favorites[(kind, slug)] = Favorite(profile=profile, kind=kind, slug=slug)
        # One INSERT ... ON CONFLICT DO NOTHING: the unique (profile, kind, slug)
        # constraint skips hearts already saved.
        Favorite.objects.bulk_create(list(favorites.values()), ignore_conflicts=True)

    def _merge_progress(self, profile, incoming):
        """The live PUT's rule (``_resolve_progress``), batched: two reads and at
        most two writes however many works the device sends. It runs at every
        sign-in with the whole shelf, nearly all of it unchanged."""
        if not isinstance(incoming, list):
            return
        now = datetime.now(UTC)
        tombs = {
            (t.kind, t.slug): t
            for t in Removal.objects.filter(profile=profile, domain=Removal.Domain.PROGRESS)
        }
        # Locked: the update below writes whole rows, and must not undo a live PUT
        # that lands in between.
        rows = {
            (r.kind, r.book_slug): r
            for r in ReadingProgress.objects.select_for_update()
            .filter(profile=profile)
            .order_by("pk")
        }
        new, changed, lifted = {}, {}, []
        for row in incoming[:MAX_MERGE_ROWS]:
            if not isinstance(row, dict):
                continue
            slug = row.get("book_slug")
            kind = _kind_or_none(row.get("kind"))
            if not _valid_slug(slug) or kind is None:
                continue
            key = (kind, slug)
            client_dt = _client_dt(row.get("updated_at"), now)
            if (tomb := tombs.get(key)) is not None:
                if _is_stale_against(tomb, client_dt):
                    continue
                lifted.append(tombs.pop(key).pk)
            existing = rows.get(key)
            values = _resolve_progress(
                existing,
                language=_lang(row.get("language")),
                chapter_order=clamp_int(row.get("chapter_order"), default=1, low=1, high=MAX_CHAPTER_ORDER),
                paragraph_index=clamp_int(row.get("paragraph_index"), default=0, high=MAX_CHAPTER_ORDER),
                client_dt=client_dt,
                # Stale local state must not overwrite a newer server position it
                # can't out-date; an untimestamped row keeps the server's.
                keep_server_when_unknown=True,
                # Finishing unions in (earliest non-null wins); the merge never
                # CLEARS — un-finish is a live-only signal, like un-favoriting.
                finished_at=_client_dt(row.get("finished_at"), now),
                **_progress_extras(row),
            )
            if existing is None:
                rows[key] = new[key] = ReadingProgress(
                    profile=profile, kind=kind, book_slug=slug, **values
                )
            elif values:
                for field, value in values.items():
                    setattr(existing, field, value)
                if key not in new:
                    existing.updated_at = now  # bulk_update skips auto_now
                    changed[key] = existing
        if lifted:
            Removal.objects.filter(pk__in=lifted).delete()
        ReadingProgress.objects.bulk_update(
            changed.values(), _PROGRESS_WRITABLE, batch_size=MERGE_BATCH
        )
        # A row a concurrent write created since the read above keeps that write.
        ReadingProgress.objects.bulk_create(new.values(), ignore_conflicts=True)

    def _merge_bookmarks(self, profile, incoming):
        """Union offline bookmarks into the account in one INSERT … ON CONFLICT
        DO NOTHING — a bookmark made on either side survives and re-runs are
        idempotent (the unique position constraint skips ones already saved),
        like ``_merge_favorites``. A non-list is ignored and non-dict / malformed
        rows are skipped so a bad bundle can't 500 the reconcile; ``p`` is bounded
        like the other integer columns to keep an out-of-range value off the DB.

        A bookmark REMOVED elsewhere is dropped unless it was saved after the
        removal (``saved_at``, epoch ms; absent on older clients, so stale) — the
        same rule as ``_merge_favorites``."""
        if not isinstance(incoming, list):
            return
        tombs = {
            (t.kind, t.slug, t.chapter_order, t.paragraph_index): t
            for t in Removal.objects.filter(profile=profile, domain=Removal.Domain.BOOKMARK)
        }
        rows = {}
        for row in incoming[:MAX_MERGE_ROWS]:
            if not isinstance(row, dict):
                continue
            slug = row.get("book_slug")
            kind = _kind_or_none(row.get("kind"))
            order = _valid_order(row.get("chapter_order"))
            p = row.get("paragraph_index")
            if (
                not _valid_slug(slug)
                or kind is None
                or order is None
                or not isinstance(p, int)
                or not 0 <= p <= MAX_CHAPTER_ORDER
            ):
                continue
            spot = (kind, slug, order, p)
            tomb = tombs.get(spot)
            if tomb is not None:
                if _is_stale_against(tomb, _client_dt(row.get("saved_at"), datetime.now(UTC))):
                    continue
                tomb.delete()
                del tombs[spot]
            rows[spot] = Bookmark(
                profile=profile,
                kind=kind,
                book_slug=slug,
                chapter_order=order,
                paragraph_index=p,
                **_bookmark_fields(row),
            )
        Bookmark.objects.bulk_create(list(rows.values()), ignore_conflicts=True)

    def _merge_marks(self, profile, incoming):
        if not isinstance(incoming, list):
            return
        rows = []
        for row in incoming[:MAX_MERGE_ROWS]:
            if not isinstance(row, dict):
                continue
            slug = row.get("book_slug")
            kind = _kind_or_none(row.get("kind"))
            order = _valid_order(row.get("chapter_order"))
            # A parseable negative (e.g. -5) used to clamp to 0 and get stored as
            # a junk chapter-0 row; require a real 1-based order instead.
            if not _valid_slug(slug) or kind is None or order is None:
                continue
            tombs = clean_tombstones(row.get("deleted"))
            rows.append(((kind, slug, order), row, _marks_from_payload(row), tombs))
        self._reconcile_marks(profile, rows)

    def _merge_sermon_marks(self, profile, incoming):
        """COMPAT: old bundles send sermon marks in their own payload field —
        fold them into ChapterMarks(kind="sermon") so nothing is dropped. A
        non-list is ignored and non-dict rows skipped."""
        if not isinstance(incoming, list):
            return
        self._reconcile_marks(
            profile,
            [
                # Old bundles carry no tombstones here, so this is a plain union.
                ((WorkKind.SERMON, row["sermon_slug"], 1), row, _marks_from_payload(row), {})
                for row in incoming[:MAX_MERGE_ROWS]
                if isinstance(row, dict) and _valid_slug(row.get("sermon_slug"))
            ],
        )

    def _reconcile_marks(self, profile, rows):
        """``_upsert_marks_locked``'s create, lock, reconcile, for every chapter
        the device sends at once: a handful of queries, and no write at all for a
        chapter that already holds what the device has — nearly every one of
        them, on nearly every sign-in. ``rows`` is ``(key, payload, marks,
        tombstones)`` per chapter."""
        rows = [r for r in rows if r[2] or r[3]]
        if not rows:
            return
        keys = {key for key, *_ in rows}
        mine = ChapterMarks.objects.filter(
            profile=profile, book_slug__in={slug for _, slug, _ in keys}
        )
        held = set(mine.values_list("kind", "book_slug", "chapter_order"))
        # Created empty first, so there is a row to lock (see _upsert_marks_locked).
        ChapterMarks.objects.bulk_create(
            [
                ChapterMarks(profile=profile, kind=kind, book_slug=slug, chapter_order=order)
                for kind, slug, order in sorted(keys - held)
            ],
            ignore_conflicts=True,
        )
        locked = {
            (m.kind, m.book_slug, m.chapter_order): m
            for m in mine.select_for_update().order_by("pk")
        }
        now, now_ms = datetime.now(UTC), _now_ms()
        changed = {}
        for key, payload, marks, tombs in rows:
            obj = locked.get(key)
            if obj is None:
                # A concurrent write emptied it between the read and the lock.
                # The client replaces its copy with our answer, so it can't be
                # left out: take the one-chapter path, which creates it again.
                kind, slug, order = key
                _upsert_marks_locked(
                    profile,
                    kind,
                    slug,
                    order,
                    language=_lang(payload.get("language")),
                    marks=marks,
                    tombs=tombs,
                    now_ms=now_ms,
                )
                continue
            server_marks = obj.marks or from_legacy(obj.highlights, obj.notes)
            merged, merged_tombs = reconcile_marks(
                server_marks, obj.deleted or {}, marks, tombs, now_ms
            )
            if merged == obj.marks and merged_tombs == obj.deleted:
                continue
            obj.marks, obj.deleted = merged, merged_tombs
            obj.highlights, obj.notes = [], {}
            if payload.get("language"):
                obj.language = _lang(payload["language"])
            obj.updated_at = now  # bulk_update skips auto_now
            changed[key] = obj
        # An empty row stays only while it still carries tombstones.
        empty = {key for key in keys if (o := locked.get(key)) and not o.marks and not o.deleted}
        if empty:
            ChapterMarks.objects.filter(pk__in=[locked[key].pk for key in empty]).delete()
        ChapterMarks.objects.bulk_update(
            [obj for key, obj in changed.items() if key not in empty],
            _MARKS_WRITABLE,
            batch_size=MERGE_BATCH,
        )


def _legacy_sermon_shape(m) -> dict:
    """A ChapterMarks sermon row in the old SermonMarks response shape."""
    return {
        "sermon_slug": m.book_slug,
        "language": m.language,
        "marks": m.marks,
        "updated_at": m.updated_at,
    }


def _serialize_state(profile) -> dict:
    return {
        "progress": ReadingProgressSerializer(
            profile.progress.all(), many=True
        ).data,
        "marks": ChapterMarksSerializer(profile.marks.all(), many=True).data,
        "favorites": FavoriteSerializer(profile.favorites.all(), many=True).data,
        "bookmarks": BookmarkSerializer(profile.bookmarks.all(), many=True).data,
        # Tombstones included: a device holding a since-deleted entry learns
        # the delete from them instead of pushing the entry back.
        "journal": JournalEntrySerializer(profile.journal_entries.all(), many=True).data,
        # Tombstones included, like the journal, so a deleted shelf reaches
        # every device instead of being pushed back by one.
        "shelves": CustomShelfSerializer(profile.shelves.all(), many=True).data,
        "plan_progress": PlanProgressSerializer(
            profile.plan_progress.all(), many=True
        ).data,
        "plan_schedules": PlanScheduleSerializer(
            profile.plan_schedules.all(), many=True
        ).data,
        # Activity log (the streak): just the set of days, newest first.
        "activity": [d.day.isoformat() for d in profile.reading_days.all()],
        # COMPAT: old bundles rehydrate their sermon store from this field.
        "sermon_marks": [
            _legacy_sermon_shape(m)
            for m in profile.marks.filter(kind=WorkKind.SERMON)
        ],
    }


# --- "Read together" groups with totals (reading.groups) ----------------------


def _group_body(group, request, day=None) -> dict:
    """A group as its page sees it: its facts, its numbers, and whether THIS
    reader is counted in them — never who else is."""
    counted = request.user.is_authenticated and ReadingGroupMember.objects.filter(
        group=group, profile__user=request.user
    ).exists()
    return {
        **ReadingGroupSerializer(group).data,
        **groups.totals(group, day, _utc_today()),
        "counted": counted,
    }


def _utc_today() -> date:
    """The server's date, in UTC — `reading.groups.current_days` allows a day
    either side for the reader's own."""
    return datetime.now(UTC).date()


def _live_group(code):
    return groups.live(_utc_today()).filter(code=code).first()


class ReadingGroupsView(APIView):
    """Turn on totals for a group's link. Nobody is counted yet — the leader
    chooses to be, like everyone else."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def post(self, request):
        profile = _profile(request)
        data = _dict_body(request)
        slug = data.get("plan_slug")
        start = _parse_day(data.get("start_on"))
        rule = data.get("reading_days") or PlanSchedule.ReadingDays.DAILY
        if not _valid_slug(slug) or not Plan.objects.filter(slug=slug, is_published=True).exists():
            return Response({"detail": "Unknown plan."}, status=400)
        if start is None or rule not in PlanSchedule.ReadingDays.values:
            return Response({"detail": "Bad start date or reading days."}, status=400)
        groups.purge_expired(_utc_today())
        with transaction.atomic():
            # Serialised per leader, so two requests at once can't pass the cap.
            UserProfile.objects.select_for_update().filter(pk=profile.pk).first()
            if ReadingGroup.objects.filter(created_by=profile).count() >= groups.MAX_GROUPS_LED:
                return Response({"detail": "Too many groups."}, status=429)
            group = ReadingGroup.objects.create(
                code=groups.new_code(),
                plan_slug=slug,
                start_on=start,
                reading_days=rule,
                created_by=profile,
            )
        return Response(_group_body(group, request), status=201)


class ReadingGroupView(APIView):
    """A group's numbers, for anyone holding its link (the code is the
    invitation); `?day=N` asks how many have read day N — answered only for
    the day the group is on. Its leader may delete it (signed in, so the
    write is never open: accounts/tests_authz)."""

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_throttles(self):
        throttle = _ReadingWriteThrottle if self.request.method == "DELETE" else _ReadingReadThrottle
        return [throttle()]

    def get(self, request, code):
        group = _live_group(code)
        if group is None:
            return Response({"detail": "Not found."}, status=404)
        day = clamp_int(request.query_params.get("day"), 0, low=0, high=MAX_PLAN_DAYS)
        return Response(_group_body(group, request, day or None))

    def delete(self, request, code):
        deleted, _ = ReadingGroup.objects.filter(
            code=code, created_by=_profile(request)
        ).delete()
        return Response(status=204 if deleted else 404)


class ReadingGroupMembershipView(APIView):
    """Be counted in a group (PUT), or stop being counted (DELETE)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [_ReadingWriteThrottle]

    def put(self, request, code):
        group = _live_group(code)
        if group is None:
            return Response({"detail": "Not found."}, status=404)
        profile = _profile(request)
        if not ReadingGroupMember.objects.filter(group=group, profile=profile).exists():
            if group.members.count() >= groups.MAX_MEMBERS:
                return Response({"detail": "This group is full."}, status=429)
            if ReadingGroupMember.objects.filter(profile=profile).count() >= groups.MAX_GROUPS_JOINED:
                return Response({"detail": "Too many groups."}, status=429)
            ReadingGroupMember.objects.get_or_create(
                group=group,
                profile=profile,
                defaults={"baseline": groups.baseline(profile, group.plan_slug)},
            )
        return Response(_group_body(group, request))

    def delete(self, request, code):
        ReadingGroupMember.objects.filter(
            group__code=code, profile=_profile(request)
        ).delete()
        return Response(status=204)
