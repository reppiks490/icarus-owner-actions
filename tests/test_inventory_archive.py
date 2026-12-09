import contextlib
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile

from coordination_fabric import inventory_archive as archive
from coordination_fabric.tasks import federation_evidence


class InventoryArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.zip = root / "source.zip"
        self.metadata = root / "metadata.json"
        self.db = root / "archive.db"
        self.engine = "a" * 40
        raw = root / "report.json"
        raw.write_text(json.dumps({"verdict": "RED", "lane": "CL", "execution_authorized": False,
                                   "reasons": ["missing delivery"], "checked_at": "2025-01-01T00:00:00Z"}))
        self.report = {"schemaVersion": 1, "repositories": {}, "errors": {},
                       "federationEvidence": federation_evidence(raw, self.engine)}
        self.members = {"federation-source.json": json.dumps({"repository": archive.ENGINE,
                         "path": archive.REPORT, "commit": self.engine}), "federation_health.json": raw.read_bytes()}

    def prepare(self, artifact=7):
        with zipfile.ZipFile(self.zip, "w") as bundle:
            bundle.writestr("inventory.json", json.dumps(self.report))
            for name, value in self.members.items():
                bundle.writestr(name, value)
        data = self.zip.read_bytes()
        meta = {"id": artifact, "name": "icarus-task-inventory-12-2",
                "url": f"https://api.github.com/repos/{archive.REPO}/actions/artifacts/{artifact}",
                "size_in_bytes": len(data), "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
                "workflow_run": {"id": 12, "head_sha": "b"*40}}
        self.metadata.write_text(json.dumps(meta))

    def ingest(self):
        return archive.import_archive(self.zip, self.metadata, self.db)

    def test_repeat_is_idempotent_and_keeps_original_zip(self):
        self.prepare()
        first = self.ingest()
        self.assertEqual(first, self.ingest())
        self.assertEqual(first["engine_source"], "source_record")
        self.assertEqual(first["engine_commit"], self.engine)
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute("SELECT zip FROM blobs").fetchall(), [(self.zip.read_bytes(),)])
            self.assertEqual(conn.execute("SELECT count(*) FROM imports").fetchone(), (1,))

    def test_replay_rejects_corrupt_stored_blob_without_repairing_it(self):
        self.prepare()
        self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            conn.execute("UPDATE blobs SET zip = ?", (b"damaged archive",))
            conn.commit()
        with self.assertRaisesRegex(ValueError, "stored archive bytes"):
            self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute("SELECT zip FROM blobs").fetchall(), [(b"damaged archive",)])
            self.assertEqual(conn.execute("SELECT count(*) FROM imports").fetchone(), (1,))

    def test_new_artifact_cannot_reuse_corrupt_blob(self):
        self.prepare()
        self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            conn.execute("UPDATE blobs SET zip = ?", (b"damaged archive",))
            conn.commit()
        metadata = json.loads(self.metadata.read_text())
        metadata["id"] = 8
        metadata["url"] = f"https://api.github.com/repos/{archive.REPO}/actions/artifacts/8"
        self.metadata.write_text(json.dumps(metadata))
        with self.assertRaisesRegex(ValueError, "stored archive bytes"):
            self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute("SELECT artifact_id FROM imports").fetchall(), [(7,)])

    def test_replay_rejects_mismatched_import_blob_reference(self):
        self.prepare()
        self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            # A corrupt index must not be hidden by an otherwise intact receipt.
            conn.execute("UPDATE imports SET sha256 = ?", ("0" * 64,))
            conn.commit()
        with self.assertRaisesRegex(ValueError, "artifact identity"):
            self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute("SELECT sha256 FROM imports").fetchone(), ("0" * 64,))

    def test_two_artifacts_can_share_one_intact_blob(self):
        self.prepare()
        first = self.ingest()
        metadata = json.loads(self.metadata.read_text())
        metadata["id"] = 8
        metadata["url"] = f"https://api.github.com/repos/{archive.REPO}/actions/artifacts/8"
        self.metadata.write_text(json.dumps(metadata))
        second = self.ingest()
        self.assertEqual(first["sha256"], second["sha256"])
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM blobs").fetchone(), (1,))
            self.assertEqual(conn.execute("SELECT count(*) FROM imports").fetchone(), (2,))

    def test_digest_mismatch_and_truncated_zip_do_not_publish(self):
        self.prepare()
        self.zip.write_bytes(self.zip.read_bytes()[:-5])
        with self.assertRaisesRegex(ValueError, "digest"):
            self.ingest()
        self.assertFalse(self.db.exists())

    def test_digest_matching_archive_with_malformed_json_is_rejected(self):
        self.members["federation-source.json"] = "{"
        self.prepare()
        with self.assertRaises(json.JSONDecodeError):
            self.ingest()
        self.assertFalse(self.db.exists())

    def test_projection_must_match_raw_evidence(self):
        self.report["federationEvidence"]["verdict"] = "GREEN"
        self.prepare()
        with self.assertRaisesRegex(ValueError, "projection"):
            self.ingest()
        self.assertFalse(self.db.exists())

    def test_unknown_member_is_rejected_before_publication(self):
        self.members["unrelated.json"] = "{}"
        self.prepare()
        with self.assertRaisesRegex(ValueError, "member"):
            self.ingest()
        self.assertFalse(self.db.exists())

    def test_legacy_commit_classification_and_reported_gaps(self):
        del self.members["federation-source.json"]
        self.prepare()
        self.assertEqual(self.ingest()["engine_source"], "inventory_projection")
        self.report.pop("federationEvidence")
        self.report["federationError"] = "missing input"
        self.members.clear()
        self.prepare(8)
        self.assertFalse(self.ingest()["federation_verified"])

    def test_interrupted_publication_rolls_back_and_retry_succeeds(self):
        self.prepare()
        self.ingest()
        self.report["errors"]["repo"] = "unavailable"
        self.prepare(8)
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            conn.execute("CREATE TRIGGER interrupt BEFORE INSERT ON imports "
                         "BEGIN SELECT RAISE(ABORT,'interrupted'); END")
            conn.commit()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "interrupted"):
            self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM blobs").fetchone(), (1,))
            self.assertEqual(conn.execute("SELECT count(*) FROM imports").fetchone(), (1,))
            conn.execute("DROP TRIGGER interrupt")
            conn.commit()
        self.assertEqual(self.ingest()["artifact_id"], 8)

    def test_conflicting_replay_rolls_back_new_blob(self):
        self.prepare()
        self.ingest()
        self.report["errors"]["repo"] = "unavailable"
        self.prepare()
        with self.assertRaisesRegex(ValueError, "different evidence"):
            self.ingest()
        with contextlib.closing(sqlite3.connect(self.db)) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM blobs").fetchone(), (1,))
