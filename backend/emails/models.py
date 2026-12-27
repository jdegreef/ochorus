"""The email programme's data — sends, events, consent, and campaigns.

Four tables carry the whole system (see docs/email-system-build-plan):

* :class:`EmailSubscription` — one row per reader; consent + suppression.
* :class:`Broadcast` — an admin-composed campaign (Phase 2; the row exists now
  so the foundation is whole).
* :class:`EmailMessage` — one row per (email × recipient); the idempotency key
  is what makes a lifecycle step send exactly once.
* :class:`EmailEvent` — one row per provider webhook (open/click/bounce/…).

Ochorus owns these numbers: Resend does the sending and the tracking mechanics,
but every event is mirrored here so the admin never depends on Resend's
dashboard. Open/click *rates* are derived at read time from the events, never
stored twice.
"""

from __future__ import annotations

import hashlib
import json
import secrets

from django.db import models
from django.utils import timezone

from .streams import STREAMS


def _new_token() -> str:
    """An unguessable, URL-safe unsubscribe token stored per subscription.

    Random rather than a signed profile id so a token can be rotated (issue a
    new one) without changing how the endpoint resolves it — a plain lookup, no
    secret to verify.
    """
    return secrets.token_urlsafe(32)


class EmailKind(models.TextChoices):
    LIFECYCLE = "lifecycle", "Lifecycle"
    BROADCAST = "broadcast", "Broadcast"
    # A one-to-one email an admin wrote to a single reader from the admin.
    DIRECT = "direct", "Direct"


class SendStatus(models.TextChoices):
    QUEUED = "queued", "Queued"
    SENT = "sent", "Sent"
    FAILED = "failed", "Failed"
    SKIPPED = "skipped", "Skipped"


class BroadcastStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SCHEDULED = "scheduled", "Scheduled"
    # Queued or mid-send: the email cron works through the audience in batches.
    SENDING = "sending", "Sending"
    # Stopped mid-send, by an admin or by the bounce/complaint guardrail; the
    # cursor keeps its place so a resume carries on from the next reader.
    PAUSED = "paused", "Paused"
    SENT = "sent", "Sent"
    CANCELED = "canceled", "Canceled"


class EventType(models.TextChoices):
    """The Resend webhook event types we record. Stored as the bare noun (the
    part after ``email.``) so ``email.opened`` lands as ``opened``."""

    SENT = "sent", "Sent"
    DELIVERED = "delivered", "Delivered"
    DELIVERY_DELAYED = "delivery_delayed", "Delivery delayed"
    OPENED = "opened", "Opened"
    CLICKED = "clicked", "Clicked"
    BOUNCED = "bounced", "Bounced"
    COMPLAINED = "complained", "Complained"
    FAILED = "failed", "Failed"


#: Events that mean "never mail this address again" — they set ``suppressed_at``.
SUPPRESSING_EVENTS = frozenset({EventType.BOUNCED, EventType.COMPLAINED})


def stream_for(kind: str, lifecycle_step: str = "") -> str:
    """Which preference-center stream an email belongs to. Broadcasts are
    announcements; a lifecycle step with its own stream (``STEP_STREAM``, e.g.
    finish-the-series) routes there; every other lifecycle email is onboarding."""
    from .streams import STEP_STREAM

    if kind == EmailKind.BROADCAST:
        return "announcements"
    return STEP_STREAM.get(lifecycle_step, "onboarding")


