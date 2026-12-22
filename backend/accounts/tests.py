from unittest import mock

import requests
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import UserProfile
from accounts.permissions import is_admin_user
from common.env import origin_url
from common.testing import supabase_response
from reading.models import ChapterMarks, Favorite, ReadingDay, ReadingProgress

User = get_user_model()


class MeViewTests(TestCase):
    """The authenticated profile endpoint — profile mutation and, critically,
    account deletion (a destructive, hard-to-undo action)."""

    def setUp(self):
        self.user = User.objects.create(username="11111111-1111-1111-1111-111111111111")
        self.profile = UserProfile.objects.create(
            user=self.user, supabase_uid=self.user.username, email="me@example.com"
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_patch_sets_trims_and_clears_display_name(self):
        res = self.client.patch("/api/auth/me/", {"display_name": "  James  "}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["display_name"], "James")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.display_name, "James")
        # Empty string clears it back to the email.
        self.client.patch("/api/auth/me/", {"display_name": ""}, format="json")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.display_name, "")

    def test_new_profile_has_no_theme_until_the_device_pushes_one(self):
        # Blank = "no saved prefs yet" (see UserProfile.theme).
        res = self.client.get("/api/auth/me/")
        self.assertEqual(res.data["theme"], "")
        self.client.patch("/api/auth/me/", {"theme": "dark"}, format="json")
        self.assertEqual(self.client.get("/api/auth/me/").data["theme"], "dark")

    def test_weekly_goal_is_unset_until_pushed_then_clamped(self):
        self.assertIsNone(self.client.get("/api/auth/me/").data["weekly_goal"])
        res = self.client.patch("/api/auth/me/", {"weekly_goal": 5}, format="json")
        self.assertEqual(res.data["weekly_goal"], 5)
        for sent, kept in ((12, 7), (0, 1)):
            res = self.client.patch("/api/auth/me/", {"weekly_goal": sent}, format="json")
            self.assertEqual(res.data["weekly_goal"], kept)

    def test_weekly_goal_ignores_what_is_not_a_whole_number(self):
        self.client.patch("/api/auth/me/", {"weekly_goal": 3}, format="json")
        for junk in ("5", 4.5, True, None):
            self.client.patch("/api/auth/me/", {"weekly_goal": junk}, format="json")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.weekly_goal, 3)

    def test_palette_is_blank_until_pushed_and_only_takes_known_palettes(self):
        # Blank = "never saved", like theme: the device's own choice is kept.
        self.assertEqual(self.client.get("/api/auth/me/").data["palette"], "")
        res = self.client.patch("/api/auth/me/", {"palette": "hearth"}, format="json")
        self.assertEqual(res.data["palette"], "hearth")
        self.client.patch("/api/auth/me/", {"palette": "neon"}, format="json")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.palette, "hearth")
        # The Church year is stored as the choice, never as the season it
        # resolved to on the day it was saved.
        res = self.client.patch("/api/auth/me/", {"palette": "liturgical"}, format="json")
        self.assertEqual(res.data["palette"], "liturgical")
        # A seasonal palette is something the app applies, not a choice.
        self.client.patch("/api/auth/me/", {"palette": "violet"}, format="json")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.palette, "liturgical")

    def test_patch_stores_and_returns_timezone(self):
        res = self.client.patch(
            "/api/auth/me/", {"timezone": "  Europe/London  "}, format="json"
        )
        self.assertEqual(res.status_code, 200)
        # Trimmed on the way in, echoed back in the serialized profile.
        self.assertEqual(res.data["timezone"], "Europe/London")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.timezone, "Europe/London")

    def test_delete_removes_profile_and_cascades_all_reading_data(self):
        ReadingProgress.objects.create(
            profile=self.profile, kind="book", book_slug="humility",
            language="en", chapter_order=1, paragraph_index=0,
        )
        Favorite.objects.create(profile=self.profile, kind="book", slug="humility")
        ChapterMarks.objects.create(
            profile=self.profile, kind="book", book_slug="humility",
            chapter_order=1, marks=[],
        )
        ReadingDay.objects.create(profile=self.profile, day="2026-07-20")
        pid = self.profile.id

        res = self.client.delete("/api/auth/me/")
        self.assertEqual(res.status_code, 204)

        self.assertFalse(UserProfile.objects.filter(id=pid).exists())
        for model in (ReadingProgress, Favorite, ChapterMarks, ReadingDay):
            self.assertEqual(model.objects.filter(profile_id=pid).count(), 0)

    def test_delete_only_touches_the_requesters_own_data(self):
        other_user = User.objects.create(username="22222222-2222-2222-2222-222222222222")
        other = UserProfile.objects.create(
            user=other_user, supabase_uid=other_user.username, email="other@example.com"
        )
        Favorite.objects.create(profile=other, kind="book", slug="humility")

        self.client.delete("/api/auth/me/")

        self.assertTrue(UserProfile.objects.filter(id=other.id).exists())
        self.assertEqual(Favorite.objects.filter(profile=other).count(), 1)

    def test_requires_auth(self):
        anon = APIClient()
        self.assertEqual(anon.get("/api/auth/me/").status_code, 401)
        self.assertEqual(anon.delete("/api/auth/me/").status_code, 401)


