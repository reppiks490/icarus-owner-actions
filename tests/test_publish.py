"""Tests for the coordination-board publication verifier.

The scheduled maintenance job compiles the board, commits it and pushes. Before
this module, the job's last act was `git push ... && exit 0`: nothing compared
the board that landed on `main` with the board the job had just compiled, and
nothing asserted how old the published board was. A throttled schedule could
therefore leave the published board hours old while every run reported success.

These tests pin both behaviours, and pin the workflow wiring that makes the
verifier run at all.
"""
from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from coordination_fabric.publish import (
    board_stamp,
    main,
    read_published_board,
    verify_published,
)

_WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "coordination-maintenance.yml"


def _stamp(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _board(stamp: str) -> str:
    return json.dumps({"generated_at_utc": stamp, "counts": {}}, indent=2, sort_keys=True) + "\n"


class _Repo:
    """A throwaway git repository whose `origin/main` stands in for the remote."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "test")
        (self.root / "coordination").mkdir()
        self.write_board(_stamp(datetime.now(timezone.utc)))
        self.commit("initial board")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True,
        ).stdout

    def write_board(self, stamp: str) -> None:
        (self.root / "coordination" / "index.json").write_text(_board(stamp), encoding="utf-8")

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")

    def cleanup(self) -> None:
        self._tmp.cleanup()


class BoardStampTests(unittest.TestCase):
    def test_reads_a_zulu_timestamp(self):
        parsed = board_stamp("2026-12-06T13:35:23.936875Z")
        self.assertEqual(parsed, datetime(2026, 12, 6, 13, 35, 23, 936875, tzinfo=timezone.utc))

    def test_reads_an_offset_timestamp(self):
        parsed = board_stamp("2026-12-06T13:35:23+00:00")
        self.assertEqual(parsed.year, 2026)

    def test_rejects_a_naive_timestamp(self):
        with self.assertRaises(ValueError):
            board_stamp("2026-12-06T13:35:23")

    def test_rejects_an_empty_timestamp(self):
        with self.assertRaises(ValueError):
            board_stamp("")


class VerifyPublishedTests(unittest.TestCase):
    def setUp(self):
        self.repo = _Repo()

    def tearDown(self):
        self.repo.cleanup()

    def test_matching_fresh_board_passes(self):
        stamp = self.repo.root / "coordination" / "index.json"
        compiled = board_stamp(json.loads(stamp.read_text(encoding="utf-8"))["generated_at_utc"])
        result = verify_published(self.repo.root, compiled, ref="origin/main", max_age_minutes=30)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["reason"], "published board matches the compiled board")

    def test_commit_that_never_landed_fails(self):
        now = datetime.now(timezone.utc)
        published = board_stamp(json.loads(
            (self.repo.root / "coordination" / "index.json").read_text(encoding="utf-8")
        )["generated_at_utc"])
        # The job compiled a board but the push never changed origin/main: the
        # local board is newer than the published one.
        compiled = now + timedelta(seconds=1)
        result = verify_published(self.repo.root, compiled, ref="origin/main", max_age_minutes=30,
                                  now=now + timedelta(minutes=1))
        self.assertFalse(result["ok"])
        self.assertIn("did not land", result["reason"])
        self.assertEqual(result["published_stamp"], _stamp(published))
        self.assertEqual(result["compiled_stamp"], _stamp(compiled))

    def test_stale_published_board_fails_even_when_it_matches(self):
        now = datetime.now(timezone.utc)
        old = now - timedelta(minutes=259)
        self.repo.write_board(_stamp(old))
        self.repo.commit("stale board")
        result = verify_published(self.repo.root, old, ref="origin/main", max_age_minutes=30, now=now)
        self.assertFalse(result["ok"])
        self.assertIn("stale", result["reason"])
        self.assertGreater(result["age_minutes"], 30)

    def test_matching_future_board_is_rejected(self):
        now = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)
        future = now + timedelta(minutes=10)
        self.repo.write_board(_stamp(future))
        self.repo.commit("future board")
        result = verify_published(self.repo.root, future, ref="origin/main", now=now)
        self.assertFalse(result["ok"], result)
        self.assertIn("future", result["reason"])
        self.repo.write_board(_stamp(now))
        self.repo.commit("current board")
        self.assertTrue(verify_published(self.repo.root, now, ref="origin/main", now=now)["ok"])

    def test_missing_remote_board_fails_closed(self):
        result = verify_published(self.repo.root, datetime.now(timezone.utc), ref="origin/absent")
        self.assertFalse(result["ok"])
        self.assertIn("cannot read", result["reason"])

    def test_read_published_board_uses_the_requested_ref(self):
        published = read_published_board(self.repo.root, ref="origin/main")
        self.assertIn("generated_at_utc", published)


class PublishedBoardContentTests(unittest.TestCase):
    """The published board must equal the compiled board, not just share its stamp."""

    def setUp(self):
        self.repo = _Repo()

    def tearDown(self):
        self.repo.cleanup()

    def test_same_stamp_different_content_fails(self):
        stamp = json.loads(
            (self.repo.root / "coordination" / "index.json").read_text(encoding="utf-8")
        )["generated_at_utc"]
        # origin/main already carries an empty board at this stamp.
        # The job's own compiled board lists a session it must find published.
        (self.repo.root / "coordination" / "index.json").write_text(json.dumps({
            "generated_at_utc": stamp,
            "counts": {"active": 1, "terminal": 0, "stale": 0, "collisions": 0},
            "active_sessions": [{"session_id": "codebuff-live"}],
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        result = verify_published(
            self.repo.root, board_stamp(stamp), ref="origin/main", max_age_minutes=30,
        )
        self.assertFalse(result["ok"], result)
        self.assertIn("content", result["reason"])


class FetchFailureTests(unittest.TestCase):
    """A failed fetch must fail the gate, not silently verify a local ref."""

    def setUp(self):
        self.repo = _Repo()

    def tearDown(self):
        self.repo.cleanup()

    def _run(self, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--root", str(self.repo.root), "--ref", "origin/main", *extra])
        return code, json.loads(out.getvalue())

    def test_failed_fetch_fails_closed(self):
        # _Repo has no origin remote, so the fetch the gate performs cannot run.
        code, payload = self._run()
        self.assertEqual(code, 1, payload)
        self.assertFalse(payload["ok"])
        self.assertIn("fetch", payload["reason"].lower())

    def test_no_fetch_opt_out_still_verifies_the_existing_ref(self):
        code, payload = self._run("--no-fetch")
        self.assertEqual(code, 0, payload)
        self.assertTrue(payload["ok"])


class WorkflowWiringTests(unittest.TestCase):
    """The verifier is worthless if the job never calls it."""

    def setUp(self):
        self.text = _WORKFLOW.read_text(encoding="utf-8")
        self.on_block = self._top_level_block("on")

    def _top_level_block(self, key: str) -> str:
        lines = self.text.splitlines()
        out: list[str] = []
        inside = False
        for line in lines:
            if line.startswith(f"{key}:"):
                inside = True
                out.append(line)
                continue
            if inside:
                if line and not line.startswith((" ", "\t", "#")) and ":" in line:
                    break
                out.append(line)
        return "\n".join(out)

    def test_refresh_covers_every_board_input_on_push(self):
        # The board is a function of coordination/, so the push filter must cover
        # all of it, not only events/. The generated commit carries the skip-ci
        # marker, so the bot cannot retrigger itself through this path.
        self.assertIn("push:", self.on_block)
        self.assertIn("coordination/**", self.on_block)
        self.assertIn("coordination/events/**", self.on_block)

    def test_refresh_also_runs_after_the_record_workflows(self):
        self.assertIn("workflow_run:", self.on_block)
        self.assertIn("coordination-fabric", self.on_block)

    def test_ci_completion_refresh_is_not_restricted_to_main(self):
        # Restricting workflow_run to main would put the board back on the same
        # starvation the throttled cron produced: a quiet main means no refresh.
        block = self.on_block
        workflow_run = block[block.index("workflow_run:"):]
        workflow_run = workflow_run[:workflow_run.index("workflow_dispatch:")]
        self.assertNotIn("branches:", workflow_run)

    def test_schedule_remains_a_backstop(self):
        self.assertIn("schedule:", self.on_block)
        self.assertIn("cron:", self.on_block)

    def test_job_verifies_the_publication(self):
        self.assertIn("coordination_fabric.publish", self.text)
        self.assertIn("Verify the published board landed", self.text)

    def test_job_keeps_the_skip_ci_marker(self):
        self.assertIn("[skip ci]", self.text)

    def test_verifier_compares_the_published_ref_not_the_local_commit(self):
        # `--ref HEAD` verifies the commit the job just made instead of the one
        # that landed, so a push that did not reach the remote would pass. No
        # test pinned the ref; the suite stayed green when it was changed.
        self.assertRegex(
            self.text,
            r"python -m coordination_fabric\.publish\b[^\n]*--ref origin/main(?:\s|$)",
            "the publish gate no longer verifies origin/main",
        )

    def test_job_never_force_pushes(self):
        self.assertNotIn("--force", self.text)
        self.assertNotIn("push -f", self.text)


if __name__ == "__main__":
    unittest.main()
