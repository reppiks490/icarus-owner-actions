"""Verify the offline rehearsal with an isolated artifact and the pinned native listener."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile

from coordination_fabric import inventory_archive
from coordination_fabric.native_inventory_rehearsal import CORE_REVISION, _native_receipt


class NativeRehearsalTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.archive = root / "inventory.zip"
        self.metadata = root / "metadata.json"
        inventory = {"schemaVersion": 1, "finishedAt": "2026-12-08T16:00:00Z",
                     "repositories": {"reppiks490/Icarus": []}, "errors": {}}
        with zipfile.ZipFile(self.archive, "w") as package:
            package.writestr("inventory.json", json.dumps(inventory))
            package.writestr("inventory.html", "<p>test inventory</p>")
        raw = self.archive.read_bytes()
        metadata = {
            "id": 11, "name": "icarus-task-inventory-41-1",
            "url": f"https://api.github.com/repos/{inventory_archive.REPO}/actions/artifacts/11",
            "digest": "sha256:" + hashlib.sha256(raw).hexdigest(), "size_in_bytes": len(raw),
            "workflow_run": {"id": 41, "head_sha": "a" * 40},
        }
        self.metadata.write_text(json.dumps(metadata), encoding="utf-8")
        self.pin = inventory_archive.identity(metadata, raw)

    def test_corrupt_archive_fails_before_core_source_lookup(self):
        self.archive.write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "digest"):
            _native_receipt(self.archive, self.metadata, self.archive.parent / "absent", self.pin)

    @unittest.skipUnless(os.environ.get("ICARUS_NATIVE_TEST_ROOT"), "pinned Icarus checkout is required")
    def test_archive_pipeline_reaches_real_native_http_with_stable_receipts(self):
        checkout = Path(os.environ["ICARUS_NATIVE_TEST_ROOT"])
        inputs = {path: path.read_bytes() for path in (self.archive, self.metadata)}
        result = _native_receipt(self.archive, self.metadata, checkout, self.pin)
        self.assertEqual(result, _native_receipt(self.archive, self.metadata, checkout, self.pin))
        self.assertEqual(result["core_revision"], CORE_REVISION)
        self.assertEqual(result["artifact"]["sha256"], self.pin["sha256"])
        self.assertEqual(result["native"]["http"], {"public": 200, "anonymous": 401, "viewer": 403,
                                                   "owner": 200, "missing": 503, "malformed": 503})
        self.assertEqual(result["native"]["revision_binding"], {"exact": "observed", "changed": "ineligible"})
        self.assertGreater(result["native"]["checks_count"], 0)
        self.assertEqual({path: path.read_bytes() for path in inputs}, inputs)
