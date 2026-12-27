import unittest

from audit_python import judge


def report(*vulns):
    return {"dependencies": [{"name": "pkg", "version": "1", "vulns": list(vulns)}]}


def vuln(fix=(), id="GHSA-x", aliases=("CVE-1",)):
    return {"id": id, "aliases": list(aliases), "fix_versions": list(fix)}


class JudgeTests(unittest.TestCase):
    def test_clean_passes_and_an_advisory_fails(self):
        self.assertEqual(judge(report(), {}), [])
        self.assertIn("fixed in 2", judge(report(vuln(["2"])), {})[0])

    def test_allowed_by_alias_until_a_fix_exists(self):
        self.assertEqual(judge(report(vuln()), {"CVE-1": "why"}), [])
        self.assertIn("upgrade", judge(report(vuln(["2"])), {"CVE-1": "why"})[0])

    def test_a_stale_allowance_and_an_unaudited_package_fail(self):
        self.assertIn("no longer reported", judge(report(), {"CVE-1": "why"})[0])
        skipped = {"dependencies": [{"name": "pkg", "skip_reason": "not on PyPI"}]}
        self.assertIn("not audited", judge(skipped, {})[0])


if __name__ == "__main__":
    unittest.main()
