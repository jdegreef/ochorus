"""The request id travels from the request to the response and the log."""

from __future__ import annotations

import logging
import os
from unittest import mock

from django.test import SimpleTestCase

from config import db_session
from config.request_id import HEADER, RequestIdFilter, current_request_id


class RequestIdTests(SimpleTestCase):
    def test_a_fresh_id_is_returned_on_every_response(self):
        r1 = self.client.get("/api/does-not-exist/")
        r2 = self.client.get("/api/does-not-exist/")
        self.assertRegex(r1[HEADER], r"^[0-9a-f]{32}$")
        self.assertNotEqual(r1[HEADER], r2[HEADER])

    def test_an_edge_id_is_kept(self):
        r = self.client.get("/api/does-not-exist/", HTTP_X_REQUEST_ID="edge-1234abcd")
        self.assertEqual(r[HEADER], "edge-1234abcd")

    def test_an_unsafe_id_is_replaced(self):
        r = self.client.get(
            "/api/does-not-exist/", HTTP_X_REQUEST_ID="bad id\nInjected: 1"
        )
        self.assertRegex(r[HEADER], r"^[0-9a-f]{32}$")

    def test_the_not_found_log_line_carries_the_id(self):
        """django.request logs after the middleware chain returns."""
        with self.assertLogs("django.request", "WARNING") as logs:
            r = self.client.get("/api/does-not-exist/")
        record = logs.records[0]
        RequestIdFilter().filter(record)
        self.assertEqual(record.request_id, r[HEADER])

    def test_a_record_with_no_request_carries_a_dash(self):
        import contextvars

        def fresh():
            record = logging.LogRecord("x", logging.INFO, __file__, 1, "m", None, None)
            RequestIdFilter().filter(record)
            return record.request_id, current_request_id()

        self.assertEqual(contextvars.Context().run(fresh), ("-", "-"))


class StatementTimeoutTests(SimpleTestCase):
    def test_off_outside_the_web_process(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(db_session.ENV_FLAG, None)
            self.assertEqual(db_session.statement_timeout_ms(), 0)

    def test_thirty_seconds_in_the_web_process(self):
        with mock.patch.dict(os.environ, {db_session.ENV_FLAG: "1"}):
            os.environ.pop("DB_STATEMENT_TIMEOUT_MS", None)
            self.assertEqual(db_session.statement_timeout_ms(), 30000)

    def test_overridable_and_never_negative(self):
        with mock.patch.dict(
            os.environ, {db_session.ENV_FLAG: "1", "DB_STATEMENT_TIMEOUT_MS": "-5"}
        ):
            self.assertEqual(db_session.statement_timeout_ms(), 0)
        with mock.patch.dict(
            os.environ, {db_session.ENV_FLAG: "1", "DB_STATEMENT_TIMEOUT_MS": "5000"}
        ):
            self.assertEqual(db_session.statement_timeout_ms(), 5000)
