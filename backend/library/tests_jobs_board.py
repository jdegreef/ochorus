"""The admin Jobs board: every open job with its live status (mocked GitHub)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Author, Book


def _issue(title, number, labels=("translation-job",), updated=None):
    stamp = (updated or timezone.now()).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "title": title,
        "labels": [{"name": n} for n in labels],
        "html_url": f"https://github.com/o/r/issues/{number}",
        "number": number,
        "created_at": f"2026-11-0{number}T00:00:00Z",
        "updated_at": stamp,
    }


class JobsBoardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        author = Author.objects.create(slug="andrew-murray", name="Andrew Murray")
        Book.objects.create(author=author, slug="humility", language="en", title="Humility")
        Book.objects.create(author=author, slug="abide", language="en", title="Abide in Christ")
        Book.objects.create(author=author, slug="prayer", language="en", title="With Christ")
        # Shipped, but its issue was left open.
        Book.objects.create(
            author=author,
            slug="prayer",
            language="sw",
            title="Pamoja na Kristo",
            source_type=Book.SourceType.AI_TRANSLATION,
        )

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    @override_settings(DEBUG=True)
    def test_unconfigured(self):
        res = self.client.get("/api/admin/jobs/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["configured"], False)

    @override_settings(DEBUG=True, GITHUB_TRANSLATION_TOKEN="t")
    def test_statuses_titles_and_prs(self):
        old = timezone.now() - timedelta(hours=9)
        issues = [
            _issue("[translation] book:humility -> sw", 1),
            _issue("[translation] book:abide -> sw", 2, ("translation-job", "in-progress"), old),
            _issue("[translation] book:prayer -> sw", 3),
        ]
        prs = [
            {
                "html_url": "https://github.com/o/r/pull/9",
                "title": "Translate Humility (sw)",
                "body": "[translation] book:humility -> sw",
                "head": {"ref": "x"},
            }
        ]

        def fake_get_all(path, params):
            return prs if path == "/pulls" else issues

        with (
            patch("library.admin_views.jobs.get_all", side_effect=fake_get_all),
            patch("library.admin_views.content_jobs._list_open_jobs", return_value=[]),
        ):
            res = self.client.get("/api/admin/jobs/")
        self.assertEqual(res.status_code, 200, res.data)
        rows = {j["slug"]: j for j in res.data["jobs"]}
        self.assertEqual(rows["humility"]["status"], "queued")
        self.assertEqual(rows["humility"]["pr_url"], "https://github.com/o/r/pull/9")
        self.assertEqual(rows["humility"]["title"], "Humility")
        self.assertEqual(rows["abide"]["status"], "stalled")
        self.assertEqual(rows["prayer"]["status"], "review")
        self.assertEqual(res.data["counts"], {"queued": 1, "stalled": 1, "review": 1})
        self.assertEqual(res.data["github"], "ok")