@override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SERVICE_ROLE_KEY="srk")
class MeDeleteRemovesSignInTests(TestCase):
    """The reader's own "Delete my account" removes the account outright: the
    Supabase sign-in first (App Store 5.1.1(v) wants the account gone, not only
    its data), then every Ochorus row. If Supabase fails, nothing is touched.
    ``delete_account`` itself (grants, "already gone", no Supabase configured)
    is covered in ``library.tests_admin_user_delete``; these pin the wiring."""

    def setUp(self):
        self.user = User.objects.create(
            username="33333333-3333-3333-3333-333333333333", email="me@example.com"
        )
        self.profile = UserProfile.objects.create(
            user=self.user, supabase_uid=self.user.username, email="me@example.com"
        )
        Favorite.objects.create(profile=self.profile, kind="book", slug="humility")
        self.other_user = User.objects.create(username="44444444-4444-4444-4444-444444444444")
        self.other = UserProfile.objects.create(
            user=self.other_user, supabase_uid=self.other_user.username, email="o@example.com"
        )
        Favorite.objects.create(profile=self.other, kind="book", slug="humility")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _intact(self, user, profile):
        return (
            User.objects.filter(pk=user.pk).exists()
            and UserProfile.objects.filter(pk=profile.pk).exists()
            and Favorite.objects.filter(profile=profile).exists()
        )

    @mock.patch("accounts.supabase_admin.requests.request", return_value=supabase_response(200))
    def test_deletes_only_the_requesters_sign_in_and_rows(self, request):
        res = self.client.delete("/api/auth/me/")
        self.assertEqual(res.status_code, 204, res.content)
        # One Supabase call, for the requester's own sign-in.
        request.assert_called_once()
        method, url = request.call_args.args
        self.assertEqual(method, "delete")
        self.assertTrue(url.endswith(f"/auth/v1/admin/users/{self.user.username}"))
        # The Django user goes too, not only the profile.
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(Favorite.objects.filter(profile_id=self.profile.pk).exists())
        # Another reader is untouched.
        self.assertTrue(self._intact(self.other_user, self.other))

    def test_supabase_failure_deletes_nothing(self):
        for failure in (
            {"return_value": supabase_response(500)},
            {"side_effect": requests.ConnectionError("down")},
        ):
            with self.subTest(**failure), mock.patch(
                "accounts.supabase_admin.requests.request", **failure
            ):
                self.assertEqual(self.client.delete("/api/auth/me/").status_code, 502)
                self.assertTrue(self._intact(self.user, self.profile))


class SignupSourceViewTests(TestCase):
    """POST /api/auth/signup-source/ — attributes an OAuth (or any) sign-up to
    the band it saw, create-only and fresh-only."""

    def setUp(self):
        self.user = User.objects.create(username="11111111-1111-1111-1111-111111111111")
        self.profile = UserProfile.objects.create(
            user=self.user, supabase_uid=self.user.username, email="me@example.com"
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _post(self, variant):
        return self.client.post(
            "/api/auth/signup-source/", {"signup_variant": variant}, format="json"
        )

    def test_tags_a_fresh_blank_profile(self):
        res = self._post("library")
        self.assertEqual(res.status_code, 204)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.signup_variant, "library")

    def test_tags_a_prompt_source_too(self):
        # Not only the home band: any sign-up prompt (here the reader's
        # chapter-end card) is a known source.
        self._post("chapter_end")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.signup_variant, "chapter_end")

    def test_is_create_only_never_overwrites(self):
        self.profile.signup_variant = "keep"
        self.profile.save(update_fields=["signup_variant"])
        self._post("library")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.signup_variant, "keep")

    def test_does_not_tag_an_old_profile(self):
        # A returning reader whose account predates this sign-in must not be
        # tagged by a stale stored arm, even though the field is still blank.
        from datetime import timedelta

        from django.utils import timezone

        UserProfile.objects.filter(pk=self.profile.pk).update(
            created_at=timezone.now() - timedelta(hours=2)
        )
        self._post("library")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.signup_variant, "")

    def test_unknown_variant_is_ignored(self):
        res = self._post("bogus")
        self.assertEqual(res.status_code, 204)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.signup_variant, "")

    def test_requires_auth(self):
        anon = APIClient()
        res = anon.post(
            "/api/auth/signup-source/", {"signup_variant": "keep"}, format="json"
        )
        self.assertEqual(res.status_code, 401)


