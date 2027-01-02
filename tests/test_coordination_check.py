"""Contract tests for the committed-coordination-board freshness and drift gate.

The gate must fail closed on the three ways a board goes wrong in practice:
it stops being regenerated, it is hand-edited, or a generated file disagrees
with the records it claims to summarise.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest


def _write(root: Path, rel: str, value: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


def _session(root: Path, sid: str, *, goal: str = "work", stale: int = 45) -> None:
    _write(root, f"coordination/sessions/{sid}.json", {
        "schema_version": "icarus-coordination-session-v2",
        "session_id": sid,
        "actor": "ChatGPT",
        "model_family": "openai",
        "goal": goal,
        "home_repo": "reppiks490/Icarus-engine",
        "branch": f"chatgpt/{sid}",
        "pr": None,
        "started_at_utc": "2026-10-16T02:00:00Z",
        "stale_after_minutes": stale,
        "capabilities": ["github"],
        "initial_dependencies": [],
    })


def _event(root: Path, sid: str, stamp: str, kind: str, *, paths=None, phase="coding",
           mode="independent", cooperates=None, summary=None) -> None:
    event_id = stamp.replace(":", "").replace("-", "") + "-" + kind.lower()
    _write(root, f"coordination/events/2026/10/16/{sid}/{event_id}.json", {
        "schema_version": "icarus-coordination-event-v2",
        "event_id": event_id,
        "session_id": sid,
        "at_utc": stamp,
        "type": kind,
        "phase": phase,
        "summary": summary or kind,
        "repos": ["reppiks490/Icarus-engine"],
        "paths": paths or [],
        "dependencies": [],
        "evidence": [],
        "next_action": "continue",
        "coordination_mode": mode,
        "cooperates_with": cooperates or [],
    })


def _publish_board(root: Path, now: datetime) -> None:
    """Materialise the three generated files exactly as `compile` writes them."""
    from coordination_fabric import compile_state, render_active

    state = compile_state(root, now=now)
    base = root / "coordination"
    (base / "index.json").write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (base / "collisions.json").write_text(json.dumps({
        "schema_version": "icarus-coordination-collisions-v2",
        "generated_at_utc": state["generated_at_utc"],
        "collisions": state["collisions"],
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (base / "ACTIVE.md").write_text(render_active(state), encoding="utf-8")


class CoordinationBoardGateTests(unittest.TestCase):
    def _gate(self):
        try:
            from coordination_fabric.check import check_state
        except ImportError as exc:
            self.fail(f"coordination board gate is missing: {exc}")
        return check_state

    def _fixture(self, td: str) -> Path:
        root = Path(td)
        _session(root, "alpha")
        _event(root, "alpha", "2026-10-16T02:10:00Z", "PLAN", paths=["icarus_engine/assets.py"])
        return root

    def test_fresh_consistent_board_passes(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(td)
            now = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _publish_board(root, now)
            result = check_state(root, max_age_minutes=30, now=now + timedelta(minutes=2))
            self.assertTrue(result["ok"], result["problems"])
            self.assertEqual(result["problems"], [])

    def test_board_that_stopped_refreshing_is_rejected(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(td)
            published = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _publish_board(root, published)
            # The observed production failure: a five-minute job that had not
            # produced a commit for roughly four hours, with every other gate green.
            result = check_state(root, max_age_minutes=30,
                                 now=published + timedelta(hours=4))
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("stale" in problem for problem in result["problems"]),
                result["problems"])

    def test_hand_edited_active_board_is_rejected(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(td)
            now = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _publish_board(root, now)
            active = root / "coordination" / "ACTIVE.md"
            active.write_text(
                active.read_text(encoding="utf-8").replace("alpha", "alpha-renamed"),
                encoding="utf-8")
            result = check_state(root, max_age_minutes=30, now=now)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("ACTIVE.md" in problem for problem in result["problems"]),
                result["problems"])

    def test_emptied_collision_diagnostics_are_rejected(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            now = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _session(root, "alpha")
            _session(root, "beta")
            _event(root, "alpha", "2026-10-16T02:10:00Z", "PLAN", paths=["icarus_engine/assets.py"])
            _event(root, "beta", "2026-10-16T02:12:00Z", "PLAN", paths=["icarus_engine/assets.py"])
            _publish_board(root, now)
            collisions = root / "coordination" / "collisions.json"
            document = json.loads(collisions.read_text(encoding="utf-8"))
            self.assertTrue(document["collisions"], "fixture must produce a real collision")
            document["collisions"] = []
            collisions.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
            result = check_state(root, max_age_minutes=30, now=now)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("collisions.json" in problem for problem in result["problems"]),
                result["problems"])

    def test_index_that_omits_a_session_is_rejected(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(td)
            now = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _publish_board(root, now)
            index_path = root / "coordination" / "index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            self.assertEqual(len(index["active_sessions"]), 1)
            index["active_sessions"] = []
            index["counts"]["active"] = 0
            index_path.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
            result = check_state(root, max_age_minutes=30, now=now)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("omits" in problem or "counts" in problem for problem in result["problems"]),
                result["problems"])

    def test_hand_edited_index_row_is_rejected(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(td)
            now = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _publish_board(root, now)
            index_path = root / "coordination" / "index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["active_sessions"][0]["phase"] = "TAMPERED"
            index["active_sessions"][0]["latest_summary"] = "not what the event says"
            index_path.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
            result = check_state(root, max_age_minutes=30, now=now)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("row" in problem for problem in result["problems"]),
                result["problems"])

    def test_hand_edited_index_collision_entry_is_rejected(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            now = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _session(root, "alpha")
            _session(root, "beta")
            _event(root, "alpha", "2026-10-16T02:10:00Z", "PLAN",
                   paths=["icarus_engine/assets.py"])
            _event(root, "beta", "2026-10-16T02:12:00Z", "PLAN",
                   paths=["icarus_engine/assets.py"])
            _publish_board(root, now)
            index_path = root / "coordination" / "index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            self.assertTrue(index["collisions"], "fixture must produce a real collision")
            index["collisions"][0]["sessions"] = ["alpha", "ghost-fabricated"]
            index_path.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
            result = check_state(root, max_age_minutes=30, now=now)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("collisions" in problem for problem in result["problems"]),
                result["problems"])

    def test_records_newer_than_the_board_are_not_drift(self):
        check_state = self._gate()
        with tempfile.TemporaryDirectory() as td:
            root = self._fixture(td)
            published = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
            _publish_board(root, published)
            # A pull request may add records before the five-minute refresh runs;
            # those must not be reported as drift, or no record change could land.
            _session(root, "gamma")
            _event(root, "gamma", "2026-10-16T02:31:00Z", "PLAN", paths=["icarus_engine/new.py"])
            result = check_state(root, max_age_minutes=30, now=published + timedelta(minutes=1))
            self.assertTrue(result["ok"], result["problems"])

    def test_later_release_or_completion_preserves_historical_collision(self):
        from coordination_fabric import compile_state

        check_state = self._gate()
        for event_type in ("RELEASE", "COMPLETE"):
            with self.subTest(event_type=event_type):
                with tempfile.TemporaryDirectory() as td:
                    root = self._fixture(td)
                    _session(root, "beta")
                    _event(root, "beta", "2026-10-16T02:12:00Z", "PLAN",
                           paths=["icarus_engine/assets.py"])
                    published = datetime(2026, 10, 16, 2, 30, tzinfo=timezone.utc)
                    _publish_board(root, published)
                    index_file = root / "coordination/index.json"
                    historical = json.loads(index_file.read_text())
                    self.assertEqual(len(historical["active_sessions"]), 2)
                    self.assertEqual(len(historical["collisions"]), 1)

                    _event(root, "alpha", "2026-10-16T02:31:00Z", event_type)
                    now = published + timedelta(minutes=2)
                    self.assertEqual(compile_state(root, now=now)["collisions"], [])
                    result = check_state(root, max_age_minutes=30, now=now)
                    self.assertTrue(result["ok"], result["problems"])

                    historical["active_sessions"][0]["phase"] = "synthetically edited"
                    index_file.write_text(json.dumps(historical), encoding="utf-8")
                    bad = check_state(root, max_age_minutes=30, now=now)
                    self.assertFalse(bad["ok"])
                    self.assertTrue(any("session rows disagree" in s for s in bad["problems"]))


if __name__ == "__main__":
    unittest.main()
