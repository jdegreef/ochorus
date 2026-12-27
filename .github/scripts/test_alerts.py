"""Every scheduled workflow must raise an issue when it fails (alerts.yml)."""

import unittest
from pathlib import Path

import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / "workflows"
#: Opens its own, more detailed issue.
SELF_REPORTING = {"Uptime"}


def load(path):
    doc = yaml.safe_load(path.read_text())
    # YAML 1.1 reads the bare key `on` as True.
    return doc["name"], doc.get("on", doc.get(True)) or {}


class AlertsCoverScheduledWorkflows(unittest.TestCase):
    def test_every_scheduled_workflow_is_watched(self):
        scheduled = set()
        for path in WORKFLOWS.glob("*.yml"):
            name, triggers = load(path)
            if "schedule" in triggers:
                scheduled.add(name)
        _, alerts = load(WORKFLOWS / "alerts.yml")
        self.assertEqual(
            set(alerts["workflow_run"]["workflows"]), scheduled - SELF_REPORTING
        )


if __name__ == "__main__":
    unittest.main()