class OriginUrlTests(TestCase):
    def test_strips_rest_path(self):
        # The exact misconfiguration that broke prod JWT validation.
        self.assertEqual(
            origin_url("https://abc.supabase.co/rest/v1/"),
            "https://abc.supabase.co",
        )

    def test_strips_auth_path_and_query(self):
        self.assertEqual(
            origin_url("https://abc.supabase.co/auth/v1?x=1"),
            "https://abc.supabase.co",
        )

    def test_plain_origin_unchanged(self):
        self.assertEqual(
            origin_url("https://abc.supabase.co"), "https://abc.supabase.co"
        )

    def test_trailing_slash_trimmed(self):
        self.assertEqual(
            origin_url("https://abc.supabase.co/"), "https://abc.supabase.co"
        )

    def test_preserves_port(self):
        self.assertEqual(
            origin_url("http://localhost:54321/rest/v1"), "http://localhost:54321"
        )

    def test_missing_scheme_keeps_host(self):
        self.assertEqual(origin_url("abc.supabase.co/rest/v1"), "abc.supabase.co")

    def test_blank(self):
        self.assertEqual(origin_url(""), "")
        self.assertEqual(origin_url("  "), "")


def _request(remote_addr: str, *, verified: bool | None = None):
    from django.test import RequestFactory

    req = RequestFactory().get("/api/admin/stats/", REMOTE_ADDR=remote_addr)
    if verified is not None:
        # DRF puts the decoded JWT on request.auth; mimic a token that does (or
        # does not) assert the email is verified.
        req.auth = {"email_verified": verified}
    return req


class IsAdminUserTests(TestCase):
    @override_settings(DEBUG=True, ADMIN_EMAILS=set())
    def test_debug_bypasses_check_for_loopback_requests(self):
        self.assertTrue(is_admin_user(User(email=""), _request("127.0.0.1")))
        self.assertTrue(is_admin_user(User(email=""), _request("::1")))

    @override_settings(DEBUG=True, ADMIN_EMAILS={"admin@example.com"})
    def test_debug_does_not_bypass_for_remote_requests(self):
        # A misconfigured DJANGO_DEBUG=true on a real host must not open the
        # admin surface to the internet — remote clients still need the list.
        self.assertFalse(is_admin_user(User(email=""), _request("203.0.113.9")))
        self.assertFalse(
            is_admin_user(User(email="someone@example.com"), _request("203.0.113.9"))
        )
        self.assertTrue(
            is_admin_user(
                User(email="admin@example.com"), _request("203.0.113.9", verified=True)
            )
        )

    @override_settings(DEBUG=True, ADMIN_EMAILS=set())
    def test_debug_does_not_bypass_without_a_request(self):
        self.assertFalse(is_admin_user(User(email="")))

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_allowlisted_verified_email_allowed(self):
        self.assertTrue(
            is_admin_user(
                User(email="admin@example.com"), _request("203.0.113.9", verified=True)
            )
        )

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_case_insensitive(self):
        self.assertTrue(
            is_admin_user(
                User(email="Admin@Example.com"), _request("203.0.113.9", verified=True)
            )
        )

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_allowlisted_but_unverified_email_denied(self):
        # The core fix: an allowlisted address whose token does NOT assert the
        # email is verified must not be treated as admin (email-confirmation-off
        # takeover). Verify=False models exactly that token.
        self.assertFalse(
            is_admin_user(
                User(email="admin@example.com"), _request("203.0.113.9", verified=False)
            )
        )

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_allowlisted_without_a_token_denied(self):
        # No request/token at all (e.g. an internal call) never counts as admin.
        self.assertFalse(is_admin_user(User(email="admin@example.com")))
        self.assertFalse(
            is_admin_user(User(email="admin@example.com"), _request("203.0.113.9"))
        )

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_other_email_denied(self):
        self.assertFalse(
            is_admin_user(
                User(email="someone@example.com"), _request("203.0.113.9", verified=True)
            )
        )

    @override_settings(DEBUG=False, ADMIN_EMAILS={"admin@example.com"})
    def test_blank_email_denied(self):
        self.assertFalse(is_admin_user(User(email="")))


