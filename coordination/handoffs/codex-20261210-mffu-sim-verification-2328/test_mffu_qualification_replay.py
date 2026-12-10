"""Replay local synthetic callbacks on the Icarus #640 test server and audit both stores."""
from contextlib import closing
from pathlib import Path
import hashlib
import json
import sqlite3

from icarus_engine.mffu_readback_store_audit import audit_readback_copies
from tests_engine.test_mffu_http import COMMANDS, EVENT, SNAPSHOT, STATUS, blocked, connect
from tests_engine.test_mffu_ninjatrader_bridge import account_event, config, snapshot
from tests_engine.test_workspace_api import workspace_http  # noqa: F401


def copy_fixture_store(source, destination):
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as reader:
        with closing(sqlite3.connect(destination)) as writer:
            reader.backup(writer)
    return {"file": destination.name, "sha256": hashlib.sha256(destination.read_bytes()).hexdigest()}


def test_partial_fill_cancel_and_replay_across_both_stores(workspace_http, tmp_path):
    server, portfolio, request = workspace_http
    root = Path(portfolio.base_dir).resolve()
    assert root == tmp_path.resolve()
    assert server.server_address[0] == "127.0.0.1"
    token = connect(request)

    events = [
        account_event(event_id="qa-working", quantity=2),
        account_event(event_id="qa-partial", quantity=2, filled=1, order_state="PartFilled"),
        account_event("EXECUTION_UPDATE", event_id="qa-fill", quantity=2, filled=1,
                      execution_quantity=1, order_state="PartFilled"),
        account_event(event_id="qa-cancel", quantity=2, filled=1, order_state="Cancelled"),
    ]
    for event in events:
        code, receipt, _ = request(EVENT, body=event, token=token)
        assert code == 200 and receipt["accepted"] and not receipt["execution_authorized"]
    code, receipt, _ = request(EVENT, body=events[2], token=token)
    assert code == 200 and receipt["duplicate"]

    state = request(STATUS)[1]
    assert state["account_lifecycle_event_count"] == len(events)
    assert state["durable_account_event_receipt_count"] == len(events)
    projection = state["account_lifecycle_projection"]
    assert len(projection["orders"]) == len(projection["executions"]) == 1
    assert projection["orders"][0]["order_state"] == "Cancelled"
    assert projection["orders"][0]["filled"] == 1
    comparison = state["readback_comparison"]
    assert comparison["observed_quantity_match_count"] == 1
    assert comparison["observed_quantity_mismatch_count"] == 0
    assert not comparison["complete_history_verified"] and not comparison["strategy_ledger_reconciled"]
    blocked(request, token)

    code, offline, _ = request(SNAPSHOT, body=snapshot(connected=False), token=token)
    assert code == 200 and offline["connection_status"] == "DISCONNECTED_OR_STALE"
    assert offline["account"] is None and offline["readback_comparison"] is None
    new_token = connect(request)
    assert request(COMMANDS, token=token)[0] == 401
    code, receipt, _ = request(EVENT, body=events[2], token=new_token)
    assert code == 200 and receipt["duplicate"]
    assert request(STATUS)[1]["account_lifecycle_event_count"] == 0
    blocked(request, new_token)

    # The fixture has a single writer and a single account. Stop accepting requests
    # before making the two SQLite backups so both capture the same quiet interval.
    server.shutdown()
    copies = tmp_path / "audit-copies"
    copies.mkdir()
    profile = config()
    descriptor = {
        "schema_version": "icarus-mffu-readback-copy-pair-v1",
        "capture": "QUIESCENT_PAIRED_COPIES",
        "single_connection_cohort": True,
        "account_name": profile["account_name"],
        "connection_id": profile["connection_id"],
        "raw": copy_fixture_store(root / "mffu-lifecycle-readback.sqlite3", copies / "raw.sqlite3"),
        "normalized": copy_fixture_store(root / "audit" / "mffu_bridge.sqlite3", copies / "normalized.sqlite3"),
    }
    manifest = copies / "pair.json"
    manifest.write_text(json.dumps(descriptor), encoding="utf-8")
    audit = audit_readback_copies(manifest)
    assert audit["status"] == "MATCHED", audit
    assert audit["counts"]["matched"] == sum(audit["counts"].values()) == len(events)
    assert not audit["history_complete"] and not audit["reconciled_to_icarus_strategy_ledger"]
    assert not audit["execution_authorized"]
