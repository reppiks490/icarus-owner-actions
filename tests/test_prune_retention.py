"""Retention must not turn a finished session into reclaimable work.

`prune_terminal_events` removes the event files of a summarized terminal session.
The summary is kept deliberately: it is the durable record that the session
ended. `compile_state` then built the row from the session record alone, so a
pruned session reported `active` and, because `started_at_utc` was the only
surviving timestamp, `stale`/`reclaimable` — the board offering finished work for
reclaim while the summary on disk said the session completed.

The wrong part was the status computation, not the retention: retention keeps the
terminal record, and the projection now reads it.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from coordination_fabric import compile_state, prune_terminal_events

_SID = "codebuff-20261101-retention-probe"
_REPO = "reppiks490/icarus-owner-actions"
_NOW = datetime(2026, 12, 6, 18, 0, 0, tzinfo=timezone.utc)
_STARTED = _NOW - timedelta(days=30)
_FINISHED = _STARTED + timedelta(hours=1)


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _tree(result: str) -> Path:
    root = Path(tempfile.mkdtemp(prefix="retention-"))
    sessions = root / "coordination" / "sessions"
    sessions.mkdir(parents=True)
    (sessions / f"{_SID}.json").write_text(json.dumps({
        "schema_version": "icarus-coordination-session-v2", "session_id": _SID,
        "actor": "Codebuff", "model_family": "codebuff", "goal": "finished work",
        "home_repo": _REPO, "branch": "b", "started_at_utc": _stamp(_STARTED),
        "stale_after_minutes": 240, "capabilities": [], "initial_dependencies": [],
    }) + "\n", encoding="utf-8")
    events = (root / "coordination" / "events" / f"{_STARTED.year:04d}"
              / f"{_STARTED.month:02d}" / f"{_STARTED.day:02d}" / _SID)
    events.mkdir(parents=True)
    base = {"schema_version": "icarus-coordination-event-v2", "session_id": _SID,
            "repos": [_REPO], "paths": ["coordination_fabric/__init__.py"],
            "dependencies": [], "evidence": [], "phase": "done"}
    for event_id, kind, at in (("20261101T000000Z-start", "START", _STARTED),
                               ("20261101T010000Z-complete", "COMPLETE", _FINISHED)):
        record = dict(base)
        record.update({"event_id": event_id, "type": kind, "at_utc": _stamp(at),
                       "summary": kind.lower()})
        (events / f"{event_id}.json").write_text(json.dumps(record) + "\n", encoding="utf-8")
    summaries = root / "coordination" / "summaries"
    summaries.mkdir(parents=True)
    (summaries / f"{_SID}.json").write_text(json.dumps({
        "schema_version": "icarus-coordination-summary-v2", "session_id": _SID,
        "completed_at_utc": _stamp(_FINISHED), "result": result,
        "summary": "the session finished", "evidence": ["done"],
    }) + "\n", encoding="utf-8")
    return root


def _rel(name: str) -> str:
    return (f"coordination/events/{_STARTED.year:04d}/{_STARTED.month:02d}"
            f"/{_STARTED.day:02d}/{_SID}/{name}")


class RetentionTests(unittest.TestCase):
    def _pruned(self, result: str) -> dict:
        root = _tree(result)
        removed = prune_terminal_events(root, now=_NOW, days=14)
        self.assertEqual(len(removed), 2, "both event files are past retention")
        self.assertTrue((root / "coordination" / "summaries" / f"{_SID}.json").exists(),
                        "retention must keep the durable terminal record")
        return compile_state(root, now=_NOW)

    def test_a_completed_session_stays_terminal_after_its_events_are_removed(self):
        state = self._pruned("complete")
        self.assertEqual(state["active_sessions"], [])
        self.assertEqual(len(state["terminal_sessions"]), 1)
        row = state["terminal_sessions"][0]
        self.assertEqual(row["status"], "complete")
        self.assertFalse(row["reclaimable"])
        self.assertFalse(row["stale"])
        self.assertEqual(row["last_event_at_utc"], _stamp(_FINISHED))

    def test_a_cancelled_session_stays_terminal_after_its_events_are_removed(self):
        row = self._pruned("cancelled")["terminal_sessions"][0]
        self.assertEqual(row["status"], "cancelled")
        self.assertFalse(row["reclaimable"])

    def test_a_blocked_summary_does_not_claim_the_session_finished(self):
        state = self._pruned("blocked")
        self.assertEqual(state["terminal_sessions"], [])
        self.assertEqual(len(state["active_sessions"]), 1)

    def test_the_terminal_state_survives_only_because_the_summary_does(self):
        root = _tree("complete")
        self.assertEqual(len(compile_state(root, now=_NOW)["terminal_sessions"]), 1)
        (root / "coordination" / "summaries" / f"{_SID}.json").unlink()
        pruned = prune_terminal_events(root, now=_NOW, days=14)
        self.assertEqual(pruned, [], "retention without a summary must not delete events")

    def test_retention_removes_exactly_the_old_events(self):
        root = _tree("complete")
        self.assertEqual(prune_terminal_events(root, now=_NOW, days=14),
                         [_rel("20261101T000000Z-start.json"),
                          _rel("20261101T010000Z-complete.json")])


if __name__ == "__main__":
    unittest.main()
