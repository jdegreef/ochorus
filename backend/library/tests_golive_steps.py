"""The go-live steps outside the app: ticks round-trip, and the edge-rule copy
stays matched to the doc it quotes."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from . import golive_steps
from .models import AdminAction, Language

URL = "/api/admin/languages/{}/golive-steps/"


class GoLiveStepsApiTests(TestCase):
    def setUp(self):
        Language.objects.get_or_create(
            code="zz", defaults={"name": "Testish", "native_name": "Testish"}
        )
        self.c = APIClient()
        perm = patch(
            "accounts.permissions.RequireCapability.has_permission", return_value=True
        )
        perm.start()
        self.addCleanup(perm.stop)

    def _row(self, step):
        res = self.c.get(URL.format("zz"))
        self.assertEqual(res.status_code, 200)
        return next(r for r in res.data["steps"] if r["id"] == step)

    def test_lists_every_step_unticked_with_the_code_filled_in(self):
        rows = self.c.get(URL.format("zz")).data["steps"]
        self.assertEqual([r["id"] for r in rows], [s.id for s in golive_steps.STEPS])
        self.assertFalse(any(r["done"] for r in rows))
        edge = next(r for r in rows if r["id"] == "edge-rule")
        self.assertIn('"/zz/articles"', edge["copy"])
        self.assertNotIn("{code}", edge["copy"] + edge["why"])

    def test_tick_and_untick_round_trip_through_the_audit_log(self):
        res = self.c.post(
            URL.format("zz"), {"step": "search-console", "done": True}, format="json"
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(self._row("search-console")["done"])
        row = AdminAction.objects.latest("id")
        self.assertEqual(row.target, "language:zz")
        self.assertEqual(row.detail, {"golive_step": "search-console", "done": True})
        self.c.post(
            URL.format("zz"), {"step": "search-console", "done": False}, format="json"
        )
        self.assertFalse(self._row("search-console")["done"])

    def test_a_tick_belongs_to_its_language_only(self):
        Language.objects.get_or_create(
            code="zy", defaults={"name": "Y", "native_name": "Y"}
        )
        self.c.post(URL.format("zy"), {"step": "announce", "done": True}, format="json")
        self.assertFalse(self._row("announce")["done"])

    def test_bad_input(self):
        self.assertEqual(
            self.c.post(
                URL.format("zz"), {"step": "nope", "done": True}, format="json"
            ).status_code,
            400,
        )
        self.assertEqual(
            self.c.post(
                URL.format("zz"), {"step": "announce", "done": "yes"}, format="json"
            ).status_code,
            400,
        )
        self.assertEqual(self.c.get(URL.format("no-such")).status_code, 404)


class EdgeRuleCopyTests(SimpleTestCase):
    def test_paths_match_the_documented_rule(self):
        doc = Path(settings.BASE_DIR).parent / "docs" / "seo-edge-rules.md"
        if not doc.exists():
            self.skipTest("docs/ is not in this checkout (the API image)")
        text = doc.read_text()
        m = re.search(r"path in \{([^}]*)\}", text)
        self.assertIsNotNone(m, "rule 1's `in {…}` set moved; update this test")
        root = sorted(p.strip("/") for p in re.findall(r'"(/[a-z-]+)"', m.group(1)))
        self.assertEqual(root, sorted(golive_steps.EDGE_RULE_PATHS))
