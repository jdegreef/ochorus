"""The Users page's segments: team accounts left out, and the directory's
filters matching the tiles they open (library/admin_views/user_segments.py)."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import AdminGrant, UserProfile
from reading.models import ReadingDay, ReadingProgress

User = get_user_model()


@override_settings(DEBUG=True, ADMIN_EMAILS={"boss@example.com"})
class UserSegmentTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        now = timezone.now()
        self.n = 0

        def make(
            email, *, providers="email", tz="", seen=None, days=0, source="", joined=1
        ):
            self.n += 1
            u = User.objects.create(username=f"u{self.n}", email=email)
            p = UserProfile.objects.create(
                user=u,
                supabase_uid=uuid.uuid4(),
                email=email,
                display_name=email.split("@")[0],
                providers=providers,
                timezone=tz,
                last_seen_at=seen,
                signup_variant=source,
            )
            UserProfile.objects.filter(pk=p.pk).update(
                created_at=now - timedelta(days=joined)
            )
            if days:
                ReadingProgress.objects.create(
                    profile=p, kind="book", book_slug="b", chapter_order=1
                )
                for d in range(days):
                    ReadingDay.objects.create(
                        profile=p, day=date(2026, 1, 1) + timedelta(days=d)
                    )
            return p

        # Team: a super admin (case differs from the allowlist) and a grantee.
        make("Boss@Example.com", days=3, seen=now)
        AdminGrant.objects.create(
            email="helper@example.com", capability="users", verb="view"
        )
        make("helper@example.com")
        # Readers.
        self.dormant = make(
            "dora@example.com", providers="google", tz="Africa/Kampala", joined=40
        )
        self.once = make(
            "olly@example.com",
            providers="email,google",
            days=1,
            seen=now,
            source="keep",
        )
        self.back = make(
            "ben@example.com", tz="Europe/London", days=2, seen=now - timedelta(days=20)
        )

    def users(self, **params):
        return self.client.get("/api/admin/users/", params).json()

    def directory(self, **params):
        d = self.client.get("/api/admin/users/directory/", params).json()
        return {r["email"] for r in d["results"]}, d

    def test_team_left_out_of_counts_by_default(self):
        d = self.users()
        self.assertEqual(d["total"], 3)
        self.assertEqual(d["team_accounts"], 2)
        self.assertEqual(d["dormant"], 1)
        self.assertEqual(d["active_7d"], 1)
        self.assertEqual(d["active_30d"], 2)

    def test_team_counted_on_request(self):
        d = self.users(team="1")
        self.assertEqual(d["total"], 5)
        self.assertTrue(d["include_team"])
        emails, _ = self.directory(team="1")
        self.assertEqual(len(emails), 5)

    def test_status_filters_match_tiles(self):
        d = self.users()
        for status, tile in (
            ("dormant", "dormant"),
            ("activated", "with_activity"),
            ("active_7d", "active_7d"),
        ):
            emails, body = self.directory(status=status)
            self.assertEqual(len(emails), d[tile], status)
            self.assertEqual(body["filters"], {"status": status})
        self.assertEqual(self.directory(status="returning")[0], {"ben@example.com"})
        self.assertEqual(
            self.directory(status="new_30d")[0], {"olly@example.com", "ben@example.com"}
        )

    def test_row_status_and_source(self):
        _, body = self.directory()
        rows = {r["email"]: r for r in body["results"]}
        self.assertEqual(rows["dora@example.com"]["status"], "dormant")
        self.assertEqual(rows["olly@example.com"]["status"], "activated")
        self.assertEqual(rows["ben@example.com"]["status"], "returning")
        self.assertEqual(rows["olly@example.com"]["signup_source"], "keep")
        self.assertTrue(rows["olly@example.com"]["signup_source_label"])

    def test_method_country_source_language_filters(self):
        self.assertEqual(
            self.directory(method="google")[0], {"dora@example.com", "olly@example.com"}
        )
        self.assertEqual(
            self.directory(method="email")[0], {"olly@example.com", "ben@example.com"}
        )
        self.assertEqual(self.directory(country="UG")[0], {"dora@example.com"})
        self.assertEqual(self.directory(country="unknown")[0], {"olly@example.com"})
        self.assertEqual(self.directory(source="keep")[0], {"olly@example.com"})
        self.assertEqual(len(self.directory(source="unknown")[0]), 2)
        self.assertEqual(len(self.directory(lang="en")[0]), 3)
        self.assertEqual(self.directory(lang="sw")[0], set())

    def test_unknown_status_is_ignored(self):
        emails, body = self.directory(status="nonsense")
        self.assertEqual(len(emails), 3)
        self.assertEqual(body["filters"], {})
