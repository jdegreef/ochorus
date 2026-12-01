"""Batch filing (priority, batch id, per-PR size, note) and the Jobs board's
release / withdraw actions — GitHub mocked."""

from unittest.mock import MagicMock, patch

import requests
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from library.admin_views.jobs import _issue_to_job, batch_options, body_spec
from library.models import Author, Book


def _ok(payload=None, status_code=200):
    return MagicMock(
        json=lambda: payload, raise_for_status=lambda: None, status_code=status_code
    )


def _gh():
    """A stand-in for the jobs module's ``requests`` that keeps the real exception."""
    gh = MagicMock()
    gh.RequestException = requests.RequestException
    return gh


@override_settings(DEBUG=True, GITHUB_TRANSLATION_TOKEN="t")
class BatchFilingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        Book.objects.create(
            author=author, slug="humility", language="en", title="Humility"
        )

    def setUp(self):
        self.client = APIClient()

    def _post(self, **extra):
        created = {
            "title": "[translation] book:humility -> lg",
            "labels": [{"name": "translation-job"}],
            "html_url": "https://github.com/o/r/issues/9",
            "number": 9,
            "created_at": "2026-11-30T00:00:00Z",
            "body": "",
        }
        gh = _gh()
        gh.get.return_value = _ok([])
        gh.post.return_value = _ok(created)
        with patch("library.admin_views.jobs.requests", gh):
            res = self.client.post(
                "/api/admin/translation-jobs/",
                {"type": "book", "slug": "humility", "language": "lg", **extra},
                format="json",
            )
        return res, gh

    def test_plain_job_is_unchanged(self):
        res, gh = self._post()
        self.assertEqual(res.status_code, 201)
        payload = gh.post.call_args.kwargs["json"]
        self.assertEqual(payload["labels"], ["translation-job"])
        self.assertEqual(
            body_spec(payload["body"]),
            {"type": "book", "slug": "humility", "language": "lg"},
        )
        self.assertNotIn("Urgent", payload["body"])

    def test_urgent_batch_with_note(self):
        res, gh = self._post(
            priority="urgent",
            batch="lg-l1-2026-11-30",
            per_pr=6,
            note="Quote  OWB.\nKeep it.",
        )
        self.assertEqual(res.status_code, 201)
        payload = gh.post.call_args.kwargs["json"]
        self.assertEqual(payload["labels"], ["translation-job", "priority:urgent"])
        spec = body_spec(payload["body"])
        self.assertEqual(spec["batch"], "lg-l1-2026-11-30")
        self.assertEqual(spec["per_pr"], 6)
        self.assertIn("**Urgent:**", payload["body"])
        self.assertIn("6 per PR", payload["body"])
        # Whitespace folded: a note is one line of plain text in the body.
        self.assertIn("**Note from the admin:** Quote OWB. Keep it.", payload["body"])

    def test_bad_options_file_nothing(self):
        for extra in (
            {"priority": "asap"},
            {"batch": "Not OK!"},
            {"batch": "b", "per_pr": 0},
            {"per_pr": "six"},
            {"note": "x" * 501},
        ):
            res, gh = self._post(**extra)
            self.assertEqual(res.status_code, 400, extra)
            gh.post.assert_not_called()

    def test_issue_to_job_reads_priority_and_batch(self):
        job = _issue_to_job(
            {
                "title": "[translation] book:humility -> lg",
                "labels": [{"name": "translation-job"}, {"name": "priority:urgent"}],
                "body": 'x\n```json\n{"type": "book", "slug": "humility", "language": "lg",'
                ' "batch": "b1", "per_pr": 4}\n```\n',
            }
        )
        self.assertEqual(
            (job["priority"], job["batch"], job["per_pr"]), ("urgent", "b1", 4)
        )
        # An older issue: no JSON extras, no label.
        old = _issue_to_job(
            {"title": "[translation] book:humility -> lg", "labels": []}
        )
        self.assertEqual(
            (old["priority"], old["batch"], old["per_pr"]), ("normal", "", None)
        )

    def test_batch_options_defaults(self):
        self.assertEqual(
            batch_options({}),
            ({"priority": "normal", "batch": "", "per_pr": None, "note": ""}, None),
        )


@override_settings(DEBUG=True, GITHUB_TRANSLATION_TOKEN="t")
class JobActionTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def _act(self, issue, action, *, get_status=200):
        gh = _gh()
        gh.get.return_value = _ok(issue, status_code=get_status)
        gh.post.return_value = _ok({})
        gh.patch.return_value = _ok({})
        gh.delete.return_value = _ok({})
        with patch("library.admin_views.jobs.requests", gh):
            res = self.client.post(
                "/api/admin/jobs/action/",
                {"number": 7, "action": action},
                format="json",
            )
        return res, gh

    @staticmethod
    def _issue(*labels, state="open"):
        return {"number": 7, "state": state, "labels": [{"name": n} for n in labels]}

    def test_release_drops_the_claim(self):
        res, gh = self._act(self._issue("translation-job", "in-progress"), "release")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(
            gh.delete.call_args.args[0].endswith("/issues/7/labels/in-progress")
        )
        self.assertIn("Claim released", gh.post.call_args.kwargs["json"]["body"])
        gh.patch.assert_not_called()

    def test_release_needs_a_claim(self):
        res, gh = self._act(self._issue("translation-job"), "release")
        self.assertEqual(res.status_code, 409)
        gh.delete.assert_not_called()

    def test_withdraw_closes_as_not_planned(self):
        res, gh = self._act(self._issue("content-edit"), "withdraw")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            gh.patch.call_args.kwargs["json"],
            {"state": "closed", "state_reason": "not_planned"},
        )

    def test_refuses_what_is_not_an_open_job(self):
        for issue, code in (
            (self._issue("bug"), 400),
            ({**self._issue("translation-job"), "pull_request": {}}, 400),
            (self._issue("translation-job", state="closed"), 409),
        ):
            res, gh = self._act(issue, "withdraw")
            self.assertEqual(res.status_code, code, issue)
            gh.patch.assert_not_called()

    def test_bad_action(self):
        res, _ = self._act(self._issue("translation-job"), "delete")
        self.assertEqual(res.status_code, 400)
