"""Route changed paths across the offline inventory chain and verify its report boundary.

python -m coordination_fabric.inventory_impact --repo reppiks490/Icarus icarus_engine/icarus_ii.py
python -m coordination_fabric.inventory_impact --report report.json
A path outside this explicit map selects every inventory-chain gate. Production
workflow pins are updated separately; a proposed Owner change does not by itself
update Divine's deployed reader or the dashboard's deployed code.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re

from .archive_report import FOCUS
from .inventory_archive import REPO, positive_id

OWNER = "reppiks490/icarus-owner-actions"
CORE = "reppiks490/Icarus"
ENGINE = "reppiks490/Icarus-engine"
GATES = ("archive", "ledger", "report", "dashboard")
EDGES = {"archive": ("ledger",), "ledger": ("report",), "report": ("dashboard",), "dashboard": ()}
PATHS = {
    REPO: {".github/workflows/icarus-task-inventory.yml": "archive",
           ".github/workflows/icarus-observatory.yml": "archive"},
    ENGINE: {"automation_intelligence/cl_lab/federation_health.json": "archive",
             "cl_lab/watch.py": "archive", "cl_lab/heartbeat_delivery.py": "archive"},
    OWNER: {"coordination_fabric/tasks.py": "archive",
            "coordination_fabric/inventory_archive.py": "ledger",
            "tests/test_inventory_archive.py": "ledger",
            "coordination_fabric/archive_report.py": "report",
            "tests/test_archive_report.py": "report",
            "coordination_fabric/inventory_rehearsal.py": "archive",
            "tests/test_inventory_rehearsal.py": "archive",
            ".github/workflows/inventory-rehearsal.yml": "archive"},
    CORE: {"icarus_engine/icarus_ii.py": "dashboard", "icarus_engine/icarus-ii.html": "dashboard",
           "icarus_engine/server.py": "dashboard", "tests_engine/test_icarus_ii_http.py": "dashboard"},
}


def impact(repo, paths):
    known = PATHS.get(repo, {})
    paths = sorted(set(paths))
    unmapped = [p for p in paths if p not in known]
    full = bool(unmapped) or not paths
    selected = set(GATES) if full else {known[p] for p in paths}
    for gate in GATES:
        if gate in selected:
            selected.update(EDGES[gate])
    return {"schema_version": "icarus-inventory-impact-v1", "repository": repo,
            "mapped": {p: known[p] for p in paths if p in known}, "unmapped": unmapped,
            "selection": "full" if full else "downstream",
            "gates": [g for g in GATES if g in selected]}


def check_report(report, expected_artifact_id=None, expected_receipt=None):
    """Check a newly produced report and optionally bind it to the importer's receipt.

    Historical unversioned JSON remains readable by existing consumers. The
    premerge gate deliberately validates the newly produced versioned boundary.
    """
    if not isinstance(report, dict) or report.get("schema_version") != "icarus-operator-report-v1":
        raise ValueError("unsupported or missing operator report schema")
    receipt = report.get("artifact")
    if not isinstance(receipt, dict) or receipt.get("repository") != REPO:
        raise ValueError("missing or foreign inventory artifact")
    for key in ("artifact_id", "run_id", "attempt"):
        positive_id(receipt.get(key))
    for key, length in (("run_head", 40), ("sha256", 64)):
        value = receipt.get(key)
        if not isinstance(value, str) or not re.fullmatch(rf"[a-f0-9]{{{length}}}", value):
            raise ValueError(f"invalid artifact {key}")
    if expected_artifact_id is not None and receipt["artifact_id"] != positive_id(expected_artifact_id):
        raise ValueError("wrong selected artifact")
    if expected_receipt is not None and receipt != expected_receipt:
        raise ValueError("artifact provenance differs from the verified import receipt")
    observed = report.get("observed_through")
    if not isinstance(observed, str) or datetime.fromisoformat(observed.replace("Z", "+00:00")).tzinfo is None:
        raise ValueError("missing or naive observation timestamp")
    repos = report.get("repositories")
    if not isinstance(repos, dict) or not set(FOCUS).issubset(repos):
        raise ValueError("missing focus repository coverage")
    for repo in FOCUS:
        row = repos[repo]
        if not isinstance(row, dict):
            raise ValueError("invalid coverage row")
        if row.get("coverage") == "unknown":
            if not isinstance(row.get("reason"), str) or not row["reason"] or "open_prs" in row or "open_issues" in row:
                raise ValueError("unknown coverage requires a reason and no counts")
            continue
        if (row.get("coverage") != "observed" or type(row.get("open_issues")) is not int
                or row["open_issues"] < 0 or not isinstance(row.get("open_prs"), list)):
            raise ValueError("invalid observed coverage")
        seen = set()
        for pr in row["open_prs"]:
            if not isinstance(pr, dict):
                raise ValueError("invalid PR observation")
            number = positive_id(pr.get("number"))
            if number in seen or not isinstance(pr.get("head"), str) or not re.fullmatch(r"[a-f0-9]{40}", pr["head"]):
                raise ValueError("invalid or duplicate PR identity")
            if pr.get("status") not in ("Checks passed", "Checks failed", "Checks pending", "Checks unknown"):
                raise ValueError("unrecognized dashboard check status")
            seen.add(number)
    return {"schema_version": report["schema_version"], "artifact_id": receipt["artifact_id"],
            "sha256": receipt["sha256"], "observed_through": observed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--repo")
    mode.add_argument("--report", type=Path)
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args()
    try:
        if args.report:
            if args.paths:
                parser.error("paths are only accepted with --repo")
            with args.report.open("rb") as stream:
                raw = stream.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError("report exceeds dashboard size limit")
            value = check_report(json.loads(raw))
        else:
            value = impact(args.repo, args.paths)
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(1, f"inventory contract: {exc}\n")
    print(json.dumps(value, sort_keys=True))


if __name__ == "__main__":
    main()
