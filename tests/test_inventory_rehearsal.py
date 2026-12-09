"""Run importer, report and loopback readback together using a disposable fixture."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from coordination_fabric import inventory_archive
from coordination_fabric import inventory_rehearsal as rehearsal


class InventoryRehearsalTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.archive = self.root / "input.zip"
        self.metadata = self.root / "input.json"
        inventory = {"schemaVersion": 1, "finishedAt": "2026-12-08T16:00:00Z",
                     "repositories": {"reppiks490/Icarus": []}, "errors": {}}
        with zipfile.ZipFile(self.archive, "w") as zip_file:
            zip_file.writestr("inventory.json", json.dumps(inventory))
            zip_file.writestr("inventory.html", "<p>original untrusted HTML</p>")
        raw = self.archive.read_bytes()
        self.meta = {"id": 11, "name": "icarus-task-inventory-41-2",
                     "url": f"https://api.github.com/repos/{inventory_archive.REPO}/actions/artifacts/11",
                     "digest": "sha256:" + hashlib.sha256(raw).hexdigest(), "size_in_bytes": len(raw),
                     "workflow_run": {"id": 41, "head_sha": "a" * 40}}
        self.metadata.write_text(json.dumps(self.meta), encoding="utf-8")
        self.pin = inventory_archive.identity(self.meta, raw)

    def exercise(self):
        return rehearsal._exercise(self.archive, self.metadata, self.pin)

    def test_deterministic_loopback_report_and_scenarios(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        out = self.exercise()
        self.assertEqual(out, self.exercise())
        self.assertEqual(out["database"], {"imports": 1, "blobs": 1, "integrity_check": "ok"})
        self.assertEqual(out["scenarios"], {"duplicate": "idempotent", "corrupt": "digest_rejected",
                                            "missing": "file_missing"})
        self.assertEqual(set(out["report"]["loopback_sha256"]), {"/", "/report.json"})
        for value in out["report"]["loopback_sha256"].values():
            self.assertRegex(value, r"^[0-9a-f]{64}$")
        self.assertFalse(out["source"]["federation_verified"])
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_public_entry_point_requires_the_real_artifact(self):
        with self.assertRaisesRegex(ValueError, "pinned artifact"):
            rehearsal.rehearse(self.archive, self.metadata)

    def test_run_identity_is_checked_independently_of_zip_digest(self):
        self.meta["workflow_run"]["head_sha"] = "b" * 40
        self.metadata.write_text(json.dumps(self.meta), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "pinned artifact"):
            self.exercise()

    def test_outer_missing_or_corrupt_input_cannot_generate_a_success_receipt(self):
        self.archive.write_bytes(self.archive.read_bytes()[:-3])
        with self.assertRaisesRegex(ValueError, "digest"):
            self.exercise()
        self.archive.unlink()
        with self.assertRaises(FileNotFoundError):
            self.exercise()