class RobotsTxtTests(TestCase):
    """/robots.txt on the API host keeps crawlers off everything EXCEPT the
    public library endpoints, which Googlebot's renderer must fetch to hydrate
    the prerendered pages (blocking them hydrates into a noindex error page)."""

    def test_it_allows_only_the_public_library(self):
        res = APIClient().get("/robots.txt")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "text/plain")
        lines = res.content.decode().splitlines()
        self.assertEqual(lines, ["User-agent: *", "Allow: /api/library/", "Disallow: /"])

    def test_the_edge_may_serve_a_stale_copy_while_the_api_errors(self):
        # A 5xx robots.txt stops Google fetching from this host at all.
        cache = APIClient().get("/robots.txt")["Cache-Control"]
        self.assertIn("stale-if-error=", cache)
        self.assertNotIn("s-maxage", cache)  # on Cloudflare it disables stale-if-error


class HealthEndpointTests(TestCase):
    """/api/health/ is Render's liveness probe AND the content fingerprint the
    static web build waits on before prerendering (see
    frontend/scripts/await-api-release.mjs)."""

    @override_settings(RELEASE_COMMIT="abc123def456")
    def test_reports_the_commit_it_is_serving(self):
        res = APIClient().get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "ok")
        self.assertEqual(res.data["commit"], "abc123def456")

    @override_settings(RELEASE_COMMIT="")
    def test_commit_is_present_but_empty_when_unset(self):
        res = APIClient().get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("commit", res.data)
        self.assertEqual(res.data["commit"], "")

    def test_publishes_the_content_digest_the_web_build_compares(self):
        from library.content_fixtures import content_digest

        res = APIClient().get("/api/health/")
        self.assertEqual(res.data["content_version"], content_digest())

    def test_reports_the_database_as_reachable_on_the_happy_path(self):
        res = APIClient().get("/api/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["database"], "ok")

    def test_returns_503_when_the_database_is_unreachable(self):
        """A container that can't reach Postgres must report unhealthy, not a
        green file-walk — otherwise Render keeps routing to an instance whose
        every real endpoint 500s. The file-derived fields still ride along so
        the web build's poller reads them (and, seeing a non-200, simply waits).
        """
        from unittest import mock

        from django.db import OperationalError

        # Simulate a dead database at the cursor: the probe's SELECT 1 raises.
        with mock.patch(
            "django.db.connection.cursor", side_effect=OperationalError("connection refused")
        ):
            res = APIClient().get("/api/health/")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.data["status"], "error")
        self.assertEqual(res.data["database"], "error")
        # Still present so the web build's poller can read them off a 503.
        self.assertIn("content_version", res.data)
        self.assertIn("commit", res.data)

    def test_the_digest_matches_what_the_web_build_computes(self):
        """The gate is a Python digest compared against a JavaScript one, and if
        the two rules ever drift the build either hangs for its whole timeout or
        stops checking anything.

        Recomputed here by the DOCUMENTED rule — every file under every root in
        content_sources.json, keyed by "<root>/<path within root>", roots sorted
        and paths sorted within a root — written out independently of the
        implementation. That is what makes it a contract test rather than a
        restatement: changing how content_digest() works has to be a deliberate
        change here too, and this is the only place that notices the JavaScript
        side has been left behind.
        """
        import hashlib

        from library.content_fixtures import (
            compute_content_digest,
            content_roots,
        )

        h = hashlib.sha256()
        seen = 0
        for label, root in sorted(content_roots()):
            if not root.exists():
                continue
            if root.is_file():
                # A file root is keyed by its own name, with no relative part —
                # the seed modules, named individually because a `/**` over a
                # Python package would sweep in __pycache__ and the API image
                # and the web build would digest the same content differently.
                seen += 1
                h.update(label.encode())
                h.update(b"\0")
                h.update(hashlib.sha256(root.read_bytes()).hexdigest().encode())
                h.update(b"\0")
                continue
            rels = sorted(
                p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
            )
            for rel in rels:
                seen += 1
                h.update(f"{label}/{rel}".encode())
                h.update(b"\0")
                h.update(hashlib.sha256((root / rel).read_bytes()).hexdigest().encode())
                h.update(b"\0")
        self.assertTrue(seen, "no reader content to digest")
        # compute_content_digest, not content_digest: the latter prefers the
        # value baked into the image, which is the right thing at runtime and
        # would make this test assert nothing.
        self.assertEqual(compute_content_digest(), h.hexdigest()[:16])

    def test_a_baked_digest_is_served_in_preference_to_walking_the_disk(self):
        """/api/health/ is Render's LIVENESS probe. Computing the digest reads
        ~90 MB — 8s cold — so the image build bakes it and the endpoint serves
        that file. If this ever stopped being preferred, the first request a
        fresh container answered would be the slow one."""
        import tempfile
        from pathlib import Path
        from unittest import mock

        from library.content_fixtures import content_digest

        with tempfile.TemporaryDirectory() as tmp:
            baked = Path(tmp) / ".content-version"
            baked.write_text("deadbeefdeadbeef\n")
            with mock.patch("library.content_fixtures.BAKED_DIGEST_FILE", baked):
                content_digest.cache_clear()
                self.assertEqual(content_digest(), "deadbeefdeadbeef")
        content_digest.cache_clear()


