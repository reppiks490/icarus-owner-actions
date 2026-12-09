"""Rehearse an archived Divine inventory through the native Icarus II HTTP workbench."""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
from importlib.metadata import PackageNotFoundError, distribution
import io
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import zipfile


CORE_REVISION = "792bc0281b8aa6dbc94b0d7b2039edf70b7de393"
CHECK_PATH = "/icarus-ii/operator-checks"
LOOPBACK = "127.0.0.1"


def _write_json(path, data):
    path.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")), encoding="utf-8")


def _expect_status(response, status, scenario):
    if response[0] != status:
        raise ValueError(f"{scenario}: expected HTTP {status}, received {response[0]}")
    return response[1]


def _request(port, path, token=None, body=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    method = "GET"
    if body is not None:
        headers["Content-Type"] = "application/json"
        method = "POST"
    with closing(HTTPConnection(LOOPBACK, port, timeout=5)) as connection:
        connection.request(method, path, None if body is None else json.dumps(body), headers)
        with connection.getresponse() as response:
            limit = 2 * 1024 * 1024
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError("native workbench exceeded the rehearsal response budget")
            return response.status, data


def _native_checks(server, report_file, owner, catalog):
    port = server.server_port
    page = _expect_status(_request(port, "/icarus-ii"), 200, "public catalog")
    marker = b'type="application/json">'
    if marker not in page:
        raise ValueError("native catalog page has no embedded manifest")
    embedded = json.loads(page.split(marker, 1)[1].split(b"</script>", 1)[0])
    if embedded != catalog:
        raise ValueError("native catalog differs from the pinned source catalog")

    _expect_status(_request(port, CHECK_PATH), 401, "anonymous access")
    viewer = _expect_status(_request(port, "/admin/access/add", owner, {"label": "offline-viewer"}),
                            201, "isolated viewer enrollment")
    viewer_token = json.loads(viewer)["user"]["token"]
    _expect_status(_request(port, CHECK_PATH, viewer_token), 403, "viewer access")
    payload = _expect_status(_request(port, CHECK_PATH, owner), 200, "archived owner evidence")
    checks = json.loads(payload)["checks"]
    refs = {row["id"]: row["verification_ref"] for row in catalog["builds"] if "verification_ref" in row}
    if ({row["build"]: row["reference"] for row in checks} != refs or len(checks) != len(refs)
            or any(set(row) != {"build", "reference", "result", "observed_through"} for row in checks)):
        raise ValueError("native owner projection differs from the bounded catalog contract")
    if owner.encode() in payload or viewer_token.encode() in payload:
        raise ValueError("native workbench exposed a local test identity")

    build, ref = next(iter(refs.items()))
    fixture_row = {"number": ref["number"], "head": ref["head"], "status": "Checks passed"}
    fixture = {"observed_through": "2026-12-09T05:00:00Z", "repositories": {
        ref["repository"]: {"coverage": "observed", "open_prs": [fixture_row]},
    }}
    for head, expected in ((ref["head"], "Checks passed"), ("f" * 40, "Report references a different PR head")):
        fixture_row["head"] = head
        _write_json(report_file, fixture)
        evidence = _expect_status(_request(port, CHECK_PATH, owner), 200, "revision-specific projection")
        observations = {row["build"]: row["result"] for row in json.loads(evidence)["checks"]}
        if observations[build] != expected:
            raise ValueError("native workbench did not enforce the pinned PR revision")
    report_file.unlink()
    _expect_status(_request(port, CHECK_PATH, owner), 503, "missing report")
    report_file.write_text("{", encoding="utf-8")
    _expect_status(_request(port, CHECK_PATH, owner), 503, "malformed report")
    if _expect_status(_request(port, "/icarus-ii"), 200, "catalog with malformed report") != page:
        raise ValueError("invalid owner evidence changed public workbench bytes")

    return {
        "catalog_sha256": hashlib.sha256(page).hexdigest(),
        "owner_projection_sha256": hashlib.sha256(payload).hexdigest(),
        "checks_count": len(checks),
        "http": {"public": 200, "anonymous": 401, "viewer": 403, "owner": 200, "missing": 503, "malformed": 503},
        "revision_binding": {"exact": "observed", "changed": "ineligible"},
    }


def _loopback_probe(source, report_file):
    # This process contains only staged source, an isolated state root and a loopback server.
    from unittest.mock import patch

    class LoopbackSocket(socket.socket):
        def connect(self, address):
            if address[0] != LOOPBACK:
                raise OSError("rehearsal only permits IPv4 loopback connections")
            return super().connect(address)

    resolve = socket.getaddrinfo

    def resolve_loopback(host, *args, **kwargs):
        if host != LOOPBACK:
            raise OSError("rehearsal does not resolve external hosts")
        return resolve(host, *args, **kwargs)

    sys.path.insert(0, str(source))
    os.environ.update({"ICARUS_FEED": "file", "ICARUS_II_OPERATOR_REPORT": str(report_file)})
    with patch.object(socket, "socket", LoopbackSocket), patch.object(socket, "getaddrinfo", resolve_loopback):
        from icarus_engine.icarus_ii import load_catalog
        from icarus_engine.runtime import Journal, Portfolio
        from icarus_engine.server import serve

        owner = secrets.token_urlsafe(32)
        with closing(Journal(":memory:")) as journal:
            server = serve(Portfolio(journal, str(report_file.parent)), 0, token=owner, start=False)
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
            thread.start()
            try:
                return _native_checks(server, report_file, owner, load_catalog())
            finally:
                server.shutdown()
                thread.join()
                server.server_close()


def _stage_core(checkout, destination):
    offline = {**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1"}
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(checkout), "archive", "--format=zip", CORE_REVISION, "icarus_engine"],
        capture_output=True, timeout=30, env=offline,
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()[:512]
        raise ValueError(f"pinned Icarus source could not be staged offline: {detail}")
    # Git's immutable revision is verified by Git when the archive is produced.
    # Refuse symlinks and anything outside the expected package before extracting.
    with zipfile.ZipFile(io.BytesIO(result.stdout)) as archive:
        for entry in archive.infolist():
            parts = Path(entry.filename).parts
            if (not parts or parts[0] != "icarus_engine" or ".." in parts
                    or stat.S_ISLNK(entry.external_attr >> 16)):
                raise ValueError("pinned Icarus source archive has an unexpected path")
        archive.extractall(destination)


def _native_receipt(archive_path, metadata_path, checkout, pin):
    from . import archive_report, inventory_archive

    with tempfile.TemporaryDirectory(prefix="icarus-native-rehearsal-") as directory:
        root = Path(directory)
        raw = inventory_archive.read_bounded(archive_path, inventory_archive.MAX_ARCHIVE)
        metadata = inventory_archive.read_bounded(metadata_path, 1024 * 1024)
        if inventory_archive.identity(json.loads(metadata), raw) != pin:
            raise ValueError("source differs from the pinned artifact identity")
        staged_archive, staged_metadata = root / "source.zip", root / "artifact.json"
        staged_archive.write_bytes(raw)
        staged_metadata.write_bytes(metadata)
        database, report_file = root / "archive.sqlite", root / "operator.json"
        imported = inventory_archive.import_archive(staged_archive, staged_metadata, database)
        report = archive_report.report_for(database, pin["artifact_id"])
        if report["artifact"] != imported:
            raise ValueError("operator report carries a different import receipt")
        _write_json(report_file, report)
        source = root / "source"
        _stage_core(checkout, source)
        env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "WINDIR") if key in os.environ}
        for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_STATE_HOME", "TEMP", "TMP"):
            env[key] = str(root)
        # Windows Python needs the IANA files supplied by the existing Core dependency.
        # Expose only those files to the child; its site packages remain disabled.
        try:
            tzfiles = Path(distribution("tzdata").locate_file("tzdata/zoneinfo"))
        except PackageNotFoundError:
            tzfiles = None
        if tzfiles is not None and tzfiles.is_dir():
            env["PYTHONTZPATH"] = str(tzfiles.resolve())
        run = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(Path(__file__).resolve()), "--probe", str(source), str(report_file)],
            cwd=root, env=env, capture_output=True, timeout=45,
        )
        if run.returncode:
            diagnostic = run.stderr.decode("utf-8", errors="replace").strip().splitlines()[-8:]
            detail = "\n".join(diagnostic)[-1200:].replace(str(root), "<temporary rehearsal>")
            raise ValueError(f"native HTTP probe exited {run.returncode}: {detail}")
        return {"schema_version": "icarus-native-inventory-rehearsal-v1", "core_revision": CORE_REVISION,
                "artifact": imported, "observed_through": report["observed_through"], "native": json.loads(run.stdout)}


def main(argv=None):
    from .inventory_rehearsal import PIN

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("--icarus-root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = _native_receipt(args.archive, args.metadata, args.icarus_root, PIN)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        parser.exit(1, f"native rehearsal failed: {exc}\n")
    sys.stdout.buffer.write(json.dumps(result, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--probe":
        print(json.dumps(_loopback_probe(Path(sys.argv[2]), Path(sys.argv[3])), sort_keys=True))
    else:
        raise SystemExit(main())
