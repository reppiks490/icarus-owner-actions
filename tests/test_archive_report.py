import contextlib
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile

from coordination_fabric import archive_report as operator
from coordination_fabric import inventory_archive as archive


class OperatorReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.database = self.root / "offline.sqlite"
        self.repo = operator.FOCUS[0]

    def add(self, artifact, repos, errors=None):
        zip_path = self.root / f"{artifact}.zip"
        report = {"schemaVersion": 1, "finishedAt": f"2026-12-0{artifact}T00:00:00Z",
                  "repositories": repos, "errors": errors or {}}
        with zipfile.ZipFile(zip_path, "w") as bundle:
            bundle.writestr("inventory.json", json.dumps(report))
            bundle.writestr("inventory.html", "<p>original untrusted HTML</p>")
        raw = zip_path.read_bytes()
        metadata = {"id": artifact, "name": f"icarus-task-inventory-{artifact}-1",
                    "url": f"https://api.github.com/repos/{archive.REPO}/actions/artifacts/{artifact}",
                    "workflow_run": {"id": artifact, "head_sha": "a"*40},
                    "size_in_bytes": len(raw), "digest": "sha256:" + hashlib.sha256(raw).hexdigest()}
        meta = self.root / f"{artifact}.json"
        meta.write_text(json.dumps(metadata))
        archive.import_archive(zip_path, meta, self.database)

    def test_coverage_error_is_not_zero_and_input_html_is_never_rendered(self):
        self.add(1, {self.repo: []}, {operator.FOCUS[1]: "source <unknown>"})
        result = operator.report_for(self.database, 1)
        self.assertEqual(len(result["repositories"]), 6)
        self.assertEqual(result["repositories"][self.repo]["open_issues"], 0)
        self.assertNotIn("open_issues", result["repositories"][operator.FOCUS[1]])
        page = operator.html(result)
        self.assertIn("source &lt;unknown&gt;", page)
        self.assertNotIn("original untrusted HTML", page)
        self.assertIn("Owner authority unobserved", page)

    def test_compare_requires_two_observations_and_uses_current_pr_head(self):
        old = {"kind": "PR", "number": 9, "headRefOid": "a"*40, "checks": "SUCCESS"}
        new = {**old, "headRefOid": "b"*40, "checks": "PENDING"}
        self.add(1, {self.repo: [old, {"kind": "Issue", "number": 8}]})
        self.add(2, {self.repo: [new], operator.FOCUS[1]: []})
        out = operator.report_for(self.database, 2, previous=1)["repositories"]
        self.assertEqual(out[self.repo]["open_prs"], [{"number": 9, "head": "b"*40, "status": "Checks pending"}])
        self.assertEqual([c["change"] for c in out[self.repo]["changes"]], ["left open set", "head changed"])
        self.assertIsNone(out[operator.FOCUS[1]]["changes"])
        with self.assertRaisesRegex(ValueError, "earlier"):
            operator.report_for(self.database, 1, previous=2)

    def test_hash_mismatch_blocks_read_and_missing_id_is_reported(self):
        self.add(1, {self.repo: []})
        with self.assertRaisesRegex(ValueError, "artifact 2"):
            operator.report_for(self.database, 2)
        with contextlib.closing(sqlite3.connect(self.database)) as db:
            db.execute("UPDATE blobs SET zip=?", (b"modified",))
            db.commit()
        with self.assertRaisesRegex(ValueError, "archive bytes"):
            operator.report_for(self.database, 1)

    def test_cli_rejects_output_alias_without_overwriting_database(self):
        self.add(1, {self.repo: []})
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            operator.main([str(self.database), "1", "--html", str(self.database)])
        self.assertEqual(operator.report_for(self.database, 1)["artifact"]["artifact_id"], 1)
