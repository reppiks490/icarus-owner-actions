"""Deterministic, file-backed coordination fabric for ICARUS agent sessions.

The fabric is intentionally stdlib-only and treats coordination records as data.
It never imports or executes code referenced by records.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any


SESSION_SCHEMA = "icarus-coordination-session-v2"
EVENT_SCHEMA = "icarus-coordination-event-v2"
SUMMARY_SCHEMA = "icarus-coordination-summary-v2"
OWNER_SCHEMA = "icarus-coordination-owner-status-v1"
EVIDENCE_SCHEMA = "icarus-evidence-ledger-v1"
EVENT_TYPES = {
    "START", "PLAN", "CLAIM", "HEARTBEAT", "WAITING", "UPDATE", "BLOCKED",
    "HANDOFF", "RELEASE", "COMPLETE", "CANCELLED", "NOTE",
}
TERMINAL_TYPES = {"COMPLETE", "CANCELLED"}
# Summary results that mean the session is over. `blocked` is deliberately absent:
# a blocked session did not finish, so it must not project as terminal.
TERMINAL_RESULTS = {"complete", "cancelled"}
# How far ahead of the validating clock a record may be dated. Clock skew between
# a worker host and GitHub is real and routinely a few seconds, so this is not
# zero; it is the same five minutes the board gate already allows its own
# generated_at_utc (`check.py`, _FUTURE_TOLERANCE), so the fabric has one answer
# for "the future" rather than two. Anything beyond it is not skew: it is a stamp
# that makes every age computed from the record negative, which reads as fresher
# than the record is and hides real staleness instead of reporting it.
CLOCK_SKEW_TOLERANCE = timedelta(minutes=5)
SESSION_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
REPO_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
CLAIM_ID_RE = re.compile(r"[A-Z][A-Z0-9]*-\d{2,}\Z")
LEDGER_REF_RE = re.compile(
    r"ledger:(coordination/evidence/[A-Za-z0-9._-]+\.json)#"
    r"([A-Z][A-Z0-9]*)-(\d{2,})(?:\.\.([A-Z][A-Z0-9]*)-(\d{2,}))?\Z"
)


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON record: {path}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"record must be an object: {path}")
    return value


def _stamp(value: str, field: str = "timestamp") -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp must be a non-empty ISO-8601 string")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid timestamp: {value}") from exc
    if dt.tzinfo is None:
        raise ValueError(f"timestamp must include timezone: {value}")
    utc = dt.astimezone(timezone.utc)
    # Every validated timestamp shares this parser, so the clock bound is
    # enforced here once instead of at each field that happens to remember it.
    ahead = utc - datetime.now(timezone.utc)
    if ahead > CLOCK_SKEW_TOLERANCE:
        raise ValueError(
            f"{field} {value} is {ahead} ahead of the validating clock "
            f"(tolerance {CLOCK_SKEW_TOLERANCE})"
        )
    return utc


def _safe_session_id(value: Any) -> str:
    if not isinstance(value, str) or not SESSION_ID_RE.fullmatch(value):
        raise ValueError(f"unsafe session_id: {value!r}")
    return value


def _safe_repo(value: Any) -> str:
    if not isinstance(value, str) or not REPO_RE.fullmatch(value):
        raise ValueError(f"unsafe repository name: {value!r}")
    return value


def _safe_path(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("coordination path must be a non-empty string")
    raw = value.strip().replace("\\", "/")
    p = PurePosixPath(raw)
    if p.is_absolute() or ".." in p.parts or raw.startswith("~") or ":" in p.parts[0]:
        raise ValueError(f"unsafe coordination path: {value!r}")
    if any(part in {"", "."} for part in p.parts):
        raise ValueError(f"unsafe coordination path: {value!r}")
    return str(p)


def _string_list(value: Any, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError(f"{field} must be a list of strings")
    return list(value)


def _legacy_event_summary(doc: dict[str, Any]) -> str:
    for key in (
        "task", "owner_request", "owner_priority", "state", "reason",
        "stopping_point", "owner_direction", "finding", "next_action", "pending",
    ):
        value = doc.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, (dict, list)) and value:
            return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    findings = doc.get("findings")
    if isinstance(findings, list) and findings:
        return f"Legacy {doc.get('type', 'NOTE')} record with {len(findings)} findings"
    return f"Legacy {doc.get('type', 'NOTE')} record {doc.get('event_id', 'without an event id')}"


def _normalize_evidence(value: Any) -> Any:
    """Convert older structured evidence into stable strings without data loss."""
    if isinstance(value, dict):
        return [
            f"{key}={json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(',', ':'))}"
            for key, item in sorted(value.items())
        ]
    if isinstance(value, list) and any(not isinstance(item, str) for item in value):
        return [
            item if isinstance(item, str) else json.dumps(
                item, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            )
            for item in value
        ]
    return value


def _normalize_event(doc: dict[str, Any], path: Path | None = None) -> dict[str, Any]:
    """Map immutable pre-canonical event dialects to canonical keys in memory."""
    doc = dict(doc)
    legacy_icarus2 = doc.get("schema_version") is None and (
        ("worker_id" in doc and ("date" in doc or "at_utc" in doc))
        or ("owner_priority" in doc and "state" in doc)
    )
    legacy_dialect = "event_type" in doc or "created_at_utc" in doc or legacy_icarus2
    legacy_phase_missing = "phase" not in doc
    aliases = {
        "type": "event_type",
        "at_utc": "created_at_utc",
        "cooperates_with": "collaborators",
    }
    for canonical, legacy in aliases.items():
        if canonical in doc and legacy in doc and doc[canonical] != doc[legacy]:
            raise ValueError(f"conflicting event fields: {canonical} and {legacy}")
        if canonical not in doc and legacy in doc:
            doc[canonical] = doc[legacy]
    if legacy_icarus2:
        doc["schema_version"] = EVENT_SCHEMA
        if "at_utc" not in doc and isinstance(doc.get("date"), str):
            stamp = doc["date"].strip()
            doc["at_utc"] = f"{stamp}T00:00:00Z" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", stamp) else stamp
        if "event_id" not in doc:
            if path is not None:
                doc["event_id"] = path.stem
            elif isinstance(doc.get("session_id"), str) and isinstance(doc.get("at_utc"), str):
                doc["event_id"] = f"legacy-{doc['session_id']}-{doc['at_utc']}"
        if "type" not in doc and "owner_priority" in doc and "state" in doc:
            # A waiting handoff without a type must not become a claim or
            # completion; NOTE is the inert canonical representation.
            doc["type"] = "NOTE"
        if "summary" not in doc:
            doc["summary"] = _legacy_event_summary(doc)
    elif "summary" not in doc and any(
        key in doc for key in ("findings", "finding", "stopping_point", "owner_direction")
    ):
        # Some immutable v2 records stored structured findings instead of the
        # required one-line summary. Keep the source unchanged and derive a
        # compact summary from those already-recorded fields.
        doc["summary"] = _legacy_event_summary(doc)

    doc["evidence"] = _normalize_evidence(doc.get("evidence", []))
    if "phase" not in doc and (legacy_dialect or "status" in doc):
        doc["phase"] = "legacy"
    doc.setdefault("paths", [])
    targets = doc.get("targets")
    repos = doc.get("repos")
    if isinstance(targets, list) and targets and all(isinstance(item, str) for item in targets):
        qualified: list[dict[str, str]] = []
        inferred_repos: list[str] = []
        for item in targets:
            repo_prefix, separator, target_path = item.partition(":")
            if separator and REPO_RE.fullmatch(repo_prefix):
                repo = repo_prefix
                target_path = target_path
            elif isinstance(repos, list) and len(repos) == 1:
                repo = repos[0]
                target_path = item
            else:
                qualified = []
                break
            inferred_repos.append(repo)
            qualified.append({"repo": repo, "path": target_path})
        if qualified:
            if not isinstance(repos, list) or not repos:
                doc["repos"] = list(dict.fromkeys(inferred_repos))
                repos = doc["repos"]
            doc["targets"] = qualified
            targets = qualified
    if (isinstance(targets, list) and targets and all(isinstance(item, str) for item in targets)
            and isinstance(repos, list)):
        qualified: list[dict[str, str]] = []
        if len(repos) == 1:
            qualified = [{"repo": repos[0], "path": item} for item in targets]
        elif doc.get("status") == "superseded" and legacy_phase_missing:
            # A superseded 2026-10-16 producer wrote cross-repository paths
            # without repo qualifiers. Its coordination/ paths identify the
            # owner-actions bus; when one repo remains, the other paths belong
            # to that declared repo. No general multi-repo guessing is allowed.
            bus_repo = "reppiks490/icarus-owner-actions"
            for item in targets:
                other_repos = [candidate for candidate in repos if candidate != bus_repo]
                repo = bus_repo if item.startswith("coordination/") and bus_repo in repos else None
                if repo is None and len(other_repos) == 1:
                    repo = other_repos[0]
                if repo is None:
                    qualified = []
                    break
                qualified.append({"repo": repo, "path": item})
        if qualified:
            doc["targets"] = qualified
            targets = qualified
    if legacy_dialect and not doc.get("repos") and isinstance(targets, list):
        doc["repos"] = list(dict.fromkeys(
            item.get("repo") for item in targets if isinstance(item, dict) and isinstance(item.get("repo"), str)
        ))
    if legacy_icarus2 and isinstance(targets, list) and targets and all(isinstance(item, dict) for item in targets):
        target_repos = [item.get("repo") for item in targets if isinstance(item.get("repo"), str)]
        if target_repos and not doc.get("repos"):
            doc["repos"] = list(dict.fromkeys(target_repos))
    return doc


def _validate_session(doc: dict[str, Any], path: Path) -> dict[str, Any]:
    if doc.get("schema_version") != SESSION_SCHEMA:
        raise ValueError(f"unsupported session schema: {path}")
    sid = _safe_session_id(doc.get("session_id"))
    if path.stem != sid:
        raise ValueError(f"session filename/id mismatch: {path}")
    _stamp(doc.get("started_at_utc"), "started_at_utc")
    stale = doc.get("stale_after_minutes")
    if not isinstance(stale, int) or stale < 1 or stale > 10080:
        raise ValueError(f"invalid stale_after_minutes: {path}")
    for key in ("actor", "model_family", "goal", "branch"):
        if not isinstance(doc.get(key), str) or not doc[key].strip():
            raise ValueError(f"session {key} must be non-empty: {path}")
    _safe_repo(doc.get("home_repo"))
    _string_list(doc.get("capabilities", []), "capabilities")
    _string_list(doc.get("initial_dependencies", []), "initial_dependencies")
    return doc


def _validate_targets(value: Any, repos: list[str], path: Path) -> list[dict[str, str]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"targets must be a list: {path}")
    out: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {"repo", "path"}:
            raise ValueError(f"each target requires exactly repo/path: {path}")
        repo = _safe_repo(item["repo"])
        if repo not in repos:
            raise ValueError(f"target repo not declared in repos: {path}")
        out.append({"repo": repo, "path": _safe_path(item["path"])})
    return out


def _validate_event(doc: dict[str, Any], path: Path, sessions: set[str]) -> dict[str, Any]:
    doc = _normalize_event(doc, path)
    if doc.get("schema_version") != EVENT_SCHEMA:
        raise ValueError(f"unsupported event schema: {path}")
    sid = _safe_session_id(doc.get("session_id"))
    if sid not in sessions:
        raise ValueError(f"event references unknown session {sid}: {path}")
    kind = doc.get("type")
    if kind not in EVENT_TYPES:
        raise ValueError(f"unknown event type {kind!r}: {path}")
    at_utc = _stamp(doc.get("at_utc"), "at_utc")
    ahead = at_utc - datetime.now(timezone.utc)
    if ahead > CLOCK_SKEW_TOLERANCE:
        raise ValueError(
            f"at_utc {doc['at_utc']} is {ahead} ahead of the validating clock "
            f"(tolerance {CLOCK_SKEW_TOLERANCE}): {path}"
        )
    if not isinstance(doc.get("event_id"), str) or not doc["event_id"].strip():
        raise ValueError(f"missing event_id: {path}")
    if not isinstance(doc.get("phase"), str) or not doc["phase"].strip():
        raise ValueError(f"missing phase: {path}")
    if not isinstance(doc.get("summary"), str) or not doc["summary"].strip():
        raise ValueError(f"missing summary: {path}")

    repos = _string_list(doc.get("repos", []), "repos")
    repos = [_safe_repo(repo) for repo in repos]
    if len(set(repos)) != len(repos):
        raise ValueError(f"duplicate repositories: {path}")
    doc["repos"] = repos
    for key in ("dependencies", "evidence", "cooperates_with"):
        _string_list(doc.get(key, []), key)

    paths = doc.get("paths", [])
    if not isinstance(paths, list):
        raise ValueError(f"paths must be a list: {path}")
    doc["paths"] = [_safe_path(item) for item in paths]
    targets = _validate_targets(doc.get("targets"), repos, path)
    if doc["paths"] and len(repos) != 1 and not targets:
        raise ValueError(f"unqualified paths require exactly one repo: {path}")
    if doc["paths"] and targets:
        # Some immutable bus records contain both legacy paths and precise
        # repo-qualified targets. Targets are authoritative whenever present.
        pass
    elif doc["paths"]:
        targets = [{"repo": repos[0], "path": item} for item in doc["paths"]]
    doc["targets"] = targets

    mode = doc.get("coordination_mode", "independent")
    # Accept the natural-language spelling already present in immutable bus
    # records while compiling it to the canonical enum used by projections.
    if mode == "cooperative":
        mode = "cooperate"
        doc["coordination_mode"] = mode
    if mode not in {"independent", "cooperate"}:
        raise ValueError(f"invalid coordination_mode: {path}")
    return doc


def _validate_summary(doc: dict[str, Any], path: Path, sessions: set[str]) -> dict[str, Any]:
    doc = dict(doc)
    if ("completed_at_utc" in doc and "finished_at_utc" in doc
            and doc["completed_at_utc"] != doc["finished_at_utc"]):
        raise ValueError(f"conflicting summary fields: completed_at_utc and finished_at_utc: {path}")
    if doc.get("status") == "superseded" and "result" in doc and doc["result"] != "cancelled":
        raise ValueError(f"conflicting summary fields: status and result: {path}")
    if "completed_at_utc" not in doc and "finished_at_utc" in doc:
        doc["completed_at_utc"] = doc["finished_at_utc"]
    if "result" not in doc and doc.get("status") == "superseded":
        doc["result"] = "cancelled"
    if doc.get("schema_version") != SUMMARY_SCHEMA:
        raise ValueError(f"unsupported summary schema: {path}")
    sid = _safe_session_id(doc.get("session_id"))
    if sid not in sessions or path.stem != sid:
        raise ValueError(f"invalid summary session: {path}")
    _stamp(doc.get("completed_at_utc"), "completed_at_utc")
    if doc.get("result") not in {"complete", "cancelled", "blocked"}:
        raise ValueError(f"invalid summary result: {path}")
    _string_list(doc.get("evidence", []), "evidence")
    return doc


def _validate_evidence(root: Path, summaries: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Validate the optional canonical evidence ledger and summary references."""
    evidence_dir = root / "coordination" / "evidence"
    claims: dict[str, dict[str, Any]] = {}
    if not evidence_dir.exists():
        return claims
    for path in sorted(evidence_dir.glob("*.json")):
        doc = _load(path)
        if doc.get("schema_version") != EVIDENCE_SCHEMA:
            raise ValueError(f"unsupported evidence schema: {path}")
        items = doc.get("claims")
        if not isinstance(items, list) or not items:
            raise ValueError(f"evidence claims must be a non-empty list: {path}")
        for claim in items:
            if not isinstance(claim, dict):
                raise ValueError(f"evidence claim must be an object: {path}")
            cid = claim.get("claim_id")
            if not isinstance(cid, str) or not CLAIM_ID_RE.fullmatch(cid):
                raise ValueError(f"invalid claim_id: {cid!r}: {path}")
            if cid in claims:
                raise ValueError(f"duplicate claim_id: {cid}")
            for field in ("statement", "repo", "ref", "observed_at", "source"):
                if not isinstance(claim.get(field), str) or not claim[field].strip():
                    raise ValueError(f"claim {cid} missing {field}: {path}")
            _safe_repo(claim["repo"])
            _stamp(claim["observed_at"], f"claim {cid} observed_at")
            if claim["source"] not in {"github", "local"}:
                raise ValueError(f"claim {cid} source must be github or local: {path}")
            if not isinstance(claim.get("snapshot"), bool):
                raise ValueError(f"claim {cid} snapshot must be boolean: {path}")
            claims[cid] = claim
    for sid, summary in summaries.items():
        for item in summary.get("evidence", []):
            match = LEDGER_REF_RE.fullmatch(item)
            if not match:
                continue
            rel, prefix, start, end_prefix, end = match.groups()
            if end_prefix is not None and end_prefix != prefix:
                raise ValueError(f"summary {sid} has a mixed evidence range: {item}")
            if not (root / rel).exists():
                raise ValueError(f"summary {sid} references missing evidence file: {rel}")
            low, high = int(start), int(end or start)
            if high < low:
                raise ValueError(f"summary {sid} has a reversed evidence range: {item}")
            for number in range(low, high + 1):
                cid = f"{prefix}-{number:02d}"
                if cid not in claims:
                    raise ValueError(f"summary {sid} references unknown claim: {cid}")
    return claims


