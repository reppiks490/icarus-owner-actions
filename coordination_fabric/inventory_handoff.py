"""Create and verify a reproducible offline Divine inventory handoff."""
import argparse
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import zipfile
import zlib

from . import archive_report, inventory_archive


VERSION = "icarus-inventory-handoff-v1"
ARCHIVE = "inventory.zip"
METADATA = "artifact.json"
REPORT = "operator-report.json"
MANIFEST = "manifest.json"
INPUT_ORDER = (ARCHIVE, METADATA)
LIMITS = {ARCHIVE: inventory_archive.MAX_ARCHIVE, METADATA: 1024 * 1024,
          REPORT: 16 * 1024 * 1024, MANIFEST: 4096}
PACK_LIMIT = sum(LIMITS.values()) + 4096
IMPORT_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError,
                 sqlite3.Error, zipfile.BadZipFile, zlib.error)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8") + b"\n"


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _describe(name, data):
    return {"name": name, "size_bytes": len(data), "sha256": _digest(data)}


def _replay(payloads):
    with tempfile.TemporaryDirectory(prefix="icarus-inventory-handoff-") as temporary:
        stage = Path(temporary)
        for name in INPUT_ORDER:
            (stage / name).write_bytes(payloads[name])
        database = stage / "inventory.sqlite"
        try:
            imported = inventory_archive.import_archive(stage / ARCHIVE, stage / METADATA, database)
        except IMPORT_ERRORS as exc:
            raise ValueError(f"{ARCHIVE} or {METADATA}: import rejected: {exc}") from exc
        try:
            report = archive_report.report_for(database, imported["artifact_id"])
            if report["artifact"] != imported:
                raise ValueError("report changed the import receipt")
            observed = datetime.fromisoformat(report["observed_through"].replace("Z", "+00:00"))
            if observed.tzinfo is None:
                raise ValueError("inventory observation time must include its timezone")
            report_bytes = _canonical(report)
            if len(report_bytes) > LIMITS[REPORT]:
                raise ValueError("canonical report exceeds the handoff size limit")
        except IMPORT_ERRORS as exc:
            raise ValueError(f"{REPORT}: could not reproduce: {exc}") from exc
        return report, report_bytes


def _manifest(payloads, report):
    return {
        "schema_version": VERSION,
        "archive_inventory_version": 1,
        "report_version": report["schema_version"],
        "artifact_id": report["artifact"]["artifact_id"],
        "observed_through": report["observed_through"],
        "input_order": list(INPUT_ORDER),
        "files": [_describe(name, payloads[name]) for name in (*INPUT_ORDER, REPORT)],
    }


def _receipt(payloads, report, pack):
    return {
        "schema_version": VERSION,
        "artifact_id": report["artifact"]["artifact_id"],
        "observed_through": report["observed_through"],
        "report_sha256": _digest(payloads[REPORT]),
        "handoff_sha256": _digest(pack),
    }


def create(archive_path, metadata_path, destination):
    """Recompute the report before writing a deterministic, non-overwriting handoff."""
    payloads = {
        ARCHIVE: inventory_archive.read_bounded(Path(archive_path), LIMITS[ARCHIVE]),
        METADATA: inventory_archive.read_bounded(Path(metadata_path), LIMITS[METADATA]),
    }
    report, payloads[REPORT] = _replay(payloads)
    payloads[MANIFEST] = _canonical(_manifest(payloads, report))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as bundle:
        for name in (MANIFEST, *INPUT_ORDER, REPORT):
            member = zipfile.ZipInfo(name)
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            bundle.writestr(member, payloads[name])
    pack = buffer.getvalue()
    destination = Path(destination)
    output = tempfile.NamedTemporaryFile(prefix=".icarus-handoff-", dir=destination.parent, delete=False)
    staged = Path(output.name)
    try:
        with output:
            output.write(pack)
            output.flush()
            os.fsync(output.fileno())
        os.link(staged, destination)
    finally:
        staged.unlink(missing_ok=True)
    return _receipt(payloads, report, pack)


def _read_members(pack):
    try:
        with zipfile.ZipFile(io.BytesIO(pack)) as bundle:
            seen = {}
            for member in bundle.infolist():
                name = member.filename
                if name not in LIMITS or name in seen:
                    raise ValueError(f"unexpected member or duplicate {name!r}")
                if (member.compress_type != zipfile.ZIP_STORED or member.flag_bits & 1
                        or member.file_size > LIMITS[name]):
                    raise ValueError(f"{name}: invalid compression, encryption or size")
                seen[name] = member
            missing = LIMITS.keys() - seen.keys()
            if missing:
                raise ValueError(f"{min(missing)}: missing handoff item")
            payloads = {}
            for name, member in seen.items():
                try:
                    payloads[name] = bundle.read(member)
                except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
                    raise ValueError(f"{name}: unreadable ZIP member: {exc}") from exc
    except zipfile.BadZipFile as exc:
        raise ValueError(f"unreadable handoff ZIP: {exc}") from exc
    return payloads


def verify(bundle_path):
    """Verify every packaged byte and reproduce the B10 report in a fresh SQLite database."""
    pack = inventory_archive.read_bounded(Path(bundle_path), PACK_LIMIT)
    payloads = _read_members(pack)
    try:
        manifest = json.loads(payloads[MANIFEST])
    except (ValueError, UnicodeError) as exc:
        raise ValueError(f"{MANIFEST}: invalid JSON") from exc
    names = (*INPUT_ORDER, REPORT)
    if (not isinstance(manifest, dict) or manifest.get("schema_version") != VERSION
            or manifest.get("input_order") != list(INPUT_ORDER)
            or not isinstance(manifest.get("files"), list)
            or len(manifest["files"]) != len(names)):
        raise ValueError(f"{MANIFEST}: invalid version, input order or file list")
    for name, row in zip(names, manifest["files"]):
        if row != _describe(name, payloads[name]):
            raise ValueError(f"{name}: size or digest differs from manifest")
    report, expected = _replay(payloads)
    if payloads[REPORT] != expected:
        raise ValueError(f"{REPORT}: bytes differ from the replayed canonical report")
    if manifest != _manifest(payloads, report):
        raise ValueError(f"{MANIFEST}: metadata differs from restored artifact and report")
    return _receipt(payloads, report, pack)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("create")
    build.add_argument("archive", type=Path)
    build.add_argument("metadata", type=Path)
    build.add_argument("output", type=Path)
    replay = commands.add_parser("verify")
    replay.add_argument("bundle", type=Path)
    args = parser.parse_args(argv)
    try:
        receipt = (create(args.archive, args.metadata, args.output) if args.command == "create"
                   else verify(args.bundle))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"inventory handoff: {exc}\n")
    sys.stdout.buffer.write(_canonical(receipt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
