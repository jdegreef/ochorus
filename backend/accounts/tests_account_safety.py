"""An admin address Supabase doesn't vouch for, and a deleted account's token."""

from __future__ import annotations

import time
from types import SimpleNamespace
from unittest import mock

import jwt
import requests
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from . import supabase_admin
from .deletion import delete_account
from .models import AdminGrant, DeletedAccount, UserProfile
from .permissions import _verified_email, is_admin_user

SECRET = "s" * 40
UID = "00000000-0000-4000-8000-0000000000aa"
#: What a user can write into their own token with ``updateUser``.
SELF_ASSERTED = {"user_metadata": {"email_verified": True}}


def _response(status=200, **body):
    return mock.Mock(
        status_code=status,
        ok=status < 400,
        json=lambda: body,
        raise_for_status=mock.Mock(
            side_effect=requests.HTTPError(str(status)) if status >= 400 else None
        ),
    )


@override_settings(
    DEBUG=False,
    ADMIN_EMAILS={"admin@example.com"},
    SUPABASE_URL="https://p.supabase.co",
    SUPABASE_SERVICE_ROLE_KEY="service",
    # Local dev runs without a cache (settings.CACHES); this is about one.
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
)
class SupabaseVouchesForAdminsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = SimpleNamespace(username=UID, email="admin@example.com")
        self.request = SimpleNamespace(auth=SELF_ASSERTED, META={}, user=self.user)

    def _asked(self, response):
        return mock.patch.object(supabase_admin.requests, "request", side_effect=[response])

    def test_a_self_asserted_address_is_not_admin(self):
        with self._asked(_response(email="admin@example.com", email_confirmed_at=None)):
            self.assertFalse(is_admin_user(self.user, self.request))

    def test_a_confirmed_one_is_and_the_answer_is_reused(self):
        confirmed = _response(email="Admin@example.com", email_confirmed_at="2026-01-01")
        with self._asked(confirmed) as asked:
            self.assertTrue(is_admin_user(self.user, self.request))
            self.assertTrue(is_admin_user(self.user, self.request))
        asked.assert_called_once()

    def test_an_outage_does_not_lock_admins_out(self):
        for down in (requests.ConnectionError("down"), _response(503), _response(401)):
            with self.subTest(down=down), self._asked(down):
                self.assertTrue(is_admin_user(self.user, self.request))

    def test_a_grant_is_held_to_the_same_bar(self):
        self.user.email = "helper@example.com"
        AdminGrant.objects.create(email="helper@example.com", capability="feedback", verb="view")
        with self._asked(_response(email="helper@example.com", email_confirmed_at=None)):
            self.assertIsNone(_verified_email(self.user, self.request))

    def test_an_ordinary_reader_costs_no_call(self):
        self.user.email = "reader@example.com"
        with self._asked(_response(500)) as asked:
            self.assertEqual(_verified_email(self.user, self.request), "reader@example.com")
        asked.assert_not_called()


@override_settings(SUPABASE_URL="https://p.supabase.co", SUPABASE_SERVICE_ROLE_KEY="service")
class ConfirmEmailSettingTests(SimpleTestCase):
    def test_reads_the_projects_setting(self):
        for auto, expected in ((False, True), (True, False), (None, None)):
            cache.clear()
            with (
                self.subTest(auto=auto),
                mock.patch.object(
                    supabase_admin.requests, "get", return_value=_response(mailer_autoconfirm=auto)
                ),
            ):
                self.assertIs(supabase_admin.confirms_emails(), expected)
        cache.clear()


@override_settings(
    SUPABASE_JWT_SECRET=SECRET,
    SUPABASE_URL="",
    SUPABASE_JWT_ISSUER="",
    SUPABASE_JWT_AUDIENCE="authenticated",
)
class DeletedAccountTests(TestCase):
    def _client(self, uid=UID):
        claims = {
            "sub": uid,
            "email": "gone@example.com",
            "aud": "authenticated",
            "exp": int(time.time()) + 3000,
        }
        client = APIClient()
        token = jwt.encode(claims, SECRET, algorithm="HS256")
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return client

    def _delete(self, auth_deleted):
        with mock.patch(
            "accounts.deletion.supabase_admin.delete_user", return_value=auth_deleted
        ):
            delete_account(UserProfile.objects.get(supabase_uid=UID))

    def test_an_old_token_does_not_bring_the_account_back(self):
        phone = self._client()
        self.assertEqual(phone.get("/api/auth/me/").status_code, 200)
        self._delete(True)
        res = phone.post("/api/reading/merge/", {"activity": ["2026-01-01"]}, format="json")
        self.assertIn(res.status_code, (401, 403))
        self.assertFalse(get_user_model().objects.filter(username=UID).exists())
        # Nothing that identifies the reader is kept.
        self.assertNotIn(UID, DeletedAccount.objects.get().uid_hash)
        # Public pages still work with the old token, and other readers sign in.
        self.assertEqual(phone.get("/api/library/languages/").status_code, 200)
        other = self._client("00000000-0000-4000-8000-0000000000bb")
        self.assertEqual(other.get("/api/auth/me/").status_code, 200)

    def test_a_sign_in_that_survives_may_return(self):
        reader = self._client()
        reader.get("/api/auth/me/")
        self._delete(False)
        self.assertEqual(reader.get("/api/auth/me/").status_code, 200)