def validate_tree(root: Path | str) -> dict[str, Any]:
    root = Path(root)
    sessions_dir = root / "coordination" / "sessions"
    events_dir = root / "coordination" / "events"
    summaries_dir = root / "coordination" / "summaries"

    sessions: dict[str, dict[str, Any]] = {}
    for path in sorted(sessions_dir.glob("*.json")) if sessions_dir.exists() else []:
        doc = _validate_session(_load(path), path)
        sid = doc["session_id"]
        if sid in sessions:
            raise ValueError(f"duplicate session: {sid}")
        sessions[sid] = doc

    events: list[tuple[Path, dict[str, Any]]] = []
    seen_events: set[tuple[str, str]] = set()
    orphan_event_docs: list[tuple[Path, dict[str, Any]]] = []
    if events_dir.exists():
        for path in sorted(events_dir.glob("**/*.json")):
            raw = _normalize_event(_load(path), path)
            sid = _safe_session_id(raw.get("session_id"))
            if sid not in sessions:
                orphan_event_docs.append((path, raw))
                continue
            doc = _validate_event(raw, path, set(sessions))
            event_id = doc["event_id"]
            event_key = (doc["session_id"], event_id)
            if event_key in seen_events:
                raise ValueError(f"duplicate event_id within session {doc['session_id']}: {event_id}")
            seen_events.add(event_key)
            events.append((path, doc))

    orphan_by_id: dict[str, list[tuple[Path, dict[str, Any]]]] = {}
    for path, doc in orphan_event_docs:
        sid = _safe_session_id(doc.get("session_id"))
        orphan_by_id.setdefault(sid, []).append((path, doc))
    for sid, records in orphan_by_id.items():
        terminal = [doc for _, doc in records if doc.get("type") in TERMINAL_TYPES]
        if not terminal or not any(doc.get("type") == "COMPLETE" for doc in terminal):
            path = records[0][0]
            raise ValueError(f"event references unknown session {sid}: {path}")
        # Orphaned history can be retained after a session identity was pruned
        # or omitted, but must be an explicit terminal receipt and still obey
        # the normal event schema/path checks.
        for path, doc in records:
            normalized = _validate_event(doc, path, {sid})
            events.append((path, normalized))

    summaries: dict[str, dict[str, Any]] = {}
    for path in sorted(summaries_dir.glob("*.json")) if summaries_dir.exists() else []:
        doc = _validate_summary(_load(path), path, set(sessions))
        summaries[doc["session_id"]] = doc

    evidence = _validate_evidence(root, summaries)

    owner_status: dict[str, Any] = {}
    owner_path = root / "coordination" / "owner_status.json"
    if owner_path.exists():
        owner_status = _load(owner_path)
        if owner_status.get("schema_version") != OWNER_SCHEMA:
            raise ValueError("unsupported owner-status schema")
        _stamp(owner_status.get("updated_at_utc"), "owner_status updated_at_utc")
        if "live_broker_arming" in owner_status and not isinstance(owner_status["live_broker_arming"], bool):
            raise ValueError("live_broker_arming must be boolean")
        claude = owner_status.get("claude")
        if claude is not None:
            if not isinstance(claude, dict) or not isinstance(claude.get("active"), bool):
                raise ValueError("claude owner status must contain boolean active")
            if claude.get("return_date") is not None and not isinstance(claude.get("return_date"), str):
                raise ValueError("claude return_date must be string or null")

    return {
        "sessions": sessions,
        "events": events,
        "summaries": summaries,
        "evidence": evidence,
        "owner_status": owner_status,
    }