class PromptEventViewTests(TestCase):
    """POST /api/auth/prompt-event/: anonymous daily counters of sign-up
    prompts seen and started, the views half of the admin's prompt funnel."""

    def setUp(self):
        self.client = APIClient()

    def _post(self, payload, **kw):
        return self.client.post("/api/auth/prompt-event/", payload, format="json", **kw)

    def _count(self, source, kind):
        from accounts.models import PromptTally

        row = PromptTally.objects.filter(source=source, kind=kind).first()
        return row.count if row else 0

    def test_counts_seen_and_started_per_prompt_per_day(self):
        for _ in range(3):
            self.assertEqual(self._post({"source": "chapter_end", "kind": "seen"}).status_code, 204)
        self._post({"source": "chapter_end", "kind": "started"})
        self._post({"source": "footer", "kind": "seen"})
        self.assertEqual(self._count("chapter_end", "seen"), 3)
        self.assertEqual(self._count("chapter_end", "started"), 1)
        self.assertEqual(self._count("footer", "seen"), 1)

    def test_ignores_unknown_prompts_and_kinds_without_saying_so(self):
        from accounts.models import PromptTally

        for payload in (
            {"source": "not-a-prompt", "kind": "seen"},
            {"source": "footer", "kind": "clicked"},
            {"source": ["footer"], "kind": "seen"},
            {},
        ):
            self.assertEqual(self._post(payload).status_code, 204)
        self.assertFalse(PromptTally.objects.exists())

    def test_takes_json_only(self):
        # A form post would let any page make its visitors bump counters.
        res = self.client.post("/api/auth/prompt-event/", {"source": "footer", "kind": "seen"})
        self.assertEqual(res.status_code, 415)
        self.assertEqual(self._count("footer", "seen"), 0)

    def test_stores_nothing_about_the_reader(self):
        from accounts.models import PromptTally

        user = User.objects.create(username="22222222-2222-2222-2222-222222222222")
        self.client.force_authenticate(user)
        self._post({"source": "header", "kind": "started"})
        fields = {f.name for f in PromptTally._meta.get_fields()}
        self.assertEqual(fields, {"id", "day", "source", "kind", "count"})


class WeeklyGoalConstraintTests(TestCase):
    def test_the_database_refuses_a_goal_outside_one_to_seven(self):
        from django.db import IntegrityError, transaction

        user = User.objects.create(username="33333333-3333-3333-3333-333333333333")
        profile = UserProfile.objects.create(user=user, supabase_uid=user.username)
        for bad in (0, 8):
            with self.assertRaises(IntegrityError), transaction.atomic():
                UserProfile.objects.filter(pk=profile.pk).update(weekly_goal=bad)
        UserProfile.objects.filter(pk=profile.pk).update(weekly_goal=7)
