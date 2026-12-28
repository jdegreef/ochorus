from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.crypto import salted_hmac


def split_providers(value: str) -> list[str]:
    """The comma-joined ``UserProfile.providers`` string, back to a list.

    The single home for the "blank entries mean nothing" convention, shared by
    the model property and the admin analytics (which reads the raw column via
    ``values_list`` and so can't use the property)."""
    return [p for p in value.split(",") if p]


#: Every sign-up source (``UserProfile.signup_variant``): the logged-out home
#: band's arms — four random A/B arms shown to first-time visitors, plus
#: ``progress``, the progress-targeted variant shown only to readers who already
#: have local reading — and every other prompt that asks for an account. Kept
#: here so the JWT capture (``accounts.authentication``) and the
#: admin breakdown (``library.admin_views.analytics``) share one vocabulary; an
#: unknown value from a stray client is dropped rather than stored.
SIGNUP_VARIANTS = (
    # The home sign-up band's arms.
    "keep",
    "habit",
    "library",
    "covers",
    "progress",
    # Every other prompt that asks for an account (frontend #lib/signupSource,
    # PROMPT_SOURCES — signupSource.test.ts fails if the two drift).
    "bookshelf",
    "notebook",
    "save_toast",
    "highlight_toast",
    "chapter_end",
    "plan_start",
    "plan_day",
    "article",
    "quote",
    "footer",
    # The footer card's other messages (#lib/footerSignup): a book in
    # progress, the page's own work, and the season. The plain footer source
    # above is its general band.
    "footer_progress",
    "footer_page",
    "footer_season",
    "header",
    "menu",
    "feedback",
    "one_tap",
    "bookplate",
)


# The library palettes the web app offers (frontend/src/lib/palettes.ts — a
# frontend test holds the two lists together). Anything else is ignored.
# "liturgical" (the Church year) is a choice, not a colour: the web app
# resolves it to the season's palette on the reader's own calendar.
PALETTES = (
    "parchment",
    "cathedral",
    "olive",
    "hearth",
    "dawn",
    "monastery",
    "illuminated",
    "liturgical",
)


