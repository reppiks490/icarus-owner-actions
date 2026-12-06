"""Every timestamp the fabric validates is bounded by the tolerant clock.

`CLOCK_SKEW_TOLERANCE` and the `at_utc` check arrived with #143, but only the
event path used them. Four other validated timestamps were parsed for format and
offset and never compared with the clock:

* `_validate_session.started_at_utc`
* `_validate_summary.completed_at_utc`
* `owner_status.updated_at_utc`
* evidence `observed_at`

A record dated years ahead is not cosmetic. Every age computed from it is
negative, so it reads as fresher than it is, and the retention cutoff treats it
as permanently new. The bound belongs in `_stamp()`, the one parser all five
fields share, so a new timestamp field cannot silently skip it.

Each case asserts both halves in one test: a far-future value is rejected with
the field named, and a present-dated tree of the same shape validates. The cases
are deliberately separate rather than parameterised, so a refactor cannot drop a
field without a named failure.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from coordination_fabric import validate_tree

REPO = "reppiks490/icarus-owner-actions"
SID = "codebuff-20261206-clock-bound"


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _write(root: Path, rel: str, doc: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")


def _base(*, started=None, completed=None, updated=None, observed=None) -> Path:
    """A tree that validates, with one timestamp optionally moved."""
    root = Path(tempfile.mkdtemp(prefix="clock-bound-"))
    past = datetime.now(timezone.utc) - timedelta(minutes=2)
    _write(root, f"coordination/sessions/{SID}.json", {
        "schema_version": "icarus-coordination-session-v2",
        "session_id": SID,
        "actor": "Codebuff",
        "model_family": "codebuff",
        "goal": "exercise the field clock bound",
        "home_repo": REPO,
        "branch": "fix/clock-bound-fields",
        "started_at_utc": _stamp(started or past),
        "stale_after_minutes": 240,
        "capabilities": [],
        "initial_dependencies": [],
    })
    _write(root, f"coordination/summaries/{SID}.json", {
        "schema_version": "icarus-coordination-summary-v2",
        "session_id": SID,
        "completed_at_utc": _stamp(completed or past),
        "result": "complete",
        "evidence": [],
    })
    _write(root, "coordination/owner_status.json", {
        "schema_version": "icarus-coordination-owner-status-v1",
        "updated_at_utc": _stamp(updated or past),
        "live_broker_arming": False,
    })
    _write(root, f"coordination/evidence/{SID}.json", {
        "schema_version": "icarus-evidence-ledger-v1",
        "claims": [{
            "claim_id": "CLK-01",
            "statement": "the fabric bounds every validated timestamp",
            "repo": REPO,
            "ref": "fix/clock-bound-fields",
            "observed_at": _stamp(observed or past),
            "source": "local",
            "snapshot": True,
        }],
    })
    return root


def _far_future() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=365)


class ClockBoundFieldTests(unittest.TestCase):
    def test_a_session_started_in_the_future_is_rejected(self):
        with self.assertRaises(ValueError) as caught:
            validate_tree(_base(started=_far_future()))
        self.assertIn("started_at_utc", str(caught.exception))
        self.assertIn("ahead of the validating clock", str(caught.exception))
        self.assertEqual(len(validate_tree(_base())["sessions"]), 1)

    def test_a_summary_completed_in_the_future_is_rejected(self):
        with self.assertRaises(ValueError) as caught:
            validate_tree(_base(completed=_far_future()))
        self.assertIn("completed_at_utc", str(caught.exception))
        self.assertIn("ahead of the validating clock", str(caught.exception))
        self.assertEqual(len(validate_tree(_base())["summaries"]), 1)

    def test_owner_status_updated_in_the_future_is_rejected(self):
        with self.assertRaises(ValueError) as caught:
            validate_tree(_base(updated=_far_future()))
        self.assertIn("updated_at_utc", str(caught.exception))
        self.assertIn("ahead of the validating clock", str(caught.exception))
        self.assertIn("owner_status", validate_tree(_base()))

    def test_evidence_observed_in_the_future_is_rejected(self):
        with self.assertRaises(ValueError) as caught:
            validate_tree(_base(observed=_far_future()))
        self.assertIn("observed_at", str(caught.exception))
        self.assertIn("ahead of the validating clock", str(caught.exception))
        self.assertEqual(len(validate_tree(_base())["evidence"]), 1)


if __name__ == "__main__":
    unittest.main()