def _overlap(left: str, right: str) -> bool:
    return left == right or left.startswith(right + "/") or right.startswith(left + "/")


def _mutual_cooperation(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return (
        a.get("coordination_mode") == "cooperate"
        and b.get("coordination_mode") == "cooperate"
        and b["session_id"] in a.get("cooperates_with", [])
        and a["session_id"] in b.get("cooperates_with", [])
    )


def compile_state(
    root: Path | str, *, now: datetime | None = None, records_through: datetime | None = None,
) -> dict[str, Any]:
    """Compile live state, or restrict retained evidence to a historical clock."""
    tree = validate_tree(root)
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    sessions = dict(tree["sessions"])
    events_by_path = tree["events"]
    summaries = tree["summaries"]
    if records_through is not None:
        # Validate all records above, then limit the historical projection before
        # choosing a latest event or applying releases. Record timestamps do not
        # establish membership in the tree that originally published the board.
        earlier = [(path, event) for path, event in events_by_path
                   if _stamp(event["at_utc"]) <= records_through]
        historical_ids = {event["session_id"] for _, event in earlier}
        later_only = {event["session_id"] for _, event in events_by_path} - historical_ids
        later_summary = {sid for sid, summary in summaries.items()
                         if _stamp(summary["completed_at_utc"]) > records_through}
        summaries = {sid: summary for sid, summary in summaries.items() if sid not in later_summary}
        sessions = {
            sid: session for sid, session in sessions.items()
            if _stamp(session["started_at_utc"]) <= records_through
            and (sid in historical_ids or (sid not in later_only and sid not in later_summary))
        }
        completed_orphans = {event["session_id"] for _, event in earlier
                             if event["type"] == "COMPLETE" and event["session_id"] not in tree["sessions"]}
        events_by_path = [(path, event) for path, event in earlier
                          if event["session_id"] in sessions or event["session_id"] in completed_orphans]
    # Completed evidence can outlive an omitted/pruned stable session record.
    # Synthesize the minimal terminal identity so those receipts remain visible
    # in the terminal projection without inventing active reservations.
    for _, event in events_by_path:
        sid = event["session_id"]
        if sid in sessions:
            continue
        sessions[sid] = {
            "session_id": sid,
            "actor": "Unknown (terminal event history)",
            "model_family": "unknown",
            "goal": event["summary"],
            "home_repo": event["repos"][0] if event["repos"] else "unknown/unknown",
            "branch": "unknown",
            "started_at_utc": event["at_utc"],
            "stale_after_minutes": 1,
            "initial_dependencies": [],
        }
    by_session: dict[str, list[dict[str, Any]]] = {sid: [] for sid in sessions}
    for _, event in events_by_path:
        by_session[event["session_id"]].append(event)
    for events in by_session.values():
        events.sort(key=lambda e: (_stamp(e["at_utc"]), e["event_id"]))

    rows: list[dict[str, Any]] = []
    terminal_rows: list[dict[str, Any]] = []
    for sid, session in sorted(sessions.items()):
        events = by_session[sid]
        latest = events[-1] if events else None
        last_at = _stamp(latest["at_utc"]) if latest else _stamp(session["started_at_utc"])
        terminal = bool(latest and latest["type"] in TERMINAL_TYPES)
        # A summarized session whose events retention has removed is still
        # finished. The summary is the durable terminal record and prune keeps it
        # by design, so the projection must read it: without this, removing the
        # event files made a completed session reappear as active and, since the
        # only surviving timestamp was started_at_utc, reclaimable.
        summary = summaries.get(sid)
        summary_result = summary.get("result") if summary else None
        terminal_by_summary = latest is None and summary_result in TERMINAL_RESULTS
        if terminal_by_summary:
            terminal = True
            last_at = _stamp(summary["completed_at_utc"])
        stale = (not terminal) and now - last_at > timedelta(minutes=session["stale_after_minutes"])

        reservation_targets: list[dict[str, str]] = []
        dependencies = list(session.get("initial_dependencies", []))
        mode = "independent"
        cooperates: list[str] = []
        for event in events:
            if event["type"] in TERMINAL_TYPES or event["type"] == "RELEASE":
                reservation_targets = []
            elif event.get("targets"):
                reservation_targets = [dict(target) for target in event["targets"]]
            if event.get("dependencies"):
                dependencies = list(dict.fromkeys(event["dependencies"]))
            mode = event.get("coordination_mode", mode)
            cooperates = list(dict.fromkeys(event.get("cooperates_with", cooperates)))

        reservation_targets = list({(t["repo"], t["path"]): t for t in reservation_targets}.values())
        active_targets = [] if stale or terminal else reservation_targets
        row = {
            "session_id": sid,
            "actor": session["actor"],
            "model_family": session["model_family"],
            "goal": session["goal"],
            "home_repo": session["home_repo"],
            "branch": session["branch"],
            "pr": session.get("pr"),
            "status": (summary_result if terminal_by_summary else "complete" if latest and latest["type"] == "COMPLETE" else "cancelled" if latest and latest["type"] == "CANCELLED" else "active"),
            "phase": latest["phase"] if latest else "summarized" if terminal_by_summary else "registered",
            "latest_type": latest["type"] if latest else "COMPLETE" if summary_result == "complete" else "CANCELLED" if summary_result == "cancelled" else "REGISTERED",
            "latest_summary": latest["summary"] if latest else (summary.get("summary") or session["goal"]) if terminal_by_summary else session["goal"],
            "last_event_at_utc": latest["at_utc"] if latest else summary["completed_at_utc"] if terminal_by_summary else session["started_at_utc"],
            "dependencies": dependencies,
            "reserved_targets": active_targets,
            "declared_targets": reservation_targets,
            "reserved_paths": [target["path"] for target in active_targets],
            "declared_paths": [target["path"] for target in reservation_targets],
            "coordination_mode": mode,
            "cooperates_with": cooperates,
            "stale": stale,
            "reclaimable": stale and not terminal,
        }
        (terminal_rows if terminal else rows).append(row)

    collisions: list[dict[str, Any]] = []
    # A session's reservations are cross-repository. A later COMPLETE/RELEASE
    # event in any repository releases all of that session's reservations.
    # Collision detection must use the compiled per-session row, not stale
    # per-target claims from an older event.
    live_rows = [row for row in rows if not row["stale"] and row["reserved_targets"]]
    for idx, left in enumerate(live_rows):
        for right in live_rows[idx + 1:]:
            if _mutual_cooperation(left, right):
                continue
            by_repo: dict[str, set[tuple[str, str]]] = {}
            for lt in left["reserved_targets"]:
                for rt in right["reserved_targets"]:
                    if lt["repo"] == rt["repo"] and _overlap(lt["path"], rt["path"]):
                        by_repo.setdefault(lt["repo"], set()).add((lt["path"], rt["path"]))
            for repo, pairs in sorted(by_repo.items()):
                target_pairs = [[a, b] for a, b in sorted(pairs)]
                collisions.append({
                    "sessions": [left["session_id"], right["session_id"]],
                    "repo": repo,
                    "target_pairs": target_pairs,
                    "path_pairs": target_pairs,
                    "severity": "collision",
                })

    return {
        "schema_version": "icarus-coordination-index-v2",
        "generated_at_utc": now.isoformat().replace("+00:00", "Z"),
        "owner_status": tree["owner_status"],
        "active_sessions": rows,
        "terminal_sessions": terminal_rows,
        "collisions": collisions,
        "counts": {
            "active": len(rows),
            "terminal": len(terminal_rows),
            "stale": sum(bool(row["stale"]) for row in rows),
            "collisions": len(collisions),
        },
    }


def render_active(state: dict[str, Any]) -> str:
    counts = state.get("counts", {})
    non_terminal = counts.get("active", 0)
    stale = counts.get("stale", 0)
    lines = [
        "# ICARUS Active Coordination",
        "",
        f"Generated: `{state.get('generated_at_utc', '')}`",
        "",
        f"Current sessions: **{non_terminal - stale}** · "
        f"Stale/reclaimable: **{stale}** · "
        f"Non-terminal total: **{non_terminal}** · "
        f"Collisions: **{counts.get('collisions', 0)}**",
        "",
        "| Session | Phase | Repo / branch | Latest note | Dependencies | Reserved targets |",
        "|---|---|---|---|---|---|",
    ]
    for row in state.get("active_sessions", []):
        stale = " ⚠️ STALE/RECLAIMABLE" if row.get("stale") else ""
        deps = "<br>".join(row.get("dependencies") or []) or "—"
        targets = "<br>".join(f"{t['repo']}:{t['path']}" for t in row.get("reserved_targets") or []) or "—"
        lines.append(
            f"| `{row['session_id']}`{stale} | {row['phase']} | "
            f"`{row['home_repo']}` / `{row['branch']}` | {row['latest_summary']} | {deps} | {targets} |"
        )
    if state.get("collisions"):
        lines += ["", "## Active collisions", ""]
        for item in state["collisions"]:
            pairs = ", ".join(f"`{a}` ↔ `{b}`" for a, b in item["target_pairs"])
            lines.append(f"- **{' ↔ '.join(item['sessions'])}** in `{item['repo']}`: {pairs}")
    return "\n".join(lines) + "\n"


def prune_terminal_events(root: Path | str, *, now: datetime | None = None, days: int = 14) -> list[str]:
    """Prune old events only when a durable summary preserves the terminal result."""
    if not isinstance(days, int) or days < 1:
        raise ValueError("days must be a positive integer")
    root = Path(root)
    tree = validate_tree(root)
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    cutoff = now - timedelta(days=days)
    # Group from the events themselves: validate_tree also accepts terminal
    # orphan receipts whose session record was pruned or never published, and
    # those ids are absent from tree["sessions"]. They are skipped below
    # because pruning still requires a durable summary.
    by_session: dict[str, list[tuple[Path, dict[str, Any]]]] = {}
    for path, event in tree["events"]:
        by_session.setdefault(event["session_id"], []).append((path, event))

    removed: list[str] = []
    for sid, records in by_session.items():
        summary = tree["summaries"].get(sid)
        if not summary:
            continue
        records.sort(key=lambda pair: (_stamp(pair[1]["at_utc"]), pair[1]["event_id"]))
        latest = records[-1][1]
        if latest["type"] not in TERMINAL_TYPES or summary["result"] != latest["type"].lower():
            continue
        latest_at = _stamp(latest["at_utc"])
        if latest_at >= cutoff or _stamp(summary["completed_at_utc"]) < latest_at:
            continue
        for path, _ in records:
            rel = path.relative_to(root).as_posix()
            path.unlink()
            removed.append(rel)
    return sorted(removed)
