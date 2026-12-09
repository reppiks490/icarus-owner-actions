"""Build a six-repository operator report from a previously imported Divine artifact.

python -m coordination_fabric.archive_report DATABASE ARTIFACT_ID [--previous ID]
Add --html FILE to also write an offline HTML summary. The JSON report goes to stdout.
"""
import argparse
import contextlib
from datetime import datetime
import hashlib
from html import escape
import io
import json
from pathlib import Path
import sqlite3
import zipfile

from .inventory_archive import MAX_ARCHIVE, REPO, inspect_inventory
from .tasks import federation_section, hub_section, save, status

FOCUS = tuple("reppiks490/" + name for name in (
    "Icarus", "Icarus-engine", "icarus-owner-actions", "divine-providence",
    "icarus-oracle-blackbox", "icarus-context-ledger",
))


def read_snapshot(database, artifact_id):
    with contextlib.closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute(
            "SELECT imports.receipt, blobs.sha256, blobs.zip FROM imports JOIN blobs USING (sha256) "
            "WHERE imports.artifact_id = ? AND length(blobs.zip) <= ?", (artifact_id, MAX_ARCHIVE)
        ).fetchone()
    if row is None:
        raise ValueError(f"artifact {artifact_id} missing or exceeds the archive limit")
    encoded, digest, raw = row
    receipt = json.loads(encoded)
    if (receipt["repository"] != REPO or receipt["artifact_id"] != artifact_id
            or receipt["sha256"] != digest or hashlib.sha256(raw).hexdigest() != digest):
        raise ValueError("archive bytes or receipt disagree with the selected artifact")
    for key, value in inspect_inventory(raw).items():
        if receipt[key] != value:
            raise ValueError(f"receipt no longer matches original {key}")
    with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
        return receipt, json.loads(bundle.read("inventory.json"))


def items_by_key(rows):
    items = {}
    for row in rows:
        key = row["kind"], row["number"]
        if key[0] not in {"Issue", "PR"} or type(key[1]) is not int or key[1] <= 0 or key in items:
            raise ValueError("invalid or duplicate issue or PR identity")
        items[key] = row
    return items


def differences(current, prior):
    changes = []
    for kind, number in sorted(set(current) | set(prior)):
        key = kind, number
        before, after = prior.get(key), current.get(key)
        if before is None:
            change = "entered open set"
        elif after is None:
            change = "left open set"
        elif kind == "PR" and before["headRefOid"] != after["headRefOid"]:
            change = "head changed"
        elif kind == "PR" and before.get("checks") != after.get("checks"):
            change = "checks changed"
        else:
            continue
        changes.append({"kind": kind, "number": number, "change": change,
                        "before_head": before.get("headRefOid") if before else None,
                        "after_head": after.get("headRefOid") if after else None})
    return changes


def report_for(database, artifact_id, previous=None):
    receipt, data = read_snapshot(database, artifact_id)
    prior = None
    if previous is not None:
        _, prior = read_snapshot(database, previous)
        now, then = (datetime.fromisoformat(x["finishedAt"].replace("Z", "+00:00")) for x in (data, prior))
        if now.tzinfo is None or then.tzinfo is None or then >= now:
            raise ValueError("baseline must have an earlier, timezone-aware observation time")
    repositories = {}
    for repo in FOCUS:
        errors = data["errors"]
        if repo in errors or repo not in data["repositories"]:
            repositories[repo] = {"coverage": "unknown", "reason": errors.get(repo, "absent from inventory")}
            continue
        current = items_by_key(data["repositories"][repo])
        prs = [{"number": n, "head": row["headRefOid"], "status": status(row)}
               for (kind, n), row in sorted(current.items()) if kind == "PR"]
        summary = {"coverage": "observed", "open_issues": len(current) - len(prs), "open_prs": prs}
        if prior is not None:
            baseline = prior["repositories"].get(repo)
            summary["changes"] = (differences(current, items_by_key(baseline))
                                  if baseline is not None and repo not in prior["errors"] else None)
        repositories[repo] = summary
    return {"schema_version": "icarus-operator-report-v1",
            "observed_through": data["finishedAt"], "artifact": receipt, "baseline_artifact_id": previous,
            "repositories": repositories, "federation": data.get("federationEvidence"),
            "federation_error": data.get("federationError"), "hub": data.get("hubEvidence"),
            "hub_error": data.get("hubError"), "owner_authority": "unobserved in inventory artifact"}


def html(report):
    safe = lambda value: escape(str(value))
    receipt = report["artifact"]
    source = (f"https://github.com/{REPO}/actions/runs/{int(receipt['run_id'])}/"
              f"artifacts/{int(receipt['artifact_id'])}")
    sections = []
    for repo, info in report["repositories"].items():
        if info["coverage"] == "unknown":
            body = "<p>Coverage unknown. " + safe(info["reason"]) + "</p>"
        else:
            prs = info["open_prs"]
            body = f"<p>{info['open_issues']} open issues, {len(prs)} open pull requests.</p>"
            if prs:
                body += "<ul>" + "".join(f"<li>#{p['number']} {safe(p['status'])} at "
                                         f"<code>{safe(p['head'])}</code></li>" for p in prs) + "</ul>"
            if "changes" in info:
                if info["changes"] is None:
                    body += "<p>Baseline coverage unknown.</p>"
                else:
                    body += f"<p>{len(info['changes'])} observed changes.</p><ul>" + "".join(
                        f"<li>{safe(c['kind'])} #{c['number']} {safe(c['change'])}</li>"
                        for c in info["changes"]) + "</ul>"
        sections.append(f"<section><h2>{safe(repo)}</h2>{body}</section>")
    fed = federation_section({"federationEvidence": report["federation"], "federationError": report["federation_error"]})
    hub = hub_section(report["hub"]) if report["hub"] else ""
    if not hub:
        hub = "<p>Hub evidence unavailable. " + safe(report["hub_error"] or "") + "</p>"
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width,initial-scale=1"><title>ICARUS operator report</title>'
            '<style>body{max-width:68rem;margin:auto;padding:1.2rem;font:1rem/1.5 system-ui}'
            'code{overflow-wrap:anywhere}section{border-top:1px solid #999}</style><main>'
            f'<h1>ICARUS operator report</h1><p>Observed through {safe(report["observed_through"])}. '
            f'<a href="{source}">Source artifact {receipt["artifact_id"]}</a></p>'
            f'<p>Archive SHA-256 <code>{safe(receipt["sha256"])}</code>.</p>'
            f'<p>Owner authority {safe(report["owner_authority"])}.</p>'
            + (fed or "<p>Federation evidence unavailable.</p>") + hub + "".join(sections) + "</main></html>")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("artifact", type=int)
    parser.add_argument("--previous", type=int)
    parser.add_argument("--html", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.html and args.html.exists() and args.html.samefile(args.database):
            raise ValueError("HTML output would replace the input archive")
        report = report_for(args.database, args.artifact, args.previous)
        if args.html:
            save(args.html, html(report))
        print(json.dumps(report, sort_keys=True))
    except (KeyError, ValueError, TypeError, AttributeError, OSError, sqlite3.Error, zipfile.BadZipFile) as exc:
        parser.exit(1, f"archive report: {exc}\n")


if __name__ == "__main__":
    main()
