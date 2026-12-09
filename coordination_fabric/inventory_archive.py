"""Import an existing Divine inventory ZIP using saved GitHub artifact metadata.

Run python -m coordination_fabric.inventory_archive ARCHIVE METADATA DATABASE.
METADATA is a separately saved GitHub Actions artifact API object. A locally
supplied object provides an integrity comparison, not proof of its origin.
The SQLite database stores original ZIP bytes once per digest plus one receipt
per artifact. Import performs no network requests and never renders input HTML.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import zipfile
import zlib

from .tasks import federation_evidence, hub_evidence

REPO = "reppiks490/divine-providence"
ENGINE = "reppiks490/Icarus-engine"
REPORT = "automation_intelligence/cl_lab/federation_health.json"
MAX_ARCHIVE = 16 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
MEMBERS = {"inventory.json", "inventory.html", "federation-source.json",
           "federation_health.json", "validation_report.json", "observatory-source.json"}


def read_bounded(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path.name} exceeds the input size limit")
    return data


def positive_id(value):
    if type(value) is not int or value <= 0 or value > 2**63 - 1:
        raise ValueError("invalid GitHub identifier")
    return value


def identity(metadata, raw):
    artifact = positive_id(metadata["id"])
    run = positive_id(metadata["workflow_run"]["id"])
    url = f"https://api.github.com/repos/{REPO}/actions/artifacts/{artifact}"
    match = re.fullmatch(rf"icarus-task-inventory-{run}-([1-9][0-9]*)", metadata["name"])
    head = metadata["workflow_run"]["head_sha"]
    if not match or metadata["url"] != url or not re.fullmatch(r"[0-9a-f]{40}", head):
        raise ValueError("artifact source does not match the Divine task inventory")
    digest = hashlib.sha256(raw).hexdigest()
    if metadata["size_in_bytes"] != len(raw) or metadata["digest"] != f"sha256:{digest}":
        raise ValueError("ZIP size or digest disagrees with artifact metadata")
    return {"repository": REPO, "artifact_id": artifact, "run_id": run,
            "attempt": positive_id(int(match[1])), "run_head": head, "sha256": digest}


def inspect_inventory(raw):
    # Only known flat names can be staged. No archive-controlled path is extracted.
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if (len(entries) > len(MEMBERS) or len({m.filename for m in entries}) != len(entries)
                or any(m.filename not in MEMBERS or m.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                       for m in entries)
                or sum(m.file_size for m in entries) > MAX_EXPANDED):
            raise ValueError("unexpected, duplicate or oversized inventory member")
        members = {m.filename: archive.read(m) for m in entries}
    inventory = json.loads(members["inventory.json"])
    if (inventory["schemaVersion"] != 1 or not isinstance(inventory["repositories"], dict)
            or not isinstance(inventory["errors"], dict)):
        raise ValueError("unsupported inventory schema")
    engine_commit = None
    if "federation-source.json" in members:
        source = json.loads(members["federation-source.json"])
        engine_commit = source["commit"]
        if (source["repository"] != ENGINE or source["path"] != REPORT
                or not re.fullmatch(r"[0-9a-f]{40}", engine_commit)):
            raise ValueError("unexpected Engine source identity")

    engine_source = "source_record" if engine_commit is not None else None
    if engine_commit is None and "federationEvidence" in inventory:
        # Older valid artifacts only carry the Engine revision inside the inventory.
        engine_commit = inventory["federationEvidence"]["commit"]
        engine_source = "inventory_projection"
    observatory = None
    if "observatory-source.json" in members:
        row = json.loads(members["observatory-source.json"])
        run = positive_id(row["id"])
        if (row["html_url"] != f"https://github.com/{REPO}/actions/runs/{run}"
                or not re.fullmatch(r"[0-9a-f]{40}", row["head_sha"])):
            raise ValueError("unexpected Observatory source identity")
        observatory = {"run_id": run, "attempt": positive_id(row["run_attempt"]), "head": row["head_sha"]}

    # Reuse the producer's evidence projection and check every declared field.
    with tempfile.TemporaryDirectory() as stage:
        for key, filename, parser, args in (
            ("federation", "federation_health.json", federation_evidence, (engine_commit,)),
            ("hub", "validation_report.json", hub_evidence, ()),
        ):
            evidence = key + "Evidence"
            error = key + "Error"
            if evidence in inventory:
                if error in inventory:
                    raise ValueError(f"contradictory {key} result")
                path = Path(stage) / filename
                path.write_bytes(members[filename])
                if parser(path, *args) != inventory[evidence]:
                    raise ValueError(f"{key} projection disagrees with original report")
            elif filename in members and error not in inventory:
                raise ValueError(f"{key} report lacks projection or collection error")
    return {"engine_commit": engine_commit, "engine_source": engine_source, "observatory": observatory,
            "federation_verified": "federationEvidence" in inventory,
            "hub_verified": "hubEvidence" in inventory, "members": sorted(members)}


def store_receipt(connection, receipt, raw):
    with connection:
        connection.execute("CREATE TABLE IF NOT EXISTS blobs (sha256 TEXT PRIMARY KEY, zip BLOB NOT NULL)")
        connection.execute("CREATE TABLE IF NOT EXISTS imports "
                           "(artifact_id INTEGER PRIMARY KEY, sha256 TEXT NOT NULL REFERENCES blobs, receipt TEXT NOT NULL)")
        encoded = json.dumps(receipt, sort_keys=True)
        connection.execute("INSERT OR IGNORE INTO blobs VALUES (?, ?)", (receipt["sha256"], raw))
        # Replays must still point to the original bytes. INSERT OR IGNORE alone
        # hides corruption of an existing digest row and can publish a new
        # artifact receipt that the report reader immediately rejects. Compare
        # inside SQLite so a damaged, oversized stored blob is not loaded here.
        intact = connection.execute("SELECT 1 FROM blobs WHERE sha256 = ? AND zip = ?",
                                    (receipt["sha256"], raw)).fetchone()
        if intact is None:
            raise ValueError("stored archive bytes disagree with the input digest")
        connection.execute("INSERT OR IGNORE INTO imports VALUES (?, ?, ?)",
                           (receipt["artifact_id"], receipt["sha256"], encoded))
        saved = connection.execute("SELECT sha256, receipt FROM imports WHERE artifact_id = ?",
                                   (receipt["artifact_id"],)).fetchone()
        if saved != (receipt["sha256"], encoded):
            raise ValueError("artifact identity already exists with different evidence")


def import_archive(archive, metadata, database):
    raw = read_bounded(archive, MAX_ARCHIVE)
    receipt = identity(json.loads(read_bounded(metadata, 1024 * 1024)), raw)
    receipt.update(inspect_inventory(raw))
    with contextlib.closing(sqlite3.connect(database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        store_receipt(connection, receipt, raw)
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "metadata", "database"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(import_archive(args.archive, args.metadata, args.database), sort_keys=True))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RuntimeError,
            sqlite3.Error, zipfile.BadZipFile, zlib.error) as exc:
        parser.exit(1, f"inventory archive: {exc}\n")


if __name__ == "__main__":
    main()
