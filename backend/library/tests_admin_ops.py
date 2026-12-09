"""System status operations: pending deploy, Deploy now, open PRs, chores."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import requests
from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from . import chores
from .admin_views import ops
from .models import AdminAction


def _ok(payload, status_code=200):
    return MagicMock(
        json=lambda: payload,
        raise_for_status=lambda: None,
        ok=True,
        status_code=status_code,
    )


def _gh():
    gh = MagicMock()
    gh.RequestException = requests.RequestException
    return gh


class NextTrainTests(SimpleTestCase):
    def test_next_departure(self):
        at = lambda *a: datetime(*a, tzinfo=UTC)  # noqa: E731
        self.assertEqual(
            ops.next_train(at(2026, 11, 30, 0, 26)), at(2026, 11, 30, 6, 5)
        )
        self.assertEqual(
            ops.next_train(at(2026, 11, 30, 6, 5)), at(2026, 11, 30, 13, 5)
        )
        self.assertEqual(ops.next_train(at(2026, 11, 30, 22, 0)), at(2026, 12, 1, 6, 5))

    def test_matches_the_workflow_cron(self):
        wf = Path(settings.BASE_DIR).parent / ".github/workflows/deploy-train.yml"
        cron = re.search(r"cron: '(\d+) ([\d,]+) \* \* \*'", wf.read_text()).groups()
        self.assertEqual(int(cron[0]), ops.TRAIN_MINUTE)
        self.assertEqual(tuple(int(h) for h in cron[1].split(",")), ops.TRAIN_HOURS_UTC)


@override_settings(DEBUG=True, GITHUB_TRANSLATION_TOKEN="t", GITHUB_DEPLOY_TOKEN="d")
class PendingDeployTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    @override_settings(RELEASE_COMMIT="")
    def test_no_release_commit_is_quiet(self):
        res = self.client.get("/api/admin/status/deploys/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["github"], "off")

    @override_settings(RELEASE_COMMIT="aaa")
    def test_lists_commits_after_live_newest_first(self):
        compare = {
            "ahead_by": 2,
            "commits": [
                {
                    "sha": "b1",
                    "html_url": "u1",
                    "commit": {"message": "First (#1)\n\nbody"},
                },
                {"sha": "b2", "html_url": "u2", "commit": {"message": "Second (#2)"}},
            ],
        }
        gh = _gh()
        gh.get.return_value = _ok(compare)
        with patch("library.admin_views.ops.requests", gh):
            res = self.client.get("/api/admin/status/deploys/")
        self.assertEqual(res.data["ahead_by"], 2)
        self.assertEqual(res.data["main_commit"], "b2")
        self.assertEqual(
            [c["title"] for c in res.data["commits"]], ["Second (#2)", "First (#1)"]
        )
        self.assertTrue(gh.get.call_args.args[0].endswith("/compare/aaa...main"))
        self.assertTrue(res.data["can_deploy"])

    def test_deploy_now_dispatches_the_train(self):
        gh = _gh()
        gh.post.return_value = _ok({}, 204)
        with patch("library.admin_views.ops.requests", gh):
            res = self.client.post(
                "/api/admin/status/deploy-now/", {"force": True}, format="json"
            )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(
            gh.post.call_args.args[0].endswith("/workflows/deploy-train.yml/dispatches")
        )
        self.assertEqual(
            gh.post.call_args.kwargs["json"], {"ref": "main", "inputs": {"force": True}}
        )
        self.assertTrue(
            AdminAction.objects.filter(action=AdminAction.Action.DEPLOY_NOW).exists()
        )

    @override_settings(DEBUG=False)
    def test_deploy_now_is_super_admin_only(self):
        res = self.client.post("/api/admin/status/deploy-now/", {}, format="json")
        self.assertIn(res.status_code, (401, 403))


@override_settings(DEBUG=True, GITHUB_TRANSLATION_TOKEN="t")
class OpenPRsTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_prs_carry_their_check_and_job_count(self):
        pulls = [
            {
                "number": 5,
                "title": "Russian: 2 sermons",
                "html_url": "u",
                "head": {"sha": "s"},
                "auto_merge": {"merge_method": "squash"},
                "body": "[translation] sermon:a -> ru\n[translation] sermon:b -> ru\nCloses #1",
            }
        ]
        checks = {"check_runs": [{"status": "completed", "conclusion": "failure"}]}
        gh = _gh()

        def get(url, **kw):
            return _ok(checks if "check-runs" in url else pulls)

        gh.get.side_effect = get
        with (
            patch("library.admin_views.ops.requests", gh),
            patch("library.admin_views.jobs.requests", gh),
        ):
            res = APIClient().get("/api/admin/status/prs/")
        pr = res.data["prs"][0]
        self.assertEqual(
            (pr["check"], pr["auto_merge"], pr["jobs"]), ("failing", True, 2)
        )


@override_settings(DEBUG=True)
class ChoresTests(TestCase):
    def test_auto_chores_follow_their_setting(self):
        with override_settings(API_GUARD_MODE="report"):
            row = next(r for r in chores.report() if r["id"] == "api-guard-enforce")
            self.assertEqual((row["done"], row["how"]), (False, "auto"))
        with override_settings(API_GUARD_MODE="enforce"):
            row = next(r for r in chores.report() if r["id"] == "api-guard-enforce")
            self.assertTrue(row["done"])

    def test_manual_tick_round_trip(self):
        c = APIClient()
        res = c.post(
            "/api/admin/status/chores/",
            {"id": "cloudflare-ru-rule", "done": True},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        row = next(
            r
            for r in c.get("/api/admin/status/chores/").data["chores"]
            if r["id"] == "cloudflare-ru-rule"
        )
        self.assertTrue(row["done"])
        c.post(
            "/api/admin/status/chores/",
            {"id": "cloudflare-ru-rule", "done": False},
            format="json",
        )
        row = next(
            r
            for r in c.get("/api/admin/status/chores/").data["chores"]
            if r["id"] == "cloudflare-ru-rule"
        )
        self.assertFalse(row["done"])

    def test_auto_chore_cannot_be_ticked_and_unknown_is_404(self):
        c = APIClient()
        self.assertEqual(
            c.post(
                "/api/admin/status/chores/",
                {"id": "api-guard-enforce", "done": True},
                format="json",
            ).status_code,
            409,
        )
        self.assertEqual(
            c.post(
                "/api/admin/status/chores/", {"id": "nope", "done": True}, format="json"
            ).status_code,
            404,
        )
