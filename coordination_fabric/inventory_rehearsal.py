"""Rehearse the pinned Divine inventory import and report using only local inputs.

Windows: py -3 -m coordination_fabric.inventory_rehearsal ARCHIVE.zip METADATA.json
Elsewhere: python -m coordination_fabric.inventory_rehearsal ARCHIVE.zip METADATA.json

JSON goes to stdout. The temporary SQLite database and loopback listener are
discarded before return. Obtain the source artifact and metadata independently.
"""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import zipfile

from . import archive_report
from . import inventory_archive


PIN = {
    "artifact_id": 16190802518,
    "run_id": 48112040645,
    "attempt": 1,
    "repository": "reppiks490/divine-providence",
    "run_head": "e7cd1b0cf3230c6dbfa1a8e92b276d6da02784ab",
    "sha256": "ca7a08d219a7cc912af7b0bd0518f73fec7da9e7649e068ef7debb6cf6765ac2",
}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _loopback(report):
    pages = {
        "/report.json": ("application/json", _json(report)),
        "/": ("text/html; charset=utf-8", archive_report.html(report).encode("utf-8")),
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in pages:
                self.send_error(404)
                return
            kind, body = pages[self.path]
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass  # The JSON receipt omits timestamps and ephemeral client ports.

    hashes = {}
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        thread.start()
        try:
            for path, (kind, body) in pages.items():
                with closing(HTTPConnection(*server.server_address, timeout=5)) as client:
                    client.request("GET", path)
                    with client.getresponse() as reply:
                        received = reply.read(len(body) + 1)
                        if reply.status != 200 or reply.getheader("Content-Type") != kind or received != body:
                            raise ValueError("loopback report bytes or response metadata changed")
                        hashes[path] = hashlib.sha256(received).hexdigest()
        finally:
            server.shutdown()
            thread.join()
    return hashes


def _exercise(archive, metadata, pin):
    with tempfile.TemporaryDirectory(prefix="icarus-rehearsal-") as tmp:
        root = Path(tmp)
        db = root / "scratch.sqlite"
        # Freeze bounded inputs once. Every scenario reads the same acquired bytes.
        package, description = root / "source.zip", root / "artifact.json"
        raw = inventory_archive.read_bounded(archive, inventory_archive.MAX_ARCHIVE)
        details = inventory_archive.read_bounded(metadata, 1024 * 1024)
        identity = inventory_archive.identity(json.loads(details), raw)
        if identity != pin:
            raise ValueError("source differs from the pinned artifact identity")
        package.write_bytes(raw)
        description.write_bytes(details)
        first = inventory_archive.import_archive(package, description, db)
        if inventory_archive.import_archive(package, description, db) != first:
            raise ValueError("duplicate import changed its receipt")

        corrupt = root / "corrupt.zip"
        corrupt.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        try:
            inventory_archive.import_archive(corrupt, description, db)
        except ValueError as exc:
            if "digest" not in str(exc):
                raise
        else:
            raise ValueError("importer accepted modified source bytes")
        try:
            inventory_archive.import_archive(root / "absent.zip", description, db)
        except FileNotFoundError:
            pass
        else:
            raise ValueError("importer accepted a missing source file")

        with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
            counts = conn.execute("SELECT (SELECT count(*) FROM imports), (SELECT count(*) FROM blobs)").fetchone()
            integrity = conn.execute("PRAGMA integrity_check").fetchall()
        if counts != (1, 1) or integrity != [("ok",)]:
            raise ValueError("failed input or duplicate changed the isolated database")
        report = archive_report.report_for(db, pin["artifact_id"])
        if report["artifact"] != first:
            raise ValueError("operator report carries a different import receipt")
        hashes = _loopback(report)
        return {
            "schema_version": "icarus-offline-inventory-rehearsal-v1",
            "source": first,
            "database": {"imports": counts[0], "blobs": counts[1], "integrity_check": "ok"},
            "scenarios": {"duplicate": "idempotent", "corrupt": "digest_rejected", "missing": "file_missing"},
            "report": {"observed_through": report["observed_through"], "loopback_sha256": hashes,
                       "owner_authority": report["owner_authority"]},
        }


def rehearse(archive, metadata):
    return _exercise(Path(archive), Path(metadata), PIN)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archive", type=Path)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args(argv)
    try:
        receipt = rehearse(args.archive, args.metadata)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, zipfile.BadZipFile) as exc:
        parser.exit(1, f"rehearsal failed: {exc}\n")
    sys.stdout.buffer.write(_json(receipt) + b"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
