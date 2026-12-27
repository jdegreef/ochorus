#!/usr/bin/env python3
"""The dependency audit's Python gate: pip-audit, minus the advisories below.

    python3 audit_python.py requirements.txt

An advisory belongs in ALLOWED only when no release fixes it AND this site can't
be reached by it. The gate also fails when an allowed advisory gains a fixed
release or is no longer reported, so an exemption can't outlive its reason.
frontend/scripts/audit-runtime.mjs is the npm twin.
"""

import json
import subprocess
import sys

#: Advisory id (any alias) -> why it doesn't apply here.
ALLOWED = {
    "CVE-2026-137940": (
        "pillow: ImageMath integer divide/modulo by -1 on a crafted mode-I image. "
        "The API never calls ImageMath; only scripts/build_derived_grounds.py does, "
        "by hand, on our own cover art. No fixed release as of 2026-12-27."
    ),
}


def judge(report: dict, allowed: dict[str, str]) -> list[str]:
    """The problems in a ``pip-audit --format json`` report; empty means pass."""
    problems, seen = [], set()
    for package in report["dependencies"]:
        if "skip_reason" in package:
            problems.append(f"{package['name']} was not audited: {package['skip_reason']}")
        for vuln in package.get("vulns", []):
            ids = {vuln["id"], *vuln.get("aliases", [])}
            label = f"{package['name']} {package['version']} {vuln['id']}"
            fixed = ", ".join(vuln.get("fix_versions", []))
            excused = ids & allowed.keys()
            seen |= excused
            if not excused:
                problems.append(f"{label}: fixed in {fixed or 'no release yet'}")
            elif fixed:
                problems.append(f"{label} is allowed but now fixed in {fixed}: upgrade")
    problems += [
        f"{gone} is allowed but no longer reported: remove it from ALLOWED"
        for gone in sorted(allowed.keys() - seen)
    ]
    return problems


def main(requirements: str) -> int:
    run = subprocess.run(
        # --no-deps: the export is already the full resolved set.
        ["uvx", "pip-audit", "--requirement", requirements, "--disable-pip", "--no-deps"]
        + ["--progress-spinner", "off", "--format", "json"],
        stdout=subprocess.PIPE,
        text=True,
    )
    # 1 means "found something", which judge() decides on; no JSON is a failure.
    try:
        report = json.loads(run.stdout)
    except ValueError:
        print(f"::error::pip-audit gave no report (exit {run.returncode})")
        return 1
    problems = judge(report, ALLOWED)
    for problem in problems:
        print(f"::error::{problem}")
    if not problems:
        print(f"{len(report['dependencies'])} packages audited; {len(ALLOWED)} advisory allowed.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