class EmailSubscription(models.Model):
    """A reader's email consent and suppression state — one row per profile.

    Consent posture is **opt-out**: a new subscription is opted in to both
    lifecycle and newsletter email (see the build plan's "key decisions"). A
    reader silences everything with one click via :attr:`unsubscribe_token`;
    a hard bounce or spam complaint sets :attr:`suppressed_at` automatically and
    no further mail is sent, whatever the opt-in flags say.
    """

    profile = models.OneToOneField(
        "accounts.UserProfile",
        on_delete=models.CASCADE,
        related_name="email_subscription",
    )
    # Opt-out defaults: subscribed until the reader says otherwise. These two are
    # the coarse legacy switches; per-stream choices live in ``stream_prefs`` and
    # default to them (see emails/streams.py).
    lifecycle_opt_in = models.BooleanField(default=True)
    newsletter_opt_in = models.BooleanField(default=True)
    # Per-stream opt-in, {stream_key: bool}. Absent key ⇒ the stream's default
    # (its legacy boolean, or True). Set from the preference center.
    stream_prefs = models.JSONField(default=dict, blank=True)
    # Preferred language for email, overriding the reader's reading locale when
    # set (also from the preference center). Blank ⇒ use UserProfile.locale.
    email_locale = models.CharField(max_length=10, blank=True)
    # The master off switch (the footer's one-click unsubscribe): stops
    # everything, lifecycle included.
    unsubscribed_all = models.BooleanField(default=False)
    # Set by a hard bounce or complaint; a suppressed address is never mailed.
    suppressed_at = models.DateTimeField(null=True, blank=True)
    suppression_reason = models.CharField(max_length=40, blank=True)

    unsubscribe_token = models.CharField(
        max_length=64, unique=True, default=_new_token, editable=False
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"subscription<{self.profile_id}>"

    @property
    def is_suppressed(self) -> bool:
        return self.suppressed_at is not None

    def stream_default(self, stream: str) -> bool:
        """A stream's default opt-in — its legacy boolean, or True."""
        from .streams import LEGACY_FIELD

        field = LEGACY_FIELD.get(stream)
        return getattr(self, field) if field else True

    def block_reason(self) -> str | None:
        """Why this reader can receive no email at all, or ``None``.

        The two blockers every kind of email obeys — suppression and the master
        off switch — in one place, worded for the admin. ``wants_stream`` (and
        its ORM mirror below) apply them before any per-stream choice; a direct
        email, which is no stream, applies only these."""
        if self.is_suppressed:
            return (
                "This address is suppressed after a bounce or spam complaint "
                f"({self.suppression_reason or 'no reason recorded'})."
            )
        if self.unsubscribed_all:
            return "This reader has unsubscribed from all email."
        return None

    def wants_stream(self, stream: str) -> bool:
        """Whether the reader will receive mail of ``stream`` right now.

        Suppression and the master off switch block everything, and so does an
        email language that isn't open yet (``EMAIL_LANGUAGES``); otherwise the
        reader's per-stream choice applies, defaulting to the stream's default
        (opt-out posture). Every automated sender asks this; test sends and
        direct emails don't."""
        from .sending import language_open
        from .streams import require_stream

        require_stream(stream)
        if self.block_reason() or not language_open(self):
            return False
        return bool((self.stream_prefs or {}).get(stream, self.stream_default(stream)))

    def wants(self, kind: str, lifecycle_step: str = "") -> bool:
        """Whether the reader will receive an email of ``kind`` right now —
        resolved to the stream that (kind, step) belongs to."""
        return self.wants_stream(stream_for(kind, lifecycle_step))

    @staticmethod
    def wants_stream_q(stream: str) -> models.Q:
        """A ``Q`` selecting the rows ``wants_stream(stream)`` is true for.

        The ORM mirror of :meth:`wants_stream` — kept beside it so the per-stream
        choice, its legacy-boolean fallback, and the suppression/off-switch
        blockers stay defined once. Use it to count or filter a subscription
        queryset by stream consent (e.g. admin metrics)."""
        from .sending import language_q
        from .streams import LEGACY_FIELD, require_stream

        require_stream(stream)
        explicit_on = models.Q(**{f"stream_prefs__{stream}": True})
        no_choice = ~models.Q(stream_prefs__has_key=stream)
        legacy = LEGACY_FIELD.get(stream)
        default_on = no_choice & models.Q(**{legacy: True}) if legacy else no_choice
        return (
            (explicit_on | default_on)
            & models.Q(unsubscribed_all=False, suppressed_at__isnull=True)
            & language_q()
        )

    def suppress(self, reason: str) -> None:
        self.suppressed_at = timezone.now()
        self.suppression_reason = (reason or "")[:40]
        self.save(update_fields=["suppressed_at", "suppression_reason", "updated_at"])

    def unsubscribe(self) -> None:
        """The one-click footer action: turn everything off. Idempotent."""
        if not self.unsubscribed_all:
            self.unsubscribed_all = True
            self.save(update_fields=["unsubscribed_all", "updated_at"])


#: The preference-center streams (emails/streams.py), as field choices.
STREAM_CHOICES = [(s["key"], s["label"]) for s in STREAMS]


class Broadcast(models.Model):
    """An admin-composed campaign, localized per language.

    ``subject`` is ``{locale: "subject line"}``. ``content`` is
    ``{locale: {heading, paragraphs: [...], cta_label, cta_path, greeting?}}`` —
    structured blocks, not raw HTML, so a broadcast renders through the same safe
    lifecycle template with nothing to sanitize (see emails/rendering.py). A
    recipient whose language has no block falls back to English, then to any
    available language.
    """

    name = models.CharField(max_length=200)
    subject = models.JSONField(default=dict)
    content = models.JSONField(default=dict)
    # An audience filter, e.g. {"locale": "pt", "no_plan": true}. Interpreted by
    # the audience layer (emails/audience.py).
    audience = models.JSONField(default=dict, blank=True)
    from_address = models.CharField(max_length=200, blank=True)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=BroadcastStatus.choices, default=BroadcastStatus.DRAFT
    )

    # --- The batched send (emails/broadcasts.py) -------------------------------
    # The audience is walked in profile-pk order; ``send_cursor`` is the last pk
    # processed, so a send interrupted anywhere (a pause, a time budget, a crash)
    # resumes from the next reader. ``send_tally`` counts sent/skipped/failed —
    # skips leave no EmailMessage row, so the counts can't be derived from them.
    send_cursor = models.BigIntegerField(default=0)
    send_tally = models.JSONField(default=dict, blank=True)
    send_started_at = models.DateTimeField(null=True, blank=True)
    send_finished_at = models.DateTimeField(null=True, blank=True)
    # Single-runner lease: a worker holds the send until this time and renews it
    # each batch, so two cron runs (or a cron run and a manual one) never walk
    # the same audience at once.
    send_lease_until = models.DateTimeField(null=True, blank=True)
    # On while an admin's "Retry failed" runs: the worker walks only the readers
    # whose copy failed, not the whole audience again.
    retrying_failed = models.BooleanField(default=False)
    # Why the system (or an admin) put the broadcast in its current state — a
    # pause, a guardrail stop, a schedule that fell back to DRAFT. Shown in the
    # admin; cleared when sending (re)starts.
    status_reason = models.CharField(max_length=200, blank=True)
    # Set when an admin resumes past a guardrail pause: the bounce/complaint
    # check no longer stops this broadcast.
    guardrail_override = models.BooleanField(default=False)
    # Digest of the subject/content/from the last successful test send went out
    # with, so the pre-send checks can tell whether the copy changed since.
    tested_digest = models.CharField(max_length=64, blank=True)
    # AI-drafted translations, per language (emails/translation_jobs.py):
    # {lang: {"state": requested|draft|approved, "issue", "url", "source_locale",
    # "source_digest", ...}}. Admin-only review state — never shown to readers.
    translations = models.JSONField(default=dict, blank=True)
    # The preference-center stream whose consent this campaign obeys. A hand-made
    # broadcast is an announcement; one the system builds (the monthly digest,
    # "new in your language") carries its own stream, so a reader who silenced
    # announcements still gets the digest they asked for, and the reverse.
    stream = models.CharField(max_length=40, choices=STREAM_CHOICES, default="announcements")
    # When set, a reader whose email language this campaign isn't written in is
    # skipped rather than sent another language's version — what an email built
    # from one language's library needs (there is no English fallback).
    strict_locale = models.BooleanField(default=False)
    # For a campaign the system built: which one, e.g. ``digest:2026-11`` or
    # ``new_in_language:fr:2026-10-20``. Unique, so a build that runs twice makes
    # one campaign. Blank for a broadcast an admin made.
    auto_key = models.CharField(max_length=80, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["auto_key"],
                condition=~models.Q(auto_key=""),
                name="uniq_broadcast_auto_key",
            ),
        ]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"broadcast<{self.name}>"

    # --- Lifecycle rules, in one place (views, worker and the admin read these) --

    #: Statuses a cancel may move from: before or during a send.
    CANCELABLE = (
        BroadcastStatus.DRAFT,
        BroadcastStatus.SCHEDULED,
        BroadcastStatus.SENDING,
        BroadcastStatus.PAUSED,
    )

    #: Statuses of a broadcast that has mailed (or is mailing) readers.
    MAILED = (BroadcastStatus.SENDING, BroadcastStatus.PAUSED, BroadcastStatus.SENT)

    @property
    def is_locked(self) -> bool:
        """Whether its copy and audience are frozen: it has mailed (or may have
        mailed) someone. A schedule withdrawn before it started is not."""
        if self.status in self.MAILED:
            return True
        return self.status == BroadcastStatus.CANCELED and self.send_started_at is not None

    @property
    def can_send(self) -> bool:
        """Whether it may be sent or (re)scheduled: it has never started sending."""
        return self.status in (
            BroadcastStatus.DRAFT,
            BroadcastStatus.SCHEDULED,
            BroadcastStatus.CANCELED,
        ) and not self.is_locked

    @property
    def progress(self) -> dict:
        """Readers processed so far by the batched send, by outcome."""
        return {"sent": 0, "skipped": 0, "failed": 0, **(self.send_tally or {})}

    def content_digest(self) -> str:
        """A stable hash of everything a recipient sees, for ``tested_digest``."""
        payload = json.dumps(
            [self.subject, self.content, self.from_address], sort_keys=True, ensure_ascii=False
        )
        return hashlib.sha256(payload.encode()).hexdigest()