class UserProfile(models.Model):
    """App-side profile for a Supabase-authenticated user.

    Auth lives in Supabase; this row stores reading preferences and links the
    Supabase user (by UUID) to a Django User for DRF's permission machinery.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    supabase_uid = models.UUIDField(unique=True)
    email = models.EmailField(blank=True)
    display_name = models.CharField(max_length=120, blank=True)
    # Preferred reading language (BCP-47-ish short code, e.g. "en", "sw").
    locale = models.CharField(max_length=10, default="en")
    # Reader preferences. ``theme`` is blank until the reader's device first
    # pushes its prefs: every client push carries a theme, so blank means "this
    # account has no saved prefs yet" and the client keeps (and uploads) the
    # device's own instead of adopting these defaults. A non-blank default here
    # turned a dark-mode reader light the moment they signed up.
    theme = models.CharField(max_length=20, blank=True, default="")
    # The library palette (the web app's "Library colours": parchment,
    # cathedral, …) — layered over ``theme``, which stays the brightness. Blank
    # the same way and for the same reason: "never saved", so the device's own
    # choice is kept and uploaded rather than reset to the house palette.
    palette = models.CharField(max_length=20, blank=True, default="")
    font_scale = models.FloatField(default=1.0)
    # Listening (Text-to-Speech) preferences. tts_voice_uri is the device
    # SpeechSynthesis voiceURI — best-effort across devices (a voice absent on
    # another device is ignored and the default is used).
    tts_rate = models.FloatField(default=1.0)
    tts_voice_uri = models.CharField(max_length=255, blank=True, default="")

    # Which Supabase auth providers this account has signed in with, as a
    # comma-joined sorted list (e.g. "email,google"). Captured from the JWT's
    # ``app_metadata.providers`` on each authenticated request, so it fills in
    # going forward — a row created before this existed stays blank until its
    # owner signs in again. Blank means "not yet observed", not "no provider".
    providers = models.CharField(max_length=255, blank=True, default="")
    # Last time an authenticated request from this account was seen. Distinct
    # from ``updated_at`` (which only moves when the profile is *saved*): touched
    # by authentication, throttled to at most once per LAST_SEEN_THROTTLE so it
    # isn't a write on every request. Null until the first sign-in after it was
    # added.
    last_seen_at = models.DateTimeField(null=True, blank=True)

    # The reader's browser IANA timezone (e.g. "Europe/London"), captured
    # client-side on sign-in. NOT an IP address — a rough, privacy-light
    # geography signal only, from which the admin analytics derive an
    # approximate country (accounts/geo.py). Blank until first observed; a row
    # created before this existed stays blank until its owner signs in again.
    timezone = models.CharField(max_length=40, blank=True, default="")

    # The weekly reading goal: "read on N days a week" (1–7), set on the
    # dashboard. Null until the reader's device first sends one — then that
    # device's goal is uploaded rather than replaced by a default (the same
    # "never saved" rule as ``palette``). Range 1–7, as readingGoal.svelte.ts.
    weekly_goal = models.PositiveSmallIntegerField(null=True, blank=True)

    # Which logged-out sign-up band drove this account — the home page's A/B +
    # targeted sign-up prompt (see SIGNUP_VARIANTS). Captured from the JWT's
    # ``user_metadata.signup_variant`` at profile CREATION only (a create-only
    # observation, like the fixture-owned fields): a later login never revisits
    # it, so it records the arm that was showing when the reader actually signed
    # up. Blank for accounts created before this shipped and for sign-ups that
    # carried no variant (e.g. Google OAuth, which can't pass metadata).
    signup_variant = models.CharField(max_length=32, blank=True, default="")

    # Indexed: the admin's recent-sign-ups list orders by it, and the sign-up
    # range counts (signups_7d/30d) filter on it.
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            # The SQL editor and scripts write here too, so the range lives in
            # the DB, not only in the profile API's clamp.
            models.CheckConstraint(
                condition=models.Q(weekly_goal__isnull=True)
                | models.Q(weekly_goal__gte=1, weekly_goal__lte=7),
                name="userprofile_weekly_goal_1_to_7",
            ),
        ]

    def __str__(self) -> str:
        return self.display_name or self.email or str(self.supabase_uid)

    @property
    def provider_list(self) -> list[str]:
        """The recorded sign-in providers, split back into a list."""
        return split_providers(self.providers)


class AdminCapability(models.TextChoices):
    """The feature areas admin access is granted over. Each maps to a set of
    ``/api/admin/*`` endpoints, which declare their capability via the
    ``admin_capability``/``admin_verb`` attributes the ``RequireCapability``
    permission reads (coverage enforced by ``library.tests_admin_access``).
    ``USERS`` is split from ``REPORTING`` on purpose: it exposes PII (names,
    emails, sign-in providers), so viewing it is a distinct grant."""

    REPORTING = "reporting", "Reporting & analytics"
    USERS = "users", "User analytics (PII)"
    AUDIT = "audit", "Content audit & quality"
    PUBLISH = "publish", "Publishing & imports"
    TRANSLATE = "translate", "Translation queue"
    CONTENT_EDIT = "content_edit", "Content-edit queue"
    AUTHORS = "authors", "Author records"
    LANGUAGE_ADMIN = "language_admin", "Language administration"
    EMAIL = "email", "Email campaigns (compose & send)"
    FEEDBACK = "feedback", "Reader feedback queue"


class AdminVerb(models.TextChoices):
    """How far a grant lets someone go, as a ladder — a grant at a higher rank
    satisfies any requirement at or below it (see ``VERB_RANK``)."""

    VIEW = "view", "View"
    SUGGEST = "suggest", "Suggest (file a job; apply nothing)"
    ACT = "act", "Act (apply changes)"
    APPROVE = "approve", "Approve (confirm others' work; pull high-privilege levers)"


#: Ability ladder as data, so the check is a comparison rather than a chain of
#: ``if``s. A grant of ``act`` also satisfies a required ``view``/``suggest``.
VERB_RANK = {
    AdminVerb.VIEW: 0,
    AdminVerb.SUGGEST: 1,
    AdminVerb.ACT: 2,
    AdminVerb.APPROVE: 3,
}

#: Sentinel in ``AdminGrant.languages`` meaning "every language".
ALL_LANGUAGES = "*"


class AdminGrant(models.Model):
    """One scoped admin permission for one person.

    The super admin is still the ``ADMIN_EMAILS`` allowlist (see
    ``accounts.permissions``) — that bootstrap sits OUTSIDE this table so a bad
    grant edit can never lock everyone out. Everyone else's admin power is the
    set of these rows.

    A grant is keyed by EMAIL, not a user FK, so it can be issued before the
    person has ever signed in (there is no local ``User``/``UserProfile`` row
    until then) and activates when that *verified* account authenticates. The
    unit is ``(email, capability) → verb`` over a language scope; a named role
    (Contributor, Language admin) is just a bundle of these rows applied together (see
    the ``admin_grants`` command) — the rows are the truth, the role is a label.
    """

    email = models.EmailField()
    capability = models.CharField(max_length=20, choices=AdminCapability.choices)
    verb = models.CharField(max_length=10, choices=AdminVerb.choices)
    #: Comma-joined language codes this grant covers, or ``"*"`` for all. Endpoints
    #: that aren't language-scoped ignore it (see ``AdminGrant.covers_language``).
    languages = models.CharField(max_length=200, default=ALL_LANGUAGES)
    #: The super admin who issued it, for the access review. The grant/revoke
    #: *events* are recorded in the append-only ``AdminAction`` log.
    granted_by = models.EmailField(blank=True)
    role_label = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # The unique constraint's composite index (email, capability) already
        # serves the email-led lookups (scopes_for / allows), so no separate
        # single-column index is needed.
        constraints = [
            models.UniqueConstraint(fields=["email", "capability"], name="uniq_admin_grant"),
        ]

    def __str__(self) -> str:
        return f"{self.email} · {self.capability}:{self.verb} [{self.languages}]"

    @property
    def language_set(self) -> set[str]:
        # split_providers is the single home for the comma-split "blanks mean
        # nothing" convention (shared with UserProfile.providers).
        return set(split_providers(self.languages))

    def covers_language(self, language) -> bool:
        """True if this grant applies to ``language``. ``None`` means the action
        isn't language-scoped, which any grant for the capability covers."""
        if language is None:
            return True
        codes = self.language_set
        return ALL_LANGUAGES in codes or language in codes

    def satisfies(self, verb) -> bool:
        """True if this grant's verb is at least ``verb`` on the ladder."""
        return VERB_RANK.get(self.verb, -1) >= VERB_RANK.get(verb, 99)

    @classmethod
    def allows(cls, email, capability, verb, language=None) -> bool:
        """Does any grant for ``email`` permit ``verb`` on ``capability`` in
        ``language``? A blank email never matches — the allowlist path is checked
        separately, in :func:`accounts.permissions.has_capability`."""
        email = (email or "").strip().lower()
        if not email:
            return False
        return any(
            g.satisfies(verb) and g.covers_language(language)
            for g in cls.objects.filter(email=email, capability=capability)
        )

    @classmethod
    def scopes_for(cls, email) -> list[dict]:
        """Every grant for ``email`` as plain dicts — for ``/api/auth/me`` and the
        team console."""
        email = (email or "").strip().lower()
        if not email:
            return []
        return [cls.scope_dict(g) for g in cls.objects.filter(email=email).order_by("capability")]

    @staticmethod
    def scope_dict(g) -> dict:
        """One grant row in the shape ``scopes_for`` returns."""
        return {
            "capability": g.capability,
            "verb": g.verb,
            "languages": sorted(g.language_set),
            "role": g.role_label,
        }


class PromptTally(models.Model):
    """How often each sign-up prompt was seen and started, per day.

    The other half of "By where they started" (accounts per prompt): without
    how many people SAW a prompt, a busy page's prompt looks like a winner and
    a quiet one like a loser. One counter per (day, prompt, kind), bumped by
    ``views.PromptEventView``. No reader is identifiable from it: no account,
    address, page or time beyond the day is stored. The same events also go to
    Plausible; this copy lets the admin put views next to accounts.
    """

    class Kind(models.TextChoices):
        SEEN = "seen", "Seen"
        STARTED = "started", "Started"

    day = models.DateField()
    source = models.CharField(max_length=32)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["day", "source", "kind"], name="uniq_prompttally_day_source_kind"),
        ]
        indexes = [models.Index(fields=["day"], name="prompttally_day_idx")]

    def __str__(self) -> str:
        return f"{self.day} {self.source} {self.kind}={self.count}"


class DeletedAccount(models.Model):
    """That an account was deleted, so a token issued to it can't re-create it.

    A Supabase access token is valid until it expires, even after its user is
    gone, and the API makes an account for any valid token it hasn't seen. Only
    a keyed hash of the Supabase id is kept, and only for :data:`KEEP`: longer
    than any token lives, and then nothing remains of the account.
    """

    KEEP = timedelta(days=30)

    uid_hash = models.CharField(max_length=64, unique=True)
    deleted_at = models.DateTimeField(default=timezone.now)

    def __str__(self) -> str:
        return f"deleted {self.deleted_at:%Y-%m-%d}"

    @staticmethod
    def _hash(uid) -> str:
        return salted_hmac("accounts.DeletedAccount", str(uid), algorithm="sha256").hexdigest()

    @classmethod
    def record(cls, uid) -> None:
        cls.objects.filter(deleted_at__lt=timezone.now() - cls.KEEP).delete()
        cls.objects.update_or_create(
            uid_hash=cls._hash(uid), defaults={"deleted_at": timezone.now()}
        )

    @classmethod
    def covers(cls, uid) -> bool:
        return cls.objects.filter(uid_hash=cls._hash(uid)).exists()
