"""The welcome email is sent on a reader's first sign-in, off the request.

Contract (``accounts.authentication`` → ``emails.lifecycle.send_welcome_soon``):

* creating a profile queues exactly one welcome, after the commit;
* a returning sign-in queues nothing;
* nothing about the email can fail sign-in — not queueing, not sending;
* the cron's welcome step stays as the fallback, and never double-sends.
"""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta
from unittest import mock

import jwt
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from accounts.authentication import SupabaseJWTAuthentication
from accounts.models import UserProfile

from .lifecycle import WELCOME_DELAY_SECONDS, _in_background, send_due, welcome_key
from .models import EmailMessage, SendStatus

SECRET = "test-jwt-secret"
AUD = "authenticated"
SUB = "22222222-2222-2222-2222-222222222222"


def _request():
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": SUB,
            "aud": AUD,
            "iat": now,
            "exp": now + timedelta(hours=1),
            "email": "new@example.com",
            "email_verified": True,
        },
        SECRET,
        algorithm="HS256",
    )
    return APIRequestFactory().get(
        "/api/auth/me/", HTTP_AUTHORIZATION=f"Bearer {token}"
    )


def _inline(fn, *args, delay=0):
    fn(*args)


@override_settings(
    DEBUG=False,
    SUPABASE_JWT_SECRET=SECRET,
    SUPABASE_JWT_AUDIENCE=AUD,
    SUPABASE_URL="",
    SUPABASE_SERVICE_ROLE_KEY="",
    EMAIL_ENABLED=True,
    RESEND_API_KEY="test-key",
    API_PUBLIC_URL="https://api.test",
    PUBLIC_SITE_URL="https://ochorus.test",
    EMAIL_SEND_RATE=0,
)
@mock.patch("emails.lifecycle._in_background", side_effect=_inline)
@mock.patch("emails.sending.send_email", return_value="resend-welcome")
class WelcomeOnFirstSignInTests(TestCase):
    def sign_in(self):
        with self.captureOnCommitCallbacks(execute=True):
            result = SupabaseJWTAuthentication().authenticate(_request())
        self.assertIsNotNone(result, "sign-in must succeed")
        return UserProfile.objects.get(supabase_uid=SUB)

    def test_first_sign_in_sends_the_welcome(self, send, background):
        profile = self.sign_in()
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.kwargs["to"], "new@example.com")
        message = EmailMessage.objects.get(idempotency_key=welcome_key(profile))
        self.assertEqual(message.status, SendStatus.SENT)

    def test_returning_sign_in_queues_nothing(self, send, background):
        self.sign_in()
        self.sign_in()
        self.assertEqual(background.call_count, 1)
        self.assertEqual(send.call_count, 1)

    def test_sweep_does_not_send_a_second_welcome(self, send, background):
        profile = self.sign_in()
        self.assertIsNone(send_due(profile))
        self.assertEqual(send.call_count, 1)

    def test_it_waits_before_sending(self, send, background):
        self.sign_in()
        self.assertEqual(background.call_args.kwargs["delay"], WELCOME_DELAY_SECONDS)

    # Every email language open: this test sends in another one (EMAIL_LANGUAGES).
    @override_settings(EMAIL_LANGUAGES={"*"})
    def test_language_saved_after_sign_up_is_the_one_used(self, send, background):
        # The site saves a new reader's language in a follow-up request, after
        # the profile was created with the default "en". The delayed send reads
        # the profile afresh, so it greets them in their language.
        queued = []
        background.side_effect = lambda fn, *args, delay=0: queued.append((fn, args))
        profile = self.sign_in()
        self.assertEqual(profile.locale, "en")
        UserProfile.objects.filter(pk=profile.pk).update(locale="es")
        for fn, args in queued:
            fn(*args)
        self.assertEqual(send.call_args.kwargs["subject"], "Bienvenido a Ochorus")
        message = EmailMessage.objects.get(idempotency_key=welcome_key(profile))
        self.assertEqual(message.locale, "es")

    def test_nothing_is_queued_before_the_commit(self, send, background):
        # Without the commit the thread could not see the new profile.
        SupabaseJWTAuthentication().authenticate(_request())
        background.assert_not_called()
        send.assert_not_called()

    def test_a_failed_send_does_not_fail_sign_in_and_the_sweep_retries(
        self, send, background
    ):
        send.side_effect = RuntimeError("resend is down")
        with self.assertLogs("emails.lifecycle", level="ERROR"):
            profile = self.sign_in()
        send.side_effect = None
        send.return_value = "resend-retry"
        # The sweep's welcome waits as long as the sign-in one does.
        UserProfile.objects.filter(pk=profile.pk).update(
            created_at=timezone.now() - timedelta(seconds=WELCOME_DELAY_SECONDS)
        )
        profile.refresh_from_db()
        message = send_due(profile)
        self.assertEqual(message.status, SendStatus.SENT)
        self.assertEqual(message.lifecycle_step, "welcome")

    def test_a_failure_to_queue_does_not_fail_sign_in(self, send, background):
        with (
            mock.patch(
                "emails.lifecycle.send_welcome_soon", side_effect=RuntimeError("boom")
            ),
            self.assertLogs("accounts.authentication", level="ERROR"),
        ):
            self.sign_in()
        send.assert_not_called()

    @override_settings(EMAIL_ENABLED=False)
    def test_with_sending_off_it_records_a_skip_and_sends_nothing(
        self, send, background
    ):
        profile = self.sign_in()
        send.assert_not_called()
        message = EmailMessage.objects.get(idempotency_key=welcome_key(profile))
        self.assertEqual(message.status, SendStatus.SKIPPED)


class InBackgroundTests(TestCase):
    def test_runs_the_function_on_a_separate_daemon_thread(self):
        ran = threading.Event()
        seen = {}

        def work(value):
            seen["value"] = value
            seen["thread"] = threading.current_thread()
            ran.set()

        _in_background(work, 42, delay=0.05)
        self.assertTrue(ran.wait(timeout=5))
        self.assertEqual(seen["value"], 42)
        self.assertIsNot(seen["thread"], threading.current_thread())
        self.assertTrue(seen["thread"].daemon)