def idempotency_key(kind: str, discriminator: str, profile) -> str:
    """The send-once key for an (email × recipient), in ONE place.

    The unique column on :class:`EmailMessage` is the guarantee; this is the
    single owner of its *format*, so a new lifecycle step or the broadcast path
    can't drift the string and silently defeat uniqueness. ``discriminator`` is
    the step name (``"welcome"``), the broadcast id, or a step plus a per-entity
    suffix where one email kind sends once per thing — e.g.
    ``"finish_series:<next-slug>"`` so the series nudge keys per next volume while
    its stored ``lifecycle_step`` stays the bare ``"finish_series"`` for metrics.
    """
    return f"{kind}:{discriminator}:{profile.pk}"


def idempotency_key_of_outer_profile(kind: str, discriminator: str):
    """:func:`idempotency_key` as a query expression, for the reader of the
    outer query (``OuterRef("pk")`` on a ``UserProfile`` queryset): which of a
    batch of readers already has a message, in one query. Same format, one owner."""
    from django.db.models import CharField, OuterRef, Value
    from django.db.models.functions import Cast, Concat

    return Concat(Value(f"{kind}:{discriminator}:"), Cast(OuterRef("pk"), CharField()))


class EmailMessage(models.Model):
    """One email sent (or attempted) to one recipient.

    The ``idempotency_key`` is the heart of the design: a lifecycle step keys on
    ``lifecycle:<step>:<profile_id>`` so a re-run of the sweep can never send it
    twice, and a broadcast keys on ``broadcast:<id>:<profile_id>``. Subject and
    the address are snapshotted so the record stays truthful even if the
    profile or template later changes.
    """

    recipient = models.ForeignKey(
        "accounts.UserProfile",
        on_delete=models.CASCADE,
        related_name="email_messages",
    )
    to_email = models.EmailField()
    kind = models.CharField(max_length=20, choices=EmailKind.choices)
    # For lifecycle emails: the step name (e.g. "welcome"). Blank for broadcasts.
    lifecycle_step = models.CharField(max_length=60, blank=True)
    # For broadcasts: the campaign. Null for lifecycle emails.
    broadcast = models.ForeignKey(
        Broadcast,
        on_delete=models.CASCADE,
        related_name="messages",
        null=True,
        blank=True,
    )
    locale = models.CharField(max_length=10, default="en")
    subject = models.CharField(max_length=300, blank=True)

    idempotency_key = models.CharField(max_length=200, unique=True)
    provider_message_id = models.CharField(max_length=200, blank=True, db_index=True)
    status = models.CharField(
        max_length=20, choices=SendStatus.choices, default=SendStatus.QUEUED
    )
    error = models.CharField(max_length=300, blank=True)
    # A test send to an admin (a broadcast, an automation, the weekly recap):
    # kept out of results, guardrails and the metrics, and labelled "(test)".
    is_test = models.BooleanField(default=False)
    # Direct emails only: the admin who wrote it, and the plain text of what was
    # said, so the reader's email history shows the conversation, not just a subject.
    sent_by = models.CharField(max_length=254, blank=True)
    body_text = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["kind", "lifecycle_step"]),
            models.Index(fields=["recipient", "-created_at"]),
            # Sender health reads the last 30 days of sends (emails/health.py).
            models.Index(fields=["sent_at"]),
        ]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"message<{self.label} → {self.to_email}>"

    @property
    def label(self) -> str:
        """What this email was, for an admin: the campaign, the drip step, or a
        direct email."""
        if self.kind == EmailKind.BROADCAST:
            name = self.broadcast.name if self.broadcast_id else "Broadcast"
        elif self.kind == EmailKind.LIFECYCLE:
            name = self.lifecycle_step.replace("_", " ").capitalize()
        else:
            name = "Direct email"
        return f"{name} (test)" if self.is_test else name


