import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile

from coordination_fabric import archive_report, inventory_archive, inventory_impact as gate


class InventoryImpactTests(unittest.TestCase):
    def test_graph_and_unknown_fallback(self):
        self.assertEqual(gate.impact(gate.CORE, ["icarus_engine/icarus_ii.py"])["gates"], ["dashboard"])
        self.assertEqual(gate.impact(gate.OWNER, ["coordination_fabric/inventory_archive.py"])["gates"],
                         ["ledger", "report", "dashboard"])
        for repo, paths in ((gate.REPO, [".github/workflows/icarus-task-inventory.yml"]),
                            (gate.OWNER, ["coordination_fabric/archive_report.py", "new_reader.py"]),
                            ("unknown/repo", ["some.py"]), (gate.OWNER, [])):
            self.assertEqual(gate.impact(repo, paths)["gates"], list(gate.GATES))
        self.assertEqual(gate.impact(gate.OWNER, ["new_reader.py"])["unmapped"], ["new_reader.py"])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        bundle, meta, database = root / "inventory.zip", root / "meta.json", root / "db.sqlite"
        self.head = "b" * 40
        inventory = {"schemaVersion": 1, "finishedAt": "2026-12-08T03:04:05Z",
                     "repositories": {gate.CORE: [{"kind": "PR", "number": 17, "headRefOid": self.head,
                                                    "checks": "SUCCESS"}]},
                     "errors": {gate.ENGINE: "collection failed"}}
        with zipfile.ZipFile(bundle, "w") as archive:
            archive.writestr("inventory.json", json.dumps(inventory))
            archive.writestr("inventory.html", "<p>fixture</p>")
        raw = bundle.read_bytes()
        self.sha = hashlib.sha256(raw).hexdigest()
        meta.write_text(json.dumps({"id": 8, "name": "icarus-task-inventory-123-2",
                                    "url": f"https://api.github.com/repos/{gate.REPO}/actions/artifacts/8",
                                    "workflow_run": {"id": 123, "head_sha": "a" * 40},
                                    "size_in_bytes": len(raw), "digest": "sha256:" + self.sha}))
        self.receipt = inventory_archive.import_archive(bundle, meta, database)
        self.report = archive_report.report_for(database, 8)

    def test_actual_imported_report(self):
        checked = gate.check_report(self.report, expected_artifact_id=8, expected_receipt=self.receipt)
        self.assertEqual(checked["sha256"], self.sha)
        self.assertEqual(checked["schema_version"], "icarus-operator-report-v1")
        self.assertEqual(self.report["repositories"][gate.ENGINE], {"coverage": "unknown", "reason": "collection failed"})

    def test_version_and_provenance_mismatch(self):
        for field, value in (("repository", gate.OWNER), ("sha256", "f" * 64),
                             ("run_id", 456), ("run_head", "f" * 40)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.check_report({**self.report, "artifact": {**self.receipt, field: value}},
                                  expected_receipt=self.receipt)
        for version in (None, "icarus-operator-report-v2"):
            with self.assertRaises(ValueError):
                gate.check_report({**self.report, "schema_version": version})

    def test_incompatible_pr_and_coverage_shapes(self):
        for field, value in (("head", "truncated"), ("number", True), ("status", "healthy")):
            changed = copy.deepcopy(self.report)
            changed["repositories"][gate.CORE]["open_prs"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.check_report(changed)
        changed = copy.deepcopy(self.report)
        changed["repositories"][gate.ENGINE]["open_prs"] = []
        with self.assertRaisesRegex(ValueError, "unknown coverage"):
            gate.check_report(changed)

    @unittest.skipUnless(os.environ.get("ICARUS_DASHBOARD_ADAPTER"), "pinned Core checkout supplied by contract job")
    def test_real_dashboard_join(self):
        path = Path(os.environ["ICARUS_DASHBOARD_ADAPTER"])
        spec = importlib.util.spec_from_file_location("pinned_icarus_ii", path)
        adapter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(adapter)
        def result(repo, head):
            ref = {"repository": repo, "number": 17, "head": head}
            catalog = {"builds": [{"verification_ref": ref}]}
            joined = adapter.attach_operator_evidence(catalog, self.report)
            return joined["builds"][0]["check_observation"]["result"]
        gate.check_report(self.report, expected_artifact_id=8, expected_receipt=self.receipt)
        self.assertEqual(result(gate.CORE, self.head), "Checks passed")
        self.assertEqual(result(gate.CORE, "d" * 40), "Report references a different PR head")
        self.assertEqual(result(gate.ENGINE, self.head), "Repository coverage unavailable")
