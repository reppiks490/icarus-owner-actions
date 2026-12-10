"""Verify portable handoffs without access to the original input files."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from coordination_fabric import inventory_archive
from coordination_fabric import inventory_handoff as handoff


class InventoryHandoffTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source.zip"
        self.metadata = self.root / "metadata.json"
        self.bundle = self.root / "handoff.zip"
        inventory = {
            "schemaVersion": 1,
            "finishedAt": "2026-12-08T16:00:00Z",
            "repositories": {"reppiks490/Icarus": []},
            "errors": {},
        }
        with zipfile.ZipFile(self.source, "w") as archive:
            archive.writestr("inventory.json", json.dumps(inventory))
        original = self.source.read_bytes()
        self.metadata.write_text(json.dumps({
            "id": 11, "name": "icarus-task-inventory-41-2",
            "url": f"https://api.github.com/repos/{inventory_archive.REPO}/actions/artifacts/11",
            "digest": "sha256:" + hashlib.sha256(original).hexdigest(),
            "size_in_bytes": len(original),
            "workflow_run": {"id": 41, "head_sha": "a" * 40},
        }), encoding="utf-8")

    def create(self):
        return handoff.create(self.source, self.metadata, self.bundle)

    def rewrite(self, name, value, *, update_manifest=False):
        with zipfile.ZipFile(self.bundle) as archive:
            members = {item.filename: archive.read(item) for item in archive.infolist()}
        if value is None:
            del members[name]
        else:
            members[name] = value
        if update_manifest:
            manifest = json.loads(members["manifest.json"])
            member = next(row for row in manifest["files"] if row["name"] == name)
            member.update(size_bytes=len(value), sha256=hashlib.sha256(value).hexdigest())
            members["manifest.json"] = json.dumps(manifest).encode("utf-8")
        with zipfile.ZipFile(self.bundle, "w") as archive:
            for filename, data in members.items():
                archive.writestr(filename, data)

    def test_repeats_to_identical_bytes_and_restores_from_pack_only(self):
        first = self.create()
        second = self.root / "second.zip"
        self.assertEqual(first, handoff.create(self.source, self.metadata, second))
        self.assertEqual(self.bundle.read_bytes(), second.read_bytes())
        self.source.unlink()
        self.metadata.unlink()
        with patch("socket.create_connection", side_effect=AssertionError("network request")), \
                patch("socket.socket", side_effect=AssertionError("network socket")):
            replayed = handoff.verify(self.bundle)
        self.assertEqual(replayed, first)
        self.assertEqual(first["observed_through"], "2026-12-08T16:00:00Z")
        self.assertEqual(first["artifact_id"], 11)

    def test_missing_source_blob_names_affected_item(self):
        self.create()
        self.rewrite("inventory.zip", None)
        with self.assertRaisesRegex(ValueError, r"inventory\.zip.*missing"):
            handoff.verify(self.bundle)

    def test_damaged_report_and_rewritten_manifest_are_refused(self):
        self.create()
        self.rewrite("operator-report.json", b"{}")
        with self.assertRaisesRegex(ValueError, r"operator-report\.json.*size or digest"):
            handoff.verify(self.bundle)
        self.rewrite("operator-report.json", b"{}", update_manifest=True)
        with self.assertRaisesRegex(ValueError, r"operator-report\.json.*replayed"):
            handoff.verify(self.bundle)

    def test_interrupted_import_cannot_publish_or_leave_an_open_database(self):
        touched = []

        def interrupt(archive, metadata, database):
            database.write_bytes(b"partial")
            touched.append(database)
            raise RuntimeError("import interrupted")

        with patch.object(inventory_archive, "import_archive", side_effect=interrupt):
            with self.assertRaisesRegex(ValueError, "inventory.zip.*import interrupted"):
                self.create()
        self.assertFalse(self.bundle.exists())
        self.assertEqual(len(touched), 1)
        self.assertFalse(touched[0].parent.exists())
        self.assertEqual(self.create(), handoff.verify(self.bundle))

    def test_interrupted_output_preparation_leaves_no_destination_and_allows_retry(self):
        before = set(self.root.iterdir())
        with patch("os.fsync", side_effect=OSError("interrupted file preparation")):
            with self.assertRaisesRegex(OSError, "interrupted file preparation"):
                self.create()
        self.assertEqual(set(self.root.iterdir()), before)
        self.assertEqual(self.create(), handoff.verify(self.bundle))

    def test_invalid_container_and_existing_destination(self):
        self.create()
        before = self.bundle.read_bytes()
        with self.assertRaises(FileExistsError):
            self.create()
        self.assertEqual(self.bundle.read_bytes(), before)
        with zipfile.ZipFile(self.bundle, "a") as archive:
            archive.writestr("../unexpected", b"no extraction")
        with self.assertRaisesRegex(ValueError, "unexpected member"):
            handoff.verify(self.bundle)


if __name__ == "__main__":
    unittest.main()