class EmailEvent(models.Model):
    """One provider webhook event for a message.

    ``provider_event_id`` is the webhook's own unique id; together with the
    message and type it dedupes retried deliveries (providers retry). Open and
    click *rates* are computed from these rows at read time — distinct opens over
    deliveries — never stored back onto the message.
    """

    message = models.ForeignKey(
        EmailMessage, on_delete=models.CASCADE, related_name="events"
    )
    type = models.CharField(max_length=30, choices=EventType.choices)
    url = models.TextField(blank=True)  # the clicked link, for click events
    occurred_at = models.DateTimeField()
    provider_event_id = models.CharField(max_length=200, blank=True)
    raw = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["occurred_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["message", "type", "provider_event_id"],
                name="uniq_event_message_type_provider",
            ),
        ]
        indexes = [
            models.Index(fields=["message", "type"]),
        ]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"event<{self.type} {self.message_id}>"


class TemplateCategory(models.TextChoices):
    """What kind of email a template is for — the gallery's filter."""

    NEWSLETTER = "newsletter", "Newsletter"
    ANNOUNCEMENT = "announcement", "Announcement"
    AUTOMATION = "automation", "Automation"
    SEASONAL = "seasonal", "Seasonal"
    OTHER = "other", "Other"


class EmailTemplate(models.Model):
    """A reusable campaign design: block content (and subjects) per language,
    the same shape as :attr:`Broadcast.content`. A new broadcast can start from
    one, and a broadcast can be saved as one. Copied, never linked — editing a
    template doesn't change broadcasts made from it."""

    name = models.CharField(max_length=200)
    category = models.CharField(
        max_length=20, choices=TemplateCategory.choices, default=TemplateCategory.OTHER
    )
    description = models.CharField(max_length=300, blank=True)
    subject = models.JSONField(default=dict, blank=True)
    content = models.JSONField(default=dict, blank=True)
    created_by = models.CharField(max_length=254, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(category__in=TemplateCategory.values),
                name="emailtemplate_category_known",
            ),
        ]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"template<{self.name}>"


