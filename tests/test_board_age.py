from datetime import datetime, timedelta, timezone
import unittest

from coordination_fabric import publish

NOW = datetime(2026, 12, 6, 19, 0, tzinfo=timezone.utc)


def _stamp(minutes):
    return (NOW - timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


def _verify(published, compiled, **kw):
    # These tests are about the clock; the content comparison is covered in
    # test_publish, so both readers return one board.
    board = {"generated_at_utc": published}
    originals = publish.read_published_board, publish.read_compiled_board
    publish.read_published_board = publish.read_compiled_board = lambda *_: board
    try:
        return publish.verify_published(".", publish.board_stamp(compiled), now=NOW, **kw)
    finally:
        publish.read_published_board, publish.read_compiled_board = originals


class PublishedBoardAgeTests(unittest.TestCase):
    def test_recent_matching_board_passes(self):
        board = _stamp(2)
        r = _verify(board, board, max_age_minutes=30)
        self.assertTrue(r["ok"], r["reason"])
        self.assertLessEqual(r["age_minutes"], 30)

    def test_board_older_than_the_limit_fails(self):
        board = _stamp(95)
        r = _verify(board, board, max_age_minutes=30)
        self.assertFalse(r["ok"])
        self.assertIn("stale", r["reason"])
        self.assertGreater(r["age_minutes"], 30)

    def test_board_that_did_not_land_fails(self):
        r = _verify(_stamp(1), _stamp(8), max_age_minutes=30)
        self.assertFalse(r["ok"])
        self.assertIn("did not land", r["reason"])

    def test_unreadable_board_fails_closed(self):
        def boom(root, ref):
            raise RuntimeError("could not read origin/main")
        orig = publish.read_published_board
        publish.read_published_board = boom
        try:
            r = publish.verify_published(".", NOW, now=NOW, max_age_minutes=30)
        finally:
            publish.read_published_board = orig
        self.assertFalse(r["ok"])
        self.assertIn("could not read", r["reason"])

    def test_the_job_runs_the_check_with_a_limit(self):
        from pathlib import Path
        text = Path('.github/workflows/coordination-maintenance.yml').read_text(encoding='utf-8')
        for n in ('python -m coordination_fabric.publish', '--max-age-minutes', '--ref'):
            self.assertIn(n, text)


if __name__ == '__main__':
    unittest.main()
