"""An event may not be dated arbitrarily far ahead of the clock.

The intake validator checks `at_utc` for format and an explicit UTC offset and
never compares it with the clock. A 2030 stamp was accepted while nine other
mutations of the same record were rejected, and a future-dated record is not
harmless:

* every age the fabric computes from it is negative, so a session or board built
  from it reads as fresher than it is;
* the board gate keeps rows whose last event is before the board stamp, so a
  future record sits inside every window;
* a session's last event can be moved past the board's own stamp unchallenged.

Ordinary clock skew between a host and GitHub is real, so the bound exists and is
named; it is not zero and it is not an arbitrary number.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from coordination_fabric import CLOCK_SKEW_TOLERANCE, validate_tree

_SESSION_ID = "codebuff-20261206-intake-probe"
_REPO = "reppiks490/icarus-owner-actions"


def _stamp(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _session() -> dict:
    return {
        "schema_version": "icarus-coordination-session-v2",
        "session_id": _SESSION_ID,
        "actor": "Codebuff",
        "model_family": "codebuff",
        "goal": "exercise the intake clock bound",
        "home_repo": _REPO,
        "branch": "fix/coordination-intake-future-timestamps",
        "started_at_utc": "2026-12-06T18:00:00Z",
        "stale_after_minutes": 240,
        "capabilities": ["local-tests"],
        "initial_dependencies": [],
    }


def _event(at: datetime) -> dict:
    return {
        "schema_version": "icarus-coordination-event-v2",
        "event_id": "20261206T180000Z-plan-intake-probe",
        "session_id": _SESSION_ID,
        "at_utc": _stamp(at),
        "type": "PLAN",
        "phase": "intake-probe",
        "summary": "exercise the intake clock bound",
        "repos": [_REPO],
        "paths": ["coordination_fabric/__init__.py"],
        "dependencies": [],
        "evidence": [],
    }


def _tree(at: datetime) -> Path:
    root = Path(tempfile.mkdtemp(prefix="intake-"))
    sessions = root / "coordination" / "sessions"
    sessions.mkdir(parents=True)
    (sessions / f"{_SESSION_ID}.json").write_text(json.dumps(_session(), indent=2) + "\n", encoding="utf-8")
    stamp = at.astimezone(timezone.utc)
    events = (root / "coordination" / "events" / f"{stamp.year:04d}" / f"{stamp.month:02d}"
              / f"{stamp.day:02d}" / _SESSION_ID)
    events.mkdir(parents=True)
    (events / "20261206T180000Z-plan-intake-probe.json").write_text(
        json.dumps(_event(at), indent=2) + "\n", encoding="utf-8")
    return root


class ClockBoundTests(unittest.TestCase):
    def test_a_present_dated_event_is_accepted(self):
        tree = validate_tree(_tree(datetime.now(timezone.utc) - timedelta(minutes=1)))
        self.assertEqual(len(tree["events"]), 1)

    def test_ordinary_skew_is_tolerated(self):
        inside = datetime.now(timezone.utc) + CLOCK_SKEW_TOLERANCE - timedelta(seconds=30)
        tree = validate_tree(_tree(inside))
        self.assertEqual(len(tree["events"]), 1)

    def test_an_event_dated_next_year_is_rejected(self):
        # RED before the fix: this tree validated, with the future stamp intact.
        with self.assertRaises(ValueError) as caught:
            validate_tree(_tree(datetime.now(timezone.utc) + timedelta(days=365)))
        self.assertIn("ahead of the validating clock", str(caught.exception))
        self.assertIn("at_utc", str(caught.exception))

    def test_an_event_just_past_the_tolerance_is_rejected(self):
        with self.assertRaises(ValueError) as caught:
            validate_tree(_tree(datetime.now(timezone.utc) + CLOCK_SKEW_TOLERANCE + timedelta(minutes=2)))
        self.assertIn("ahead of the validating clock", str(caught.exception))

    def test_the_bound_is_named_and_documented(self):
        self.assertIsInstance(CLOCK_SKEW_TOLERANCE, timedelta)
        self.assertGreater(CLOCK_SKEW_TOLERANCE, timedelta(0))
        self.assertLessEqual(CLOCK_SKEW_TOLERANCE, timedelta(minutes=15))


if __name__ == "__main__":
    unittest.main()
