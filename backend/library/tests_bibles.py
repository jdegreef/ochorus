"""The Bible page: each language's Bible, the re-quote backlog estimate, and
filing a re-quote job."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from . import bible_backlog
from .admin_views import bibles


class ClassifyTests(SimpleTestCase):
    def test_no_quotations_is_not_backlog(self):
        self.assertIsNone(bible_backlog._classify({"references": []}))
        self.assertIsNone(
            bible_backlog._classify(
                {"references": [{"status": "allusion", "source_file": "X"}]}
            )
        )

    def test_notes_naming_owb_are_done(self):
        d = {
            "references": [
                {
                    "status": "mined",
                    "source_file": "Open Word Bible (OWB), Balanced edition, Vi",
                }
            ]
        }
        self.assertIsNone(bible_backlog._classify(d))
        d = {"note": ["Re-quoted to OWB."], "references": [{"status": "mined"}]}
        self.assertIsNone(bible_backlog._classify(d))

    def test_an_old_bible_is_named(self):
        d = {
            "references": [
                {"status": "mined", "source_file": "Kinh Thánh 1925 (Cadman)"},
                {"status": "self_rendered", "source_file": "sibling.vi.json"},
            ]
        }
        self.assertEqual(bible_backlog._classify(d), (2, "Kinh Thánh 1925 (Cadman)"))

    def test_the_shipped_notes_give_a_backlog_for_an_owb_language(self):
        rows = bible_backlog.backlog("sw")
        self.assertTrue(rows)
        self.assertEqual({r["type"] for r in rows} - set(bible_backlog.KINDS), set())


@patch("accounts.permissions.RequireCapability.has_permission", return_value=True)
class BiblesApiTests(TestCase):
    def setUp(self):
        self.c = APIClient()

    @override_settings(GITHUB_TRANSLATION_TOKEN="")
    def test_lists_languages_and_one_backlog_in_full(self, _perm):
        data = self.c.get("/api/admin/bibles/", {"language": "sw"}).json()
        sw = next(lang for lang in data["languages"] if lang["code"] == "sw")
        self.assertTrue(sw["owb"])
        self.assertEqual(sw["backlog"], len(sw["items"]))
        self.assertTrue(all("title" in r for r in sw["items"]))
        es = next(lang for lang in data["languages"] if lang["code"] == "es")
        self.assertNotIn("items", es)

    @override_settings(GITHUB_TRANSLATION_TOKEN="")
    def test_requote_refuses_what_the_backlog_does_not_list(self, _perm):
        res = self.c.post(
            "/api/admin/bibles/requote/",
            {"type": "book", "slug": "no-such-book", "language": "sw"},
            format="json",
        )
        self.assertEqual(res.status_code, 404)
        res = self.c.post(
            "/api/admin/bibles/requote/",
            {"type": "book", "slug": "x", "language": "es"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    @override_settings(GITHUB_TRANSLATION_TOKEN="t", GITHUB_TRANSLATION_REPO="o/r")
    def test_requote_files_one_labelled_issue(self, _perm):
        row = bible_backlog.backlog("sw")[0]
        posted = MagicMock()
        posted.json.return_value = {"html_url": "https://github.com/o/r/issues/9"}
        with (
            patch.object(bibles, "_open_requotes", return_value={}),
            patch.object(bibles.requests, "post", return_value=posted) as post,
        ):
            res = self.c.post(
                "/api/admin/bibles/requote/",
                {"type": row["type"], "slug": row["slug"], "language": "sw"},
                format="json",
            )
        self.assertEqual(res.status_code, 201)
        sent = post.call_args.kwargs["json"]
        self.assertEqual(sent["labels"], [bibles.REQUOTE_LABEL])
        self.assertEqual(
            sent["title"], bibles.requote_title(row["type"], row["slug"], "sw")
        )
        self.assertTrue(bibles._TITLE_RE.match(sent["title"]))

    @override_settings(GITHUB_TRANSLATION_TOKEN="t", GITHUB_TRANSLATION_REPO="o/r")
    def test_an_open_job_is_not_filed_twice(self, _perm):
        row = bible_backlog.backlog("sw")[0]
        key = (row["type"], row["slug"], "sw")
        with (
            patch.object(bibles, "_open_requotes", return_value={key: "https://x/1"}),
            patch.object(bibles.requests, "post") as post,
        ):
            res = self.c.post(
                "/api/admin/bibles/requote/",
                {"type": row["type"], "slug": row["slug"], "language": "sw"},
                format="json",
            )
        self.assertEqual((res.status_code, res.data["created"]), (200, False))
        post.assert_not_called()
