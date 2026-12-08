"""Build an offline task inventory from read-only GitHub GraphQL queries."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from html import escape
from pathlib import Path

REPOSITORIES = tuple("reppiks490/" + name for name in (
    "Icarus", "Icarus-engine", "icarus-owner-actions", "divine-providence",
    "daedalus-research-os", "aion-parallax-research", "icarus-csv-evidence-lab",
    "icarus-causal-router", "icarus-oracle-blackbox", "icarus-context-ledger",
    "umbra-sovereign-worlds", "ideas-reality",
))
PAGE = "pageInfo { hasNextPage endCursor }"
BASE = "number title url updatedAt"
LINKS = "nodes { url } " + PAGE
ISSUES = f"issues(states:OPEN,first:100,after:$cursor) {{ nodes {{ {BASE} }} {PAGE} }}"
PULLS = f"""pullRequests(states:OPEN,first:50,after:$cursor) {{ nodes {{ {BASE}
    isDraft headRefOid reviewDecision
    commits(last:1) {{ nodes {{ commit {{ oid statusCheckRollup {{ state }} }} }} }}
    closingIssuesReferences(first:100) {{ {LINKS} }}
}} {PAGE} }}"""
MORE_LINKS = f"pullRequest(number:$number) {{ closingIssuesReferences(first:100,after:$cursor) {{ {LINKS} }} }}"


def github(repo, field, cursor=None, number=None):
    owner, name = repo.split("/")
    variables = ["-f", f"owner={owner}", "-f", f"name={name}"]
    signature = "$owner:String!,$name:String!,$cursor:String"
    if cursor is not None:
        variables.extend(["-f", f"cursor={cursor}"])
    if number is not None:
        signature += ",$number:Int!"
        variables.extend(["-F", f"number={number}"])
    query = f"query({signature}) {{ repository(owner:$owner,name:$name) {{ {field} }} }}"
    result = subprocess.run(["gh", "api", "graphql", "-f", "query=" + query, *variables],
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise ValueError(f"GitHub query failed (gh exit {result.returncode})")
    payload = json.loads(result.stdout)
    if payload.get("errors") or not payload.get("data", {}).get("repository"):
        raise ValueError("GitHub returned incomplete repository data")
    return payload["data"]["repository"]


def pages(first, fetch):
    page = first
    seen = set()
    while True:
        if not isinstance(page["nodes"], list):
            raise ValueError("GitHub returned an invalid node list")
        yield from page["nodes"]
        info = page["pageInfo"]
        if info["hasNextPage"] is False:
            return
        cursor = info["endCursor"]
        if info["hasNextPage"] is not True or not cursor or cursor in seen:
            raise ValueError("GitHub pagination did not advance")
        seen.add(cursor)
        page = fetch(cursor)


def collect_repo(repo, read=github):
    def issues(cursor=None):
        return read(repo, ISSUES, cursor)["issues"]

    def pulls(cursor=None):
        return read(repo, PULLS, cursor)["pullRequests"]

    rows = [dict(issue, kind="Issue") for issue in pages(issues(), issues)]
    for pr in pages(pulls(), pulls):
        def links(cursor):
            return read(repo, MORE_LINKS, cursor, pr["number"])["pullRequest"]["closingIssuesReferences"]

        closing = [item["url"] for item in pages(pr["closingIssuesReferences"], links)]
        commits = pr["commits"]["nodes"]
        head = commits[-1]["commit"] if commits else {}
        check = head.get("statusCheckRollup") if head.get("oid") == pr["headRefOid"] else None
        rows.append({**{k: pr[k] for k in ("number", "url", "title", "updatedAt", "headRefOid",
                                            "isDraft", "reviewDecision")},
                     "kind": "PR", "closingIssues": closing, "checks": check["state"] if check else "UNKNOWN"})
    # An item can move while GitHub is paginating. Keep its newest observation.
    unique = {row["url"]: row for row in sorted(rows, key=lambda item: item["updatedAt"])}
    return list(unique.values())


def snapshot(repos, read=github):
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    by_repo, errors, links = {}, {}, {}
    for repo in repos:
        try:
            by_repo[repo] = collect_repo(repo, read)
        except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, KeyError) as exc:
            errors[repo] = str(exc)
            continue
        for row in by_repo[repo]:
            for url in row.get("closingIssues", []):
                links.setdefault(url, set()).add(row["url"])
    for rows in by_repo.values():
        for row in rows:
            if row["kind"] == "Issue":
                row["linkedOpenPRs"] = sorted(links.get(row["url"], []))
    return {"schemaVersion": 1, "startedAt": started,
            "finishedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "repositories": by_repo, "errors": errors}


def status(row):
    if row["kind"] == "Issue":
        return "Linked open PR" if row["linkedOpenPRs"] else "No linked open PR observed"
    return {"SUCCESS": "Checks passed", "FAILURE": "Checks failed", "ERROR": "Checks failed",
            "PENDING": "Checks pending", "EXPECTED": "Checks pending"}.get(row["checks"], "Checks unknown")


def link(url, label):
    if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/(?:issues|pull)/[0-9]+", url):
        return escape(label)
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def html_report(report):
    rows = [(repo, row) for repo, items in report["repositories"].items() for row in items]
    repos = sorted({*report["repositories"], *report["errors"]})
    issue_count = sum(row["kind"] == "Issue" for _, row in rows)
    failed_count = sum(status(row) == "Checks failed" for _, row in rows)
    def options(items):
        return "".join(f"<option>{escape(i)}</option>" for i in sorted(items))
    body = []
    for repo, row in sorted(rows, key=lambda pair: pair[1]["updatedAt"], reverse=True):
        name = repo.split("/")[1]
        state = status(row)
        tag = "Draft PR" if row.get("isDraft") else row["kind"]
        related = row.get("closingIssues", []) if row["kind"] == "PR" else row["linkedOpenPRs"]
        refs = " ".join(link(url, url.split("/")[-3] + " #" + url.split("/")[-1]) for url in related)
        body.append(f'<tr data-repo="{escape(repo)}" data-state="{state}" data-kind="{row["kind"]}">'
                    f'<td>{escape(name)}<small>{tag} #{int(row["number"])}</small></td>'
                    f'<td>{link(row["url"], row["title"])}<small>{refs}</small></td>'
                    f'<td>{state}</td><td>{escape(row["updatedAt"][:10])}</td></tr>')
    errors = "".join(f"<li>{escape(r)} — {escape(e)}</li>" for r, e in report["errors"].items())
    coverage = f'<aside>Incomplete repository reads<ul>{errors}</ul></aside>' if errors else ""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Icarus task inventory</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f7f5;color:#172824;font:16px/1.5 'IBM Plex Sans',Arial,sans-serif}}
main{{max-width:1200px;margin:auto;padding:clamp(18px,4vw,60px)}}header{{border-top:5px solid #206451}}
h1{{font:clamp(36px,6vw,62px)/1.1 Georgia,serif;margin:22px 0 10px}}p{{margin:4px 0 18px}}
.cards,nav{{display:flex;flex-wrap:wrap;gap:12px;margin:24px 0}}.cards div{{flex:1;min-width:130px;background:#e5ece7;padding:14px 20px}}
strong{{display:block;font:32px Georgia,serif}}label{{display:grid;gap:3px;font-size:13px}}input,select{{border:1px solid #899e94;border-radius:4px;padding:9px;background:white;color:inherit;max-width:100%}}
section{{overflow:auto}}table{{width:100%;border-collapse:collapse;text-align:left;font-size:15px}}th,td{{padding:12px 8px;border-bottom:1px solid #c8d3cb;vertical-align:top}}th{{color:#315d4c}}a{{color:#0d5947}}small{{display:block;color:#52625a}}aside{{background:#fff1cf;padding:12px}} #count{{font-variant-numeric:tabular-nums}}
</style><main><header><h1>Icarus task inventory</h1><p>Observed through {escape(report['finishedAt'])}. Links open the source on GitHub.</p></header>
<div class="cards"><div><strong>{len(report['repositories'])}/{len(repos)}</strong>Repositories read</div><div><strong>{issue_count}</strong>Open issues</div><div><strong>{len(rows)-issue_count}</strong>Open PRs</div><div><strong>{failed_count}</strong>PRs with failing checks</div></div>
{coverage}<nav aria-label="Filter tasks"><label>Search<input id="q" type="search"></label><label>Repository<select id="repo"><option value="">All repositories</option>{options(repos)}</select></label>
<label>Type<select id="kind"><option value="">All types</option><option>Issue</option><option>PR</option></select></label><label>Status<select id="state"><option value="">All statuses</option>{options(set(status(r) for _,r in rows))}</select></label></nav>
<p id="count" aria-live="polite">{len(rows)} results</p><section><table><thead><tr><th>Repository</th><th>Task and related work</th><th>Status</th><th>Updated (UTC)</th></tr></thead><tbody>{''.join(body)}</tbody></table></section>
<p>Issue links come from GitHub closing references on open PRs in the selected repositories. PR checks describe the observed head commit. A passing check does not establish merge approval.</p></main>
<script>
const get=id=>document.getElementById(id);
function filter(){{let count=0;const query=get('q').value.trim().toLowerCase();for(const r of document.querySelectorAll('tbody tr')){{r.hidden=!(['repo','kind','state'].every(k=>!get(k).value||get(k).value===r.dataset[k])&&r.textContent.toLowerCase().includes(query));if(!r.hidden)count++;}}get('count').textContent=count+' results';}}
document.querySelector('nav').addEventListener('input',filter);
</script></html>"""


def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(content)
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="append", help="OWNER/REPO (repeat to replace the default list)")
    parser.add_argument("--json", type=Path, help="write JSON here (default: stdout)")
    parser.add_argument("--html", type=Path, help="also write a searchable offline HTML report")
    args = parser.parse_args(argv)
    repos = list(dict.fromkeys(args.repo or REPOSITORIES))
    if any(not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", r) for r in repos):
        parser.error("expected OWNER/REPO")
    if args.html and args.json and args.html.resolve() == args.json.resolve():
        parser.error("HTML and JSON need separate output paths")
    report = snapshot(repos)
    data = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.json:
        save(args.json, data)
    else:
        sys.stdout.write(data)
    if args.html:
        save(args.html, html_report(report))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
