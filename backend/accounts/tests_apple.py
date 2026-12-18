"""Sign in with Apple revoke (accounts.apple, POST /api/auth/apple/revoke/).

Apple is faked at ``requests.post``; the client secret is signed with a key
made for the test, and checked the way Apple would.
"""

from __future__ import annotations

from unittest import mock

import jwt
import requests
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts import apple
from common.testing import supabase_response as _resp

_KEY = ec.generate_private_key(ec.SECP256R1())
_PEM = _KEY.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption(),
).decode()

APPLE = {
    "APPLE_TEAM_ID": "TEAM123456",
    "APPLE_KEY_ID": "KEY1234567",
    # As an env var often carries it: newlines escaped.
    "APPLE_PRIVATE_KEY": _PEM.replace("\n", "\\n"),
    "APPLE_CLIENT_ID": "com.ochorus.app",
}
URL = "/api/auth/apple/revoke/"


@override_settings(**APPLE)
class AppleRevokeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(get_user_model().objects.create(username="apple-reader"))

    @mock.patch("accounts.apple.requests.post")
    def test_trades_the_code_then_revokes_the_refresh_token(self, post):
        post.side_effect = [_resp(200, {"refresh_token": "r1", "access_token": "a1"}), _resp(200)]
        res = self.client.post(URL, {"code": "c0de"}, format="json")
        self.assertEqual(res.status_code, 204, res.content)

        (token_url,), token_call = post.call_args_list[0]
        self.assertEqual(token_url, "https://appleid.apple.com/auth/token")
        self.assertEqual(token_call["data"]["code"], "c0de")
        self.assertEqual(token_call["data"]["grant_type"], "authorization_code")
        (revoke_url,), revoke_call = post.call_args_list[1]
        self.assertEqual(revoke_url, "https://appleid.apple.com/auth/revoke")
        self.assertEqual(revoke_call["data"]["token"], "r1")
        self.assertEqual(revoke_call["data"]["token_type_hint"], "refresh_token")

        # The client secret is what Apple checks: ES256 with our key and kid,
        # issued by the team, for the app, to Apple.
        secret = token_call["data"]["client_secret"]
        self.assertEqual(jwt.get_unverified_header(secret)["kid"], "KEY1234567")
        claims = jwt.decode(
            secret, _KEY.public_key(), algorithms=["ES256"], audience="https://appleid.apple.com"
        )
        self.assertEqual((claims["iss"], claims["sub"]), ("TEAM123456", "com.ochorus.app"))
        self.assertLessEqual(claims["exp"] - claims["iat"], 300)

    @mock.patch("accounts.apple.requests.post")
    def test_apple_refusing_the_code_is_a_502(self, post):
        post.return_value = _resp(400, {"error": "invalid_grant"})
        self.assertEqual(self.client.post(URL, {"code": "old"}, format="json").status_code, 502)
        post.assert_called_once()  # no revoke without a token

    @mock.patch("accounts.apple.requests.post", side_effect=requests.ConnectionError("down"))
    def test_apple_unreachable_is_a_502(self, _):
        self.assertEqual(self.client.post(URL, {"code": "c"}, format="json").status_code, 502)

    @override_settings(APPLE_PRIVATE_KEY="not a key")
    @mock.patch("accounts.apple.requests.post")
    def test_a_malformed_key_is_a_502_and_calls_nobody(self, post):
        self.assertEqual(self.client.post(URL, {"code": "c"}, format="json").status_code, 502)
        post.assert_not_called()

    @override_settings(APPLE_KEY_ID="")
    @mock.patch("accounts.apple.requests.post")
    def test_unconfigured_is_a_503_and_calls_nobody(self, post):
        self.assertEqual(self.client.post(URL, {"code": "c"}, format="json").status_code, 503)
        post.assert_not_called()

    @mock.patch("accounts.apple.requests.post")
    def test_needs_a_code(self, post):
        for body in ({}, {"code": ""}, {"code": 5}, {"code": "x" * 600}):
            with self.subTest(body=body):
                self.assertEqual(self.client.post(URL, body, format="json").status_code, 400)
        post.assert_not_called()

    def test_needs_a_signed_in_reader(self):
        self.assertEqual(APIClient().post(URL, {"code": "c"}, format="json").status_code, 401)

    @override_settings(APPLE_TEAM_ID="")
    def test_is_configured_needs_every_value(self):
        self.assertFalse(apple.is_configured())
