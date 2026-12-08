"""Retention must preserve the board's terminal result and its evidence."""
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


def _tree(result: str, event_type: str = "COMPLETE", summary_at: datetime = _FINISHED) -> Path:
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
                               ("20261101T010000Z-complete", event_type, _FINISHED)):
        record = dict(base)
        record.update({"event_id": event_id, "type": kind, "at_utc": _stamp(at),
                       "summary": kind.lower()})
        (events / f"{event_id}.json").write_text(json.dumps(record) + "\n", encoding="utf-8")
    summaries = root / "coordination" / "summaries"
    summaries.mkdir(parents=True)
    (summaries / f"{_SID}.json").write_text(json.dumps({
        "schema_version": "icarus-coordination-summary-v2", "session_id": _SID,
        "completed_at_utc": _stamp(summary_at), "result": result,
        "summary": "the session finished", "evidence": ["done"],
    }) + "\n", encoding="utf-8")
    return root


def _rel(name: str) -> str:
    return (f"coordination/events/{_STARTED.year:04d}/{_STARTED.month:02d}"
            f"/{_STARTED.day:02d}/{_SID}/{name}")


class RetentionTests(unittest.TestCase):
    def _pruned(self, result: str) -> dict:
        root = _tree(result, event_type=result.upper())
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

    def test_disagreeing_summary_cannot_remove_the_terminal_event(self):
        for result, event_type in (("blocked", "COMPLETE"), ("cancelled", "COMPLETE"),
                                   ("complete", "CANCELLED")):
            with self.subTest(result=result, event_type=event_type):
                root = _tree(result, event_type)
                before = compile_state(root, now=_NOW)
                self.assertEqual(prune_terminal_events(root, now=_NOW, days=14), [])
                self.assertTrue((root / _rel("20261101T010000Z-complete.json")).exists())
                self.assertEqual(compile_state(root, now=_NOW), before)

    def test_an_older_summary_cannot_replace_a_newer_terminal_event(self):
        root = _tree("complete", summary_at=_FINISHED - timedelta(seconds=1))
        self.assertEqual(prune_terminal_events(root, now=_NOW, days=14), [])
        self.assertTrue((root / _rel("20261101T010000Z-complete.json")).exists())

    def test_blocked_sessions_remain_visible(self):
        root = _tree("blocked", event_type="BLOCKED")
        self.assertEqual(prune_terminal_events(root, now=_NOW, days=14), [])
        state = compile_state(root, now=_NOW)
        self.assertEqual(state["terminal_sessions"], [])
        self.assertEqual(state["active_sessions"][0]["latest_type"], "BLOCKED")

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