class AutoEmail(models.TextChoices):
    """The campaigns the system builds on its own (emails/auto_emails.py)."""

    DIGEST = "digest", "Monthly digest"
    NEW_IN_LANGUAGE = "new_in_language", "New in your language"


class AutoEmailConfig(models.Model):
    """The admin's switch and settings for one system-built campaign.

    Off until an admin turns it on. ``enabled_at`` is the baseline: "new in your
    language" never announces a work published before it was switched on, so
    turning it on doesn't mail the whole back catalogue."""

    key = models.CharField(max_length=40, primary_key=True, choices=AutoEmail.choices)
    enabled = models.BooleanField(default=False)
    enabled_at = models.DateTimeField(null=True, blank=True)
    # Built as a draft that waits for an admin (True), or scheduled at once.
    require_approval = models.BooleanField(default=True)
    # The digest's sections, {section: bool}; absent ⇒ on (auto_emails.SECTIONS).
    sections = models.JSONField(default=dict, blank=True)
    # "New in your language" only: per language, the publication time of the
    # last work announced, {code: iso datetime} — the next email starts after it,
    # so a batch longer than one email carries over instead of being dropped.
    cursor = models.JSONField(default=dict, blank=True)
    updated_by = models.CharField(max_length=254, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"auto-email<{self.key}>"

    @classmethod
    def get(cls, key: str) -> AutoEmailConfig:
        config, _ = cls.objects.get_or_create(key=key)
        return config


class LifecycleCopy(models.Model):
    """An admin's edit of one automated email (emails/lifecycle_copy.py).

    The words every automated email starts with live in code (``emails/copy.py``
    — the original, and the fallback). An admin who edits one gets a row here:

    * ``subject`` / ``content`` — the working copy, per language, in the block
      shape the designer edits (``{lang: {"preheader", "blocks"}}``). Saving
      changes nothing a reader sees.
    * ``live`` — what is sent, per language: the working copy as it was last
      published. A language with no ``live`` entry still sends the code's words.
    * ``translations`` — AI drafts of the working copy, exactly as on a broadcast
      (emails/translation_jobs.py): a draft can't be published until approved.

    Each publish is kept as a :class:`LifecycleCopyVersion`.
    """

    step = models.CharField(max_length=60, primary_key=True)
    subject = models.JSONField(default=dict, blank=True)
    content = models.JSONField(default=dict, blank=True)
    live = models.JSONField(default=dict, blank=True)
    translations = models.JSONField(default=dict, blank=True)
    updated_by = models.CharField(max_length=254, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    #: An automated email is never "mid-send": it can always be edited.
    is_locked = False

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"lifecycle-copy<{self.step}>"

    @property
    def job_ref(self) -> str:
        """How a translation job names it (emails/translation_jobs.py)."""
        return f"lifecycle-{self.step}"


class LifecycleCopyVersion(models.Model):
    """One publish of an automated email's words — the version history."""

    copy = models.ForeignKey(LifecycleCopy, on_delete=models.CASCADE, related_name="versions")
    live = models.JSONField(default=dict)
    languages = models.JSONField(default=list)
    published_by = models.CharField(max_length=254, blank=True)
    published_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-published_at", "-id"]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"lifecycle-copy-version<{self.copy_id} {self.published_at:%Y-%m-%d}>"


class Automation(models.Model):
    """A flow an admin builds: when a reader does something (``trigger``), a
    sequence of ``steps`` — waits, conditions, emails — runs for them
    (emails/automations.py). Off until switched on; each reader goes through an
    automation at most once.

    ``trigger`` is ``{"type": <trigger>, ...params}``; ``steps`` is an ordered
    list of ``{"id", "type": "wait"|"condition"|"email", ...}``; ``exit`` is a
    list of conditions that take a reader out early. The vocabulary — which
    triggers, which conditions and their parameters — is in automations.py.
    """

    name = models.CharField(max_length=200)
    trigger = models.JSONField(default=dict, blank=True)
    steps = models.JSONField(default=list, blank=True)
    exit = models.JSONField(default=list, blank=True)
    # The preference-center stream whose consent its emails obey.
    stream = models.CharField(max_length=40, choices=STREAM_CHOICES, default="onboarding")
    enabled = models.BooleanField(default=False)
    # The baseline: only what readers do after this enrols them (no back catalogue).
    enabled_at = models.DateTimeField(null=True, blank=True)
    # How far the trigger has been scanned; the next scan starts after it.
    scanned_to = models.DateTimeField(null=True, blank=True)
    updated_by = models.CharField(max_length=254, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"automation<{self.name}>"


class AutomationEmail(models.Model):
    """One email an automation sends: per-language subject and block content,
    like a broadcast's — and translated the same way (``translations`` holds the
    AI-draft states; an unapproved draft isn't sent)."""

    automation = models.ForeignKey(Automation, on_delete=models.CASCADE, related_name="emails")
    subject = models.JSONField(default=dict, blank=True)
    content = models.JSONField(default=dict, blank=True)
    translations = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    #: Automation emails can always be edited (a send is per reader, not a batch).
    is_locked = False

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"automation-email<{self.automation_id}:{self.pk}>"

    @property
    def job_ref(self) -> str:
        """How a translation job names it (emails/translation_jobs.py)."""
        return f"automation-email-{self.pk}"


class RunStatus(models.TextChoices):
    ACTIVE = "active", "In progress"
    DONE = "done", "Finished"
    EXITED = "exited", "Left early"


class AutomationRun(models.Model):
    """One reader going through one automation: where they are and when the
    next step is due."""

    automation = models.ForeignKey(Automation, on_delete=models.CASCADE, related_name="runs")
    profile = models.ForeignKey("accounts.UserProfile", on_delete=models.CASCADE, related_name="automation_runs")
    step_index = models.PositiveIntegerField(default=0)
    next_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=RunStatus.choices, default=RunStatus.ACTIVE)
    # What enrolled them (e.g. the book they finished) and why a run ended.
    context = models.JSONField(default=dict, blank=True)
    reason = models.CharField(max_length=200, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["automation", "profile"], name="uniq_automation_run"),
        ]
        indexes = [models.Index(fields=["status", "next_at"])]

    def __str__(self) -> str:  # pragma: no cover - repr only
        return f"run<{self.automation_id}:{self.profile_id} @{self.step_index}>"
