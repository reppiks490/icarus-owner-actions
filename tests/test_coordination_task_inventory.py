import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from coordination_fabric import tasks


def page(nodes, after=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": after is not None, "endCursor": after}}


def item(repo, number, kind):
    return {"number": number, "title": "<script>alert(1)</script>", "updatedAt": "2026-12-08T05:12:00Z",
            "url": f"https://github.com/{repo}/{kind}/{number}"}


class TaskInventoryTests(unittest.TestCase):
    def test_paginated_cross_repository_closing_reference_and_exact_head(self):
        left, right = "owner/main", "owner/lab"
        issue = item(left, 35, "issues")
        pr = dict(item(right, 3, "pull"), isDraft=True, headRefOid="b"*40, reviewDecision=None,
                  commits={"nodes": [{"commit": {"oid": "a"*40, "statusCheckRollup": {"state": "SUCCESS"}}}]},
                  closingIssuesReferences=page([], "next-link"))

        def read(repo, field, cursor, number=None):
            if field == tasks.ISSUES:
                if repo == left and not cursor:
                    return {"issues": page([item(left, 9, "issues")], "next-issue")}
                return {"issues": page([issue] if repo == left else [])}
            if field == tasks.PULLS:
                return {"pullRequests": page([pr] if repo == right else [])}
            self.assertEqual((field, cursor, number), (tasks.MORE_LINKS, "next-link", 3))
            return {"pullRequest": {"closingIssuesReferences": page([{"url": issue["url"]}])}}

        report = tasks.snapshot([left, right], read)
        self.assertEqual(report["errors"], {})
        self.assertEqual(report["repositories"][left][1]["linkedOpenPRs"], [pr["url"]])
        self.assertEqual(report["repositories"][right][0]["checks"], "UNKNOWN")
        html = tasks.html_report(report)
        self.assertNotIn("<script>alert(1)", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("Checks unknown", html)
        self.assertEqual(tasks.link("javascript:alert(1)", "x"), "x")

    def test_incomplete_repository_excluded_from_counts(self):
        def read(repo, field, cursor):
            if repo == "org/missing":
                raise ValueError("access unavailable")
            if field == tasks.ISSUES:
                return {"issues": page([])}
            return {"pullRequests": page([])}

        report = tasks.snapshot(["org/missing", "org/empty"], read)
        self.assertEqual(report["repositories"], {"org/empty": []})
        self.assertEqual(report["errors"], {"org/missing": "access unavailable"})
        self.assertIn("Incomplete repository reads", tasks.html_report(report))
        with tempfile.TemporaryDirectory() as d, patch.object(tasks, "snapshot", return_value=report):
            output = Path(d) / "report.json"
            self.assertEqual(tasks.main(["--repo", "org/empty", "--json", str(output)]), 1)
            self.assertEqual(json.loads(output.read_text()), report)

    def test_cursor_loop_fails_instead_of_repeating_or_truncating(self):
        with self.assertRaisesRegex(ValueError, "did not advance"):
            list(tasks.pages(page([], "stuck"), lambda cursor: page([], "stuck")))

    def test_hub_report_preserves_scope_and_hash(self):
        import hashlib
        report = {"generated_at": "2026-12-08T06:30:00Z", "scope": {"full_build": False,
                  "requested": ["aion"], "omitted": ["nexus"]},
                  "systems": {"aion": {"passed": True, "counts": {"passed": 3}}},
                  "compile": {"aion": {"ok": False}}, "connections": {"connections": {}}}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "evidence.json"
            path.write_text(json.dumps(report))
            evidence = tasks.hub_evidence(path)
            self.assertEqual(evidence["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(evidence["scope"], "Partial")
            self.assertIn("Failed", tasks.hub_section(evidence))
            report["scope"]["full_build"] = True
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError, "scope disagrees"):
                tasks.hub_evidence(path)
            del report["scope"]
            path.write_text(json.dumps(report))
            self.assertEqual(tasks.hub_evidence(path)["scope"], "Unspecified")

    def test_failed_checks_are_paginated_and_bound_to_the_observed_commit(self):
        def read(repo, field, cursor=None, *, oid):
            self.assertEqual((repo, field, oid), ("org/main", tasks.CHECKS, "a"*40))
            listing = page([{"name": "tests", "conclusion": "TIMED_OUT"},
                            {"name": "lint", "conclusion": "SUCCESS"}], "second") if cursor is None else page([
                                {"context": "external review", "state": "ERROR"}])
            return {"object": {"statusCheckRollup": {"contexts": listing}}}

        failures = tasks.failing_contexts("org/main", "a"*40, read)
        self.assertEqual(failures, [{"name": "tests", "state": "TIMED_OUT"},
                                    {"name": "external review", "state": "ERROR"}])
