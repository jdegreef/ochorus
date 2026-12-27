"""The sign-in merge under a hostile or heavy device: characters the database
can't store, a clock years ahead, and hundreds of chapters at once."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from accounts.models import UserProfile
from common.parsers import strip_unstorable

from .models import Bookmark, ChapterMarks, CustomShelf, ReadingProgress, Removal

YEARS = 10 * 365 * 86_400_000


def _now_ms() -> int:
    return int(datetime.now(UTC).timestamp() * 1000)


class StripUnstorableTests(SimpleTestCase):
    def test_drops_nuls_and_half_emoji_and_keeps_whole_ones(self):
        dirty = json.loads(r'{"a\u0000": ["x\ud83d", "\ud83d\ude00 ok", 3, null]}')
        self.assertEqual(strip_unstorable(dirty), {"a": ["x", "😀 ok", 3, None]})


class MergeCase(TestCase):
    def setUp(self):
        user = get_user_model().objects.create(username="reader")
        self.profile = UserProfile.objects.create(
            user=user, supabase_uid="00000000-0000-4000-8000-000000000001"
        )
        self.client = APIClient()
        self.client.force_authenticate(user)

    def merge(self, **body):
        # json.dumps escapes to ASCII, as a browser's JSON.stringify does a
        # lone surrogate.
        res = self.client.post(
            "/api/reading/merge/", data=json.dumps(body), content_type="application/json"
        )
        self.assertEqual(res.status_code, 200)
        return res.json()


class UnstorableCharacterTests(MergeCase):
    def test_one_broken_string_does_not_cost_the_rest(self):
        for bad in ("half \ud83d", "nul \x00"):
            with self.subTest(bad=ascii(bad)):
                Bookmark.objects.all().delete()
                ReadingProgress.objects.all().delete()
                ChapterMarks.objects.all().delete()
                self.merge(
                    bookmarks=[
                        {"book_slug": "x", "chapter_order": 1, "paragraph_index": 1, "snippet": bad}
                    ],
                    marks=[
                        {
                            "book_slug": "x",
                            "chapter_order": 1,
                            "marks": [{"id": "a", "p": 1, "s": 0, "e": 5, "note": bad}],
                        }
                    ],
                    progress=[{"book_slug": "good", "chapter_order": 3, "updated_at": _now_ms()}],
                )
                self.assertEqual(Bookmark.objects.get().snippet, bad[:-1])
                self.assertEqual(ChapterMarks.objects.get().marks[0]["note"], bad[:-1].strip())
                self.assertEqual(ReadingProgress.objects.get().chapter_order, 3)


class WrongClockTests(MergeCase):
    def test_a_position_from_the_future_does_not_block_the_next_device(self):
        self.merge(progress=[{"book_slug": "b", "chapter_order": 2, "updated_at": _now_ms() + YEARS}])
        self.merge(progress=[{"book_slug": "b", "chapter_order": 9, "updated_at": _now_ms() + 1000}])
        self.assertEqual(ReadingProgress.objects.get().chapter_order, 9)

    def test_nor_does_a_live_save(self):
        url = "/api/reading/progress/b/"
        self.client.put(url, {"chapter_order": 2, "updated_at": _now_ms() + YEARS}, format="json")
        self.client.put(url, {"chapter_order": 9, "updated_at": _now_ms() + 1000}, format="json")
        self.assertEqual(ReadingProgress.objects.get().chapter_order, 9)

    def test_a_removal_from_the_future_does_not_keep_a_book_off_for_good(self):
        self.client.delete(f"/api/reading/progress/b/?at={_now_ms() + YEARS}")
        self.merge(progress=[{"book_slug": "b", "chapter_order": 1, "updated_at": _now_ms() + 1000}])
        self.assertEqual(ReadingProgress.objects.count(), 1)

    def test_a_shelf_from_the_future_can_still_be_renamed(self):
        def put(name, at):
            book = {"slug": "b", "at": at, "removed": name == "Second"}
            body = {"name": name, "created_at": at, "updated_at": at, "books": [book]}
            self.client.put("/api/reading/shelves/s1/", body, format="json")

        put("First", _now_ms() + YEARS)
        put("Second", _now_ms() + 1000)
        shelf = CustomShelf.objects.get()
        self.assertEqual(shelf.name, "Second")
        self.assertTrue(shelf.books[0]["removed"])

    def test_the_migration_repairs_what_is_stored(self):
        future = datetime.now(UTC) + timedelta(days=3650)
        ReadingProgress.objects.create(
            profile=self.profile, book_slug="b", client_updated_at=future
        )
        Removal.objects.create(
            profile=self.profile, domain="progress", kind="book", slug="c", removed_at=future
        )
        CustomShelf.objects.create(
            profile=self.profile,
            shelf_id="s",
            client_created_at=future,
            client_updated_at=future,
            books=[{"slug": "b", "at": int(future.timestamp() * 1000), "removed": False}],
        )
        import_module("reading.migrations.0039_repair_future_clocks").repair(apps, None)
        limit = datetime.now(UTC) + timedelta(minutes=1)
        shelf = CustomShelf.objects.get()
        for at in (
            ReadingProgress.objects.get().client_updated_at,
            Removal.objects.get().removed_at,
            shelf.client_created_at,
            shelf.client_updated_at,
            datetime.fromtimestamp(shelf.books[0]["at"] / 1000, UTC),
        ):
            self.assertLess(at, limit)


class HeavyMergeTests(MergeCase):
    def payload(self, chapters):
        now = _now_ms()
        return {
            "marks": [
                {
                    "book_slug": f"b{i // 20}",
                    "chapter_order": i % 20 + 1,
                    "marks": [{"id": f"m{i}", "p": 1, "s": 0, "e": 5}],
                }
                for i in range(chapters)
            ],
            "progress": [
                {"book_slug": f"p{i}", "chapter_order": 2, "updated_at": now}
                for i in range(chapters)
            ],
        }

    def queries(self, body):
        with CaptureQueriesContext(connection) as ctx:
            self.merge(**body)
        return len(ctx)

    def test_queries_do_not_grow_with_the_shelf(self):
        few, many = self.payload(5), self.payload(120)
        self.queries(few)
        self.queries(many)
        self.assertEqual(ChapterMarks.objects.count(), 120)
        self.assertEqual(self.queries(few), self.queries(many))

    def test_an_unchanged_shelf_is_not_written(self):
        body = self.payload(10)
        self.merge(**body)
        stamps = lambda: (  # noqa: E731
            list(ChapterMarks.objects.order_by("pk").values_list("updated_at", flat=True)),
            list(ReadingProgress.objects.order_by("pk").values_list("updated_at", flat=True)),
        )
        before = stamps()
        self.merge(**body)
        self.assertEqual(stamps(), before)

    def test_a_deleted_highlight_still_syncs(self):
        self.merge(**self.payload(1))
        self.merge(
            marks=[{"book_slug": "b0", "chapter_order": 1, "deleted": {"m0": _now_ms()}}]
        )
        row = ChapterMarks.objects.get()
        self.assertEqual((row.marks, list(row.deleted)), ([], ["m0"]))
